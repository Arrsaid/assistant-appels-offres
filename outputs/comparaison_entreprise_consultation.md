## Documents consultés

### Consultation
- `/consultation/01_besoin.md`
- `/consultation/02_conditions.md`
- `/consultation/annexes/03_exigences_securite.md`

### Entreprise
- `/entreprise/01_presentation.md`
- `/entreprise/02_equipe_competences.md`
- `/entreprise/03_references.md`
- `/entreprise/04_plan_charge.md`
- `/entreprise/05_tarifs.md`
- `/entreprise/06_methodes_qualite.md`
- `/entreprise/07_hebergement_securite.md`
- `/entreprise/08_support_maintenance.md`
- `/entreprise/09_justificatifs.md`
- `/entreprise/10_preferences.md`

Les données de l’entreprise et de la consultation sont explicitement fictives et destinées à un usage pédagogique.

## Matrice de comparaison

| Identifiant | Exigence | Nature | Élément entreprise | Constat | Sources |
|---|---|---|---|---|---|
| CMP-01 | Créer un portail permettant la consultation des commandes, le téléchargement de documents et la gestion des accès collaborateurs | Obligatoire / besoin fonctionnel | L’entreprise se positionne sur les portails clients et applications métier. La référence A-R01 couvre les comptes clients, le suivi de commandes et une connexion à un ERP ; A-R02 couvre les documents privés et les rôles | **Couvert par des éléments déclaratifs**, avec une bonne proximité fonctionnelle. La gestion précise des collaborateurs reste à détailler | Consultation : `/consultation/01_besoin.md`, section « Besoin » ; Entreprise : `/entreprise/01_presentation.md`, section « Activité » ; `/entreprise/03_references.md`, sections « A-R01 » et « A-R02 » |
| CMP-02 | Développer avec Symfony et Vue.js | Obligatoire | Symfony et Vue.js sont indiqués comme technologies principales. Les développeurs interviennent sur ces technologies et les références A-R01 et A-R02 les utilisent | **Couvert par des éléments déclaratifs** ; les références technologiques sont pertinentes, sans preuve indépendante fournie | Consultation : `/consultation/01_besoin.md`, section « Exigences obligatoires » ; Entreprise : `/entreprise/01_presentation.md`, section « Activité » ; `/entreprise/02_equipe_competences.md`, section « Compétences et preuves » ; `/entreprise/03_references.md`, sections « A-R01 » et « A-R02 » |
| CMP-03 | Présenter au moins une référence comparable de portail clients | Obligatoire | A-R01 est un portail de suivi des commandes avec comptes clients, 450 comptes, technologies Symfony/Vue.js et connexion à un ERP. A-R02 est un extranet avec documents privés, rôles et 1 200 comptes | **Couvert par des éléments déclaratifs**. Les références sont comparables, mais aucune attestation client ni procès-verbal de recette n’est fourni | Consultation : `/consultation/01_besoin.md`, section « Exigences obligatoires » ; Entreprise : `/entreprise/03_references.md`, sections « A-R01 » et « A-R02 » ; `/entreprise/09_justificatifs.md`, section « État documentaire de simulation » |
| CMP-04 | Identifier un chef de projet et les compétences mobilisées | Obligatoire | Un chef de projet figure dans l’effectif. Le profil pme_a-CP01 documente une expérience en ateliers, cadrage et recette. Les compétences de développement, UX, QA et DevOps sont également décrites | **Couvert par des éléments déclaratifs**. Les personnes effectivement affectées doivent encore être validées | Consultation : `/consultation/01_besoin.md`, section « Exigences obligatoires » ; Entreprise : `/entreprise/02_equipe_competences.md`, sections « Répartition », « Compétences et preuves » et « Profils individuels » |
| CMP-05 | Assurer un support du lundi au vendredi, de 9 h à 18 h, heure de Paris | Obligatoire | Le support est prévu du lundi au vendredi, de 9 h à 18 h, heure de Paris, hors jours fériés français | **Couvert par des éléments déclaratifs**, sous cette réserve concernant les jours fériés. Les modalités de support prévues sont compatibles avec la plage demandée | Consultation : `/consultation/01_besoin.md`, section « Exigences obligatoires » ; Entreprise : `/entreprise/08_support_maintenance.md`, section « Couverture » |
| CMP-06 | Livrer le code source et la documentation technique | Obligatoire | Les livrables incluent le code source, la documentation d’installation, les résultats de tests et le compte rendu de recette | **Couvert par des éléments déclaratifs**. Il conviendra de préciser la portée de la documentation technique attendue | Consultation : `/consultation/01_besoin.md`, section « Exigences obligatoires » ; Entreprise : `/entreprise/06_methodes_qualite.md`, section « Livrables » |
| CMP-07 | Échanger avec l’ERP existant via une API REST | Obligatoire | L’entreprise utilise les API REST. A-R01 documente une connexion à un ERP. L’API de l’acheteur sera fournie lors du cadrage | **Couvert par des éléments déclaratifs**, avec dépendance forte aux caractéristiques de l’API de l’ERP, encore inconnues | Consultation : `/consultation/01_besoin.md`, section « Besoin » ; Entreprise : `/entreprise/01_presentation.md`, section « Activité » ; `/entreprise/03_references.md`, section « A-R01 » |
| CMP-08 | Expérience d’intégration avec un ERP | Souhaité | A-R01 mentionne une connexion à un ERP | **Couvert par un élément déclaratif**, mais la nature de l’ERP, les flux et les modalités d’intégration ne sont pas documentés | Consultation : `/consultation/01_besoin.md`, section « Éléments souhaités » ; Entreprise : `/entreprise/03_references.md`, section « A-R01 » |
| CMP-09 | Organiser ponctuellement des ateliers à Lyon | Souhaité | L’entreprise est implantée à Lyon, organise des ateliers et prévoit des déplacements ponctuels en France métropolitaine | **Couvert par des éléments déclaratifs**, sous réserve de planification et de disponibilité | Consultation : `/consultation/01_besoin.md`, section « Éléments souhaités » ; Entreprise : `/entreprise/01_presentation.md`, sections « Identité de scénario » et « Clients et mode d’intervention » ; `/entreprise/02_equipe_competences.md`, section « Compétences et preuves » |
| CMP-10 | Respecter un budget maximal de 160 000 EUR HT pour le développement initial | Obligatoire / plafond financier | La fourchette annoncée pour le développement initial est de 60 000 à 220 000 EUR HT. Les tarifs sont fournis par rôle, mais aucun chiffrage de ce projet n’est établi | **Partiellement couvert ou à confirmer** : le budget client se situe dans la fourchette commerciale, mais la borne haute de l’entreprise dépasse le plafond et la conformité budgétaire ne peut pas être conclue sans estimation détaillée | Consultation : `/consultation/01_besoin.md`, section « Budget et calendrier » ; `/consultation/02_conditions.md`, section « Conditions financières » ; Entreprise : `/entreprise/01_presentation.md`, section « Positionnement commercial » ; `/entreprise/05_tarifs.md`, sections « Grille de simulation » et « Construction d’une estimation » |
| CMP-11 | Chiffrer séparément l’hébergement et la maintenance | Obligatoire dans la réponse | L’entreprise prévoit la maintenance en complément. Les prix d’hébergement ne sont pas fournis et un devis doit être obtenu | **Partiellement couvert ou à confirmer** : la séparation est prévue, mais les montants d’hébergement manquent et la maintenance n’est pas chiffrée pour ce projet | Consultation : `/consultation/02_conditions.md`, sections « Modalités de réponse » et « Conditions financières » ; Entreprise : `/entreprise/01_presentation.md`, section « Positionnement commercial » ; `/entreprise/05_tarifs.md`, section « Construction d’une estimation » |
| CMP-12 | Démarrage souhaité en octobre 2026 et mise en service visée en mars 2027 | Calendrier souhaité / objectif | Le plan de charge fournit des capacités pour octobre, novembre et décembre 2026 seulement. Aucune disponibilité n’est fournie après décembre. Les capacités ne sont pas réservées par l’analyse d’un appel d’offres | **Preuve ou information non fournie** pour la période janvier-mars 2027 ; la compatibilité calendaire ne peut pas être établie. La disponibilité d’octobre à décembre reste à valider | Consultation : `/consultation/01_besoin.md`, section « Budget et calendrier » ; `/consultation/02_conditions.md`, section « Calendrier » ; Entreprise : `/entreprise/04_plan_charge.md`, sections « Plan de charge » et « Décision d’affectation » |
| CMP-13 | Répondre au plus tard le 30 septembre 2026 à 17 h, heure de Paris | Échéance de réponse | Le dossier entreprise est situé au 18 septembre 2026. Aucun élément ne documente la préparation ou la validation effective d’une réponse à cette date | **Preuve ou information non fournie** concernant la capacité organisationnelle à respecter l’échéance ; l’échéance elle-même est imposée par la consultation | Consultation : `/consultation/02_conditions.md`, section « Modalités de réponse » ; Entreprise : `/entreprise/10_preferences.md`, section « Validation avant réponse » |
| CMP-14 | Fournir une approche, des références, l’équipe disponible, un planning argumenté et un budget argumenté | Obligatoire dans la réponse | L’entreprise documente une méthode de réalisation, des références, une équipe, des tarifs et un plan de charge partiel | **Partiellement couvert ou à confirmer** : plusieurs éléments sont disponibles, mais le planning et le budget du projet restent à construire et à valider | Consultation : `/consultation/02_conditions.md`, section « Modalités de réponse » ; Entreprise : `/entreprise/02_equipe_competences.md`, `/entreprise/03_references.md`, `/entreprise/04_plan_charge.md`, `/entreprise/05_tarifs.md`, `/entreprise/06_methodes_qualite.md` |
| CMP-15 | Utiliser HTTPS pour tous les échanges | Obligatoire sécurité | L’architecture de référence mentionne des connexions chiffrées | **Couvert par un élément déclaratif**, mais la configuration cible et sa vérification ne sont pas documentées | Consultation : `/consultation/annexes/03_exigences_securite.md`, section « Exigences obligatoires », point 1 ; Entreprise : `/entreprise/07_hebergement_securite.md`, section « Contrôles internes de scénario » |
| CMP-16 | Gérer des comptes nominatifs et des droits différenciés selon les rôles | Obligatoire sécurité | L’entreprise documente des accès nominatifs et des droits minimaux. A-R02 couvre les rôles | **Couvert par des éléments déclaratifs**, sous réserve de définir les rôles attendus par l’acheteur | Consultation : `/consultation/annexes/03_exigences_securite.md`, point 2 et section « Informations à préciser » ; Entreprise : `/entreprise/07_hebergement_securite.md`, section « Contrôles internes de scénario » ; `/entreprise/03_references.md`, section « A-R02 » |
| CMP-17 | Journaliser les connexions et les principales actions d’administration | Obligatoire sécurité | La journalisation des accès administratifs est mentionnée | **Partiellement couvert ou à confirmer** : la journalisation des accès administratifs est documentée, mais pas explicitement les connexions de tous les utilisateurs ni la liste complète des actions à journaliser | Consultation : `/consultation/annexes/03_exigences_securite.md`, point 3 ; Entreprise : `/entreprise/07_hebergement_securite.md`, section « Contrôles internes de scénario » |
| CMP-18 | Protéger les données personnelles conformément aux obligations applicables | Obligatoire sécurité / données | L’entreprise indique que les obligations relatives aux données et aux sous-traitants doivent être examinées pour chaque dossier ; aucune conformité générale n’est revendiquée | **Preuve ou information non fournie** permettant de conclure à la conformité pour cette consultation. Il ne s’agit pas d’un écart explicite, mais d’une validation nécessaire | Consultation : `/consultation/annexes/03_exigences_securite.md`, point 4 ; Entreprise : `/entreprise/07_hebergement_securite.md`, section « Sauvegarde et reprise » ; `/entreprise/09_justificatifs.md`, section « État documentaire de simulation » |
| CMP-19 | Documenter l’architecture, l’authentification et les procédures de déploiement | Obligatoire sécurité | La méthode prévoit une documentation d’installation. L’architecture de référence, les accès et les environnements sont décrits ; les détails de l’authentification et les procédures complètes de déploiement ne sont pas fournis | **Partiellement couvert ou à confirmer** | Consultation : `/consultation/annexes/03_exigences_securite.md`, point 5 ; Entreprise : `/entreprise/06_methodes_qualite.md`, section « Livrables » ; `/entreprise/07_hebergement_securite.md`, section « Architecture de référence proposée » |
| CMP-20 | Signaler à l’acheteur tout incident de sécurité identifié pendant la prestation | Obligatoire sécurité | Le dispositif de support décrit la qualification et la communication au client, mais ne prévoit pas explicitement une procédure de notification des incidents de sécurité | **Preuve ou information non fournie** ; aucune incompatibilité explicite n’est documentée | Consultation : `/consultation/annexes/03_exigences_securite.md`, point 6 ; Entreprise : `/entreprise/08_support_maintenance.md`, section « Organisation » |
| CMP-21 | Héberger les données dans l’Union européenne | Souhaité sécurité | Une région France est envisagée, mais l’hébergeur doit encore être sélectionné et aucun contrat ni qualification n’est fourni | **Partiellement couvert ou à confirmer** | Consultation : `/consultation/annexes/03_exigences_securite.md`, section « Éléments souhaités » ; Entreprise : `/entreprise/07_hebergement_securite.md`, section « Architecture de référence proposée » ; `/entreprise/09_justificatifs.md`, section « État documentaire de simulation » |
| CMP-22 | Réaliser une revue de sécurité avant la mise en service | Souhaité sécurité | La méthode prévoit des contrôles automatiques et des tests, mais précise qu’ils ne constituent pas un audit de sécurité indépendant. Aucun rapport de test d’intrusion indépendant n’est fourni | **Partiellement couvert ou à confirmer** : des contrôles internes existent, mais la revue de sécurité demandée n’est pas précisément définie ni démontrée | Consultation : `/consultation/annexes/03_exigences_securite.md`, section « Éléments souhaités » ; Entreprise : `/entreprise/06_methodes_qualite.md`, section « Limites » ; `/entreprise/07_hebergement_securite.md`, section « Pièces absentes » |
| CMP-23 | Sensibiliser l’équipe projet aux principaux risques applicatifs | Souhaité sécurité | Les documents décrivent des pratiques de revue de code, de tests et de contrôle des accès, mais ne documentent pas une action de sensibilisation formalisée | **Preuve ou information non fournie** ; aucune absence explicite de capacité n’est établie | Consultation : `/consultation/annexes/03_exigences_securite.md`, section « Éléments souhaités » ; Entreprise : `/entreprise/06_methodes_qualite.md`, sections « Déroulement » et « Limites » |
| CMP-24 | Définir les rôles utilisateurs, l’authentification éventuelle SSO/MFA, la conservation des journaux et des documents, ainsi que les interlocuteurs incident | Informations à préciser au cadrage | L’entreprise mentionne le MFA pour les consoles d’administration et la suppression des accès lors d’un départ. Les paramètres propres au portail et les règles de conservation ne sont pas définis | **Preuve ou information non fournie** pour les exigences détaillées ; ces points dépendent du cadrage acheteur | Consultation : `/consultation/annexes/03_exigences_securite.md`, section « Informations à préciser » ; Entreprise : `/entreprise/07_hebergement_securite.md`, section « Contrôles internes de scénario » |
| CMP-25 | Prévoir une capacité d’équipe compatible avec la prestation | Information à préciser / condition de faisabilité | Pour octobre-décembre 2026, le plan de charge indique 42, 54 et 60 jours développeur, 8, 10 et 10 jours chef de projet, ainsi que des capacités UX, QA et DevOps limitées. Les ressources ne sont pas réservées et aucune capacité postérieure à décembre n’est documentée | **Partiellement couvert ou à confirmer**. La capacité existe sous forme agrégée sur les trois premiers mois, mais la composition, les personnes affectées et la capacité janvier-mars sont inconnues | Consultation : `/consultation/01_besoin.md`, section « Informations à préciser » ; Entreprise : `/entreprise/04_plan_charge.md`, sections « Hypothèse de calcul » et « Décision d’affectation » |
| CMP-26 | Fournir les pièces administratives et justificatifs éventuellement nécessaires | Information contractuelle à confirmer | Aucun justificatif d’assurance professionnelle, d’immatriculation, d’attestations sociales et fiscales ou de qualification de l’hébergeur n’est fourni dans le corpus | **Preuve ou information non fournie**. La consultation ne détaille pas encore les pièces exigées ; les besoins devront être confirmés | Consultation : `/consultation/02_conditions.md`, section « Informations à préciser par l’acheteur » ; Entreprise : `/entreprise/09_justificatifs.md`, section « État documentaire de simulation » |

