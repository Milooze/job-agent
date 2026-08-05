from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml
from sqlalchemy.orm import Session

from job_agent.storage.db import creer_moteur, creer_session_factory
from job_agent.storage.models import Base, Candidature, Contact, Entreprise, Offre

RACINE = Path(__file__).resolve().parents[1]


@pytest.fixture
def config_valide() -> dict:
    """Configuration minimale valide, servant de base aux cas d'erreur."""
    return yaml.safe_load((RACINE / "config.yaml").read_text(encoding="utf-8"))


@pytest.fixture
def ecrire_config(tmp_path: Path):
    def _ecrire(donnees: dict) -> Path:
        chemin = tmp_path / "config.yaml"
        chemin.write_text(yaml.safe_dump(donnees, allow_unicode=True), encoding="utf-8")
        return chemin

    return _ecrire


@pytest.fixture
def session(tmp_path: Path) -> Session:
    """Session sur une base SQLite jetable, clés étrangères actives."""
    moteur = creer_moteur(tmp_path / "test.db")
    Base.metadata.create_all(moteur)
    fabrique = creer_session_factory(moteur)
    with fabrique() as s:
        yield s


@pytest.fixture
def entreprise(session: Session) -> Entreprise:
    e = Entreprise(nom="ORECA", secteur="Sport automobile", ville="Signes", priorite="haute")
    session.add(e)
    session.commit()
    return e


@pytest.fixture
def offre(session: Session, entreprise: Entreprise) -> Offre:
    o = Offre(
        entreprise_id=entreprise.id,
        intitule="Alternant ingénieur systèmes embarqués",
        source="france_travail",
        hash_dedup="hash-test-1",
        lieu="Signes",
    )
    session.add(o)
    session.commit()
    return o


@pytest.fixture
def contact(session: Session, entreprise: Entreprise) -> Contact:
    c = Contact(
        entreprise_id=entreprise.id,
        email="recrutement@exemple.test",
        source_email="page contact du site",
    )
    session.add(c)
    session.commit()
    return c


@pytest.fixture
def candidature(session: Session, offre: Offre) -> Candidature:
    c = Candidature(offre_id=offre.id)
    session.add(c)
    session.commit()
    return c


@pytest.fixture
def hier() -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=1)
