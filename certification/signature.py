"""QR signé : jeton = contenu et signature Ed25519, en base64url.

Le contenu est {"e": id_engin, "v": version, "t": date d'émission}. Le statut n'y figure pas.
"""
import base64
import hashlib
import json

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured


def _b64(octets):
    return base64.urlsafe_b64encode(octets).rstrip(b'=').decode()


def _debase(texte):
    return base64.urlsafe_b64decode(texte + '=' * (-len(texte) % 4))


def nouvelle_cle():
    """32 octets, en base64 : à mettre dans la variable d'environnement CLE_SIGNATURE."""
    brut = Ed25519PrivateKey.generate().private_bytes(
        serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())
    return base64.b64encode(brut).decode()


def cle_privee():
    if settings.CLE_SIGNATURE:
        return Ed25519PrivateKey.from_private_bytes(base64.b64decode(settings.CLE_SIGNATURE))
    if not settings.DEBUG:
        raise ImproperlyConfigured('CLE_SIGNATURE est obligatoire : python manage.py generer_cles')
    # Développement local seulement : clé dérivée de SECRET_KEY, pour que les QR survivent au redémarrage.
    return Ed25519PrivateKey.from_private_bytes(hashlib.sha256(settings.SECRET_KEY.encode()).digest())


def cle_publique_b64():
    return _b64(cle_privee().public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw))


def signer(engin_id, version, date_emission):
    contenu = json.dumps({'e': engin_id, 'v': version, 't': date_emission.strftime('%Y%m%d')}, separators=(',', ':')).encode()
    return f'{_b64(contenu)}.{_b64(cle_privee().sign(contenu))}'


def lire(jeton):
    """Le contenu du jeton si la signature est bonne, sinon None."""
    try:
        contenu_b64, signature_b64 = jeton.split('.')
        contenu, signature = _debase(contenu_b64), _debase(signature_b64)
        cle_privee().public_key().verify(signature, contenu)
        donnees = json.loads(contenu)
        return {'e': int(donnees['e']), 'v': int(donnees['v'])}
    except (ValueError, KeyError, TypeError, InvalidSignature):
        return None
