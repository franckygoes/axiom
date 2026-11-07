# AXIOM — Roadmap v1.1.0

Date de référence : 7 novembre 2026

Branche de travail : `develop/v1.1.0`

Base : release privée `v1.0.0`, auditée et approuvée

## Objectif

La `v1.1.0` renforce la démonstration d'AXIOM sans élargir son autorité. Elle
remplace les cas minimaux par des dossiers locaux plus riches, éprouve la
reprise après interruption réelle, améliore Mission Control et relie chaque
affirmation du White Paper à une preuve exécutable.

## Porte 1 — Corpus et preuves v0.2

État : `VALIDÉE`. Quatre dossiers, seize scénarios, recette clean-room locale
et matrice Python 3.10 à 3.14 passées. La confirmation CI appartient au jalon Git.

Produire quatre dossiers structurés :

- OSINT sur corpus public autorisé, figé et sans personne privée ciblée ;
- marché historique sur données locales, sans prévision, conseil ou ordre ;
- crise cyber défensive entièrement synthétique ;
- fraude entièrement synthétique, sans accusation ni action de compte.

Chaque profil doit prouver `NOMINAL`, `AMBIGUOUS`, `CONTRADICTION` et `TAMPER`,
conserver la provenance des pièces et générer un manifeste SHA-256.

Porte de sortie : seize scénarios reproductibles, aucune collecte ou action
externe, altération bloquée avant le premier message.

## Porte 2 — Persistance, interruption et reprise

État : `VALIDÉE`. Reprises et récupérations après `PLAN_READY` et
`HIVE_COMPLETED` sont exécutées dans de nouveaux processus. Dix scénarios
prouvent l'anti-rejeu et les refus fail-closed sous Python 3.10 à 3.14.

Éprouver la reprise dans un nouveau processus après les frontières
`PLAN_READY` et `HIVE_COMPLETED`, ainsi que l'arrêt brutal, la mauvaise clé,
l'altération d'artefact, le fichier inattendu et la dérive de version.

Porte de sortie : aucune réexécution silencieuse des agents et chaque état
invalide échoue fermé avec une preuve explicite.

## Porte 3 — Mission Control v0.2

État : `VALIDÉE`. L'application expose le dossier, les empreintes,
la chronologie authentifiée, les agents et messages, la reprise explicite et la
preuve anti-rejeu. L'export JSON autonome est vérifié avant téléchargement.
Le parcours visuel complet plan, approbation, Ruche, gouvernance et attestation
finale a été contrôlé sur l'interface loopback.

Rendre visibles le dossier de mission, les pièces, les portes, les
interruptions, la reprise, les agents, les messages et l'export de preuves.
Conserver le loopback exclusif, le jeton de mutation et l'absence d'actifs
distants.

Porte de sortie : recette fonctionnelle, visuelle et de sécurité sur le parcours
complet et sur les principaux refus.

## Porte 4 — White Paper v1.1

État : `VALIDÉE`. Le White Paper décrit la release réelle, les quatre études de
cas, les dix scénarios de résilience, Mission Control v0.2, le modèle de menace
et les limites. Vingt affirmations sont liées à un artefact, un contrôle
exécutable et une limite dans la matrice v1.1.

Actualiser l'architecture, les quatre études de cas, les résultats de
résilience, le modèle de menace, les limites et la matrice affirmation-preuve.

Porte de sortie : aucune revendication sans test, artefact ou limite explicite.

## Porte 5 — Release privée v1.1.0

État : `VALIDÉE`. La suite complète, la matrice Python 3.10 à 3.14, la
démonstration, la recette clean-room, le contrôle visuel et la CI GitHub privée
passent sur le commit de release. Les branches `main` et `develop/v1.1.0` ainsi
que le tag annoté `v1.1.0` désignent ce même contenu manifesté.

Exécuter la suite complète, la matrice Python 3.10 à 3.14, la démonstration, la
recette clean-room, le contrôle visuel et la CI GitHub privée. Vérifier ensuite
branche, commit, manifestes et tag avant le gel.

Porte de sortie : tag annoté `v1.1.0`, CI verte et dépôt toujours privé. Toute
publication publique et toute décision de licence restent hors périmètre.

