"""CLI : `--help` fonctionne, et aucune commande non livrée ne réussit en silence."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from job_agent.cli import CODE_NON_IMPLEMENTE, app

runner = CliRunner()

COMMANDES_A_VENIR = ["generate", "review", "send", "check", "report"]


def test_help() -> None:
    resultat = runner.invoke(app, ["--help"])
    assert resultat.exit_code == 0
    for commande in [*COMMANDES_A_VENIR, "config", "statut", "stop", "reprendre", "db", "search"]:
        assert commande in resultat.stdout


def test_search_sans_source_active_echoue(tmp_path: Path, config_valide, ecrire_config) -> None:
    """Aucun appel réseau : la commande doit s'arrêter avant d'instancier une source."""
    config_valide["sources"]["france_travail"]["active"] = False
    resultat = runner.invoke(app, ["search", "--chemin", str(ecrire_config(config_valide))])
    assert resultat.exit_code == 1
    assert "Aucune source active" in resultat.output


def test_offres_sans_base(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("JOB_AGENT_DB_PATH", str(tmp_path / "absente.db"))
    resultat = runner.invoke(app, ["offres"])
    assert resultat.exit_code == 1


def test_version() -> None:
    resultat = runner.invoke(app, ["version"])
    assert resultat.exit_code == 0
    assert "job-agent" in resultat.stdout


@pytest.mark.parametrize("commande", COMMANDES_A_VENIR)
def test_commandes_a_venir_echouent_explicitement(commande: str) -> None:
    """Une commande qui ne fait rien en silence est pire que pas de commande."""
    resultat = runner.invoke(app, [commande])
    assert resultat.exit_code == CODE_NON_IMPLEMENTE
    assert "Non implémenté" in resultat.output


def test_config_valide() -> None:
    racine = Path(__file__).resolve().parents[1]
    resultat = runner.invoke(app, ["config", "--chemin", str(racine / "config.yaml")])
    assert resultat.exit_code == 0
    assert "valide" in resultat.stdout
    assert "DRY-RUN" in resultat.stdout


def test_config_absente(tmp_path: Path) -> None:
    resultat = runner.invoke(app, ["config", "--chemin", str(tmp_path / "rien.yaml")])
    assert resultat.exit_code == 1


def test_config_invalide_liste_les_erreurs(tmp_path: Path, config_valide, ecrire_config) -> None:
    config_valide["relance"]["delais_jours"] = [21, 8]
    chemin = ecrire_config(config_valide)
    resultat = runner.invoke(app, ["config", "--chemin", str(chemin)])
    assert resultat.exit_code == 1
    assert "Configuration invalide" in resultat.output


def test_coupe_circuit_bout_en_bout(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    racine = Path(__file__).resolve().parents[1]
    (tmp_path / "config.yaml").write_text(
        (racine / "config.yaml").read_text(encoding="utf-8"), encoding="utf-8"
    )

    assert runner.invoke(app, ["stop", "--motif", "test"]).exit_code == 0
    assert (tmp_path / "data" / "ARRET_ENVOIS").is_file()

    statut = runner.invoke(app, ["statut"])
    assert "SUSPENDUS" in statut.stdout

    assert runner.invoke(app, ["reprendre", "--oui"]).exit_code == 0
    assert not (tmp_path / "data" / "ARRET_ENVOIS").exists()


def test_db_init_puis_statut(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("JOB_AGENT_DB_PATH", str(tmp_path / "data" / "candidatures.db"))
    racine = Path(__file__).resolve().parents[1]
    (tmp_path / "config.yaml").write_text(
        (racine / "config.yaml").read_text(encoding="utf-8"), encoding="utf-8"
    )

    resultat = runner.invoke(app, ["db", "init"])
    assert resultat.exit_code == 0
    assert (tmp_path / "data" / "candidatures.db").is_file()

    statut = runner.invoke(app, ["statut"])
    assert statut.exit_code == 0
    assert "candidatures: 0" in statut.stdout


def test_db_backup_sans_base(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("JOB_AGENT_DB_PATH", str(tmp_path / "data" / "absente.db"))
    resultat = runner.invoke(app, ["db", "backup"])
    assert resultat.exit_code == 1
