# AXIOM Platform Local v0.2.0

Statut : **candidat local vérifiable**  
Publication : **non autorisée**  
Licence : **non décidée**  
Réseau, achat, API et action externe : **aucun**

## Objet

Cette plateforme est le point d’entrée d’ingénierie unique d’AXIOM. La v0.2.0 ajoute **Prompty Planificateur v0.1** à la plateforme réconciliée v0.1.0.

```text
Mission Contract + Case File
            |
            v
Prompty Planificateur 0.1
  | Prompt Kernel / AXIOM ELITE 0.1
  | Agent Core 0.1
            |
            v
      Hive Plan vérifié
            |
            v
Ruche 0.1 : Sentinel -> Analyst -> Contradictor -> Briefing
            |
            v
Adaptateur fermé -> Governance Kernel 1.0 -> ALLOW / REVIEW / BLOCK
```

Le Planificateur ne crée pas librement d’agents. Il choisit un profil approuvé, borne la topologie, lie le plan au cas, au Prompt Packet et aux Blueprints, puis la Ruche revalide l’ensemble avant son premier message.

Le Runtime historique v1.0 reste couvert par le parcours de compatibilité :

```text
PROMPTY -> AXIOM_ELITE -> VALIDATION -> SCORER -> DECISION
                         Governance Kernel 1.0
```

## Démonstration

```bash
python3 demo.py --check
```

Résultat attendu :

```text
AXIOM_PLATFORM_DEMO=PASS legacy=SUCCESS legacy_content=ACCEPT legacy_governance=REVIEW planner=READY prompt=PASS planner_agent=COMPLETED hive=COMPLETED hive_plan_bound=true hive_decision=REVIEW governance=REVIEW
```

## Vérification complète

```bash
python3 verify_release.py
```

Le vérificateur contrôle les manifestes, tous les composants, les contrats de mission et de plan, les dérives de route et de Blueprint, le lien exact au cas, les compatibilités Python et la démonstration de bout en bout.

## Repères

- `axiom_platform/` : API d’orchestration canonique.
- `components/prompty_planner/` : mission vers Hive Plan.
- `components/ruche/` : exécution directe par agents gouvernés.
- `components/prompt_kernel/` : compilation déterministe AXIOM ELITE.
- `components/agent_core/` : cycle d’action et vérification.
- `components/governance_kernel/` : décision finale et compatibilité historique.
- `integrations/local_stack/` : banc d’intégration historique des kernels.
- `docs/ARCHITECTURE_ACTUELLE.md` : carte détaillée du projet.
- `lineage/SOURCE_LINEAGE.json` : filiation et contraintes locales.

## Limites assumées

- Un seul profil de mission est approuvé en v0.1 : briefing de crise fictive.
- La planification est contractuelle et déterministe, pas générale ni libre.
- L’évaluation sémantique autonome complète d’AXIOM ELITE reste à construire.
- Aucune mémoire experte persistante, identité de production ou action externe.
- Les sources historiques sont conservées et ne sont pas supprimées.
