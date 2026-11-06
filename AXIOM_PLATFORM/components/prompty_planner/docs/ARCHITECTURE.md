# Architecture — Prompty Planificateur v0.1

## Responsabilité

Prompty structure une mission déjà déclarée et produit un plan exécutable uniquement lorsque quatre contrôles aboutissent : contrat de mission valide, évaluation AXIOM ELITE à `PASS`, Prompt Packet admissible à l’automatisation, action `BUILD_HIVE_PLAN` vérifiée par Agent Core.

## Invariants

1. Deux questions bloquantes au maximum.
2. Aucun Prompt Packet ni Hive Plan provisoire lorsque AXIOM ELITE retourne `NEEDS_INPUT`, `REVIEW` ou `BLOCK`.
3. Un profil de mission doit être préenregistré.
4. La topologie, les routes, le budget de messages et les Blueprints sont fixes.
5. Le plan est lié aux SHA-256 exacts du cas, de l’évaluation ELITE et du Prompt Packet.
6. Toute action externe, publication ou création d’agent est interdite.
7. La Ruche revalide intégralement le plan avant son premier message.
8. La gouvernance reste obligatoire après exécution.

## Portée v0.1

Le seul profil livré est `FICTIONAL_CRISIS_BRIEFING_V0_1`. Cette limitation est intentionnelle : le planificateur démontre le mode opératoire sans revendiquer une planification générale ou sémantique universelle.
