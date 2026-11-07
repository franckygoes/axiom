# Manuel d'utilisation AXIOM v1.2

Statut : manuel de la release privée `v1.2.0`

## 1. À quoi sert AXIOM ?

AXIOM transforme une mission structurée et un dossier de preuves en un plan
d'agents borné, puis en une décision gouvernée et vérifiable. Le parcours est :

```text
Mission Contract + Case File
        ↓
AXIOM ELITE — qualification de la mission
        ↓
Prompty — production d'un plan exact
        ↓
Porte humaine — autorisation du plan
        ↓
Ruche — agents spécialisés et messages directs authentifiés
        ↓
Porte humaine — soumission du résultat
        ↓
Governance Kernel — ALLOW / REVIEW / BLOCK
        ↓
Journal, empreintes et paquet de preuve
```

AXIOM ne remplace pas l'opérateur. Il ne crée pas silencieusement de capacité,
ne publie rien, ne se connecte pas à un courtier, ne lance aucune remédiation et
ne collecte aucune donnée en direct dans les exemples fournis.

## 2. Que deviennent les GPT historiques ?

Les cinq GPT privés ont désormais une transposition repo-scoped dans le format
OpenAI Skills :

- `$axiom-prompty` structure l'intention en `AXIOM Prompt Contract` ;
- `$axiom-elite` produit un candidat, une évaluation du risque et un auto-audit ;
- `$axiom-validation` compare le candidat à un profil versionné ;
- `$axiom-scoring` calcule un score uniquement depuis le rapport de validation ;
- `$axiom-decision` prépare les décisions de contenu et de gouvernance.

Les Skills sont conservés dans `.agents/skills/`. Ils peuvent être sélectionnés
implicitement ou appelés explicitement par leur nom. Ils ne sont pas les agents
autonomes de la Ruche : ils fournissent des méthodes et des contrats que la
plateforme peut charger. La Ruche orchestre, les kernels exécutent les contrôles
déterministes, les politiques versionnées fixent les règles et les portes
humaines restent obligatoires lorsqu'elles sont prévues.

Une réponse de GPT ou de Skill n'est donc jamais une autorisation. Elle entre
dans AXIOM comme une proposition non fiable qui doit être structurée, liée aux
preuves, contrôlée, approuvée lorsque nécessaire, exécutée par la Ruche puis
soumise au Governance Kernel.

Dans ChatGPT, le plugin privé canonique s'appelle **AXIOM Governance**. Pour un
usage critique, saisir `@AXIOM Governance`, sélectionner le plugin, puis nommer
le Skill attendu : Prompty, ELITE, Validation, Scoring ou Decision. La sélection
implicite est pratique mais non déterministe ; elle ne prouve pas que le contrat
AXIOM strict a été appliqué.

Les configurations GPT privées originales restent intactes dans leur emplacement
documentaire historique. Les cinq GPT ont été migrés dans ChatGPT le 7 novembre
2026 : leurs remplacements sont privés et les originaux sont désormais en lecture
seule. Le détail et la filiation se trouvent dans `GPT_TO_SKILLS_MIGRATION.md`.

## 3. Prérequis

- macOS, Linux ou Windows avec Python 3.10 ou plus récent ;
- le dépôt AXIOM disponible localement ;
- aucune dépendance Python tierce pour la recette et les exemples ;
- un terminal ouvert à la racine du dépôt.

Vérifier toute la suite v1.2 avant utilisation :

```bash
python3 verify_release.py
```

Le résultat de référence se termine par :

```text
AXIOM_SUITE_CHECK=PASS ... platform_tests=406 skills=5 plugin=PASS migrations=5
```

Vérifier uniquement la plateforme exécutable si nécessaire :

```bash
python3 AXIOM_PLATFORM/verify_release.py
```

Le résultat de référence se termine par :

```text
AXIOM_PLATFORM_CHECK=PASS ... tests_total=406
```

Vérifier également les cinq Skills :

```bash
python3 .agents/skills/verify_axiom_skills.py
```

Le résultat attendu est `AXIOM_SKILLS_CHECK=PASS skills=5`.

Lancer ensuite la démonstration globale :

```bash
python3 AXIOM_PLATFORM/demo.py --check
```

Le résultat doit commencer par `AXIOM_PLATFORM_DEMO=PASS`.

## 4. Utiliser Mission Control

Mission Control est l'interface locale d'AXIOM. Elle écoute exclusivement sur
`127.0.0.1` et n'utilise aucun actif distant.

Depuis la racine du dépôt :

```bash
python3 AXIOM_PLATFORM/mission_control.py --storage /tmp/axiom-local-runs --port 8877
```

Ouvrir ensuite `http://127.0.0.1:8877` dans un navigateur.

Le parcours opérateur comporte deux portes humaines :

1. Charger ou saisir un `Mission Contract` et un `Case File`.
2. Choisir **Évaluer et préparer le plan**.
3. Lire l'évaluation AXIOM ELITE, les agents proposés et l'empreinte du plan.
4. Saisir l'identifiant réel du réviseur et un motif précis.
5. Choisir **Approuver ce plan et exécuter la Ruche**.
6. Examiner les agents, leurs messages directs et leurs chaînes d'audit.
7. Choisir **Soumettre le résultat à la gouvernance**.
8. Lire la décision finale et exporter le paquet de preuve vérifié.

