"""La configuration doit échouer bruyamment, au chargement, jamais à l'usage."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from job_agent.config import charger_config, chemin_base


def test_config_du_depot_est_valide() -> None:
    cfg = charger_config(Path(__file__).resolve().parents[1] / "config.yaml")
    assert cfg.envoi.dry_run is True, "le dépôt doit livrer le dry-run activé (§9)"
    assert cfg.relance.nombre_max == 2
    assert cfg.relance.delais_jours == [8, 21]


def test_fichier_absent(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        charger_config(tmp_path / "inexistant.yaml")


def test_delai_min_superieur_au_max(config_valide, ecrire_config) -> None:
    config_valide["envoi"]["delai_min_minutes"] = 10
    config_valide["envoi"]["delai_max_minutes"] = 3
    with pytest.raises(ValidationError, match="delai_min_minutes"):
        charger_config(ecrire_config(config_valide))


def test_pas_assez_de_delais_pour_le_nombre_de_relances(config_valide, ecrire_config) -> None:
    config_valide["relance"]["nombre_max"] = 3
    config_valide["relance"]["delais_jours"] = [8, 21]
    with pytest.raises(ValidationError, match="n'aurait pas d'échéance"):
        charger_config(ecrire_config(config_valide))


def test_delais_non_croissants(config_valide, ecrire_config) -> None:
    config_valide["relance"]["delais_jours"] = [21, 8]
    with pytest.raises(ValidationError, match="strictement croissant"):
        charger_config(ecrire_config(config_valide))


def test_jour_inconnu(config_valide, ecrire_config) -> None:
    config_valide["envoi"]["jours_autorises"] = ["mardi", "mardii"]
    with pytest.raises(ValidationError, match="jours inconnus"):
        charger_config(ecrire_config(config_valide))


def test_jours_autorises_vide(config_valide, ecrire_config) -> None:
    config_valide["envoi"]["jours_autorises"] = []
    with pytest.raises(ValidationError, match="aucun envoi ne partirait"):
        charger_config(ecrire_config(config_valide))


def test_creneau_inverse(config_valide, ecrire_config) -> None:
    config_valide["envoi"]["creneaux"] = [{"debut": "16:00", "fin": "09:00"}]
    with pytest.raises(ValidationError, match="créneau invalide"):
        charger_config(ecrire_config(config_valide))


def test_objet_sans_poste(config_valide, ecrire_config) -> None:
    config_valide["envoi"]["format_objet"] = "Candidature — {nom}"
    with pytest.raises(ValidationError, match=r"\{poste\}"):
        charger_config(ecrire_config(config_valide))


def test_verification_factuelle_non_desactivable(config_valide, ecrire_config) -> None:
    """§7.1 : la vérification factuelle n'est pas un réglage."""
    config_valide["generation"]["verification_factuelle"] = False
    with pytest.raises(ValidationError, match="ne peut pas être désactivée"):
        charger_config(ecrire_config(config_valide))


def test_zone_a_la_fois_acceptee_et_eliminatoire(config_valide, ecrire_config) -> None:
    config_valide["matching"]["zones"]["priorite_2"] = ["Corse"]
    config_valide["matching"]["zones"]["eliminatoires"] = ["corse"]
    with pytest.raises(ValidationError, match="à la fois acceptées et éliminatoires"):
        charger_config(ecrire_config(config_valide))


def test_cle_inconnue_rejetee(config_valide, ecrire_config) -> None:
    """Une faute de frappe ne doit pas être avalée en silence."""
    config_valide["envoi"]["quota_journalie"] = 25
    with pytest.raises(ValidationError):
        charger_config(ecrire_config(config_valide))


def test_quota_journalier_nul(config_valide, ecrire_config) -> None:
    config_valide["envoi"]["quota_journalier"] = 0
    with pytest.raises(ValidationError):
        charger_config(ecrire_config(config_valide))


def test_jours_autorises_iso(config_valide, ecrire_config) -> None:
    cfg = charger_config(ecrire_config(config_valide))
    assert cfg.envoi.jours_autorises_iso == {2, 3, 4}  # mardi, mercredi, jeudi


def test_chemin_base_par_defaut() -> None:
    assert chemin_base({}) == Path("data") / "candidatures.db"


def test_chemin_base_surchargee() -> None:
    assert chemin_base({"JOB_AGENT_DB_PATH": "/tmp/x.db"}) == Path("/tmp/x.db")


def test_chemin_base_vide_retombe_sur_le_defaut() -> None:
    assert chemin_base({"JOB_AGENT_DB_PATH": "   "}) == Path("data") / "candidatures.db"
