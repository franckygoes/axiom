# Installation et exécution

## Prérequis

- macOS, Linux ou Windows avec un terminal ;
- Python 3.9 à 3.14 inclus ;
- aucune dépendance Python tierce ;
- aucun accès réseau nécessaire.

## Installation

1. Extraire le ZIP dans un nouveau dossier.
2. Ouvrir un terminal dans le dossier contenant `README.md`.
3. Vérifier la version de Python :

```bash
python3 --version
```

4. Lancer la vérification complète :

```bash
python3 verify_release.py
```

5. Lancer la démonstration :

```bash
python3 demo.py --check
python3 demo.py
```

Sous Windows, la commande peut être `py -3` à la place de `python3`.

## Exécution détaillée

Runtime générique :

```bash
python3 run.py --input examples/generic_allow.json --policies data/policies.json
```

Runtime de chaîne :

```bash
python3 chain_run.py
```

## Résolution d'erreurs

- `python3: command not found` : installer une version supportée de Python ou utiliser `py -3` sous Windows.
- `Manifest mismatch` : le paquet est incomplet ou un fichier a été modifié ; repartir du ZIP d'origine vérifié.
- `Policy provenance mismatch` : une source YAML ne correspond plus à son miroir JSON ; ne pas exécuter le paquet comme candidat validé.
- échec d'un test : conserver la sortie complète et ne pas déclarer la release vérifiée.
