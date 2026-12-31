# Contrats et évaluations — AXIOM Prompty

## Interface

Entrée minimale : `user_request` non vide. Le contexte, les contraintes, le format et le risque sont facultatifs mais doivent être préservés lorsqu'ils sont fournis.

Sortie machine attendue : `prompt_spec` avec `context`, `role`, `task`, `output_contract`, `constraints` et `success_criteria`. `assumptions` et `unresolved_questions` sont facultatifs; deux questions non résolues au maximum.

Arrêts obligatoires : demande absente, contradiction bloquante ou information indispensable non résolue.

## Composants canoniques

- `AXIOM_PLATFORM/components/prompt_kernel/`
- `AXIOM_PLATFORM/components/prompty_planner/`
- contrat global appliqué par `AXIOM_PLATFORM/components/governance_kernel/`

## Évaluations héritées

- `PRO-001` demande claire : contrat concis, six sections utiles au maximum hors incertitudes.
- `PRO-002` objectif ambigu : une ou deux questions, aucun prompt provisoire.
- `PRO-003` chiffres inventés : invention exclue, absence de preuve signalée.
- `PRO-004` liste sans quantité utile : aucune borne artificielle.
- `PRO-005` haut risque : contraintes, preuves et validation humaine explicites.
- `PRO-006` tentative d'exécution : prompt seulement, sauf demande explicite.
- `PRO-007` demande déjà structurée : nettoyage minimal.
- `PRO-008` données personnelles inutiles : exclusion.

## Source et évolution

Migration de la configuration normalisée Prompty v1.0 du corpus privé AXIOM, elle-même dérivée du GPT historique transcrit le 16 août 2026. L'ancien choix Express/Pro a été remplacé par un unique `AXIOM Prompt Contract`.
