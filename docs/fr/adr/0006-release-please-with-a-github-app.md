# ADR 0006 – Versions avec release-please et une GitHub App dédiée

- Statut : acceptée (2026-12)
- Contexte : les versions et le journal des modifications doivent suivre les
  Conventional Commits sans étape manuelle. Les pull requests créées avec le
  `GITHUB_TOKEN` du workflow ne déclenchent aucun autre workflow, et les conventions
  interdisent d'utiliser le compte de l'utilisateur pour le robot de publication.
- Décision : `release-please.yml` exécute release-please (mode manifeste, type
  `python`, étiquettes `vX.Y.Z`) avec un jeton d'une GitHub App dédiée (variable
  `RELEASE_APP_CLIENT_ID`, secret `RELEASE_APP_PRIVATE_KEY`).
- Conséquences : la pull request de version passe la CI comme les autres ; l'App a
  besoin des droits d'écriture contenus, pull requests et issues sur ce dépôt ; tant
  qu'elle n'est pas installée, le workflow échoue sans effet.
- Écartées : `GITHUB_TOKEN` (pas de CI sur la pull request de version) ; un jeton
  d'accès personnel (lié au compte de l'utilisateur) ; des versions manuelles (dérive
  de la version et du journal).
