"""Contrôle des fichiers déposés : JPG, PNG ou PDF, 5 Mo au plus, et le contenu doit correspondre au nom."""
TAILLE_MAX = 5 * 1024 * 1024
SIGNATURES = {('.jpg', '.jpeg'): (b'\xff\xd8\xff',), ('.png',): (b'\x89PNG\r\n\x1a\n',), ('.pdf',): (b'%PDF-',)}


def verifier_fichier(fichier):
    """Le message d'erreur, ou None si le fichier convient."""
    if not fichier:
        return 'Ajoutez une photo ou un PDF.'
    nom = fichier.name.lower()
    entetes = next((e for ext, e in SIGNATURES.items() if nom.endswith(ext)), None)
    if not entetes:
        return 'Formats acceptés : JPG, PNG ou PDF.'
    if fichier.size > TAILLE_MAX:
        return 'Le fichier dépasse 5 Mo.'
    debut = fichier.read(8)
    fichier.seek(0)
    if not any(debut.startswith(e) for e in entetes):
        return 'Ce fichier n’est pas une vraie image ou un vrai PDF.'
    return None
