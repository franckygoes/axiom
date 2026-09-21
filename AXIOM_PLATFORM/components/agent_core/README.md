# AXIOM Agent Core v0.1.0

Statut : **prototype exécutable local**  
Publication : **non autorisée**  
Licence : **non décidée**  
Runtime : Python 3.9 à 3.14, bibliothèque standard uniquement

## Fonction

Agent Core consomme trois contrats :

1. un paquet produit par AXIOM Prompt Kernel ;
2. un `Agent Blueprint` qui façonne l’agent ;
3. un plan d’exécution borné, lié au paquet par identifiants et SHA-256.

Il applique ensuite une boucle minimale gouvernée :

```text
Perceive -> Plan -> Act -> Verify -> Adjust -> Escalate or Stop
```

Une seule action est exécutée par cycle. Toute action possède obligatoirement son propre vérificateur. Aucune étape suivante n’est autorisée sans verdict `PASS` et sans seuil de confiance atteint.

## Démonstration locale

```bash
python3 demo.py --check
```

Résultat attendu :

```text
AXIOM_AGENT_CORE_DEMO=PASS cycles=2 verified_steps=2 audit_events=15
```

Exécution CLI avec audit JSONL :

```bash
python3 run.py \
  examples/prompt_kernel_packet.json \
  examples/local_note_blueprint.json \
  examples/local_note_plan.json \
  --output result.json \
  --audit audit.jsonl
```

## Contrôles actifs

- compatibilité stricte avec Prompt Kernel 0.1.0 et AXIOM ELITE v1.4 ;
- cohérence interne des décisions de release, guardrails et vérification ;
- double autorisation de chaque action : Prompt Kernel et Blueprint ;
- interdictions prioritaires ;
- registre explicite d’actions et de vérificateurs ;
- actions externes interdites dans cette version ;
- budget maximal de cycles et de reprises ;
- interruption coopérative partagée avec actions et vérificateurs ;
- vérification obligatoire après chaque action ;
- arrêt sûr sur erreur, doute, seuil insuffisant ou journal impossible ;
- journal JSONL chaîné par SHA-256 ;
- refus d’un fichier d’audit préexistant non vide ;
- plan lié au `request_id`, au `compilation_id` et à l’empreinte du paquet exact.

## Frontière honnête

Ce composant exécute un plan structuré ; il ne fabrique pas encore ce plan de façon autonome. La planification sémantique future appartient à Prompty ou à un agent planificateur gouverné par la Ruche.

L’empreinte du paquet détecte une divergence entre le paquet et le plan, mais ne constitue pas une signature cryptographique d’auteur : un acteur capable de modifier les deux peut recalculer l’empreinte. Une future intégration de confiance devra recompiler le contrat source ou vérifier une attestation indépendante.

L’interruption est coopérative. Une action ou un vérificateur doit appeler `control.checkpoint()` pendant un traitement long. Agent Core v0.1 ne prétend pas pouvoir tuer proprement du code arbitraire bloqué.

## Limites

- deux actions synthétiques en mémoire uniquement ;
- aucun réseau ;
- aucune publication ;
- aucune action externe ;
- aucun LLM ;
- aucun planificateur sémantique ;
- aucune Ruche multi-agent ;
- aucune reprise persistante après redémarrage ;
- aucune signature ou identité cryptographique ;
- aucun choix de licence.
