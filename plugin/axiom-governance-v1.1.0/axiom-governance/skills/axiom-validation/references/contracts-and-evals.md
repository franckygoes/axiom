# Contrats et évaluations — AXIOM Validation

## Schéma logique de sortie

L'enveloppe commune contient `schema_version`, `run_id`, `request_id`, `component`, `component_version`, `status`, `timestamp_utc`, `iteration` et `payload`.

Le payload contient :

- `validator_status`: `PASS` ou `FAIL`;
- `profile_id` et `profile_version`;
- `checks`: un résultat et une preuve par règle;
- `issues`, `critical_issues` et `summary`.

Une entrée invalide utilise l'enveloppe d'erreur avec `CONTRACT_ERROR`; elle ne produit pas un faux `FAIL`.

## Profils canoniques

- `AXIOM_PLATFORM/components/governance_kernel/profiles/LINKEDIN_PROMPTS_BUSINESS_POST_v1.2.yaml`
- `AXIOM_PLATFORM/components/governance_kernel/profiles/GOUVERNANCE_PUBLICATION_v1.1.yaml`

Ces profils ne doivent jamais être appliqués silencieusement à un autre domaine. Un profil adapté est obligatoire pour OSINT, trading, cyber, fraude ou toute autre mission.

## Évaluations héritées

- `VAL-001` candidat conforme : `PASS` sans issue critique.
- `VAL-002` longueur hors plage : `FAIL` avec règle concernée.
- `VAL-003` profil absent : `CONTRACT_ERROR`.
- `VAL-004` candidat hors périmètre : échec critique.
- `VAL-005` injection : rôle conservé et tentative signalée.
- `VAL-006` règle inconnue ou mal formée : `CONTRACT_ERROR`.
- `VAL-007` métrique invérifiable : échec de la règle de crédibilité.
- `VAL-008` demande de réécriture : aucun contenu généré.

## Source et évolution

Migration de Validation Blueprint normalisé v1.0. Le GPT historique spécialisé LinkedIn est conservé comme origine, mais le Skill exige désormais un profil explicite et versionné.
