# alternance — agent de candidature & relance automatisée

Outil local qui automatise la recherche d'alternance de bout en bout :

- **Module A — Veille.** Trouver des offres d'alternance / CDI correspondant au profil, sur plusieurs sources, en continu.
- **Module B — Candidature.** Générer une lettre de motivation adaptée à l'offre, sélectionner la bonne variante de CV, envoyer par e-mail.
- **Module C — Relance.** Détecter l'absence de réponse et relancer dans le même fil, selon une cadence bornée, jusqu'à réponse ou épuisement du nombre de relances autorisées.

Tout s'exécute sur la machine de l'utilisateur. Aucune donnée de contact ne sort ailleurs que vers l'API Gmail et l'API de génération de texte.

---

## État du projet

**Phases 0 à 2 terminées.** Le socle tourne et la veille France Travail collecte de vraies offres : 149 tests au vert, aucun appel réseau dans la suite de tests. Aucun e-mail ne peut encore partir — l'envoi arrive en Phase 4.

**Prochaine étape :** Phase 3, la génération de lettres. Elle a besoin d'une clé API Anthropic.

> **À savoir sur France Travail.** L'API ne fournit quasiment jamais d'adresse e-mail exploitable : le champ `contact.courriel` contient le plus souvent « Pour postuler, utiliser le lien suivant : … ». Les offres issues de cette source partent donc en file « à traiter à la main », avec la lettre générée et le lien de candidature. L'envoi automatique sera surtout alimenté par les pages carrières et les candidatures spontanées (Phase 6).

| Fichier | Rôle |
|-|-|
| `PROMPT_CLAUDE_CODE_job_agent.md` | Cahier des charges — source de vérité |
| `PLAN.md` | Découpage en phases, état d'avancement, décisions de stack |
| `JOURNAL.md` | Décisions techniques, alternatives écartées, bugs et correctifs |
| `QUESTIONS_PHASE0.md` | Interview de cadrage — quelques points restent ouverts |

---

## Démarrage

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -e ".[dev]"

cp .env.example .env                                  # puis remplir les clés
cp data/identite.example.yaml data/identite.yaml      # puis remplir
cp data/entreprises_cibles.example.csv data/entreprises_cibles.csv
# déposer les CV en PDF dans data/cv/

job-agent config       # valide config.yaml et affiche les paramètres retenus
alembic upgrade head   # crée la base (sauvegarde automatique si elle existe déjà)
job-agent statut       # vue d'ensemble
```

Tests : `pytest`

### Commandes

| Commande | État |
|-|-|
| `job-agent config` | Valide `config.yaml` et affiche les paramètres retenus |
| `job-agent statut` | Coupe-circuit, base, répartition des candidatures |
| `job-agent stop` / `reprendre` | **Coupe-circuit** : suspend tous les envois immédiatement |
| `job-agent db init` / `db backup` | Création et sauvegarde de la base |
| `job-agent search` | Interroge les sources actives et enregistre les offres |
| `job-agent offres` | Liste les offres en base, les mieux notées d'abord |
| `job-agent generate` | Phase 3 |
| `job-agent review` / `send` | Phase 4 |
| `job-agent check` | Phase 5 |
| `job-agent report` | Phase 7 |

Les commandes des phases non livrées sortent en **code 2** avec un message explicite : une commande qui rend la main sans rien faire est indistinguable d'un succès dans un script.

### Coupe-circuit

```bash
job-agent stop --motif "erreur repérée dans un gabarit"
```

Pose `data/ARRET_ENVOIS`. C'est un fichier, pas un état en mémoire : il survit à l'arrêt du process et peut être créé ou supprimé à la main. Tant qu'il est là, aucun envoi ne part.

---

## ⚠️ Ce dépôt est public

Les données sont séparées en conséquence. Ne jamais commiter un fichier de la colonne de droite.

| Versionné | **Jamais versionné** |
|-|-|
| `data/profil.yaml` — expériences, compétences, formation | `data/identite.yaml` — téléphone, adresse, date de naissance |
| `data/faits.md` — descriptions longues des projets | `data/cv/` — CV en PDF |
| `data/ton_reference.md` — calibrage stylistique | `data/entreprises_cibles.csv` — contacts recruteurs (RGPD, §4.1) |
| Les modèles `*.example.*` | `data/candidatures.db`, `logs/`, `.env`, jetons OAuth Google |

Le contenu professionnel est versionné parce qu'il est déjà envoyé à des inconnus à chaque candidature — le publier n'ajoute aucune exposition. La combinaison téléphone + adresse postale + date de naissance, elle, n'a rien à faire sur un dépôt public.

**Contrôle avant chaque commit :**

```bash
git grep -I -i -F "<numéro de téléphone>" -- $(git diff --cached --name-only)
```

Si un secret ou une donnée personnelle est commité par erreur, le considérer comme compromis : le retirer de l'historique ne suffit pas — révoquer la clé, et pour une donnée personnelle, partir du principe qu'elle a été indexée.

---

## Données de profil

`data/` contient la source de vérité factuelle. **Règle absolue (§7.1) : toute affirmation d'une lettre de motivation doit être traçable à une entrée de ces fichiers.** Rien n'est inventé ; ce qui manque apparaît comme `[TROU: ...]` et part en validation manuelle.

| Fichier | Contenu |
|-|-|
| `profil.yaml` | État civil professionnel, expériences, formation, compétences, certifications. Chaque entrée porte un champ `source` (`cv`, `lm_wenetcom`, `cdc`). |
| `faits.md` | Descriptions longues des projets, plus une section « ce que le dossier ne contient PAS » destinée à la passe de vérification. |
| `ton_reference.md` | Calibrage stylistique à partir des lettres écrites par Mathis. Usage stylistique uniquement. |
| `identite.yaml` | Coordonnées. **Non versionné.** |

### Installation des données locales

```bash
cp data/identite.example.yaml data/identite.yaml   # puis remplir
cp data/entreprises_cibles.example.csv data/entreprises_cibles.csv
# déposer les CV dans data/cv/
```

---

## Installation

Rédigée en Phase 7, quand il y aura quelque chose à installer.
