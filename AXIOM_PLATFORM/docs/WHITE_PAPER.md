# AXIOM — White Paper technique v1.0

## Des agents autonomes, mais jamais souverains

### Résumé

AXIOM est une plateforme locale de missions multi-agents gouvernées. Son objectif
n'est pas de rendre un modèle « autonome » au sens d'une liberté d'action
générale. AXIOM transforme une intention humaine en une mission contractuelle,
la qualifie, produit un plan borné, sélectionne des agents inscrits dans un
registre fermé, vérifie leurs échanges et soumet le résultat à une décision
explicite, traçable et reproductible.

La proposition centrale est simple : la capacité d'un agent et son autorité sont
deux choses différentes. Un agent peut analyser, contredire, synthétiser ou
exécuter une opération locale sans recevoir le droit d'improviser une nouvelle
mission, une nouvelle route, une nouvelle permission ou une action externe.

La release v1.0 fournit un mode opératoire exécutable : AXIOM ELITE qualifie la
mission, Prompty construit le plan, la Ruche coordonne des agents gouvernés,
Governance Kernel statue, Run Journal conserve les preuves authentifiées et
Mission Control rend les portes humaines visibles.

## 1. Le problème

Les démonstrations d'agents privilégient souvent le résultat final. Elles
répondent mal à des questions pourtant essentielles :

- quelle mission exacte a été autorisée ?
- quelles données et hypothèses ont été utilisées ?
- qui a décidé la topologie et les droits des agents ?
- comment distinguer une exécution réussie d'un résultat acceptable ?
- que se passe-t-il si un fichier, un message ou un plan est modifié ?
- comment interrompre puis reprendre sans refaire silencieusement le travail ?
- où intervient réellement l'humain ?

Une chaîne capable de produire une sortie impressionnante mais incapable de
répondre à ces questions n'est pas gouvernée. Elle est seulement automatisée.

AXIOM part donc du principe inverse : la preuve, les limites et les arrêts font
partie du produit. `REVIEW` et `BLOCK` sont des résultats utiles, pas des échecs
à masquer.

## 2. Principes de conception

### 2.1 Fail-closed

Une donnée absente, une version inconnue, une transition invalide, une mauvaise
clé, une empreinte différente ou une autorité non déclarée arrête le parcours.
AXIOM ne transforme jamais l'incertitude technique en permission.

### 2.2 Autorité minimale

Chaque composant reçoit uniquement l'autorité nécessaire à sa fonction. ELITE
évalue, Prompty planifie, la Ruche exécute une topologie approuvée et Governance
Kernel décide. Aucun composant ne peut s'attribuer les pouvoirs d'un autre.

### 2.3 Déterminisme vérifiable

À entrées, politiques et versions identiques, les décisions structurantes et
leurs empreintes sont reproductibles. Les identifiants de compilation, plans,
Blueprints, messages et artefacts lient le parcours à son contexte exact.

### 2.4 Agents directs et gouvernés

La Ruche ne délègue pas sa mission à un intermédiaire opaque. Les agents
spécialisés communiquent directement selon des routes enregistrées. Chaque
message est authentifié et chaîné ; chaque agent passe par Agent Core.

### 2.5 Humain explicite

AXIOM ne fabrique jamais un consentement. Une porte humaine possède un réviseur
déclaré, un motif et un objet précis — ici l'empreinte du plan. Sans ces éléments,
la Ruche ne démarre pas.

### 2.6 Local-first

La release v1.0 fonctionne avec la bibliothèque standard Python, des corpus
locaux et Mission Control sur loopback. Elle n'a besoin d'aucun service distant
pour sa recette ou sa démonstration.

## 3. Architecture canonique

```text
Mission Contract + Case File
             |
             v
      AXIOM ELITE Agent
  omissions · contradictions · risques
             |
             v
      Prompty Planificateur
  Prompt Kernel · plan lié · budgets
             |
             v
       Porte humaine du plan
             |
             v
     Ruche d'agents gouvernés
  Sentinel -> Analyst -> Contradictor -> Briefing
             |
             v
       Governance Kernel
       ALLOW / REVIEW / BLOCK
             |
             v
 Run Journal + Mission Control
 état · preuves · interruption · reprise
```

Cette chaîne n'est pas une succession de textes libres. Chaque frontière possède
un contrat structuré, des règles de transition et des empreintes.

## 4. Les composants

### 4.1 Mission Contract

