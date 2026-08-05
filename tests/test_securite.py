"""Coupe-circuit d'envoi (§9)."""

from __future__ import annotations

from pathlib import Path

import pytest

from job_agent import securite


def test_pas_de_verrou_au_depart(tmp_path: Path) -> None:
    assert securite.envois_suspendus(tmp_path) is False
    securite.exiger_envois_autorises(tmp_path)  # ne lève pas


def test_suspendre_puis_reprendre(tmp_path: Path) -> None:
    verrou = securite.suspendre_envois("test", repertoire=tmp_path)
    assert verrou.is_file()
    assert securite.envois_suspendus(tmp_path) is True

    assert securite.reprendre_envois(tmp_path) is True
    assert securite.envois_suspendus(tmp_path) is False
    assert securite.reprendre_envois(tmp_path) is False, "second appel : rien à lever"


def test_exiger_envois_autorises_leve_si_verrou(tmp_path: Path) -> None:
    securite.suspendre_envois(repertoire=tmp_path)
    with pytest.raises(securite.EnvoisSuspendus, match="job-agent reprendre"):
        securite.exiger_envois_autorises(tmp_path)


def test_motif_conserve(tmp_path: Path) -> None:
    securite.suspendre_envois("erreur de nom d'entreprise repérée", repertoire=tmp_path)
    motif = securite.motif_suspension(tmp_path)
    assert motif is not None
    assert "erreur de nom d'entreprise repérée" in motif
    assert "suspendu_le:" in motif


def test_suspension_idempotente(tmp_path: Path) -> None:
    securite.suspendre_envois("premier", repertoire=tmp_path)
    securite.suspendre_envois("second", repertoire=tmp_path)
    assert securite.envois_suspendus(tmp_path) is True
    assert "second" in (securite.motif_suspension(tmp_path) or "")


def test_verrou_cree_le_repertoire_absent(tmp_path: Path) -> None:
    cible = tmp_path / "pas" / "encore" / "la"
    securite.suspendre_envois(repertoire=cible)
    assert securite.envois_suspendus(cible) is True
