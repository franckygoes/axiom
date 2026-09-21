# Gouvernance et limites

## Invariants démontrés

- Une entrée mal formée échoue sans réparation silencieuse.
- Une politique obligatoire absente produit `CONTRACT_ERROR`.
- Le runtime n'invente aucune règle de substitution.
- Les décisions de contenu et de gouvernance sont calculées séparément.
- La gouvernance peut durcir une décision de contenu.
- `publish_ready` n'est vrai que lorsque la gouvernance retourne `ALLOW`.
- La quatrième itération arrête la chaîne et impose une revue humaine.
- Les mêmes données structurées et politiques produisent le même identifiant de preuve.

## Ce que le Governance Kernel ne fait pas

- aucun appel GPT ou LLM ;
- aucune interprétation sémantique autonome d'un texte libre ;
- aucun transport entre GPT ;
- aucune Action ou API ;
- aucune publication automatique ;
- aucun mécanisme d'authentification ou de gestion multi-utilisateur.

## Portée des preuves

Les 816 combinaisons concernent la totalité de la politique de décision de contenu du profil LinkedIn v1.2 dans le domaine synthétique défini par les tests. Elles ne constituent pas une preuve générale sur tous les contenus, toutes les politiques, tous les modèles d'IA ou une Ruche d’agents.

Les cinq scénarios de démonstration sont déterministes et reproductibles. Ils illustrent les frontières du moteur ; ils ne remplacent pas une recette métier humaine.

## Règle de publication

Ce candidat ne publie rien et n'autorise aucune publication. Toute connexion future à un système externe devra faire l'objet d'une conception de sécurité, de tests et d'une autorisation séparée.
