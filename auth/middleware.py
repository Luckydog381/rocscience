"""
Authentication and authorization middleware for production
"""
import jwt
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from fastapi import HTTPException, Security, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials, APIKeyHeader
from passlib.context import CryptContext
import secrets

from config.production_settings import production_settings


class AuthenticationError(Exception):
    """Authentication related errors"""
    pass


class AuthorizationError(Exception):
    """Authorization related errors"""
    pass


class TokenManager:
    """JWT token management"""
    
    def __init__(self):
        self.secret_key = production_settings.security.secret_key
        self.algorithm = production_settings.security.jwt_algorithm
        self.expiration_hours = production_settings.security.jwt_expiration_hours
    
    def create_access_token(self, user_id: str, permissions: List[str] = None) -> str:
        """Create a new access token"""
        expires_delta = timedelta(hours=self.expiration_hours)
        expire = datetime.utcnow() + expires_delta
        
        to_encode = {
            "sub": user_id,
            "exp": expire,
            "iat": datetime.utcnow(),
            "permissions": permissions or []
        }
        
        return jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
    
    def verify_token(self, token: str) -> Dict[str, Any]:
        """Verify and decode a token"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            
            # Check expiration
            exp = payload.get("exp")
            if exp and datetime.fromtimestamp(exp) < datetime.utcnow():
                raise AuthenticationError("Token has expired")
            
            return payload
        except jwt.InvalidTokenError as e:
            raise AuthenticationError(f"Invalid token: {str(e)}")
    
    def create_api_key(self) -> str:
        """Generate a new API key"""
        return secrets.token_urlsafe(32)


class PasswordManager:
    """Password hashing and verification"""
    
    def __init__(self):
        self.pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    
    def hash_password(self, password: str) -> str:
        """Hash a password"""
        return self.pwd_context.hash(password)
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash"""
        return self.pwd_context.verify(plain_password, hashed_password)


class User:
    """User model for authentication"""
    
    def __init__(
        self,
        user_id: str,
        email: Optional[str] = None,
        permissions: List[str] = None,
        is_active: bool = True
    ):
        self.user_id = user_id
        self.email = email
        self.permissions = permissions or []
        self.is_active = is_active
    
    def has_permission(self, permission: str) -> bool:
        """Check if user has a specific permission"""
        return permission in self.permissions or "admin" in self.permissions
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "user_id": self.user_id,
            "email": self.email,
            "permissions": self.permissions,
            "is_active": self.is_active
        }


