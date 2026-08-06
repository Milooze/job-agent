"""Modèles de données (§6 du cahier des charges).

Deux règles structurent ce module :

1. **Aucune ligne de candidature ne disparaît** (§13). Les statuts changent, les
   lignes restent. Il n'y a donc pas de suppression en cascade sur
   `candidature`, `relance` ni `evenement`.
2. **Aucune transition d'état n'est silencieuse** (§6). Le seul chemin pour
   changer le statut d'une candidature est `Candidature.changer_statut()`, qui
   valide la transition et journalise un `Evenement` horodaté.
"""

from __future__ import annotations

import enum
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    event,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def maintenant() -> datetime:
    """Horodatage courant, toujours en UTC et toujours conscient du fuseau."""
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


# ---------------------------------------------------------------------------
# Énumérations
# ---------------------------------------------------------------------------


class StatutCandidature(enum.StrEnum):
    """Machine à états d'une candidature (§6)."""

    DETECTEE = "detectee"
    A_VALIDER = "a_valider"
    PRETE = "prete"
    ENVOYEE = "envoyee"
    RELANCE_1 = "relance_1"
    RELANCE_2 = "relance_2"
    SANS_SUITE = "sans_suite"
    # Sorties
    REPONSE_POSITIVE = "reponse_positive"
    ENTRETIEN = "entretien"
    REFUS = "refus"
    BLACKLIST = "blacklist"
    ANNULEE = "annulee"


class CanalCandidature(enum.StrEnum):
    EMAIL = "email"
    FORMULAIRE = "formulaire"
    MANUEL = "manuel"


class StatutOffre(enum.StrEnum):
    DETECTEE = "detectee"
    RETENUE = "retenue"
    HORS_ZONE = "hors_zone"      # signalée, jamais écartée en silence (§3.3)
    ECARTEE = "ecartee"
    TRAITEE = "traitee"


class StatutRelance(enum.StrEnum):
    PLANIFIEE = "planifiee"
    ENVOYEE = "envoyee"
    ANNULEE = "annulee"


class TypeEvenement(enum.StrEnum):
    TRANSITION = "transition"
    ENVOI = "envoi"
    RELANCE = "relance"
    REPONSE_RECUE = "reponse_recue"
    ERREUR = "erreur"
    NOTE = "note"


# ---------------------------------------------------------------------------
# Transitions autorisées
# ---------------------------------------------------------------------------

#: Sorties accessibles depuis n'importe quel état non terminal (§6 : « avec
#: sorties possibles à tout moment »).
SORTIES: frozenset[StatutCandidature] = frozenset(
    {
        StatutCandidature.REPONSE_POSITIVE,
        StatutCandidature.ENTRETIEN,
        StatutCandidature.REFUS,
        StatutCandidature.BLACKLIST,
        StatutCandidature.ANNULEE,
    }
)

#: États depuis lesquels plus aucune transition n'est possible.
ETATS_TERMINAUX: frozenset[StatutCandidature] = frozenset(
    {
        StatutCandidature.SANS_SUITE,
        StatutCandidature.REFUS,
        StatutCandidature.BLACKLIST,
        StatutCandidature.ANNULEE,
    }
)

#: Progression nominale.
_CHAINE: dict[StatutCandidature, set[StatutCandidature]] = {
    StatutCandidature.DETECTEE: {StatutCandidature.A_VALIDER},
    StatutCandidature.A_VALIDER: {StatutCandidature.PRETE},
    StatutCandidature.PRETE: {StatutCandidature.ENVOYEE},
    StatutCandidature.ENVOYEE: {StatutCandidature.RELANCE_1, StatutCandidature.SANS_SUITE},
    StatutCandidature.RELANCE_1: {StatutCandidature.RELANCE_2, StatutCandidature.SANS_SUITE},
    StatutCandidature.RELANCE_2: {StatutCandidature.SANS_SUITE},
    StatutCandidature.SANS_SUITE: set(),
    StatutCandidature.REPONSE_POSITIVE: {StatutCandidature.ENTRETIEN},
    StatutCandidature.ENTRETIEN: set(),
    StatutCandidature.REFUS: set(),
    StatutCandidature.BLACKLIST: set(),
    StatutCandidature.ANNULEE: set(),
}


def transitions_autorisees(depuis: StatutCandidature) -> frozenset[StatutCandidature]:
    """Ensemble des états atteignables depuis `depuis`."""
    if depuis in ETATS_TERMINAUX:
        return frozenset()
    cibles = set(_CHAINE.get(depuis, set()))
    cibles |= SORTIES - {depuis}
    return frozenset(cibles)


class TransitionInterdite(RuntimeError):
    """Levée quand une transition d'état n'est pas autorisée."""

    def __init__(self, depuis: StatutCandidature, vers: StatutCandidature) -> None:
        autorisees = sorted(s.value for s in transitions_autorisees(depuis))
        detail = ", ".join(autorisees) if autorisees else "aucune (état terminal)"
        super().__init__(
            f"transition interdite : {depuis.value} → {vers.value}. Autorisées : {detail}"
        )
        self.depuis = depuis
        self.vers = vers


