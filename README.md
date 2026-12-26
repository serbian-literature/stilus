# Stilus

Digitalna stilometrijska mreža srpske proze / A digital stylometric network of Serbian prose.

Static reader for a source-grounded, precomputed corpus. All graph and comparison scores are loaded from the computed matrices (full JSON exports are assembled in the reader); the client does not invent, impute, or recalculate similarities.

- `data/works-01.json` through `data/works-38.json`: source and edition metadata, word counts, measurable features, excerpts and annotation coverage
- `data/similarity-meta.json` and `data/proximity/`: indexed active similarity matrices, method metadata and validation diagnostics; `data/descriptive/`: measured textual features and verse-free prose analyses
- `data/metrics.csv`: tabular analysis metrics
- `texts/`: source witnesses where lawful
- `core.js`, `graph.js`, `app.js`: static client

Current analytical release: 378 works by 84 authors, 5,934,962 source words and 5,434,103 analytical words after excluding single-letter tokens. The analysis is exploratory. Similarity neither establishes authorship nor historical influence. Per-work rights, source and editorial information are included in the catalogue. No network requests are necessary to compute edges; historical paintings are credited and loaded from the existing Serbian Literature project gallery.
