"""Coupe-circuit d'envoi (§9 : « une commande qui stoppe tous les envois
programmés immédiatement »).

Le coupe-circuit est un fichier sur disque, pas un état en mémoire : il doit
survivre à l'arrêt du process et être posable à la main, y compris pendant
qu'une exécution est en cours.

Il est implémenté avant le module d'envoi, volontairement : le frein arrive
avant le moteur.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

NOM_FICHIER_ARRET = "ARRET_ENVOIS"


def chemin_verrou(repertoire: Path | str = "data") -> Path:
    return Path(repertoire) / NOM_FICHIER_ARRET


def envois_suspendus(repertoire: Path | str = "data") -> bool:
    return chemin_verrou(repertoire).is_file()


def suspendre_envois(motif: str | None = None, repertoire: Path | str = "data") -> Path:
    """Pose le coupe-circuit. Idempotent : re-poser un verrou existant le met à jour."""
    verrou = chemin_verrou(repertoire)
    verrou.parent.mkdir(parents=True, exist_ok=True)
    horodatage = datetime.now(timezone.utc).isoformat(timespec="seconds")
    lignes = [f"suspendu_le: {horodatage}"]
    if motif:
        lignes.append(f"motif: {motif}")
    verrou.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    return verrou


def reprendre_envois(repertoire: Path | str = "data") -> bool:
    """Retire le coupe-circuit. Retourne True s'il était posé."""
    verrou = chemin_verrou(repertoire)
    if verrou.is_file():
        verrou.unlink()
        return True
    return False


def motif_suspension(repertoire: Path | str = "data") -> str | None:
    verrou = chemin_verrou(repertoire)
    if not verrou.is_file():
        return None
    return verrou.read_text(encoding="utf-8").strip() or None


class EnvoisSuspendus(RuntimeError):
    """Levée par le module d'envoi quand le coupe-circuit est posé."""


def exiger_envois_autorises(repertoire: Path | str = "data") -> None:
    """À appeler avant tout envoi réel. Lève `EnvoisSuspendus` si le verrou est posé."""
    if envois_suspendus(repertoire):
        raise EnvoisSuspendus(
            f"envois suspendus par {chemin_verrou(repertoire)}. "
            "Lever le verrou avec `job-agent reprendre`."
        )
