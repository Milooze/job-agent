"""Connecteur France Travail — aucun appel réseau (transport httpx simulé).

Les comportements testés ici ont été observés en conditions réelles le
2026-08-05 ; la fixture `france_travail_search.json` est une capture d'offres
authentiques.
"""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest

from job_agent.sources.base import CriteresRecherche, ErreurSource, email_exploitable
from job_agent.sources.france_travail import NATURES_ALTERNANCE, SourceFranceTravail

FIXTURE = Path(__file__).parent / "fixtures" / "france_travail_search.json"
OFFRES_BRUTES = json.loads(FIXTURE.read_text(encoding="utf-8"))["resultats"]


def _transport(gestionnaire) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(gestionnaire))


def _jeton_ok(requete: httpx.Request) -> httpx.Response:
    return httpx.Response(
        200, json={"access_token": "jeton-test", "expires_in": 1499, "scope": "..."}
    )


def _source(gestionnaire) -> SourceFranceTravail:
    return SourceFranceTravail("id-test", "secret-test", client_http=_transport(gestionnaire))


# ---------------------------------------------------------------------------
# Garde-fous d'instanciation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(("cid", "secret"), [("", "s"), ("i", ""), ("", "")])
def test_identifiants_manquants(cid: str, secret: str) -> None:
    with pytest.raises(ErreurSource, match="identifiants absents"):
        SourceFranceTravail(cid, secret)


# ---------------------------------------------------------------------------
# Validation des adresses e-mail
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "valeur",
    [
        "Pour postuler, utiliser le lien suivant : https://candidat.francetravail.fr/x",
        "voir annonce",
        "",
        None,
        "pas-une-adresse",
        "a@b",
        "deux@adresses.fr, autre@x.fr",
    ],
)
def test_courriel_non_exploitable(valeur) -> None:
    """Cas réel : `contact.courriel` contient une phrase, pas une adresse."""
    assert email_exploitable(valeur) is None


@pytest.mark.parametrize(
    "valeur", ["recrutement@exemple.fr", "  prenom.nom@sous.domaine.com  "]
)
def test_courriel_exploitable(valeur: str) -> None:
    assert email_exploitable(valeur) == valeur.strip()


# ---------------------------------------------------------------------------
# Codes de retour de l'API
# ---------------------------------------------------------------------------


def test_204_signifie_aucun_resultat() -> None:
    """204 No Content avec corps vide : `.json()` lèverait une exception."""

    def gestionnaire(requete: httpx.Request) -> httpx.Response:
        if "access_token" in str(requete.url):
            return _jeton_ok(requete)
        return httpx.Response(204, headers={"Content-Range": "*/0"})

    assert _source(gestionnaire).chercher(CriteresRecherche()) == []


def test_206_est_un_succes() -> None:
    def gestionnaire(requete: httpx.Request) -> httpx.Response:
        if "access_token" in str(requete.url):
            return _jeton_ok(requete)
        return httpx.Response(
            206,
            json={"resultats": OFFRES_BRUTES[:3]},
            headers={"Content-Range": "offres 0-2/3"},
        )

    offres = _source(gestionnaire).chercher(
        CriteresRecherche(natures_contrat=("E2",), limite=3)
    )
    assert len(offres) == 3


def test_429_est_signale_comme_quota() -> None:
    def gestionnaire(requete: httpx.Request) -> httpx.Response:
        if "access_token" in str(requete.url):
            return _jeton_ok(requete)
        return httpx.Response(429)

    with pytest.raises(ErreurSource, match="quota"):
        _source(gestionnaire).chercher(CriteresRecherche())


