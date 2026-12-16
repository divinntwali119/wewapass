#!/usr/bin/env bash
# Démarrage du conteneur : base à jour, données de démonstration au premier démarrage, puis serveur.
set -e
python manage.py migrate --noinput
# Une seule fois : VIDER_DEMO=1 supprime les données fictives déjà en base (à retirer ensuite des variables).
if [ "${VIDER_DEMO:-0}" = "1" ]; then
  python manage.py vider_demo --oui
fi
# Premier gestionnaire, si ADMIN_TELEPHONE et ADMIN_MOT_DE_PASSE sont définis.
python manage.py creer_gestionnaire
if [ "${MODE_DEMO:-0}" = "1" ] && [ "$(python manage.py shell -c 'from engins.models import Engin; print(Engin.objects.count())' | tail -1)" = "0" ]; then
  python manage.py charger_demo
fi
exec gunicorn config.wsgi:application --bind "0.0.0.0:${PORT:-10000}" --workers 2 --access-logfile -
