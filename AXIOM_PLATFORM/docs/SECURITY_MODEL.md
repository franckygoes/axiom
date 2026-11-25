# Modèle de sécurité

## Hypothèse centrale

AXIOM traite chaque entrée, résultat d'agent et état persistant comme non fiable
tant que son contrat, son autorité, son intégrité et sa transition n'ont pas été
vérifiés. Une absence de preuve ne devient jamais une permission.

## Frontières d'autorité

1. Le Mission Registry autorise uniquement des profils versionnés.
2. AXIOM ELITE peut arrêter une mission avant la planification.
3. Prompty produit un plan borné et lié aux entrées exactes.
4. La Ruche accepte uniquement des agents, routes, messages et Blueprints du
   registre fermé.
5. Agent Core autorise uniquement des actions locales enregistrées et vérifiées.
6. Governance Kernel produit `ALLOW`, `REVIEW` ou `BLOCK` selon une politique
   versionnée ; un succès d'exécution n'est pas une autorisation.
7. Run Journal authentifie l'état, les artefacts et la chaîne d'événements par
   HMAC-SHA-256 avec une clé locale séparée.
8. Mission Control impose deux frontières visibles : approbation du plan avant
   la Ruche, puis soumission séparée avant la gouvernance finale.
9. Une récupération brutale exige la clé, une confirmation explicite de fin du
   processus d'origine, le stade exact et la pointe authentifiée du journal.
10. OpenAI Boundary ne possède aucune clé fournisseur, n'émet aucun appel
    réseau et refuse les outils, MCP, actions externes et exécutions en arrière-plan.
    Une observation fournisseur reste un candidat lié au contrat et à ses empreintes.

## Mission Control

Le serveur :

- écoute exclusivement sur `127.0.0.1` ;
- refuse un en-tête `Host` non local ;
- exige un jeton de session aléatoire en mémoire pour chaque mutation ;
- limite les requêtes JSON à 1 Mio ;
- applique une Content Security Policy et n'utilise aucun actif distant ;
- expose seulement une liste fermée d'artefacts JSON ;
- vérifie intégralement le journal avant l'inspection ou l'export ;
- adopte un checkpoint brutal sans franchir automatiquement la porte suivante ;
- exporte un paquet JSON avec empreinte globale, sans clé ni chemin propriétaire ;
- n'offre ni suppression, ni téléversement, ni route d'administration distante.

Le jeton protège la session locale contre une mutation triviale depuis une autre
page. Il ne remplace pas une identité multi-utilisateur ni une isolation système.

## Persistance et secrets

La clé HMAC est créée séparément avec le mode `0600` lorsque la plateforme le
permet. Une clé existante accessible au groupe ou aux autres utilisateurs est
refusée avant le démarrage. Elle n'est jamais écrite dans le dossier de mission. Les journaux ne sont
pas chiffrés : l'opérateur doit choisir un volume approprié si les entrées sont
confidentielles.

Une personne pouvant modifier à la fois les journaux et la clé peut recalculer
des authentifications. Le modèle suppose donc que la clé est protégée par le
compte local et conservée séparément des preuves.

Le paquet exporté contient les tags d'authentification mais pas la clé. Il
matérialise une vérification locale réussie et possède une empreinte globale ;
un tiers doit toutefois disposer de la clé séparée pour ré-authentifier les HMAC.

## Menaces couvertes

- altération d'un contrat, d'un plan, d'un Blueprint, d'une route ou d'un message ;
- saut d'étape ou reprise sous une version différente ;
- réexécution silencieuse d'un plan ou d'une Ruche déjà persistés ;
- récupération liée au mauvais stade ou au mauvais événement ;
- clé erronée, état ré-authentifié partiellement ou fichier inattendu ;
- agent, opération ou profil non enregistré ;
- résultat incertain présenté comme validé ;
- tentative d'écoute réseau de Mission Control ;
- tentative de publication ou d'action externe implicite.
- substitution du contrat, du modèle déclaré, de la surface API ou de
  l'artefact observé à la frontière d'un futur fournisseur OpenAI.

## Menaces hors périmètre

- compromission du compte utilisateur ou du système d'exploitation ;
- confidentialité cryptographique des journaux au repos ;
- identité forte, délégation multi-utilisateur ou non-répudiation ;
- disponibilité face à un épuisement complet des ressources locales ;
- autorisation d'actions réelles de trading, collecte OSINT, remédiation cyber ou
  publication.
- attestation indépendante d'un export sans accès séparé à la clé HMAC.
- confidentialité, disponibilité et garanties d'un fournisseur externe tant
  qu'aucun adaptateur réseau n'a été explicitement validé et adopté.

## Règles de changement

Toute nouvelle autorité exige un contrat versionné, un registre fermé, des tests
positifs et négatifs, un cas d'altération, un manifeste régénéré et une revue
humaine. Une extension ne peut pas affaiblir silencieusement une règle existante.
