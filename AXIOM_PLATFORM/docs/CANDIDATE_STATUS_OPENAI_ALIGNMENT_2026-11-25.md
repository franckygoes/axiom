# AXIOM — candidat d'alignement OpenAI du 25 novembre 2026

- Suite : `1.3.0-dev.2`
- Plateforme : `1.2.0-dev.2`
- Base privée figée : `1.3.0-dev.1`, commit local `64902f7`

Statut : `REVIEW`

## Objet

Ce candidat corrige les écarts techniques constatés pendant l'audit OpenAI :

- CI distincte pour la release historique et le candidat courant sur Python
  3.10 à 3.14 ;
- registre séparé des capacités OpenAI Platform, vérifié le 25 novembre 2026 ;
- correction de la contradiction entre release privée approuvée et nouvel arbre
  de travail ;
- composant OpenAI Boundary 0.1 avec contrats exacts, empreintes, usages,
  modèle demandé/résolu et preuve de sortie ;
- tests négatifs pour modèle inconnu, outil, action externe, substitution de
  sortie, usage incohérent et observation fournisseur non autorisée.

## Frontière volontaire

OpenAI Boundary 0.1 ne contient ni clé API, ni SDK fournisseur, ni client HTTP.
Il ne fait aucun appel réseau et accepte uniquement des observations
synthétiques. Responses API et Agents API sont `CONTRACT_ONLY`; Decisions API
est `SHADOW_ONLY`; MCP, outils, arrière-plan et actions externes restent
`BLOCK`.

Une observation conforme produit au mieux `CANDIDATE`. Elle exige encore
Governance Kernel et ne produit jamais `ALLOW`.

## Décision en attente

La recette technique peut rendre le candidat admissible à une revue, mais ne
peut pas attribuer l'approbation de l'Apiculteur. L'adoption privée reste donc
`REVIEW`. La release privée `1.3.0-dev.1` n'est pas réécrite.
