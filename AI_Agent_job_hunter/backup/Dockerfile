# Use a lightweight Python base
FROM python:3.9-slim

# Set the working directory
WORKDIR /app

# Install system dependencies (needed for some Python packages)
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
# Explicitly installing the K8s library to avoid attribute errors
RUN pip install --no-cache-dir \
    flask \
    kubernetes==26.1.0 

# Copy the application code and templates
COPY app.py .
COPY templates/ ./templates/

# Ensure the data directory exists (though the mount usually handles this)
RUN mkdir -p /app/data

# Expose the Flask port
EXPOSE 5000

# Start the application
CMD ["python", "app.py"]
