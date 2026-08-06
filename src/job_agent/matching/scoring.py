"""Scoring de pertinence.

Le score doit être **explicable**. Un chiffre nu ne permet ni de comprendre
pourquoi une offre remonte, ni de régler les mots-clés : chaque score porte donc
le détail de ses contributions, affiché dans la file de validation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from job_agent.matching.geo import ResultatZone, Zone, classer, normaliser
from job_agent.sources.base import OffreNormalisee


@dataclass(frozen=True, slots=True)
class Score:
    valeur: float
    zone: Zone
    raisons: tuple[str, ...] = field(default_factory=tuple)
    exclu: bool = False

    def __str__(self) -> str:  # pragma: no cover - confort d'affichage
        return f"{self.valeur:.2f} ({', '.join(self.raisons)})"


def _mots_trouves(texte: str, termes) -> list[tuple[str, float]]:
    """Termes présents dans le texte, avec leur poids.

    La recherche impose des frontières de mots : sans cela « cap » matcherait
    « capteur », et « ret » matcherait « retraite ».
    """
    trouves: list[tuple[str, float]] = []
    for terme, poids in termes.items():
        motif = r"\b" + re.escape(normaliser(terme)).replace(r"\ ", r"\s+") + r"\b"
        if re.search(motif, texte):
            trouves.append((terme, float(poids)))
    return trouves


def _composante(texte: str, termes, plafond_termes: int = 3) -> tuple[float, list[str]]:
    """Score 0–1 pour un texte, par combinaison saturante des meilleurs termes.

    `1 - Π(1 - poids)` plutôt qu'une moyenne : un seul terme fort doit suffire
    à faire remonter une offre (« systèmes embarqués » vaut 1.0 tout seul),
    tandis qu'une moyenne le diluerait. Plafonner à trois termes évite qu'une
    annonce bavarde, qui égrène du vocabulaire technique sans être pertinente,
    ne sature le score.
    """
    trouves = _mots_trouves(texte, termes)
    if not trouves:
        return 0.0, []
    meilleurs = sorted(trouves, key=lambda t: t[1], reverse=True)[:plafond_termes]
    complement = 1.0
    for _, poids in meilleurs:
        complement *= 1.0 - min(max(poids, 0.0), 1.0)
    return min(1.0 - complement, 1.0), [terme for terme, _ in meilleurs]


def calculer(offre: OffreNormalisee, config_matching) -> Score:
    """Calcule le score de pertinence d'une offre.

    La géographie **multiplie** la pertinence métier au lieu de s'y ajouter.
    Avec un modèle additif, toute offre située dans la bonne zone récoltait un
    socle de points sans aucun rapport avec le métier — « Facteur en
    alternance » à Marseille sortait devant des offres techniques lointaines.
    En multiplicatif, une pertinence métier nulle donne un score nul, où qu'elle
    soit ; et une offre pertinente hors zone reste visible, atténuée, jamais
    supprimée (§3.3).
    """
    scoring = config_matching.scoring
    zone: ResultatZone = classer(offre, config_matching.zones)

    intitule = normaliser(offre.intitule)
    description = normaliser(offre.description)

    exclusions = _mots_trouves(intitule, {t: 1.0 for t in scoring.mots_cles_exclusion})
    score_intitule, mots_intitule = _composante(intitule, scoring.mots_cles_metier)
    score_description, mots_description = _composante(description, scoring.mots_cles_metier)

    poids = scoring.poids
    pertinence = (poids.intitule * score_intitule + poids.description * score_description) / (
        poids.intitule + poids.description
    )
    valeur = pertinence * zone.poids

    raisons: list[str] = []
    if mots_intitule:
        raisons.append(f"intitulé : {', '.join(mots_intitule)}")
    if mots_description:
        raisons.append(f"description : {', '.join(mots_description)}")
    raisons.append(zone.raison)

    exclu = bool(exclusions)
    if exclu:
        termes = ", ".join(terme for terme, _ in exclusions)
        # Plafonné, pas annulé : l'offre reste consultable et l'exclusion reste
        # discutable. Un mot-clé mal choisi ne doit pas faire disparaître une
        # offre sans laisser de trace.
        valeur = min(valeur, scoring.plafond_si_exclusion)
        raisons.insert(0, f"exclusion : {termes}")

    if not offre.alternance and offre.nature_contrat:
        raisons.append(f"contrat : {offre.nature_contrat}")

    return Score(
        valeur=round(min(max(valeur, 0.0), 1.0), 4),
        zone=zone.zone,
        raisons=tuple(raisons),
        exclu=exclu,
    )
