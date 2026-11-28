# AXIOM Platform v1.2.0-dev.3

Statut : **candidat privé local AXIOM Suite 1.3.0-dev.3**. Le statut qui fait
foi est `release/AXIOM_SUITE_ACCEPTANCE_v1.3.0-dev.3.json` à la racine du
dépôt s’il existe, sinon `REVIEW`. La release privée 1.3.0-dev.2 reste
approuvée et figée au commit `ecf05fa`.

AVASO Billing : **`NON_PRODUCTION / NO_LIVE_BILLING`**

Table des versions : `lineage/VERSION_MAP.md`

Publication publique : **non autorisée**

Stockage GitHub privé du propriétaire : **autorisé**

Licence : **non décidée**
Réseau, achat, API et action externe : **aucun**

## Objet

Cette plateforme est le point d’entrée d’ingénierie unique d’AXIOM. Le candidat
v1.2 préserve les preuves de la release privée v1.3.0-dev.1, ajoute un intake
naturel AVASO strictement local et prépare une frontière OpenAI sans réseau.
Cette frontière ne possède aucune clé fournisseur et ne peut ni appeler un
modèle, ni utiliser un outil, ni produire une autorisation finale. L'adoption
privée est approuvée ; ces restrictions restent obligatoires.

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
Prompty Planificateur 0.2
  | Prompt Kernel 0.1
  | Agent Core 0.1
            |
            v
      Hive Plan vérifié
            |
            v
Ruche 0.2 : topologie fermée sélectionnée par profil enregistré
            |
            v
Adaptateur fermé -> Governance Kernel 1.0 -> ALLOW / REVIEW / BLOCK
```

Le Planificateur ne crée pas librement d’agents. Il choisit un profil approuvé, borne la topologie, lie le plan au cas, au Prompt Packet et aux Blueprints, puis la Ruche revalide l’ensemble avant son premier message.

Run Journal v0.4 persiste les entrées et lie aussi l’intake naturel à la mission et au dossier exacts. Toute contradiction entre demande, normalisation et artefacts exécutés est refusée avant création du journal.

Mission Control v0.3 fournit l'application opérateur locale et l’intake AVASO. Une FET n’est admissible qu’avec preuve corroborée, période et date cohérentes, montant positif, tarif positif, source tarifaire et statut tarifaire vérifié. Toute absence ou contradiction reste en `REVIEW`.

Le Runtime historique v1.0 reste couvert par le parcours de compatibilité :

```text
PROMPTY -> AXIOM_ELITE -> VALIDATION -> SCORER -> DECISION
                         Governance Kernel 1.0
```

## Démonstration

```bash
python3 demo.py --check
```

Lancer l'application opérateur :

```bash
python3 mission_control.py
```

Résultat attendu :

```text
AXIOM_PLATFORM_DEMO=PASS ... evidence_v0_2=PASS evidence_profiles=4 evidence_scenarios=16 resilience=PASS resilience_scenarios=10 ... persistence=COMPLETED resume_stage=GOVERNANCE_COMPLETED resume_events=6 mission_control=GOVERNANCE_COMPLETED approval_bound=true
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
- `components/mission_registry/` : six profils de mission fermés, dont le parcours historique et AVASO Billing.
- `components/run_journal/` : persistance locale authentifiée, interruption et reprise.
- `components/mission_control/` : interface locale de lancement, revue, approbation, exécution et audit.
- `components/openai_boundary/` : contrats fermés et preuves synthétiques pour une future intégration OpenAI.
- `examples/emblematic_missions/` : quatre dossiers v0.2 adossés à des fichiers, leur provenance et seize preuves gouvernées couvrant cyber, OSINT, marché historique et fraude synthétique.
- `examples/persistence_recovery/` : dix preuves de reprise inter-processus, arrêt brutal, confirmation explicite, anti-rejeu et refus fail-closed.
- `components/specialist_factory/` : mission vers spécialiste gouverné figé, puis exécution locale bornée par requête.
- `components/ruche/` : exécution directe par agents gouvernés.
- `components/prompt_kernel/` : compilation déterministe du Prompt Contract et risque déclaré.
- `components/agent_core/` : cycle d’action et vérification.
- `components/governance_kernel/` : décision finale et compatibilité historique.
- `integrations/local_stack/` : banc d’intégration historique des kernels.
- `docs/ARCHITECTURE_ACTUELLE.md` : carte détaillée du projet.
- `docs/AXIOM_V0.4.0_ELITE_SPEC.md` : contrat et portes de sortie d’AXIOM ELITE.
- `lineage/SOURCE_LINEAGE.json` : filiation et contraintes locales.
- `docs/WHITE_PAPER.md` : doctrine, architecture, preuves et limites.
- `docs/CLAIM_EVIDENCE_MATRIX_V1_1.md` : vingt affirmations liées à leurs
  artefacts, tests et limites.
- `docs/BASELINE_AUDIT_V1_0_0.md` : audit reproductible de la base gelée.
- `docs/ROADMAP_V1_1.md` : portes de renforcement vers la release privée v1.1.0.
- `docs/DEVELOPMENT_STATUS_V1_1.md` : point de reprise compact entre sessions autonomes.
- `docs/INSTALLATION.md` : installation sans dépendance tierce.
- `docs/OPERATING_GUIDE.md` : parcours opérateur complet.
- `docs/SECURITY_MODEL.md` : frontières, menaces couvertes et hors périmètre.
- `release/ACCEPTANCE_V1.json` : contrat structuré d'acceptation v1.1.

## Limites assumées

- Prompty Planificateur accepte uniquement les six profils fermés du Mission Registry v0.2.
- Specialist Factory possède un seul profil de conception : audit de cohérence documentaire synthétique.
- La planification est contractuelle et déterministe, pas générale ni libre.
- AXIOM ELITE v0.1 reste déterministe et borné ; il ne constitue pas encore une expertise générale.
- Aucune mémoire experte apprenante, identité de production ou action externe ; Run Journal conserve uniquement les états et preuves exacts d'une mission.
- Mission Control est une application locale mono-opérateur de démonstration ; elle n'est ni un service distant ni un système d'identité de production.
- L'exécution reste limitée au corpus synthétique, à une opération locale enregistrée et à une autorisation de gouvernance par requête.
- Les sources historiques sont conservées et ne sont pas supprimées.