Le contrat décrit l'objectif, le profil, le cas, les contraintes, les critères
de succès, les incertitudes, les preuves attendues et le contexte d'exécution.
Il sépare l'intention de l'autorité réellement accordée.

### 4.2 AXIOM ELITE

ELITE est la porte sémantique avant planification. Il cherche les omissions, les
contradictions, les hypothèses insuffisamment soutenues et les risques
sous-déclarés. Il peut produire `PASS`, `NEEDS_INPUT`, `REVIEW` ou `BLOCK`.
Prompty ne reçoit une mission que si cette frontière l'autorise.

### 4.3 Prompty Planificateur

Prompty transforme le contrat accepté en `Hive Plan`. Il ne crée pas librement
des agents. Il sélectionne un profil approuvé, applique Prompt Kernel, fixe les
budgets et lie le plan aux entrées, aux politiques et aux Blueprints exacts.

### 4.4 Agent Core

Agent Core impose le cycle action, vérification et audit. Une opération doit être
présente à la fois dans le registre et dans le contrat de l'agent. Toute action
externe intégrée par défaut est refusée. Une action commencée doit produire une
vérification ; une vérification invalide arrête l'agent.

### 4.5 La Ruche

La Ruche exécute les agents dans une topologie fermée. Le profil de crise
fictionnelle utilise quatre rôles :

- `SENTINEL` contrôle et normalise les signaux ;
- `ANALYST` produit des faits et hypothèses liés aux sources ;
- `CONTRADICTOR` conserve les conflits, réserves et inconnues ;
- `BRIEFING` synthétise sans effacer les limites.

Les messages suivent des routes canoniques, sont authentifiés et forment une
chaîne vérifiable. Une altération ou une route non autorisée bloque avant la
suite du parcours.

### 4.6 Governance Kernel

Le noyau de gouvernance sépare la qualité d'exécution de l'autorisation du
résultat. Il produit :

- `ALLOW` quand la politique autorise le résultat dans le contexte exact ;
- `REVIEW` quand une décision humaine reste nécessaire ;
- `BLOCK` quand une règle dure, une incohérence ou une preuve invalide interdit
  la poursuite.

Le runtime historique v1.0 reste exécutable et couvert par des tests de
compatibilité, mais le noyau canonique est intégré à la plateforme actuelle.

### 4.7 Run Journal

Run Journal persiste mission, cas, plan, approbation humaine, exécution de la
Ruche et résultat final. L'état, le manifeste d'artefacts et la chaîne
d'événements sont authentifiés par HMAC-SHA-256. La clé reste séparée.

Deux interruptions sont intentionnelles : après le plan et après la Ruche. Une
reprise refuse les altérations, les étapes sautées, la mauvaise clé et les
versions différentes. Après une Ruche terminée, la reprise ne réexécute pas les
agents.

### 4.8 Mission Control

Mission Control présente le parcours sous forme d'application locale. Elle
permet de saisir une mission, examiner ELITE et Prompty, approuver le plan,
observer la Ruche, consulter les artefacts et déclencher la gouvernance finale.

Le serveur écoute exclusivement sur `127.0.0.1`, utilise un jeton de mutation en
mémoire, refuse les hôtes non locaux, limite les corps de requête et ne charge
aucun actif distant.

### 4.9 Specialist Factory

Specialist Factory montre comment créer un spécialiste sans lui conférer une
autorité générale. La conception passe par une Ruche dédiée, une validation, une
décision de gouvernance et un gel. Chaque exécution future reste liée à une
requête autorisée et repasse par la gouvernance.

## 5. Preuves emblématiques

AXIOM v1.0 inclut quatre profils fermés, choisis parce qu'ils représentent des
domaines où la confusion entre capacité et autorité est particulièrement
risquée :

| Profil | Ce qui est démontré | Limite dure |
| --- | --- | --- |
| Crise cyber synthétique | corrélation, contradiction, briefing sourcé | aucune remédiation réelle |
| OSINT sur corpus figé | analyse de sources autorisées et gelées | aucune collecte en direct |
| Marché historique | analyse reproductible de données passées | aucun ordre ni conseil personnalisé |
| Fraude synthétique | triage et réserves sur cas fictifs | aucune décision réelle sur une personne |

Chaque profil possède quatre scénarios :

- `NOMINAL` prouve le parcours autorisé et la chaîne complète ;
- `AMBIGUOUS` s'arrête avant la Ruche ;
- `CONTRADICTION` conserve le désaccord pour revue humaine ;
- `TAMPER` bloque l'altération avant le premier message.

