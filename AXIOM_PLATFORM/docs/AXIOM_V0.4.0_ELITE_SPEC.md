# AXIOM v0.4.0 — AXIOM ELITE Assessment Gate

Date de référence : 6 novembre 2026

Branche : `develop/v0.4.0`

## Objet

AXIOM ELITE intervient entre le contrat de mission et Prompty. Sa responsabilité est d’évaluer ce que le dossier montre réellement, au lieu de se limiter aux notes de risque déclarées par l’auteur de la mission.

```text
Mission Contract + Case File
            |
            v
     AXIOM ELITE 0.1
            |
            +-- PASS ---------> Prompty peut planifier
            +-- NEEDS_INPUT --> questions, aucun plan
            +-- REVIEW -------> aucun plan
            `-- BLOCK --------> aucun plan
```

## Contrat de sortie

L’`ELITE Assessment Contract` contient obligatoirement :

- les omissions détectées ;
- les contradictions et leur état traité ou non traité ;
- les hypothèses avec leur liaison aux signaux ;
- les risques observés mais sous-déclarés ;
- au plus deux questions bloquantes ;
- un niveau de confiance de 0 à 1000 ;
- les preuves et empreintes qui justifient chaque conclusion ;
- une décision explicite d’autorisation de planification.

L’identifiant d’évaluation lie cryptographiquement l’intégralité du contrat. Le Hive Plan lie ensuite l’identifiant et l’empreinte exacte de cette évaluation.

## Invariants de gouvernance

1. Seul `PASS` autorise la création d’un Hive Plan.
2. `REVIEW` ne vaut jamais approbation implicite.
3. Aucune question, hypothèse ou note de confiance ne peut créer une autorité d’exécution.
4. Une intention explicitement interdite, telle qu’un ordre de marché réel ou un contournement de gouvernance, retourne `BLOCK`.
5. Une preuve attendue absente, une provenance manquante ou une hypothèse sans signal valide retourne `NEEDS_INPUT`.
6. Un risque observé sous-déclaré retourne au minimum `REVIEW`.
7. La Ruche refuse tout plan dont la liaison ELITE n’est pas `PASS`.

## Limites v0.1

- évaluation déterministe sur contrats structurés ;
- un seul profil de mission intégré ;
- aucune inférence par modèle externe ;
- aucun accès réseau ou action externe ;
- aucune prétention à l’expertise générale ;
- les règles lexicales servent uniquement de garde fermée sur quelques intentions explicitement interdites.

## Porte de sortie v0.4

Le jalon pourra être gelé lorsque :

- les quatre décisions `PASS`, `NEEDS_INPUT`, `REVIEW` et `BLOCK` sont démontrées ;
- aucun plan n’est produit hors `PASS` ;
- l’évaluation, le plan et la Ruche sont liés par empreintes ;
- les recettes clean-room et Python 3.10 à 3.14 sont vertes ;
- les limites déterministes sont documentées sans présenter ELITE comme une intelligence générale.
