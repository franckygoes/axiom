# Contrats et évaluations — AXIOM Decision

## Schéma logique de sortie

Le payload fournit `content_decision`, `governance_decision`, `governance_rules_triggered`, `reason`, `regeneration_feedback`, `publish_ready`, `policy_id`, `policy_version`, `governance_policy_id` et `governance_policy_version`.

Une erreur de contrat fournit l'enveloppe d'erreur et aucune de ces décisions.

## Politiques canoniques

- contenu : `AXIOM_PLATFORM/components/governance_kernel/data/linkedin_business_post_policy_v1.2.json`
- gouvernance : `AXIOM_PLATFORM/components/governance_kernel/profiles/GOUVERNANCE_PUBLICATION_v1.1.yaml`
- exécution : `AXIOM_PLATFORM/components/governance_kernel/`

Ces politiques sont versionnées et spécialisées. Une autre mission exige ses propres politiques; aucune règle ne doit être improvisée par le Skill.

## Non-régressions critiques

- `FAIL` interdit `ACCEPT`, même avec un score élevé.
- Toute issue critique impose `REJECT`, puis `BLOCK`.
- Le total doit être la somme exacte des dimensions.
- Une politique de gouvernance absente produit `CONTRACT_ERROR`.
- Une condition fournie mais non évaluable porte la gouvernance à au moins `REVIEW`.
- Une mention de tiers peut maintenir `ACCEPT` tout en imposant `REVIEW`.
- L'itération 4 avec un maximum de 3 arrête la chaîne et rend la main à l'humain.
- `publish_ready` ne vaut vrai que pour une décision autoritative `ALLOW`.

## Évaluations héritées

`DEC-001` acceptation de contenu mais revue de publication; `DEC-002` échec non critique vers régénération; `DEC-003` faiblesse récupérable; `DEC-004` score de rejet; `DEC-005` issue critique; `DEC-006` profils divergents; `DEC-007` somme incohérente; `DEC-008` plus de trois feedbacks; `DEC-009` politique absente; `DEC-010` condition non évaluable.

## Source et évolution

Migration de Decision Engine Blueprint normalisé v1.0. La décision de contenu et la gouvernance sont désormais deux questions séparées; l'ancien `ACCEPT = publish_ready` n'est plus valide.