class UserRepository:
    """User repository (in production, replace with database)"""
    
    def __init__(self):
        # In-memory storage for demo (replace with database in production)
        self.users: Dict[str, User] = {}
        self.api_keys: Dict[str, str] = {}  # api_key -> user_id
    
    def create_user(self, user_id: str, email: str, permissions: List[str] = None) -> User:
        """Create a new user"""
        user = User(user_id=user_id, email=email, permissions=permissions or [])
        self.users[user_id] = user
        return user
    
    def get_user(self, user_id: str) -> Optional[User]:
        """Get user by ID"""
        return self.users.get(user_id)
    
    def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email"""
        for user in self.users.values():
            if user.email == email:
                return user
        return None
    
    def create_api_key(self, user_id: str) -> str:
        """Create API key for user"""
        if user_id not in self.users:
            raise ValueError("User not found")
        
        token_manager = TokenManager()
        api_key = token_manager.create_api_key()
        self.api_keys[api_key] = user_id
        return api_key
    
    def get_user_by_api_key(self, api_key: str) -> Optional[User]:
        """Get user by API key"""
        user_id = self.api_keys.get(api_key)
        return self.get_user(user_id) if user_id else None


# Global instances
token_manager = TokenManager()
password_manager = PasswordManager()
user_repository = UserRepository()

# Security schemes
security = HTTPBearer()
api_key_header = APIKeyHeader(
    name=production_settings.security.api_key_header,
    auto_error=False
)


async def get_current_user_jwt(credentials: HTTPAuthorizationCredentials = Security(security)) -> User:
    """Get current user from JWT token"""
    try:
        payload = token_manager.verify_token(credentials.credentials)
        user_id = payload.get("sub")
        
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")
        
        user = user_repository.get_user(user_id)
        if not user or not user.is_active:
            raise HTTPException(status_code=401, detail="User not found or inactive")
        
        return user
    
    except AuthenticationError as e:
        raise HTTPException(status_code=401, detail=str(e))


async def get_current_user_api_key(api_key: Optional[str] = Security(api_key_header)) -> User:
    """Get current user from API key"""
    if not api_key:
        raise HTTPException(status_code=401, detail="API key required")
    
    user = user_repository.get_user_by_api_key(api_key)
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    return user


async def get_current_user(
    jwt_user: Optional[User] = Depends(get_current_user_jwt),
    api_key_user: Optional[User] = Depends(get_current_user_api_key)
) -> User:
    """Get current user from either JWT or API key"""
    user = jwt_user or api_key_user
    
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    return user


def require_permission(permission: str):
    """Decorator to require specific permission"""
    def dependency(user: User = Depends(get_current_user)):
        if not user.has_permission(permission):
            raise HTTPException(
                status_code=403,
                detail=f"Permission '{permission}' required"
            )
        return user
    
    return dependency


def require_admin(user: User = Depends(get_current_user)):
    """Require admin permission"""
    if not user.has_permission("admin"):
        raise HTTPException(status_code=403, detail="Admin permission required")
    return user


class RateLimiter:
    """Rate limiting middleware"""
    
    def __init__(self):
        # In production, use Redis for distributed rate limiting
        self.requests: Dict[str, List[datetime]] = {}
        self.limit_per_minute = production_settings.security.rate_limit_per_minute
    
    def is_allowed(self, identifier: str) -> bool:
        """Check if request is allowed"""
        now = datetime.utcnow()
        minute_ago = now - timedelta(minutes=1)
        
        # Clean old requests
        if identifier in self.requests:
            self.requests[identifier] = [
                req_time for req_time in self.requests[identifier]
                if req_time > minute_ago
            ]
        else:
            self.requests[identifier] = []
        
        # Check limit
        if len(self.requests[identifier]) >= self.limit_per_minute:
            return False
        
        # Add current request
        self.requests[identifier].append(now)
        return True
    
    def get_identifier(self, request: Request) -> str:
        """Get identifier for rate limiting (IP address or user ID)"""
        # Try to get user from authorization header
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            try:
                token = auth_header.split(" ")[1]
                payload = token_manager.verify_token(token)
                return f"user:{payload.get('sub')}"
            except:
                pass
        
        # Fallback to IP address
        client_ip = request.client.host
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            client_ip = forwarded_for.split(",")[0].strip()
        
        return f"ip:{client_ip}"


rate_limiter = RateLimiter()


async def check_rate_limit(request: Request):
    """Check rate limit middleware"""
    identifier = rate_limiter.get_identifier(request)
    
    if not rate_limiter.is_allowed(identifier):
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Try again later."
        )


class SecurityHeaders:
    """Security headers middleware"""
    
    @staticmethod
    def add_security_headers(response):
        """Add security headers to response"""
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        
        if production_settings.environment == "production":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        
        return response


# Demo user creation (remove in production)
if production_settings.environment == "development":
    # Create demo users
    admin_user = user_repository.create_user(
        user_id="admin",
        email="admin@rocscience.com",
        permissions=["admin", "chat", "calculations"]
    )
    
    regular_user = user_repository.create_user(
        user_id="user",
        email="user@rocscience.com", 
        permissions=["chat", "calculations"]
    )
    
    # Create API keys
    admin_api_key = user_repository.create_api_key("admin")
    user_api_key = user_repository.create_api_key("user")
    
    print(f"Demo admin API key: {admin_api_key}")
    print(f"Demo user API key: {user_api_key}")
