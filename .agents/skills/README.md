# AXIOM Skills privés

Ces cinq Skills repo-scoped transposent les cinq GPT historiques dans le format OpenAI actuel sans modifier les sources d'origine.

```text
$axiom-prompty
      ↓ AXIOM Prompt Contract
$axiom-elite
      ↓ candidat + risque + audit
$axiom-validation
      ↓ PASS | FAIL | CONTRACT_ERROR
$axiom-scoring
      ↓ score gouverné
$axiom-decision
      ↓ recommandation ACCEPT/REGENERATE/REJECT + ALLOW/REVIEW/BLOCK
AXIOM Governance Kernel + gates humaines
```

## Autorité

Les Skills apportent les rôles, méthodes et contrats conversationnels. Ils ne remplacent ni les agents spécialisés de la Ruche, ni le runtime, ni les profils versionnés, ni les validations humaines. Une sortie de Skill ne déclenche aucune publication, transaction ou action externe.

## Invocation

Ils peuvent être sélectionnés implicitement grâce à leur description ou explicitement avec leur nom `$axiom-*`. Chaque Skill reste focalisé sur une seule responsabilité afin d'éviter qu'un même composant produise, valide, note et autorise son propre travail.

## Validation

Depuis la racine du dépôt :

```bash
python3 .agents/skills/verify_axiom_skills.py
```

Le validateur officiel du Skill Creator doit également être exécuté sur chacun des cinq dossiers.
