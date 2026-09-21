# Décisions d’ingénierie — Agent Core v0.1.0

## AC-001 — Plan structuré, pas de planification simulée

La première version exécute un plan contractuel. Elle ne prétend pas posséder une compréhension ou une planification autonome absente du code.

## AC-002 — Une action par cycle

Une chaîne non vérifiée est interdite. La transition vers l’action suivante n’existe qu’après vérification réussie.

## AC-003 — Vérificateur obligatoire

Une action ne peut pas être enregistrée sans handler et vérificateur. Le vérificateur peut passer, demander une reprise, échouer ou escalader.

## AC-004 — Interruption coopérative

Le même `ExecutionControl` est transmis aux actions et aux vérificateurs. Les traitements longs doivent exposer des points d’arrêt explicites.

## AC-005 — Aucun effet externe

La policy 0.1.0 refuse la classe `EXTERNAL`. La démonstration n’utilise que des opérations en mémoire classées `NONE`.

## AC-006 — Liaison plan-paquet

Le plan reprend le `request_id`, le `compilation_id` et le SHA-256 canonique du paquet Prompt Kernel. Cette liaison détecte les divergences locales mais n’est pas une signature d’identité.

## AC-007 — Audit fail-closed

Un audit impossible, incohérent ou dirigé vers un fichier déjà rempli interdit la poursuite.

## AC-008 — Horloge injectable

L’exécution réelle utilise UTC. Les essais injectent une horloge fixe afin de rendre la chaîne reproductible.

## AC-009 — Aucun choix professionnel anticipé

La version ne contient aucune licence décidée, ne publie rien et n’intègre aucun service payant.
