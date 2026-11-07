# AXIOM — État de développement v1.1.0

Dernière mise à jour : 7 novembre 2026

## État courant

- branche : `develop/v1.1.0` ;
- base : `v1.0.0` au commit `cc40be635b9eda882a06e2d5f3a65903a2633eb7` ;
- audit de base : terminé, `APPROVED` ;
- porte 1 : corpus et preuves v0.2 fermée et validée ;
- porte 2 : persistance, interruption et reprise vérifiable fermée et validée ;
- prochaine porte : Mission Control v0.2 ;
- publication : interdite ;
- licence : non décidée ;
- réseau métier et actions externes : interdits.

## Terminé

- identité locale et distante de la release vérifiée ;
- dépôt GitHub confirmé privé ;
- 370 tests passés sous Python 3.10, 3.11, 3.12, 3.13 et 3.14 ;
- démonstration de bout en bout passée ;
- 16 preuves régénérées sans différence ;
- recette clean-room passée ;
- CI GitHub de la base confirmée verte.
- contrat commun de dossier de preuve v0.2 implémenté en échec fermé ;
- dossiers cyber, OSINT, marché historique et fraude liés à vingt-et-un fichiers locaux par SHA-256 ;
- seize preuves v0.2 régénérables (`NOMINAL / AMBIGUOUS / CONTRADICTION / TAMPER`) ;
- provenance, couverture, chemins, autorité, altérations, portabilité et artefacts générés couverts par dix-sept tests.
- Run Journal v0.3 avec compteurs d'événements anti-rejeu et récupération liée au dernier événement authentifié ;
- reprises inter-processus validées après `PLAN_READY` et `HIVE_COMPLETED` ;
- arrêts brutaux réels validés après les deux frontières durables ;
- dix preuves de résilience couvrant reprise, récupération confirmée, mauvaise clé, altération, fichier inattendu, dérive de version et liaison de récupération ;
- chaque plan et chaque exécution de la Ruche sont prouvés exactement une fois ;
- recette globale passée avec 398 tests et 319 fichiers sous manifeste ;
- matrice Python 3.10, 3.11, 3.12, 3.13 et 3.14 passée ;
- démonstration globale passée avec `evidence_v0_2=PASS`.
- démonstration globale passée avec `resilience=PASS` et dix scénarios.

## Prochaine reprise autonome

1. rendre visibles le dossier, les pièces et les portes de gouvernance ;
2. afficher interruptions, récupération, agents, messages et preuves anti-rejeu ;
3. ajouter l'export local du paquet de preuves ;
4. éprouver le parcours opérateur complet et ses principaux refus ;
5. conserver loopback exclusif, jeton de mutation et absence d'actifs distants.

## Commande de référence

```bash
python3 AXIOM_PLATFORM/verify_release.py
```

Mission Control requiert l'autorisation d'ouvrir un port temporaire uniquement
sur `127.0.0.1` pendant ses tests HTTP.

