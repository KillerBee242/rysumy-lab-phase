# Support de soutenance — Prototype d’analyse de CV

## Fil conducteur (5 minutes)

### 1. Objectif

Présenter un prototype qui transforme un CV image en données structurées consultables. Le travail explore une chaîne de traitement ; il ne vise pas un parseur universel ni un outil prêt pour la production.

### 2. Pipeline

**Image du CV → OCR en français → nettoyage du texte → reconnaissance d’entités (NER) → extraction de relations → intégration SQLite.**

- L’OCR produit le texte brut ; le nettoyage normalise sa mise en forme sans corriger les erreurs de reconnaissance.
- Le NER repère des catégories comme les personnes, coordonnées, postes, organisations, dates, diplômes et compétences.
- L’extraction de relations relie certains postes à des organisations et certains diplômes à des établissements, à partir des entités fournies.
- SQLite stocke le CV et ses compétences, expériences et formations dans des tables liées.

### 3. Évaluation : ce qui a réellement été mesuré

- **OCR et nettoyage :** comparaison du JSON extrait avec une référence sur un seul CV fictif ; aucune différence signalée après nettoyage.
- **NER :** précision **0,441**, rappel **0,429**, F1 **0,435** sur **un seul CV réservé au test** (15 vrais positifs, 19 faux positifs, 20 faux négatifs). Résultat exploratoire, insuffisant pour conclure à une qualité généralisable.
- **Relations :** trois relations synthétiques retrouvées sans faux positif ; un pilote retrouve aussi exactement trois relations dans des extraits de trois CV, à partir d’entités annotées manuellement. Cela n’évalue pas le NER.
- **SQLite :** import de l’exemple fictif vérifié par trois tests : import des données liées, réimport sans doublons avec remplacement des lignes associées, et rejet d’un format invalide.

### 4. Démonstration reproductible

Depuis la racine du dépôt, avec les prérequis installés (Python, Tesseract avec la langue française ; modèle spaCy français pour les relations) :

```powershell
# Extraction OCR et structuration
python .\test_ocr.py
python .\clean_text.py
python .\parse_resume.py

# Relations : jeu de tests et pilote documenté
python .\test_relationship_extraction.py

# Import SQLite et vérification des trois cas
python .\integrate_sqlite.py
python .\test_sqlite_integration.py
```

Le test des relations dépend du modèle spaCy `fr_core_news_sm` et des fichiers de pilote déjà présents. L’import SQLite charge l’exemple de référence fictif du dépôt ; il ne consomme pas automatiquement le résultat OCR ci-dessus. Pour montrer le NER, les commandes documentées sont `python .\prepare_ner.py`, `python .\check_ner_alignment.py`, puis `python .\train_ner.py` ; l’entraînement et l’évaluation reposent sur les annotations du projet.

### 5. Conclusion et limites

Le prototype démontre des étapes techniques distinctes, évaluées sur des exemples très limités. Le principal résultat mesuré du NER (F1 0,435 sur un CV test) et la validation relationnelle sélectionnée ne permettent pas de revendiquer une performance générale. La base SQLite n’a été validée que sur un CV fictif ; ne pas y importer de CV réel sans règles de protection et de conservation. L’option de modèles prédictifs de la phase 5 était facultative et n’a pas été réalisée.

## Trois messages à retenir

1. Les étapes de la chaîne ont été prototypées, du traitement OCR jusqu’au stockage relationnel.
2. Les évaluations sont transparentes mais exploratoires : un CV test pour le NER, quelques relations annotées et un exemple fictif pour SQLite.
3. Le travail valide une preuve de concept, pas un système prêt pour un usage réel ou généralisé.
