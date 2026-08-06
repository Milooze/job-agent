"""Dédoublonnage des offres.

Deux sources qui remontent la même offre ne doivent pas produire deux
candidatures. L'empreinte porte sur le contenu — entreprise, intitulé, lieu —
et non sur l'identifiant de la source, sans quoi la même annonce vue sur
France Travail et sur un ATS passerait deux fois.
"""

from __future__ import annotations

import hashlib
import re

from job_agent.matching.geo import normaliser
from job_agent.sources.base import OffreNormalisee

#: Mentions de genre et bruits de titre qui varient d'une source à l'autre pour
#: une même annonce.
_BRUIT_INTITULE = re.compile(
    r"\((?:h/f|f/h|h-f|f-h|m/f|f/m)\)|\b(?:h/f|f/h|h-f|f-h)\b|#\w+", re.IGNORECASE
)

#: Un libellé de lieu France Travail vaut « 13 - Marseille 7e Arrondissement ».
#: L'arrondissement est du détail : deux annonces identiques peuvent l'écrire
#: différemment.
_ARRONDISSEMENT = re.compile(r"\b\d+\s*(?:er|e|eme|ème)\s+arrondissement\b", re.IGNORECASE)


def _nettoyer_intitule(intitule: str) -> str:
    sans_bruit = _BRUIT_INTITULE.sub(" ", intitule)
    return re.sub(r"[^\w\s]", " ", normaliser(sans_bruit)).strip()


def _nettoyer_lieu(offre: OffreNormalisee) -> str:
    if offre.departement:
        return offre.departement
    libelle = _ARRONDISSEMENT.sub("", offre.lieu_libelle or "")
    return normaliser(libelle)


def empreinte(offre: OffreNormalisee) -> str:
    """Empreinte stable de dédoublonnage (sha256 tronqué à 32 caractères)."""
    parties = [
        normaliser(offre.entreprise_nom or ""),
        _nettoyer_intitule(offre.intitule),
        _nettoyer_lieu(offre),
    ]
    graine = "|".join(parties)
    return hashlib.sha256(graine.encode("utf-8")).hexdigest()[:32]


def dedoublonner(offres: list[OffreNormalisee]) -> list[OffreNormalisee]:
    """Conserve la première occurrence de chaque empreinte, dans l'ordre reçu."""
    vues: set[str] = set()
    retenues: list[OffreNormalisee] = []
    for offre in offres:
        cle = empreinte(offre)
        if cle not in vues:
            vues.add(cle)
            retenues.append(offre)
    return retenues
