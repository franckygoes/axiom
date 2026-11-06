# AXIOM Prompty Planificateur v0.1.0

Statut : candidat local, non publié. Licence : non décidée.

Prompty Planificateur transforme un `Mission Contract` structuré en un `Hive Plan` borné. Il ne crée ni agent ni route : il exige d’abord une évaluation `PASS` d’AXIOM ELITE, sélectionne uniquement un profil approuvé, compile la mission avec Prompt Kernel, puis fait produire et vérifier le plan par Agent Core.

```text
Mission Contract + Case File
        |
        v
AXIOM ELITE Assessment
        |
        v
Prompt Kernel
        |
        v
Agent Core / PROMPTY_PLANNER
        |
        v
Hive Plan vérifié
```

AXIOM ELITE peut arrêter le parcours avec `NEEDS_INPUT`, `REVIEW` ou `BLOCK`. Dans ces trois cas, aucun Prompt Packet ni plan provisoire n’est créé. Le profil historique reste compatible ; les quatre profils emblématiques doivent provenir du Mission Registry fermé. Les profils inconnus, actions externes, topologies dynamiques et dérives de contrat échouent de manière fermée.

## Vérification

```bash
python3 build_manifest.py
python3 verify_release.py
```

Voir `docs/ARCHITECTURE.md` pour les frontières et invariants.
