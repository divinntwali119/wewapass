#!/usr/bin/env bash
# Démarrage du conteneur : base à jour, données de démonstration au premier démarrage, puis serveur.
set -e
python manage.py migrate --noinput
if [ "${MODE_DEMO:-0}" = "1" ] && [ "$(python manage.py shell -c 'from engins.models import Engin; print(Engin.objects.count())' | tail -1)" = "0" ]; then
  python manage.py charger_demo
fi
exec gunicorn config.wsgi:application --bind "0.0.0.0:${PORT:-10000}" --workers 2 --access-logfile -
