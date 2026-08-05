# alternance — agent de candidature & relance automatisée

Outil local qui automatise la recherche d'alternance de bout en bout :

- **Module A — Veille.** Trouver des offres d'alternance / CDI correspondant au profil, sur plusieurs sources, en continu.
- **Module B — Candidature.** Générer une lettre de motivation adaptée à l'offre, sélectionner la bonne variante de CV, envoyer par e-mail.
- **Module C — Relance.** Détecter l'absence de réponse et relancer dans le même fil, selon une cadence bornée, jusqu'à réponse ou épuisement du nombre de relances autorisées.

Tout s'exécute sur la machine de l'utilisateur. Aucune donnée de contact ne sort ailleurs que vers l'API Gmail et l'API de génération de texte.

---

## État du projet

**Phase 0 — cadrage.** Le code n'a pas encore démarré.

| Fichier | Rôle |
|-|-|
| `PROMPT_CLAUDE_CODE_job_agent.md` | Cahier des charges — source de vérité |
| `PLAN.md` | Découpage en phases, état d'avancement, décisions de stack |
| `JOURNAL.md` | Décisions techniques, alternatives écartées, points bloquants |
| `QUESTIONS_PHASE0.md` | Interview de cadrage — **à compléter** |

**Prochaine étape :** valider le plan. Les Phases 1 et 2 peuvent démarrer immédiatement — elles ne dépendent d'aucune réponse restante.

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
