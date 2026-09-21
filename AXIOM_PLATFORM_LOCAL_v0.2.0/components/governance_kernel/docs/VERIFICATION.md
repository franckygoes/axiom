# Procédure de vérification

## Contrôle d'autorité

Depuis une extraction vierge :

```bash
python3 verify_release.py
```

Le contrôle réussit uniquement si :

1. chaque fichier référencé correspond à son SHA-256 ;
2. les deux politiques JSON correspondent aux sources YAML actives ;
3. les 13 tests de release réussissent ;
4. les 28 tests du runtime réussissent ;
5. les cinq scénarios de démonstration correspondent aux résultats attendus.

Verdict attendu :

```text
AXIOM_GOVERNANCE_KERNEL_CHECK=PASS manifest_files=... release_tests=13 runtime_tests=28 tests_total=41 scenarios=5 e2e=15 combinations=816
```

## Tests négatifs de release

La suite vérifie explicitement le refus des situations suivantes :

- fichier référencé manquant ;
- fichier référencé modifié ;
- fichier supplémentaire absent du manifeste ;
- source de politique modifiée sans miroir JSON correspondant ;
- politique de gouvernance absente dans la démonstration de chaîne.

## Clean-room

Le gel final doit être validé après création du ZIP : extraction dans un dossier temporaire neuf, exécution du vérificateur depuis ce dossier, comparaison du nombre de fichiers et calcul du SHA-256 du ZIP.
