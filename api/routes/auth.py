"""
Authentication API endpoints
"""
from fastapi import APIRouter, HTTPException, Depends, status
from typing import List, Optional
from datetime import datetime

from auth.middleware import (
    token_manager,
    password_manager,
    user_repository,
    get_current_user,
    require_admin,
    User
)
from core.response_models import APIResponse, success_response, error_response
from .schemas.auth_schemas import (
    LoginRequest,
    LoginResponse,
    CreateUserRequest,
    UpdateUserRequest,
    ApiKeyResponse,
    UserResponse
)

router = APIRouter()


@router.post("/login", response_model=APIResponse[LoginResponse])
async def login(request: LoginRequest):
    """Login with email and password"""
    # Note: In production, implement proper password authentication
    # This is a simplified version for demonstration
    
    user = user_repository.get_user_by_email(request.email)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    
    # Create access token
    access_token = token_manager.create_access_token(
        user_id=user.user_id,
        permissions=user.permissions
    )
    
    return success_response(
        data=LoginResponse(
            access_token=access_token,
            expires_in=token_manager.expiration_hours * 3600,  # Convert to seconds
            user=user.to_dict()
        ),
        message="Login successful"
    )


@router.post("/refresh", response_model=APIResponse[LoginResponse])
async def refresh_token(current_user: User = Depends(get_current_user)):
    """Refresh access token"""
    access_token = token_manager.create_access_token(
        user_id=current_user.user_id,
        permissions=current_user.permissions
    )
    
    return success_response(
        data=LoginResponse(
            access_token=access_token,
            expires_in=token_manager.expiration_hours * 3600,
            user=current_user.to_dict()
        ),
        message="Token refreshed successfully"
    )


@router.post("/users", response_model=APIResponse[UserResponse])
async def create_user(
    request: CreateUserRequest,
    admin_user: User = Depends(require_admin)
):
    """Create a new user (admin only)"""
    # Check if user already exists
    if user_repository.get_user(request.user_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User already exists"
        )
    
    if user_repository.get_user_by_email(request.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Create user
    user = user_repository.create_user(
        user_id=request.user_id,
        email=request.email,
        permissions=request.permissions
    )
    
    # In production, hash and store password
    # password_hash = password_manager.hash_password(request.password)
    
    return success_response(
        data=UserResponse(**user.to_dict()),
        message="User created successfully"
    )


@router.get("/users/{user_id}", response_model=APIResponse[UserResponse])
async def get_user(
    user_id: str,
    current_user: User = Depends(get_current_user)
):
    """Get user information"""
    # Users can only view their own profile unless they're admin
    if user_id != current_user.user_id and not current_user.has_permission("admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    user = user_repository.get_user(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return success_response(
        data=UserResponse(**user.to_dict()),
        message="User retrieved successfully"
    )


@router.put("/users/{user_id}", response_model=APIResponse[UserResponse])
async def update_user(
    user_id: str,
    request: UpdateUserRequest,
    current_user: User = Depends(get_current_user)
):
    """Update user information"""
    # Users can only update their own profile unless they're admin
    if user_id != current_user.user_id and not current_user.has_permission("admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    user = user_repository.get_user(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Update user fields
    if request.email is not None:
        user.email = request.email
    
    if request.is_active is not None:
        # Only admins can change active status
        if not current_user.has_permission("admin"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only admins can change user status"
            )
        user.is_active = request.is_active
    
    if request.permissions is not None:
        # Only admins can change permissions
        if not current_user.has_permission("admin"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only admins can change user permissions"
            )
        user.permissions = request.permissions
    
    return success_response(
        data=UserResponse(**user.to_dict()),
        message="User updated successfully"
    )


@router.post("/api-keys", response_model=APIResponse[ApiKeyResponse])
async def create_api_key(current_user: User = Depends(get_current_user)):
    """Create a new API key for the current user"""
    try:
        api_key = user_repository.create_api_key(current_user.user_id)
        
        return success_response(
            data=ApiKeyResponse(
                api_key=api_key,
                created_at=datetime.utcnow()
            ),
            message="API key created successfully"
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create API key: {str(e)}"
        )


@router.get("/me", response_model=APIResponse[UserResponse])
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """Get current user information"""
    return success_response(
        data=UserResponse(**current_user.to_dict()),
        message="Current user information retrieved successfully"
    )


@router.get("/users", response_model=APIResponse[List[UserResponse]])
async def list_users(admin_user: User = Depends(require_admin)):
    """List all users (admin only)"""
    users = [
        UserResponse(**user.to_dict()) 
        for user in user_repository.users.values()
    ]
    
    return success_response(
        data=users,
        message=f"Retrieved {len(users)} users"
    )


@router.delete("/users/{user_id}")
async def delete_user(
    user_id: str,
    admin_user: User = Depends(require_admin)
):
    """Delete a user (admin only)"""
    if user_id not in user_repository.users:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Don't allow deleting the last admin
    user_to_delete = user_repository.users[user_id]
    if user_to_delete.has_permission("admin"):
        admin_count = sum(
            1 for user in user_repository.users.values()
            if user.has_permission("admin")
        )
        if admin_count <= 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete the last admin user"
            )
    
    del user_repository.users[user_id]
    
    # Remove API keys
    api_keys_to_remove = [
        key for key, uid in user_repository.api_keys.items()
        if uid == user_id
    ]
    for key in api_keys_to_remove:
        del user_repository.api_keys[key]
    
    return success_response(
        data=None,
        message="User deleted successfully"
    )


@router.post("/logout")
async def logout(current_user: User = Depends(get_current_user)):
    """Logout (invalidate token)"""
    # In production with Redis/database, add token to blacklist
    # For now, just return success (client should discard token)
    
    return success_response(
        data=None,
        message="Logged out successfully"
    )


@router.get("/permissions")
async def get_available_permissions(admin_user: User = Depends(require_admin)):
    """Get list of available permissions (admin only)"""
    permissions = [
        {
            "name": "admin",
            "description": "Full administrative access"
        },
        {
            "name": "chat",
            "description": "Access to chat functionality"
        },
        {
            "name": "calculations",
            "description": "Access to calculation tools"
        },
        {
            "name": "crawler",
            "description": "Access to web crawler functionality"
        },
        {
            "name": "rag",
            "description": "Access to RAG query functionality"
        }
    ]
    
    return success_response(
        data=permissions,
        message="Available permissions retrieved successfully"
    )
