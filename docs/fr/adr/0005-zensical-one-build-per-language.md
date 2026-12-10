# ADR 0005 – Site de documentation avec Zensical, une construction par langue

- Statut : acceptée (2026-12)
- Contexte : les conventions demandent MkDocs Material avec des pages bilingues.
  Zensical, de l'équipe de Material for MkDocs, en est le successeur avec le même
  rendu et sert déjà aux autres projets de l'auteur ; il n'a pas encore de construction
  multilingue.
- Décision : Zensical, avec `docs/en/` (source) construit dans `site/` et `docs/fr/`
  (miroir, mêmes noms de fichiers) construit dans `site/fr/` par
  `scripts/build_docs.py`, tous deux en mode strict ; le sélecteur de langue relie les
  deux sites. Publié sur GitHub Pages par `docs.yml`.
- Conséquences : même outillage que les autres projets de l'auteur ; deux listes de
  navigation à garder alignées (`zensical.toml`, `zensical.fr.toml`).
- Écartées : MkDocs Material avec mkdocs-static-i18n (MkDocs n'est plus développé) ;
  anglais seul (les conventions veulent une documentation bilingue).
