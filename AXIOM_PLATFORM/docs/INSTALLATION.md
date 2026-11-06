# Installation locale

## Prérequis

- macOS, Linux ou Windows avec Python 3.10 à 3.14 ;
- une copie locale du dépôt privé ;
- aucune dépendance Python tierce pour le runtime, les tests ou Mission Control.

AXIOM ne requiert ni compte externe, ni API, ni base de données, ni service distant.

## Vérifier la distribution

Depuis la racine du dépôt :

```bash
python3 AXIOM_PLATFORM/verify_release.py
```

La recette valide les manifestes SHA-256, les composants, les tests négatifs,
les démonstrations, le journal persistant et les scénarios emblématiques. Le
résultat de référence se termine par :

```text
AXIOM_PLATFORM_CHECK=PASS ... tests_total=370
```

## Exécuter la démonstration

```bash
python3 AXIOM_PLATFORM/demo.py --check
```

Cette commande n'effectue aucune action externe. Elle utilise exclusivement des
contrats, corpus et preuves locales.

## Lancer Mission Control

```bash
python3 AXIOM_PLATFORM/mission_control.py
```

Puis ouvrir `http://127.0.0.1:8765`. Le serveur refuse toute autre adresse
d'écoute. Par défaut :

- les journaux sont écrits dans `./axiom-local-runs` ;
- la clé d'authentification locale est créée dans
  `~/.axiom/mission-control.key` avec des permissions restrictives ;
- la clé n'est jamais copiée dans un dossier de mission.

Des emplacements explicites peuvent être fournis :

```bash
python3 AXIOM_PLATFORM/mission_control.py \
  --storage /chemin/vers/les-journaux \
  --key-file /chemin/vers/la-cle \
  --port 8765
```

Conserver la clé : sans elle, un journal existant ne peut pas être authentifié
ni repris. Ne jamais la publier, l'ajouter à Git ou la partager avec un dossier
de preuve.

## Recette clean-room

Une release doit aussi être vérifiée depuis une archive Git neuve, dans un
dossier temporaire, sans cache ni environnement de développement préexistant.
Le protocole exact figure dans `docs/RELEASE_ACCEPTANCE.md`.
