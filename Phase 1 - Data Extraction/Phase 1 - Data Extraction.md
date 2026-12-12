# Phase 1 — Extraction des données

## Objectif

Cette première phase met en place un prototype qui lit un CV fourni sous forme d’image, en extrait le texte avec la reconnaissance optique de caractères (OCR), puis repère quelques informations pour les enregistrer en JSON.

## Outils et préparation

Le prototype utilise Python, Pillow pour préparer l’image et `pytesseract` pour appeler Tesseract. Tesseract est un programme externe : il faut l’installer séparément et disposer des données de langue française (`fra`). Il doit être accessible dans le `PATH` ou son chemin doit être fourni dans `TESSERACT_CMD`.

Depuis la racine du dépôt, dans PowerShell :

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r "Phase 1 - Data Extraction\requirements.txt"
$env:TESSERACT_CMD = "C:\Program Files\Tesseract-OCR\tesseract.exe"
python .\test_ocr.py
python .\parse_resume.py
```

Adaptez le chemin de Tesseract à votre installation. Si Tesseract est déjà dans le `PATH`, la ligne qui définit `TESSERACT_CMD` n’est pas nécessaire. La variable définie avec `$env:` ne vaut que pour la session PowerShell en cours : il faut la définir de nouveau dans une nouvelle session.

## Étapes et résultat

Le script `test_ocr.py` ouvre l’image d’exemple, la convertit en niveaux de gris et double sa taille avant l’OCR en français. Il relit aussi une zone ciblée du CV pour améliorer la détection de la formation, puis enregistre le texte OCR brut dans `data/processed/cv-exemple-data-analyst.txt`.

Le script `parse_resume.py` applique des expressions régulières et une liste de mots-clés à ce texte, puis écrit `data/processed/cv-exemple-data-analyst.json`. Les champs produits sont le nom, l’adresse courriel, le téléphone, les compétences, les expériences (poste, entreprise, lieu et période) et les formations (diplôme, établissement et année).

Sur l’unique exemple fictif `data/samples/cv-exemple-data-analyst.jpg`, le JSON obtenu a été comparé aux valeurs attendues dans `data/expected/cv-exemple-data-analyst.json`. Cette vérification porte sur ce seul exemple, notamment les coordonnées de Jean Dupont, ses compétences, ses expériences et sa formation.

## Limites

Les règles de reconnaissance sont adaptées aux mots, aux informations et à la mise en page de cet exemple : elles reposent notamment sur des expressions régulières, des compétences prédéfinies et des intitulés précis. Le prototype peut donc manquer des informations ou mal interpréter un autre CV. Il s’agit d’une démonstration de la chaîne OCR → extraction structurée, et non d’un parseur général capable de traiter des CV de formats variés.