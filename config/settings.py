"""Réglages de Wewa Pass. Tout ce qui est secret ou propre au serveur vient de l'environnement."""
import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
DEBUG = os.environ.get('DEBUG', '1') == '1'
SECRET_KEY = os.environ.get('SECRET_KEY', '')
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured('SECRET_KEY est obligatoire quand DEBUG est désactivé.')
    SECRET_KEY = 'cle-de-developpement-local-a-ne-pas-utiliser-en-ligne'
ALLOWED_HOSTS = os.environ.get('ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',')
CSRF_TRUSTED_ORIGINS = [o for o in os.environ.get('CSRF_TRUSTED_ORIGINS', '').split(',') if o]
# Render fournit lui-même l'adresse du site : on l'autorise sans configuration à la main.
_hote_render = os.environ.get('RENDER_EXTERNAL_HOSTNAME')
if _hote_render:
    ALLOWED_HOSTS.append(_hote_render)
    CSRF_TRUSTED_ORIGINS.append(f'https://{_hote_render}')
# Démonstration : comptes d'essai et bouton « Voir la démonstration ». À couper en production.
MODE_DEMO = os.environ.get('MODE_DEMO', '1' if DEBUG else '0') == '1'
# Clé Ed25519 qui signe les QR (32 octets en base64). Voir : python manage.py generer_cles
CLE_SIGNATURE = os.environ.get('CLE_SIGNATURE', '')

INSTALLED_APPS = [
    'django.contrib.admin', 'django.contrib.auth', 'django.contrib.contenttypes', 'django.contrib.sessions',
    'django.contrib.messages', 'django.contrib.staticfiles',
    'comptes', 'engins', 'documents', 'certification', 'controles', 'notifications', 'interface',
]
AUTH_USER_MODEL = 'comptes.Utilisateur'
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'comptes.middleware.ChangementMotDePasse',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]
ROOT_URLCONF = 'config.urls'
TEMPLATES = [{
    'BACKEND': 'django.template.backends.django.DjangoTemplates',
    'DIRS': [BASE_DIR / 'templates'],
    'APP_DIRS': True,
    'OPTIONS': {
        'context_processors': [
            'django.template.context_processors.request',
            'django.contrib.auth.context_processors.auth',
            'django.contrib.messages.context_processors.messages',
            'interface.navigation.menu',
        ],
        'builtins': ['interface.templatetags.wewa'],
    },
}]
# En ligne (Render) : PostgreSQL via DATABASE_URL. En local : SQLite, comme avant.
if os.environ.get('DATABASE_URL'):
    import dj_database_url
    DATABASES = {'default': dj_database_url.config(conn_max_age=600, conn_health_checks=True)}
else:
    DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': os.environ.get('DB_PATH', BASE_DIR / 'db.sqlite3')}}
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': f'django.contrib.auth.password_validation.{n}'}
    for n in ('UserAttributeSimilarityValidator', 'MinimumLengthValidator', 'CommonPasswordValidator', 'NumericPasswordValidator')
]
LOGIN_URL = 'connexion'
LANGUAGE_CODE = 'fr'
TIME_ZONE = 'Africa/Kinshasa'
USE_TZ = True
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'
# En ligne : chaque fichier statique (images de l'accueil, CSS, polices) reçoit dans son nom une empreinte de son contenu,
# par exemple hero-1280.3f9a1c2b.webp. Une image ne peut donc jamais être écrasée ni servie en version périmée par le cache.
if not DEBUG:
    STORAGES = {
        'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
        'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'},
    }
# Les fichiers déposés ne sont jamais servis directement : voir interface.vues_usagers.fichier_document.
MEDIA_ROOT = Path(os.environ.get('MEDIA_ROOT', BASE_DIR / 'media'))
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
SESSION_COOKIE_HTTPONLY = True
X_FRAME_OPTIONS = 'SAMEORIGIN'  # l'aperçu d'un PDF s'affiche dans la page du gestionnaire
if not DEBUG:
    SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')  # Render termine le HTTPS devant l'application
    SECURE_SSL_REDIRECT = True
    SECURE_HSTS_SECONDS = 3600
