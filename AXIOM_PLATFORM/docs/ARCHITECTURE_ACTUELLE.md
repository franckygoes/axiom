# AXIOM — Architecture actuelle

Date : 6 novembre 2026
Plateforme : `AXIOM_PLATFORM_v1.1.0`
Périmètre : local, sans publication, réseau, achat ou licence décidée

## Le repère le plus simple

Il existe désormais **un seul arbre de code courant** :

`~/dev/axiom/AXIOM_PLATFORM/`

Le dossier `Documents` reste l’autorité pour la doctrine, les recherches historiques et les configurations privées des GPT. Le dossier `outputs` contient les preuves datées, jamais le code de travail.

## Chaîne applicative actuelle

```text
MISSION CONTRACT
objectif, contexte, contraintes, risques, inconnues, preuves attendues
        |
        v
AXIOM ELITE AGENT 0.1
        |-- détecte omissions, contradictions et hypothèses
        |-- confronte risques déclarés et signaux observés
        |-- produit questions, confiance et preuves liées
        |
        v
PROMPTY PLANIFICATEUR 0.1
        |-- Prompt Kernel 0.1
        |     compile le contrat et qualifie le risque déclaré
        |-- Agent Core 0.1
              produit et vérifie BUILD_HIVE_PLAN
        |
        v
HIVE PLAN
cas exact + plan_id + routes + budget + Blueprints + arrêts + autorisation
        |
        v
RUCHE 0.1
HIVE_SYSTEM -> SENTINEL -> ANALYST -> CONTRADICTOR -> BRIEFING -> HIVE_SYSTEM
        |           messages directs, authentifiés et chaînés
        v
ADAPTATEUR DE GOUVERNANCE FERMÉ
        |
        v
GOVERNANCE KERNEL 1.0
ALLOW / REVIEW / BLOCK + PASS / FAIL / ERROR + audit

RUN JOURNAL 0.3
mission + plan + agents/messages + décision + interruptions
état et chaîne authentifiés, reprise liée aux versions exactes

MISSION CONTROL 0.2 — 127.0.0.1
contrat -> revue ELITE/Prompty -> approbation humaine -> Ruche -> gouvernance -> preuves
```

Le Hive technique transporte et vérifie ; il ne remplace pas les agents dans leur raisonnement métier. Chaque agent possède un Blueprint, passe par Prompt Kernel et Agent Core, puis envoie directement son message à l’agent autorisé suivant.

## Composants et maturité

| Composant | Version | Fonction réelle aujourd’hui | Statut |
|---|---:|---|---|
| Governance Kernel | 1.0.0 | Décision finale, règles, rapports, audit et Runtime historique | Exécutable et figé |
| AXIOM ELITE Agent | 0.1.0 | Évalue mission et dossier avant planification ; expose omissions, contradictions, hypothèses et risques sous-déclarés | Exécutable, déterministe |
| Mission Registry | 0.1.0 | Ferme les profils cyber, OSINT autorisé, marché historique et fraude synthétique | Registre et corpus exécutables |
| Run Journal | 0.3.0 | Persiste artefacts, interruptions, approbation, compteurs anti-rejeu et récupération liée au dernier événement | Exécutable, reprise et récupération fail-closed |
| Mission Control | 0.2.0 | Dossier, empreintes, portes, agents/messages, reprise explicite, preuve anti-rejeu et export vérifié | Exécutable sur loopback |
| Prompt Kernel | 0.1.0 | Compile un Prompt Contract et évalue six facteurs déclarés | Exécutable, déterministe |
| Agent Core | 0.1.0 | Exécute une action autorisée, la vérifie et journalise | Exécutable et borné |
| Local Stack | 0.1.0 | Banc d’intégration des trois kernels | Exécutable |
| Ruche | 0.1.0 | Quatre agents spécialisés et messagerie directe gouvernée | Exécutable sur cinq profils fermés |
| Prompty Planificateur | 0.1.0 | Mission structurée vers Hive Plan vérifié | Exécutable sur registre fermé |
| Plateforme locale | 0.2.0 | Point d’entrée complet et compatibilité historique | Candidat local |
| Specialist Factory | 0.1.0 | MissionContract vers candidat, validation, décision, paquet figé et exécution bornée | Exécutable, gouvernance par requête |
| Plateforme active | 1.1.0 | Socle v1.0 + corpus v0.2, résilience, Mission Control v0.2 et matrice affirmation-preuve | Release privée gelée |

## Où se trouve quoi

