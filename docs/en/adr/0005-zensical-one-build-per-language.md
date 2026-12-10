# ADR 0005 – Documentation site with Zensical, one build per language

- Status: accepted (2026-12)
- Context: the conventions ask for MkDocs Material with bilingual pages. Zensical, from
  the Material for MkDocs team, is its successor with the same look and is used by the
  author's other projects; it has no multilingual build yet.
- Decision: Zensical, with `docs/en/` (source) built to `site/` and `docs/fr/` (mirror,
  same file names) built to `site/fr/` by `scripts/build_docs.py`, both strict; the
  language selector links the two sites. Published on GitHub Pages by `docs.yml`.
- Consequences: same tooling as the author's other projects; two navigation lists to
  keep in step (`zensical.toml`, `zensical.fr.toml`).
- Rejected: MkDocs Material with mkdocs-static-i18n (MkDocs is no longer developed);
  English only (the conventions want bilingual docs).
