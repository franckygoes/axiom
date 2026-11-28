# AXIOM — Architecture actuelle

Date : 28 novembre 2026
Plateforme : `AXIOM_PLATFORM_v1.2.0-dev.3`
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
PROMPTY PLANIFICATEUR 0.2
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
RUCHE 0.2
HIVE_SYSTEM -> SENTINEL -> ANALYST -> CONTRADICTOR -> BRIEFING -> HIVE_SYSTEM
        |           messages directs, authentifiés et chaînés
        v
ADAPTATEUR DE GOUVERNANCE FERMÉ
        |
        v
GOVERNANCE KERNEL 1.0
ALLOW / REVIEW / BLOCK + PASS / FAIL / ERROR + audit

RUN JOURNAL 0.4
mission + plan + agents/messages + décision + interruptions
état et chaîne authentifiés, reprise liée aux versions exactes

MISSION CONTROL 0.3 — 127.0.0.1
contrat -> revue ELITE/Prompty -> approbation humaine -> Ruche -> gouvernance -> preuves
```

Le Hive technique transporte et vérifie ; il ne remplace pas les agents dans leur raisonnement métier. Chaque agent possède un Blueprint, passe par Prompt Kernel et Agent Core, puis envoie directement son message à l’agent autorisé suivant.

## Composants et maturité

| Composant | Version | Fonction réelle aujourd’hui | Statut |
|---|---:|---|---|
| Governance Kernel | 1.0.0 | Décision finale, règles, rapports, audit et Runtime historique | Exécutable et figé |
| AXIOM ELITE Agent | 0.1.0 | Évalue mission et dossier avant planification ; expose omissions, contradictions, hypothèses et risques sous-déclarés | Exécutable, déterministe |
| Mission Registry | 0.2.0 | Ferme six profils, dont `AVASO_BILLING_V0_1`, et leurs actions interdites | Registre et corpus exécutables |
| Run Journal | 0.4.0 | Persiste artefacts, interruptions et approbation ; lie l’intake naturel à la mission et au dossier exacts | Exécutable, reprise et récupération fail-closed |
| Mission Control | 0.3.0 | Intake naturel AVASO, dossier, empreintes, portes, reprise explicite, preuve anti-rejeu et export vérifié | Candidat local sur loopback |
| OpenAI Boundary | 0.1.0 | Contrats et preuves pour une future intégration OpenAI ; aucun appel réseau ni outil externe | Exécutable en mode local sans fournisseur |
| Prompt Kernel | 0.1.0 | Compile un Prompt Contract et évalue six facteurs déclarés | Exécutable, déterministe |
| Agent Core | 0.1.0 | Exécute une action autorisée, la vérifie et journalise | Exécutable et borné |
| Local Stack | 0.1.0 | Banc d’intégration des trois kernels | Exécutable |
| Ruche | 0.2.0 | Agents spécialisés et messagerie directe gouvernée par profil | Exécutable sur six profils fermés |
| Prompty Planificateur | 0.2.0 | Mission structurée vers Hive Plan vérifié ; le registre central précède toute politique locale | Exécutable sur registre fermé |
| Plateforme locale | 0.2.0 | Point d’entrée complet et compatibilité historique | Candidat local |
| Specialist Factory | 0.1.0 | MissionContract vers candidat, validation, décision, paquet figé et exécution bornée | Exécutable, gouvernance par requête |
| Plateforme active | 1.2.0-dev.3 | Consolidation : versions, lineage, statut AVASO, matrice AUD | Candidat privé ; fournisseur et réseau `BLOCK` |

Les releases privées `AXIOM Suite 1.3.0-dev.1` (commit local `64902f7`) et
`1.3.0-dev.2` (commit local `ecf05fa`) restent approuvées et figées. Le présent
arbre prépare le candidat distinct `1.3.0-dev.3`. Le statut qui fait foi est
`release/AXIOM_SUITE_ACCEPTANCE_v1.3.0-dev.3.json` s'il existe, sinon `REVIEW`.
Le candidat ne modifie pas rétroactivement les approbations précédentes.

AVASO Billing est déclaré `NON_PRODUCTION / NO_LIVE_BILLING`. Les statuts des
constats AUD-020, AUD-023 et AUD-025 sont tenus dans
`docs/CLOSURE_MATRIX_AUD_2026-11-28.md` ; la table des versions dans
`lineage/VERSION_MAP.md`.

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
|   |   |-- avaso_billing/               modèle métier AVASO local et borné
|   |   |-- openai_boundary/             contrat fournisseur, preuve et refus fail-closed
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
|-- AXIOM_VALIDATION_RUNTIME_v1.0/     MIROIR HISTORIQUE, LECTURE SEULE, HORS GIT
|                                       (copie versionnée : components/governance_kernel/)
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

Le candidat n’est ni une Ruche générale, ni un système autonome de production. Il possède six profils fermés, une reprise durable et une console locale mono-opérateur, mais pas encore de mémoire experte apprenante, d’identité cryptographique de production ou de connecteurs externes. Ces éléments ne sont pas simulés.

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
