# ADR 0004 – Réglages dans un fichier TOML

- Statut : acceptée (2026-12)
- Contexte : les simmeurs règlent les forces au ressenti et n'ont pas l'habitude des
  variables d'environnement (le choix par défaut des conventions) ; la version Rust et
  son application de réglages doivent lire les mêmes réglages.
- Décision : un `config.toml` commenté dans `%APPDATA%\qfeel`, écrit par
  `qfeel --init-config` à partir du `default_config.toml` embarqué, qui est aussi la
  source unique des valeurs par défaut. Le fichier de l'utilisateur ne remplace que les
  réglages qu'il contient ; un réglage inconnu, un mauvais type ou une valeur hors
  limites arrêtent qfeel avec un message qui nomme le réglage.
- Conséquences : régler ne demande ni code ni ligne de commande avancée ; TOML est lu
  par la bibliothèque standard (`tomllib`) et par Rust ; déclaré comme exception du
  projet dans `AGENTS.md`.
- Écartées : variables d'environnement (peu pratiques pour un outil de bureau) ; JSON
  (pas de commentaires) ; INI (pas de types).
