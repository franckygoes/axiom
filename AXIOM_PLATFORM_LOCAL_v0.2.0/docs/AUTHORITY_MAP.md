# AXIOM — Carte d’autorité des emplacements

Date : 21 août 2026  
Statut : organisation locale contrôlée

## Règle générale

La séparation entre HOME et Documents devient intentionnelle : **le code exécutable vit dans `~/dev`, les sources documentaires et configurations humaines vivent dans `Documents`**. Aucun emplacement ne doit contenir une copie active concurrente sans statut explicite.

| Emplacement | Autorité | Statut | Règle |
|---|---|---|---|
| `~/dev/axiom/AXIOM_PLATFORM_LOCAL_v0.2.0/` | Code d’ingénierie courant | Canonique après gel | Développement et recettes locales |
| `~/dev/axiom/AXIOM_PLATFORM_LOCAL_v0.1.0/` | Plateforme précédente | Release locale figée | Référence et retour comparatif, sans développement parallèle |
| `~/dev/axiom/AXIOM_VALIDATION_RUNTIME_v1.0/` | Miroir historique du Runtime | Legacy vérifié | Lecture seule ; ne plus développer ici |
| `~/dev/axiom/AXIOM_VALIDATION_RUNTIME_v0.7-alpha-4/` | Prototype historique | Archive technique | Lecture seule |
| `Documents/03_IA_ET_RECHERCHE/AXIOM/` | Doctrine, travaux historiques, Ruche, White Paper | Source documentaire | Conserver les originaux ; ne pas traiter comme release logicielle |
| `Documents/03_IA_ET_RECHERCHE/Mes_GPTs/01_AXIOM/` | Configurations privées Prompty, ELITE et Blueprints | Source GPT active | Ne pas modifier hors recette dédiée ; préserver son manifeste |
| `Documents/.../Mes_GPTs/01_AXIOM/runtime/AXIOM_VALIDATION_RUNTIME_v1.0/` | Source historique emballée avec les GPT | Référence de filiation | Code identique au miroir `~/dev` hors logs |
| `Documents/Codex/2026-08-19/sa/work/` | Ateliers et clean-rooms de construction | Travail daté | Non canonique après gel de la plateforme |
| `Documents/Codex/2026-08-19/sa/outputs/` | Archives livrables, rapports et manifestes | Preuve datée | Ne pas utiliser comme arbre de développement |
| `Documents/09_ARCHIVES/...AXIOM...` | Versions abandonnées | Archive | Consultation historique uniquement |

## Interdictions organisationnelles

- Ne pas modifier en parallèle la plateforme canonique et un ancien Runtime.
- Ne pas utiliser un ZIP de `outputs/` comme arbre de travail.
- Ne pas convertir une spécification Markdown en preuve d’implémentation.
- Ne pas intégrer automatiquement les configurations GPT au code sans contrat versionné.
- Ne supprimer aucun doublon avant un cycle séparé de dépréciation, sauvegarde et contrôle SHA-256.
