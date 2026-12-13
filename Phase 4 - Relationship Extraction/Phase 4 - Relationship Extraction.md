# Phase 4 — Extraction des relations

## Objectif

Relier des entités reconnues dans un CV : un `JOB_TITLE` à une `ORGANIZATION` pour `WORKED_AT`, et un `DEGREE` à une `ORGANIZATION` pour `STUDIED_AT`. Les entités sont fournies en entrée avec leurs offsets et catégories ; cette étape ne remplace pas le NER.

## Étapes

### 1. Préparation des entités

`extract_relations.py` reçoit un texte et un fichier JSON d'entités au format `[{"start": 0, "end": 19, "label": "JOB_TITLE"}]`. Les offsets doivent correspondre exactement aux frontières de tokens. Le modèle utilisé par défaut est `fr_core_news_sm`.

Les retours à la ligne isolés (retours de mise en page) sont normalisés en espaces avant l'analyse ; les lignes vides restent des séparations. Les offsets conservent ainsi leur position.

Si nécessaire, installer le modèle dans le même environnement Python que spaCy :

```powershell
py -m spacy download fr_core_news_sm
```

### 2. Analyse des dépendances

Le script exige un composant spaCy `parser`. Il retient les paires dans la même phrase, reliées par un chemin syntaxique court, et vérifie aussi le marqueur de dépendance `chez` ou `pour` pour une expérience, `à` pour une formation. Une simple cooccurrence n'est pas considérée comme une relation.

Exécution depuis la racine du dépôt :

```powershell
py .\extract_relations.py .\data\processed\mon-cv.txt --entities .\data\processed\mon-cv-entities.json
py .\test_relationship_extraction.py
```

Le fichier d'entités de l'exemple de commande est fourni par l'étape NER ; cette étape de relation ne génère ni ne corrige les entités.

### 3. Validation

Le jeu synthétique contient **3 relations attendues** et un exemple négatif de simple cooccurrence ; les tests retrouvent les 3 relations sans faux positif. Un pilote séparé vérifie **3 relations dans des extraits de 3 CV fournis**, toutes retrouvées exactement avec `fr_core_news_sm` 3.8.0 et spaCy 3.8.21. Les entités du pilote sont annotées manuellement : ce résultat n'évalue pas le NER.

## Limites

Le jeu reste réduit et sélectionné ; il ne mesure pas la performance sur l'ensemble du corpus. Les règles dépendent des prépositions explicites (`chez`, `pour`, `à`), de la qualité des offsets NER et de l'analyse syntaxique. Les relations sans marqueur explicite ne sont pas déduites. Les résultats restent exploratoires et ne constituent pas une validation de production.

## Résumé

Phase réalisée à titre strictement exploratoire. Les règles retrouvent les **3 relations** annotées dans les extraits de **3 CV fournis**, à partir d'entités préparées manuellement. Ce résultat valide le prototype sur ces exemples seulement : il ne valide ni le NER ni une extraction automatique fiable ou généralisable.
