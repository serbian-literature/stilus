# Stilus — textual witness dossiers

Each analysis is tied to an exact processed witness in `data/philology.json`. One entry for each of the 200 current work IDs is matched by `recordId = stilus:<id>`; identity is not inferred from title or author. The central shared view is `/philology/#stilus/<id>`, and the existing work and hosted-text routes use the same schema and component.

- `versionId` identifies the actual UTF-8 TXT file (SHA-256, including its final newline).
- `sourceTextVersionId` identifies the cleaned pre-transliteration source text, without the final newline. This is not a hash of the printed book or original web page.
- `analysisVersionId` identifies the exact pre-tokenization computational input after the documented script conversion. The analysis is dated 2026-12-25, version `stilus-pilot-1.0`.
- Only the 63 openly hosted analysis witnesses receive level I; 137 source-linked records have no level I–IV. The limited hash and encoding checks do not constitute level II, collation, expert review, or a completeness claim.
- `data/philology-report.json` gives the actual technical coverage and priority queue.
- The reader retains exact text bytes and paragraph anchors; hosted TXT is checked against the recorded version when opened. If it differs, its prior analysis is marked stale and the new current reading gets no inherited review.

When adding a new analysed work, update the work shard, analysis manifest, and dossier array atomically. Capture source metadata and rights; do not use title matches or assign higher grades without explicit evidence. Save old exact versions and hashes, check current/previous distinctness, and recompute the analysis. An as-yet-unregistered work opens a conservative local dossier with status undetermined; publishing the corresponding central record is required. The shared card and report-error service are managed in the main portal. No recipient or credential belongs in this repository.
