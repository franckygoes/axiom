# Décisions d’ingénierie — Prompt Kernel 0.1.0

## PK-001 — Compiler un contrat structuré

Le Kernel reçoit un AXIOM Prompt Contract et non du texte libre. Cette décision sépare la qualification sémantique de l’application déterministe des politiques.

## PK-002 — Externaliser la policy

Les poids, bandes, priorités, adaptations et interdictions sont stockés dans une politique JSON versionnée.

## PK-003 — Ne pas inventer de calibration

Le modèle à six facteurs est implémenté fidèlement, mais reste déclaré non calibré empiriquement.

## PK-004 — STRICT par défaut

ADAPTIVE exige un risque compatible et une justification d’utilité explicite.

## PK-005 — A2 maximum

A3 figure dans l’architecture v1.4, mais la recommandation finale limite l’adaptation à A2 avant benchmark. A4 est interdit.

## PK-006 — Sortie déterministe sans horodatage

Le `compilation_id` dépend du contrat, de l’architecture et de la version du Kernel. Les horodatages d’exécution appartiendront au journal Agent Core.

## PK-007 — Aucune réparation silencieuse

Une entrée invalide produit un `CONTRACT_ERROR` avec chemin et détails.

## PK-008 — Ne pas confondre compilation et action

Le Kernel prépare les paquets ; Agent Core exécutera les actions gouvernées.
