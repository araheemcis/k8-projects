FROM python:3.9-slim

# Install system dependencies for SQLite and basic networking
RUN apt-get update && apt-get install -y \
    sqlite3 \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install the Python libraries needed for the agent
RUN pip install --no-cache-dir google-genai playwright

# Create the data mount point
RUN mkdir -p /app/data

# Copy your script into the image
COPY agent.py .

# Command to run when the container starts
CMD ["python", "agent.py"]
