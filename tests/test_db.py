"""Sauvegarde de la base (§11 : sauvegarde automatique avant chaque migration)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from sqlalchemy.orm import Session

from job_agent.storage.db import creer_moteur, creer_session, initialiser_base, sauvegarder_base
from job_agent.storage.models import Entreprise


def test_sauvegarde_absente_si_pas_de_base(tmp_path: Path) -> None:
    """Rien à sauvegarder n'est pas une erreur."""
    assert sauvegarder_base(tmp_path / "inexistante.db") is None


def test_sauvegarde_contient_les_donnees(tmp_path: Path) -> None:
    base = tmp_path / "candidatures.db"
    moteur = initialiser_base(creer_moteur(base))
    with creer_session(moteur) as session:
        session.add(Entreprise(nom="ORECA"))

    sauvegarde = sauvegarder_base(base)
    assert sauvegarde is not None and sauvegarde.is_file()
    assert sauvegarde.parent == base.parent / "backups"

    with sqlite3.connect(sauvegarde) as conn:
        noms = [ligne[0] for ligne in conn.execute("SELECT nom FROM entreprise")]
    assert noms == ["ORECA"]


def test_sauvegardes_successives_ne_s_ecrasent_pas(tmp_path: Path) -> None:
    base = tmp_path / "candidatures.db"
    initialiser_base(creer_moteur(base))
    premiere = sauvegarder_base(base)
    seconde = sauvegarder_base(base)
    assert premiere != seconde
    assert premiere.is_file() and seconde.is_file()


def test_repertoire_de_sauvegarde_personnalise(tmp_path: Path) -> None:
    base = tmp_path / "candidatures.db"
    initialiser_base(creer_moteur(base))
    cible = tmp_path / "ailleurs"
    sauvegarde = sauvegarder_base(base, repertoire_sauvegardes=cible)
    assert sauvegarde is not None and sauvegarde.parent == cible


def test_rollback_sur_erreur(tmp_path: Path) -> None:
    """Une exception dans le bloc ne doit rien laisser en base."""
    base = tmp_path / "candidatures.db"
    moteur = initialiser_base(creer_moteur(base))

    class Boum(RuntimeError):
        pass

    try:
        with creer_session(moteur) as session:
            session.add(Entreprise(nom="Fantôme"))
            raise Boum
    except Boum:
        pass

    with creer_session(moteur) as session:
        assert session.query(Entreprise).count() == 0


def test_session_commit_en_sortie_normale(tmp_path: Path) -> None:
    moteur = initialiser_base(creer_moteur(tmp_path / "c.db"))
    with creer_session(moteur) as session:
        session.add(Entreprise(nom="ORECA"))
    with creer_session(moteur) as session:
        assert session.query(Entreprise).count() == 1
