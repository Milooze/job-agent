# Phase 0 — Interview

> **Mathis :** réponds directement sous chaque question, dans ce fichier, puis commite-le
> (ou colle simplement tes réponses dans la conversation, au choix).
> Tout ce que tu ne remplis pas restera un `[TROU: ...]` visible — je n'inventerai rien (§7.1 du cahier des charges).
>
> Les questions marquées **🔴 BLOQUANT** empêchent une phase de démarrer.
> Les autres ont un défaut proposé : si tu ne réponds pas, j'applique le défaut et je le documente dans `JOURNAL.md`.

---

## A. Technique

**A1. Quel OS, et quelle version de Python déjà installée ?**
> *Défaut appliqué si sans réponse : Python 3.12, planification par exécutions ponctuelles (compatible tous OS).*
> **Réponse :**

**A2. Python ou TypeScript ?**
> *Défaut : Python 3.12 — argumenté dans `JOURNAL.md` (D-01).*
> **Réponse :**

**A3. La machine reste-t-elle allumée en continu, ou par intermittence ?**
> *Défaut : intermittence, avec rattrapage des tâches manquées au démarrage.*
> **Réponse :**

**A4. Quels comptes / clés as-tu déjà ?** (coche)
- [ ] Clé API Anthropic — *nécessaire Phase 3*
- [ ] Projet Google Cloud avec API Gmail activée — *nécessaire Phases 4 et 5*
- [ ] Compte France Travail (`francetravail.io`) — *nécessaire Phase 2*
> *Pour chaque case non cochée, je rédige la procédure d'inscription pas-à-pas dans le README. Ne colle jamais de clé ici : elles vont dans `.env`, qui n'est pas versionné.*
> **Réponse :**

**A5. Dashboard web dès le départ, ou CLI seule d'abord ?**
> *Défaut : CLI d'abord, dashboard en Phase 7 (conforme au §10).*
> **Réponse :**

---

## B. Profil et documents

**B1. 🔴 BLOQUANT (Phase 3) — Coordonnées**
- E-mail de candidature :
- Téléphone :
- LinkedIn / portfolio / GitHub :

**B2. 🔴 BLOQUANT (Phase 3) — Mobilité**
- Rayon accepté autour de Signes / Marseille :
- Déménagement possible ? Vers où ?
- Permis + véhicule personnel ?

**B3. 🔴 BLOQUANT (Phase 3) — Alternance / école**
- Statut de la candidature ISEN Méditerranée (admis / en attente / à confirmer) :
- Rythme d'alternance (ex. 3 semaines entreprise / 1 semaine école) :
- Date de démarrage du contrat :
- Type et durée de contrat visés (apprentissage 3 ans ? professionnalisation ?) :

**B4. 🔴 BLOQUANT (Phase 3) — Expériences antérieures**
Pour chaque poste sur les sites pétrochimiques / industriels de l'étang de Berre : intitulé exact, entreprise, dates (mois/année), missions réelles. Copier-coller depuis ton CV convient parfaitement.
> **Réponse :**

**B5. Compétences à préciser**
- Électronique — logiciel de CAO utilisé (KiCad ? Altium ? autre ?) :
- Logiciel — Python ? Node.js ? Quel niveau réel ?
- Anglais — niveau, et certification éventuelle (TOEIC, score ?) :
- Autres langues :
- Autres outils non listés :

**B6. 🔴 BLOQUANT (Phase 3) — CV**
- Peux-tu déposer ton CV actuel (PDF **et** source éditable) dans `data/cv/` ?
- Combien de variantes veux-tu ? Proposition : `cv_motorsport.pdf`, `cv_embarque.pdf`, `cv_generaliste.pdf`.
> **Réponse :**

**B7. Lettres de référence pour calibrer le ton**
Peux-tu me fournir 2 ou 3 lettres que **tu** as écrites (les candidatures ISEN et Thales, par exemple) ? Elles me servent uniquement de calibrage stylistique — leur contenu factuel ne sera pas réutilisé sans passer par `profil.yaml`.
> **Réponse :**

**B8. Y a-t-il des sujets à ne jamais mentionner dans une lettre ?**
> **Réponse :**

---

## C. Stratégie de candidature

**C1. Volume hebdomadaire maximum soutenable ?**
> *Défaut : 15/semaine au démarrage, plafond technique de 25 e-mails/jour. Mieux vaut 10 candidatures ciblées que 40 génériques — surtout en motorsport, où le milieu est petit.*
> **Réponse :**

**C2. Entreprises en priorité haute (validation manuelle systématique) ?**
> *Défaut : ORECA et Thales.*
> **Réponse :**

**C3. Zones géographiques**
- Priorité 1 : PACA (Var, Bouches-du-Rhône) — *confirmé par le cahier des charges*
- Priorité 2 acceptable ? (Le Mans, Magny-Cours, Toulouse, région parisienne, autres ?)
- Zone **éliminatoire** ?
> **Réponse :**

**C4. Candidatures spontanées incluses dès le départ, ou après rodage sur les offres publiées ?**
> *Défaut : après rodage — d'abord les offres publiées (Phase 2), les spontanées en Phase 6.*
> **Réponse :**

**C5. Offres exigeant un formulaire web plutôt qu'un e-mail**
> *Défaut proposé : file « à faire à la main », avec la lettre déjà générée et le lien direct, listée dans le rapport quotidien.*
> **Réponse :**

**C6. Confirmes-tu le plafond de 2 relances (J+8, J+21) ?**
> *Défaut : oui, 2 relances. Paramétrable dans `config.yaml`.*
> **Réponse :**

**C7. Intitulés de postes — la liste seed du §3.1 est-elle à compléter ou à corriger ?**
> **Réponse :**

---

## D. Données existantes

**D1. As-tu déjà un suivi (tableur, notes) des entreprises déjà contactées, à importer ?**
> *Important : évite de recontacter quelqu'un sous 30 jours et de repartir de zéro sur ton historique.*
> **Réponse :**

**D2. Entreprises à exclure d'emblée (blacklist initiale) ?**
> **Réponse :**

**D3. As-tu une liste d'entreprises à cibler en direct, au-delà d'ORECA et Thales ?**
> *Je peux proposer des ajouts documentés (secteur, ville, page carrière) mais je n'inventerai jamais d'adresse e-mail : toute adresse utilisée doit avoir une origine traçable (§6, champ `source_email`).*
> **Réponse :**

---

## E. Question ajoutée (hors §12)

**E1. Adresse e-mail de test pour la Phase 4 ?**
La Phase 4 se valide en envoyant un e-mail réel et complet à **ta propre adresse**. Utilises-tu la même que l'adresse de candidature, ou une seconde adresse dédiée aux tests ?
> **Réponse :**

**E2. Signature d'e-mail — veux-tu me donner celle que tu utilises déjà, ou je la construis à partir de B1 ?**
> **Réponse :**
