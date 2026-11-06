# AXIOM Platform v0.5.0-dev.1

Statut : **incrément de développement privé vérifiable**

Publication publique : **non autorisée**

Stockage GitHub privé du propriétaire : **autorisé**

Licence : **non décidée**
Réseau, achat, API et action externe : **aucun**

## Objet

Cette plateforme est le point d’entrée d’ingénierie unique d’AXIOM. La branche v0.3.0 préserve le socle v0.2.0 et ajoute un premier **Specialist Factory v0.1** borné.

Le nouvel incrément exécute :

```text
MissionContract -> SpecialistCandidate -> ValidationReport
                -> GovernanceDecision -> FrozenSpecialist
```

Le `FrozenSpecialist` est gouverné et auditable. Il n'obtient aucune autorité générale : chaque exécution doit être liée à une requête et aux empreintes d'entrées autorisées par le Mission Contract, rester locale et recevoir une décision `ALLOW` du Governance Kernel.
Le résultat repasse ensuite par Governance Kernel : une exécution terminée ne signifie donc pas automatiquement que son résultat est accepté.
Quand cette seconde décision vaut `REVIEW`, la plateforme émet un
`HumanReviewRequest` vérifiable et le laisse en attente ; elle ne fabrique ni
identité de réviseur ni approbation humaine.

```text
Mission Contract + Case File
            |
            v
AXIOM ELITE Agent 0.1
  | omissions, contradictions, hypothèses
  | risques sous-déclarés, confiance, preuves
            |
            v
Prompty Planificateur 0.1
  | Prompt Kernel 0.1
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
AXIOM_PLATFORM_DEMO=PASS legacy=SUCCESS legacy_content=ACCEPT legacy_governance=REVIEW planner=READY elite=PASS prompt=PASS planner_agent=COMPLETED hive=COMPLETED hive_plan_bound=true hive_decision=REVIEW governance=REVIEW specialist=FROZEN specialist_validation=PASS specialist_governance=PASS specialist_execution=PER_REQUEST_GOVERNANCE_REQUIRED audit_chain=true bounded_execution=PASS,REVIEW,BLOCK
```

## Vérification complète

```bash
python3 verify_release.py
```

Le vérificateur contrôle les manifestes, tous les composants, les contrats de mission et de plan, les dérives de route et de Blueprint, le lien exact au cas, les compatibilités Python et la démonstration de bout en bout.

## Repères

- `axiom_platform/` : API d’orchestration canonique.
- `components/prompty_planner/` : mission vers Hive Plan.
- `components/elite_agent/` : évaluation sémantique avant planification.
- `components/mission_registry/` : profils de missions emblématiques fermés.
- `components/specialist_factory/` : mission vers spécialiste gouverné figé, puis exécution locale bornée par requête.
- `components/ruche/` : exécution directe par agents gouvernés.
- `components/prompt_kernel/` : compilation déterministe du Prompt Contract et risque déclaré.
- `components/agent_core/` : cycle d’action et vérification.
- `components/governance_kernel/` : décision finale et compatibilité historique.
- `integrations/local_stack/` : banc d’intégration historique des kernels.
- `docs/ARCHITECTURE_ACTUELLE.md` : carte détaillée du projet.
- `docs/AXIOM_V0.4.0_ELITE_SPEC.md` : contrat et portes de sortie d’AXIOM ELITE.
- `lineage/SOURCE_LINEAGE.json` : filiation et contraintes locales.

## Limites assumées

- Prompty Planificateur conserve un seul profil de mission approuvé : briefing de crise fictive.
- Specialist Factory possède un seul profil de conception : audit de cohérence documentaire synthétique.
- La planification est contractuelle et déterministe, pas générale ni libre.
- AXIOM ELITE v0.1 reste déterministe et borné ; il ne constitue pas encore une expertise générale.
- Aucune mémoire experte persistante, identité de production ou action externe.
- L'exécution reste limitée au corpus synthétique, à une opération locale enregistrée et à une autorisation de gouvernance par requête.
- Les sources historiques sont conservées et ne sont pas supprimées.
