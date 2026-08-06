"""Interface en ligne de commande.

Les commandes des phases non livrées existent mais refusent de s'exécuter avec
un message explicite et un code de sortie non nul. Une commande qui ne fait rien
en silence est pire que pas de commande du tout.
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from dotenv import load_dotenv
from pydantic import ValidationError
from sqlalchemy import func, select

from job_agent import __version__, securite
from job_agent.config import DEFAUT_CHEMIN_CONFIG, charger_config, chemin_base
from job_agent.storage.db import creer_moteur, creer_session, initialiser_base, sauvegarder_base
from job_agent.storage.models import Candidature, Offre, StatutCandidature, StatutOffre

# Les secrets vivent dans `.env`, jamais dans `config.yaml`.
load_dotenv()

app = typer.Typer(
    help="Agent de veille, de candidature et de relance pour la recherche d'alternance.",
    no_args_is_help=True,
    add_completion=False,
)
app_db = typer.Typer(help="Gestion de la base de données.", no_args_is_help=True)
app.add_typer(app_db, name="db")

CODE_NON_IMPLEMENTE = 2


def _non_implemente(phase: int, quoi: str) -> None:
    typer.secho(
        f"Non implémenté : {quoi} arrive en Phase {phase}.\n"
        f"Voir PLAN.md pour l'état d'avancement.",
        fg=typer.colors.YELLOW,
        err=True,
    )
    raise typer.Exit(CODE_NON_IMPLEMENTE)


def _charger_ou_sortir(chemin: Path):
    try:
        return charger_config(chemin)
    except FileNotFoundError as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(1) from exc
    except ValidationError as exc:
        typer.secho(f"Configuration invalide ({chemin}) :", fg=typer.colors.RED, err=True)
        for erreur in exc.errors():
            emplacement = ".".join(str(p) for p in erreur["loc"])
            typer.secho(f"  · {emplacement} : {erreur['msg']}", fg=typer.colors.RED, err=True)
        raise typer.Exit(1) from exc


# ---------------------------------------------------------------------------
# Général
# ---------------------------------------------------------------------------


@app.command()
def version() -> None:
    """Affiche la version."""
    typer.echo(f"job-agent {__version__}")


@app.command("config")
def config_cmd(
    chemin: Annotated[Path, typer.Option("--chemin", "-c", help="Fichier de configuration.")] = DEFAUT_CHEMIN_CONFIG,
) -> None:
    """Valide `config.yaml` et affiche les paramètres retenus."""
    cfg = _charger_ou_sortir(chemin)
    typer.secho(f"✓ {chemin} valide", fg=typer.colors.GREEN)
    envoi = cfg.envoi
    creneaux = ", ".join(f"{c.debut:%H:%M}–{c.fin:%H:%M}" for c in envoi.creneaux)
    typer.echo(
        f"\nEnvoi\n"
        f"  mode              : {'DRY-RUN (aucun envoi réel)' if envoi.dry_run else 'RÉEL'}\n"
        f"  quota journalier  : {envoi.quota_journalier}\n"
        f"  quota hebdo visé  : {envoi.quota_hebdomadaire}\n"
        f"  délai entre envois: {envoi.delai_min_minutes}–{envoi.delai_max_minutes} min\n"
        f"  jours             : {', '.join(envoi.jours_autorises)}\n"
        f"  créneaux          : {creneaux} ({envoi.fuseau})\n"
        f"\nRelance\n"
        f"  nombre max        : {cfg.relance.nombre_max}\n"
        f"  échéances         : J+{', J+'.join(str(j) for j in cfg.relance.delais_jours)}\n"
        f"  délai même entrep.: {cfg.relance.delai_min_meme_entreprise_jours} jours\n"
        f"\nGénération\n"
        f"  volume            : {cfg.generation.modele}\n"
        f"  priorité haute    : {cfg.generation.modele_priorite_haute}\n"
        f"  classification    : {cfg.generation.modele_classification}\n"
    )


@app.command()
def statut(
    chemin: Annotated[Path, typer.Option("--chemin", "-c")] = DEFAUT_CHEMIN_CONFIG,
) -> None:
    """Vue d'ensemble : coupe-circuit, base, répartition des candidatures."""
    cfg = _charger_ou_sortir(chemin)

    if securite.envois_suspendus():
        typer.secho("⛔ Envois SUSPENDUS", fg=typer.colors.RED, bold=True)
        motif = securite.motif_suspension()
        if motif:
            for ligne in motif.splitlines():
                typer.echo(f"   {ligne}")
    else:
        mode = "dry-run" if cfg.envoi.dry_run else "réel"
        typer.secho(f"✓ Envois autorisés (mode {mode})", fg=typer.colors.GREEN)

    base = chemin_base()
    if not base.is_file():
        typer.echo(f"\nBase : absente ({base}). Créer avec `job-agent db init`.")
        return

    typer.echo(f"\nBase : {base}")
    moteur = creer_moteur(base)
    with creer_session(moteur) as session:
        total_offres = session.scalar(select(func.count()).select_from(Offre)) or 0
        typer.echo(f"  offres      : {total_offres}")
        lignes = session.execute(
            select(Candidature.statut, func.count())
            .group_by(Candidature.statut)
            .order_by(func.count().desc())
        ).all()
        total = sum(n for _, n in lignes)
        typer.echo(f"  candidatures: {total}")
        for statut_valeur, nombre in lignes:
            nom = statut_valeur.value if isinstance(statut_valeur, StatutCandidature) else statut_valeur
            typer.echo(f"      {nom:<18} {nombre}")


