"""Module A — veille : collecte, dédoublonnage, scoring, persistance.

Le pipeline est délibérément conservateur : il **ajoute** des offres, il n'en
supprime ni n'en modifie aucune (§13). Une offre déjà connue voit son score
recalculé, rien de plus.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from job_agent.config import Config
from job_agent.matching import calculer, dedoublonner, empreinte
from job_agent.matching.geo import Zone
from job_agent.sources.base import (
    CriteresRecherche,
    ErreurSource,
    OffreNormalisee,
    SourceOffres,
)
from job_agent.storage.models import Contact, Entreprise, Offre, StatutOffre

logger = logging.getLogger(__name__)


@dataclass
class RapportVeille:
    """Ce que la veille a fait, pour le rapport quotidien (§9)."""

    offres_recues: int = 0
    doublons_ecartes: int = 0
    nouvelles: int = 0
    deja_connues: int = 0
    hors_zone: int = 0
    eliminatoires: int = 0
    exclues: int = 0
    avec_email: int = 0
    erreurs: list[str] = field(default_factory=list)

    @property
    def a_traiter_a_la_main(self) -> int:
        """Offres sans adresse exploitable : file « formulaire » (§C5)."""
        return self.nouvelles - self.avec_email


def _entreprise(session: Session, nom: str | None) -> Entreprise:
    """Récupère ou crée l'entreprise. Jamais de doublon sur le nom."""
    libelle = (nom or "").strip() or "Entreprise non renseignée"
    existante = session.scalar(select(Entreprise).where(Entreprise.nom == libelle))
    if existante:
        return existante
    creee = Entreprise(nom=libelle)
    session.add(creee)
    session.flush()
    return creee


def _statut_offre(zone: Zone, exclue: bool) -> StatutOffre:
    """§3.3 : une offre hors zone est signalée, pas écartée."""
    if zone is Zone.ELIMINATOIRE:
        return StatutOffre.ECARTEE
    if zone is Zone.HORS_ZONE:
        return StatutOffre.HORS_ZONE
    if exclue:
        return StatutOffre.ECARTEE
    return StatutOffre.DETECTEE


def _enregistrer_contact(session: Session, entreprise: Entreprise, offre: OffreNormalisee) -> bool:
    """Enregistre l'adresse si elle est exploitable. Retourne True si retenue.

    §6 : `source_email` est obligatoire — une adresse sans origine traçable
    n'entre pas en base.
    """
    if not offre.contact_email or not offre.source_email:
        return False
    deja = session.scalar(
        select(Contact).where(
            Contact.entreprise_id == entreprise.id, Contact.email == offre.contact_email
        )
    )
    if deja:
        return True
    session.add(
        Contact(
            entreprise_id=entreprise.id,
            nom=offre.contact_nom,
            email=offre.contact_email,
            source_email=offre.source_email,
        )
    )
    return True


def enregistrer(session: Session, offres: list[OffreNormalisee], config: Config) -> RapportVeille:
    """Persiste un lot d'offres normalisées."""
    rapport = RapportVeille(offres_recues=len(offres))

    uniques = dedoublonner(offres)
    rapport.doublons_ecartes = len(offres) - len(uniques)

    for offre in uniques:
        score = calculer(offre, config.matching)
        cle = empreinte(offre)

        if score.zone is Zone.HORS_ZONE:
            rapport.hors_zone += 1
        if score.zone is Zone.ELIMINATOIRE:
            rapport.eliminatoires += 1
        if score.exclu:
            rapport.exclues += 1

        existante = session.scalar(select(Offre).where(Offre.hash_dedup == cle))
        if existante is not None:
            # Recalcul du score : les mots-clés de configuration évoluent.
            existante.score_pertinence = score.valeur
            existante.score_raisons = " · ".join(score.raisons)
            rapport.deja_connues += 1
            continue

        entreprise = _entreprise(session, offre.entreprise_nom)
        if _enregistrer_contact(session, entreprise, offre):
            rapport.avec_email += 1

        session.add(
            Offre(
                entreprise_id=entreprise.id,
                intitule=offre.intitule,
                type_contrat=offre.type_contrat,
                lieu=offre.lieu_libelle,
                url=offre.url,
                url_postulation=offre.url_postulation,
                source=offre.source,
                identifiant_source=offre.identifiant_source,
                description_brute=offre.description,
                date_publication=offre.date_publication,
                hash_dedup=cle,
                score_pertinence=score.valeur,
                score_raisons=" · ".join(score.raisons),
                statut=_statut_offre(score.zone, score.exclu),
            )
        )
        rapport.nouvelles += 1

    session.flush()
    return rapport


def executer(session: Session, sources: list[SourceOffres], config: Config) -> RapportVeille:
    """Interroge toutes les sources, puis enregistre.

    L'échec d'une source est consigné et n'interrompt pas les autres : une API
    indisponible ne doit pas faire perdre la collecte du jour.
    """
    collectees: list[OffreNormalisee] = []
    erreurs: list[str] = []

    for source in sources:
        reglages = getattr(config.sources, source.nom, None)
        criteres = CriteresRecherche(
            mots_cles=tuple(getattr(reglages, "mots_cles", ()) or ()),
            departements=tuple(getattr(reglages, "departements", ()) or ()),
            natures_contrat=tuple(getattr(reglages, "natures_contrat", ()) or ()),
            limite=getattr(reglages, "limite_par_recherche", 150),
        )
        try:
            trouvees = source.chercher(criteres)
        except ErreurSource as exc:
            logger.warning("source en échec : %s", exc)
            erreurs.append(str(exc))
            continue
        except Exception as exc:  # noqa: BLE001 - une source ne doit jamais tout casser
            logger.exception("erreur inattendue sur la source %s", source.nom)
            erreurs.append(f"[{source.nom}] erreur inattendue : {exc}")
            continue
        logger.info("source %s : %d offres", source.nom, len(trouvees))
        collectees.extend(trouvees)

    rapport = enregistrer(session, collectees, config)
    rapport.erreurs = erreurs
    return rapport


def sources_actives(config: Config) -> list[SourceOffres]:
    """Instancie les sources activées en configuration.

    Import local : le connecteur dépend de `httpx`, inutile de le charger pour
    une commande qui ne fait pas de réseau.
    """
    import os

    from job_agent.sources.france_travail import SourceFranceTravail

    actives: list[SourceOffres] = []
    if config.sources.france_travail.active:
        actives.append(
            SourceFranceTravail(
                client_id=os.environ.get("FRANCE_TRAVAIL_CLIENT_ID", ""),
                client_secret=os.environ.get("FRANCE_TRAVAIL_CLIENT_SECRET", ""),
            )
        )
    return actives
