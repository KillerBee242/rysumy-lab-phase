# Phase 5 — Intégration des données

## Objectif

Intégrer le JSON structuré produit par les phases précédentes dans une base SQLite, avec un schéma relationnel minimal et des requêtes consultables.

## Réalisation

`integrate_sqlite.py` importe l’exemple fictif `data/expected/cv-exemple-data-analyst.json`. Les tables `cvs`, `competences`, `experiences` et `formations` relient les listes au CV avec des clés étrangères. L’import est transactionnel et peut être relancé sans dupliquer le CV. La base générée est placée dans `data/processed/cv.sqlite3`, déjà exclu de Git par `.gitignore`.

Exécution depuis la racine du dépôt :

```powershell
python .\integrate_sqlite.py
python .\test_sqlite_integration.py
```

Le script affiche deux requêtes de démonstration : le nombre de compétences par CV et les postes/employeurs. Exemples SQL :

```sql
SELECT cvs.nom, COUNT(competences.nom) AS nombre_competences
FROM cvs LEFT JOIN competences ON competences.cv_id = cvs.id
GROUP BY cvs.id;

SELECT poste, entreprise, periode
FROM experiences
ORDER BY entreprise;
```

## Validation

Les tests vérifient l’import des champs et des listes du JSON de référence, la réexécution sans doublons, le remplacement des données liées et le rejet d’un format invalide.

## Limites

Le prototype n’intègre qu’un exemple explicitement fictif, préexistant dans le dépôt ; il ne charge aucun CV externe. Les coordonnées conservées sont celles de cet exemple de démonstration. La base n’est pas chiffrée et ne doit pas recevoir de CV réel sans définir au préalable les règles de protection et de conservation des données. L’étape 4 du guide (modèles prédictifs) est optionnelle et n’est pas réalisée.

## Résumé

Phase 5 MVP : le JSON fictif est importé dans SQLite, avec compétences, expériences et formations liées au CV ; deux requêtes illustrent l’exploration des données. Ce résultat valide le chemin technique sur un seul exemple synthétique, pas la qualité d’extraction générale ni un usage en production.
