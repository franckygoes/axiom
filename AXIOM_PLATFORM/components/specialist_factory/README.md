# AXIOM Specialist Factory 0.1.0

Premier incrément exécutable de la fabrique de spécialistes gouvernés v0.3.0.

Le composant transforme un `MissionContract` strictement validé en :

```text
MissionContract
    -> SpecialistCandidate
    -> ValidationReport
    -> GovernanceDecision
    -> FrozenSpecialist (uniquement sur PASS)
```

Le paquet figé n'obtient aucune autorité générale. Une exécution locale n'est possible qu'avec une requête liée aux digests exacts du paquet, du corpus synthétique, du cas et de l'unique opération enregistrée, puis autorisée par Governance Kernel.
Après l'analyse, un second passage par Governance Kernel gouverne le résultat :
`PASS` devient `ACCEPTED`, `REVIEW` devient `HUMAN_REVIEW_REQUIRED` et `BLOCK`
devient `REJECTED`. Seul `ACCEPTED` porte `operationally_accepted=true`.
Un résultat `REVIEW` produit aussi un `HumanReviewRequest` en état
`PENDING_HUMAN_REVIEW`, lié aux preuves et sans résolution automatique.
Son schéma fermé interdit les champs supplémentaires et la vérification impose
la liaison inverse depuis l'`ExecutionResult`, y compris après un ré-hachage.

Garanties de ce jalon :

- profil unique enregistré : `DOCUMENT_COHERENCE_AUDIT_V0_1` ;
- aucune action réseau ou externe ;
- aucune modification de la gouvernance ;
- capacités, contrôles et états de preuve déterminés par une politique locale ;
- liaison par SHA-256 de chaque artefact et des contenus d'entrée autorisés ;
- décision finale rendue par Governance Kernel 1.0 ;
- journal d'audit chaîné et manifeste de fichiers optionnel ;
- `REVIEW` en présence d'une inconnue ou sans porte humaine ;
- `BLOCK` en cas d'altération, profil inconnu ou politique ouverte.

La fabrique ne lit aucun corpus MVDG et ne déclenche aucun outil externe.
La composition du candidat passe par une Ruche de conception spécialisée à quatre agents enregistrés : `MISSION_ANALYST`, `CONTROL_ARCHITECT`, `AUTHORITY_CHALLENGER` et `SPECIALIST_ASSEMBLER`. Chaque étape traverse Prompt Kernel et Agent Core, avec routes directes authentifiées et audits chaînés.

Le paquet de preuve reproductible du premier spécialiste se trouve dans
`examples/first_governed_specialist/`. Son `MANIFEST_SHA256.txt` couvre les sept
artefacts JSON produits par la chaîne.

`examples/synthetic_document_coherence_corpus_v0_1.json` fournit trois cas contrôlés couvrant `PASS`, `REVIEW` et `BLOCK`. Toutes les sources et identités y sont explicitement synthétiques.

Le paquet `examples/first_governed_specialist_execution/` conserve la preuve
reproductible des trois exécutions bornées. Son manifeste couvre le document de
preuve complet, y compris les autorisations de gouvernance, résultats, éléments
de preuve et chaînes d'audit propres à chaque requête.

Le Mission Contract enregistre l'identité et l'empreinte canonique de chaque
entrée autorisée. Une version modifiée du corpus reste bloquée même si une
nouvelle requête est calculée à partir de cette version altérée.

`policies/authorized_specialists_v0_1.json` constitue l'ancrage de confiance
local de l'expérience. Un paquet figé réécrit puis ré-haché reste refusé tant
qu'il ne correspond pas exactement à une entrée de ce registre.
