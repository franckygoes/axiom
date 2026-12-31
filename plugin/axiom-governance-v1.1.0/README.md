# AXIOM Governance v1.1.0 — candidate CP-003 (REVIEW)

Source isolée proposée, sans modification de `.agents/skills`, du plugin v1.0.0, des manifestes figés ni du moteur. Ne pas traiter cette candidate comme release adoptée. Base examinée : commit `246dfe0ed9009498c92431cff94ba56fc52d1177` et copie de travail dev.4.

## Vérification

Depuis la racine du dépôt AXIOM, après ajout de ce dossier dans une branche dédiée :

```sh
python3 -B plugin/axiom-governance-v1.1.0/verify_candidate.py --repo .
```

Cette recette vérifie la structure de la candidate et appelle le Prompt Kernel local sur des entrées synthétiques. Elle ne constitue pas un test de comportement LLM. Les cinq Skills sont présents ; la validation, le scoring et la décision sont inchangés. Le plugin reste sans MCP/App ni autorité autonome. La version publique candidate de la source ne comporte aucune adresse e-mail personnelle.

Adoption : vérifier la branche distante et la politique de publication, exécuter les tests globaux dans un environnement autorisant la boucle locale, rejouer les cas Skill explicites et valider l'évolution versionnée. Ne pas réécrire les manifestes des releases historiques. Synchroniser ensuite la version du plugin privé, avec garde de release et lecture de retour; conserver la v1.0.0 jusqu'à ce point.
