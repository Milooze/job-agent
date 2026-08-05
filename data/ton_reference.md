# TON DE RÉFÉRENCE — calibrage stylistique

> Matériau de calibrage pour la génération (§7.2 du cahier des charges).
> **Usage strictement stylistique** : le registre, la structure et les tournures
> sont réutilisables ; le contenu factuel doit toujours provenir de
> `profil.yaml` / `faits.md`, jamais d'un copier-coller d'ici.

---

## Échantillon 1 — WENETCOM

Candidature spontanée sur offre : *Administrateur Réseau & Chef de Projet IT (H/F)*,
La Penne-sur-Huveaune (13). Lettre rédigée par Mathis. En-tête (adresse, téléphone)
retiré volontairement — le dépôt est public.

> Madame, Monsieur,
>
> Actuellement apprenti chez ORECA dans le domaine de la compétition automobile
> et prochainement élève ingénieur à l'ISEN, spécialité Systèmes embarqués, je
> suis à la recherche d'une alternance à partir de septembre 2026, selon un
> rythme de deux semaines en entreprise et deux semaines en école. C'est avec un
> réel intérêt que je vous adresse ma candidature.
>
> Au cours de mes différentes expériences, j'ai eu l'occasion d'évoluer dans des
> environnements professionnels exigeants. Chez ORECA, je conçois actuellement
> une « test box » destinée à tester les capteurs présents sur les prototypes de
> course. Ce projet me permet d'intervenir sur l'ensemble de son développement :
> création du cahier des charges, programmation de microcontrôleurs en C,
> câblage, intégration et mise au point. J'apprécie particulièrement le fait de
> devoir comprendre un problème dans sa globalité afin d'y apporter une solution
> concrète.
>
> Mon expérience chez SPIE m'a également permis de découvrir une autre facette du
> métier, davantage tournée vers la gestion de projet. J'y ai assuré le suivi
> d'affaires, coordonné différents intervenants et participé aux échanges avec
> les clients. Cette expérience m'a appris à communiquer avec des interlocuteurs
> variés, à être organisé et à respecter les délais.
>
> Votre offre m'intéresse particulièrement car elle associe des aspects
> techniques, la gestion de projets et le contact avec les clients. Bien que mon
> parcours soit aujourd'hui davantage orienté vers les systèmes embarqués que
> vers l'administration réseau, je souhaite développer mes compétences dans ce
> domaine. Je suis convaincu que ma curiosité, ma capacité d'adaptation et mon
> goût pour les environnements techniques me permettront de progresser rapidement
> au sein de votre équipe.
>
> Au-delà des compétences techniques, je suis quelqu'un qui apprécie le travail
> en équipe et qui n'hésite pas à demander conseil lorsque cela est nécessaire.
> J'accorde également beaucoup d'importance au sérieux, à la rigueur et à la
> qualité du travail fourni. Mes expériences en industrie m'ont appris qu'un
> projet réussi repose autant sur les compétences techniques que sur la confiance
> entre les membres d'une équipe.
>
> Je serais heureux de pouvoir vous rencontrer afin d'échanger sur votre activité
> et de vous présenter plus en détail mon parcours ainsi que ma motivation à
> rejoindre votre entreprise.
>
> Dans cette attente, je vous prie d'agréer, Madame, Monsieur, l'expression de
> mes salutations distinguées.

---

## Ce qu'on retient du registre

| Trait | Observation |
|-|-|
| Personne | « je », vouvoiement, « Madame, Monsieur » |
| Registre | Soutenu sans être pompeux. Phrases longues mais construites. |
| Superlatifs | Absents. Aucun « passionné depuis toujours », aucun « excellence ». |
| Honnêteté | Reconnaît explicitement l'écart de profil : « Bien que mon parcours soit aujourd'hui davantage orienté vers les systèmes embarqués que vers l'administration réseau ». **Trait fort à conserver** : c'est ce qui rend la lettre crédible. |
| Preuve | L'expérience est décrite par des actes (« création du cahier des charges, programmation, câblage, intégration, mise au point »), pas par des adjectifs. |
| Réflexivité | Une phrase par expérience sur ce qu'elle a appris, jamais plus. |
| Clôture | Formule classique, sans relance insistante. |

Tournures récurrentes, réutilisables : *« C'est avec un réel intérêt que »*,
*« J'apprécie particulièrement »*, *« Cette expérience m'a appris à »*,
*« Je serais heureux de pouvoir vous rencontrer »*.

---

## Écart avec la structure cible du §7.2

La lettre de référence fait **6 paragraphes** ; le cahier des charges en impose
**4 maximum**, sur une page. Correspondance retenue pour la génération :

| §7.2 | Contenu | Provenance dans l'échantillon |
|-|-|-|
| P1 | Poste visé + d'où je viens, en une phrase | P1, resserré |
| P2 | L'élément le plus pertinent du profil au regard de **cette** offre | P2 ou P3 selon le scoring — un seul des deux, pas les deux |
| P3 | Pourquoi cette entreprise, appuyé sur un élément factuel | P4, en gardant la reconnaissance d'écart quand elle s'applique |
| P4 | Modalités pratiques : rythme, date de début, disponibilité | fin de P1 + P6 fusionnés |

**Le paragraphe sur les qualités humaines (P5) saute.** Il est interchangeable
d'une lettre à l'autre, donc sans valeur discriminante — c'est exactement le
« remplissage générique » que le §7.2 proscrit. Les qualités restent dans
`profil.yaml` et peuvent nourrir une phrase de P2 ou P3 si l'offre les demande
explicitement, jamais un paragraphe autonome.

---

## Échantillons manquants

Le cahier des charges (§12, question 7) en demande 2 ou 3. Il en manque au moins un :

- [ ] Lettre **ISEN** — registre candidature école
- [ ] Lettre **Thales** — registre grand groupe, alternance ingénieur logiciel
- [ ] Idéalement une lettre **motorsport** (ORECA ou équivalent), qui est le
      registre cible principal et n'est représenté par aucun échantillon

Sans échantillon motorsport, les gabarits `templates/motorsport.*` seront
calibrés par extrapolation depuis WENETCOM, ce qui est moins fiable.
