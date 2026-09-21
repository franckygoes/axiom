# Traçabilité vers AXIOM ELITE v1.4

Source d’architecture : `AXIOM_ELITE_v1.4_clean.md`, corpus historique local.

| Exigence source | Implémentation |
|---|---|
| Internal Task Model | `compiler.py` — `internal_task_model` |
| Constraint Matrix | `compiler.py` — `_constraint_matrix` |
| Forbidden Moves Register | `constants.py`, policy JSON et `_forbidden_moves` |
| Six facteurs sur 100 | `risk.py` et policy JSON |
| Notes 0 à 5 | `contracts.py` |
| Poids 25/15/15/15/15/15 | policy JSON |
| Bandes 0–19, 20–39, 40–59, 60–79, 80–100 | `risk.py` et policy JSON |
| Force HIGH si conséquence ou domaine = 5 | `risk.py` |
| Force STRICT si trois facteurs >= 4 | `risk.py` et `policy.py` |
| Ambiguïté et vérification >= 4 | plafond d’adaptation dans `policy.py` |
| Irréversibilité >= 4 | trace de stabilisation et gate selon contexte |
| STRICT par défaut | `policy.py` |
| ADAPTIVE seulement si justifié | `policy.py` |
| A4 interdit | policy JSON et validation au chargement |
| A2 maximum avant benchmark | policy JSON et `policy.py` |
| Escalation Gate à quatre états | `policy.py` |
| Agent Task Packet | `compiler.py` |
| Guardrails Packet | `compiler.py` |
| Verification Packet | `compiler.py` |
| Trace minimale | `compiler.py` — `audit_trace` |

## Écarts conscients

- La couche d’assemblage d’artefact n’est pas implémentée : elle appartiendra au Builder de la Ruche.
- Le Kernel n’infère pas les notes de risque depuis du texte libre.
- Aucun seuil de confiance n’est inventé ; `confidence_threshold` reste `null` jusqu’à politique Agent Core.
- Le score est marqué `NOT_EMPIRICALLY_CALIBRATED`.
- Les règles de reprise sont transmises à Agent Core sans valeur arbitraire autre que l’exigence d’une borne Blueprint.
