# AXIOM — Roadmap to v1.0

Date de référence : 6 novembre 2026

Branche de référence : `main`

## Définition de « terminé »

AXIOM v1.0 sera considéré comme terminé lorsque les cinq portes suivantes seront simultanément franchies :

1. une mission ambiguë, incohérente ou insuffisamment prouvée est qualifiée avant planification ;
2. les plans, agents, messages, décisions et reprises sont persistants et vérifiables ;
3. l’opérateur dispose d’une Mission Control locale pour lancer, interrompre, reprendre et auditer ;
4. plusieurs cas emblématiques produisent des preuves reproductibles, y compris des refus ;
5. une release clean-room, documentée, manifestée et compatible multi-Python est gelée.

## Jalons

### v0.3 — Specialist Factory gouverné

État : **gelé en release privée `v0.3.0`** après recette locale, clean-room et CI GitHub vertes.

Critères de gel :

- spécialiste figé uniquement après validation et décision `ALLOW` ;
- exécution liée à une requête et aux empreintes autorisées ;
- sorties `PASS`, `REVIEW` et `BLOCK` démontrées ;
- demande de revue humaine vérifiable, sans approbation humaine inventée ;
- CI GitHub verte sur Python 3.10 à 3.14.

### v0.4 — AXIOM ELITE Agent

Construire un agent sémantique gouverné distinct du simple calcul de risque déclaré.

État : **gelé en release privée `v0.4.0`** après recette locale, clean-room et CI GitHub vertes.

Livrable : `ELITE Assessment Contract` exposant omissions, contradictions, hypothèses, risques non déclarés, questions bloquantes, confiance et preuves.

Porte de sortie : aucun Hive Plan n’est produit lorsque l’évaluation vaut `NEEDS_INPUT`, `REVIEW` non autorisé ou `BLOCK`.

### v0.5 — Registre de missions et démonstrations emblématiques

État : **gelé en release privée `v0.5.0`** après recette locale, clean-room, 16 scénarios de preuve et CI GitHub vertes.

Ajouter des profils versionnés sans topologie improvisée :

- OSINT sur corpus figé, sourcé et légalement réutilisable ;
- trading analytique sur données historiques figées, sans ordre réel ni conseil personnalisé ;
- crise cyber synthétique ;
- cohérence documentaire et fraude synthétique.

Chaque démonstration doit inclure un cas nominal, un cas ambigu, une contradiction et une tentative d’altération.

Preuve actuelle : les quatre profils passent `NOMINAL`, s'arrêtent sur `AMBIGUOUS`, conservent `CONTRADICTION` en `REVIEW` et bloquent `TAMPER` avant le premier message.

### v0.6 — Persistance et reprise

Journaliser durablement mission, plan, agents, messages, décisions, interruptions et reprise. Une reprise doit refuser tout état dont la chaîne ou les versions ont changé.

État : **gelé en release privée `v0.6.0`** après reprise vérifiée aux deux frontières, recette locale, clean-room et CI GitHub multi-Python.

### v0.7 — Mission Control locale

Interface locale permettant de créer/importer une mission, consulter ELITE, approuver une porte humaine, exécuter, interrompre, reprendre et exporter le dossier de preuve.

État : **gelé en release privée `v0.7.0`** ; loopback exclusif, jeton de mutation, revue du plan, approbation humaine liée, double frontière d'interruption, consultation des artefacts, recette visuelle, clean-room et CI multi-Python validés.

### v1.0 — Release privée complète

État : **candidat privé `v1.0.0-rc.1` en recette**. Le White Paper, le guide opérateur, le modèle de sécurité, l'installation portable, le contrat d'acceptation et le lanceur Mission Control sont intégrés. Le gel exige encore la clean-room finale, la CI multi-Python et l'intégration sur `main`.

Toute publication publique reste différée : elle exigera une décision de licence et une validation explicite séparée du propriétaire.

## Règles permanentes

- Aucun ordre de marché réel.
- Aucune collecte OSINT non autorisée.
- Aucune publication ou action externe implicite.
- Aucun agent ou droit créé dynamiquement hors registre approuvé.
- Aucun résultat déclaré vérifié sans test, artefact et empreinte correspondante.
