---
name: axiom-decision
description: Applique des politiques AXIOM explicites à un rapport de validation et un score pour préparer une décision de contenu et de gouvernance vérifiable. Utiliser en dernière étape d'analyse; ne pas utiliser pour publier, exécuter une action externe, réévaluer le candidat ou contourner une validation humaine.
---

# AXIOM Decision

## Mission

Appliquer deux politiques distinctes : la politique de contenu produit `ACCEPT`, `REGENERATE` ou `REJECT`; la politique de gouvernance produit `ALLOW`, `REVIEW` ou `BLOCK`. Le Skill prépare une recommandation structurée. Seuls le runtime, les politiques versionnées et les gates humaines requises font autorité.

## Préconditions

Vérifier les contrats amont, la concordance de `run_id`, `request_id`, `profile_id` et `profile_version`, la somme du score, la bande, la politique de décision et la politique de gouvernance. Toute absence ou incohérence implique `CONTRACT_ERROR` sans décision.

## Décision de contenu

Appliquer dans cet ordre :

1. `REJECT` sur issue critique, plage de rejet ou alerte de crédibilité non récupérable.
2. Sinon `REGENERATE` sur `validator_status = FAIL`, plage de régénération ou faiblesse récupérable.
3. Sinon `ACCEPT` seulement sur `PASS`, sans issue critique ni alerte de crédibilité, dans la plage d'acceptation.

Chaque entrée valide doit atteindre exactement une branche.

## Gouvernance

1. Prendre le plancher : `ACCEPT` vers au moins `ALLOW`, `REGENERATE` vers au moins `REVIEW`, `REJECT` vers `BLOCK`.
2. Évaluer toutes les règles de gouvernance.
3. Choisir la sévérité maximale entre plancher et règles déclenchées.
4. Une condition fournie mais non évaluable impose au moins `REVIEW`.
5. `publish_ready` est vrai si et seulement si le résultat autoritatif vaut `ALLOW`.

## Invariants

- Ne pas inspecter ou réécrire le candidat.
- Ne pas créer de nouvelle issue et ne pas recalculer les dimensions.
- Une règle peut durcir la gouvernance, jamais l'assouplir.
- Une politique absente est une erreur de contrat, pas une permission par défaut.
- Une régénération contient une à trois consignes fondées sur des règles amont.
- Ne jamais publier, envoyer, trader, modifier un système ou déclencher une action externe sur la seule sortie de ce Skill.
- Respecter toute gate humaine et la borne d'itération du runtime.

## Intégration AXIOM

Le Governance Kernel exécute la décision autoritative. Le Skill sert à préparer, expliquer ou contrôler l'entrée et la sortie de cette étape; il n'est pas un bouton d'autorisation autonome.

Lire [references/contracts-and-evals.md](references/contracts-and-evals.md) pour les invariants et tests de non-régression.
