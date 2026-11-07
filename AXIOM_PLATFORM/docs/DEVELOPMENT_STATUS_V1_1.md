# AXIOM — État de développement v1.1.0

Dernière mise à jour : 7 novembre 2026

## État courant

- branche : `develop/v1.1.0` ;
- base : `v1.0.0` au commit `cc40be635b9eda882a06e2d5f3a65903a2633eb7` ;
- audit de base : terminé, `APPROVED` ;
- prochaine porte : corpus et preuves v0.2 ;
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

## Prochaine reprise autonome

1. définir le contrat commun des dossiers de preuve v0.2 ;
2. enrichir les pièces OSINT et cyber ;
3. ajouter les tests de provenance, couverture et altération ;
4. régénérer les preuves et le manifeste ;
5. exécuter la recette complète avant le commit de jalon.

## Commande de référence

```bash
python3 AXIOM_PLATFORM/verify_release.py
```

Mission Control requiert l'autorisation d'ouvrir un port temporaire uniquement
sur `127.0.0.1` pendant ses tests HTTP.

