"""Chargement et validation de `config.yaml`.

La configuration est validée au chargement, pas à l'usage : une erreur de
paramétrage doit se voir au démarrage, pas au moment d'envoyer un e-mail.
"""

from __future__ import annotations

import os
from datetime import time
from pathlib import Path
from typing import Annotated, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

JOURS_SEMAINE = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")

# Index ISO (lundi = 1) des jours autorisés, pour comparaison avec date.isoweekday().
_JOUR_VERS_ISO = {nom: i + 1 for i, nom in enumerate(JOURS_SEMAINE)}


class _Base(BaseModel):
    """Interdit les clés inconnues : une faute de frappe dans `config.yaml` doit
    lever une erreur, pas être ignorée silencieusement."""

    model_config = ConfigDict(extra="forbid")


class Creneau(_Base):
    debut: time
    fin: time

    @model_validator(mode="after")
    def _ordre(self) -> Creneau:
        if self.debut >= self.fin:
            raise ValueError(f"créneau invalide : début {self.debut} >= fin {self.fin}")
        return self

    def contient(self, moment: time) -> bool:
        return self.debut <= moment <= self.fin


class ConfigEnvoi(_Base):
    dry_run: bool = True
    quota_journalier: Annotated[int, Field(gt=0, le=100)] = 25
    delai_min_minutes: Annotated[int, Field(ge=0)] = 2
    delai_max_minutes: Annotated[int, Field(ge=0)] = 8
    quota_hebdomadaire: Annotated[int, Field(gt=0)] = 15
    fuseau: str = "Europe/Paris"
    jours_autorises: list[str] = Field(default_factory=lambda: ["mardi", "mercredi", "jeudi"])
    creneaux: list[Creneau]
    exclure_jours_feries: bool = True
    taille_max_pieces_jointes: Annotated[int, Field(gt=0)] = 2_097_152
    format_objet: str = "Candidature alternance — {poste} — {nom}"

    @field_validator("jours_autorises")
    @classmethod
    def _jours_connus(cls, v: list[str]) -> list[str]:
        if not v:
            raise ValueError("`jours_autorises` ne peut pas être vide : aucun envoi ne partirait")
        inconnus = sorted(set(v) - set(JOURS_SEMAINE))
        if inconnus:
            raise ValueError(f"jours inconnus : {inconnus}. Attendu parmi {list(JOURS_SEMAINE)}")
        return v

    @field_validator("creneaux")
    @classmethod
    def _au_moins_un_creneau(cls, v: list[Creneau]) -> list[Creneau]:
        if not v:
            raise ValueError("`creneaux` ne peut pas être vide : aucun envoi ne partirait")
        return v

    @field_validator("format_objet")
    @classmethod
    def _placeholders_objet(cls, v: str) -> str:
        # Un objet sans le nom du poste est un objet générique, donc du spam (§4.2).
        if "{poste}" not in v:
            raise ValueError("`format_objet` doit contenir le placeholder {poste}")
        return v

    @model_validator(mode="after")
    def _delais_coherents(self) -> ConfigEnvoi:
        if self.delai_min_minutes > self.delai_max_minutes:
            raise ValueError(
                f"delai_min_minutes ({self.delai_min_minutes}) > "
                f"delai_max_minutes ({self.delai_max_minutes})"
            )
        return self

    @property
    def jours_autorises_iso(self) -> set[int]:
        return {_JOUR_VERS_ISO[j] for j in self.jours_autorises}


class ConfigRelance(_Base):
    nombre_max: Annotated[int, Field(ge=0, le=5)] = 2
    delais_jours: list[Annotated[int, Field(gt=0)]] = Field(default_factory=lambda: [8, 21])
    stop_sur_reponse_humaine: bool = True
    ignorer_reponses_automatiques: bool = True
    delai_min_meme_entreprise_jours: Annotated[int, Field(ge=0)] = 30

    @model_validator(mode="after")
    def _delais_suffisants(self) -> ConfigRelance:
        if len(self.delais_jours) < self.nombre_max:
            raise ValueError(
                f"`nombre_max` vaut {self.nombre_max} mais `delais_jours` n'en fournit "
                f"que {len(self.delais_jours)} : la relance "
                f"{len(self.delais_jours) + 1} n'aurait pas d'échéance"
            )
        if self.delais_jours != sorted(set(self.delais_jours)):
            raise ValueError(
                f"`delais_jours` doit être strictement croissant, reçu {self.delais_jours}"
            )
        return self


class ConfigZones(_Base):
    priorite_1: list[str] = Field(default_factory=list)
    priorite_2: list[str] = Field(default_factory=list)
    eliminatoires: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _pas_de_chevauchement(self) -> ConfigZones:
        elim = {z.casefold() for z in self.eliminatoires}
        acceptees = {z.casefold() for z in (*self.priorite_1, *self.priorite_2)}
        conflit = sorted(elim & acceptees)
        if conflit:
            raise ValueError(f"zones à la fois acceptées et éliminatoires : {conflit}")
        return self


