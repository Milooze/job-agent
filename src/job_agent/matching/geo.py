"""Classement géographique des offres (§3.3).

Règle structurante : **une offre hors zone est signalée, jamais écartée en
silence.** La fonction ci-dessous ne filtre rien — elle qualifie, et c'est
l'appelant qui décide quoi en faire.
"""

from __future__ import annotations

import enum
import re
import unicodedata
from dataclasses import dataclass

from job_agent.sources.base import OffreNormalisee

_RE_CODE_DEPARTEMENT = re.compile(r"^\d{2,3}$")


class Zone(enum.StrEnum):
    PRIORITE_1 = "priorite_1"
    PRIORITE_2 = "priorite_2"
    ELIMINATOIRE = "eliminatoire"
    HORS_ZONE = "hors_zone"
    INCONNUE = "inconnue"


#: Contribution de chaque zone au score. `HORS_ZONE` ne vaut pas zéro : une
#: offre lointaine mais très pertinente doit pouvoir remonter dans la file de
#: validation plutôt que de disparaître.
POIDS_ZONE: dict[Zone, float] = {
    Zone.PRIORITE_1: 1.0,
    Zone.PRIORITE_2: 0.6,
    Zone.INCONNUE: 0.3,
    Zone.HORS_ZONE: 0.15,
    Zone.ELIMINATOIRE: 0.0,
}


#: Écriture inclusive : « Commercial(e) », « Technicien(ne) », « Alternant·e ».
#: Sans ce traitement, « commercial(e) sedentaire » ne correspond pas au terme
#: « commercial sedentaire » à cause des frontières de mots — et l'exclusion
#: passe à côté. Cas réel rencontré sur les offres France Travail.
_INCLUSIF_PARENTHESES = re.compile(r"(?<=\w)\((?:e|ne|se|s|es|le|lle|trice|rice|euse|ere)\)")
_INCLUSIF_POINT_MEDIAN = re.compile(r"(?<=\w)[·•∙](?:e|ne|se|s|es|le|lle|trice|rice)\b")


def normaliser(texte: str) -> str:
    """Minuscules, sans accents, écriture inclusive aplatie, espaces normalisés."""
    sans_accents = "".join(
        c for c in unicodedata.normalize("NFD", texte) if unicodedata.category(c) != "Mn"
    )
    minuscules = sans_accents.casefold()
    sans_inclusif = _INCLUSIF_POINT_MEDIAN.sub("", _INCLUSIF_PARENTHESES.sub("", minuscules))
    return re.sub(r"\s+", " ", sans_inclusif).strip()


@dataclass(frozen=True, slots=True)
class ResultatZone:
    zone: Zone
    poids: float
    raison: str


def _correspond(entree: str, offre: OffreNormalisee) -> bool:
    """Une entrée de configuration désigne-t-elle cette offre ?

    Accepte un code de département (« 13 ») ou un nom de zone
    (« Bouches-du-Rhône », « PACA »), comparé au libellé du lieu.
    """
    entree_nette = entree.strip()
    if not entree_nette:
        return False

    if _RE_CODE_DEPARTEMENT.match(entree_nette):
        return offre.departement == entree_nette.lstrip("0").zfill(2) or (
            offre.departement == entree_nette
        )

    cible = normaliser(entree_nette)
    for champ in (offre.lieu_libelle, offre.entreprise_nom):
        if champ and cible in normaliser(champ):
            return True
    return False


def classer(offre: OffreNormalisee, zones) -> ResultatZone:
    """Qualifie une offre. Les zones éliminatoires priment sur tout le reste."""
    for entree in zones.eliminatoires:
        if _correspond(entree, offre):
            return ResultatZone(Zone.ELIMINATOIRE, POIDS_ZONE[Zone.ELIMINATOIRE], f"zone éliminatoire : {entree}")

    for entree in zones.priorite_1:
        if _correspond(entree, offre):
            return ResultatZone(Zone.PRIORITE_1, POIDS_ZONE[Zone.PRIORITE_1], f"priorité 1 : {entree}")

    for entree in zones.priorite_2:
        if _correspond(entree, offre):
            return ResultatZone(Zone.PRIORITE_2, POIDS_ZONE[Zone.PRIORITE_2], f"priorité 2 : {entree}")

    if offre.departement is None and not offre.lieu_libelle:
        return ResultatZone(Zone.INCONNUE, POIDS_ZONE[Zone.INCONNUE], "lieu non renseigné")

    lieu = offre.lieu_libelle or offre.departement or "?"
    return ResultatZone(Zone.HORS_ZONE, POIDS_ZONE[Zone.HORS_ZONE], f"hors zone : {lieu}")
