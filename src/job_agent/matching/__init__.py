"""Pertinence : dédoublonnage, géographie, scoring."""

from job_agent.matching.dedup import dedoublonner, empreinte
from job_agent.matching.geo import POIDS_ZONE, Zone, classer, normaliser
from job_agent.matching.scoring import Score, calculer

__all__ = [
    "POIDS_ZONE",
    "Score",
    "Zone",
    "calculer",
    "classer",
    "dedoublonner",
    "empreinte",
    "normaliser",
]
