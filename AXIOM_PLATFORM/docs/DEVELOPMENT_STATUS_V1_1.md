# AXIOM — État de développement v1.1.0

Dernière mise à jour : 7 novembre 2026

## État courant

- branche : `develop/v1.1.0` ;
- base : `v1.0.0` au commit `cc40be635b9eda882a06e2d5f3a65903a2633eb7` ;
- audit de base : terminé, `APPROVED` ;
- porte active : corpus et preuves v0.2, phase 1 OSINT/cyber terminée ;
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
- dossiers OSINT et cyber liés à treize fichiers locaux par SHA-256 ;
- huit preuves v0.2 régénérables (`NOMINAL / AMBIGUOUS / CONTRADICTION / TAMPER`) ;
- provenance, couverture, chemins, autorité, altérations, portabilité et artefacts générés couverts par dix-sept tests.
- recette globale passée avec 387 tests et 304 fichiers sous manifeste ;
- matrice Python 3.10, 3.11, 3.12, 3.13 et 3.14 passée ;
- démonstration globale passée avec `evidence_v0_2=PASS`.

## Prochaine reprise autonome

1. porter marché historique et fraude synthétique au même contrat v0.2 ;
2. régénérer les seize preuves v0.2 et leurs manifestes ;
3. exécuter la recette complète et la matrice Python ;
4. fermer la porte Corpus ;
5. ouvrir la porte Persistance/Reprise.

## Commande de référence

```bash
python3 AXIOM_PLATFORM/verify_release.py
```

Mission Control requiert l'autorisation d'ouvrir un port temporaire uniquement
sur `127.0.0.1` pendant ses tests HTTP.

