from functools import lru_cache
from io import BytesIO

import segno
from django import template
from django.conf import settings
from django.utils.safestring import mark_safe

register = template.Library()

STATUTS = {
    'vert': ('En règle', 'circle-check'),
    'orange': ('Expire bientôt', 'clock'),
    'rouge': ('Pas en règle', 'circle-x'),
    'inconnu': ('QR non reconnu', 'circle-help'),
}


@lru_cache(maxsize=None)
def _svg(nom):
    contenu = (settings.BASE_DIR / 'static' / 'icones' / f'{nom}.svg').read_text()
    return contenu[contenu.index('<svg'):]


@register.simple_tag
def icone(nom, classe='size-4'):
    svg = _svg(nom)
    debut = svg.index('class="')
    fin = svg.index('"', debut + 7)
    return mark_safe(f'{svg[:debut]}aria-hidden="true" class="shrink-0 {classe}{svg[fin:]}')


@register.filter
def libelle_statut(statut):
    return STATUTS[statut][0]


@register.filter
def icone_statut(statut):
    return STATUTS[statut][1]


@register.inclusion_tag('composants/pastille.html')
def pastille(statut, texte=''):
    return {'statut': statut, 'texte': texte or STATUTS[statut][0], 'nom_icone': STATUTS[statut][1]}


@register.filter
def initiales(personne):
    return f'{personne["prenom"][0]}{personne["nom"][0]}' if personne else '?'


@register.simple_tag
def qr(url):
    sortie = BytesIO()
    segno.make(url, error='m').save(sortie, kind='svg', xmldecl=False, svgns=True, omitsize=True, border=2,
                                    dark='#000', light='#fff')
    return mark_safe(sortie.getvalue().decode())
