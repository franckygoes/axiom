# AXIOM — White Paper technique v1.1

## Des agents autonomes, mais jamais souverains

Date de référence : 7 novembre 2026

Statut : candidat privé `v1.1.0` sur branche de développement. Ce document ne
constitue ni une publication publique, ni une décision de licence, ni une
autorisation d'usage opérationnel.

## Résumé exécutif

AXIOM est une plateforme locale de missions multi-agents gouvernées. Elle ne
cherche pas à donner une liberté générale à un modèle. Elle transforme une
intention humaine en mission contractuelle, qualifie ses ambiguïtés et risques,
produit un plan borné, sélectionne des agents dans des registres fermés,
authentifie leurs échanges, impose des portes humaines et soumet le résultat à
une décision explicite : `ALLOW`, `REVIEW` ou `BLOCK`.

La thèse centrale est que capacité et autorité sont deux propriétés différentes.
Un agent peut analyser, contredire ou synthétiser sans recevoir le droit de
modifier sa mission, d'inventer une route, d'élargir ses permissions ou de
déclencher une action externe.

Le candidat v1.1 transforme cette doctrine en mode opératoire vérifiable :

- quatre dossiers locaux matérialisent des cas cyber, OSINT, marché historique
  et fraude synthétique ;
- quatorze fichiers sources sont liés par SHA-256 à ces dossiers ;
- seize scénarios métier prouvent parcours nominal, ambiguïté, contradiction et
  altération ;
- dix scénarios de résilience prouvent reprise inter-processus, récupération
  après arrêt brutal et refus fail-closed ;
- Mission Control v0.2 rend visibles dossier, empreintes, agents, messages,
  portes et preuve anti-rejeu, puis exporte un paquet JSON vérifié ;
- 406 tests passent sous Python 3.10 à 3.14, en clean-room et dans la CI privée.

Chaque affirmation structurante est reliée à un artefact, un test et une limite
dans `CLAIM_EVIDENCE_MATRIX_V1_1.md`.

## 1. Le problème traité

Les démonstrations d'agents privilégient souvent une sortie spectaculaire. Elles
répondent moins bien aux questions qui déterminent pourtant la confiance :

- quelle mission exacte a été autorisée ?
- quelles sources, hypothèses et contraintes ont été utilisées ?
- qui a choisi la topologie et les droits des agents ?
- l'exécution réussie rend-elle le résultat utilisable ?
- que devient une contradiction non résolue ?
- qu'arrive-t-il si le plan, un message ou un fichier est modifié ?
- comment reprendre après un arrêt sans rejouer silencieusement les agents ?
- où l'humain intervient-il réellement et sur quel objet précis ?

Une chaîne incapable de produire ces réponses est automatisée, mais pas
gouvernée. AXIOM traite donc la preuve, les limites, les interruptions et les
refus comme des résultats de premier ordre. `NEEDS_INPUT`, `REVIEW` et `BLOCK`
ne sont pas des anomalies à masquer.

## 2. Doctrine de conception

### 2.1 Fail-closed

Une donnée absente, une autorité ouverte, une transition invalide, une mauvaise
clé, une empreinte différente, une dérive de version ou un chemin inattendu
arrête le parcours. L'incertitude technique ne devient jamais une permission.

### 2.2 Autorité minimale

Chaque composant reçoit seulement l'autorité nécessaire à sa fonction. AXIOM
ELITE évalue, Prompty planifie, la Ruche exécute une topologie autorisée,
Governance Kernel décide et Run Journal conserve l'état authentifié. Aucun ne
peut s'attribuer silencieusement le rôle d'un autre.

### 2.3 Déterminisme vérifiable

À entrées, politiques et versions identiques, les décisions structurantes et
leurs empreintes sont reproductibles. Missions, dossiers, plans, Blueprints,
messages, artefacts et transitions sont liés à leur contexte exact.

### 2.4 Agents directs et façonnés

