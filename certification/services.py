"""Règle de statut d'un engin : une fonction pure, sans base de données."""
from dataclasses import dataclass
from datetime import date, timedelta

SEUIL_BIENTOT = timedelta(days=30)


@dataclass(frozen=True)
class TypeDocument:
    code: str
    libelle: str
    porte_sur: str  # 'engin' ou 'conducteur'
    feminin: bool = False


def etat_document(type_doc, documents, aujourd_hui: date):
    """(niveau, message) pour un type : 'vert', 'orange' ou 'rouge'."""
    du_type = [d for d in documents if d['type'] == type_doc.code]
    valides = [d for d in du_type if d['statut'] == 'valide']
    if not valides:
        if not du_type:
            return 'rouge', f'{type_doc.libelle} : document manquant'
        if du_type[-1]['statut'] == 'soumis':
            return 'rouge', f'{type_doc.libelle} : en attente de validation'
        return 'rouge', f'{type_doc.libelle} : document rejeté'
    expirations = [d['expiration'] for d in valides]
    if None in expirations:
        return 'vert', ''
    fin = max(expirations)
    if fin < aujourd_hui:
        return 'rouge', f'{type_doc.libelle} {"expirée" if type_doc.feminin else "expiré"} le {fin:%d/%m/%Y}'
    if fin - aujourd_hui <= SEUIL_BIENTOT:
        return 'orange', f'{type_doc.libelle} expire le {fin:%d/%m/%Y}'
    return 'vert', ''


def calculer_statut(engin, conducteur, docs_engin, docs_conducteur, types, aujourd_hui: date):
    """Renvoie (statut, motifs). Les motifs bloquants viennent en premier."""
    rouges, oranges = [], []
    dossier = engin.get('dossier', 'reconnu')
    if dossier == 'en_attente':
        rouges.append('Engin pas encore reconnu : dossier en examen')
    elif dossier == 'refuse':
        rouges.append(f'Dossier refusé : {engin.get("motif_refus") or "voir le gestionnaire"}')
    if engin['vole']:
        rouges.append('Engin déclaré volé')
    if engin['suspendu']:
        rouges.append(f'Engin suspendu : {engin.get("motif_suspension") or "décision du gestionnaire"}')
    if conducteur is None:
        rouges.append('Aucun conducteur affecté')
    for type_doc in types:
        if type_doc.porte_sur == 'conducteur' and conducteur is None:
            continue
        docs = docs_engin if type_doc.porte_sur == 'engin' else docs_conducteur
        niveau, message = etat_document(type_doc, docs, aujourd_hui)
        if niveau == 'rouge':
            rouges.append(message)
        elif niveau == 'orange':
            oranges.append(message)
    if rouges:
        return 'rouge', rouges + oranges
    if oranges:
        return 'orange', oranges
    return 'vert', []
