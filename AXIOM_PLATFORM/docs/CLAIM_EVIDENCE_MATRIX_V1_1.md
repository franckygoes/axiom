# AXIOM v1.1 — Matrice affirmation-preuve

Date de référence : 7 novembre 2026

Statut : candidat privé sur `develop/v1.1.0`, sans publication ni licence
publique.

## Règle de lecture

Une affirmation est admise dans le White Paper uniquement si elle possède :

1. un artefact exécutable ou manifesté ;
2. un contrôle positif ou négatif automatisé ;
3. une limite qui empêche d'élargir indûment sa portée.

Une spécification Markdown ne constitue jamais, à elle seule, une preuve
d'implémentation.

| ID | Affirmation bornée | Preuve principale | Contrôle exécutable | Limite explicite |
| --- | --- | --- | --- | --- |
| AX-01 | AXIOM accepte seulement des profils de mission enregistrés. | `components/mission_registry/policies/mission_registry_v0_1.json` | `components/mission_registry/tests/` et `tests/test_evidence_v0_2.py::test_contract_loads_exactly_four_closed_domains` | Le registre n'est pas une autorité universelle ; ajouter un domaine exige une nouvelle version. |
| AX-02 | ELITE peut arrêter une mission ambiguë avant la Ruche. | `examples/emblematic_missions/proofs_v0_2/proof_suite.json` | `tests/test_platform.py::test_ambiguity_stops_before_the_ruche` | Le résultat est `NEEDS_INPUT`, pas une résolution automatique de l'ambiguïté. |
| AX-03 | Prompty lie le Hive Plan au dossier et à l'évaluation ELITE exacts. | `planner_result.json` dans un Run Journal ; preuves v0.2 | `tests/test_platform.py::test_exact_plan_is_bound_at_ruche_boundary` et `test_hive_plan_is_bound_to_elite_assessment` | La liaison prouve l'identité des entrées, pas leur vérité dans le monde réel. |
| AX-04 | La Ruche utilise quatre agents enregistrés et des routes directes fermées. | `components/ruche/blueprints/`, `components/ruche/policies/hive_policy_v0_1.json` et `hive_result.json` | `components/ruche/tests/test_hive.py::test_messages_follow_direct_canonical_routes` et `tests/test_platform.py::test_design_ruche_routes_are_fixed_and_local` | La topologie courante est séquentielle et locale ; elle n'est pas un réseau distribué. |
| AX-05 | Chaque agent passe par Agent Core et produit un audit vérifié. | `agent_runs` dans `hive_result.json` | `tests/test_platform.py::test_design_ruche_uses_registered_agents_and_agent_core` et tests Agent Core | L'audit atteste le parcours logiciel, pas l'infaillibilité du raisonnement métier. |
| AX-06 | Une altération du dossier après planification bloque avant le premier message. | scénarios `TAMPER` des preuves v0.2 | `tests/test_platform.py::test_tamper_is_blocked_before_first_message` | Le contrôle porte sur les artefacts couverts ; il ne protège pas un système d'exploitation compromis. |
| AX-07 | Governance Kernel sépare réussite technique et autorisation. | résultat `governance` et politiques versionnées | `tests/test_platform.py::test_fictional_review_is_not_downgraded` et tests du Governance Kernel | `ALLOW` reste limité au profil local ; il n'accorde aucun droit externe. |
| AX-08 | Le corpus v0.2 contient exactement quatre domaines fermés et quatorze fichiers sources liés. | `examples/emblematic_missions/corpus_v0_2/index.json` et manifeste | `tests/test_evidence_v0_2.py::test_every_dossier_and_source_has_a_sha256_binding` | Cyber et fraude sont synthétiques ; OSINT est figé ; marché est historique et synthétique. |
| AX-09 | Les quatre domaines exécutent chacun `NOMINAL`, `AMBIGUOUS`, `CONTRADICTION` et `TAMPER`. | `examples/emblematic_missions/proofs_v0_2/proof_suite.json` | `tests/test_evidence_v0_2.py::test_suite_passes_all_sixteen_scenarios` | Seize scénarios démontrent les contrats fermés, pas tous les cas réels possibles. |
| AX-10 | Les scénarios nominaux produisent une chaîne vérifiée et une décision `ALLOW`. | preuves emblématiques v0.2 | `tests/test_platform.py::test_nominal_runs_are_bound_allowed_and_chain_verified` | Ces décisions concernent uniquement les corpus locaux autorisés. |
| AX-11 | Les contradictions restent visibles et aboutissent à `REVIEW`. | scénarios `CONTRADICTION` v0.2 | `tests/test_platform.py::test_contradiction_is_preserved_for_human_review` | AXIOM ne tranche pas automatiquement une contradiction non résolue. |
| AX-12 | Run Journal authentifie état, manifeste et événements avec une clé locale séparée. | `state.json`, `artifact_manifest.json`, `audit_chain.json` | tests `components/run_journal/` et `tests/test_platform.py::test_wrong_key_blocks_resume` | Les journaux ne sont pas chiffrés ; HMAC n'apporte pas la non-répudiation. |
| AX-13 | Une reprise contrôlée fonctionne dans un nouveau processus aux deux frontières durables. | `examples/persistence_recovery/proofs_v0_2/proof_suite.json` | `tests/test_persistence_recovery_v0_2.py::test_controlled_resumes_cross_process_without_reexecution` | Seules `PLAN_READY` et `HIVE_COMPLETED` sont des frontières de reprise autorisées. |
| AX-14 | Un arrêt brutal est récupérable avec clé, confirmation, stade et pointe exacte. | scénarios `ABRUPT_RECOVERY_*` | `tests/test_persistence_recovery_v0_2.py::test_abrupt_exits_recover_from_exact_durable_checkpoint` | La confirmation de fin du processus d'origine reste une responsabilité humaine locale. |
| AX-15 | Mauvaise clé, artefact modifié, fichier inattendu, dérive de version ou mauvaise liaison échouent fermé. | six scénarios négatifs de résilience v0.2 | `tests/test_persistence_recovery_v0_2.py::test_invalid_resume_and_recovery_states_fail_closed` | Le contrôle suppose que le code et la clé de vérification ne sont pas compromis ensemble. |
| AX-16 | Une reprise validée n'exécute le plan et la Ruche qu'une seule fois. | compteurs authentifiés et `replay_verification` | `tests/test_persistence_recovery_v0_2.py::test_resume_proof_binds_artifact_digests_and_single_execution_counts` | L'attestation concerne les événements enregistrés par le runtime AXIOM. |
| AX-17 | Mission Control écoute exclusivement sur loopback et protège les mutations. | serveur `components/mission_control/axiom_mission_control/server.py` | `test_external_bind_address_is_rejected`, `test_nonlocal_host_header_is_forbidden`, `test_mutation_without_session_token_is_forbidden` | Le jeton local n'est ni une identité forte ni un contrôle multi-utilisateur. |
| AX-18 | Mission Control rend visibles dossier, empreintes, agents, messages, portes et anti-rejeu. | API `inspect` et interface locale v0.2 | `test_inspection_exposes_dossier_hashes_and_authenticated_timeline`, `test_hive_agents_and_direct_messages_remain_auditable`, contrôle visuel | L'interface est un poste mono-opérateur local, pas un service distant. |
| AX-19 | L'export de preuve est vérifié, autonome, sans clé et sans chemin propriétaire. | route `/api/runs/:id/export` et `bundle_digest` | `test_verified_export_is_self_contained_and_key_free` et `test_http_export_has_download_contract_and_verified_bundle` | Sans la clé conservée séparément, un tiers ne peut pas ré-authentifier les HMAC du journal. |
| AX-20 | Le candidat courant passe 406 tests sous Python 3.10 à 3.14, une clean-room et la CI privée. | `verify_release.py`, manifestes, workflow `.github/workflows/ci.yml` | recette locale, `git archive` et matrice CI du commit candidat | La recette ne certifie ni l'OS hôte, ni un usage réglementé, ni une future modification. |

## Artefacts d'autorité

- corpus : `examples/emblematic_missions/corpus_v0_2/` ;
- preuves métier : `examples/emblematic_missions/proofs_v0_2/` ;
- preuves de résilience : `examples/persistence_recovery/proofs_v0_2/` ;
- vérification canonique : `verify_release.py` ;
- manifeste de plateforme : `MANIFEST_SHA256.txt` ;
- doctrine de sécurité : `docs/SECURITY_MODEL.md` ;
- mode opératoire : `docs/OPERATING_GUIDE.md`.

La matrice doit être mise à jour avant toute nouvelle revendication publique ou
professionnelle portant sur AXIOM.
