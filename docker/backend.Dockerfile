# Dockerfile for Django backend service
# This Dockerfile sets up a Django backend service using Gunicorn as the WSGI server.
# Use official Python image
FROM python:3.13.4-slim-bookworm

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        libpq-dev \
        postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY backend/requirements.txt /app/
RUN pip install --upgrade pip
RUN pip install --no-cache-dir -r requirements.txt

# Copy project files
COPY backend /app/backend/

# Expose port 8000 on the container to the host machine
EXPOSE 8000
# Collect static files for production
RUN DJANGO_SECRET_KEY=build-only python backend/manage.py collectstatic --noinput

# CMD ["gunicorn", "backend.wsgi:application", "--bind", "0.0.0.0:8000"]
CMD ["python", "backend/manage.py", "runserver", "0.0.0.0:8000"]
