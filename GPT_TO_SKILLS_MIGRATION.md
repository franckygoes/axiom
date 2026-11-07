# Migration des GPT AXIOM vers des Skills privés

## Statut

Migration locale préparée sur la branche documentaire, sans migration dans l'interface ChatGPT, sans publication et sans modification du tag `v1.1.0`.

## Pourquoi cette migration

OpenAI remplace le modèle des Custom GPTs par des Skills intégrables dans des plugins. Les instructions et connaissances deviennent des Skills; les éventuelles actions doivent être reconstruites séparément avec un connecteur ou un serveur MCP pris en charge. Les cinq GPT AXIOM historiques ne déclaraient ni action ni secret, donc cette première migration est volontairement composée de Skills d'instructions et de références, sans dépendance externe.

## Correspondance

| GPT historique | Skill repo-scoped | Composants exécutables liés | Autorité |
|---|---|---|---|
| Prompty | `$axiom-prompty` | Prompt Kernel, Prompty Planificateur | Prépare le contrat; n'exécute pas |
| AXIOM ELITE | `$axiom-elite` | Elite Agent, Prompt Kernel, Ruche | Produit un candidat; ne s'approuve pas |
| Validation Blueprint | `$axiom-validation` | Governance Kernel et profils | Prépare/exprime la validation; runtime autoritatif |
| Scorer Blueprint | `$axiom-scoring` | Governance Kernel | Prépare/exprime le score; runtime autoritatif |
| Decision Engine Blueprint | `$axiom-decision` | Governance Kernel et gates humaines | Recommande; ne publie ni n'agit |

## Chaîne résultante

```text
Intention
  → AXIOM Prompty
  → AXIOM ELITE
  → AXIOM Validation
  → AXIOM Scoring
  → AXIOM Decision
  → Governance Kernel
  → validation humaine lorsqu'elle est requise
  → action éventuellement autorisée par la plateforme
```

Les Skills ne sont pas les agents autonomes de la Ruche. Ils constituent la couche de savoir-faire et de contrats que les agents peuvent charger. La Ruche conserve l'orchestration; les kernels et politiques conservent l'application déterministe; le journal conserve la preuve.

## Sources préservées

Le corpus historique privé a été contrôlé avant migration : `AXIOM_RELEASE_CHECK=PASS`, 104 fichiers manifestés, 28 tests, 15 scénarios E2E et 816 combinaisons de politique. Les cinq dossiers actifs ont une empreinte agrégée SHA-256 `f6293ca27c24c3ad6d57fb3c2f7f63a58bf7844db79943ba419aa3d5ec9d094e` au moment de la migration. Aucun fichier source n'a été modifié.

## Choix de conception

- Un Skill par responsabilité; aucun Skill monolithique.
- Invocation implicite autorisée et invocation explicite disponible avec `$axiom-*`.
- Aucune dépendance MCP, car les GPT historiques ne comportaient aucune action.
- Aucune règle métier improvisée : profils et politiques explicites obligatoires.
- Aucune sortie de Skill ne peut, seule, publier, trader, envoyer ou modifier un système.
- Les exemples LinkedIn historiques restent des cas de régression, pas un profil universel.

## Validation exigée

1. contrôle structurel officiel de chacun des cinq Skills;
2. vérification locale `python3 .agents/skills/verify_axiom_skills.py`;
3. tests complets du release AXIOM pour garantir l'absence de régression;
4. essais de sélection explicite et implicite sur un cas familier et un cas difficile avant toute migration UI.

## Étapes différées volontairement

- migration des GPT dans l'interface ChatGPT, car elle rend les originaux en lecture seule;
- empaquetage dans un plugin AXIOM privé;
- ajout éventuel d'outils MCP;
- publication publique, licence ou commercialisation.

Ces décisions seront prises seulement après validation fonctionnelle des Skills et de leurs évaluations.

## Références OpenAI

- Guide de migration : <https://learn.chatgpt.com/docs/migrate-custom-gpts>
- Construction des Skills : <https://learn.chatgpt.com/docs/build-skills>
