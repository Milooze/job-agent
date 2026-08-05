# FAITS — descriptions longues des projets et expériences

> Complément de `profil.yaml`. Même règle : **rien ici ne doit être inventé.**
> Chaque section porte sa source. Une lettre de motivation ne peut affirmer que
> ce qui figure dans ce fichier ou dans `profil.yaml`.
>
> Sources : `cv` = CV_Mathis_Baudoin.pdf · `lm_wenetcom` = lettre WENETCOM
> rédigée par Mathis · `cdc` = cahier des charges du projet.

---

## Test Box — banc de test capteurs et actionneurs {#test-box}

**Contexte :** ORECA, Signes (83), en apprentissage — septembre 2025 à août 2026.
**Sources :** `cv`, `lm_wenetcom`, `cdc`.

### Formulation CV (`cv`)

> Conception de bout en bout d'une « test box » qui a pour objectif de vérifier
> tous les capteurs présents sur les prototypes de voitures de l'entreprise.

### Formulation par Mathis en lettre (`lm_wenetcom`)

> Chez ORECA, je conçois actuellement une « test box » destinée à tester les
> capteurs présents sur les prototypes de course. Ce projet me permet
> d'intervenir sur l'ensemble de son développement : création du cahier des
> charges, programmation de microcontrôleurs en C, câblage, intégration et mise
> au point.

Cette phrase est la meilleure description synthétique disponible du périmètre
réel : **cahier des charges → code → câblage → intégration → mise au point.**
C'est l'argument central pour tout poste où l'autonomie sur un projet complet
compte.

### Détail technique (`cdc`)

- Arduino UNO R4 WiFi comme unité de calcul principale
- Afficheur Nextion 5 pouces pour l'interface opérateur
- Multiplexeurs analogiques CD74HC4067
- Transceiver CAN SN65HVD230 (le UNO R4 intègre un contrôleur CAN)
- Couverture : **63 capteurs** et **15 types de connecteurs**
- Travaux en cours : protection électrique centralisée avec calibrage de
  fusibles sur 7 lignes, rails mixtes 12 V / 5 V, intégration mécanique sous
  Rhino 8

> **CAO — tranché le 2026-08-05 :** Mathis utilise **SolidWorks et Rhino 8**.
> Le CV ne cite que SolidWorks ; Rhino 8 est l'outil de l'intégration mécanique
> de cette Test Box. Les deux sont citables. Ne jamais écrire « maîtrise de la
> CAO » sans nommer le logiciel. Voir `profil.yaml` → `competences.cao`.

### Prototypes concernés (`cdc`)

Catégories LMDh1, ALR23, ARX06, HYU25, FORD.

---

## Bras robotique Niryo Ned2 jouant au morpion

**Source :** `cdc`. Compétence Python/vision confirmée par le CV
(« Python (vision, robot Ned2) »).

- Vision par ordinateur sous OpenCV pour la lecture du plateau
- IA Minimax avec élagage alpha-bêta
- Séquences de pick-and-place
- Retour audio de fin de partie
- Rapport académique complet de **43 pages**

Projet utile pour les postes à composante logicielle, vision ou robotique.

---

## IoT — capteur de température ADT7420

**Source :** `cdc`.

- Carte Heltec WiFi LoRa 32 V3 (ESP32-S3)
- Remontée de données en HTTP POST, puis migration vers MQTT
- Dashboard Node-RED

Projet utile pour les postes touchant à l'acquisition de données, la télémétrie
et les protocoles de communication.

---

## RF / hyperfréquences

**Source :** `cdc`.

- Synthèse de filtres (Butterworth), étude de topologies
- Identification de stubs microruban
- Design de PCB microstrip et adaptation d'impédance

---

## Automobile personnelle

**Source :** `cdc`.

Entretien et diagnostic d'une Peugeot 207 RC (1.6 THP, moteur EP6DT).

À utiliser avec parcimonie : pertinent pour illustrer un intérêt réel et ancien
pour l'automobile en entretien ou en lettre motorsport, hors de propos ailleurs.

---

## Expérience SPIE — gestion de projet et relation client

**Contexte :** SPIE, Aix-en-Provence — avril à juin 2025.
**Sources :** `cv`, `lm_wenetcom`.

### Formulation CV (`cv`)

> Gestion et suivi d'affaires en génie électrique : suivi de l'avancement des
> dossiers, coordination des interventions et échanges avec les différents
> interlocuteurs. Négociation des devis avec les clients.

### Formulation par Mathis en lettre (`lm_wenetcom`)

> Mon expérience chez SPIE m'a également permis de découvrir une autre facette
> du métier, davantage tournée vers la gestion de projet. J'y ai assuré le suivi
> d'affaires, coordonné différents intervenants et participé aux échanges avec
> les clients. Cette expérience m'a appris à communiquer avec des interlocuteurs
> variés, à être organisé et à respecter les délais.

C'est le seul contrepoids non technique du dossier. À mobiliser pour tout poste
mentionnant coordination, interface client, suivi d'affaires ou gestion de projet.

---

## Expériences de terrain — étang de Berre

**Source :** `cv`. Regroupées sous ce libellé sur le CV, période 2022–2024.

| Entreprise | Lieu | Période | Rôle |
|-|-|-|-|
| Elengy | Fos-sur-Mer | 2024 | Instrumentiste sur terminal méthanier |
| TEP | Marseille | 2024 | Opérateur travaux électriques sur chantiers |
| SMRI | Martigues | étés 2022 et 2023 | Interventions sur site pétrochimique et robinetterie industrielle |

Fil conducteur revendiqué au CV : **environnements réglementés, culture
sécurité, rigueur d'exécution.**

Ces expériences sont adossées à des certifications réelles (GIES niveau 1, ATEX,
habilitations B0/B1V/BR, travail en hauteur, accueil sécurité pétrochimique).
Pour un recruteur industriel, c'est un différenciateur net face à un profil
purement scolaire : c'est le seul élément du dossier qui prouve une aptitude
à intervenir sur site classé sans période d'adaptation.

---

## Ce que le dossier ne contient PAS

Rappel destiné au module de vérification factuelle (§7.1). Aucune lettre ne peut
affirmer :

- une durée d'expérience en administration réseau, cybersécurité ou IT infra ;
- un niveau d'anglais chiffré ou certifié (le CV dit « technique », sans score) ;
- la possession d'un véhicule personnel (seul le permis B est attesté) ;
- une expérience de management ou d'encadrement ;
- un résultat de performance chiffré sur la Test Box (aucun chiffre de gain de
  temps, de fiabilité ou de coût n'existe dans les sources) ;
- une admission ISEN définitive tant que le statut administratif n'est pas
  confirmé (cf. `profil.yaml` → `alternance.statut_candidature_isen`).
