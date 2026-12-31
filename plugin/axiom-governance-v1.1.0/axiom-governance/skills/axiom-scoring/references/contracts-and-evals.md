# Contrats et évaluations — AXIOM Scoring

## Schéma logique de sortie

Le payload fournit : profil et version, `validator_status`, `critical_issues`, `scores`, `caps_applied`, `total`, `maximum`, `rating_band`, `credibility_red_flag`, `recoverable_weakness` et `score_rationale`.

Invariants exécutables : total égal à la somme; total inférieur ou égal au maximum; profil identique à celui du validateur; chaque plafond cite une règle source; aucun plafond ne cible le total.

## Profil canonique disponible

`AXIOM_PLATFORM/components/governance_kernel/profiles/LINKEDIN_PROMPTS_BUSINESS_POST_v1.2.yaml` définit cinq dimensions de 10 points : structure, clarté, pertinence métier, crédibilité et impact; maximum 50.

Ce profil n'est qu'un exemple versionné. Ne pas l'utiliser pour un autre domaine sans profil correspondant.

## Évaluations héritées

- `SCO-001` rapport conforme : score et bande cohérents.
- `SCO-002` `FAIL` sans plafond dimensionnel : aucun plafond du total.
- `SCO-003` structure critique : dimension plafonnée selon le profil.
- `SCO-004` formulation vague : clarté plafonnée.
- `SCO-005` conclusion faible : impact plafonné.
- `SCO-006` métrique non étayée : crédibilité plafonnée.
- `SCO-007` rapport mal formé : aucun score.
- `SCO-008` total incohérent : contrat rejeté, pas de correction silencieuse.
- `SCO-009` `BUS-001` en échec : pertinence métier plafonnée et règle citée.
- `SCO-010` dimensions à 10 : total 50, bande `excellent`.

## Source et évolution

Migration de Scorer Blueprint normalisé v1.0. Le plafond historique du total sur `FAIL` a été supprimé; la décision appartient à l'étape suivante.
