# Compatibilité Python — AXIOM

Date de vérification : 2026-08-19  
Runtime : AXIOM Validation Runtime v1.0  
Statut : vérifié localement

## Plage supportée

AXIOM Governance Kernel prend en charge **Python 3.9 à Python 3.14 inclus**.

Le runtime actif et le vérificateur utilisent uniquement la bibliothèque standard. Aucune installation de dépendance Python tierce n'est nécessaire.

## Matrice vérifiée

| Version | Vérificateur global | Tests release | Tests runtime | Verdict |
|---:|---:|---:|---:|---|
| 3.9.6 | PASS | 13/13 | 28/28 | SUPPORTÉ |
| 3.10 | PASS | 13/13 | 28/28 | SUPPORTÉ |
| 3.11 | PASS | 13/13 | 28/28 | SUPPORTÉ |
| 3.12 | PASS | 13/13 | 28/28 | SUPPORTÉ |
| 3.13 | PASS | 13/13 | 28/28 | SUPPORTÉ |
| 3.14.0 | PASS | 13/13 | 28/28 | SUPPORTÉ |

## Commande d'autorité

Depuis la racine du paquet :

```bash
python3 verify_release.py
```

Le verdict attendu est :

```text
AXIOM_GOVERNANCE_KERNEL_CHECK=PASS manifest_files=... release_tests=13 runtime_tests=28 tests_total=41 scenarios=5 e2e=15 combinations=816
```

Une version future de Python ne sera déclarée supportée qu'après exécution complète de cette commande. Les versions antérieures à Python 3.9 ne font pas partie du périmètre supporté.
