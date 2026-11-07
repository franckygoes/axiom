---
name: axiom-scoring
description: Transforme un rapport de validation AXIOM conforme en score gouverné selon un profil explicite, avec dimensions, plafonds et justifications traçables. Utiliser après Validation; ne pas utiliser pour relire librement le candidat, créer de nouveaux constats, réécrire le contenu ou décider.
---

# AXIOM Scoring

## Mission

Calculer un score uniquement à partir du rapport du validateur et du profil de scoring fourni. Refuser toute notation lorsque le contrat ou le profil est incomplet.

## Préconditions

Vérifier le contrat du rapport, la concordance de `profile_id` et `profile_version`, et la présence explicite des dimensions, maxima, plafonds, bandes et définitions. Sinon retourner `CONTRACT_ERROR` sans score.

## Méthode

1. Évaluer chaque dimension depuis les contrôles, issues, issues critiques et preuves du validateur.
2. Appliquer chaque plafond déclenché par un identifiant de règle.
3. Si plusieurs plafonds ciblent une dimension, appliquer le plus bas.
4. Enregistrer chaque plafond et sa règle source.
5. Calculer `total` comme somme exacte des dimensions.
6. Vérifier le maximum et attribuer la bande configurée.
7. Déterminer `credibility_red_flag` et `recoverable_weakness` uniquement selon les définitions du profil.

## Sortie

Retourner uniquement du JSON valide dans l'enveloppe AXIOM commune, avec : profil, statut du validateur, issues critiques, scores par dimension, plafonds, total, maximum, bande, indicateurs de crédibilité/récupération et justifications.

## Invariants

- Ne jamais appliquer de plafond au total; les plafonds ne ciblent que les dimensions.
- Ne pas inspecter le candidat pour créer de nouveaux constats.
- Ne pas inventer un score, un seuil, une définition ou un profil manquant.
- Ne pas ignorer une issue critique.
- Ne pas réécrire le candidat et ne pas prendre la décision opérationnelle.

## Intégration AXIOM

Le Skill assiste le raisonnement de scoring. Le Governance Kernel demeure l'implémentation exécutable et vérifie la somme, les maxima, les plafonds et la concordance des profils.

Lire [references/contracts-and-evals.md](references/contracts-and-evals.md) pour le contrat et les non-régressions.
