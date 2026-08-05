# PLAN — Agent de candidature & relance automatisée

> Source de vérité : `PROMPT_CLAUDE_CODE_job_agent.md` (cahier des charges).
> Ce fichier est mis à jour à la fin de chaque session de travail.

**Dernière mise à jour :** 2026-08-05 — fin de session 3 (Phase 1 livrée, 76 tests au vert).

---

## 1. État d'avancement

| Phase | Contenu | Livrable vérifiable | État |
|-|-|-|-|
| **0** | Interview + choix de stack + `PLAN.md` | Questions posées, plan validé par Mathis | ✅ **Terminée** — plan validé le 2026-08-05 |
| **1** | Socle : structure, config, DB, modèles, CLI vide, tests | `pytest` vert, `job-agent --help` fonctionne | ✅ **Terminée** — 76 tests au vert |
| **2** | Module A — France Travail + dédoublonnage + scoring + `job-agent search` | Offres réelles en base, consultables | 🟡 **Prochaine** — nécessite les identifiants France Travail |
| **3** | Module B — profil, gabarits, génération LM, vérification factualité, export PDF, **sans envoi** | 5 lettres générées à relire | ⚪ Non démarrée |
| **4** | Envoi Gmail : OAuth, dry-run, vérifs pré-envoi, file de validation, quotas, fenêtres horaires | 1 e-mail réel vers l'adresse de test | ⚪ Non démarrée |
| **5** | Module C — lecture des réponses, classification, moteur de relance, planification | Séquence complète simulée | ⚪ Non démarrée |
| **6** | Sources supplémentaires (La Bonne Alternance, ATS des cibles) | ≥ 3 sources actives | ⚪ Non démarrée |
| **7** | Dashboard, rapports, packaging, README, sauvegarde DB | Installation depuis zéro via le README | ⚪ Non démarrée |

**Règle :** on ne passe pas à la phase suivante sans l'accord explicite de Mathis (§10 du cahier des charges).

---

## 2. Décisions de stack (proposées — à confirmer)

Ces choix sont les défauts retenus faute de réponse à la Phase 0. Chacun est argumenté dans `JOURNAL.md` et reste révisable **sans coût** tant que la Phase 1 n'a pas démarré.

| Sujet | Choix par défaut | Pourquoi |
|-|-|-|
| Langage | **Python 3.12** | Écosystème le plus complet pour ce pipeline précis (Gmail API, parsing, planification, PDF, tests). |
| Base de données | **SQLite** + SQLAlchemy 2.x + Alembic | Fichier local, zéro serveur, migrations versionnées. Sauvegarde = copie de fichier. |
| CLI | **Typer** | Typage natif, `--help` généré, sous-commandes lisibles. |
| Planification | **Exécutions ponctuelles avec rattrapage** | Plus robuste : une machine éteinte ne fait pas sauter une relance. Fonctionne aussi bien en mode continu (cron/planificateur toutes les heures). |
| PDF | **Jinja2 → HTML → WeasyPrint**, derrière une interface `RenduPDF` | Rendu propre, gabarits versionnables en HTML/CSS. WeasyPrint a des dépendances système ; l'interface permet de basculer sur `fpdf2` (zéro dépendance) si l'OS pose problème. |
| Génération de texte | **API Anthropic** — `claude-sonnet-5` pour le volume | ~0,04 $ par lettre (génération + vérification factuelle). Montée en gamme sur le modèle Opus pour les entreprises `priorite = haute`. Détail des coûts en §4. |
| Interface | **CLI d'abord**, dashboard web en Phase 7 | Conforme au découpage §10 du cahier des charges. |
| Tests | **pytest** + mocks Gmail/Anthropic | Aucun test ne doit envoyer d'e-mail ni consommer de crédit API (§11). |

---

## 3. Détail des phases

### Phase 0 — Interview et cadrage *(en cours)*

- [x] Lecture et analyse du cahier des charges
- [x] `QUESTIONS_PHASE0.md` — les 17 questions du §12 sous forme remplissable
- [x] `PLAN.md` (ce fichier)
- [x] `JOURNAL.md` initialisé
- [x] `.gitignore` durci (secrets, base, logs, PDF de CV)
- [ ] **Réponses de Mathis** (bloquant pour la Phase 3, pas pour les Phases 1–2)
- [ ] Validation du plan

### Phase 1 — Socle ✅

- [x] Arborescence `src/job_agent/`, `data/`, `tests/`, `migrations/`
- [x] `pyproject.toml`, environnement virtuel, dépendances déclarées
- [x] `config.yaml` + chargeur validé (Pydantic) — quotas, cadences, fenêtres horaires, seuils
- [x] `.env.example` (aucune valeur réelle)
- [x] Modèles SQLAlchemy : `entreprise`, `contact`, `offre`, `candidature`, `relance`, `evenement`
- [x] Machine à états `Candidature` + journalisation systématique des transitions
- [x] Migration Alembic initiale + **sauvegarde automatique de la base avant migration**
- [x] Squelette CLI Typer — les commandes non livrées échouent explicitement (code 2)
- [x] **Coupe-circuit** (`job-agent stop` / `reprendre`) — livré avant le module d'envoi
- [ ] Logs structurés horodatés avec rotation quotidienne — *reporté en Phase 2, où il y aura enfin quelque chose à journaliser*
- [x] Tests : config, modèles, transitions interdites, sauvegarde, CLI, dérive de schéma