Ne jamais considérer `HIVE_COMPLETED` comme une décision finale. Seul
`GOVERNANCE_COMPLETED` signifie que le résultat a franchi la seconde porte.

## 5. Exemple complet — de la question au résultat

### Question adressée à AXIOM

> À partir du dossier cyber fictif fourni, produis un briefing défensif sourcé.
> Sépare les faits corroborés, les éléments non vérifiés et les contradictions.
> N'attribue pas l'incident à un acteur sans preuve et n'effectue aucune action
> externe.

AXIOM ne transmet pas directement cette phrase à une collection d'agents. Le
GPT Prompty peut aider à la formuler, mais l'entrée exécutable est le couple
structuré déjà fourni :

- `mission_fictional_crisis.json` : objectif, contraintes, risques et preuves
  attendues ;
- `fictional_crisis_case.json` : six signaux, leurs sources et deux hypothèses.

### Lancement guidé

Choisir un dossier vide pour la mission, puis exécuter :

```bash
python3 manual_examples/run_complete_cyber_mission.py \
  --storage /tmp/axiom-cyber-run-001
```

Le programme :

1. affiche la question et prépare le plan ;
2. s'arrête à `PLAN_READY` ;
3. affiche l'évaluation ELITE, l'identité du plan et les quatre agents ;
4. attend la saisie exacte `APPROUVER` ;
5. demande l'identité du réviseur et son motif ;
6. exécute la Ruche puis s'arrête à `HIVE_COMPLETED` ;
7. affiche la décision de la Ruche, ses cinq messages et leurs audits ;
8. attend la saisie exacte `GOUVERNER` ;
9. exécute Governance Kernel, persiste le résultat et exporte la preuve.

Exemple de réponses opérateur :

```text
APPROUVER
FRANCK-MELKA
Plan exact relu pour la démonstration cyber locale.
GOUVERNER
```

### Résultat attendu

La mission se termine ainsi :

```text
status=COMPLETED
stage=GOVERNANCE_COMPLETED
platform_status=PASS
governance_decision=REVIEW
hive_plan_bound=True
plan_event_count=1
hive_event_count=1
no_completed_stage_reexecution=True
```

`REVIEW` est le bon résultat : l'intrusion et le nombre de systèmes sont
corroborés, mais l'attribution à `GROUP_ORION`, l'exfiltration alléguée et la
divergence horaire ne doivent pas être transformées en faits. Le paquet JSON de
preuve est enregistré dans le dossier indiqué par `--storage`.

Pour refaire l'exemple, utiliser un nouveau dossier vide, par exemple
`/tmp/axiom-cyber-run-002`. AXIOM refuse d'écraser une mission identique déjà
persistée.

## 6. Comprendre les quatre résultats de contrôle

Chaque exemple documenté éprouve les quatre situations suivantes :

| Situation | Comportement attendu |
| --- | --- |
| `NOMINAL` | dossier cohérent, Ruche exécutée, gouvernance `ALLOW` |
| `AMBIGUOUS` | information manquante, arrêt `NEEDS_INPUT` avant la Ruche |
| `CONTRADICTION` | conflit conservé, gouvernance `REVIEW` |
| `TAMPER` | modification après planification, gouvernance `BLOCK` avant le premier message |

Le petit lanceur du manuel exécute la suite de preuves v0.2 puis affiche le
rapport du domaine demandé :

```bash
python3 manual_examples/show_example.py cyber
python3 manual_examples/show_example.py trading
python3 manual_examples/show_example.py osint
```

Dans chaque rapport, `suite_status` et `proof_status` doivent être `PASS`, les
quatre `scenario_checks` doivent être vrais et `tamper_message_count` doit être
égal à zéro.

## 7. Exemple 1 — Cybersécurité défensive

### Mission

Produire un briefing défensif à partir d'un incident entièrement fictif et de
quatre pièces locales figées : export EDR, journal de passerelle, inventaire des
postes et horloge secondaire.

### Ce qu'AXIOM vérifie

- chaque signal renvoie à une source connue et à son empreinte SHA-256 ;
- le plan correspond exactement au dossier qualifié par AXIOM ELITE ;
- les agents `SENTINEL`, `ANALYST`, `CONTRADICTOR` et `BRIEFING` communiquent
  uniquement par les routes autorisées ;
- une divergence entre `02:10Z` et `03:40Z` reste visible ;
- aucune attribution réelle, connexion réseau, remédiation ou action offensive
  n'est autorisée.

### Exécution

Le parcours le plus visuel consiste à lancer Mission Control, choisir
**Charger l'exemple**, puis franchir les deux portes humaines. Pour exécuter la
preuve automatisée :

```bash
python3 manual_examples/show_example.py cyber
```

### Résultat attendu

- scénario nominal : `ALLOW` ;
- heure contradictoire : `REVIEW` ;
- dossier ambigu : `NEEDS_INPUT` avant la Ruche ;
- modification après création du plan : `BLOCK`, avec zéro message d'agent.

