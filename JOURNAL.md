# JOURNAL — décisions techniques, alternatives, points bloquants

Ordre antichronologique : la session la plus récente en premier.

---

## Session 3 — 2026-08-05 — Phase 1 : le socle

Plan validé par Mathis. Réponses reçues sur la CAO, le statut ISEN et LinkedIn.
Phase 1 livrée : **76 tests au vert**.

### Réponses intégrées

| Question | Réponse | Effet |
|-|-|-|
| B5 — CAO | SolidWorks **et** Rhino 8 | Divergence tranchée : ce n'en était pas une, le CV était juste incomplet. Règle ajoutée : ne jamais écrire « maîtrise de la CAO » sans nommer le logiciel — le nom précis est ce qui parle à un recruteur technique. |
| B3 — ISEN | Admis, 1re année du cycle ingénieur sur 3 | `statut_candidature_isen: admis`. Le `[TROU]` sur la **nature et la durée du contrat** subsiste : savoir si l'engagement porte sur les 3 ans change l'argumentaire, et un engagement de 3 ans est un argument fort côté entreprise. |
| B1 — LinkedIn | URL fournie | Enregistrée. **Le slug se termine par `linkdin`, pas `linkedin`.** Peut-être volontaire, mais un lien mort dans la signature de chaque candidature se verrait — à vérifier une fois dans un navigateur. |

### D-09 — Cible Python `>=3.11` et non `3.12`

**Retenu :** `requires-python = ">=3.11"`.
**Raison :** le conteneur de développement tourne en 3.11.15 et le socle n'utilise
aucune nouveauté 3.12. Verrouiller sur 3.12 imposerait une mise à niveau
d'interpréteur sans contrepartie. La borne basse reste relevable le jour où un
besoin réel apparaît.
**Note :** `StrEnum` (3.11+) est utilisé — c'est bien la borne minimale, pas 3.10.

### D-10 — Le coupe-circuit avant le module d'envoi

**Retenu :** `job-agent stop` / `job-agent reprendre` livrés en Phase 1, alors que
l'envoi n'arrive qu'en Phase 4.
**Raison :** un frein qui n'existe qu'après le moteur n'est pas un frein. Le
verrou est un fichier sur disque (`data/ARRET_ENVOIS`), pas un état en mémoire :
il survit à l'arrêt du process et peut être posé à la main pendant qu'une
exécution est en cours. `exiger_envois_autorises()` est déjà en place ; le module
d'envoi n'aura qu'à l'appeler.

### D-11 — Les commandes non livrées échouent, elles ne se taisent pas

**Retenu :** `search`, `generate`, `review`, `send`, `check`, `report` sortent en
code 2 avec un message nommant la phase.
**Alternative écartée :** ne pas déclarer les commandes tant qu'elles n'existent
pas. Rejetée parce que `job-agent --help` sert alors de carte du projet.
**Raison du code non nul :** une commande qui rend la main sans rien faire est
indistinguable d'un succès dans un script. Sur un outil qui manipule des envois,
c'est le genre d'ambiguïté qui finit en incident.

### D-12 — Valeurs par défaut posées à la construction, pas au flush

**Problème rencontré :** `mapped_column(default=...)` n'est appliqué qu'à
l'INSERT. Une `Candidature` fraîchement construite avait donc `statut is None`,
et `changer_statut()` levait un `AttributeError` au lieu de refuser proprement la
transition — précisément le cas où l'on veut un garde-fou lisible.
**Retenu :** écouteurs `event.listens_for(Classe, "init")` qui posent les valeurs
par défaut dès la construction.
**Détecté par :** `test_sorties_accessibles_depuis_un_etat_non_terminal`.

### D-13 — Tri des événements sur `(date, id)` et non sur `date` seule

**Problème rencontré :** plusieurs transitions dans la même milliseconde donnent
un ordre de restitution instable — le journal d'une candidature pouvait
apparaître dans le désordre.
**Retenu :** `order_by="Evenement.date, Evenement.id"`.
**Détecté par :** `test_chaine_nominale_complete`.

### Deux autres bugs corrigés, tous deux trouvés par les tests

1. **Double rattachement de l'événement.** `Evenement(candidature=self, …)` suivi
   de `self.evenements.append(...)` établissait la relation deux fois ; sur une
   session en autoflush, l'événement était silencieusement perdu (SAWarning
   « add operation will not proceed »). Un journal qui perd des lignes viole le
   §6. Corrigé en ne gardant que l'`append`.
2. **Clés étrangères inactives.** SQLite ne les applique pas par défaut : une
   candidature pouvait référencer une offre inexistante sans que rien ne
   proteste. `PRAGMA foreign_keys=ON` posé à chaque connexion, et
   `test_cles_etrangeres_appliquees` vérifie que le PRAGMA est bien là.

### Choix de conception notables

