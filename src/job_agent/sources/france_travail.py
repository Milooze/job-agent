"""Connecteur API France Travail (offres d'emploi v2).

Comportements de l'API vérifiés en conditions réelles le 2026-08-05 :

* Le paramètre `alternance=true` **ne filtre pas** : une recherche large le
  positionnant ne remonte que des offres dont le champ `alternance` vaut
  `False`. Le filtre qui fonctionne est `natureContrat` — `E2` pour
  l'apprentissage, `FS` pour la professionnalisation.
* Une recherche sans résultat renvoie **204 No Content avec un corps vide**.
  Appeler `.json()` dessus lève une exception : ce cas est traité comme une
  liste vide.
* Une recherche partielle renvoie **206** avec un en-tête `Content-Range`.
  206 est un succès, pas une erreur.
* `contact.courriel` contient très majoritairement une phrase du type
  « Pour postuler, utiliser le lien suivant : https://… » et non une adresse.
  Sur les échantillons observés, aucune vraie adresse. Le champ est donc validé
  par `email_exploitable()` avant d'être retenu.
"""

from __future__ import annotations

import logging
import re
import threading
from datetime import datetime, timedelta, timezone

import httpx

from job_agent.sources.base import (
    CriteresRecherche,
    ErreurSource,
    OffreNormalisee,
    SourceOffres,
    email_exploitable,
)

logger = logging.getLogger(__name__)

URL_TOKEN = "https://entreprise.francetravail.fr/connexion/oauth2/access_token"
URL_RECHERCHE = "https://api.francetravail.io/partenaire/offresdemploi/v2/offres/search"
SCOPE = "api_offresdemploiv2 o2dsoffre"

#: Natures de contrat correspondant à l'alternance.
NATURE_APPRENTISSAGE = "E2"
NATURE_PROFESSIONNALISATION = "FS"
NATURES_ALTERNANCE = (NATURE_APPRENTISSAGE, NATURE_PROFESSIONNALISATION)

#: Marge de sécurité avant expiration du jeton (l'API annonce ~1500 s).
MARGE_EXPIRATION = timedelta(seconds=60)

#: L'API plafonne une page à 150 résultats.
TAILLE_PAGE_MAX = 150

_RE_DEPARTEMENT = re.compile(r"^\s*(\d{2,3})\s*-")


