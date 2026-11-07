# Acceptation de release AXIOM v1.1

## Portée

Cette acceptation concerne une release privée, contrôlée par son propriétaire.
Elle ne décide aucune licence et n'autorise aucune publication publique.

## Portes obligatoires

Une release est acceptée seulement si toutes les portes suivantes passent :

1. `VERSION`, filiation et documentation désignent la même release.
2. `MANIFEST_SHA256.txt` couvre tous les fichiers distribués et chaque empreinte
   est exacte.
3. `python3 AXIOM_PLATFORM/verify_release.py` passe sans dépendance tierce.
4. Les 406 tests passent, dont les refus, altérations et reprises invalides.
5. Les 16 scénarios emblématiques passent sur quatre profils fermés.
6. Les 10 scénarios de résilience inter-processus passent, y compris arrêt
   brutal, liaison exacte, confirmation et preuve anti-rejeu.
7. Les 20 affirmations du White Paper possèdent une preuve, un test et une
   limite explicite.
8. `python3 AXIOM_PLATFORM/demo.py --check` termine le parcours complet.
9. Mission Control est vérifiée visuellement sur le parcours plan, approbation,
   Ruche et gouvernance.
10. Une archive Git neuve passe la même recette dans un dossier temporaire.
11. La CI privée passe sous Python 3.10, 3.11, 3.12, 3.13 et 3.14.
12. Le dépôt GitHub reste privé et aucun fichier `LICENSE` public n'est ajouté.

## Protocole clean-room

Depuis un commit propre, créer une archive avec `git archive`, l'extraire dans
un nouveau dossier temporaire, s'y déplacer et exécuter :

```bash
python3 AXIOM_PLATFORM/verify_release.py
python3 AXIOM_PLATFORM/demo.py --check
```

La recette clean-room ne doit dépendre ni d'un cache, ni d'un fichier non suivi,
ni du chemin du dépôt d'origine.

## Dossier de preuve

Le contrat structuré se trouve dans `release/ACCEPTANCE_V1.json`. Les preuves
techniques principales sont le manifeste de plateforme, les manifestes des
composants, les suites de preuves métier et de résilience, la matrice
affirmation-preuve, l'export Mission Control et les journaux de CI GitHub privés.

## Décisions différées

Les décisions suivantes restent explicitement hors de la release : licence,
passage public du dépôt, commercialisation, identité de production, accès
distant, connecteurs externes, achats et actions réelles. Elles nécessiteront une
décision séparée du propriétaire.
