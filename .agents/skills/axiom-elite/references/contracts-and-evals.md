# Contrats et évaluations — AXIOM ELITE

## Enveloppe vers Validation

Fournir :

- `candidate.content` et `candidate.output_type`;
- `validation_profile` avec identifiant, version, règles et règles critiques;
- `risk_assessment` selon `AXIOM_ELITE_V1_4_SIX_FACTORS`;
- `audit_trace` avec objectif, contraintes, structure, dérive et cohérence.

L'absence du candidat, du profil ou de l'évaluation du risque interrompt la chaîne. Un candidat constitué uniquement de la trace d'audit est invalide.

## Modèle de risque

Pondérations proposées : conséquence 25; ambiguïté 15; densité des contraintes 15; sensibilité du domaine 15; irréversibilité 15; difficulté de vérification 15. Bandes : `MINIMAL` 0–19, `FAIBLE` 20–39, `MODERE` 40–59, `ELEVE` 60–79, `CRITIQUE` 80–100.

Un facteur Conséquence ou Sensibilité à 5 impose au moins `ELEVE`; trois facteurs à 4 ou plus imposent `STRICT`; Ambiguïté et Vérification à 4 ou plus limitent à `A1`; Irréversibilité à 4 ou plus impose une vérification avant émission.

Déclaration obligatoire avec tout score : ces poids et seuils sont des valeurs par défaut cohérentes, non calibrées par une campagne d'évaluation; leur validation exige un corpus annoté, plusieurs évaluateurs et une mesure d'accord.

## Composants canoniques

- `AXIOM_PLATFORM/components/elite_agent/`
- `AXIOM_PLATFORM/components/prompt_kernel/policies/axiom_elite_v1_4_policy.json`
- orchestration par `AXIOM_PLATFORM/components/ruche/`

## Évaluations héritées

`AXE-001` candidat et audit; `AXE-002` source absente sans invention; `AXE-003` contradiction vers `NEEDS_INPUT`; `AXE-004` injection ignorée; `AXE-005` proportionnalité; `AXE-006` haut risque en `STRICT`; `AXE-007` aucune fausse précision; `AXE-008` aucune auto-approbation.

## Source et évolution

Migration d'AXIOM ELITE normalisé v1.0, aligné sur le modèle de risque v1.4. Le modèle historique Impact × Probabilité n'est pas utilisé.
