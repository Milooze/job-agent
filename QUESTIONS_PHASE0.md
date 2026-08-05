# Phase 0 — Interview

> **Mathis :** réponds directement sous chaque question, dans ce fichier, puis commite-le
> (ou colle simplement tes réponses dans la conversation, au choix).
> Tout ce que tu ne remplis pas restera un `[TROU: ...]` visible — je n'inventerai rien (§7.1 du cahier des charges).
>
> **⚠️ Ce dépôt est public.** Ne mets ici aucune clé API. Les coordonnées personnelles
> vont dans `data/identite.yaml`, qui n'est pas versionné.

**Mise à jour 2026-08-05 :** le CV et la lettre WENETCOM ont répondu à une bonne partie
de la section B. Statut : ✅ répondu · 🟡 partiel · ⬜ en attente.

---

## A. Technique

**⬜ A1. Quel OS, et quelle version de Python déjà installée ?**
> *Défaut appliqué si sans réponse : Python 3.12, planification par exécutions ponctuelles (compatible tous OS).*
> **Réponse :**

**⬜ A2. Python ou TypeScript ?**
> *Défaut : Python 3.12 — argumenté dans `JOURNAL.md` (D-01).*
> **Réponse :**

**⬜ A3. La machine reste-t-elle allumée en continu, ou par intermittence ?**
> *Défaut : intermittence, avec rattrapage des tâches manquées au démarrage.*
> **Réponse :**

**⬜ A4. Quels comptes / clés as-tu déjà ?** (coche)
- [ ] Clé API Anthropic — *nécessaire Phase 3*
- [ ] Projet Google Cloud avec API Gmail activée — *nécessaire Phases 4 et 5*
- [ ] Compte France Travail (`francetravail.io`) — *nécessaire Phase 2*
> *Pour chaque case non cochée, je rédige la procédure d'inscription pas-à-pas dans le README. Ne colle jamais de clé ici : elles vont dans `.env`, qui n'est pas versionné.*
> **Réponse :**

**⬜ A5. Dashboard web dès le départ, ou CLI seule d'abord ?**
> *Défaut : CLI d'abord, dashboard en Phase 7 (conforme au §10).*
> **Réponse :**

---

## B. Profil et documents

**🟡 B1. Coordonnées** — *résolu par le CV, sauf un point*
- ✅ E-mail : renseigné dans `data/identite.yaml`
- ✅ Téléphone : renseigné dans `data/identite.yaml`
- ✅ Adresse : renseignée dans `data/identite.yaml` (en-tête de la lettre WENETCOM)
- ⬜ **LinkedIn : le CV affiche « LinkedIn : Mathis Baudoin » en texte simple, sans lien cliquable. Il me faut l'URL complète.**
- ⬜ GitHub / portfolio : rien au CV. Tu en as un ?
> **Réponse :**

**🟡 B2. Mobilité**
- ✅ Permis B : confirmé au CV
- ⬜ **Véhicule personnel ?** (le permis seul ne suffit pas à démontrer la mobilité à un recruteur)
- ⬜ **Rayon accepté autour de Marseille ?** (entre directement dans le scoring géographique)
- ⬜ **Déménagement possible ? Vers où ?**
> **Réponse :**

**🟡 B3. Alternance / école**
- ✅ **Rythme : 2 semaines entreprise / 2 semaines école** — cohérent entre le CV et la lettre WENETCOM. C'était le point que le cahier des charges qualifiait de « CRITIQUE », il est tranché.
- ✅ Date de démarrage : septembre 2026
- 🟡 **Statut ISEN : à confirmer.** Le CV dit « j'intègre à la rentrée 2026 » et la lettre « prochainement élève ingénieur à l'ISEN » — les deux présentent l'admission comme acquise, mais le statut administratif n'est explicité nulle part. C'est le genre d'affirmation qu'un recruteur peut vérifier, donc je préfère te le demander : **admis définitivement, ou en attente de résultat ?**
- ⬜ **Type et durée de contrat visés** : apprentissage 3 ans ? professionnalisation ? Nécessaire pour le paragraphe « modalités pratiques » (§7.2 P4).
> **Réponse :**

**✅ B4. Expériences antérieures** — *résolu par le CV*

Récupéré et structuré dans `data/profil.yaml` :
- **Elengy** (Fos-sur-Mer, 2024) — instrumentiste sur terminal méthanier
- **TEP** (Marseille, 2024) — opérateur travaux électriques sur chantiers
- **SMRI** (Martigues, étés 2022–2023) — site pétrochimique et robinetterie industrielle
- **SPIE** (Aix-en-Provence, avril–juin 2025) — chargé d'affaires *(absente du cahier des charges, découverte au CV)*

Corrige-moi si une date ou un intitulé est inexact.
> **Réponse :**

**🟡 B5. Compétences**
- 🟡 **Électronique / CAO — divergence à trancher.** Ton CV liste **SolidWorks** ; le cahier des charges cite **Rhino 8** pour l'intégration mécanique de la Test Box. Ce sont deux logiciels différents, je ne les fusionne pas. Tu utilises les deux ? Lequel mettre en avant selon le type de poste ?
- ✅ Logiciel : Python (vision, robot Ned2), langage C, VHDL — au CV
- 🟡 **Anglais : le CV dit « technique », sans certification.** Tu as un TOEIC ou équivalent, même ancien ? Sans score, aucune lettre ne pourra affirmer un niveau chiffré.
- ✅ Autres outils au CV : Arduino, Nucleo, STM32, Zynq/Zybo, automatisme PLC, instrumentation industrielle
- ✅ Certifications récupérées : GIES niveau 1, ATEX, habilitations B0/B1V/BR, travail en hauteur, accueil sécurité pétrochimique
- ⬜ Autres langues ?
> **Réponse :**

