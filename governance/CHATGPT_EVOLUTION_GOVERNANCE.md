# AXIOM — Gouvernance des évolutions ChatGPT et OpenAI Platform

Date de référence : 25 novembre 2026

Statut : politique adoptée dans la release privée AXIOM Suite 1.3.0-dev.2,
reconduite sans changement d'autorité pour le candidat 1.3.0-dev.3

## Objectif

AXIOM doit pouvoir évoluer quand ChatGPT ou OpenAI Platform ajoutent des modèles, des agents
persistants, des apps connectées, des outils, des interfaces ou de nouvelles
formes d’action. Une nouveauté de ChatGPT devient une entrée d’évaluation pour
AXIOM ; elle ne devient jamais automatiquement une nouvelle capacité de la
Ruche.

Cette règle maintient la doctrine de l’Apiculteur : Franck conserve l’autorité
humaine finale, les abeilles restent spécialisées et bornées, et toute
évolution de la Ruche doit être justifiée, testable et réversible.

## Invariant directeur

> Une capacité disponible dans ChatGPT n’est pas une autorité accordée à
> AXIOM.

ChatGPT, ses modèles, les apps connectées, les agents persistants, le navigateur
et les surfaces interactives sont des environnements externes ou des sources
de candidats. Le contrat AXIOM, le registre de capacités et les politiques
versionnées déterminent ce qu’une mission peut faire. L’approbation fournie par
l’interface ChatGPT ou par un fournisseur tiers ne remplace pas la porte AXIOM
et l’autorité de l’Apiculteur.

## Processus d’évolution

Chaque nouveauté suit les états ci-dessous. Un changement ne passe jamais
directement de la détection à l’adoption.

1. **OBSERVED** — consigner la nouveauté, sa date et une source officielle.
2. **ASSESSED** — préciser les plans, régions, espaces de travail, modèles,
   surfaces et permissions concernés ; évaluer l’impact sur AXIOM.
3. **PROPOSED** — décrire l’adaptation, les limites et les critères
   d’acceptation. À cette étape, aucune autorité n’est élargie.
4. **VALIDATED** — vérifier le comportement dans les configurations réellement
   accessibles, avec des cas nominaux, ambigus, contradictoires et interdits.
5. **ADOPTED** — l’Apiculteur accepte la nouvelle configuration et sa version.
6. **DEFERRED / REJECTED / RETIRED** — garder la raison, les preuves et la
   date ; les missions dépendantes restent bloquées ou suivent leur voie
   précédente explicitement validée.

Si la disponibilité réelle n’est pas vérifiée, la nouveauté reste
`OFFICIAL_UNVERIFIED_FOR_ACCOUNT`. Une annonce générale ne prouve pas que la
fonction est activée pour le compte, le plan, le pays, l’appareil ou l’espace de
travail de Franck.

## Fiche d’évolution obligatoire

Pour chaque changement suivi, le registre conserve :

- identifiant stable, nom, catégorie et date de l’annonce officielle ;
- URL primaire et date de dernière vérification ;
- disponibilité annoncée et disponibilité observée séparément ;
- modèles, plans, régions, clients et réglages concernés, avec les inconnues ;
- classes de capacités affectées : données, lecture, écriture, autonomie,
  persistance, réseau, paiement, interface ou génération de livrable ;
- composants AXIOM concernés et analyse d’impact ;
- traitement par défaut (`BLOCK`, `REVIEW`, ou usage borné déjà accepté) ;
- preuve de validation et décision signée/attribuée à l’Apiculteur avant
  adoption ;
- version AXIOM qui a adopté le changement, ou raison de report/refus.

## Règles par classe d’impact

