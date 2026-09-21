# AXIOM — Architecture actuelle

Date : 21 août 2026  
Plateforme : `AXIOM_PLATFORM_LOCAL_v0.2.0`  
Périmètre : local, sans publication, réseau, achat ou licence décidée

## Le repère le plus simple

Il existe désormais **un seul arbre de code courant** :

`~/dev/axiom/AXIOM_PLATFORM_LOCAL_v0.2.0/`

Le dossier `Documents` reste l’autorité pour la doctrine, les recherches historiques et les configurations privées des GPT. Le dossier `outputs` contient les preuves datées, jamais le code de travail.

## Chaîne applicative actuelle

```text
MISSION CONTRACT
objectif, contexte, contraintes, risques, inconnues, preuves attendues
        |
        v
PROMPTY PLANIFICATEUR 0.1
        |-- Prompt Kernel / AXIOM ELITE 0.1
        |     compile et qualifie le contrat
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
```

Le Hive technique transporte et vérifie ; il ne remplace pas les agents dans leur raisonnement métier. Chaque agent possède un Blueprint, passe par Prompt Kernel et Agent Core, puis envoie directement son message à l’agent autorisé suivant.

## Composants et maturité

| Composant | Version | Fonction réelle aujourd’hui | Statut |
|---|---:|---|---|
| Governance Kernel | 1.0.0 | Décision finale, règles, rapports, audit et Runtime historique | Exécutable et figé |
| Prompt Kernel / AXIOM ELITE | 0.1.0 | Compile un Prompt Contract et évalue six facteurs déclarés | Exécutable, déterministe |
| Agent Core | 0.1.0 | Exécute une action autorisée, la vérifie et journalise | Exécutable et borné |
| Local Stack | 0.1.0 | Banc d’intégration des trois kernels | Exécutable |
| Ruche | 0.1.0 | Quatre agents spécialisés et messagerie directe gouvernée | Exécutable, profil fictif |
| Prompty Planificateur | 0.1.0 | Mission structurée vers Hive Plan vérifié | Exécutable, un profil approuvé |
| Plateforme locale | 0.2.0 | Point d’entrée complet et compatibilité historique | Candidat local |

## Où se trouve quoi

```text
~/dev/axiom/
|-- AXIOM_PLATFORM_LOCAL_v0.2.0/       CODE CANONIQUE COURANT
|   |-- axiom_platform/                API de bout en bout
|   |-- components/
|   |   |-- prompty_planner/           mission -> plan
|   |   |-- ruche/                     plan -> agents -> briefing
|   |   |-- prompt_kernel/             AXIOM ELITE déterministe
|   |   |-- agent_core/                action -> vérification -> audit
|   |   `-- governance_kernel/         décision et Runtime historique
|   |-- integrations/local_stack/      banc d’intégration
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
- **AXIOM ELITE** : aujourd’hui, son noyau exécutable est Prompt Kernel ; l’agent sémantique avancé reste une évolution distincte.
- **Ruche** : le système d’agents directs, enregistrés et bornés.
- **Governance Kernel** : l’autorité de décision finale ; la Ruche ne la contourne pas.
- **Plateforme** : le mode opératoire complet qui relie ces briques.

## Ce qui n’est pas encore revendiqué

La v0.2.0 n’est ni une Ruche générale, ni un système autonome de production. Elle ne possède pas encore de catalogue étendu de missions, mémoire experte persistante, reprise durable, identité cryptographique de production, connecteurs externes ou console Mission Control. Ces éléments restent des chantiers futurs et ne sont pas simulés dans la démonstration actuelle.
