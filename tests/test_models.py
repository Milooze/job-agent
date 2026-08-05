"""Contraintes d'intégrité du schéma (§6, §13)."""

from __future__ import annotations

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from job_agent.storage.models import (
    Candidature,
    CanalCandidature,
    Contact,
    Entreprise,
    Offre,
    Relance,
    StatutOffre,
    StatutRelance,
    maintenant,
)


def test_nom_entreprise_unique(session: Session, entreprise: Entreprise) -> None:
    session.add(Entreprise(nom=entreprise.nom))
    with pytest.raises(IntegrityError):
        session.commit()


def test_hash_dedup_unique(session: Session, offre: Offre) -> None:
    """Deux sources qui remontent la même offre ne doivent pas produire deux candidatures."""
    session.add(
        Offre(
            entreprise_id=offre.entreprise_id,
            intitule="Même offre vue ailleurs",
            source="la_bonne_alternance",
            hash_dedup=offre.hash_dedup,
        )
    )
    with pytest.raises(IntegrityError):
        session.commit()


def test_cles_etrangeres_appliquees(session: Session) -> None:
    """SQLite ignore les clés étrangères sans PRAGMA : on vérifie qu'il est bien posé."""
    session.add(Candidature(offre_id=999_999))
    with pytest.raises(IntegrityError):
        session.commit()


def test_source_email_obligatoire(session: Session, entreprise: Entreprise) -> None:
    """§6 : une adresse dont l'origine n'est pas traçable n'est pas utilisée."""
    session.add(Contact(entreprise_id=entreprise.id, email="x@exemple.test"))
    with pytest.raises(IntegrityError):
        session.commit()


def test_contact_unique_par_entreprise(session: Session, contact: Contact) -> None:
    session.add(
        Contact(
            entreprise_id=contact.entreprise_id,
            email=contact.email,
            source_email="saisie manuelle",
        )
    )
    with pytest.raises(IntegrityError):
        session.commit()


def test_numero_de_relance_unique_par_candidature(
    session: Session, candidature: Candidature
) -> None:
    for _ in range(2):
        session.add(
            Relance(candidature_id=candidature.id, numero=1, date_prevue=maintenant())
        )
    with pytest.raises(IntegrityError):
        session.commit()


def test_valeurs_par_defaut(session: Session, candidature: Candidature, offre: Offre) -> None:
    assert candidature.canal is CanalCandidature.EMAIL
    assert offre.statut is StatutOffre.DETECTEE
    relance = Relance(candidature_id=candidature.id, numero=1, date_prevue=maintenant())
    session.add(relance)
    session.commit()
    assert relance.statut is StatutRelance.PLANIFIEE


def test_entreprise_non_blacklistee_par_defaut(entreprise: Entreprise) -> None:
    assert entreprise.statut_blacklist is False


def test_hors_zone_est_un_statut_a_part_entiere() -> None:
    """§3.3 : une offre hors zone est signalée, pas écartée."""
    assert StatutOffre.HORS_ZONE.value == "hors_zone"
    assert StatutOffre.HORS_ZONE is not StatutOffre.ECARTEE


def test_horodatages_conscients_du_fuseau(candidature: Candidature) -> None:
    assert candidature.date_creation.tzinfo is not None