```text
~/dev/axiom/
|-- AXIOM_PLATFORM/                    CODE CANONIQUE COURANT
|   |-- axiom_platform/                API de bout en bout
|   |-- components/
|   |   |-- prompty_planner/           mission -> plan
|   |   |-- elite_agent/               mission + cas -> évaluation sémantique
|   |   |-- mission_registry/           profils autorisés et frontières de domaine
|   |   |-- run_journal/                état durable, audit, interruption et reprise
|   |   |-- mission_control/             application opérateur locale
|   |   |-- ruche/                     plan -> agents -> briefing
|   |   |-- prompt_kernel/             compilation et risque déclaré
|   |   |-- agent_core/                action -> vérification -> audit
|   |   |-- governance_kernel/         décision et Runtime historique
|   |   `-- specialist_factory/        conception, gel et exécution locale bornée
|   |-- integrations/local_stack/      banc d’intégration
|   |-- examples/emblematic_missions/  4 corpus, 16 scénarios et preuves manifestées
|   |-- docs/                           architecture et autorité
|   |-- lineage/                        filiation des sources
|   `-- tests/                          recettes plateforme
|-- AXIOM_PLATFORM_LOCAL_v0.1.0/       VERSION PRÉCÉDENTE FIGÉE
|-- AXIOM_VALIDATION_RUNTIME_v1.0/     MIROIR HISTORIQUE, LECTURE SEULE
`-- AXIOM_VALIDATION_RUNTIME_v0.7.../   PROTOTYPE HISTORIQUE

Documents/03_IA_ET_RECHERCHE/
|-- AXIOM/                              DOCTRINE, RUCHE ET WHITE PAPER HISTORIQUES
`-- Mes_GPTs/01_AXIOM/                  CONFIGURATIONS PRIVÉES DES GPT

Documents/Codex/2026-08-19/sa/
|-- work/                               ATELIER DATÉ, NON CANONIQUE APRÈS GEL
`-- outputs/                            RAPPORTS, ZIP ET MANIFESTES DE PREUVE
```

## Deux parcours conservés

Le parcours actuel traite une mission réelle de la plateforme : `Mission Contract → Prompty → Hive Plan → Ruche → Governance`.

Le parcours de compatibilité rejoue les enveloppes historiques : `PROMPTY → AXIOM_ELITE → VALIDATION_BLUEPRINT → SCORER_BLUEPRINT → DECISION_ENGINE_BLUEPRINT`. Il prouve que le Runtime v1.0 n’a pas été perdu et qu’il vit dans Governance Kernel.

## Ce que les noms signifient désormais

- **Prompty** : le planificateur gouverné, pas un simple intermédiaire de texte.
- **AXIOM ELITE** : porte sémantique distincte qui confronte le contrat au dossier avant que Prompty ne planifie.
- **Ruche** : le système d’agents directs, enregistrés et bornés.
- **Governance Kernel** : l’autorité de décision finale ; la Ruche ne la contourne pas.
- **Plateforme** : le mode opératoire complet qui relie ces briques.

## Ce qui n’est pas encore revendiqué

La v0.7 n’est ni une Ruche générale, ni un système autonome de production. Elle possède quatre missions fermées, une reprise durable et une console locale mono-opérateur, mais pas encore de mémoire experte apprenante, identité cryptographique de production ou connecteurs externes. Ces éléments ne sont pas simulés.

## Premier incrément v0.3.0

`DOCUMENT_COHERENCE_AUDIT_V0_1` est le premier profil de spécialiste enregistré. Une Ruche de conception spécialisée à quatre agents transforme le Mission Contract en candidat, avec routes fixes, messages authentifiés et audits Agent Core. La fabrique valide ensuite le candidat, soumet le rapport au Governance Kernel 1.0, puis fige le paquet uniquement sur `PASS`.

L'exécution bornée est limitée à `ANALYZE_SYNTHETIC_DOCUMENT_COHERENCE`. Chaque requête lie le spécialiste figé, le corpus, le cas et leurs digests ; les digests du corpus et du registre attendu doivent aussi correspondre aux entrées autorisées gelées depuis le Mission Contract. Governance Kernel doit répondre `ALLOW` avant l'analyse. Le runtime produit ensuite un `ExecutionResult`, un `EvidenceBundle` et une chaîne d'audit. Les cas contrôlés démontrent `PASS`, `REVIEW` et `BLOCK` sans réseau ni action externe.

Un second contrôle Governance Kernel détermine la disposition du résultat. `PASS`
est accepté, `REVIEW` reste suspendu à une revue humaine et `BLOCK` est rejeté.
Le statut technique `COMPLETED` ne vaut donc jamais, à lui seul, acceptation opérationnelle.
Pour `REVIEW`, un `HumanReviewRequest` à schéma fermé conserve les liaisons vers
la requête, le résultat provisoire, les preuves et la décision de gouvernance.
Son état demeure `PENDING_HUMAN_REVIEW` jusqu'à une future décision humaine
explicitement fournie ; aucune résolution automatique n'existe dans ce jalon.
