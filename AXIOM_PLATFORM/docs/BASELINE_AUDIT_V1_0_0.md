# AXIOM — Audit de référence v1.0.0

Date : 7 novembre 2026

Statut : **APPROVED — base saine pour le développement v1.1.0**

## Objet

Cet audit vérifie la release privée `v1.0.0` avant tout nouveau travail. Il ne
modifie ni la release, ni son tag, ni son périmètre d'autorité.

## Identité de la release

- branche de référence : `main` ;
- commit de référence : `cc40be635b9eda882a06e2d5f3a65903a2633eb7` ;
- tag annoté : `v1.0.0` ;
- cible du tag : le même commit que `main` et `origin/main` ;
- dépôt GitHub : privé ;
- licence : non décidée ;
- publication publique : non autorisée.

## Résultats vérifiés

| Porte | Résultat | Preuve |
| --- | --- | --- |
| Manifeste de plateforme | PASS | 281 fichiers vérifiés |
| Suite locale | PASS | 370 tests |
| Python 3.10 | PASS | 370 tests |
| Python 3.11 | PASS | 370 tests |
| Python 3.12 | PASS | 370 tests |
| Python 3.13 | PASS | 370 tests |
| Python 3.14 | PASS | 370 tests |
| Démonstration complète | PASS | `AXIOM_PLATFORM_DEMO=PASS` |
| Corpus emblématique | PASS | 4 profils, 16 scénarios |
| Régénération des preuves | PASS | aucune différence Git |
| Empreinte des preuves | PASS | `sha256:0504465c232045750b3897b26c2b7bd568859c883351a006468ce54b874a0f84` |
| Recette clean-room | PASS | vérificateur et démonstration dans une archive Git neuve |
| Mission Control | PASS | serveur local et parcours HTTP sur `127.0.0.1` |
| CI GitHub de `main` | PASS | exécution `42256132372` |

## Observation d'environnement

Les six tests HTTP de Mission Control ne peuvent pas ouvrir leur port local
dans un environnement qui interdit les sockets. Ils passent sans modification
du code lorsque la recette reçoit l'autorisation d'utiliser exclusivement
`127.0.0.1`. Ce comportement relève de l'environnement d'exécution et non d'une
anomalie AXIOM.

## Conclusion

Aucune correction corrective de la `v1.0.0` n'est requise. La release reste
figée et reproductible. Les développements suivants partent de ce commit sur la
branche `develop/v1.1.0`. Le tag `v1.0.0` demeure immuable.

