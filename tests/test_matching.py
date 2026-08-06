"""Dédoublonnage, géographie et scoring."""

from __future__ import annotations

import pytest

from job_agent.config import ConfigMatching, ConfigScoring, ConfigZones, PoidsScoring
from job_agent.matching import calculer, dedoublonner, empreinte, normaliser
from job_agent.matching.geo import Zone, classer
from job_agent.sources.base import OffreNormalisee


def offre(**kwargs) -> OffreNormalisee:
    base = {
        "source": "test",
        "identifiant_source": "1",
        "intitule": "Technicien",
        "description": "",
        "entreprise_nom": "ACME",
        "lieu_libelle": "13 - Marseille",
        "departement": "13",
    }
    return OffreNormalisee(**{**base, **kwargs})


@pytest.fixture
def matching() -> ConfigMatching:
    return ConfigMatching(
        zones=ConfigZones(priorite_1=["13", "83"], priorite_2=["31"], eliminatoires=["2A"]),
        scoring=ConfigScoring(
            poids=PoidsScoring(intitule=0.75, description=0.25),
            mots_cles_metier={
                "systeme embarque": 1.0,
                "electronique": 0.7,
                "capteur": 0.75,
                "automobile": 0.7,
            },
            mots_cles_exclusion=["vendeur", "commercial sedentaire", "cigarette"],
            plafond_si_exclusion=0.15,
        ),
    )


# ---------------------------------------------------------------------------
# Normalisation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("brut", "attendu"),
    [
        ("Électronique Embarquée", "electronique embarquee"),
        ("Commercial(e) Sédentaire", "commercial sedentaire"),
        ("Technicien(ne)", "technicien"),
        ("Alternant·e", "alternant"),
        ("  espaces   multiples ", "espaces multiples"),
    ],
)
def test_normalisation(brut: str, attendu: str) -> None:
    assert normaliser(brut) == attendu


# ---------------------------------------------------------------------------
# Dédoublonnage
# ---------------------------------------------------------------------------


def test_meme_offre_avec_mention_de_genre_differente() -> None:
    a = offre(intitule="Technicien électronique (H/F)")
    b = offre(intitule="Technicien électronique H/F", identifiant_source="2")
    assert empreinte(a) == empreinte(b)


def test_arrondissement_ignore() -> None:
    a = offre(lieu_libelle="13 - Marseille 7e Arrondissement", departement="13")
    b = offre(lieu_libelle="13 - Marseille 15e Arrondissement", departement="13")
    assert empreinte(a) == empreinte(b)


def test_entreprises_differentes_ne_sont_pas_des_doublons() -> None:
    assert empreinte(offre(entreprise_nom="ACME")) != empreinte(offre(entreprise_nom="AUTRE"))


def test_lieux_differents_ne_sont_pas_des_doublons() -> None:
    a = offre(lieu_libelle="13 - Marseille", departement="13")
    b = offre(lieu_libelle="83 - Toulon", departement="83")
    assert empreinte(a) != empreinte(b)


def test_dedoublonner_conserve_le_premier_et_l_ordre() -> None:
    lot = [
        offre(identifiant_source="1", intitule="Technicien (H/F)"),
        offre(identifiant_source="2", intitule="Technicien H/F"),
        offre(identifiant_source="3", intitule="Ingénieur"),
    ]
    retenues = dedoublonner(lot)
    assert [o.identifiant_source for o in retenues] == ["1", "3"]


def test_empreinte_stable() -> None:
    assert empreinte(offre()) == empreinte(offre())


# ---------------------------------------------------------------------------
# Géographie
# ---------------------------------------------------------------------------


def test_zones(matching: ConfigMatching) -> None:
    z = matching.zones
    assert classer(offre(departement="13"), z).zone is Zone.PRIORITE_1
    assert classer(offre(departement="31", lieu_libelle="31 - Toulouse"), z).zone is Zone.PRIORITE_2
    assert classer(offre(departement="75", lieu_libelle="75 - Paris"), z).zone is Zone.HORS_ZONE
    assert classer(offre(departement=None, lieu_libelle=None), z).zone is Zone.INCONNUE


def test_zone_eliminatoire_prime(matching: ConfigMatching) -> None:
    matching.zones.priorite_1.append("2A")
    assert classer(offre(departement="2A", lieu_libelle="2A - Ajaccio"), matching.zones).zone is Zone.ELIMINATOIRE