La Ruche n'abandonne pas la mission à un intermédiaire opaque. Les agents
spécialisés communiquent directement selon des routes enregistrées. Chaque agent
possède un Blueprint, passe par Prompt Kernel et Agent Core, et laisse un audit.

### 2.5 Humain explicite

AXIOM ne fabrique jamais un consentement. Une approbation contient un identifiant
de réviseur, un motif, une date et l'identifiant du plan exact. Après la Ruche,
une seconde action distincte est nécessaire avant la gouvernance finale.

### 2.6 Local-first

Le runtime et sa recette utilisent la bibliothèque standard Python, des corpus
locaux et une interface sur loopback. Aucun service distant n'est nécessaire à
l'exécution démontrée.

### 2.7 Affirmation bornée par la preuve

Une spécification ne prouve pas une implémentation. Une revendication AXIOM doit
indiquer ce qui est exécuté, le test qui l'observe et ce qu'elle ne permet pas de
conclure.

## 3. Architecture canonique

```text
Mission Contract + Evidence Case File
                 |
                 v
          Mission Registry
                 |
                 v
          AXIOM ELITE Agent
  omissions · contradictions · risques · questions
                 |
                 v
          Prompty Planificateur
 Prompt Kernel · profil fermé · plan lié · budgets
                 |
                 v
          Porte humaine du plan
                 |
                 v
        Ruche d'agents gouvernés
 Sentinel -> Analyst -> Contradictor -> Briefing
                 |
                 v
         Porte de gouvernance
                 |
                 v
          Governance Kernel
          ALLOW / REVIEW / BLOCK
                 |
                 v
      Run Journal 0.3 + Mission Control 0.2
 état · empreintes · interruption · reprise · export
```

Chaque frontière possède un contrat structuré. La topologie, les actions et les
transitions ne sont pas déduites d'un texte libre au moment de l'exécution.

## 4. Parcours d'une mission

1. L'opérateur fournit un `Mission Contract` et un dossier de preuves.
2. Mission Registry vérifie que le profil existe et reste fermé.
3. ELITE cherche ambiguïtés, preuves manquantes, contradictions et risques
   sous-déclarés.
4. Prompty compile les contraintes et produit un Hive Plan lié aux entrées,
   politiques, Blueprints et budgets exacts.
5. Le runtime persiste le plan puis s'interrompt devant la porte humaine.
6. Un réviseur réel approuve le plan exact et fournit un motif.
7. La Ruche exécute les quatre agents enregistrés et leurs messages directs.
8. Le runtime persiste le résultat puis s'interrompt avant la gouvernance.
9. L'opérateur déclenche séparément Governance Kernel.
10. La décision, les preuves anti-rejeu et la chronologie restent inspectables
    et exportables.

Une mission ambiguë peut s'arrêter à l'étape 3. Une altération après
planification est bloquée avant le premier message. Une contradiction peut
terminer l'exécution technique tout en imposant `REVIEW`.

## 5. Composants

### 5.1 Mission Contract et Mission Registry

Le contrat décrit objectif, profil, dossier, contraintes, critères de succès,
incertitudes, preuves attendues, risques et contexte d'exécution. Mission
Registry autorise seulement des profils versionnés. Ajouter un domaine n'est
donc pas une improvisation de prompt mais un changement de politique.

### 5.2 AXIOM ELITE

ELITE est la porte sémantique avant planification. Il expose omissions,
contradictions, hypothèses insuffisamment soutenues et risques sous-déclarés. Il
peut retourner `PASS`, `NEEDS_INPUT`, `REVIEW` ou `BLOCK`. Prompty ne reçoit une
mission que si cette frontière l'autorise.

### 5.3 Prompty Planificateur

Prompty produit un `Hive Plan`, mais ne crée pas librement des agents. Il choisit
un profil approuvé, applique Prompt Kernel, fixe les budgets et lie le plan au
dossier vérifié, à l'évaluation ELITE, aux Prompt Packets et aux Blueprints.

### 5.4 Agent Core

