# Frontières du composant AXIOM Governance Kernel

## AXIOM Governance Kernel

Le présent paquet contient uniquement le noyau déterministe de gouvernance : runtime, contrats exécutables, politiques d'exemple, tests, démonstration et documentation.

Il exclut les configurations privées des GPT, les sources originales reçues, les comptes rendus internes et les archives de correction.

## AXIOM Engineering

La branche Engineering reste un paquet séparé. Elle conserve :

- les cinq configurations GPT normalisées ;
- les sources originales privées ;
- les documents d'architecture détaillés ;
- les audits, registres et historiques ;
- le runtime complet et ses preuves de développement.

Engineering est la source de maintenance. Un fichier ne rejoint une future application AXIOM qu'après sélection explicite, contrôle, documentation et ajout à son manifeste propre.

## AXIOM White Paper

Le White Paper est un livrable éditorial séparé. Il n'est pas présent dans ce paquet et son absence n'est pas masquée par les documents techniques.

## Future application AXIOM

La future application démontrable devra intégrer la Ruche, Prompty, AXIOM ELITE, Agent Core et des agents spécialisés gouvernés. Ces composants ne font pas partie du présent Governance Kernel. Leur développement et leur orchestration constituent les phases suivantes d'AXIOM Engineering.

L’ancien nom de travail « AXIOM Public MVP » désignait ce noyau déterministe. Il est abandonné pour éviter de le confondre avec la future application multi-agent.
