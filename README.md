# Assistant d’analyse d’appels d’offres

![Tests](https://github.com/Arrsaid/assistant-appels-offres/actions/workflows/tests.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.14-blue)
![LangGraph](https://img.shields.io/badge/LangGraph-workflow-purple)

Assistant IA qui aide une PME à analyser un dossier de consultation et à le confronter à ses capacités documentées.

**Le modèle extrait, le code vérifie et calcule.** Chaque citation produite par le modèle est contrôlée mot pour mot dans le document source. Les écarts d’horaires et de délais sont calculés par le programme, et un constat sans preuve vérifiée est automatiquement ramené à « à confirmer ». Le rapport final est rédigé par le code, à partir de données validées.

> Les entreprises, consultations et données du dépôt sont entièrement fictives.

---

## Sommaire

- [Pourquoi ce projet](#pourquoi-ce-projet)
- [Fonctionnalités](#fonctionnalités)
- [La comparaison vérifiée](#la-comparaison-vérifiée)
- [Garanties de fiabilité](#garanties-de-fiabilité)
- [Le code en action](#le-code-en-action)
- [Structure du projet](#structure-du-projet)
- [Installation et utilisation](#installation-et-utilisation)
- [Tests et évaluations](#tests-et-évaluations)
- [Choix de conception](#choix-de-conception)
- [Limites actuelles](#limites-actuelles)
- [Feuille de route](#feuille-de-route)

---

## Pourquoi ce projet

Un dossier de consultation (DCE) compte souvent des dizaines de pages réparties en plusieurs pièces. Pour une PME, une exigence obligatoire oubliée ou une capacité affirmée sans preuve peut suffire à écarter une réponse.

Un modèle de langage utilisé seul aide à lire vite, mais il peut :

- inventer une citation ou la reformuler ;
- tronquer une phrase et en inverser le sens (« aucune certification détenue » devient « certification détenue ») ;
- se tromper dans une comparaison d’horaires ou de délais ;
- affirmer qu’une exigence est couverte sans preuve.

Ce projet traite ces risques par construction : le modèle propose, le code vérifie.

---

## Fonctionnalités

| Parcours | Mode | Description |
|---|---|---|
| Comparer une entreprise à une consultation | **Vérifié** | Chaîne LangGraph : extraction des exigences, rapprochement avec l’entreprise, contrôles par le code, correction ciblée et rapport rédigé par le code |
| Analyser une consultation | Rédaction libre | Analyse du besoin, des exigences, du budget et du calendrier par l’agent, guidée par un skill |
| Synthétiser une entreprise | Rédaction libre | Synthèse sourcée des capacités et références |
| Poser une question | Rédaction libre | Réponse ciblée à partir des documents sélectionnés |

Les parcours en rédaction libre sont signalés comme « non vérifiés » dans le menu. Ils seront remplacés un à un par des chaînes vérifiées.

Dans tous les parcours :

- un **inventaire** indique ce qui a été lu, ignoré ou jugé illisible, et repère les pages probablement scannées ; l’utilisateur confirme avant toute analyse incomplète ;
- les documents sont traités comme des **données, jamais comme des instructions** ;
- l’assistant **ne décide jamais** s’il faut répondre à la consultation : cette décision reste humaine.

---

## La comparaison vérifiée

```mermaid
flowchart TD
    D["Dossiers consultation et entreprise"] --> I["Inventaire<br/>lu, ignoré, illisible, scanné"]
    I --> X["Extraire les exigences<br/>modèle, JSON strict"]
    X --> C["Comparer à l’entreprise<br/>agent en lecture seule"]
    C --> V{"Anomalies ?<br/>citations, invariants, écarts"}
    V -->|oui| K["Corriger<br/>une passe ciblée"]
    V -->|non| F
    K --> F["Finaliser<br/>statut sans preuve vérifiée → à confirmer"]
    F --> R["Rapport Markdown + données JSON<br/>rédigés par le code"]
```

### Qui fait quoi

| Étape | Le modèle | Le code |
|---|---|---|
| Extraction | Lit la consultation et propose les exigences, leur nature et leurs citations, au format JSON strict | Valide le schéma, attribue les identifiants (`EX-01`…), vérifie chaque citation |
| Comparaison | Un agent en lecture seule explore les documents de l’entreprise et propose un statut, une justification, des citations et les valeurs brutes (horaires, délais) | Vérifie les citations, calcule les écarts, refuse un statut qui contredit le calcul |
| Correction | Refait uniquement les exigences en anomalie, avec le motif du refus | Ne garde la nouvelle version que si elle comporte moins d’anomalies |
| Finalisation | — | Ramène à « à confirmer » tout statut affirmé sans citation vérifiée de l’entreprise |
| Rapport | — | Rédige l’intégralité du rapport à partir des données validées |

### Statuts d’un constat

| Statut | Signification |
|---|---|
| Couvert (déclaratif) | Les documents de l’entreprise déclarent explicitement l’élément demandé, sans preuve indépendante |
| À confirmer | Élément proche, incomplet ou dépendant d’une validation |
| Écart explicite | Un document indique clairement une absence ou une incompatibilité |
| Non fourni | Les documents ne permettent pas de conclure |

### Contenu du rapport

- **Synthèse** : nombre d’exigences par statut, anomalies et corrections automatiques.
- **Points d’attention** : écarts explicites, obligations à confirmer, anomalies à vérifier.
- **Matrice** : une ligne par exigence, avec son statut et le résultat du calcul d’écart.
- **Détail** : pour chaque exigence, les citations de la consultation et de l’entreprise, avec page et section. Une citation non vérifiée est signalée comme telle.
- **Consommation** : jetons lus et produits.

Chaque analyse est enregistrée sous un nom unique (date, consultation, entreprise), en Markdown et en JSON. Un rapport existant n’est jamais écrasé et peut être régénéré à partir de ses données sans appel au modèle.

<!-- Ajouter ici le lien vers un exemple de rapport vérifié, par exemple exemples/comparaison_maintenance_portail.md -->

---

## Garanties de fiabilité

| Risque | Parade | Code |
|---|---|---|
| Citation inventée ou reformulée | Le document et la page doivent exister ; l’extrait (au moins trois mots) doit figurer mot pour mot dans le texte, après normalisation typographique | `domain/citations.py` |
| Citation tronquée qui inverse le sens | Détection d’une négation omise dans la phrase d’origine | `domain/citations.py` |
| Nombre partiellement cité | Respect des frontières de mots et de nombres : « 160 000 » ne correspond pas à l’intérieur de « 1 160 000 » | `domain/citations.py` |
| Erreur de calcul sur des horaires ou des délais | Le modèle extrait les valeurs, le code calcule l’écart (unités, « moins de » ou « au plus ») | `domain/ecarts.py` |
| Statut contradictoire | Un statut incompatible avec le calcul d’écart est refusé par le modèle de domaine | `domain/modeles.py` |
| Constat affirmé sans preuve | Rétrogradation automatique en « à confirmer » | `workflow/analyse.py` |
| Injection d’instructions via un document | Pages encadrées par des balises `<document>` que le contenu ne peut pas fermer, consigne explicite, agent limité à `ls`, `read_file`, `glob` et `grep`, sous-agents désactivés | `workflow/exigences.py`, `agent.py` |
| Boucle ou coût incontrôlé | 40 appels au modèle et 80 appels d’outils au maximum par exécution, délai de 180 s par appel, 2 nouveaux essais | `agent.py`, `adapters/modele.py` |
| Analyse incomplète sans le savoir | Inventaire des fichiers ignorés, illisibles ou scannés, et confirmation de l’utilisateur | `ingestion/lecture.py` |
| Fichier piégé | Vérification de l’en-tête PDF, 100 Mo et 1 000 pages au maximum, refus des PDF protégés, liens symboliques sortant du dossier ignorés | `ingestion/lecture.py` |
| Rapport qui réécrit les faits | Rapport rédigé par le code ; le texte issu des documents ou du modèle est échappé | `export/rapport.py` |
| Décision automatique | Interdite dans les instructions ; le rapport rappelle qu’il doit être relu par une personne | `prompts/`, `export/rapport.py` |

Les données de domaine (`Exigence`, `Constat`, `Citation`) sont des modèles Pydantic figés, qui refusent tout champ inconnu. Les règles métier y sont codées comme des invariants : une exigence ne cite que la consultation, et les statuts « couvert » et « écart explicite » exigent une citation de l’entreprise.

---

## Le code en action

Résultats réels du vérificateur de citations sur le document fictif `/entreprise/01_presentation.md`, section « Limites explicites » :

| Extrait proposé par le modèle | Verdict du code |
|---|---|
| « aucune certification ISO 27001 détenue » | `verifiee` |
| « certification ISO 27001 détenue » | `negation_omise` |
| « certification ISO 27001 obtenue en 2024 » | `extrait_introuvable` |

Calcul d’écarts, à partir des valeurs extraites par le modèle :

| Demande de l’acheteur | Offre de l’entreprise | Résultat calculé |
|---|---|---|
| Support du lundi au vendredi, 08:00–20:00 | Lundi au vendredi, 09:00–18:00 | Il manque 1 h au début ; 2 h à la fin. |
| Prise en charge en moins de 2 heures ouvrées | 4 heures ouvrées | Dépassement : 2 heures ouvrées. |

---

## Structure du projet

```text
src/tender_assistant/
├── domain/       Modèles métier et règles : exigences, constats, citations, écarts, contrôles
├── ingestion/    Lecture des dossiers (Markdown, PDF) et inventaire
├── workflow/     Chaîne LangGraph, extraction, rapprochement, interfaces (ports)
├── adapters/     Implémentations OpenAI du modèle et de l’agent en lecture seule
├── export/       Rédaction du rapport et enregistrement des données
├── cli/          Menu du terminal et parcours
├── prompts/      Instructions des étapes vérifiées
├── skills/       Méthodes des parcours en rédaction libre
└── agent.py      Construction de l’agent Deep Agents et de ses garde-fous
scripts/          Essais sans menu et régénération d’un rapport
tests/            Tests unitaires et évaluations
evals/            Jeux de données et script d’évaluation
data/synthetic/   Entreprise et consultations fictives
```

Le workflow ne dépend que de deux interfaces, `Modele` et `Agent` (`workflow/ports.py`). Les implémentations OpenAI se trouvent dans `adapters/`. Ce découpage permet de tester toute la chaîne avec de faux modèles, sans appel à l’API, et d’ajouter un autre fournisseur en écrivant un seul adaptateur.

### Technologies

Python 3.14 · LangGraph · Deep Agents · LangChain · OpenAI · Pydantic · pypdf · LangSmith (traçage) · pytest · GitHub Actions · uv

---

## Installation et utilisation

### Prérequis

- Python 3.14
- [uv](https://docs.astral.sh/uv/)
- Une clé API OpenAI
- Facultatif : un compte LangSmith pour consulter les traces d’exécution

### Installation

```powershell
uv sync
Copy-Item .env.example .env
```

Renseignez au minimum :

```dotenv
OPENAI_API_KEY=votre_cle_api
OPENAI_MODEL=nom_du_modele
```

Les variables `LANGSMITH_*` sont facultatives. Ne publiez jamais le fichier `.env`.

### Utilisation

```powershell
uv run tender-assistant
```

```text
1. Analyser une consultation (rédaction libre, non vérifiée)
2. Synthétiser une entreprise (rédaction libre, non vérifiée)
3. Comparer une entreprise à une consultation (vérifiée)
4. Poser une question (rédaction libre, non vérifiée)
```

Après le choix des dossiers, l’inventaire s’affiche. Les rapports sont enregistrés dans `outputs/analyses/`.

### Scripts

```powershell
# Comparaison vérifiée sans menu (appelle l’API)
uv run python scripts/essai_analyse.py maintenance_portail pme_a

# Extraction des exigences seule (appelle l’API)
uv run python scripts/essai_exigences.py maintenance_portail

# Régénération d’un rapport depuis ses données JSON (sans appel à l’API)
uv run python scripts/rapport_depuis_json.py outputs/analyses/<analyse>.json
```

---

## Tests et évaluations

```powershell
uv run pytest -q
```

- **Tests unitaires** (`tests/unit/`) : vérification des citations, calcul des écarts, modèles de domaine, lecture des documents, extraction, rapprochement, workflow, rapport et interface. Ils utilisent de faux modèles et n’appellent jamais l’API.
- **Évaluations** (`evals/`, `tests/evals/`) : contrôles déterministes de rapports de référence produits en rédaction libre (faits essentiels, sources attendues, corpus non autorisé, absence de décision automatique, non-régression sur des erreurs identifiées).
- **Intégration continue** : GitHub Actions exécute l’ensemble à chaque push et à chaque pull request.

---

## Choix de conception

- **Le code fixe l’ordre des étapes.** Le modèle n’intervient que dans l’extraction et la comparaison ; il ne choisit pas le déroulement de l’analyse.
- **Un agent unique en lecture seule** sert de base de référence avant toute orchestration multi-agent.
- **Pas encore de RAG.** Pour des dossiers de taille modeste, l’extraction lit l’ensemble de la consultation en un appel (600 000 caractères au maximum, soit environ 150 000 jetons).
- **Une seule passe de correction**, ciblée sur les exigences en anomalie, pour borner le coût et la durée.
- **Sortie structurée par outil** (`ToolStrategy`) pour l’agent, afin de conserver ses outils de lecture ; sortie JSON stricte pour l’extraction.
- **pypdf** pour la lecture des PDF, avec une page par numéro, afin de citer la page exacte.
- **Les résultats attendus des évaluations ne sont jamais transmis à l’agent.**

---

## Limites actuelles

- Seule la comparaison est vérifiée par le code ; les trois autres parcours restent en rédaction libre.
- Formats pris en charge : Markdown et PDF texte. Les pages scannées sont détectées mais pas lues (pas d’OCR) ; Word et Excel ne sont pas encore pris en charge.
- La consultation est lue en un seul appel : pas encore d’indexation pour les dossiers volumineux.
- Un seul fournisseur de modèle (OpenAI), bien que l’architecture soit prête pour d’autres.
- Interface en ligne de commande uniquement ; pas de persistance ni de reprise après interruption.
- Les évaluations automatisées portent sur des rapports de référence en rédaction libre ; celles de la chaîne vérifiée restent à construire.
- Données uniquement synthétiques : une entreprise et deux consultations.

---

## Feuille de route

- [ ] Évaluations de la chaîne vérifiée sur un jeu annoté : rappel des exigences, précision des citations, exactitude des statuts, coût et durée par dossier, avec seuils bloquants en CI
- [ ] Corpus de vrais DCE publics
- [ ] Lecture des formats Word et Excel, OCR des pages scannées
- [ ] Indexation hiérarchique et recherche hybride pour les dossiers volumineux
- [ ] Adaptateurs Claude et Mistral, et comparaison qualité / coût / durée
- [ ] Validation humaine intégrée au workflow, avec reprise après interruption
- [ ] API FastAPI et interface web avec visionneuse PDF et surlignage des citations
- [ ] Analyse par domaine en parallèle (administratif, technique, financier) et déploiement

---

## Auteur

**Said Arrazouaki** — AI Engineer, IA générative et agentique
[LinkedIn](https://www.linkedin.com/in/said-arrazouaki)