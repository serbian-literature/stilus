# Lexical donor measures and corpus coverage, 28 December 2026

This descriptive release analyses reading-source texts present in the public Serbian Literature catalogue at retrieval, without adding any text or translation to the collections. It preserves the earlier Stilus V2 analysis files and does not recompute the similarity model from stylistic origin counts.

## Source coverage
- Theoria: all 485 catalogue originals, retaining the original language when it is available; the identified historical translation is separately labelled.
- Drama: 144 available originals, 13 bibliographic records not measured.
- Vita: all 219 available reading texts, including multipart editions.
- Fabula: 224 reading texts, 155 prior exact-source V2 analyses whose reading text is not hosted; four bibliographic/linked-only records lack measurable text.
- Poesia: 1,602 catalogue poems, 1,706 source witnesses, including variants and partial witnesses. The structured reader-line SHA-256 is independently calculated; the declared downloadable TXT SHA-256 is retained separately and compared when both coincide. No heading, source or meaning text is silently replaced.
- Acta: 60 available originals, 187 source-only records.
- Epistulae: 2,892 local original/historical witnesses, 693 bibliographic records. Source patches were applied using the same exact previous-hash gate as the browser; the 3,585 catalogue IDs were unique.
- Gens: 6,720 available songs, prose and short forms, 607 linked-only catalogue records. Known fragments are marked. Collectors and singers are not counted as authors. Anonymous texts are measured for the corpus/work view only.

The 12,605 witnesses resolve to 11,997 conservatively grouped work IDs; existing verified canonical groups and same-author identical-text cross-section identities are preserved. 551 groups by published author's normalized name are used for author rankings, not as an authority-controlled person count. Unlike exact hash equality across the same author, name similarity is not evidence of identical works.

## Dictionary and procedure
Input: English Wiktionary Serbo-Croatian entries (1 October 2026 dump), extracted by Wiktextract, made available by Kaikki.org: https://kaikki.org/dictionary/Serbo-Croatian/index.html. The extracted dictionary and attributed word-form list are available under Wiktionary's CC BY-SA and GFDL licences. Each matched form contains originating English Wiktionary headword(s) in `dictionary.json`; their articles can be inspected at https://en.wiktionary.org/wiki/{headword}#Serbo-Croatian.

1. Candidate donor is the immediately attested language from an explicit borrowing/learned/adapted-borrowing template, or an explicit immediate “From [language]” etymology. A chain such as Turkish from Persian does not count a token twice. Competing direct donor evidence is ambiguous. Name entries, affixes, punctuation and non-word items are not counted as loans.
2. Normalize case, Serbian Cyrillic and Latin script, and lexical pitch/stress markings. Preserve Serbian ć, č, š, ž and đ. Include only documented headwords, inflections and explicitly referenced variants, not indiscriminately guessed suffixes. A normalized form with competing unclassified or alternate-source lexical evidence is excluded. Regional variants attested in the shared dictionary are included when actually found in the texts.
3. Count exact normalized spelling matches in the Unicode letter-sequence token stream. For old V2 work ledgers, require the exact text SHA-256 and sum of form counts to equal the original complete analysis denominator. These are dictionary matches, not contextual sense annotation. Native homographs missing from the dictionary, non-Serbian quotations and unavailable archaic forms remain potential error sources.
4. Counts by donor are mutually exclusive in the dictionary. No category is inferred for unmatched tokens. Share denominator is all word tokens in eligible Serbian-source texts; non-Serbian sources and historical translations are explicitly excluded. Source corpus totals use one preferred witness per confirmed canonical group, with source/complete/local witnesses preferred, and section totals use a single preferred witness within each section.
5. The advanced graph colours use the exact earlier V2 word-frequency ledgers for its 378 works and 84 author nodes. Author graph values are sums of the existing author profile's work IDs, irrespective of similarity model weighting. Edges remain unchanged.

The lexicon contains 19,126 distinct normalized forms across 11 donor families. This is incomplete and should not be interpreted as the total share of all loanwords, semantic loans or foreign influences. Absence of a match cannot prove native origin.

## Data interface
- `data/lexical-origin/manifest.json`: groups array is ordered; global and section counts are compact vectors [all words, one count per group]. Group totals are weighted by words, not means of work percentages.
- `data/lexical-origin/catalogue.json`: keyed by section:catalogue-id; vector or null if origin measure cannot be assigned. Missing keys indicate unmeasured/unavailable catalogue entries. Do not present missing or null as zero.
- `data/lexical-origin/catalogue-provenance.json`: matching key; [version ID or null, source SHA-256, source format, source role, access status]. For prior analysis-source readings this is the exact earlier analyzed content, not a current reader hash. Poesia hash is the structured reader text including stanza breaks.
- `data/cross-corpus/manifest.json` and its parts contain the descriptive measure rows, provenance and coverage; `coverage-20261228.json` lists records lacking measurable text.
