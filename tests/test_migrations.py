"""Les migrations Alembic doivent produire exactement le schéma des modèles.

Sans ce test, une colonne ajoutée dans `models.py` sans migration
correspondante ne se verrait qu'en production, au premier plantage.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config as AlembicConfig
from sqlalchemy import create_engine, inspect

from job_agent.storage.models import Base

RACINE = Path(__file__).resolve().parents[1]


@pytest.fixture
def base_migree(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Base neuve sur laquelle `alembic upgrade head` a été appliqué."""
    cible = tmp_path / "migree.db"
    monkeypatch.setenv("JOB_AGENT_DB_PATH", str(cible))

    cfg = AlembicConfig(str(RACINE / "alembic.ini"))
    cfg.set_main_option("script_location", str(RACINE / "migrations"))
    command.upgrade(cfg, "head")
    return cible


def _schema(url: str) -> dict[str, set[str]]:
    inspecteur = inspect(create_engine(url))
    return {
        table: {colonne["name"] for colonne in inspecteur.get_columns(table)}
        for table in inspecteur.get_table_names()
        if table != "alembic_version"
    }


def test_migration_et_modeles_produisent_le_meme_schema(
    base_migree: Path, tmp_path: Path
) -> None:
    reference_db = tmp_path / "reference.db"
    moteur_reference = create_engine(f"sqlite+pysqlite:///{reference_db}")
    Base.metadata.create_all(moteur_reference)

    depuis_migration = _schema(f"sqlite+pysqlite:///{base_migree}")
    depuis_modeles = _schema(f"sqlite+pysqlite:///{reference_db}")

    assert set(depuis_migration) == set(depuis_modeles), "tables divergentes"
    for table in sorted(depuis_modeles):
        assert depuis_migration[table] == depuis_modeles[table], (
            f"colonnes divergentes sur `{table}` — migration manquante ?"
        )


def test_toutes_les_tables_attendues_sont_presentes(base_migree: Path) -> None:
    attendues = {"entreprise", "contact", "offre", "candidature", "relance", "evenement"}
    assert attendues <= set(_schema(f"sqlite+pysqlite:///{base_migree}"))


def test_migration_cree_une_sauvegarde_si_base_existante(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """§11 : sauvegarde automatique avant chaque migration."""
    cible = tmp_path / "existante.db"
    monkeypatch.setenv("JOB_AGENT_DB_PATH", str(cible))

    cfg = AlembicConfig(str(RACINE / "alembic.ini"))
    cfg.set_main_option("script_location", str(RACINE / "migrations"))

    command.upgrade(cfg, "head")          # crée la base
    sauvegardes_avant = list((tmp_path / "backups").glob("*.db"))
    command.upgrade(cfg, "head")          # seconde passe : base déjà là
    sauvegardes_apres = list((tmp_path / "backups").glob("*.db"))

    assert len(sauvegardes_apres) > len(sauvegardes_avant)
