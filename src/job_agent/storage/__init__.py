"""Persistance : modèles, session et migrations."""

from job_agent.storage.db import creer_session, initialiser_base, sauvegarder_base
from job_agent.storage.models import (
    Base,
    Candidature,
    Contact,
    Entreprise,
    Evenement,
    Offre,
    Relance,
    StatutCandidature,
    TransitionInterdite,
)

__all__ = [
    "Base",
    "Candidature",
    "Contact",
    "Entreprise",
    "Evenement",
    "Offre",
    "Relance",
    "StatutCandidature",
    "TransitionInterdite",
    "creer_session",
    "initialiser_base",
    "sauvegarder_base",
]