**🟡 B6. CV**
- ✅ CV actuel reçu → `data/cv/cv_generaliste.pdf` *(non versionné : dépôt public)*
- ⬜ **Source éditable ?** (utile si tu veux que je produise les variantes)
- ⬜ **Variantes voulues ?** Proposition : `cv_motorsport.pdf` et `cv_embarque.pdf` en plus du généraliste. Tu les produis toi-même, ou tu veux que je te propose les découpes ?
> **Réponse :**

**🟡 B7. Lettres de référence** — *1 reçue sur 2–3 demandées*
- ✅ **WENETCOM** — analysée dans `data/ton_reference.md`
- ⬜ **ISEN** et/ou **Thales** ?
- ⬜ **Le manque le plus gênant : aucune lettre en registre motorsport**, alors que c'est ta cible principale. Le gabarit `templates/motorsport` sera calibré par extrapolation, donc moins fiable. Si tu as écrit quelque chose pour ORECA ou une écurie, ça vaut le coup.
> **Réponse :**

**⬜ B8. Y a-t-il des sujets à ne jamais mentionner dans une lettre ?**
> *Aucun garde-fou éditorial tant que ce n'est pas renseigné.*
> **Réponse :**

---

## C. Stratégie de candidature

**⬜ C1. Volume hebdomadaire maximum soutenable ?**
> *Défaut : 15/semaine au démarrage, plafond technique de 25 e-mails/jour. Mieux vaut 10 candidatures ciblées que 40 génériques — surtout en motorsport, où le milieu est petit.*
> **Réponse :**

**⬜ C2. Entreprises en priorité haute (validation manuelle systématique) ?**
> *Défaut : ORECA et Thales.*
> **Réponse :**

**⬜ C3. Zones géographiques**
- Priorité 1 : PACA (Var, Bouches-du-Rhône) — *confirmé par le cahier des charges*
- Priorité 2 acceptable ? (Le Mans, Magny-Cours, Toulouse, région parisienne, autres ?)
- Zone **éliminatoire** ?
> **Réponse :**

**⬜ C4. Candidatures spontanées incluses dès le départ, ou après rodage sur les offres publiées ?**
> *Défaut : après rodage — d'abord les offres publiées (Phase 2), les spontanées en Phase 6.*
> **Réponse :**

**⬜ C5. Offres exigeant un formulaire web plutôt qu'un e-mail**
> *Défaut proposé : file « à faire à la main », avec la lettre déjà générée et le lien direct, listée dans le rapport quotidien.*
> **Réponse :**

**⬜ C6. Confirmes-tu le plafond de 2 relances (J+8, J+21) ?**
> *Défaut : oui, 2 relances. Paramétrable dans `config.yaml`.*
> **Réponse :**

**⬜ C7. Intitulés de postes — la liste seed du §3.1 est-elle à compléter ou à corriger ?**
> *Note : ton CV se présente comme « alternance ingénieur — électronique & systèmes embarqués », plus large que la seule cible motorsport. Je pars sur cette formulation comme intitulé de référence, dis-moi si c'est autre chose.*
> **Réponse :**

---

## D. Données existantes

**⬜ D1. As-tu déjà un suivi (tableur, notes) des entreprises déjà contactées, à importer ?**
> *Important : évite de recontacter quelqu'un sous 30 jours et de repartir de zéro sur ton historique. Je sais déjà que WENETCOM et Thales sont en cours.*
> **Réponse :**

**⬜ D2. Entreprises à exclure d'emblée (blacklist initiale) ?**
> **Réponse :**

**⬜ D3. As-tu une liste d'entreprises à cibler en direct, au-delà d'ORECA et Thales ?**
> *Je peux proposer des ajouts documentés (secteur, ville, page carrière) mais je n'inventerai jamais d'adresse e-mail : toute adresse utilisée doit avoir une origine traçable (§6, champ `source_email`).*
> **Réponse :**

---

## E. Questions ajoutées (hors §12)

**⬜ E1. Adresse e-mail de test pour la Phase 4 ?**
La Phase 4 se valide en envoyant un e-mail réel et complet à **ta propre adresse**.
Par défaut j'ai mis ton adresse de candidature dans `identite.yaml`. Tu préfères une seconde adresse dédiée aux tests ?
> **Réponse :**

**⬜ E2. Signature d'e-mail** — je la construis à partir de `identite.yaml` (nom, téléphone, e-mail, LinkedIn), ou tu as déjà une signature à reprendre telle quelle ?
> **Réponse :**

**⬜ E3. Le dépôt `Milooze/alternance` est public. Tu le laisses public ?**
J'ai séparé les données en conséquence (cf. `JOURNAL.md` D-07) : rien de personnel n'est versionné.
Ça fonctionne très bien ainsi, la question est juste de savoir si c'était un choix délibéré.
> **Réponse :**
