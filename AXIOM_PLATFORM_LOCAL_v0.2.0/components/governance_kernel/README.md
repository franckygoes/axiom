# AXIOM Governance Kernel

Version : **1.0.0**  
Statut : **stable local vérifié — publication non autorisée**  
Runtime : Python 3.9 à 3.14, bibliothèque standard uniquement

AXIOM Governance Kernel est le moteur local de validation et de gouvernance déterministe d’AXIOM. Il charge des contrats JSON, applique des politiques versionnées, produit des décisions structurées et conserve une frontière nette entre décision de contenu et décision de gouvernance.

Il ne contacte aucun GPT, n'appelle aucune API, ne génère aucun contenu et ne publie rien.

## Essai en une commande

```bash
python3 demo.py --check
```

Résultat attendu :

```text
AXIOM_DEMO_CHECK=PASS scenarios=5
```

Pour afficher les cinq résultats :

```bash
python3 demo.py
```

La démonstration couvre :

- `ALLOW` pour une opération explicitement autorisée ;
- `REVIEW` lorsqu'une validation humaine est requise ;
- `BLOCK` pour une demande hors périmètre ;
- une décision de contenu `ACCEPT` durcie en gouvernance `REVIEW` ;
- un `CONTRACT_ERROR` lorsque la politique de gouvernance manque.

## Vérification complète

```bash
python3 verify_release.py
```

Cette commande contrôle le manifeste et sa couverture exhaustive, la provenance des politiques, 13 tests de release, 28 tests du runtime, 15 scénarios E2E, les 816 combinaisons de politique et les cinq démonstrations.

## Structure

| Chemin | Rôle |
|---|---|
| `axiom_runtime/` | Code déterministe du runtime |
| `data/` | Politiques JSON et faisceaux de preuve enregistrés |
| `profiles/` | Sources YAML des deux politiques actives |
| `examples/` | Entrées publiques commentées |
| `tests/` | Tests unitaires et scénarios E2E |
| `release_tests/` | Tests du paquet, des altérations et de la démonstration |
| `docs/` | Installation, gouvernance, compatibilité et frontières produit |
| `demo.py` | Démonstration unifiée |
| `verify_release.py` | Vérificateur autonome |
| `MANIFEST_SHA256.txt` | Empreintes de tous les autres fichiers |

## Limites

Ce noyau prouve l'exécution locale de règles déterministes sur des données structurées. Il ne prouve pas le comportement probabiliste de GPT externes, la sécurité d'une future API, la validité universelle des politiques métier ou le fonctionnement de la Ruche.

La licence publique n'est pas encore choisie. Ce paquet local ne doit donc pas être redistribué avant décision explicite du propriétaire. Voir `LICENSE_STATUS.md`.
