---
name: resume-entreprise
description: Produire une synthèse sourcée d’une PME à partir de ses documents de présentation et de références.
---

# Résumer une entreprise

## Quand utiliser cette méthode

Lorsque l’utilisateur demande une présentation ou une synthèse
des capacités et des références d’une entreprise.

## Étapes

1. Utiliser ls pour découvrir les documents dans /entreprise/.
2. Utiliser read_file pour consulter les documents pertinents.
3. Extraire les faits utiles sans inventer les informations manquantes.
4. Produire les quatre rubriques ci-dessous.
5. Vérifier que chaque affirmation correspond à une source consultée.

## Format attendu

Si l’entreprise est fictive, le préciser au début.

### Activité

Présenter la spécialité et les technologies principales.

### Capacités

Indiquer l’effectif déclaré, le périmètre d’intervention
et la fourchette commerciale.

Présenter cette fourchette comme un positionnement commercial,
pas comme une preuve de capacité technique.

### Références

Pour chaque projet, indiquer :
- son identifiant et son objet ;
- sa période et son montant ;
- le caractère déclaratif ou attesté des informations ;
- le nom du fichier source.

### Limites

Restituer les restrictions explicitement documentées.
Distinguer une capacité absente d’une preuve non fournie.

## Vérifications finales

- Indiquer « non précisé » pour une information demandée mais absente.
- Éviter les répétitions entre rubriques.
- Ne pas conclure à l’aptitude à répondre à une consultation particulière.
- Lorsqu’un document contient des marqueurs `--- Page N ---`,
  inclure le numéro de page dans les citations.
- Si une mention « Source originale » est présente,
  citer ce chemin plutôt que celui du fichier d’extraction.
- Ne pas inventer de numéro de page pour un document non paginé.