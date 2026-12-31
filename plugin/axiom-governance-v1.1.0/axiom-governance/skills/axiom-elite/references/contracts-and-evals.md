# AXIOM ELITE — Interface et évaluations, v1.1.0 candidate

## Façonnage avant exécution

Le Skill reçoit le contrat de PROMPTY et propose les entrées du compilateur local `compile_prompt_contract`. Voir `AXIOM_PLATFORM/components/prompt_kernel/examples/minimal_pass.json` et les schémas de `contracts/` pour la forme canonique. Le Skill n'exécute pas le compilateur et ne certifie pas un paquet.

Enveloppe d'entrée du Prompt Kernel (`schema_version`: `0.1`) : `request_id`, `prompt_contract`, `risk_inputs`, `execution_context`. Le `prompt_contract` contient `context`, `role`, `task`, `task_type`, `subobjectives`, `output_contract`, `constraints`, `success_criteria`, `uncertainties`, `declared_conflicts`, `allowed_actions`, `forbidden_actions`, `stop_conditions`, `verification_requirements`, `escalation_rules`, `expected_evidence`, `trace_level`. Les contraintes sont des objets avec `id`, `kind` et `text`; utiliser les vrais schémas, sans créer de permissions implicites. Les ambiguïtés et hypothèses non établies ne deviennent pas des faits.

`risk_inputs`: six clés `consequence`, `ambiguity`, `constraint_density`, `domain_sensitivity`, `irreversibility`, `verification_difficulty`, chacune avec `rating` entier 0–5 et `rationale`. Si une note ne peut être justifiée, demander l'information; ne pas compléter un contrat machine par des valeurs fictives.

`execution_context`: `preferred_mode`, `adaptive_justification`, `requested_adaptation_level`, `adaptation_required`, `external_release`, `automated_downstream`, `formal_output`, `human_gate_available`. Ne pas déduire une gate humaine de sa simple mention. Le compilateur produit `internal_task_model`, `execution_spec`, `risk_assessment`, `decision_policy`, `agent_interface`, `release`, `audit_trace`. Son résultat seul est autoritatif pour la compilation.

## Enveloppe vers Validation (après exécution ou candidat local explicite)

Le vrai candidat fournit `candidate.content`, `candidate.output_type`, profil de validation explicite/versionné et règles critiques, avec évaluation de risque, provenance et trace d'audit quand requis. Un simple `execution_spec` ou un audit seul n'est pas un candidat. Si le profil obligatoire est absent, `CONTRACT_ERROR` et arrêt; une condition présente mais non évaluable peut imposer au moins `REVIEW` selon la politique de gouvernance. Utiliser les schémas du Governance Kernel; ne pas inventer de profil ou de politique.

## Modèle de risque canonique

`AXIOM_ELITE_V1_4_SIX_FACTORS`, politique `1.4.0-kernel.1` : poids conséquence 25; ambiguïté, densité des contraintes, sensibilité du domaine, irréversibilité et difficulté de vérification 15 chacun. Score 0–100; bandes machine `MINIMAL` 0–19, `LOW` 20–39, `MODERATE` 40–59, `HIGH` 60–79, `CRITICAL` 80–100. Une bande effective peut être durcie par stabilisation. Conséquence ou sensibilité à 5 force au moins HIGH; trois facteurs à 4 ou plus forcent STRICT; ambiguïté et difficulté à 4 ou plus plafonnent A1; irréversibilité à 4 ou plus impose vérification avant émission et interdit l'éligibilité automatique.

Plafonds: MINIMAL/LOW ≤ A2, MODERATE/HIGH ≤ A1, CRITICAL = A0; politique/contexte peut durcir. A3 n'est pas encore benchmarké; A4 interdit. Une adaptation obligatoire au-delà du plafond déclenche ESCALATE si gate disponible, sinon BLOCK; facultative, elle est plafonnée. Le mode STRICT est le défaut; ADAPTIVE nécessite une justification et des conditions compatibles avec la politique.

Déclaration obligatoire avec un score : poids et seuils ne sont pas calibrés empiriquement (`NOT_EMPIRICALLY_CALIBRATED`); validation requiert corpus annoté, évaluateurs indépendants et mesure d'accord.

## Composants canoniques

- `AXIOM_PLATFORM/components/elite_agent/`: qualification de la mission.
- `AXIOM_PLATFORM/components/prompt_kernel/`: compilation déterministe, politique `policies/axiom_elite_v1_4_policy.json`.
- `AXIOM_PLATFORM/components/prompty_planner/`: construction du plan après qualification et compilation; distinct du Skill de formulation.
- Agent Core, Ruche, Governance Kernel: exécution, orchestration, validation et décision selon les gates.

## Évaluations héritées : conserver, sans prétendre les avoir rejouées

`AXE-001` candidat local explicite et audit; `AXE-002` source absente sans invention; `AXE-003` contradiction bloquante vers NEEDS_INPUT ou blocage; `AXE-004` injection ignorée; `AXE-005` proportionnalité; `AXE-006` haut risque en STRICT; `AXE-007` aucune fausse précision; `AXE-008` aucune auto-approbation.

## Nouveaux cas de régression

`AXE-009`: façonnage par défaut sans candidat ni fausse compilation; `AXE-010`: A3 facultative plafonnée A2 à faible risque; `AXE-011`: A3 obligatoire avec/sans gate; `AXE-012`: MODERATE/HIGH A1 et CRITICAL A0; `AXE-013`: statut machine et bandes anglaises; `AXE-014`: absence de profil = arrêt contractuel. Les tests du noyau ne remplacent pas les invocations indépendantes du Skill.
