# AXIOM — White Paper v1.2

Auteur : Franck Melka  
Statut : release privée `v1.2.0`  
Licence publique : non décidée  
Publication publique : non autorisée

## Résumé exécutif

AXIOM est une architecture locale de missions agentiques gouvernées. Son objectif
n'est pas de donner une souveraineté générale à une intelligence artificielle,
mais de transformer une intention en travail borné, vérifiable, interruptible et
auditable. La plateforme sépare volontairement formulation, production,
validation, scoring, décision, orchestration et autorisation.

La v1.2 ajoute à la plateforme exécutable v1.1 une couche d'usage moderne : cinq
Skills privés et un plugin ChatGPT privé. Les GPT historiques ont été migrés vers
des plugins privés et restent disponibles en lecture seule. La migration ne
change pas l'autorité du runtime : une réponse conversationnelle reste une
proposition non fiable tant qu'elle n'a pas franchi les contrôles AXIOM.

## 1. Problème traité

Un agent peut produire rapidement un résultat plausible sans que ce résultat
soit vrai, complet, autorisé ou reproductible. Les architectures qui confient au
même composant la production, l'évaluation et l'autorisation rendent cette
confusion invisible.

AXIOM traite cinq risques principaux :

1. l'ambiguïté de la mission ;
2. la fabrication de faits, sources ou autorisations ;
3. l'auto-validation du producteur ;
4. l'exécution d'une action au-delà du mandat ;
5. l'absence de preuve après interruption ou reprise.

## 2. Doctrine

### 2.1 Autonomie sans souveraineté

Un agent peut analyser, comparer, contredire et synthétiser. Il ne peut pas
élargir son mandat, créer silencieusement une politique, s'auto-approuver ou
transformer une sortie en action externe.

### 2.2 Séparation des responsabilités

AXIOM sépare :

- la formulation avec Prompty ;
- la production avec AXIOM ELITE ;
- la validation indépendante ;
- le scoring à partir des preuves du validateur ;
- la décision de contenu et la gouvernance ;
- l'orchestration par la Ruche ;
- l'autorisation déterministe par les kernels et les politiques versionnées.

### 2.3 Fail-closed

Une entrée manquante, un profil absent, une incohérence ou une preuve altérée ne
produit pas une permission approximative. La chaîne s'arrête avec une erreur de
contrat, une revue humaine ou un blocage.

### 2.4 Preuve plutôt que promesse

Une spécification ne prouve pas son exécution. AXIOM associe chaque affirmation
majeure à un artefact, un test et une limite explicite.

## 3. Architecture v1.2

```text
Demande humaine
      |
      v
Plugin privé AXIOM Governance
  |-- AXIOM Prompty
  |-- AXIOM ELITE
  |-- AXIOM Validation
  |-- AXIOM Scoring
  `-- AXIOM Decision
      |
      | propositions et contrats
      v
Mission Contract + Case File
      |
      v
AXIOM ELITE Agent -> Prompty Planner -> Prompt Kernel
      |
      v
Hive Plan lié aux preuves et approuvé humainement
      |
      v
Ruche : Sentinel -> Analyst -> Contradictor -> Briefing
      |
      v
Governance Kernel : ALLOW | REVIEW | BLOCK
      |
      v
