# Architecture du Prompt Kernel 0.1.0

## Flux

```text
AXIOM Prompt Contract
        |
        v
Contract validation and normalization
        |
        +--> CONTRACT_ERROR si invalide
        |
        v
Internal Task Model + Constraint Matrix
        |
        v
Six-factor Risk Scoring
        |
        v
Decision Mode + Adaptation Policy
        |
        v
Escalation Gate
        |
        v
Agent Task / Guardrails / Verification Packets
```

## Couches v1.4 couvertes

| Couche AXIOM ELITE | Couverture 0.1.0 |
|---|---|
| Layer 0 — Input Framing | Contrat structuré validé ; pas de NLP libre |
| Layer 1 — Interpretation | Internal Task Model issu des champs contractuels |
| Layer 2 — Core Engineering | Execution Spec, Constraint Matrix, Forbidden Moves |
| Layer 3 — Decision Policy | `STRICT / ADAPTIVE`, priorité et escalade |
| Layer 4 — Risk Scoring | Six facteurs, poids, bandes et stabilisation |
| Layer 5 — Adaptive Layer | Calcul du plafond et du niveau appliqué |
| Layer 6 — Output Assembly | Hors périmètre : aucun artefact métier généré |
| Layer 7 — Agent Interface | Trois paquets Agent Core générés |

## États de gate

- `PASS` : contrat compilable et risque compatible ;
- `PASS_WITH_LIMITS` : exécution possible sous réserves explicites ;
- `ESCALATE` : précision ou gate humain requis ;
- `BLOCK` : contradiction critique, risque sans gate ou adaptation impossible.

## Règles fail-closed

- schéma inconnu : `CONTRACT_ERROR` ;
- facteur de risque absent ou supplémentaire : `CONTRACT_ERROR` ;
- note hors 0–5 : `CONTRACT_ERROR` ;
- action à la fois autorisée et interdite : `CONTRACT_ERROR` ;
- référence de conflit inconnue : `CONTRACT_ERROR` ;
- valeur non JSON, nombre non fini ou structure cyclique : `CONTRACT_ERROR` ;
- contradiction critique déclarée : `BLOCK` ;
- ambiguïté bloquante : `ESCALATE / REQUEST_PRECISION`.

## Interface future Agent Core

Le Kernel ne déclenche aucune action. Il transmet :

- l’objectif ;
- les actions autorisées et interdites ;
- les critères de succès ;
- les conditions d’arrêt ;
- les vérifications ;
- les règles d’escalade ;
- le mode, le risque et la limite d’adaptation.

Agent Core restera responsable de la machine d’état, de la boucle d’action, des outils, des reprises et de l’interruptibilité en exécution.
