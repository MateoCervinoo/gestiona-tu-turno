FROM python:3.13.11-slim
WORKDIR /app
COPY requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock
COPY . .
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--error-logfile", "-", "config.wsgi:application"]