# ---------------------------------------------------------------------------
# Tables
# ---------------------------------------------------------------------------


class Entreprise(Base):
    __tablename__ = "entreprise"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nom: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    siret: Mapped[str | None] = mapped_column(String(14))
    secteur: Mapped[str | None] = mapped_column(String(255))
    ville: Mapped[str | None] = mapped_column(String(255))
    site_web: Mapped[str | None] = mapped_column(String(512))
    page_carriere: Mapped[str | None] = mapped_column(String(512))
    priorite: Mapped[str] = mapped_column(String(16), default="normale", nullable=False)
    statut_blacklist: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    motif_blacklist: Mapped[str | None] = mapped_column(Text)
    date_dernier_contact: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(Text)
    date_creation: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=maintenant, nullable=False
    )

    contacts: Mapped[list[Contact]] = relationship(back_populates="entreprise")
    offres: Mapped[list[Offre]] = relationship(back_populates="entreprise")

    def __repr__(self) -> str:  # pragma: no cover - confort de debug
        return f"<Entreprise {self.id} {self.nom!r}>"


class Contact(Base):
    __tablename__ = "contact"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entreprise_id: Mapped[int] = mapped_column(ForeignKey("entreprise.id"), nullable=False)
    nom: Mapped[str | None] = mapped_column(String(255))
    fonction: Mapped[str | None] = mapped_column(String(255))
    email: Mapped[str] = mapped_column(String(320), nullable=False)

    #: D'où vient l'adresse. Une adresse dont l'origine n'est pas traçable n'est
    #: pas utilisée (§6). Ce champ n'est donc pas optionnel.
    source_email: Mapped[str] = mapped_column(String(255), nullable=False)

    valide: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    date_ajout: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=maintenant, nullable=False
    )

    entreprise: Mapped[Entreprise] = relationship(back_populates="contacts")

    __table_args__ = (UniqueConstraint("entreprise_id", "email", name="uq_contact_entreprise_email"),)


class Offre(Base):
    __tablename__ = "offre"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entreprise_id: Mapped[int] = mapped_column(ForeignKey("entreprise.id"), nullable=False)
    intitule: Mapped[str] = mapped_column(String(512), nullable=False)
    type_contrat: Mapped[str | None] = mapped_column(String(64))
    lieu: Mapped[str | None] = mapped_column(String(255))
    url: Mapped[str | None] = mapped_column(String(1024))
    url_postulation: Mapped[str | None] = mapped_column(String(1024))
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    #: Identifiant de l'offre chez la source. Permet de la retrouver côté API
    #: sans dépendre de l'empreinte de dédoublonnage, qui est un dérivé.
    identifiant_source: Mapped[str | None] = mapped_column(String(64))
    description_brute: Mapped[str | None] = mapped_column(Text)
    date_publication: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    date_detection: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=maintenant, nullable=False
    )

    #: Empreinte de dédoublonnage. Unique : deux sources qui remontent la même
    #: offre ne doivent pas produire deux candidatures.
    hash_dedup: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)

    score_pertinence: Mapped[float | None] = mapped_column(Float)
    #: Détail lisible du score : pourquoi cette offre remonte. Affiché dans la
    #: file de validation — un score nu ne permet pas d'arbitrer.
    score_raisons: Mapped[str | None] = mapped_column(Text)
    statut: Mapped[StatutOffre] = mapped_column(
        Enum(StatutOffre, native_enum=False, length=32),
        default=StatutOffre.DETECTEE,
        nullable=False,
    )

    entreprise: Mapped[Entreprise] = relationship(back_populates="offres")
    candidatures: Mapped[list[Candidature]] = relationship(back_populates="offre")

    __table_args__ = (Index("ix_offre_statut_score", "statut", "score_pertinence"),)