- **`contact.source_email` est `NOT NULL`.** Le §6 dit qu'une adresse dont
  l'origine n'est pas traçable n'est pas utilisée ; le rendre optionnel aurait
  fait de cette règle une intention plutôt qu'une contrainte.
- **`verification_factuelle` n'est pas un booléen mais un `Literal[True]`.** Le
  §7.1 en fait une exigence, pas un réglage : la configuration refuse la valeur
  `false` au chargement.
- **`extra="forbid"` sur toute la configuration.** Une faute de frappe dans
  `config.yaml` (`quota_journalie`) lève une erreur au lieu d'être ignorée, ce
  qui ferait silencieusement retomber le quota sur sa valeur par défaut.
- **`StatutOffre.HORS_ZONE` est un état distinct de `ECARTEE`.** Le §3.3 impose
  qu'une offre hors zone soit signalée et non écartée : deux statuts séparés
  rendent la confusion impossible.
- **Test anti-dérive de schéma.** `test_migrations.py` compare le schéma produit
  par Alembic à celui des modèles. Sans lui, une colonne ajoutée sans migration
  ne se verrait qu'au premier plantage en exploitation.

### Sur la machine à états

Le §6 dit « sorties possibles à tout moment ». Implémenté littéralement, ce qui
autorise `detectee → reponse_positive` — une réponse positive avant tout envoi.
J'ai laissé la règle telle qu'écrite plutôt que d'ajouter une restriction non
demandée, mais c'est le seul endroit du schéma où une incohérence métier reste
représentable. À trancher si tu veux que je la resserre.

### Écart assumé avec le plan

Les **logs structurés avec rotation quotidienne** étaient prévus en Phase 1. Ils
sont reportés en Phase 2 : à ce stade il n'y a rien à journaliser, et une
infrastructure de logs sans producteur d'événements est un fichier de
configuration qu'on relira sans jamais l'avoir exercé.

### Ce qui reste à faire côté Mathis

- Passer le dépôt en privé — je n'ai pas d'outil pour le faire (l'API MCP
  n'expose que la création de dépôt, et `gh` n'est pas disponible).
- Fournir les identifiants France Travail, sans quoi la Phase 2 ne peut pas être
  testée contre du réel.

---

## Session 2 — 2026-08-05 — Réception du CV et d'une lettre de référence

### Contexte

Réception de `CV_Mathis_Baudoin.pdf` et de `Candidature_alternance_-_WENETCOM.docx`.
Ces deux documents lèvent l'essentiel des blocages B-01 et B-02 de la session 1.
Contenu extrait, structuré et versé dans `data/`.

### D-07 — Le dépôt est public : séparation des données personnelles

**Constat :** vérification faite via l'API GitHub, `Milooze/alternance` est
**public** (`"visibility": "public"`). Ce n'était mentionné nulle part dans le
cahier des charges et ça change plusieurs choses.

**Retenu :** séparation en deux catégories.

| Catégorie | Fichier | Versionné ? |
|-|-|-|
| Contenu professionnel (expériences, compétences, formation, projets) | `data/profil.yaml`, `data/faits.md`, `data/ton_reference.md` | ✅ oui |
| Coordonnées (téléphone, adresse postale, date de naissance, e-mail) | `data/identite.yaml` | ❌ non — modèle `identite.example.yaml` |
| CV en PDF | `data/cv/` | ❌ non |
| Contacts recruteurs | `data/entreprises_cibles.csv` | ❌ non — modèle `.example.csv` |

**Raison :** le contenu professionnel est déjà diffusé à des inconnus à chaque
candidature — le publier n'ajoute aucune exposition. La combinaison
téléphone + adresse postale + date de naissance, en revanche, est précisément ce
que les robots collectent sur GitHub, et elle n'a aucune raison d'y être. Même
raisonnement pour le CV, qui contient les deux.

**Conséquence non évidente, à ne pas oublier en Phase 6 :** le §4.1 impose que
les données de contact collectées « restent strictement locales ». Sur un dépôt
public, un `entreprises_cibles.csv` rempli d'adresses de recruteurs serait une
publication de données personnelles de tiers — un vrai problème RGPD, pas une
formalité. D'où son exclusion **avant** qu'il existe. Idem pour
`candidatures.db`, déjà exclue en session 1.

**Alternative écartée :** passer le dépôt en privé. C'est le choix de Mathis, pas
le mien, et la séparation ci-dessus reste de toute façon la bonne hygiène — un
dépôt privé peut être rendu public d'un clic.

**Vérification :** `git grep` sur les fichiers indexés pour le téléphone,
l'adresse, le code postal, la date de naissance et l'e-mail avant chaque commit.
Aucune occurrence.

### D-08 — Traçabilité des faits par champ `source`

**Retenu :** chaque entrée de `profil.yaml` et chaque section de `faits.md` porte
sa source : `cv`, `lm_wenetcom` ou `cdc` (cahier des charges).

