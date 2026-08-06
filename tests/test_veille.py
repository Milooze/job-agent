"""Pipeline de veille : collecte, persistance, idempotence."""

from __future__ import annotations

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from job_agent import veille
from job_agent.config import Config
from job_agent.sources.base import CriteresRecherche, ErreurSource, OffreNormalisee
from job_agent.storage.models import Contact, Entreprise, Offre, StatutOffre


def offre(**kwargs) -> OffreNormalisee:
    base = {
        "source": "test",
        "identifiant_source": "1",
        "intitule": "Alternant systeme embarque",
        "description": "conception de bancs de test",
        "entreprise_nom": "ORECA",
        "lieu_libelle": "83 - Signes",
        "departement": "83",
    }
    return OffreNormalisee(**{**base, **kwargs})


class SourceFactice:
    nom = "france_travail"

    def __init__(self, offres: list[OffreNormalisee] | None = None, erreur: Exception | None = None):
        self._offres = offres or []
        self._erreur = erreur
        self.appels: list[CriteresRecherche] = []

    def chercher(self, criteres: CriteresRecherche) -> list[OffreNormalisee]:
        self.appels.append(criteres)
        if self._erreur:
            raise self._erreur
        return list(self._offres)


@pytest.fixture
def config() -> Config:
    from job_agent.config import charger_config
    from pathlib import Path

    return charger_config(Path(__file__).resolve().parents[1] / "config.yaml")


# ---------------------------------------------------------------------------
# Enregistrement
# ---------------------------------------------------------------------------


def test_offre_enregistree(session: Session, config: Config) -> None:
    rapport = veille.enregistrer(session, [offre()], config)
    assert rapport.nouvelles == 1
    ligne = session.scalar(select(Offre))
    assert ligne is not None
    assert ligne.identifiant_source == "1"
    assert ligne.score_pertinence and ligne.score_pertinence > 0.5
    assert ligne.score_raisons, "le détail du score doit être conservé"


def test_relance_de_la_veille_ne_duplique_pas(session: Session, config: Config) -> None:
    veille.enregistrer(session, [offre()], config)
    rapport = veille.enregistrer(session, [offre()], config)
    assert rapport.nouvelles == 0
    assert rapport.deja_connues == 1
    assert session.scalar(select(func.count()).select_from(Offre)) == 1


def test_score_recalcule_sur_offre_connue(session: Session, config: Config) -> None:
    veille.enregistrer(session, [offre()], config)
    config.matching.scoring.mots_cles_metier.clear()
    veille.enregistrer(session, [offre()], config)
    assert (session.scalar(select(Offre)).score_pertinence or 0) == 0.0


def test_doublons_dans_le_meme_lot(session: Session, config: Config) -> None:
    lot = [
        offre(identifiant_source="1", intitule="Technicien electronique (H/F)"),
        offre(identifiant_source="2", intitule="Technicien electronique H/F"),
    ]
    rapport = veille.enregistrer(session, lot, config)
    assert rapport.doublons_ecartes == 1
    assert rapport.nouvelles == 1


def test_entreprise_reutilisee(session: Session, config: Config) -> None:
    veille.enregistrer(
        session,
        [offre(identifiant_source="1", intitule="A"), offre(identifiant_source="2", intitule="B")],
        config,
    )
    assert session.scalar(select(func.count()).select_from(Entreprise)) == 1


def test_entreprise_sans_nom(session: Session, config: Config) -> None:
    veille.enregistrer(session, [offre(entreprise_nom=None)], config)
    assert session.scalar(select(Entreprise)).nom == "Entreprise non renseignée"


# ---------------------------------------------------------------------------
# §3.3 — hors zone signalée, pas écartée
# ---------------------------------------------------------------------------


def test_hors_zone_conservee_et_signalee(session: Session, config: Config) -> None:
    rapport = veille.enregistrer(
        session,
        [offre(departement="75", lieu_libelle="75 - Paris")],
        config,
    )
    assert rapport.hors_zone == 1
    assert rapport.nouvelles == 1, "l'offre est conservée"
    assert session.scalar(select(Offre)).statut is StatutOffre.HORS_ZONE


def test_offre_exclue_est_conservee(session: Session, config: Config) -> None:
    rapport = veille.enregistrer(
        session, [offre(intitule="Vendeur en cigarettes electroniques")], config
    )
    assert rapport.exclues == 1
    assert session.scalar(select(func.count()).select_from(Offre)) == 1


# ---------------------------------------------------------------------------
# §6 — traçabilité des adresses
# ---------------------------------------------------------------------------


def test_aucun_contact_sans_adresse_exploitable(session: Session, config: Config) -> None:
    veille.enregistrer(session, [offre(contact_email=None, source_email=None)], config)
    assert session.scalar(select(func.count()).select_from(Contact)) == 0


def test_contact_cree_avec_son_origine(session: Session, config: Config) -> None:
    rapport = veille.enregistrer(
        session,
        [offre(contact_email="rh@exemple.fr", source_email="offre France Travail")],
        config,
    )
    assert rapport.avec_email == 1
    contact = session.scalar(select(Contact))
    assert contact is not None
    assert contact.source_email == "offre France Travail"


def test_contact_non_duplique(session: Session, config: Config) -> None:
    for i in ("1", "2"):
        veille.enregistrer(
            session,
            [offre(identifiant_source=i, intitule=f"Poste {i}",
                   contact_email="rh@exemple.fr", source_email="offre France Travail")],
            config,
        )
    assert session.scalar(select(func.count()).select_from(Contact)) == 1


def test_compteur_a_traiter_a_la_main(session: Session, config: Config) -> None:
    """France Travail ne fournit quasiment jamais d'adresse : file « formulaire »."""
    rapport = veille.enregistrer(
        session,
        [offre(identifiant_source="1", intitule="A"), offre(identifiant_source="2", intitule="B")],
        config,
    )
    assert rapport.avec_email == 0
    assert rapport.a_traiter_a_la_main == 2


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------


def test_criteres_issus_de_la_configuration(session: Session, config: Config) -> None:
    source = SourceFactice([offre()])
    veille.executer(session, [source], config)
    criteres = source.appels[0]
    assert criteres.departements == ("13", "83")
    assert criteres.natures_contrat == ("E2", "FS")


def test_source_en_echec_n_interrompt_pas_les_autres(session: Session, config: Config) -> None:
    en_panne = SourceFactice(erreur=ErreurSource("france_travail", "API indisponible"))
    rapport = veille.executer(session, [en_panne], config)
    assert rapport.erreurs and "API indisponible" in rapport.erreurs[0]
    assert rapport.nouvelles == 0


def test_erreur_inattendue_capturee(session: Session, config: Config) -> None:
    cassee = SourceFactice(erreur=ValueError("boum"))
    rapport = veille.executer(session, [cassee], config)
    assert rapport.erreurs and "boum" in rapport.erreurs[0]


def test_sources_actives_respecte_la_configuration(config: Config, monkeypatch) -> None:
    monkeypatch.setenv("FRANCE_TRAVAIL_CLIENT_ID", "x")
    monkeypatch.setenv("FRANCE_TRAVAIL_CLIENT_SECRET", "y")
    assert [s.nom for s in veille.sources_actives(config)] == ["france_travail"]

    config.sources.france_travail.active = False
    assert veille.sources_actives(config) == []
