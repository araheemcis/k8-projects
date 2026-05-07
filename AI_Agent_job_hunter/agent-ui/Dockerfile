FROM python:3.11-bookworm

WORKDIR /app

# Clean install without any cached layers
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir flask==2.3.3 kubernetes==26.1.0

COPY app.py .
COPY templates/ ./templates/

# Ensure no hidden files or directories named kubernetes
RUN find . -maxdepth 2 -name "*kubernetes*" -exec rm -rf {} +

EXPOSE 5000

CMD ["python", "app.py"]
