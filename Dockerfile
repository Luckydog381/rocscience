# Unified Dockerfile - Runs both Backend (FastAPI) and Frontend (Next.js) in one container
FROM python:3.11-slim

# Install Node.js and system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    build-essential \
    && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get install -y nodejs \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# ===== Backend Setup =====
# Copy and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend code
COPY app ./app

# Create directories for data and temp
RUN mkdir -p data temp

# ===== Frontend Setup =====
# Copy frontend package files and install dependencies
COPY frontend/package.json frontend/package-lock.json* ./frontend/
WORKDIR /app/frontend
RUN npm ci

# Copy rest of frontend code
COPY frontend/ .

# Build frontend for production
ENV NEXT_TELEMETRY_DISABLED=1
ENV NEXT_PUBLIC_API_BASE=http://localhost:8000
RUN npm run build

# ===== Runtime Setup =====
WORKDIR /app

# Create startup script that runs both services
RUN echo '#!/bin/bash\n\
echo "🚀 Starting Rocsience AI Agent..."\n\
echo ""\n\
echo "📦 Starting Frontend (Next.js) on port 3000..."\n\
cd /app/frontend && node .next/standalone/server.js &\n\
FRONTEND_PID=$!\n\
echo "✅ Frontend started with PID: $FRONTEND_PID"\n\
echo ""\n\
echo "📦 Starting Backend (FastAPI) on port 8000..."\n\
cd /app && uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &\n\
BACKEND_PID=$!\n\
echo "✅ Backend started with PID: $BACKEND_PID"\n\
echo ""\n\
echo "🎉 Application is starting up!"\n\
echo "📱 Frontend will be available at: http://localhost:3000"\n\
echo "🔌 Backend API will be available at: http://localhost:8000"\n\
echo "📚 API Docs will be available at: http://localhost:8000/docs"\n\
echo ""\n\
echo "⏳ Please wait 30-60 seconds for services to fully initialize..."\n\
echo ""\n\
wait $FRONTEND_PID\n\
wait $BACKEND_PID\n\
' > /app/start.sh && chmod +x /app/start.sh

# Expose both ports
EXPOSE 3000 8000

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV NODE_ENV=production

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
  CMD curl -f http://localhost:8000/docs || exit 1

# Run both services via startup script
CMD ["/app/start.sh"]
