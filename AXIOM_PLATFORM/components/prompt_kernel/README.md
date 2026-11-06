# AXIOM ELITE v1.4 — Prompt Kernel

Version : **0.1.0**  
Statut : **prototype exécutable local**  
Publication : **non autorisée**  
Runtime : Python 3.9 à 3.14, bibliothèque standard uniquement

## Fonction

Le Prompt Kernel compile un **AXIOM Prompt Contract structuré** en paquets gouvernés destinés à AXIOM Agent Core :

- Internal Task Model ;
- Execution Spec ;
- Constraint Matrix ;
- Forbidden Moves Register ;
- score de risque v1.4 à six facteurs ;
- mode `STRICT / ADAPTIVE` ;
- limite d’adaptation `A0 / A1 / A2` ;
- Escalation Gate ;
- Agent Task Packet ;
- Guardrails Packet ;
- Verification Packet ;
- trace d’audit déterministe.

## Frontière essentielle

Ce prototype **n’infère pas sémantiquement** le risque d’un texte libre. Les six notes de risque et leurs justifications sont fournies sous forme structurée, puis validées, pondérées et soumises aux règles de stabilisation.

Cette frontière empêche le moteur déterministe de prétendre comprendre ce qu’il ne peut pas établir seul. L’évaluation sémantique future appartiendra à Prompty ou à un agent qualificateur gouverné, avec validation et provenance.

Le Prompt Kernel ne génère pas le livrable métier et n’appelle aucun LLM.

## Essai

```bash
python3 run.py examples/minimal_pass.json
```

Écriture dans un fichier :

```bash
python3 run.py examples/minimal_pass.json --output output.json
```

Démonstration contrôlée :

```bash
python3 demo.py --check
```

Résultat attendu :

```text
AXIOM_PROMPT_KERNEL_DEMO=PASS scenarios=6
```

## Vérification complète

```bash
python3 verify_release.py
```

## Codes de sortie CLI

| Statut | Code |
|---|---:|
| `PASS` | 0 |
| `PASS_WITH_LIMITS` | 0 |
| `ESCALATE` | 2 |
| `BLOCK` | 3 |
| `CONTRACT_ERROR` | 4 |

## Politique de référence

`policies/axiom_elite_v1_4_policy.json` externalise :

- les poids du score ;
- les bandes de risque ;
- l’ordre de priorité ;
- les niveaux d’adaptation ;
- les interdictions absolues ;
- les règles de stabilisation.

Les bandes de risque, leur couverture `0–100` et l'état de calibration sont lus depuis cette politique, puis validés au chargement. Une irréversibilité notée `4` ou `5` interdit l'éligibilité automatique ; si une exécution automatisée est demandée, le Kernel impose une revue humaine disponible ou bloque.

Le total des poids vaut 100. A4 reste interdit et A2 constitue la limite maximale tant que l’adaptation n’a pas été benchmarkée.

## Déterminisme

Le résultat ne contient aucun horodatage généré localement. Un même contrat, une même politique et une même version du Kernel produisent le même `compilation_id` et le même document JSON.

## Structure

| Chemin | Rôle |
|---|---|
| `axiom_prompt_kernel/` | Validation, risque, policy, compilation et CLI |
| `contracts/` | Schémas JSON d’entrée, sortie et erreur |
| `policies/` | Politique AXIOM ELITE v1.4 versionnée |
| `examples/` | Contrat synthétique local |
| `tests/` | Tests fonctionnels, négatifs et déterministes |
| `release_tests/` | Tests d’intégrité du paquet |
| `demo.py` | Six scénarios de décision |
| `verify_release.py` | Vérificateur global local |

## Limites

- aucune génération métier ;
- aucun LLM ;
- aucune orchestration multi-agent ;
- aucun apprentissage automatique ;
- aucune calibration empirique du score ;
- aucun choix de licence ;
- aucune publication.
