FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv/vozstock/backend

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && useradd --create-home vozstock

COPY app ./app
COPY migrations ./migrations

USER vozstock
EXPOSE 5000
CMD ["sh", "-ec", "flask --app app db upgrade && exec gunicorn --bind 0.0.0.0:5000 --workers 2 --access-logfile - 'app:create_app()'"]