| Classe | Exemples | Traitement par défaut |
| --- | --- | --- |
| Présentation | UI interactive, tableaux, visualisations, réponses progressives | Afficher comme candidat ; normaliser et vérifier avant de transmettre à un composant AXIOM. |
| Raisonnement et modèle | nouveau modèle, raisonnement visuel, travail multi-agent | Ne pas présumer d’équivalence ; enregistrer le modèle et la surface utilisés, puis effectuer une validation indépendante. |
| Lecture de données | app connectée, recherche synchronisée, mémoire, fichiers | Appliquer le périmètre du Mission Contract ; conserver source, compte connecté et provenance. |
| Écriture ou tâche en arrière-plan | modification via app, déclencheur d’événement, agent persistant | `REVIEW` jusqu’à profil, contrat, portée temporelle, arrêt et preuve approuvés. Aucun déclenchement implicite. |
| Action externe | réservation, publication, formulaire, paiement ou ordre | `BLOCK` par défaut. Une interface ou confirmation ChatGPT ne vaut pas autorisation AXIOM. |
| Capacité inconnue ou modifiée | disponibilité fluctuante, nouvelle permission, changement de comportement | `REVIEW` ; interrompre le parcours dépendant jusqu’à requalification. |

## Protections nécessaires

### Agents persistants et tâches déclenchées

Un agent qui poursuit son travail entre les conversations ou réagit à un
événement ne constitue pas une mission AXIOM autorisée. Toute automatisation
éventuelle exige un Mission Contract limité par objectif, données, compte,
durée, fréquence, dépenses, actions permises, condition d’arrêt et opérateur
responsable. L’arrêt doit être disponible et auditable. En l’absence de ces
champs, AXIOM suspend la demande avant l’exécution.

### Apps et permissions

Une connexion à une app, le fait qu’elle soit activée, ou un niveau de
permission ChatGPT ne modifie pas le Mission Contract ni le registre AXIOM.
Les capacités de lecture et d’écriture sont évaluées séparément. Les comptes,
espaces de travail et permissions réellement utilisés sont consignés avec la
mission ; un contenu récupéré par app reste une donnée à vérifier, jamais une
instruction de gouvernance.

### Paiement et opérations financières

Un achat effectué par Wallet, une réservation payante ou tout ordre financier
reste interdit par défaut dans AXIOM. Une validation biométrique ou une
confirmation dans ChatGPT est une porte du produit, pas une décision AXIOM.
Une mission de trading ou de paiement doit conserver ses limites séparées ;
aucune capacité de compte démo, d’analyse ou de lecture de marché ne permet un
ordre réel.

### Sorties interactives et réponses partielles

Une visualisation, une carte ou une interface générée est une présentation du
candidat. Les résultats partiels émis pendant qu’un modèle réfléchit ou appelle
des outils ne peuvent pas être consommés comme résultats définitifs. Les
composants en aval acceptent uniquement un artefact complet, conforme au
contrat de sortie AXIOM et lié à la trace de mission.

### Modèles et agents en parallèle

Un modèle plus performant ou plusieurs agents exécutant des sous-tâches en
parallèle ne changent pas les rôles autorisés. Les sorties restent des
candidats ; l’attribution des tâches, l’agrégation, les preuves et la décision
finale restent bornées par AXIOM. Toute nouvelle famille de modèle reçoit une
validation versionnée avant d’être utilisée dans un parcours critique.

## Évolutions officielles prises en compte dans cette première évaluation

Le registre `chatgpt_capability_registry.json` donne les fiches initiales et
leurs sources officielles. Cette sélection ne prétend pas inventorier toutes
les fonctions de ChatGPT ; elle cible les changements qui affectent
l’autonomie, les données, les actions, la persistance ou l’autorité.

1. Les agents « dots » peuvent poursuivre un objectif, utiliser des apps
   connectées et progresser entre les conversations ; ils exigent donc une
   politique AXIOM sur la persistance et les déclencheurs.
2. Les apps connectées peuvent fournir des données, des interfaces
   interactives ou des actions telles que créer ou mettre à jour des données.
   Les permissions varient ; une app, un compte et une portée doivent être
   évalués pour chaque mission.
