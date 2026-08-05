# JOURNAL — décisions techniques, alternatives, points bloquants

Ordre antichronologique : la session la plus récente en premier.

---

## Session 1 — 2026-08-05 — Phase 0

### Contexte

Dépôt vide (un `README.md` d'une ligne et un `.gitignore` C/C++). Réception du cahier des charges
`PROMPT_CLAUDE_CODE_job_agent.md`. Les questions du §12 ont été posées ; sans réponse à ce stade,
j'applique la règle §0.6 (« propose une option par défaut argumentée, et avance… mais documente le
choix ») et je m'arrête à la limite de la règle §0.1 : **aucune ligne de code produite**.

Livrables de la session : `PLAN.md`, `JOURNAL.md`, `QUESTIONS_PHASE0.md`, `.gitignore` durci,
`README.md` réécrit.

### Décisions

#### D-01 — Python 3.12 plutôt que TypeScript/Node

**Retenu :** Python 3.12.
**Alternative écartée :** TypeScript/Node.
**Raison :** trois dépendances du projet sont nettement plus matures en Python — `google-api-python-client`
(Gmail OAuth2, y compris la gestion des fils et des en-têtes `In-Reply-To`/`References`), SQLAlchemy +
Alembic pour des migrations sûres, et le parsing d'e-mails (`email`, `email.policy`) qui est dans la
bibliothèque standard. Node ferait le travail, mais avec plus de code à écrire pour le même résultat,
donc plus de surface de bug sur un module — l'envoi — où un bug se paie en réputation.
**Réversible :** oui, sans coût, tant que la Phase 1 n'a pas démarré.

#### D-02 — Exécutions ponctuelles avec rattrapage, plutôt qu'un process long

**Retenu :** conception « ponctuelle avec rattrapage ». Chaque lancement rejoue les tâches dues
(veille du jour, relances échues) sans jamais dépasser les quotas configurés.
**Alternative écartée :** APScheduler dans un process long.
**Raison :** l'OS et la disponibilité de la machine ne sont pas connus (question A1/A3 en attente).
Le mode ponctuel est un sur-ensemble fonctionnel : il marche sur une machine éteinte la nuit **et**
sur une machine allumée en permanence (déclenchement horaire par cron ou par le Planificateur de
tâches Windows). L'inverse n'est pas vrai — un process long sur une machine qui s'éteint fait sauter
des relances silencieusement, ce qui est exactement le mode de défaillance que le §1.3 cherche à éviter.
**Coût :** un peu plus de code (persistance de l'état des échéances), déjà nécessaire de toute façon
puisque la table `relance` porte `date_prevue`.
**Contrainte à ne pas oublier :** le rattrapage ne doit **jamais** servir de justification à un
dépassement de quota (§13, dernier point).

#### D-03 — PDF : Jinja2 → HTML → WeasyPrint, derrière une interface `RenduPDF`

**Retenu :** gabarits HTML/CSS rendus par WeasyPrint, isolés derrière une interface `RenduPDF`.
**Alternatives écartées :** LaTeX (rendu excellent mais dépendance lourde et pénible à installer,
surtout sous Windows) ; `docx` → PDF (nécessite LibreOffice ou Word, fragile en automatisation).
**Raison :** les gabarits en HTML/CSS sont versionnables, lisibles et modifiables par Mathis sans
outillage particulier. Le rendu WeasyPrint est propre pour une lettre d'une page.
**Réserve :** WeasyPrint dépend de Pango/Cairo, dont l'installation sous Windows est capricieuse.
D'où l'interface : si l'OS pose problème (question A1), on bascule sur `fpdf2` (pur Python, zéro
dépendance système) en ne touchant qu'un seul fichier. La décision finale attend la réponse A1.

#### D-04 — Modèles Anthropic : Sonnet pour le volume, Opus pour les candidatures prioritaires

