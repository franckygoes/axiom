# AXIOM Platform v1.2.0-dev.1 — statut dans la release privée

Date de référence : 24 novembre 2026

Statut initial décidé par l’Apiculteur le 24 novembre 2026 :

- `GO` pour les usages strictement locaux ;
- `REVIEW` pour l’adoption comme release privée ;
- `BLOCK` pour publication, facturation réelle ou action externe.

Décision ultérieure : **AXIOM Suite 1.3.0-dev.1 est approuvée comme release
privée locale**. Cette approbation fait passer l’adoption privée de `REVIEW` à
`GO`, sans modifier les trois interdictions suivantes : publication,
facturation réelle et action externe restent `BLOCK`.

Ce candidat corrige les constats bloquants de l’audit local J0 :

- `AVASO_BILLING_V0_1` appartient au Mission Registry v0.2 fermé ;
- une politique Prompty locale ne peut plus autoriser seule un profil absent du registre ;
- une FET ne peut produire `PASS` qu’avec preuve corroborée et tarification vérifiée ;
- l’adaptateur de gouvernance AVASO refuse un `PASS` sans rapport de preuve exact ;
- Run Journal lie l’intake, sa normalisation, la mission et le dossier exécutés ;
- les clés de messages AVASO sont générées à l’exécution et ne sont plus codées en dur ;
- AVASO possède une recette et un manifeste propres ;
- la recette plateforme découvre AVASO et calcule le nombre réel de tests.

La release privée v1.1 et AXIOM Suite v1.2.0 restent des références historiques.
L’artefact d’acceptation racine constitue l’autorité sur le statut de la release
AXIOM Suite 1.3.0-dev.1.

Recette locale non destructive :

```bash
python3 build_candidate_manifest.py
PYTHONDONTWRITEBYTECODE=1 python3 verify_candidate.py
PYTHONDONTWRITEBYTECODE=1 python3 verify_private_release.py
```

La recette historique `verify_release.py` à la racine reste celle de la suite
gelée v1.2.0 ; elle n’est pas réécrite pour approuver implicitement ce candidat.

Le rapport d’audit et les limites résiduelles sont consignés dans
`docs/AUDIT_LOCAL_J0_2026-11-24.md`.

La décision humaine bornée est enregistrée dans
`release/CANDIDATE_DECISION_J0_2026-11-24.json`.

L’acceptation privée qui lui succède est enregistrée à la racine dans
`release/AXIOM_SUITE_ACCEPTANCE_v1.3.0-dev.1.json`.