# ---------------------------------------------------------------------------
# Coupe-circuit
# ---------------------------------------------------------------------------


@app.command()
def stop(
    motif: Annotated[str, typer.Option("--motif", "-m", help="Raison de la suspension.")] = "",
) -> None:
    """Coupe-circuit : suspend immédiatement tous les envois (§9)."""
    verrou = securite.suspendre_envois(motif or None)
    typer.secho(f"⛔ Envois suspendus. Verrou : {verrou}", fg=typer.colors.RED, bold=True)
    typer.echo("Lever avec `job-agent reprendre`.")


@app.command()
def reprendre(
    oui: Annotated[bool, typer.Option("--oui", help="Ne pas demander confirmation.")] = False,
) -> None:
    """Lève le coupe-circuit."""
    if not securite.envois_suspendus():
        typer.echo("Aucun verrou posé : les envois sont déjà autorisés.")
        return
    if not oui:
        typer.confirm("Lever le coupe-circuit et réautoriser les envois ?", abort=True)
    securite.reprendre_envois()
    typer.secho("✓ Coupe-circuit levé.", fg=typer.colors.GREEN)


# ---------------------------------------------------------------------------
# Base de données
# ---------------------------------------------------------------------------


@app_db.command("init")
def db_init() -> None:
    """Crée les tables manquantes (sauvegarde préalable si la base existe)."""
    base = chemin_base()
    sauvegarde = sauvegarder_base(base)
    if sauvegarde:
        typer.echo(f"Sauvegarde préalable : {sauvegarde}")
    initialiser_base(creer_moteur(base))
    typer.secho(f"✓ Base prête : {base}", fg=typer.colors.GREEN)


@app_db.command("backup")
def db_backup() -> None:
    """Sauvegarde la base immédiatement."""
    sauvegarde = sauvegarder_base()
    if sauvegarde is None:
        typer.echo("Aucune base à sauvegarder.")
        raise typer.Exit(1)
    typer.secho(f"✓ Sauvegarde : {sauvegarde}", fg=typer.colors.GREEN)


# ---------------------------------------------------------------------------
# Phases à venir
# ---------------------------------------------------------------------------


