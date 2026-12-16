FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
# Fichiers statiques collectés dans l'image, avec empreinte dans leur nom (servis par WhiteNoise). SECRET_KEY factice : seulement pour le build.
RUN DEBUG=0 SECRET_KEY=cle-de-construction python manage.py collectstatic --noinput

RUN useradd --create-home appli && mkdir -p /data && chown -R appli /app /data
USER appli

ENV DB_PATH=/data/db.sqlite3 MEDIA_ROOT=/data/media DEBUG=0
EXPOSE 10000
CMD ["bash", "docker-entree.sh"]
