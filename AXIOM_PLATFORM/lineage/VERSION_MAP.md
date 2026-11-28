# AXIOM — table de correspondance des versions

Date : 28 novembre 2026

Cette table relie les numéros de version qui coexistent dans le dépôt et dans
les documents hors dépôt. Elle ne crée aucune autorité : le statut d'une release
est celui de son fichier `release/AXIOM_SUITE_ACCEPTANCE_*.json`.

## Suite et plateforme

| Suite | Plateforme | Commit local | Statut | Tests annoncés | Preuve |
|---|---|---|---|---|---|
| `1.2.0` | `1.1.0` | `ae286b7` (tag `v1.2.0`) | Base publique figée | 406 | `release/AXIOM_SUITE_ACCEPTANCE_v1.2.0.json` |
| `1.3.0-dev.1` | `1.2.0-dev.1` | `64902f7` | `APPROVED_PRIVATE` | 433 (3.10 à 3.12) | `release/AXIOM_SUITE_ACCEPTANCE_v1.3.0-dev.1.json`, `docs/AUDIT_LOCAL_J0_2026-11-24.md` |
| `1.3.0-dev.2` | `1.2.0-dev.2` | `ecf05fa` (candidat `028efa9`) | `APPROVED_PRIVATE` | 452 | `release/AXIOM_SUITE_ACCEPTANCE_v1.3.0-dev.2.json` |
| `1.3.0-dev.3` | `1.2.0-dev.3` | candidat de la branche `release/axiom-1.3.0-dev.3` | Voir l'acceptation dev.3 si elle existe, sinon `REVIEW` | Mesurés dans `release/AXIOM_SUITE_CANDIDATE_v1.3.0-dev.3.json` | `verify_candidate_dev3.py`, `verify_private_release_dev3.py` |

Le fichier racine `VERSION` reste `1.2.0` : il désigne la base publique figée.
`CANDIDATE_VERSION` désigne la suite candidate ou approuvée la plus récente.

## Validité des vérificateurs

| Vérificateur | Valide au commit |
|---|---|
| `verify_release.py` | tag `v1.2.0` |
| `verify_private_release.py` (dev.1) | `64902f7` |
| `verify_candidate.py`, `verify_private_release.py` (dev.2), `MANIFEST_CANDIDATE_SHA256.txt` | `ecf05fa` |
| `verify_candidate_dev3.py`, `verify_private_release_dev3.py`, `MANIFEST_CANDIDATE_v1.3.0-dev.3_SHA256.txt` | candidat dev.3 et ses successeurs |

Les vérificateurs dev.2 échouent volontairement au HEAD dev.3, parce qu'ils
exigent `1.3.0-dev.2` et `1.2.0-dev.2`. La CI les exécute sur leur commit figé.

## Arbres et documents hors autorité courante

| Élément | Version affichée | Rôle |
|---|---|---|
| `AXIOM_PLATFORM_LOCAL_v0.1.0/` (hors Git) | `LOCAL_v0.1.0` | Version précédente figée |
| `AXIOM_VALIDATION_RUNTIME_v1.0/` (hors Git) | Runtime `1.0` | Miroir historique ; copie versionnée dans `components/governance_kernel/` |
| Dossier Codex du 21 août, `ARCHITECTURE_ACTUELLE_AXIOM_20260821_v1.0.md` | `LOCAL_v0.2.0`, 233 tests | Historique ; le dossier `AXIOM_PLATFORM_LOCAL_v0.2.0/` qu'il cite n'existe plus, l'arbre courant est `AXIOM_PLATFORM/` |
| `axiom-showcase/README.md` | Suite `1.2.0`, plateforme `1.1.0`, 406 tests | Démonstrateur public séparé, non normatif |
