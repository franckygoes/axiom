# Guide opérateur AXIOM

## Finalité

Mission Control est le poste local permettant à un opérateur humain de préparer
une mission, examiner le raisonnement borné d'AXIOM ELITE et de Prompty,
autoriser explicitement un plan, observer la Ruche et soumettre le résultat à la
gouvernance finale.

Le bouton d'approbation n'est pas décoratif : l'identité déclarée du réviseur,
son motif et l'empreinte exacte du plan sont persistés ensemble. AXIOM ne les
invente jamais.

## Parcours normal

1. Lancer Mission Control avec `python3 AXIOM_PLATFORM/mission_control.py`.
2. Charger l'exemple ou saisir un `Mission Contract` et un `Case File` JSON.
3. Choisir **Évaluer et préparer le plan**.
4. Examiner l'évaluation ELITE, le statut du planificateur, la liste des agents
   et l'empreinte du plan.
5. Si le plan est acceptable, saisir un identifiant de réviseur et un motif
   explicite, puis approuver. La Ruche s'exécute et s'arrête avant la décision
   finale.
6. Examiner l'état de la Ruche, ses agents, la chaîne directe de ses messages,
   les empreintes et la chronologie authentifiée.
7. Soumettre le résultat à la gouvernance. La mission se termine par une
   décision `ALLOW`, `REVIEW` ou `BLOCK` traduite dans le dossier final.
8. Vérifier l'attestation anti-rejeu puis utiliser **Exporter la preuve vérifiée**
   pour obtenir un paquet JSON autonome. Ce paquet ne contient jamais la clé.

## Signification des états

- `PLAN_READY` : le plan existe, mais aucune Ruche ne peut démarrer sans
  approbation humaine liée à ce plan.
- `HIVE_COMPLETED` : les agents ont terminé, mais le résultat n'est pas encore
  une décision de gouvernance.
- `GOVERNANCE_COMPLETED` : la décision finale et les preuves ont été persistées.
- `INTERRUPTED` : arrêt contrôlé à une frontière prévue ; ce n'est pas un échec.
- `INVALID` ou intégrité différente de `PASS` : ne pas reprendre ; préserver le
  dossier et enquêter sur la clé, les versions ou une modification d'artefact.

## Lire les décisions

- `ALLOW` signifie que les règles du profil courant autorisent le résultat dans
  la limite du contrat. Cela n'accorde aucun droit externe supplémentaire.
- `REVIEW` impose une décision humaine. Le contenu ne doit pas être traité comme
  validé ou publiable.
- `BLOCK` arrête le parcours. Contourner le blocage en modifiant directement un
  artefact invalide le journal.

## Reprise et conservation

Une reprise revalide l'état, les artefacts, la chaîne d'événements, la clé locale
et les versions des composants. Elle refuse une étape sautée, une empreinte
altérée, une mauvaise clé ou une dérive de version.

Après un arrêt brutal, Mission Control peut afficher un checkpoint `ACTIVE`.
N'adopter ce checkpoint qu'après avoir vérifié que l'ancien processus est bien
terminé et coché la confirmation. La demande est liée au stade et à la pointe
exacte du journal. L'adoption persiste l'interruption puis laisse l'opérateur
devant la porte normale : approbation du plan ou gouvernance finale. Elle ne
réexécute donc aucun agent et n'invente aucune autorisation.

Pour archiver une preuve, conserver ensemble le dossier de mission et la version
exacte d'AXIOM utilisée. Conserver la clé séparément. Ne pas versionner les
journaux contenant des données réelles sans revue de confidentialité.

## Incidents opérateur

- Mission absente : vérifier le dossier `--storage` utilisé au lancement.
- Intégrité en échec : ne rien réécrire ; travailler sur une copie et conserver
  l'original.
- Clé perdue : le dossier reste lisible comme fichiers, mais AXIOM doit refuser
  de l'authentifier ou de le reprendre.
- Port occupé : relancer avec un autre port local, par exemple `--port 8877`.
- Besoin d'action externe : AXIOM v1.0 ne l'autorise pas implicitement. Créer un
  nouveau profil, ses règles, ses tests et une porte humaine avant tout ajout.