def test_authentification_refusee_ne_fuite_pas_le_corps() -> None:
    def gestionnaire(requete: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": "invalid_client", "secret_echo": "xyz"})

    with pytest.raises(ErreurSource) as exc:
        _source(gestionnaire).chercher(CriteresRecherche())
    assert "401" in str(exc.value)
    assert "xyz" not in str(exc.value), "le corps peut refléter les identifiants"


# ---------------------------------------------------------------------------
# Jeton
# ---------------------------------------------------------------------------


def test_jeton_reutilise_entre_requetes() -> None:
    appels = {"token": 0}

    def gestionnaire(requete: httpx.Request) -> httpx.Response:
        if "access_token" in str(requete.url):
            appels["token"] += 1
            return _jeton_ok(requete)
        return httpx.Response(200, json={"resultats": OFFRES_BRUTES[:1]})

    source = _source(gestionnaire)
    source.chercher(CriteresRecherche(natures_contrat=("E2", "FS"), limite=1))
    assert appels["token"] == 1, "le jeton doit être mis en cache"


# ---------------------------------------------------------------------------
# Stratégie de requêtage
# ---------------------------------------------------------------------------


def test_une_requete_par_nature_de_contrat() -> None:
    natures: list[str] = []

    def gestionnaire(requete: httpx.Request) -> httpx.Response:
        if "access_token" in str(requete.url):
            return _jeton_ok(requete)
        natures.append(requete.url.params.get("natureContrat"))
        return httpx.Response(204)

    _source(gestionnaire).chercher(CriteresRecherche())
    assert natures == list(NATURES_ALTERNANCE), "E2 et FS doivent être interrogés séparément"


def test_mots_cles_en_ou_et_non_en_et() -> None:
    """L'API traite `motsCles` en ET : chaque terme doit faire sa propre requête."""
    termes: list[str | None] = []

    def gestionnaire(requete: httpx.Request) -> httpx.Response:
        if "access_token" in str(requete.url):
            return _jeton_ok(requete)
        termes.append(requete.url.params.get("motsCles"))
        return httpx.Response(204)

    _source(gestionnaire).chercher(
        CriteresRecherche(mots_cles=("electronique", "embarque"), natures_contrat=("E2",))
    )
    assert termes == ["electronique", "embarque"]
    assert not any(t and "," in t for t in termes), "jamais de termes concaténés"


def test_sans_mot_cle_aucun_parametre_motscles() -> None:
    vus: list[dict] = []

    def gestionnaire(requete: httpx.Request) -> httpx.Response:
        if "access_token" in str(requete.url):
            return _jeton_ok(requete)
        vus.append(dict(requete.url.params))
        return httpx.Response(204)

    _source(gestionnaire).chercher(CriteresRecherche(natures_contrat=("E2",)))
    assert "motsCles" not in vus[0]


def test_departements_transmis() -> None:
    vus: list[str | None] = []

    def gestionnaire(requete: httpx.Request) -> httpx.Response:
        if "access_token" in str(requete.url):
            return _jeton_ok(requete)
        vus.append(requete.url.params.get("departement"))
        return httpx.Response(204)

    _source(gestionnaire).chercher(
        CriteresRecherche(departements=("13", "83"), natures_contrat=("E2",))
    )
    assert vus[0] == "13,83"


def test_dedoublonnage_entre_natures() -> None:
    """La même offre remontée par E2 et FS ne doit être retenue qu'une fois."""

    def gestionnaire(requete: httpx.Request) -> httpx.Response:
        if "access_token" in str(requete.url):
            return _jeton_ok(requete)
        return httpx.Response(200, json={"resultats": OFFRES_BRUTES[:2]})

    offres = _source(gestionnaire).chercher(
        CriteresRecherche(natures_contrat=("E2", "FS"), limite=2)
    )
    assert len({o.identifiant_source for o in offres}) == len(offres)


# ---------------------------------------------------------------------------
# Normalisation
# ---------------------------------------------------------------------------


def test_normalisation_sur_offres_reelles() -> None:
    offres = [SourceFranceTravail._normaliser(b) for b in OFFRES_BRUTES]
    assert offres, "la fixture doit contenir des offres"
    for offre in offres:
        assert offre.source == "france_travail"
        assert offre.identifiant_source
        assert offre.intitule
        # Aucune adresse ne doit être retenue sans origine, et inversement.
        assert (offre.contact_email is None) == (offre.source_email is None)


def test_aucune_adresse_retenue_sur_les_offres_reelles() -> None:
    """Constat de terrain : France Travail ne fournit pas d'adresse exploitable."""
    offres = [SourceFranceTravail._normaliser(b) for b in OFFRES_BRUTES]
    assert all(o.contact_email is None for o in offres)
    assert all(o.canal_suggere == "formulaire" for o in offres)


def test_departement_extrait_du_libelle() -> None:
    offre = SourceFranceTravail._normaliser(
        {"id": "x", "intitule": "T", "lieuTravail": {"libelle": "13 - Marseille 7e Arrondissement"}}
    )
    assert offre.departement == "13"


def test_departement_replie_sur_le_code_postal() -> None:
    offre = SourceFranceTravail._normaliser(
        {"id": "x", "intitule": "T", "lieuTravail": {"codePostal": "83870"}}
    )
    assert offre.departement == "83"


def test_offre_sans_lieu_ni_entreprise() -> None:
    offre = SourceFranceTravail._normaliser({"id": "x", "intitule": "Technicien"})
    assert offre.departement is None
    assert offre.entreprise_nom is None
    assert offre.canal_suggere == "formulaire"


def test_date_illisible_ignoree() -> None:
    offre = SourceFranceTravail._normaliser(
        {"id": "x", "intitule": "T", "dateCreation": "pas une date"}
    )
    assert offre.date_publication is None


def test_date_iso_convertie_en_utc() -> None:
    offre = SourceFranceTravail._normaliser(
        {"id": "x", "intitule": "T", "dateCreation": "2026-08-05T10:00:00Z"}
    )
    assert offre.date_publication is not None
    assert offre.date_publication.tzinfo is not None


def test_adresse_valide_est_retenue_avec_son_origine() -> None:
    offre = SourceFranceTravail._normaliser(
        {"id": "x", "intitule": "T", "contact": {"courriel": "rh@exemple.fr"}}
    )
    assert offre.contact_email == "rh@exemple.fr"
    assert offre.source_email == "offre France Travail"
    assert offre.canal_suggere == "email"
