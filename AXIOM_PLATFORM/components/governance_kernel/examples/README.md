# Exemples du Governance Kernel

Les trois fichiers `generic_*.json` illustrent les décisions génériques `ALLOW`, `REVIEW` et `BLOCK`. Ils déclarent la décision attendue ; le runtime compare ensuite cette attente à la politique chargée.

Les deux scénarios de chaîne utilisent les données enregistrées dans `data/` :

- `chain-review` démontre qu'un contenu `ACCEPT` peut rester non publiable lorsque la gouvernance impose `REVIEW` ;
- `chain-contract-error` retire volontairement la politique de gouvernance et démontre l'échec fermé.

Commandes :

```bash
python3 demo.py --scenario generic-allow
python3 demo.py --scenario generic-review
python3 demo.py --scenario generic-block
python3 demo.py --scenario chain-review
python3 demo.py --scenario chain-contract-error
python3 demo.py --check
```

Les exemples sont locaux, sans réseau, sans LLM et sans publication.