**Retenu :** `claude-sonnet-5` par défaut pour la génération et la vérification factuelle ; modèle
Opus courant pour les entreprises `priorite = haute` ; `claude-haiku-4-5` pour la classification des
réponses non tranchées par les heuristiques.
**Note :** le cahier des charges mentionne `claude-sonnet-4-6`. Ce modèle existe toujours, mais
`claude-sonnet-5` lui est supérieur à tarif catalogue identique (3 $/15 $ par million de tokens,
avec un tarif d'introduction à 2 $/10 $ jusqu'au 2026-08-31). J'ai donc mis à jour la référence.
**Raison de la bascule Opus sur les prioritaires :** l'écart de coût par lettre est de l'ordre du
centime (voir `PLAN.md` §4). Sur une candidature ORECA, c'est un arbitrage sans discussion possible.
**Conséquence :** le nom du modèle est un paramètre de `config.yaml`, pas une constante en dur — il
doit être changeable sans toucher au code.

#### D-05 — Aucun code écrit en Phase 0

**Retenu :** livrer les documents de cadrage et m'arrêter là.
**Raison :** §0.1 du cahier des charges est explicite (« Avant d'écrire la moindre ligne de code…
Ne devine pas les informations manquantes »). Écrire le socle maintenant serait défendable — il ne
dépend d'aucune réponse — mais §10 fait de la validation du plan le critère de sortie de la Phase 0,
et court-circuiter ça sur le premier livrable donnerait le mauvais pli pour la suite du projet.

#### D-06 — `.gitignore` durci dès le premier commit

**Retenu :** exclusion de `.env`, `credentials.json`, `token.json`, `data/candidatures.db`,
`data/cv/`, `logs/`, plus les artefacts Python usuels. Le `.gitignore` d'origine (C/C++) est conservé
en fin de fichier, sans effet nuisible.
**Raison :** §0.9 et §11 — le `.gitignore` doit protéger les secrets **dès le premier commit**, pas
au moment où ils apparaissent. `data/cv/` est exclu parce qu'un CV contient adresse et téléphone :
aucune raison de le pousser sur un dépôt distant.

### Points bloquants

| # | Blocage | Phase impactée |
|-|-|-|
| B-01 | `data/profil.yaml` ne peut pas être rempli : dates, coordonnées, compétences précises, rythme d'alternance, expériences de l'étang de Berre. Le §7.1 interdit toute invention — sans ces données, chaque lettre serait un champ de `[TROU: ...]`. | **Phase 3** |
| B-02 | Aucun CV fourni dans `data/cv/`. La sélection de variante (§7.3) n'a rien à sélectionner. | **Phase 3** |
| B-03 | Clés API et comptes non confirmés (Anthropic, Google Cloud, France Travail). | Phases 2, 3, 4 |

Aucun de ces blocages n'empêche les Phases 1 et 2. Le chemin critique passe donc par la validation du
plan, pas par les réponses.

### Questions en attente

Toutes dans `QUESTIONS_PHASE0.md`. Les plus structurantes, par ordre d'impact :

1. **A1/A3 (OS et disponibilité)** — verrouille D-02 et D-03.
2. **B1–B4, B6 (profil et CV)** — bloque la Phase 3, cf. B-01/B-02.
3. **A4 (clés API)** — détermine si les Phases 3 et 4 se construisent contre des mocks ou en réel.
4. **C3 (zones géographiques)** — entre directement dans le scoring de pertinence (Phase 2).
5. **D1 (historique de candidatures)** — à importer avant les premiers envois, sinon le garde-fou
   « pas deux candidatures à la même entreprise en 30 jours » (§4.3) ignore tout ce qui précède l'outil.

### Observation, hors périmètre du cadrage

Le §4.3 du cahier des charges tranche déjà en faveur d'un plafond de relances contre l'idée de
« relancer jusqu'à réponse ». C'est le bon arbitrage et je n'ai rien à y ajouter — je le note ici
parce que c'est la contrainte qui a le plus de conséquences sur l'architecture du module C : la
machine à états doit avoir un état terminal `sans_suite` atteint automatiquement, et non un compteur
qu'on peut relancer par inadvertance.