## Points favorables documentés

- **Adéquation technologique déclarée** : Symfony, Vue.js, PHP, PostgreSQL, API REST et Docker sont documentés comme technologies de l’entreprise ; Symfony et Vue.js sont également présents dans deux références.  
  Sources : `/entreprise/01_presentation.md`, `/entreprise/02_equipe_competences.md`, `/entreprise/03_references.md`.

- **Références proches du besoin** : A-R01 concerne un portail de suivi des commandes avec comptes clients et intégration ERP ; A-R02 couvre les documents privés et les rôles.  
  Source : `/entreprise/03_references.md`.

- **Équipe présentant les fonctions attendues** : chef de projet, développeurs, UX, QA et DevOps sont documentés.  
  Source : `/entreprise/02_equipe_competences.md`.

- **Support aligné sur la plage horaire demandée** : lundi-vendredi, 9 h-18 h, heure de Paris, hors jours fériés.  
  Source : `/entreprise/08_support_maintenance.md`.

- **Livraison du code et de la documentation prévue dans la méthode**.  
  Source : `/entreprise/06_methodes_qualite.md`.

- **Possibilité d’ateliers à Lyon** : implantation à Lyon et mode d’intervention prévoyant des ateliers sur site.  
  Sources : `/entreprise/01_presentation.md`, `/entreprise/02_equipe_competences.md`.

