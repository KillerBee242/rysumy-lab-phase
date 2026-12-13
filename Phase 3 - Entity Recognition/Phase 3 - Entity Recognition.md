# Phase 3 — Reconnaissance des entités (NER)

## Objectif

Repérer des informations de CV sous forme d’entités nommées : `PERSON`, `EMAIL`, `PHONE`, `JOB_TITLE`, `ORGANIZATION`, `LOCATION`, `DATE`, `DEGREE` et `SKILL`.

## Étapes

### 1. Technique spaCy

Les annotations associent au texte OCR nettoyé des valeurs par catégorie. `prepare_ner.py` retrouve leurs positions dans le texte et produit les spans utilisés par spaCy. `check_ner_alignment.py` vérifie que chaque span correspond à des frontières de tokens spaCy, sans mode d’alignement permissif.

### 2. Entraînement personnalisé

`train_ner.py` entraîne un composant NER spaCy en français à partir des annotations et enregistre le modèle dans `data/processed/ner-model`. Ce répertoire est ignoré par Git via la règle `data/processed/` de `.gitignore`.

Depuis la racine du dépôt, les commandes de préparation et d’entraînement sont :

```powershell
python .\prepare_ner.py
python .\check_ner_alignment.py
python .\train_ner.py
```

### 3. Évaluation

Le jeu utilisé comprend **48 CV pour l’entraînement** et **un seul CV réservé au test**, `image (1)`. Les 662 spans générés passent le contrôle d’alignement strict, sans échec. Sur ce test, le modèle obtient une **précision de 0,441**, un **rappel de 0,429** et un **F1 de 0,435**, soit **15 vrais positifs, 19 faux positifs et 20 faux négatifs**.

Parmi les faux positifs observés : des descriptions de responsabilités classées comme postes, une phrase classée comme personne, des fragments comme « réseau » classés comme compétences et un bloc autour de « Google Cloud » classé comme lieu. Parmi les faux négatifs : plusieurs postes et organisations (dont Orange, Bouygues Telecom et SFR), ainsi que des compétences détaillées. Ces exemples décrivent les prédictions faites sur l’unique CV de test, pas une analyse exhaustive de toutes les erreurs possibles.

## Limites

Cette évaluation est exploratoire : elle repose sur un seul CV de test et ne démontre pas une qualité suffisante pour une utilisation en production. Les annotations ont été contrôlées pour leur présence dans le texte et l’alignement des spans, mais n’ont pas fait l’objet d’un audit sémantique exhaustif. L’OCR du CV test ne fournit qu’un fragment `@yahoo.fr`, sans adresse e-mail complète à annoter ou à évaluer. Les scores ne doivent donc pas être interprétés comme une validation de toutes les catégories ni de la qualité générale des annotations.