@app.command()
def search(
    chemin: Annotated[Path, typer.Option("--chemin", "-c")] = DEFAUT_CHEMIN_CONFIG,
    limite: Annotated[int, typer.Option("--limite", "-n", help="Plafonne les résultats par source.")] = 0,
) -> None:
    """Interroge les sources actives et enregistre les offres trouvées."""
    from job_agent import veille

    cfg = _charger_ou_sortir(chemin)
    if limite > 0:
        cfg.sources.france_travail.limite_par_recherche = limite

    sources = veille.sources_actives(cfg)
    if not sources:
        typer.secho("Aucune source active dans config.yaml.", fg=typer.colors.YELLOW, err=True)
        raise typer.Exit(1)

    typer.echo(f"Sources : {', '.join(s.nom for s in sources)}")
    moteur = creer_moteur()
    initialiser_base(moteur)
    with creer_session(moteur) as session:
        rapport = veille.executer(session, sources, cfg)

    for erreur in rapport.erreurs:
        typer.secho(f"⚠ {erreur}", fg=typer.colors.YELLOW, err=True)

    typer.echo(
        f"\n{rapport.offres_recues} offres reçues\n"
        f"  doublons écartés : {rapport.doublons_ecartes}\n"
        f"  nouvelles        : {rapport.nouvelles}\n"
        f"  déjà connues     : {rapport.deja_connues}\n"
        f"  hors zone        : {rapport.hors_zone}   (signalées, pas écartées)\n"
        f"  exclues (mots-clés) : {rapport.exclues}\n"
        f"  avec adresse e-mail : {rapport.avec_email}\n"
        f"  à traiter à la main : {rapport.a_traiter_a_la_main}"
    )
    if rapport.erreurs:
        raise typer.Exit(1)


@app.command()
def offres(
    limite: Annotated[int, typer.Option("--limite", "-n")] = 20,
    minimum: Annotated[float, typer.Option("--min", help="Score minimal.")] = 0.0,
    tout: Annotated[bool, typer.Option("--tout", help="Inclure écartées et hors zone.")] = False,
) -> None:
    """Liste les offres en base, les mieux notées d'abord."""
    base = chemin_base()
    if not base.is_file():
        typer.echo("Aucune base. Lancer `job-agent search`.")
        raise typer.Exit(1)

    with creer_session(creer_moteur(base)) as session:
        requete = select(Offre).order_by(Offre.score_pertinence.desc().nulls_last())
        if not tout:
            requete = requete.where(Offre.statut != StatutOffre.ECARTEE)
        if minimum > 0:
            requete = requete.where(Offre.score_pertinence >= minimum)

        lignes = list(session.scalars(requete.limit(limite)))
        if not lignes:
            typer.echo("Aucune offre correspondante.")
            return

        for offre_ligne in lignes:
            score = offre_ligne.score_pertinence or 0.0
            couleur = (
                typer.colors.GREEN
                if score >= 0.6
                else typer.colors.YELLOW
                if score >= 0.35
                else typer.colors.RED
            )
            marqueur = " [HORS ZONE]" if offre_ligne.statut is StatutOffre.HORS_ZONE else ""
            typer.secho(f"\n{score:.2f}  {offre_ligne.intitule[:70]}{marqueur}", fg=couleur, bold=True)
            typer.echo(f"      {offre_ligne.entreprise.nom} — {offre_ligne.lieu or 'lieu inconnu'}")
            if offre_ligne.score_raisons:
                typer.echo(f"      {offre_ligne.score_raisons}")
            if offre_ligne.url:
                typer.echo(f"      {offre_ligne.url}")


@app.command()
def generate() -> None:
    """Génère lettre de motivation et sélection de CV pour une offre. (Phase 3)"""
    _non_implemente(3, "la génération de lettres")


@app.command()
def review() -> None:
    """File de validation : approuver, modifier ou rejeter. (Phase 4)"""
    _non_implemente(4, "la file de validation")


@app.command()
def send() -> None:
    """Envoie les candidatures approuvées. (Phase 4)"""
    _non_implemente(4, "l'envoi")


@app.command()
def check() -> None:
    """Lit les réponses reçues et met à jour les séquences. (Phase 5)"""
    _non_implemente(5, "la lecture des réponses")


@app.command()
def report() -> None:
    """Rapport d'activité. (Phase 7)"""
    _non_implemente(7, "les rapports")


if __name__ == "__main__":  # pragma: no cover
    app()
