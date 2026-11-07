# AXIOM Governance — plugin privé

Paquet installable réunissant les cinq Skills repo-scoped d'AXIOM :

- `axiom-prompty` ;
- `axiom-elite` ;
- `axiom-validation` ;
- `axiom-scoring` ;
- `axiom-decision`.

Le plugin ne contient ni serveur MCP, ni App, ni secret, ni action externe. Les sources canoniques des Skills restent dans `.agents/skills/`.

## Construire et vérifier

Depuis la racine du dépôt :

```bash
python3 plugin/axiom-governance/build_plugin.py
python3 plugin/axiom-governance/verify_plugin.py /tmp/axiom-governance-1.0.0.zip
```

L'archive est produite hors du dépôt afin de ne pas versionner un artefact binaire dérivé.