Agent Core impose le cycle action, vérification et audit. Une opération doit être
autorisée à la fois par le registre et par le contrat de l'agent. Une action
externe intégrée par défaut est refusée ; une action commencée doit produire une
vérification ; un résultat invalide arrête l'agent.

### 5.5 La Ruche

La topologie actuelle emploie quatre rôles :

- `SENTINEL` qualifie les signaux sans convertir l'incertain en fait ;
- `ANALYST` évalue uniquement les hypothèses déclarées ;
- `CONTRADICTOR` conserve conflits, réserves et inconnues ;
- `BRIEFING` synthétise une décision sourcée sans effacer les limites.

Les messages suivent les routes canoniques, sont authentifiés et chaînés. Une
route, un type, un payload ou un Blueprint altéré échoue fermé.

### 5.6 Governance Kernel

Le noyau sépare qualité d'exécution et autorisation du résultat :

- `ALLOW` autorise le résultat dans le profil et le contexte exacts ;
- `REVIEW` demande une décision humaine ;
- `BLOCK` interdit la poursuite selon une règle dure ou une preuve invalide.

Le runtime historique v1.0 reste exécutable par un adaptateur fermé et deux
tests de compatibilité. Les vocabulaires historiques de contenu et les décisions
de gouvernance restent volontairement distincts.

### 5.7 Run Journal v0.3

Run Journal persiste mission, dossier, plan, approbation, résultat de la Ruche et
décision finale. État, manifeste d'artefacts et événements sont authentifiés par
HMAC-SHA-256 avec une clé locale séparée.

Le journal compte les événements `PLAN_READY`, `HIVE_COMPLETED` et
`RUN_RESUMED`. La preuve finale lie les empreintes des artefacts à ces compteurs
et atteste qu'une étape terminée n'a pas été rejouée.

### 5.8 Mission Control v0.2

Mission Control rend visibles :

- le dossier, ses sources et ses contraintes ;
- les empreintes de mission, dossier, état, manifeste, journal et artefacts ;
- ELITE, le plan, les agents façonnés et les messages directs ;
- les portes, interruptions et reprises ;
- l'attestation anti-rejeu et la décision finale.

Un checkpoint actif après arrêt brutal n'est adopté qu'après confirmation de la
fin du processus d'origine et correspondance exacte du stade et de la pointe du
journal. Son adoption ne franchit pas la porte humaine suivante.

L'export JSON regroupe état, manifeste, journal et artefacts après vérification.
Il possède sa propre empreinte et ne contient ni clé ni chemin propriétaire.

Le serveur écoute exclusivement sur `127.0.0.1`, refuse les hôtes non locaux,
exige un jeton en mémoire pour les mutations, limite les corps JSON à 1 Mio,
applique une Content Security Policy et ne charge aucun actif distant.

### 5.9 Specialist Factory

Specialist Factory montre comment concevoir, valider et geler un spécialiste
sans lui accorder une autorité générale. Chaque utilisation future reste liée à
une requête autorisée et repasse par la gouvernance.

## 6. Quatre études de cas exécutables

Les dossiers v0.2 ne sont pas des simulations décrites seulement en prose.
Chaque signal dérive d'un fichier source local dont l'empreinte est vérifiée
avant la planification.

| Domaine | Sources liées | Démonstration | Limite dure |
| --- | ---: | --- | --- |
| Crise cyber synthétique | 4 | qualification de télémétrie, contradiction et briefing défensif | aucune remédiation ni cible réelle |
| OSINT sur corpus figé | 4 | comparaison de documents autorisés et conservation des divergences | aucune collecte en direct ni personne privée ciblée |
| Marché historique synthétique | 3 | lecture reproductible de données passées et réserves | aucune prévision, recommandation personnalisée ou transmission d'ordre |
| Fraude synthétique | 3 | triage de signaux fictifs et maintien des inconnues | aucune accusation, suspension ou action de compte réelle |

Pour chaque domaine :

