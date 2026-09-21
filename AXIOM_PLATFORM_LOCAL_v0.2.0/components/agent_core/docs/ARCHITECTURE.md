# Architecture — AXIOM Agent Core v0.1.0

## Machine d’état

```text
CREATED -> VALIDATING -> VALIDATED
                         |
                         v
PERCEIVING -> PERCEIVED -> PLANNING -> PLANNED
                                        |
                                        v
                                     ACTING
                                        |
                                        v
                                    VERIFYING
                                      / | \
                                     /  |  \
                              ADJUSTING | COMPLETED
                                  |     |
                                  +-----+

Les sorties sûres sont explicites : `BLOCKED` intervient au préflight ; `ESCALATED`, `INTERRUPTED` ou `FAILED` arrêtent une exécution engagée selon la table de transitions.
```

La table exacte des transitions est versionnée dans `policies/agent_core_policy_v0_1.json` et validée au chargement.

## Préflight

Avant toute action, Agent Core vérifie :

- les trois schémas et versions ;
- les décisions compatibles du Prompt Kernel ;
- l’absence de revue humaine en attente ;
- la liaison du plan au paquet exact ;
- le budget de cycles ;
- la double liste blanche ;
- les interdictions ;
- l’enregistrement de chaque action ;
- la classe d’effet autorisée ;
- l’audit chaîné obligatoire.

Tout échec produit `BLOCKED` avec zéro cycle exécuté.

## Cycle

Un cycle contient exactement :

1. sélection d’une action déjà approuvée ;
2. appel du handler avec contrôle d’interruption ;
3. normalisation JSON du résultat ;
4. passage obligatoire en `VERIFYING` ;
5. appel du vérificateur avec le même contrôle d’interruption ;
6. verdict `PASS / RETRY / FAIL / ESCALATE` ;
7. mise à jour d’état seulement après `PASS` et seuil atteint.

Un `RETRY` répète la même action dans la limite du Blueprint. Il ne constitue pas encore une replanification sémantique.

## Audit

Chaque événement contient :

- index ;
- identifiant d’exécution ;
- horodatage UTC ;
- état ;
- type d’événement ;
- détails structurés ;
- hash précédent ;
- hash de l’événement.

Le journal en mémoire et le fichier JSONL peuvent être vérifiés indépendamment. Une impossibilité d’écrire le journal arrête l’exécution avec `AUDIT_FAILURE`.
