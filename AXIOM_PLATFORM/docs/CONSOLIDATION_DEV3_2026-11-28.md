# AXIOM — consolidation 1.3.0-dev.3

Date : 28 novembre 2026
Suite : `1.3.0-dev.3` ; plateforme : `1.2.0-dev.3`
Base privée figée : `1.3.0-dev.2`, commit local `ecf05fa`

Le statut qui fait foi est `release/AXIOM_SUITE_ACCEPTANCE_v1.3.0-dev.3.json`
s'il existe, sinon `REVIEW`.

## Objet

Ce candidat consolide les écarts relevés par l'audit du 28 novembre 2026. Il
n'étend aucune autorité : fournisseur OpenAI, réseau, MCP, outils,
arrière-plan, publication, facturation réelle et actions externes restent
`BLOCK`.

- versions de la suite et de la plateforme alignées ;
- `lineage/SOURCE_LINEAGE.json` passé de `1.1.0` à `1.2.0-dev.3`, avec les
  versions courantes des composants non hachés ;
- table `lineage/VERSION_MAP.md` ;
- statut AVASO déclaré et testé ;
- matrice `docs/CLOSURE_MATRIX_AUD_2026-11-28.md` ;
- job CI dev.2 figé sur son commit ;
- registre OpenAI rattaché au candidat dev.3, sans nouvelle consultation
  externe.

## Décisions d'autorité

- Le dépôt Git est l'autorité courante pour le code, le runtime, la sécurité et
  les releases. `Documents/` conserve l'autorité doctrinale historique.
- Le démonstrateur Meta est un projet séparé, non normatif, qui a fait des
  appels réels sur des données fictives. Il n'est pas gouverné par ce dépôt.
- AVASO Billing reste dans la plateforme et est déclaré
  `NON_PRODUCTION / NO_LIVE_BILLING`.
- `axiom-showcase` est hors de cette phase et n'est pas modifié.
- Les empreintes sont calculées en SHA256.

## Validité des vérificateurs dev.2

`verify_candidate.py`, `verify_private_release.py`,
`build_candidate_manifest.py` et `MANIFEST_CANDIDATE_SHA256.txt` ne sont pas
modifiés. Ils décrivent la release dev.2 et restent valides seulement au commit
`ecf05fa`. Au HEAD dev.3, ils échouent volontairement ; la CI les exécute sur
leur commit figé.

## Cycle

1. Commit candidat local, statut `REVIEW`.
2. Vérification du commit candidat sous Python 3.10 à 3.14, tests négatifs,
   clean-room et releases historiques.
3. Présentation des preuves à l'Apiculteur.
4. Approbation humaine explicite, phrase exacte :
   ``Approuvé pour: `AXIOM 1.3.0-dev.3` ``
5. Commit d'approbation : acceptation, logs de preuve et pas CI final. Il ne
   modifie aucun fichier de `AXIOM_PLATFORM/` ni du manifeste candidat dev.3.
6. Push éventuel seulement après une autorisation séparée.