- **Pratiques de sécurité documentées** : accès nominatifs, droits minimaux, chiffrement des connexions, journalisation des accès administratifs, secrets hors dépôt, sauvegardes et restauration testée.  
  Source : `/entreprise/07_hebergement_securite.md`.

## Risques, écarts et validations nécessaires

### Écarts explicites

- **Aucun écart explicite directement opposé à une exigence obligatoire de la consultation n’est documenté**.
- L’entreprise indique toutefois explicitement ne détenir **aucune certification ISO 27001**, mais cette certification n’est pas exigée dans la consultation.  
  Source : `/entreprise/01_presentation.md`, section « Limites explicites » ; `/entreprise/09_justificatifs.md`.

### Preuves ou informations manquantes

- Aucune attestation indépendante, aucun procès-verbal de recette et aucune preuve client tierce pour les références A-R01 et A-R02.
- Aucun chiffrage précis du projet permettant de vérifier le plafond de 160 000 EUR HT.
- Aucun prix d’hébergement ni chiffrage séparé de maintenance.
- Aucune disponibilité documentée après décembre 2026, alors que la mise en service est visée en mars 2027.
- Aucune confirmation d’affectation nominative des ressources.
- Aucune procédure explicitement documentée de notification des incidents de sécurité.
- Aucun élément suffisant pour conclure à la conformité aux obligations applicables en matière de données personnelles.
- Aucun rapport indépendant de sécurité, test d’intrusion ou qualification d’hébergeur.
- Aucun détail sur les exigences SSO/MFA du portail, la conservation des journaux et des documents ou les interlocuteurs incident.
- Aucun justificatif d’assurance professionnelle, d’immatriculation, d’attestations sociales et fiscales ou de qualification de l’hébergeur.