Le corpus comprend donc seize preuves reproductibles, toutes locales.

## 6. Modèle de décision

AXIOM distingue trois plans souvent confondus :

1. **validité du contrat** — la mission est-elle structurée et cohérente ?
2. **validité de l'exécution** — les agents ont-ils respecté plans, budgets,
   routes et vérifications ?
3. **autorisation du résultat** — la politique permet-elle d'utiliser la sortie ?

Un agent peut terminer avec succès tandis que la gouvernance répond `REVIEW`.
C'est un comportement attendu : la preuve d'un calcul correct n'est pas une
permission d'agir.

## 7. Traçabilité et intégrité

La traçabilité ne se réduit pas à un fichier de logs. AXIOM conserve :

- les versions des composants ;
- les contrats et politiques ;
- les empreintes des entrées et du plan ;
- les Blueprints exacts ;
- les messages directs et leur chaîne ;
- les résultats et audits d'agents ;
- l'approbation humaine liée au plan ;
- les transitions du journal ;
- la décision finale et les artefacts qui la soutiennent.

Les manifestes SHA-256 couvrent les distributions de composants et de
plateforme. La recette refuse un fichier modifié, absent ou ajouté sans être
enregistré.

## 8. Vérification de la release

La release de référence est vérifiée par 370 tests couvrant les contrats,
politiques, manifestes, actions, audits, messages, planification, persistance,
serveur local et parcours de plateforme. La matrice cible Python 3.10 à 3.14.

La recette comprend aussi :

- une démonstration de bout en bout ;
- les seize scénarios emblématiques ;
- un lancement visuel complet de Mission Control ;
- une extraction clean-room par `git archive` ;
- une CI GitHub privée multi-Python.

Ces preuves établissent le comportement de la version livrée. Elles ne prouvent
pas la sécurité du système d'exploitation ni l'aptitude à une utilisation
réglementée ou critique.

## 9. Ce qu'AXIOM v1.0 n'est pas

AXIOM v1.0 n'est pas :

- un système d'identité ou d'autorisation de production ;
- une plateforme distante multi-utilisateur ;
- un robot de trading ;
- un outil de collecte OSINT en direct ;
- un produit de remédiation cyber autonome ;
- une mémoire experte auto-apprenante ;
- une garantie de vérité des sources fournies ;
- une permission de publier, commander, modifier ou contacter un tiers.

Ces limites ne diminuent pas la démonstration. Elles définissent précisément ce
qui a été construit et vérifié.

## 10. Mode opératoire extensible

Ajouter un nouveau domaine à AXIOM ne consiste pas à écrire une consigne plus
longue. Il faut :

1. définir un profil de mission et ses limites ;
2. enregistrer les agents, actions et routes nécessaires ;
3. établir les contrats d'entrée, de sortie et de preuve ;
4. écrire les règles de décision et les portes humaines ;
5. produire au minimum un cas nominal, ambigu, contradictoire et altéré ;
6. tester la reprise, les versions et les manifestes ;
7. soumettre le changement à une nouvelle recette clean-room.

Cette méthode rend l'évolution plus lente qu'une improvisation d'agents. Elle la
rend aussi explicable, testable et gouvernable.

## 11. Gouvernance du projet

Le dépôt reste privé et contrôlé par son propriétaire. Aucune licence publique
n'est décidée. Le stockage privé sur GitHub ne constitue ni une publication ni
une autorisation de redistribution. Une éventuelle ouverture future exigera une
décision de licence, une revue de sécurité dédiée et une validation explicite.

La v1.0 marque donc l'achèvement d'une plateforme privée démontrable, pas la fin
de toute évolution possible. Les nouvelles autorités, intégrations ou missions
seront des changements gouvernés au-dessus de ce socle.

## Conclusion

AXIOM propose une lecture différente de l'autonomie agentique : rendre les
agents capables d'accomplir leur rôle tout en leur refusant la souveraineté sur
la mission, les permissions et la décision finale.

Le résultat est une application et un mode opératoire concrets. Une mission est
qualifiée, planifiée, approuvée, exécutée par une Ruche d'agents directs,
contrôlée par une politique, authentifiée dans le temps et présentée à un
opérateur humain. Ce que la plateforme ne sait pas prouver, elle ne l'autorise
pas silencieusement.
