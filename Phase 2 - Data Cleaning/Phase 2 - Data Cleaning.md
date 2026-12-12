# Phase 2 — Nettoyage des données

## Objectif

Préparer une copie du texte OCR pour faciliter son traitement, sans modifier le texte brut d’origine.

## Réalisation

Le script `clean_text.py` lit le texte OCR dans `data/processed`, normalise les caractères Unicode, remplace les espaces insécables, retire les espaces superflus en début et fin de ligne et réduit les lignes vides répétées. Il enregistre le résultat dans `cv-exemple-data-analyst-clean.txt`.

Le script `parse_resume.py` utilise ensuite ce fichier nettoyé pour produire le JSON structuré.

## Vérification

Sur le CV fictif de test, la comparaison entre le JSON extrait et le JSON de référence n’a signalé aucune différence.

## Limites

Ce nettoyage corrige la mise en forme, pas les erreurs de reconnaissance OCR. Par exemple, un nom mal lu ou des caractères parasites peuvent rester. Le résultat a été vérifié sur un seul CV fictif ; les règles devront être évaluées sur d’autres exemples.