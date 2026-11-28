# AXIOM AVASO Billing 0.1.0

Statut : `NON_PRODUCTION / NO_LIVE_BILLING`

Premier modèle métier dédié de Mission Control. Il transforme une demande AVASO
en langage naturel en Mission Contract et Case File bornés, puis fournit sa
propre politique Prompty, sa propre Ruche et ses propres agents.

Le modèle reste strictement local et en lecture seule. Il ne lit pas Mail à ce
stade, ne crée pas de facture, ne modifie aucun registre et ne publie rien. Une
donnée de facturation absente ou ambiguë reste `NEEDS_INPUT` ou `REVIEW`.

Une FET admissible doit être corroborée et lier exactement son identifiant, sa
période, une date réelle, un montant positif, un tarif positif, une source de
tarif et un statut de tarification `VERIFIED`. Les clés HMAC de la Ruche AVASO
sont générées à chaque construction du registre et ne sont jamais codées en dur.

Le profil `AVASO_BILLING_V0_1` ne réutilise aucun profil, Blueprint ou agent
d'un autre domaine.