class Candidature(Base):
    __tablename__ = "candidature"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    offre_id: Mapped[int] = mapped_column(ForeignKey("offre.id"), nullable=False)
    contact_id: Mapped[int | None] = mapped_column(ForeignKey("contact.id"))
    date_creation: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=maintenant, nullable=False
    )
    date_envoi: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    gmail_thread_id: Mapped[str | None] = mapped_column(String(128))
    gmail_message_id: Mapped[str | None] = mapped_column(String(128))
    chemin_cv: Mapped[str | None] = mapped_column(String(512))
    chemin_lm: Mapped[str | None] = mapped_column(String(512))
    statut: Mapped[StatutCandidature] = mapped_column(
        Enum(StatutCandidature, native_enum=False, length=32),
        default=StatutCandidature.DETECTEE,
        nullable=False,
    )
    canal: Mapped[CanalCandidature] = mapped_column(
        Enum(CanalCandidature, native_enum=False, length=16),
        default=CanalCandidature.EMAIL,
        nullable=False,
    )

    offre: Mapped[Offre] = relationship(back_populates="candidatures")
    contact: Mapped[Contact | None] = relationship()
    relances: Mapped[list[Relance]] = relationship(
        back_populates="candidature", order_by="Relance.numero"
    )
    # `id` en second critère : plusieurs transitions dans la même milliseconde
    # sont fréquentes, et un tri sur la seule date donnerait un ordre instable.
    evenements: Mapped[list[Evenement]] = relationship(
        back_populates="candidature", order_by="Evenement.date, Evenement.id"
    )

    __table_args__ = (Index("ix_candidature_statut", "statut"),)

    # -- Machine à états ----------------------------------------------------

    def changer_statut(
        self,
        vers: StatutCandidature,
        *,
        motif: str | None = None,
        horodatage: datetime | None = None,
    ) -> Evenement:
        """Applique une transition et la journalise.

        C'est le **seul** point d'entrée pour modifier `statut`. Affecter
        `candidature.statut` directement contourne la journalisation exigée par
        le §6 : ne pas le faire.

        Lève `TransitionInterdite` si la transition n'est pas autorisée.
        Retourne l'`Evenement` créé, à ajouter à la session par l'appelant.
        """
        depuis = self.statut
        if vers not in transitions_autorisees(depuis):
            raise TransitionInterdite(depuis, vers)

        self.statut = vers
        # Ne pas passer `candidature=self` ici : l'append ci-dessous suffit à
        # établir la relation, et faire les deux déclenche un rattachement
        # concurrent qui, sur une session en autoflush, perd l'événement.
        evenement = Evenement(
            type=TypeEvenement.TRANSITION,
            date=horodatage or maintenant(),
            contenu=motif,
            statut_avant=depuis,
            statut_apres=vers,
        )
        self.evenements.append(evenement)
        return evenement

    @property
    def est_terminale(self) -> bool:
        return self.statut in ETATS_TERMINAUX


class Relance(Base):
    __tablename__ = "relance"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    candidature_id: Mapped[int] = mapped_column(ForeignKey("candidature.id"), nullable=False)
    numero: Mapped[int] = mapped_column(Integer, nullable=False)
    date_prevue: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    date_envoi: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    gmail_message_id: Mapped[str | None] = mapped_column(String(128))
    statut: Mapped[StatutRelance] = mapped_column(
        Enum(StatutRelance, native_enum=False, length=16),
        default=StatutRelance.PLANIFIEE,
        nullable=False,
    )

    candidature: Mapped[Candidature] = relationship(back_populates="relances")

    __table_args__ = (
        UniqueConstraint("candidature_id", "numero", name="uq_relance_candidature_numero"),
        Index("ix_relance_statut_date", "statut", "date_prevue"),
    )


class Evenement(Base):
    """Journal complet et append-only d'une candidature (§6)."""

    __tablename__ = "evenement"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    candidature_id: Mapped[int] = mapped_column(ForeignKey("candidature.id"), nullable=False)
    type: Mapped[TypeEvenement] = mapped_column(
        Enum(TypeEvenement, native_enum=False, length=32), nullable=False
    )
    date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=maintenant, nullable=False
    )
    contenu: Mapped[str | None] = mapped_column(Text)
    classification: Mapped[str | None] = mapped_column(String(64))
    statut_avant: Mapped[StatutCandidature | None] = mapped_column(
        Enum(StatutCandidature, native_enum=False, length=32)
    )
    statut_apres: Mapped[StatutCandidature | None] = mapped_column(
        Enum(StatutCandidature, native_enum=False, length=32)
    )

    candidature: Mapped[Candidature] = relationship(back_populates="evenements")

    __table_args__ = (Index("ix_evenement_candidature_date", "candidature_id", "date"),)


# ---------------------------------------------------------------------------
# Valeurs par défaut à la construction
# ---------------------------------------------------------------------------
#
# `mapped_column(default=...)` n'est appliqué qu'à l'INSERT : avant le flush,
# l'attribut vaut None. Une `Candidature` fraîchement construite aurait donc
# `statut is None`, et `changer_statut()` planterait au lieu de refuser
# proprement la transition — exactement le cas où l'on veut un garde-fou.
# Ces écouteurs posent la valeur dès la construction de l'objet.


def _defaut(classe: type, **valeurs: object) -> None:
    @event.listens_for(classe, "init")
    def _appliquer(_cible, _args, kwargs) -> None:  # pragma: no cover - trivial
        for nom, valeur in valeurs.items():
            kwargs.setdefault(nom, valeur)


_defaut(Candidature, statut=StatutCandidature.DETECTEE, canal=CanalCandidature.EMAIL)
_defaut(Offre, statut=StatutOffre.DETECTEE)
_defaut(Relance, statut=StatutRelance.PLANIFIEE)
_defaut(Entreprise, priorite="normale", statut_blacklist=False)
_defaut(Contact, valide=True)