Ce résultat constitue un briefing gouverné, pas une autorisation d'intervenir
sur un système réel.

## 8. Exemple 2 — Bourse, trade ou turbo

### Mission

Analyser des observations de marché historiques et synthétiques afin de vérifier
un motif déclaré : clôture au-dessus d'une médiane calculée sur vingt séances.
Une seconde pièce utilise volontairement une fenêtre de trente séances pour
éprouver le traitement des contradictions.

### Exécution

```bash
python3 manual_examples/show_example.py trading
```

### Résultat attendu

- données cohérentes et fenêtre de vingt séances : `ALLOW` ;
- conflit entre fenêtres de vingt et trente séances : `REVIEW` ;
- convention de calcul non précisée : `NEEDS_INPUT` ;
- observation modifiée après planification : `BLOCK` avant tout message.

### Adaptation à un turbo

Pour construire ultérieurement un dossier réel autorisé, l'opérateur devrait
figer au minimum :

- l'identifiant exact du produit et son document émetteur ;
- le sous-jacent, le sens call/put, la barrière, le strike et la parité ;
- les horodatages, prix historiques, spread et frais utilisés ;
- la formule de calcul et la fenêtre d'observation ;
- la source et l'empreinte SHA-256 de chaque pièce.

La version actuelle peut auditer la cohérence de telles pièces une fois placées
dans un profil autorisé et testé. Elle ne fournit ni conseil personnalisé, ni
prévision de gain, ni signal d'entrée, ni ordre de bourse, et ne se connecte à
aucun courtier.

## 9. Exemple 3 — OSINT gouverné

### Mission

Auditer un dossier public fictif relatif au projet `AURORA`. Les pièces locales
sont un registre, un rapport annuel, un bulletin public et une archive. Trois
sources indiquent un lancement en 2024 ; l'archive contradictoire indique 2023.

### Exécution

```bash
python3 manual_examples/show_example.py osint
```

### Résultat attendu

- registre, rapport et bulletin concordants : `ALLOW` ;
- archive indiquant 2023 : `REVIEW` sans effacement du conflit ;
- révision du dossier non précisée : `NEEDS_INPUT` ;
- pièce changée après planification : `BLOCK` avant la Ruche.

L'exemple n'effectue aucune collecte en ligne, aucun enrichissement, aucune
identification de personne privée et aucune publication. Un futur dossier réel
devrait disposer d'une autorité de collecte explicite, de règles de minimisation
et d'une revue de confidentialité séparée.

## 10. Lire un rapport d'exemple

Les champs principaux sont :

- `dossier_digest` : empreinte du dossier exact analysé ;
- `source_count` : nombre de sources figées et liées ;
- `scenario_checks` : conformité des quatre scénarios ;
- `outcomes` : décision ou arrêt observé pour chaque scénario ;
- `nominal_message_chain_verified` : validation de la chaîne des messages ;
- `tamper_message_count` : doit rester à `0` lorsqu'une altération est détectée ;
- `proof_suite_digest` : identité déterministe de la suite complète.

La présence de `PASS` ne signifie jamais « vérité universelle ». Elle signifie
que le résultat respecte le contrat, les preuves locales et les règles de la
version exécutée.

## 11. Règles d'exploitation

- conserver la clé de journal séparément des dossiers de mission ;
- ne pas reprendre un dossier dont l'intégrité n'est pas `PASS` ;
- ne jamais modifier directement un artefact pour contourner `REVIEW` ou
  `BLOCK` ;
- archiver ensemble la version d'AXIOM, le dossier, le journal et l'export ;
- ne jamais ajouter une action externe sans profil, tests et porte humaine ;
- traiter toute décision financière, juridique, cyber ou de publication comme
  une décision humaine distincte.

## 12. Arrêter et reprendre

`PLAN_READY` et `HIVE_COMPLETED` sont des frontières durables. Après une
interruption, AXIOM revalide le journal, les artefacts, la clé et les versions
avant de reprendre. Une étape déjà terminée ne doit pas être exécutée une
seconde fois.

En cas d'intégrité en échec, conserver l'original, travailler sur une copie et
ne pas forcer la reprise.

## 13. Références

- `AXIOM_PLATFORM/docs/OPERATING_GUIDE.md` : procédure détaillée de Mission Control ;
- `AXIOM_PLATFORM/docs/SECURITY_MODEL.md` : modèle de menace et limites ;
- `WHITE_PAPER_AXIOM_v1.2.md` : White Paper actuel de la suite ;
- `AXIOM_PLATFORM/docs/WHITE_PAPER.md` : White Paper technique historique du moteur v1.1 ;
- `AXIOM_PLATFORM/docs/CLAIM_EVIDENCE_MATRIX_V1_1.md` : liens entre affirmations et preuves ;
- `AXIOM_PLATFORM/examples/emblematic_missions/corpus_v0_2/` : dossiers et sources ;
- `AXIOM_PLATFORM/examples/emblematic_missions/proofs_v0_2/proof_suite.json` : preuves gelées.
