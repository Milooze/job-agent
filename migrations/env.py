"""Environnement Alembic.

Deux particularités par rapport au gabarit standard :

1. L'URL de la base vient de `job_agent.config.chemin_base()`, pas de
   `alembic.ini` : un seul endroit décide où vit la base.
2. **La base est sauvegardée avant toute migration** (§11 du cahier des
   charges). Ce n'est pas une commodité : une migration ratée sur un historique
   de candidatures qu'on ne peut pas reconstituer serait une perte sèche.
"""

from __future__ import annotations

import sys
from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlalchemy import engine_from_config, pool

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))

from job_agent.config import chemin_base  # noqa: E402
from job_agent.storage.db import sauvegarder_base  # noqa: E402
from job_agent.storage.models import Base  # noqa: E402

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

_BASE = chemin_base()
config.set_main_option("sqlalchemy.url", f"sqlite+pysqlite:///{_BASE}")


def _sauvegarde_prealable() -> None:
    sauvegarde = sauvegarder_base(_BASE)
    if sauvegarde is not None:
        print(f"[alembic] sauvegarde préalable : {sauvegarde}")


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    _sauvegarde_prealable()

    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            # SQLite ne sait pas ALTER une colonne : sans le mode batch, la
            # moindre modification de colonne ferait échouer la migration.
            render_as_batch=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