- `NOMINAL` lie le dossier au plan, vérifie cinq messages et aboutit à `ALLOW` ;
- `AMBIGUOUS` retire l'autorité du corpus et s'arrête avec `NEEDS_INPUT` avant la
  Ruche ;
- `CONTRADICTION` conserve le conflit et aboutit à `REVIEW` ;
- `TAMPER` modifie le dossier après création du plan et bloque la Ruche avec
  zéro message.

La suite contient ainsi seize scénarios et trois décisions utiles : poursuivre
dans le périmètre, demander une décision humaine ou arrêter.

## 7. Résilience, interruption et anti-rejeu

La persistance n'est pas considérée comme validée parce qu'un même processus
peut relire un fichier. Les preuves v0.2 utilisent des processus Python
distincts.

| Scénario | Résultat attendu et observé |
| --- | --- |
| Reprise contrôlée après `PLAN_READY` | mission terminée ; plan et Ruche exécutés une fois |
| Reprise contrôlée après `HIVE_COMPLETED` | gouvernance terminée sans réexécution des agents |
| Arrêt brutal après `PLAN_READY` | checkpoint actif retrouvé et récupération auditée |
| Arrêt brutal après `HIVE_COMPLETED` | résultat de Ruche conservé, gouvernance reprise séparément |
| Mauvaise clé | `STATE_AUTH_ERROR` |
| Artefact modifié | `MANIFEST_COVERAGE_ERROR` |
| Fichier inattendu | `JOURNAL_STRUCTURE_ERROR` |
| Version de composant différente | `VERSION_DRIFT` |
| Mauvais stade ou mauvaise pointe | `RECOVERY_BINDING_ERROR` |
| Confirmation de terminaison absente | `RECOVERY_CONFIRMATION_ERROR` |

Dans les quatre parcours positifs, `PLAN_READY` et `HIVE_COMPLETED` apparaissent
exactement une fois. Les empreintes du plan et du résultat de Ruche restent
identiques avant et après reprise.

## 8. Modèle de décision

AXIOM distingue trois plans :

1. validité du contrat — mission structurée et autorité déclarée ;
2. validité de l'exécution — plans, budgets, routes et audits respectés ;
3. autorisation du résultat — usage permis par la politique dans ce contexte.

Un agent peut donc terminer avec succès tandis que Governance Kernel répond
`REVIEW`. La preuve d'un calcul correct n'est pas une permission d'agir.

## 9. Modèle de menace

### 9.1 Menaces couvertes

- altération d'un dossier, plan, Blueprint, message ou artefact persistant ;
- route, type de message, agent, action ou profil non enregistré ;
- reprise avec mauvaise clé, mauvaise version, mauvais stade ou mauvaise pointe ;
- réexécution silencieuse d'une étape déjà persistée ;
- ambiguïté ou contradiction présentée comme résolue ;
- mutation HTTP sans jeton ou tentative d'écoute non-loopback ;
- autorité externe implicite dans les profils démontrés.

### 9.2 Hypothèses de confiance

- le compte local et le code exécuté ne sont pas compromis ;
- la clé HMAC reste séparée du dossier de mission ;
- l'opérateur confirme réellement la fin du processus d'origine avant une
  récupération brutale ;
- les politiques et manifestes utilisés correspondent à la version déclarée.

### 9.3 Menaces hors périmètre

- compromission de l'OS, du compte utilisateur, du processus Python ou de la clé
  et des journaux simultanément ;
- chiffrement des journaux au repos, non-répudiation et identité forte ;
- service distant multi-utilisateur, haute disponibilité ou exécution distribuée ;
- exactitude intrinsèque d'une source fournie ;
- conformité réglementaire ou aptitude à une décision critique réelle ;
- action réelle de marché, collecte OSINT en direct, remédiation cyber,
  accusation de fraude, publication ou contact de tiers.

## 10. Vérification du candidat v1.1

La recette canonique exécute 406 tests :

