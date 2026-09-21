# Frontières de sécurité — Ruche v0.1

- HMAC-SHA256 authentifie les messages avec des secrets partagés locaux.
- Les clés incluses sont exclusivement des clés de démonstration et ne doivent jamais être utilisées professionnellement.
- SHA-256 rend l’altération détectable mais ne chiffre pas les messages.
- Le journal et les résultats contiennent les charges utiles en clair.
- L’interruption reste coopérative dans les handlers et vérificateurs.
- La topologie est linéaire et figée ; aucun routage dynamique n’est autorisé.
- Aucune donnée non fiable ne doit être présentée comme fait : seules les entrées `CORROBORATED` rejoignent la section des faits.
- La Ruche n’accède ni au réseau ni à un service externe.
