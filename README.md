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
| `QUESTIONS_PHASE0.md` | Interview de cadrage — **à remplir** |

**Prochaine étape :** remplir `QUESTIONS_PHASE0.md` (au minimum les questions marquées 🔴) et valider le plan. Les Phases 1 et 2 peuvent démarrer sans attendre les réponses.

---

## Installation

Rédigée en Phase 7, quand il y aura quelque chose à installer.

---

## Sécurité

Aucun secret n'est versionné. `.env`, les jetons OAuth (`credentials.json`, `token.json`), la base de données et les CV sont exclus par `.gitignore` **depuis le premier commit**. Si un secret est un jour commité par erreur, il doit être considéré comme compromis et révoqué — le retirer de l'historique ne suffit pas.