| Ensemble | Tests |
| --- | ---: |
| Governance Kernel | 41 |
| Prompt Kernel | 50 |
| Agent Core | 53 |
| AXIOM ELITE | 16 |
| Mission Registry | 12 |
| Prompty Planificateur | 33 |
| Run Journal | 25 |
| Mission Control | 26 |
| Ruche | 28 |
| Intégration locale | 16 |
| Plateforme | 92 |
| Acceptation de release | 14 |
| **Total** | **406** |

La recette vérifie aussi :

- 319 fichiers couverts par le manifeste de plateforme ;
- quatorze sources, quatre dossiers et seize scénarios métier ;
- dix scénarios de résilience inter-processus ;
- la démonstration de bout en bout ;
- le parcours visuel complet de Mission Control ;
- une archive clean-room créée par `git archive` ;
- Python 3.10, 3.11, 3.12, 3.13 et 3.14 localement et dans la CI privée.

Ces preuves établissent le comportement du commit vérifié. Elles ne prouvent ni
la sécurité de la machine hôte, ni l'aptitude à une utilisation réglementée, ni
le comportement d'une modification future.

## 11. Traçabilité des affirmations

La matrice `CLAIM_EVIDENCE_MATRIX_V1_1.md` relie vingt affirmations aux artefacts
et tests qui les soutiennent. Elle impose également une limite à chaque
revendication afin d'éviter quatre confusions :

- empreinte identique ne signifie pas source vraie ;
- exécution réussie ne signifie pas autorisation générale ;
- preuve locale ne signifie pas sécurité du système entier ;
- cas emblématique ne signifie pas couverture exhaustive du domaine réel.

## 12. Ce qu'AXIOM v1.1 n'est pas

Le candidat v1.1 n'est pas :

- un système d'identité ou d'autorisation de production ;
- une plateforme SaaS ou multi-utilisateur ;
- un robot de trading ou un conseiller financier ;
- un outil de collecte OSINT en direct ;
- un produit de remédiation cyber autonome ;
- un système réel de décision antifraude ;
- une mémoire experte auto-apprenante ;
- une garantie de vérité des sources ;
- une autorisation de publier, commander, modifier un système ou contacter un
  tiers.

Ces limites définissent le produit réellement construit. Elles empêchent de
présenter une preuve locale comme une capacité opérationnelle non validée.

## 13. Mode opératoire d'extension

Ajouter un nouveau domaine exige :

1. un profil de mission fermé et versionné ;
2. des sources autorisées et un contrat de dossier ;
3. des agents, actions et routes enregistrés ;
4. des règles de décision et des portes humaines ;
5. des scénarios nominal, ambigu, contradictoire et altéré ;
6. des tests de persistance, reprise et dérive de version ;
7. une mise à jour de la matrice affirmation-preuve ;
8. des manifestes, une clean-room, une matrice Python et une revue humaine.

Cette méthode est plus lente qu'une improvisation d'agents. Elle est aussi
explicable, testable et gouvernable.

## 14. Gouvernance du projet

Le dépôt reste privé et contrôlé par son propriétaire. Aucune licence publique
n'est décidée. Le stockage privé sur GitHub n'est ni une publication ni une
autorisation de redistribution.

La v1.1 ne sera une release qu'après la porte 5 : recette finale, alignement
branche-commit-manifestes, tag annoté et CI verte. Une éventuelle ouverture
publique exigera séparément une décision de licence et une revue de sécurité.

## Conclusion

AXIOM propose une autonomie agentique sans souveraineté. La mission, les
permissions et la décision finale restent gouvernées ; les agents conservent la
capacité d'accomplir leur rôle spécialisé.

Le résultat est une application et un mode opératoire concrets : une mission est
qualifiée, planifiée, approuvée, exécutée par une Ruche d'agents directs,
interrompue à des frontières durables, reprise sans rejouer silencieusement le
travail, soumise à une politique et présentée avec ses preuves à un opérateur.

Ce qu'AXIOM ne peut pas lier, vérifier ou autoriser explicitement, il ne le
transforme pas silencieusement en permission.
