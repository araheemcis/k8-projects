# Use a slim Python 3.11 image for efficiency and security
FROM python:3.11-slim

# Set environment variables to ensure Python output is logged 
# immediately to the container logs (important for K8s logging)
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# Install system-level dependencies for networking tools
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy only requirements first to leverage Docker layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the frontend application code
COPY app.py .

# Create a non-root user and switch to it
# This matches the 'runAsUser: 1000' in your K8s manifest
RUN groupadd -g 1000 streamlit && \
    useradd -u 1000 -g streamlit streamlit && \
    chown -R streamlit:streamlit /app
USER streamlit

# Streamlit default port
EXPOSE 8501

# Healthcheck to help Kubernetes determine pod readiness
HEALTHCHECK --interval=30s --timeout=3s \
  CMD curl --fail http://localhost:8501/_stcore/health || exit 1

# Run the application
ENTRYPOINT ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
