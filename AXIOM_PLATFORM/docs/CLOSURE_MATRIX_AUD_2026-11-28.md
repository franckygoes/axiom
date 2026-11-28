# AXIOM — matrice de clôture AUD-020, AUD-023 et AUD-025

Date : 28 novembre 2026
Origine : audit de la chaîne GPT AXIOM v0.2 du 16 août 2026, verdict `BLOCK`

## Copie versionnée du runtime

Le dossier racine `AXIOM_VALIDATION_RUNTIME_v1.0/` est exclu par `.gitignore`
et reste un miroir historique. Le code et les tests correspondants sont
versionnés dans `components/governance_kernel/`, à l'octet près :

| Fichier versionné | SHA256 |
|---|---|
| `components/governance_kernel/tests/test_chain_runtime.py` | `26a3e518456bd30dc9b7552090a6067da91c123e731c63ada3fb285cf2283c30` |
| `components/governance_kernel/axiom_runtime/chain_runtime.py` | `f963cba239be11000d4b696b584d94cf705922c4107b7367df1366c478ca0405` |

`components/governance_kernel/verify_release.py` exécute ces tests par
`unittest discover`. Ils font donc partie du total de tests de la plateforme,
de la clean-room et de la CI.

## Matrice

| Constat | Description | Statut au candidat | Statut à l'acceptation | Preuve ou condition |
|---|---|---|---|---|
| AUD-020 | Un texte rejeté par le validateur pouvait sortir publiable | `CLOSABLE` | `CLOSED_REPRODUCIBLE` | Tests versionnés réussis sous Python 3.10 à 3.14, dans l'arbre de travail et dans une clean-room, avec empreintes concordantes |
| AUD-023 | La décision de gouvernance traduisait mécaniquement le score | `PARTIALLY_CLOSED` | `PARTIALLY_CLOSED` | Règles GOV-001 à GOV-008 présentes dans `data/governance_publication_v1.1.json`. Les conditions arrivent en booléens dans `data/governance_context_linkedin.json` ; aucun détecteur ne les calcule. La fermeture totale exige des détecteurs |
| AUD-025 | Aucun contrat appliqué ; moteur Python non branché | `OPEN` | `OPEN` | `chain_runtime.py` n'importe que `common`. `parser.py` et `validation_engine.py` ne sont branchés que via `orchestrator.py`. La fermeture exige une trace reproductible de leur branchement dans la chaîne |

## Tests AUD-020

Commande, depuis la racine du dépôt :

```text
cd AXIOM_PLATFORM/components/governance_kernel
python3.1x -m unittest -v tests.test_chain_runtime
```

Tests de référence :

- `test_e2e_011_validator_fail_high_score_never_accepts` : un validateur en
  échec interdit `ACCEPT`, même avec un score élevé ;
- `test_e2e_013_named_third_party_requires_review` ;
- `test_e2e_015_missing_governance_policy` ;
- `test_content_policy_covers_all_816_valid_combinations`.

Les sorties par interpréteur sont consignées dans
`release/evidence/v1.3.0-dev.3/` au moment de l'acceptation, avec leurs
empreintes dans l'acceptation dev.3.
