# Traçabilité des sources historiques

## Sources locales utilisées

1. `AXIOM Agent Core v1.0 — Architecture Specification.md`
   - Governance First ;
   - Bounded Autonomy ;
   - Traceability et Auditability ;
   - Agent Blueprints ;
   - listes d’actions autorisées et interdites ;
   - boucle `Perceive -> Analyse -> Decide -> Act -> Verify -> Log -> Update State`.

2. `AXIOM_ELITE_v1.4_clean.md`, section « Interface native vers AXIOM Agent Core v0.1 »
   - Agent Task Packet ;
   - Guardrails Packet ;
   - Verification Packet ;
   - boucle minimale `Perceive -> Plan -> Act -> Verify -> Adjust -> Escalate or Stop` ;
   - single-step bounded execution ;
   - verification before continuation ;
   - interruptibility always on ;
   - trace every state transition ;
   - escalate on uncertainty threshold.

## Traduction exécutable

| Exigence historique | Implémentation 0.1.0 |
|---|---|
| Agent Blueprint | Contrat JSON strict et validateur manuel |
| Actions autorisées | Intersection Prompt Kernel + Blueprint |
| Actions interdites | Priorité avant résolution d’outil |
| Une action à la fois | Un cycle pour une tentative d’action |
| Vérifier avant de continuer | Vérificateur obligatoire dans le registre |
| Interruptibilité | `ExecutionControl` partagé et checkpoints |
| Tracer chaque transition | Machine d’état + journal SHA-256 |
| Arrêt / escalade | Cinq états terminaux explicites |
| Agent Core en aval d’AXIOM ELITE | Contrôle de version et paquets d’interface |

## Réserve historique

Les anciens documents « Complete Project Documentation » ont servi de matériau conceptuel, pas de logiciel de référence : l’audit de Phase 0 a établi qu’ils étaient tronqués et non exécutables comme projet complet.
