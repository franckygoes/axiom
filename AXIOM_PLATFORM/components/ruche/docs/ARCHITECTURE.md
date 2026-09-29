# Architecture — Ruche v0.1

## Invariants

1. Un agent doit posséder un Blueprint enregistré.
2. L’instance doit déclarer exactement l’identité du Blueprint.
3. Chaque traitement agentique passe par Prompt Kernel puis Agent Core.
4. Une action Agent Core est vérifiée avant émission du message suivant.
5. L’émetteur et le destinataire doivent partager une route explicitement autorisée.
6. Le type de message doit être émis et accepté par les deux Blueprints.
7. Chaque message porte le digest du Blueprint émetteur.
8. Chaque message est chaîné par SHA-256 et authentifié par HMAC-SHA256.
9. L’interruption globale est transmise à tous les Agent Core.
10. Toute violation arrête la Ruche sans publication.
11. Une politique lie explicitement le profil de mission, le contrat d'entrée et le type du premier message.
12. Le pipeline déclaré doit correspondre exactement au registre d'agents actif.
13. Un plan lié à un profil ne peut pas être réutilisé sous une autre politique de profil.

## Séparation des responsabilités

| Composant | Responsabilité |
|---|---|
| Blueprint Registry | identité, version, mission, contrats, fabrique |
| Prompt Kernel | paquet de tâche et guardrails de chaque agent |
| Agent Core | action bornée, vérification, interruption, audit |
| Direct Message Ledger | route, intégrité, authentification, chaîne |
| Hive | séquencement technique et arrêt sûr |
| Agents | transformations métier déterministes spécialisées |

Le Hive n’analyse pas les signaux à la place des agents. Il ne joue donc pas le rôle d’un intermédiaire cognitif opaque.
