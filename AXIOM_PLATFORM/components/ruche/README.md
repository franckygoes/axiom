# AXIOM Ruche v0.1.0

Statut : **prototype multi-agent local**  
Publication : **non autorisée**  
Licence : **non décidée**  
Réseau : **aucun**

## Fonction

Ruche v0.1 instancie des agents spécialisés depuis des Blueprints versionnés et une politique de profil fermée. Le profil historique conserve exactement quatre agents :

- `SENTINEL` — qualification des signaux ;
- `ANALYST` — évaluation des hypothèses déclarées ;
- `CONTRADICTOR` — recherche des valeurs contradictoires ;
- `BRIEFING` — assemblage du briefing et décision `PASS / REVIEW / BLOCK`.

Chaque agent est exécuté à travers le vrai Prompt Kernel 0.1.0 puis Agent Core 0.1.0. Aucun agent dérivé ne contourne le noyau.

## Communication directe

```text
HIVE_SYSTEM -> SENTINEL -> ANALYST -> CONTRADICTOR -> BRIEFING -> HIVE_SYSTEM
```

Le routeur ne produit aucune décision métier et ne réécrit aucun contenu. Il vérifie uniquement :

- la topologie autorisée ;
- le Blueprint de l’émetteur ;
- le contrat du destinataire ;
- le budget de messages ;
- l’empreinte du message ;
- son authentification HMAC-SHA256 ;
- la continuité de la chaîne.

Le moteur accepte une liste fermée de profils par politique, un profil par défaut pour la compatibilité sans plan, un contrat d'entrée, un type de message initial, une séquence complète et les routes linéaires exactes. Le registre d'agents doit correspondre exactement à cette séquence ; aucun ajout dynamique n'est permis. Les anciennes politiques au champ singulier sont normalisées sans élargir leur autorité.

## Démonstration

```bash
python3 demo.py --check
```

Résultat attendu :

```text
AXIOM_RUCHE_DEMO=PASS agents=4 messages=5 decision=REVIEW contradictions=1
```

Le dossier est entièrement fictif. La décision `REVIEW` est imposée par une contradiction d’horaire, une allégation non vérifiée et une attribution insuffisamment étayée.

## Limites

- pipeline linéaire uniquement ;
- règles déterministes, sans LLM ;
- hypothèses fournies dans le dossier, pas encore proposées par Prompty ;
- aucune mémoire experte persistante ;
- aucune reprise après redémarrage ;
- clés HMAC de démonstration présentes dans le code : elles prouvent le mécanisme, pas une gestion de secrets de production ;
- aucune signature asymétrique ni identité externe ;
- aucune action externe, publication ou achat.
