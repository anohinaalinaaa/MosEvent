FROM python:3.12-slim
WORKDIR /app/backend
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ .
COPY mock_api/ /app/mock_api/
CMD ["sh","-c","python manage.py migrate && python manage.py seed && gunicorn config.wsgi:application --bind 0.0.0.0:8000"]