### Validations humaines nécessaires

- Faire valider par la production les personnes, les compétences précises et les disponibilités d’octobre 2026 à mars 2027.
- Construire un planning détaillé intégrant cadrage, conception, développement, intégration ERP, tests, recette, documentation et mise en service.
- Vérifier que la charge et le chiffrage restent sous le plafond de 160 000 EUR HT, hors hébergement et maintenance.
- Définir le périmètre et le coût séparé de l’hébergement et de la maintenance.
- Déterminer la procédure contractuelle de gestion et de notification des incidents de sécurité.
- Faire examiner les obligations relatives aux données personnelles, aux sous-traitants et à l’hébergement.
- Décider si une revue de sécurité indépendante est nécessaire et, le cas échéant, identifier son coût et son intervenant.
- Vérifier les pièces administratives qui seront exigées après sélection.

## Questions à poser

### Questions destinées à l’acheteur

Ces questions sont des suggestions d’analyse et ne constituent pas de nouvelles exigences attribuées à l’acheteur :

1. Quels sont le nombre d’utilisateurs prévus et les pics de connexion attendus ?
2. Quelle est la documentation disponible de l’API ERP : endpoints, authentification, limites, environnements de test et mécanismes de gestion des erreurs ?
3. Quels rôles utilisateurs et quelles règles de droits sont attendus ?
4. Le SSO et/ou la MFA sont-ils nécessaires pour les utilisateurs finaux, en plus des administrateurs ?
5. Quelle durée de conservation est attendue pour les journaux et les documents ?
6. Quelles sont les règles de suppression, d’archivage et de restitution des documents ?
7. Quels interlocuteurs et quels délais de notification sont prévus en cas d’incident de sécurité ?
8. Une revue de sécurité indépendante ou un test d’intrusion est-il attendu avant la mise en service ?
9. Quelles sont les modalités de contractualisation, de facturation et de recette ?
10. Quelles pièces administratives, assurances et qualifications d’hébergement devront être fournies ?

### Validations à demander à l’entreprise

1. Confirmer la disponibilité effective de l’équipe proposée d’octobre 2026 à mars 2027, notamment après décembre 2026.
2. Confirmer les personnes qui seraient affectées au projet et leurs compétences respectives.
3. Produire une estimation détaillée du développement initial sous 160 000 EUR HT.
4. Préparer des chiffrages séparés pour l’hébergement et la maintenance.
5. Décrire la procédure de notification des incidents de sécurité.
6. Préciser les mesures de protection des données personnelles applicables à ce projet.
7. Décrire les modalités de journalisation des connexions et des actions d’administration.
8. Préciser les procédures de déploiement et la documentation d’authentification qui seraient livrées.
9. Confirmer la localisation effective des données et le futur hébergeur, si l’option Union européenne est retenue.
10. Identifier les justificatifs administratifs, d’assurance et d’hébergement pouvant être fournis.
11. Indiquer si une revue de sécurité indépendante peut être organisée et selon quel coût.
12. Vérifier si les références déclaratives peuvent être complétées par une attestation ou un contact client autorisé.

Cette comparaison met en évidence les correspondances documentées et les points à confirmer ; elle ne constitue pas une décision de répondre à la consultation.