class PoidsScoring(_Base):
    """Répartition entre intitulé et description.

    La géographie n'apparaît pas ici : elle multiplie le résultat au lieu de s'y
    ajouter (voir `matching.scoring.calculer`).
    """

    intitule: Annotated[float, Field(ge=0.0)] = 0.75
    description: Annotated[float, Field(ge=0.0)] = 0.25

    @model_validator(mode="after")
    def _somme_non_nulle(self) -> PoidsScoring:
        if self.intitule + self.description <= 0:
            raise ValueError("la somme des poids de scoring doit être strictement positive")
        return self


class ConfigScoring(_Base):
    poids: PoidsScoring = Field(default_factory=PoidsScoring)
    mots_cles_metier: dict[str, Annotated[float, Field(ge=0.0, le=1.0)]] = Field(
        default_factory=dict
    )
    mots_cles_exclusion: list[str] = Field(default_factory=list)
    plafond_si_exclusion: Annotated[float, Field(ge=0.0, le=1.0)] = 0.15

    @model_validator(mode="after")
    def _pas_de_terme_des_deux_cotes(self) -> ConfigScoring:
        metier = {t.casefold() for t in self.mots_cles_metier}
        exclusion = {t.casefold() for t in self.mots_cles_exclusion}
        conflit = sorted(metier & exclusion)
        if conflit:
            raise ValueError(f"termes à la fois valorisés et exclus : {conflit}")
        return self


class ConfigMatching(_Base):
    seuil_envoi_auto: Annotated[float, Field(ge=0.0, le=1.0)] = 0.75
    priorite_haute_toujours_manuelle: bool = True
    signaler_hors_zone: bool = True
    zones: ConfigZones = Field(default_factory=ConfigZones)
    scoring: ConfigScoring = Field(default_factory=ConfigScoring)


class ConfigGeneration(_Base):
    modele: str
    modele_priorite_haute: str
    modele_classification: str
    verification_factuelle: Literal[True] = True
    langue: str = "fr"

    @field_validator("verification_factuelle", mode="before")
    @classmethod
    def _non_desactivable(cls, v: object) -> object:
        # §7.1 : la passe de vérification n'est pas une option.
        if v is not True:
            raise ValueError(
                "`verification_factuelle` ne peut pas être désactivée : c'est une "
                "exigence du cahier des charges (§7.1), pas un réglage"
            )
        return v


class ConfigSource(_Base):
    active: bool = False
    quota_requetes_par_jour: Annotated[int, Field(gt=0)] = 500
    departements: list[str] = Field(default_factory=list)
    natures_contrat: list[str] = Field(default_factory=list)
    mots_cles: list[str] = Field(default_factory=list)
    limite_par_recherche: Annotated[int, Field(gt=0, le=1000)] = 150


class ConfigSources(_Base):
    france_travail: ConfigSource = Field(default_factory=ConfigSource)
    la_bonne_alternance: ConfigSource = Field(default_factory=ConfigSource)
    ats: ConfigSource = Field(default_factory=ConfigSource)


class ConfigLogs(_Base):
    niveau: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    repertoire: str = "logs"
    rotation: Literal["quotidienne", "hebdomadaire"] = "quotidienne"
    retention_jours: Annotated[int, Field(gt=0)] = 30


class Config(_Base):
    envoi: ConfigEnvoi
    relance: ConfigRelance
    matching: ConfigMatching = Field(default_factory=ConfigMatching)
    generation: ConfigGeneration
    sources: ConfigSources = Field(default_factory=ConfigSources)
    logs: ConfigLogs = Field(default_factory=ConfigLogs)


DEFAUT_CHEMIN_CONFIG = Path("config.yaml")


def charger_config(chemin: Path | str | None = None) -> Config:
    """Charge et valide la configuration.

    Lève `FileNotFoundError` si le fichier est absent et `pydantic.ValidationError`
    s'il est invalide. Aucune valeur n'est devinée.
    """
    chemin = Path(chemin) if chemin is not None else DEFAUT_CHEMIN_CONFIG
    if not chemin.is_file():
        raise FileNotFoundError(
            f"configuration introuvable : {chemin}. "
            "Le dépôt fournit un `config.yaml` à la racine."
        )
    contenu = yaml.safe_load(chemin.read_text(encoding="utf-8")) or {}
    return Config.model_validate(contenu)


def chemin_base(config_env: dict[str, str] | None = None) -> Path:
    """Chemin de la base SQLite.

    Surchargeable par la variable d'environnement `JOB_AGENT_DB_PATH`, ce qui
    permet aux tests de travailler sur une base jetable.
    """
    env = config_env if config_env is not None else dict(os.environ)
    brut = (env.get("JOB_AGENT_DB_PATH") or "").strip()
    return Path(brut) if brut else Path("data") / "candidatures.db"