class SourceFranceTravail(SourceOffres):
    """Source n°1 (§5.3). Gère son jeton, sa pagination et ses erreurs."""

    nom = "france_travail"

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        *,
        client_http: httpx.Client | None = None,
        timeout: float = 30.0,
    ) -> None:
        if not client_id or not client_secret:
            raise ErreurSource(
                self.nom,
                "identifiants absents : renseigner FRANCE_TRAVAIL_CLIENT_ID et "
                "FRANCE_TRAVAIL_CLIENT_SECRET dans `.env`",
            )
        self._client_id = client_id
        self._client_secret = client_secret
        self._http = client_http or httpx.Client(timeout=timeout)
        self._jeton: str | None = None
        self._expire_le: datetime | None = None
        self._verrou = threading.Lock()

    # -- Authentification ---------------------------------------------------

    def _jeton_valide(self) -> str:
        with self._verrou:
            maintenant = datetime.now(timezone.utc)
            if self._jeton and self._expire_le and maintenant < self._expire_le:
                return self._jeton

            reponse = self._http.post(
                URL_TOKEN,
                params={"realm": "/partenaire"},
                data={
                    "grant_type": "client_credentials",
                    "client_id": self._client_id,
                    "client_secret": self._client_secret,
                    "scope": SCOPE,
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
            if reponse.status_code != 200:
                # Ne jamais journaliser le corps : il peut refléter les identifiants.
                raise ErreurSource(
                    self.nom, f"authentification refusée (HTTP {reponse.status_code})"
                )

            charge = reponse.json()
            self._jeton = charge["access_token"]
            duree = int(charge.get("expires_in", 1499))
            self._expire_le = maintenant + timedelta(seconds=duree) - MARGE_EXPIRATION
            logger.debug("jeton France Travail obtenu, valide %s s", duree)
            return self._jeton

    # -- Recherche ----------------------------------------------------------

    def chercher(self, criteres: CriteresRecherche) -> list[OffreNormalisee]:
        """Une requête par (nature de contrat × mot-clé), résultats unionnés.

        `natureContrat` n'accepte qu'une valeur, d'où la boucle. Pour les
        mots-clés, l'API traite `motsCles` en **ET** : passer
        « electronique,informatique » ne remonte que les offres contenant les
        deux termes — en pratique, presque rien. Chaque terme fait donc l'objet
        d'une requête distincte et les résultats sont unionnés, ce qui donne la
        sémantique OU attendue.

        Sans mot-clé, on récupère toutes les offres d'alternance des
        départements visés et on laisse le scoring trancher. C'est le mode
        recommandé : il ne rate pas une offre au motif qu'elle emploie un
        vocabulaire qu'on n'avait pas prévu.
        """
        natures = criteres.natures_contrat or NATURES_ALTERNANCE
        termes: tuple[str | None, ...] = tuple(criteres.mots_cles) or (None,)
        collectees: dict[str, OffreNormalisee] = {}

        for nature in natures:
            for terme in termes:
                for brut in self._paginer(criteres, nature, terme):
                    offre = self._normaliser(brut)
                    collectees.setdefault(offre.identifiant_source, offre)
        return list(collectees.values())

    def _paginer(
        self, criteres: CriteresRecherche, nature: str, terme: str | None
    ) -> list[dict]:
        resultats: list[dict] = []
        debut = 0
        while len(resultats) < criteres.limite:
            fin = min(debut + TAILLE_PAGE_MAX, criteres.limite) - 1
            if fin < debut:
                break
            page = self._requete_page(criteres, nature, terme, debut, fin)
            if not page:
                break
            resultats.extend(page)
            if len(page) < (fin - debut + 1):
                break  # dernière page
            debut = fin + 1
        return resultats[: criteres.limite]

    def _requete_page(
        self,
        criteres: CriteresRecherche,
        nature: str,
        terme: str | None,
        debut: int,
        fin: int,
    ) -> list[dict]:
        parametres: dict[str, str] = {
            "natureContrat": nature,
            "range": f"{debut}-{fin}",
        }
        if terme:
            parametres["motsCles"] = terme
        if criteres.departements:
            parametres["departement"] = ",".join(criteres.departements)

        reponse = self._http.get(
            URL_RECHERCHE,
            params=parametres,
            headers={
                "Authorization": f"Bearer {self._jeton_valide()}",
                "Accept": "application/json",
            },
        )

        # 204 = aucun résultat, corps vide. `.json()` lèverait ici.
        if reponse.status_code == 204:
            return []
        if reponse.status_code == 429:
            raise ErreurSource(self.nom, "quota d'appels dépassé (HTTP 429)")
        if reponse.status_code not in (200, 206):
            raise ErreurSource(
                self.nom, f"recherche en échec (HTTP {reponse.status_code})"
            )
        return reponse.json().get("resultats", [])

    # -- Normalisation ------------------------------------------------------

    @classmethod
    def _normaliser(cls, brut: dict) -> OffreNormalisee:
        lieu = brut.get("lieuTravail") or {}
        entreprise = brut.get("entreprise") or {}
        contact = brut.get("contact") or {}
        origine = brut.get("origineOffre") or {}

        courriel = email_exploitable(contact.get("courriel"))

        return OffreNormalisee(
            source=cls.nom,
            identifiant_source=str(brut.get("id", "")),
            intitule=(brut.get("intitule") or "").strip(),
            description=brut.get("description") or "",
            entreprise_nom=(entreprise.get("nom") or "").strip() or None,
            lieu_libelle=lieu.get("libelle"),
            code_postal=lieu.get("codePostal"),
            departement=cls._departement(lieu),
            type_contrat=brut.get("typeContrat"),
            nature_contrat=brut.get("natureContrat"),
            alternance=bool(brut.get("alternance")),
            url=origine.get("urlOrigine"),
            url_postulation=contact.get("urlPostulation") or origine.get("urlOrigine"),
            date_publication=cls._date(brut.get("dateCreation")),
            contact_nom=contact.get("nom"),
            contact_email=courriel,
            # §6 : l'origine d'une adresse doit être traçable. Renseignée
            # uniquement quand une adresse a réellement été retenue.
            source_email="offre France Travail" if courriel else None,
            brut=brut,
        )

    @staticmethod
    def _departement(lieu: dict) -> str | None:
        """Extrait le département du libellé (« 13 - Marseille ») ou du code postal."""
        correspondance = _RE_DEPARTEMENT.match(lieu.get("libelle") or "")
        if correspondance:
            return correspondance.group(1)
        code_postal = (lieu.get("codePostal") or "").strip()
        return code_postal[:2] if len(code_postal) >= 2 else None

    @staticmethod
    def _date(valeur: str | None) -> datetime | None:
        if not valeur:
            return None
        try:
            horodatage = datetime.fromisoformat(valeur.replace("Z", "+00:00"))
        except ValueError:
            logger.debug("date illisible ignorée : %r", valeur)
            return None
        return horodatage if horodatage.tzinfo else horodatage.replace(tzinfo=timezone.utc)
