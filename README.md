# Stilus

Digitalna stilometrijska mreža srpske proze / A digital stylometric network of Serbian prose.

Static reader for a source-grounded, precomputed corpus. All graph and comparison scores are loaded from the computed matrices (full JSON exports are assembled in the reader); the client does not invent, impute, or recalculate similarities.

- `data/works-01.json` through `data/works-20.json`: source and edition metadata, word counts, measurable features, excerpts and annotation coverage
- `data/similarity-meta.json` and `data/view-*.json`: indexed upper-triangular matrices, method metadata and validation diagnostics
- `data/metrics.csv`: tabular analysis metrics
- `texts/`: source witnesses where lawful
- `core.js`, `graph.js`, `app.js`: static client

The analysis is exploratory. Similarity neither establishes authorship nor historical influence. Per-work rights, source and editorial information are included in the catalogue. No network requests are necessary to compute edges; historical paintings are credited and loaded from the existing Serbian Literature project gallery.
