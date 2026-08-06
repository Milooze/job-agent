"""Interface commune à toutes les sources d'offres (§5.3).

Ajouter une source ne doit toucher aucun autre module : chaque connecteur
produit des `OffreNormalisee`, et tout le reste du pipeline ne connaît que ce
type-là.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol, runtime_checkable

#: Une adresse e-mail plausible. Délibérément stricte : le champ `courriel` de
#: France Travail contient le plus souvent une phrase (« Pour postuler, utiliser
#: le lien suivant : https://… »). Accepter cela comme destinataire produirait
#: des envois vers des chaînes qui ne sont pas des adresses.
_RE_EMAIL = re.compile(r"^[^@\s,;]+@[^@\s,;]+\.[A-Za-z]{2,}$")


def email_exploitable(valeur: str | None) -> str | None:
    """Retourne l'adresse si c'en est une, sinon `None`.

    Ne « répare » rien : une valeur douteuse est rejetée, pas nettoyée. Une
    adresse extraite à la pince d'un texte libre n'aurait pas d'origine
    traçable au sens du §6.
    """
    if not valeur:
        return None
    candidat = valeur.strip()
    return candidat if _RE_EMAIL.match(candidat) else None


class CanalSuggere:
    EMAIL = "email"
    FORMULAIRE = "formulaire"


@dataclass(frozen=True, slots=True)
class CriteresRecherche:
    """Critères passés à une source. Neutres vis-à-vis de l'API cible."""

    mots_cles: tuple[str, ...] = ()
    departements: tuple[str, ...] = ()
    natures_contrat: tuple[str, ...] = ()
    limite: int = 50


@dataclass(frozen=True, slots=True)
class OffreNormalisee:
    """Offre telle que le reste du pipeline la manipule."""

    source: str
    identifiant_source: str
    intitule: str
    description: str = ""
    entreprise_nom: str | None = None
    lieu_libelle: str | None = None
    code_postal: str | None = None
    departement: str | None = None
    type_contrat: str | None = None
    nature_contrat: str | None = None
    alternance: bool = False
    url: str | None = None
    url_postulation: str | None = None
    date_publication: datetime | None = None
    contact_nom: str | None = None
    contact_email: str | None = None
    source_email: str | None = None
    brut: dict = field(default_factory=dict, repr=False, compare=False)

    @property
    def canal_suggere(self) -> str:
        """`email` seulement si une adresse exploitable a été trouvée.

        En pratique France Travail n'en fournit quasiment jamais : la plupart
        des offres partent donc en file « formulaire », à traiter à la main.
        """
        return CanalSuggere.EMAIL if self.contact_email else CanalSuggere.FORMULAIRE


@runtime_checkable
class SourceOffres(Protocol):
    """Contrat que tout connecteur doit remplir."""

    nom: str

    def chercher(self, criteres: CriteresRecherche) -> list[OffreNormalisee]:
        ...


class ErreurSource(RuntimeError):
    """Échec propre à une source : ne doit pas interrompre les autres sources."""

    def __init__(self, source: str, message: str) -> None:
        super().__init__(f"[{source}] {message}")
        self.source = source