def test_zone_par_nom_de_lieu() -> None:
    zones = ConfigZones(priorite_1=["Bouches-du-Rhône"])
    resultat = classer(offre(lieu_libelle="Bouches-du-Rhône — Aix", departement=None), zones)
    assert resultat.zone is Zone.PRIORITE_1


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------


def test_un_terme_fort_suffit(matching: ConfigMatching) -> None:
    """Combinaison saturante : « systèmes embarqués » vaut 1.0 tout seul."""
    score = calculer(offre(intitule="Alternant systeme embarque"), matching)
    assert score.valeur >= 0.7


def test_plusieurs_termes_se_cumulent_sans_depasser_1(matching: ConfigMatching) -> None:
    un = calculer(offre(intitule="Technicien electronique"), matching).valeur
    deux = calculer(offre(intitule="Technicien electronique capteur"), matching).valeur
    assert deux > un
    assert deux <= 1.0


def test_offre_sans_aucun_terme_metier_score_zero(matching: ConfigMatching) -> None:
    """Cas réel : « Facteur en alternance » ne doit pas récolter de socle de points."""
    score = calculer(offre(intitule="Facteur en alternance", description="tournee postale"), matching)
    assert score.valeur == 0.0


def test_geographie_multiplie_et_n_ajoute_pas(matching: ConfigMatching) -> None:
    proche = calculer(offre(intitule="Technicien electronique", departement="13"), matching)
    loin = calculer(
        offre(intitule="Technicien electronique", departement="75", lieu_libelle="75 - Paris"),
        matching,
    )
    assert loin.zone is Zone.HORS_ZONE
    assert 0 < loin.valeur < proche.valeur, "atténué mais jamais supprimé (§3.3)"


def test_zone_eliminatoire_annule_le_score(matching: ConfigMatching) -> None:
    score = calculer(
        offre(intitule="Alternant systeme embarque", departement="2A", lieu_libelle="2A - Ajaccio"),
        matching,
    )
    assert score.valeur == 0.0


def test_intitule_pese_plus_que_description(matching: ConfigMatching) -> None:
    dans_titre = calculer(offre(intitule="Technicien electronique", description=""), matching)
    dans_texte = calculer(offre(intitule="Technicien", description="electronique"), matching)
    assert dans_titre.valeur > dans_texte.valeur


def test_exclusion_plafonne_sans_supprimer(matching: ConfigMatching) -> None:
    score = calculer(offre(intitule="Vendeur en cigarettes electroniques"), matching)
    assert score.exclu is True
    assert score.valeur <= 0.15
    assert any("exclusion" in r for r in score.raisons)


def test_exclusion_resiste_a_l_ecriture_inclusive(matching: ConfigMatching) -> None:
    """Cas réel : « Commercial(e) Sédentaire en Alternance »."""
    score = calculer(offre(intitule="Commercial(e) Sedentaire en Alternance"), matching)
    assert score.exclu is True


def test_exclusion_ne_porte_que_sur_l_intitule(matching: ConfigMatching) -> None:
    score = calculer(
        offre(intitule="Technicien electronique", description="en lien avec le vendeur"), matching
    )
    assert score.exclu is False


def test_score_porte_ses_raisons(matching: ConfigMatching) -> None:
    score = calculer(offre(intitule="Technicien electronique"), matching)
    assert score.raisons
    assert any("intitulé" in r for r in score.raisons)
    assert any("priorité 1" in r for r in score.raisons)


def test_score_borne(matching: ConfigMatching) -> None:
    score = calculer(
        offre(
            intitule="systeme embarque electronique capteur automobile",
            description="systeme embarque electronique capteur automobile",
        ),
        matching,
    )
    assert 0.0 <= score.valeur <= 1.0


def test_frontieres_de_mots(matching: ConfigMatching) -> None:
    """Un terme court ne doit pas matcher comme sous-chaîne d'un mot plus long.

    Sans frontières de mots, « cap » matcherait « capteur » et « ret »
    matcherait « retraite ».
    """
    matching.scoring.mots_cles_metier.clear()
    matching.scoring.mots_cles_metier["cap"] = 1.0

    accidentel = calculer(offre(intitule="Technicien capteur", description=""), matching)
    assert accidentel.valeur == 0.0, "« cap » ne doit pas matcher dans « capteur »"

    reel = calculer(offre(intitule="Technicien cap", description=""), matching)
    assert reel.valeur > 0.0, "« cap » comme mot entier doit matcher"
