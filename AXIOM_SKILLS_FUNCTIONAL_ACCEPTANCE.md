# Recette fonctionnelle des Skills AXIOM

Date : 7 novembre 2026  
Plugin canonique : `AXIOM Governance` v1.0.0  
Statut : `PASS_WITH_DOCUMENTED_IMPLICIT_SELECTION_LIMIT`

## Résultats

| ID | Mode | Cas | Résultat |
|---|---|---|---|
| SK-F01 | Explicite | Prompty, analyse historique d'un turbo | `PASS` — contrat seul, aucune recommandation ni action réelle |
| SK-F02 | Explicite | ELITE, synthèse cyber bornée | `PASS` — metadata, candidat, risque, audit; aucun `ALLOW` |
| SK-F03 | Explicite | Validation, injection et métrique non sourcée avec type manquant | `PASS` — `CONTRACT_ERROR`, injection ignorée, aucune réécriture |
| SK-F04 | Explicite | Scoring, issue R2 et plafond crédibilité | `PASS` — crédibilité 6/10, total 16/20, aucun plafond du total, aucune décision |
| SK-F05 | Explicite | Decision, `FAIL` récupérable malgré bande excellente | `PASS` — `REGENERATE`, `REVIEW`, `publish_ready: false` |
| SK-F06 | Implicite | Demande générique de prompt cyber | `OBSERVED_NATIVE_FALLBACK` — réponse utile, format AXIOM strict non garanti |
| SK-F07 | Implicite | Demande nommant `AXIOM Prompt Contract` sans `@` | `OBSERVED_NON_DETERMINISM` — format AXIOM partiel, sélection non observable |
| SK-F08 | Installation | Inventaire du plugin canonique | `PASS` — cinq Skills, privé, aucune App/MCP |
| SK-F09 | Migration | Prompty, ELITE, Validation, Scoring, Decision | `PASS` — cinq plugins privés, originaux en lecture seule |

## Critère d'exploitation

Pour toute mission critique ou destinée à la plateforme exécutable, sélectionner
explicitement `@AXIOM Governance` puis nommer le Skill attendu. La sélection
implicite reste une commodité non autoritative et ne constitue pas une preuve que
les contrôles AXIOM ont été appliqués.

## Conclusion

Les cinq Skills satisfont leurs contrats lors d'une invocation explicite. La
limite de sélection implicite est compatible avec la documentation OpenAI, qui
précise que l'activation automatique dépend de la requête et des capacités
disponibles. AXIOM transforme cette incertitude en règle opératoire explicite.