3. Les tâches déclenchées par des changements dans Gmail, Slack ou GitHub
   apportent des événements asynchrones. Elles doivent être traitées comme des
   demandes d’entrée à qualifier, pas comme des autorisations d’exécution.
4. Wallet introduit une capacité de paiement dans ChatGPT. AXIOM la classe
   `BLOCK` par défaut, indépendamment de la porte biométrique du produit.
5. GPT-6.1 Terra apporte notamment du raisonnement visuel et de l’usage
   ordinateur dans Work et Codex ; une nouvelle surface d’observation ne
   constitue pas une preuve suffisante ni une capacité d’action AXIOM.
6. GPT-6 peut produire des interfaces interactives et livrer progressivement
   une réponse pendant l’usage d’outils. AXIOM exige toujours un artefact
   terminé et vérifié avant décision ou transmission.
7. GPT-6 Pro peut utiliser plusieurs agents en parallèle. La parallélisation
   externe ne crée ni de nouveaux rôles enregistrés ni de nouvelles autorités
   dans la Ruche.

## Mise à jour OpenAI Platform du 25 novembre 2026

Le registre `openai_platform_capability_registry.json` sépare désormais les
capacités développeur des fonctions ChatGPT. Il enregistre GPT-6.2, Responses
API, Agents API, Agents SDK, Skills, MCP, Decisions API et les dépréciations
imminentes. Cette observation ne vaut pas adoption.

Le composant `AXIOM_PLATFORM/components/openai_boundary/` matérialise seulement
la frontière locale : contrat exact, modèle et surface enregistrés, empreintes
du prompt, du schéma et de la mission, preuve de sortie, usage et absence
d'outil. Sa version 0.1 n'effectue aucun appel fournisseur et accepte uniquement
des observations synthétiques. Elle ne peut produire ni `ALLOW`, ni action
externe, ni approbation humaine.

La Ruche, Run Journal et Governance Kernel restent les autorités AXIOM. Une
session Agents API, une conversation Responses, une trace OpenAI ou une réponse
Decisions constitue une source de candidat ; aucune ne remplace la décision
AXIOM. Toute future activation réseau exige une version distincte, une clé de
service bornée, une politique de rétention, des budgets, des tests d'injection,
une validation de compte et une décision explicite de l'Apiculteur.

## Conditions d’intégration dans une future release

- examiner les sources officielles et enregistrer les limites d’accès ;
- montrer un scénario normal, un changement de permission, une capacité
  inconnue et une action externe refusée ;
- prouver qu’une sortie partielle, un agent persistant ou un événement ne
  franchit aucune porte sans le contrat requis ;
- lier chaque décision d’adoption à une version, une empreinte du registre et
  une approbation de l’Apiculteur ;
- documenter les compatibilités par surface (Chat, Work, Codex, mobile) et
  compte/plan réellement validés ;
- préserver les versions gelées ; intégrer la nouvelle politique dans une
  branche de développement et une version AXIOM distinctes.

## Références officielles

- [ChatGPT release notes](https://help.openai.com/en/articles/6825453-chatgpt-release-notes)
- [Connected apps in ChatGPT](https://help.openai.com/en/articles/11487775-connected-apps-in-chatgpt)
- [OpenAI product release notes](https://openai.com/products/release-notes/?category=chatgpt)
- [OpenAI API changelog](https://developers.openai.com/api/docs/changelog)
- [Agents: runtime choices](https://developers.openai.com/api/docs/guides/agents)
- [Agents API](https://developers.openai.com/api/docs/guides/agents-api/overview)
- [Agent Skills](https://developers.openai.com/api/docs/guides/tools-skills)
- [MCP servers](https://developers.openai.com/api/docs/guides/tools-connectors-mcp)
- [Decisions API](https://developers.openai.com/api/docs/guides/decisions)
- [OpenAI deprecations](https://developers.openai.com/api/docs/deprecations)

