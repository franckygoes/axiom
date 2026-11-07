# AXIOM — État de développement v1.1.0

Dernière mise à jour : 7 novembre 2026

## État courant

- branche : `develop/v1.1.0` ;
- base : `v1.0.0` au commit `cc40be635b9eda882a06e2d5f3a65903a2633eb7` ;
- audit de base : terminé, `APPROVED` ;
- porte 1 : corpus et preuves v0.2 fermée et validée ;
- porte 2 : persistance, interruption et reprise vérifiable fermée et validée ;
- porte 3 : Mission Control v0.2 fermée et validée localement ;
- porte 4 : White Paper v1.1 et matrice affirmation-preuve fermée localement ;
- prochaine porte : recette finale et gel privé v1.1.0 ;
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
- recette globale actuelle portée à 406 tests et 320 fichiers sous manifeste ;
- matrice actuelle Python 3.10, 3.11, 3.12, 3.13 et 3.14 passée ;
- démonstration globale passée avec `evidence_v0_2=PASS`.
- démonstration globale passée avec `resilience=PASS` et dix scénarios.
- Mission Control v0.2 expose dossier, sources, empreintes, chronologie, agents,
  messages directs et preuve anti-rejeu ;
- reprise d'un checkpoint brutal liée au stade et à la pointe exacte, avec
  confirmation humaine et sans franchissement automatique de la porte suivante ;
- export local autonome du journal, du manifeste, des artefacts et de leur
  vérification, avec empreinte globale et sans clé ni chemin absolu ;
- vingt-deux tests fonctionnels et HTTP de Mission Control passés localement.
- contrôle visuel du parcours complet passé : plan, approbation, Ruche,
  gouvernance `REVIEW`, attestation anti-rejeu et accès à l'export.
- White Paper réécrit pour le candidat v1.1 avec quatre études de cas, résultats
  de résilience, menaces couvertes, hypothèses de confiance et hors-périmètre ;
- matrice v1.1 de vingt affirmations, chacune liée à une preuve, un test et une
  limite explicite ;

## Prochaine reprise autonome

1. vérifier la porte 4 sous Python 3.10 à 3.14 et en CI privée ;
2. arrêter la session du 7 novembre sur ce jalon documentaire propre ;
3. à la prochaine session seulement, ouvrir la porte 5 : recette finale,
   contrat d'acceptation v1.1, gel et tag privé.

## Commande de référence

```bash
python3 AXIOM_PLATFORM/verify_release.py
```

Mission Control requiert l'autorisation d'ouvrir un port temporaire uniquement
sur `127.0.0.1` pendant ses tests HTTP.

