# Notes de version — AXIOM Governance Kernel 1.0.0

Date : 2026-08-19  
Statut : stable local vérifié, non publié

## Livré

- runtime Python déterministe sans dépendance tierce ;
- décisions génériques `ALLOW`, `REVIEW`, `BLOCK` ;
- enforcement de la chaîne AXIOM enregistrée ;
- séparation des décisions de contenu et de gouvernance ;
- cinq scénarios de démonstration unifiés ;
- 28 tests du runtime et 13 tests de release ;
- vérification autonome par manifeste et provenance de politique ;
- compatibilité vérifiée de Python 3.9 à 3.14 ;
- documentation d'installation, de gouvernance et de frontières produit.

## Reclassification

Le paquet précédemment préparé sous le nom de travail « AXIOM Public MVP 1.0.0-rc1 » est reclassé comme **AXIOM Governance Kernel 1.0.0**. Son périmètre technique reste le même. Cette reclassification empêche de confondre le moteur déterministe avec la future application AXIOM fondée sur la Ruche.

## Non livré

- Prompt Kernel, Agent Core, appels LLM, transport inter-agent ou orchestration de la Ruche ;
- API, Actions, authentification ou interface web ;
- publication automatique ;
- White Paper AXIOM ;
- licence publique définitive.

## Condition de publication

Le propriétaire doit choisir une licence et autoriser explicitement la diffusion. Le statut de release candidate ne constitue pas cette autorisation.
