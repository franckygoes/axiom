# AXIOM — Rapport d’audit local J0

Date : 24 novembre 2026  
Périmètre : dépôt local `~/dev/axiom`  
Référence historique : AXIOM Suite v1.2.0  
Candidat contrôlé : suite `1.3.0-dev.1`, plateforme `1.2.0-dev.1`  
Autorité finale : l’Apiculteur

## Conclusion

Les constats bloquants découverts pendant l’audit initial ont été corrigés et
les recettes locales sont vertes. Le candidat est techniquement admissible à
une revue humaine, mais il n’est ni approuvé, ni publié, ni autorisé à exécuter
des actions externes.

Décision rendue par l’Apiculteur :

- `GO` pour les usages strictement locaux ;
- `REVIEW` pour l’adoption du candidat comme nouvelle release privée ;
- `BLOCK` pour toute publication, action externe, facturation réelle ou
  promotion automatique sans décision explicite de l’Apiculteur.

## Périmètre examiné

- développements locaux présents au début de l’audit ;
- nouveau modèle `components/avaso_billing/` ;
- nouveau dossier `governance/` ;
- Governance Kernel, Mission Control, Run Journal, Prompty et Ruche ;
- registres, politiques, Blueprints, preuves déterministes et manifestes ;
- tests unitaires, recettes de composants, recette plateforme et démonstrations
  locales non destructives.

La release racine v1.2.0 reste gelée. Le candidat possède une version et une
recette distinctes ; cette séparation empêche de faire passer les changements
locaux pour une ré-approbation implicite de v1.2.0.

## Constats et corrections

| ID | Constat initial | Risque | Correction vérifiée | État |
|---|---|---|---|---|
| J0-01 | Une FET `UNVERIFIED` ou sans tarification complète pouvait atteindre un résultat trop favorable. | Facturation non étayée présentée comme admissible. | Contrat FET fermé : preuve corroborée, période et date cohérentes, montant et tarif positifs, source tarifaire et statut `VERIFIED`. | Corrigé |
| J0-02 | Un `PASS` AVASO pouvait être transmis à Governance sans rapport de validation complet. | `ALLOW` sans chaîne de preuve suffisante. | L’adaptateur exige un rapport exact, son empreinte, des compteurs cohérents et l’absence d’anomalie. Sinon il produit `BLOCK` ou conserve `REVIEW`. | Corrigé |
| J0-03 | La politique Prompty AVASO pouvait être sélectionnée avant l’autorité centrale du Mission Registry. | Extension locale implicite de l’autorité. | Le registre v0.2 ferme exactement six profils et est consulté avant toute politique locale. | Corrigé |
| J0-04 | Run Journal ne prouvait pas que l’intake normalisé correspondait à la mission et au dossier réellement exécutés. | Substitution de mission après normalisation. | Validation exacte du modèle, de la requête, de ses empreintes, de la mission et du dossier avant création du journal puis à chaque vérification. | Corrigé |
| J0-05 | Les clés HMAC AVASO étaient statiques. | Réutilisation prévisible des identités de messages. | Génération aléatoire de 32 octets par acteur à chaque construction du registre AVASO. | Corrigé |
| J0-06 | AVASO n’avait pas de recette autonome et le total plateforme était figé à une valeur historique. | Tests omis ou résultat de recette trompeur. | Manifeste et recette AVASO dédiés ; découverte et comptage dynamiques dans la recette plateforme. | Corrigé |
| J0-07 | Une clé Mission Control existante pouvait être lue sans contrôle de ses permissions. | Secret HMAC accessible au groupe ou aux autres utilisateurs. | Refus des chemins non réguliers et des modes exposant la clé ; création contrôlée en `0600`. | Corrigé |

## Vérification exécutée

Commande canonique :

```bash
PYTHONDONTWRITEBYTECODE=1 python3 verify_candidate.py
```

Résultat observé pour chaque interpréteur disponible :

| Interpréteur | Résultat | Tests | Fichiers plateforme manifestés |
|---|---:|---:|---:|
| Python 3.10 | PASS | 433 | 342 |
| Python 3.11 | PASS | 433 | 342 |
| Python 3.12 | PASS | 433 | 342 |
| Python 3.13 | PASS | 433 | 342 |
| Python 3.14 | PASS | 433 | 342 |

Les cas négatifs exécutés comprennent notamment : FET non corroborée,
tarification non vérifiée, faux `PASS` sans preuve exacte, profil inconnu,
intake lié à une autre mission, altération de journal, mauvaise clé, reprise
sur un mauvais checkpoint, requête HTTP sans jeton, en-tête `Host` externe,
clé Mission Control trop permissive et adresse d’écoute non loopback.

Les recettes ont également vérifié les preuves emblématiques, la récupération
persistante, le paquet du premier spécialiste, les manifestes et la
reproductibilité des résultats déterministes.

## Comparaison à la référence v1.2.0

Le candidat conserve les invariants de v1.2.0 : fonctionnement local, profils
fermés, aucune publication, aucune action externe implicite, approbation humaine
avant la Ruche, gouvernance finale séparée et journal authentifié. Il ajoute un
profil AVASO dédié, la liaison de l’intake naturel, une recette candidate et des
contrôles de preuve plus stricts.

La recherche locale n’a trouvé aucun artefact autonome intitulé « cahier des
charges validé le 24 novembre 2026 ». La comparaison de conformité repose donc
sur les exigences fournies pour la mission, `RELEASE_ACCEPTANCE.md`,
`release/ACCEPTANCE_V1.json`, le modèle de sécurité et les spécifications locales
présentes dans le dépôt. Une signature ou un document externe non présent dans
le dépôt n’est pas présumé vérifié.

## Limites et risques résiduels

1. `governance/` reste une proposition de gouvernance des évolutions ChatGPT ;
   ses capacités marquées `OFFICIAL_UNVERIFIED_FOR_ACCOUNT` ne sont pas adoptées.
2. Aucun adaptateur réel de lecture Mail, FET ou tarification n’est inclus. Le
   modèle AVASO prépare et contrôle uniquement des preuves fournies localement.
3. Les journaux sont authentifiés mais non chiffrés. La protection du compte,
   du système et du volume de stockage reste une responsabilité opérateur.
4. Les HMAC locaux n’apportent ni identité forte, ni non-répudiation, ni
   attestation indépendante sans clé séparée.
5. Les tests multi-version ont été exécutés sur les interpréteurs locaux macOS ;
   ils ne remplacent pas une future CI privée multi-OS.
6. L’usage strictement local est autorisé, mais le candidat demeure non adopté
   comme release privée (`REVIEW`). Toute extension d’autorité exige une nouvelle
   décision explicite de l’Apiculteur.

## Intégrité opérationnelle

- aucune branche créée ou changée ; branche observée : `main` ;
- aucun commit, reset, pull, suppression ou publication ;
- aucune action Mail, FET, facturation ou réseau externe ;
- release racine `VERSION=1.2.0` préservée ;
- manifestes candidats régénérés après les dernières corrections.

## Addendum — approbation privée

Après la clôture de l’audit J0, l’Apiculteur a explicitement approuvé
`AXIOM 1.3.0-dev.1` comme release privée. Cette décision succède au statut
`REVIEW` pour l’adoption privée et le fait passer à `GO`.

Le périmètre reste strictement local. Publication, facturation réelle et action
externe restent `BLOCK`. L’acceptation est déclarative et manifestée ; aucun
commit, tag Git ou acte de publication n’est inclus dans cette approbation.

