# Architecture du registre de missions

Le registre est une autorité de sélection, pas un moteur d’exécution. Prompty et la Ruche ne pourront instancier que les profils présents dans ce registre et explicitement reliés à une politique d’exécution approuvée.

La v0.2 ferme six profils et leurs frontières, dont `AVASO_BILLING_V0_1`.
Prompty doit consulter ce registre avant toute politique locale ; aucune politique
de composant ne peut étendre seule l’autorité de la plateforme.
