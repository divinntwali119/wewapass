#!/usr/bin/env bash
# Démarre Wewa Pass : bash lancer.sh   (l'adresse à ouvrir est affichée au démarrage)
set -e
cd "$(dirname "$0")"
[ -d .venv ] || python3 -m venv .venv
. .venv/bin/activate
pip install -q -r requirements.txt

# Base de données locale (db.sqlite3) : créée au premier lancement, puis remplie de données fictives.
python manage.py migrate --noinput
if [ "$(python manage.py shell -c 'from engins.models import Engin; print(Engin.objects.count())' 2>/dev/null | tail -1)" = "0" ]; then
  python manage.py charger_demo
fi

# Premier port libre à partir de 8000 : un autre projet (SKooL, par exemple) peut déjà l'occuper.
ADRESSE="${1:-}"
if [ -z "$ADRESSE" ]; then
  PORT=$(python - <<'PY'
import socket
for port in range(8000, 8100):
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(('127.0.0.1', port))
        except OSError:
            continue
    print(port)
    break
PY
)
  ADRESSE="127.0.0.1:${PORT:?aucun port libre entre 8000 et 8099}"
fi
printf '\n  Wewa Pass : ouvrez http://%s/\n\n' "$ADRESSE"
exec python manage.py runserver "$ADRESSE"