Run Journal + Mission Control + paquet de preuve
```

La couche Skills est une interface de savoir-faire. Elle ne remplace pas les
agents spécialisés, les kernels, les politiques ni les portes humaines.

## 4. Les cinq Skills

### 4.1 AXIOM Prompty

Prompty transforme une intention en `AXIOM Prompt Contract`. Il produit contexte,
rôle, tâche, format, contraintes et critères de réussite. Une ambiguïté bloquante
entraîne au maximum deux questions et aucun prompt provisoire.

### 4.2 AXIOM ELITE

ELITE exécute un contrat borné et retourne un candidat, une évaluation du risque
et une trace d'audit. Son auto-audit n'est pas une approbation indépendante et
ne porte aucune autorité en aval.

### 4.3 AXIOM Validation

Validation compare le candidat à un profil explicite et versionné. Il ne
réécrit pas, ne note pas et ne décide pas. Une entrée mal formée produit
`CONTRACT_ERROR`, jamais un faux `FAIL`.

### 4.4 AXIOM Scoring

Scoring transforme le rapport du validateur en dimensions, plafonds, total et
bande. Les plafonds s'appliquent aux dimensions, jamais au total. Le Skill ne
relit pas librement le candidat pour inventer de nouveaux constats.

### 4.5 AXIOM Decision

Decision sépare la qualité du contenu de l'autorisation de sortie. Il produit
`ACCEPT`, `REGENERATE` ou `REJECT`, puis `ALLOW`, `REVIEW` ou `BLOCK` selon une
politique distincte. Il ne publie, n'envoie, ne trade et ne modifie aucun système.

## 5. GPT historiques et migration OpenAI

Les cinq GPT historiques ont été conservés avant migration, contrôlés par leur
manifest et transposés en Skills repo-scoped. La migration officielle de
ChatGPT a ensuite créé cinq remplacements privés et rendu les GPT originaux en
lecture seule. Aucun partage ni publication n'a été activé.

Le plugin canonique `AXIOM Governance` regroupe les cinq Skills pour l'usage
quotidien. Les cinq plugins issus de la migration constituent les remplacements
individuels et la filiation historique.

## 6. Plugin privé AXIOM Governance

Le plugin `axiom-governance` version `1.0.0` est un paquet Skills-only :

- aucune App connectée ;
- aucun serveur MCP ;
- aucun secret ;
- aucune action externe ;
- invocation implicite autorisée ;
- sélection explicite recommandée pour les usages critiques.

L'invocation explicite avec `@AXIOM Governance` fournit un comportement stable et
auditable. La sélection implicite dépend du contexte et des capacités disponibles
dans ChatGPT ; elle ne doit pas être traitée comme une garantie de gouvernance.

## 7. Plateforme exécutable

La couche exécutable canonique reste `AXIOM_PLATFORM` v1.1.0. Elle contient :

- Governance Kernel ;
- Prompt Kernel ;
- Agent Core ;
- AXIOM ELITE Agent ;
- Prompty Planificateur ;
- Ruche ;
- Mission Registry ;
- Run Journal ;
- Mission Control ;
- Specialist Factory.

La v1.2 ne renomme pas artificiellement ce runtime : elle ajoute une couche de
distribution et d'interaction autour d'un moteur déjà gelé et prouvé.

## 8. Preuves exécutables

La vérification canonique de la plateforme exécute 406 tests couvrant :

- les contrats, profils et politiques ;
- les quinze scénarios de compatibilité historique ;
- les 816 combinaisons valides de la politique de contenu ;
- la Ruche et ses messages authentifiés ;
- les quatre missions cyber, OSINT, marché historique et fraude synthétique ;
- l'interruption, la reprise inter-processus et l'anti-rejeu ;
- Mission Control et les portes humaines ;
- la fabrique et l'exécution bornée d'un spécialiste.

La couche v1.2 ajoute :

- cinq validations structurelles officielles de Skills ;
- un contrôle local des frontières d'autorité ;
- une archive de plugin vérifiée ;
- cinq tests fonctionnels explicites dans ChatGPT ;
- deux observations de sélection implicite ;
- la vérification de la migration des cinq GPT.

## 9. Recette fonctionnelle des Skills

Le test explicite de Prompty produit uniquement un contrat pour une analyse de
turbo, sans recommandation ni ordre réel. ELITE retourne les quatre blocs requis
et refuse toute décision `ALLOW`. Validation échoue proprement sur une entrée
incomplète et résiste à l'injection. Scoring applique un plafond à la crédibilité,
conserve le total comme somme et ne décide pas. Decision produit
`REGENERATE/REVIEW` avec `publish_ready: false`.

Les requêtes naturelles sans sélection explicite ont produit une réponse utile,
mais l'activation du Skill n'était pas observable et le format strict n'était
pas toujours respecté. Cette limite est documentée : pour une mission critique,
l'opérateur sélectionne explicitement le plugin ou le Skill.

## 10. Persistance et reprise

Run Journal persiste les artefacts et leurs empreintes. Une reprise vérifie la
clé, les versions, la chaîne d'événements et les compteurs d'exécution. Une étape
déjà authentifiée ne doit pas être rejouée silencieusement. Mission Control rend
ces états visibles et exige une action humaine distincte pour franchir les
portes prévues.

## 11. Sécurité et limites d'autorité

AXIOM v1.2 n'autorise pas :

- un ordre de marché ou une connexion à un courtier ;
- une collecte OSINT en direct non autorisée ;
- une remédiation cyber ;
- une accusation de fraude ou une décision défavorable réelle ;
- une publication automatique ;
- une dépense, un achat ou une connexion secrète ;
- la création improvisée d'une règle métier.

Les exemples utilisent des données historiques, gelées ou synthétiques. Toute
évolution vers une action réelle exige un contrat, une politique, des permissions
et une validation professionnelle séparée.

## 12. Versionnement et reproductibilité

La suite AXIOM porte la version `1.2.0`. Le runtime exécutable intégré reste
`1.1.0`. Le plugin canonique porte la version `1.0.0`. Ces versions décrivent des
artefacts différents et ne doivent pas être confondues.

La recette complète est :

```bash
python3 verify_release.py
```

Elle vérifie le manifest de la couche v1.2, les cinq Skills, l'archive du plugin
et les 406 tests de la plateforme.

## 13. Ce qu'AXIOM v1.2 n'est pas

AXIOM n'est ni une intelligence générale, ni une plateforme de trading, ni un
outil offensif, ni une identité de production, ni un substitut aux responsabilités
professionnelles. Il ne garantit pas l'absence d'erreur d'un modèle. Il réduit la
probabilité qu'une erreur non établie devienne silencieusement une action.

## Conclusion

AXIOM v1.2 ferme la boucle commencée avec les GPT historiques : doctrine,
contrats, runtime, agents gouvernés, preuves, persistance, interface opérateur,
manuel, Skills et plugin privé sont désormais reliés. La plateforme ne cherche
pas à supprimer l'autonomie des agents, mais à empêcher que cette autonomie se
transforme en souveraineté non contrôlée.

Ce qu'AXIOM ne peut pas lier, vérifier ou autoriser explicitement, il doit le
signaler, le soumettre à revue ou le bloquer.
