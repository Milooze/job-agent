"""Moteur, sessions et sauvegarde de la base SQLite."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from job_agent.config import chemin_base
from job_agent.storage.models import Base

FORMAT_HORODATAGE_SAUVEGARDE = "%Y%m%d_%H%M%S"


def _activer_cles_etrangeres(connexion, _record) -> None:
    """SQLite n'applique pas les clés étrangères par défaut.

    Sans ce PRAGMA, une candidature pourrait référencer une offre inexistante
    sans que rien ne proteste.
    """
    if isinstance(connexion, sqlite3.Connection):
        curseur = connexion.cursor()
        curseur.execute("PRAGMA foreign_keys=ON")
        curseur.close()


def creer_moteur(chemin: Path | str | None = None, *, echo: bool = False) -> Engine:
    chemin = Path(chemin) if chemin is not None else chemin_base()
    if chemin != Path(":memory:"):
        chemin.parent.mkdir(parents=True, exist_ok=True)
    moteur = create_engine(f"sqlite+pysqlite:///{chemin}", echo=echo, future=True)
    event.listen(moteur, "connect", _activer_cles_etrangeres)
    return moteur


def creer_session_factory(moteur: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=moteur, expire_on_commit=False, future=True)


@contextmanager
def creer_session(moteur: Engine | None = None) -> Iterator[Session]:
    """Session transactionnelle : commit en sortie normale, rollback sur erreur."""
    moteur = moteur or creer_moteur()
    fabrique = creer_session_factory(moteur)
    session = fabrique()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def initialiser_base(moteur: Engine | None = None) -> Engine:
    """Crée les tables absentes.

    Destiné au démarrage à froid et aux tests. En exploitation, les évolutions
    de schéma passent par Alembic, pas par cette fonction.
    """
    moteur = moteur or creer_moteur()
    Base.metadata.create_all(moteur)
    return moteur


def sauvegarder_base(
    chemin: Path | str | None = None,
    *,
    repertoire_sauvegardes: Path | str | None = None,
) -> Path | None:
    """Copie la base avant une opération risquée (§11 : sauvegarde avant migration).

    Utilise l'API de sauvegarde de SQLite plutôt qu'une copie de fichier : une
    copie brute pendant une écriture produirait une archive corrompue.

    Retourne le chemin de la sauvegarde, ou `None` si la base n'existe pas
    encore (rien à sauvegarder n'est pas une erreur).
    """
    source = Path(chemin) if chemin is not None else chemin_base()
    if not source.is_file():
        return None

    destination_dir = (
        Path(repertoire_sauvegardes)
        if repertoire_sauvegardes is not None
        else source.parent / "backups"
    )
    destination_dir.mkdir(parents=True, exist_ok=True)

    horodatage = datetime.now(timezone.utc).strftime(FORMAT_HORODATAGE_SAUVEGARDE)
    destination = destination_dir / f"{source.stem}_{horodatage}{source.suffix}"

    # Suffixe incrémental si deux sauvegardes tombent dans la même seconde :
    # on n'écrase jamais une sauvegarde existante.
    compteur = 1
    while destination.exists():
        destination = destination_dir / f"{source.stem}_{horodatage}_{compteur}{source.suffix}"
        compteur += 1

    with sqlite3.connect(source) as src, sqlite3.connect(destination) as dst:
        src.backup(dst)
    return destination