**Critère de sortie atteint :** 76 tests au vert, `job-agent --help` liste toutes les commandes.

Ce que le socle garantit déjà, avant même qu'un e-mail puisse partir :

| Garantie | Mécanisme |
|-|-|
| Aucune transition d'état silencieuse | `changer_statut()` est le seul chemin ; il valide et journalise |
| Aucune ligne de candidature perdue | Pas de suppression en cascade ; `evenement` est append-only |
| Aucune adresse non traçable | `contact.source_email` est `NOT NULL` |
| Aucune offre remontée deux fois | `offre.hash_dedup` unique |
| Aucune sauvegarde écrasée | Suffixe incrémental si collision d'horodatage |
| Vérification factuelle non désactivable | Rejetée à la validation de `config.yaml` |
| Envois coupables à tout instant | Verrou sur disque, survit à l'arrêt du process |

### Phase 2 — Module A (veille)

- [ ] Interface `SourceOffres.chercher(criteres) -> list[Offre]`
- [ ] Connecteur **API France Travail** : auth, pagination, quota, cache, gestion d'erreurs
- [ ] Normalisation des offres vers le modèle interne
- [ ] Dédoublonnage par `hash_dedup` (entreprise + intitulé + lieu normalisés)
- [ ] Scoring de pertinence : intitulé, secteur, contrat, **distance géographique**, mots-clés techniques
- [ ] Marquage explicite `hors_zone` (jamais d'écartement silencieux — §3.3)
- [ ] `job-agent search` + `job-agent offres list`
- [ ] Tests avec réponses API figées (fixtures), zéro appel réseau

**Critère de sortie :** des offres réelles en base, consultables et triées par score.

### Phase 3 — Module B (candidature, sans envoi)

- [x] `data/profil.yaml` + `data/faits.md` remplis à partir du CV et de la lettre WENETCOM *(7 `[TROU]` mineurs restants, non bloquants)*
- [x] `data/ton_reference.md` — calibrage stylistique à partir de la lettre WENETCOM
- [x] `data/cv/cv_generaliste.pdf` en place *(variantes motorsport et embarqué à produire)*
- [ ] Gabarits `templates/` : motorsport, embarqué/logiciel, test & validation, spontanée
- [ ] Générateur de LM : prompt ne recevant **que** le profil + l'offre
- [ ] **Passe de vérification factuelle** (second appel, prompt dédié) → marqueurs `[TROU: ...]`
- [ ] Sélection automatique de la variante de CV + justification loguée
- [ ] Export PDF, nommage `BAUDOIN_Mathis_CV_Entreprise.pdf`, poids total < 2 Mo
- [ ] `job-agent generate --offre <id>`
- [ ] Tests : aucune affirmation hors profil ne passe la vérification (cas construits)

**Critère de sortie :** 5 lettres générées à partir de vraies offres, relues par Mathis.

### Phase 4 — Envoi Gmail

- [ ] OAuth2 Google (scopes `gmail.send`, `gmail.readonly`, `gmail.modify`), token hors dépôt
- [ ] **`--dry-run` par défaut** au premier lancement
- [ ] Vérifications pré-envoi bloquantes : nom d'entreprise présent et orthographié, aucun `[TROU:`, aucun placeholder, pièces jointes présentes et non vides, destinataire non blacklisté, pas de candidature < 30 jours à la même entreprise
- [ ] File de validation `job-agent review` (approuver / modifier / rejeter)
- [ ] Quotas (défaut 25/jour), délai aléatoire 2–8 min, fenêtres mar–jeu 8h30–11h / 14h–16h30 Europe/Paris, exclusion week-ends et jours fériés
- [ ] **Kill switch** `job-agent stop`
- [ ] Mode semi-automatique (seuil de score) — `priorite = haute` toujours en validation manuelle
- [ ] Tests : aucun envoi réel, quotas et fenêtres testés sur horloge simulée

**Critère de sortie :** un e-mail réel complet envoyé à l'adresse de test de Mathis.

### Phase 5 — Module C (relance)

- [ ] Lecture des fils Gmail par `thread_id`
- [ ] Classification en 2 temps : heuristiques (`Auto-Submitted`, `X-Autoreply`, `mailer-daemon`, mots-clés) puis LLM sur les cas ambigus
- [ ] Classes : réponse humaine +/−, entretien, demande d'info, accusé auto, absence bureau, rebond dur/temporaire, désinscription, hors sujet
- [ ] Actions : arrêt de séquence, blacklist définitive, replanification, **notification prioritaire** sur demande d'entretien
- [ ] Moteur de séquence J+0 / J+8 / J+21 puis `sans_suite`, plafond paramétrable
- [ ] Relances **toujours dans le fil** (`In-Reply-To` / `References`)
- [ ] **Aucune réponse automatique à un recruteur** — brouillon proposé au maximum
- [ ] Rattrapage des échéances manquées au démarrage, sans dépassement de quota
- [ ] Tests : séquence complète simulée sur boîte de test

### Phase 6 — Sources supplémentaires

- [ ] API La Bonne Alternance (offres + entreprises à démarcher)
- [ ] Connecteurs ATS pour les entreprises cibles (Greenhouse, Lever, SmartRecruiters, Teamtailor, Workday, WTTJ)
- [ ] Flux RSS génériques
- [ ] Respect de `robots.txt` et des rate limits ; **aucun scraping de LinkedIn**

### Phase 7 — Finition

- [ ] Dashboard local en lecture (FastAPI + page unique)
- [ ] Rapport quotidien console + rapport hebdomadaire
- [ ] `README.md` complet : installation depuis zéro
- [ ] Sauvegarde/restauration de la base
- [ ] Packaging et procédure de mise en service

---

## 4. Budget API estimé

Tarifs Anthropic au 2026-06-24, par million de tokens :

| Modèle | Entrée | Sortie |
|-|-|-|
| `claude-sonnet-5` | 3,00 $ (tarif d'intro 2,00 $ jusqu'au 2026-08-31) | 15,00 $ (intro 10,00 $) |
| Tier Opus | 5,00 $ | 25,00 $ |
| `claude-haiku-4-5` | 1,00 $ | 5,00 $ |

**Estimation par candidature** (génération + passe de vérification factuelle) : environ 10 000 tokens d'entrée et 1 500 de sortie, soit **≈ 0,05 $ sur `claude-sonnet-5`**. À 20 candidatures/semaine : **≈ 1 $/semaine**. Le coût n'est pas un facteur limitant ; la qualité l'est. D'où la montée en gamme sur le modèle Opus pour les entreprises `priorite = haute` (ORECA, Thales), où l'écart de coût est négligeable au regard de l'enjeu.

La classification des réponses (Phase 5) est un cas d'usage court et simple : `claude-haiku-4-5` suffit, et seulement pour les cas que les heuristiques n'ont pas tranchés.

---

## 5. Points ouverts

Suivis en détail dans `JOURNAL.md` §Questions en attente.

1. **OS et disponibilité de la machine** → conditionne la planification et le backend PDF.
2. **Comptes et clés API** (Anthropic, Google Cloud, France Travail) → conditionne les Phases 2, 3 et 4.
3. ~~Données de profil~~ → **levé** en session 2 par le CV et la lettre WENETCOM. Reste 7 `[TROU]` mineurs, listés ci-dessous.
4. ~~CV en PDF~~ → **levé**. Les variantes `cv_motorsport.pdf` et `cv_embarque.pdf` restent à produire (question B6).
5. **Stratégie** : volume hebdomadaire, zones acceptées, entreprises prioritaires et exclues.
6. **Échantillons de ton manquants** → un seul disponible (WENETCOM, poste IT réseau). Le registre motorsport, cible principale, n'est représenté par aucun échantillon.

### `[TROU]` restants dans le profil

Aucun n'empêche de générer une lettre ; ils apparaîtront en clair dans la file de validation.

| Champ | Où | Impact si non renseigné |
|-|-|-|
| URL LinkedIn | `identite.yaml` | Signature d'e-mail incomplète (§7.4) |
| Véhicule personnel | `profil.yaml` | Permis B attesté ; mobilité réelle non démontrable |
| Rayon de mobilité, déménagement | `profil.yaml` | Scoring géographique dégradé (Phase 2) |
| Type et durée de contrat | `profil.yaml` | Paragraphe P4 « modalités pratiques » incomplet |
| Statut administratif ISEN | `profil.yaml` | **Le plus sensible** : affirmation vérifiable par un recruteur |
| Certification anglais | `profil.yaml` | Aucun niveau chiffré affirmable |
| Sujets interdits en lettre | `profil.yaml` | Aucun garde-fou éditorial |

Les Phases 1 et 2 ne dépendent d'aucun de ces points et peuvent démarrer dès validation du plan.

---

## 6. Confidentialité — le dépôt est public

`Milooze/alternance` est un dépôt **public**. Le partage des données est donc :

| Versionné | Non versionné (`.gitignore`) |
|-|-|
| `data/profil.yaml` — expériences, compétences, formation | `data/identite.yaml` — téléphone, adresse, date de naissance |
| `data/faits.md` — descriptions de projets | `data/cv/` — CV en PDF |
| `data/ton_reference.md` — calibrage stylistique | `data/entreprises_cibles.csv` — contacts recruteurs (RGPD §4.1) |
| Les `*.example.*` correspondants | `data/candidatures.db`, `logs/`, `.env`, jetons OAuth |

Contrôle systématique avant chaque commit : `git grep` sur les fichiers indexés
pour le téléphone, l'adresse, le code postal, la date de naissance et l'e-mail.