**Raison :** le §7.1 exige qu'une affirmation soit traçable. Un fichier plat de
faits sans provenance rend la passe de vérification incapable de distinguer un
élément figurant au CV (que le recruteur va lire) d'un élément mentionné
seulement dans le cahier des charges. Ce n'est pas la même chose : affirmer en
lettre une compétence absente du CV joint crée une incohérence visible dans le
même e-mail.

### Divergences relevées entre les sources

Consignées sans arbitrage — je ne fusionne pas des sources qui se contredisent.

1. **CAO : SolidWorks (CV) vs Rhino 8 (cahier des charges).** Deux logiciels
   différents. Conservés séparément, question posée en B5. Aucune lettre ne doit
   parler d'une « maîtrise CAO » générique qui gommerait la différence.
2. **Intitulé ORECA :** « apprenti technicien — électronique embarquée » (CV) vs
   « technicien câbleur électrique » (cahier des charges). Deux formulations du
   même poste. Le CV fait foi, puisque c'est lui qui est joint à l'envoi.
3. **SPIE, chargé d'affaires (avril–juin 2025) :** absent du cahier des charges,
   découvert dans le CV. C'est le seul contrepoids non technique du dossier —
   utile pour tout poste à composante gestion de projet ou relation client.
4. **Rythme d'alternance :** `[À COMPLÉTER]` au cahier des charges, désormais
   établi à **2 semaines entreprise / 2 semaines école**, cohérent entre le CV et
   la lettre WENETCOM. C'est le seul point que le cahier qualifiait de
   « CRITIQUE » et il est maintenant tranché.
5. **Statut ISEN :** le CV et la lettre présentent l'intégration comme acquise
   (« j'intègre à la rentrée 2026 »). Le statut administratif — admis ou en
   attente — n'est explicité nulle part. Marqué `[TROU]` : c'est le genre
   d'affirmation qu'un recruteur peut vérifier.

### Apports nouveaux, absents du cahier des charges

- **Certifications et habilitations :** GIES niveau 1, ATEX, habilitations
  électriques B0/B1V/BR, travail en hauteur, accueil sécurité pétrochimique.
  C'est le différenciateur le plus fort du dossier face à un profil scolaire :
  seul élément prouvant une aptitude à intervenir sur site classé sans période
  d'adaptation. À exploiter systématiquement sur les offres industrielles.
- **Expériences étang de Berre datées et nommées :** Elengy (Fos-sur-Mer, 2024,
  instrumentiste terminal méthanier), TEP (Marseille, 2024, travaux
  électriques), SMRI (Martigues, étés 2022–2023, pétrochimie et robinetterie).
- **Compétences CV non listées au cahier des charges :** STM32, Zynq/Zybo, VHDL,
  automatisme PLC, instrumentation industrielle.
- **Baccalauréat :** Lycée Paul Langevin, Martigues, 2022, spécialités Maths et
  Sciences de l'Ingénieur, option Maths expertes.

### Sur la lettre WENETCOM

Utilisée uniquement comme calibrage stylistique (`data/ton_reference.md`), jamais
comme source factuelle réutilisable telle quelle.

Deux observations utiles pour les gabarits :

- **Elle fait 6 paragraphes ; le §7.2 en impose 4.** La correspondance retenue
  est documentée dans `ton_reference.md`. Le paragraphe supprimé est celui des
  qualités humaines : interchangeable d'une lettre à l'autre, donc sans valeur
  discriminante — exactement le « remplissage générique » que le §7.2 proscrit.
- **Le trait le plus fort de cette lettre est la reconnaissance explicite de
  l'écart de profil** (« Bien que mon parcours soit aujourd'hui davantage orienté
  vers les systèmes embarqués que vers l'administration réseau »). C'est ce qui
  la rend crédible. À conserver comme règle de génération quand l'offre s'écarte
  du profil, plutôt que de laisser le modèle broder une adéquation qui n'existe pas.

### État des blocages

| # | Blocage | État |
|-|-|-|
| B-01 | `profil.yaml` non renseignable | 🟢 **Levé pour l'essentiel.** Reste 7 `[TROU]` mineurs (LinkedIn, véhicule, mobilité, type de contrat, statut ISEN, certification anglais, sujets interdits). Aucun n'empêche de générer une lettre ; ils apparaîtront en clair dans la file de validation. |
| B-02 | Aucun CV | 🟢 **Levé.** `data/cv/cv_generaliste.pdf` en place. Les variantes motorsport et embarqué restent à produire (question B6). |
| B-03 | Clés API non confirmées | 🔴 Inchangé. |
| B-04 | *(nouveau)* Un seul échantillon de ton, sur un poste IT réseau — le registre motorsport, qui est la cible principale, n'est représenté par aucun échantillon. | 🟡 Non bloquant, mais dégrade la qualité du gabarit `motorsport`. |

### Ce qui reste vrai

Aucune ligne de code écrite. Les Phases 1 et 2 attendent toujours la validation
du plan ; elles ne dépendent d'aucune donnée de profil.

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
