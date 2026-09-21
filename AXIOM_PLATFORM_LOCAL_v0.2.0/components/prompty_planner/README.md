# AXIOM Prompty Planificateur v0.1.0

Statut : candidat local, non publié. Licence : non décidée.

Prompty Planificateur transforme un `Mission Contract` structuré en un `Hive Plan` borné. Il ne crée ni agent ni route : il sélectionne uniquement un profil approuvé, compile la mission avec Prompt Kernel (AXIOM ELITE), puis fait produire et vérifier le plan par Agent Core.

```text
Mission Contract + Case File
        |
        v
Prompt Kernel / AXIOM ELITE
        |
        v
Agent Core / PROMPTY_PLANNER
        |
        v
Hive Plan vérifié
```

En cas d’ambiguïté bloquante, il renvoie `NEEDS_INPUT`, au plus deux questions, et aucun plan provisoire. Les profils inconnus, actions externes, topologies dynamiques et dérives de contrat échouent de manière fermée.

## Vérification

```bash
python3 build_manifest.py
python3 verify_release.py
```

Voir `docs/ARCHITECTURE.md` pour les frontières et invariants.
