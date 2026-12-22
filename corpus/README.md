# Legal-text corpus

The exact wording of the laws ClausePath checks, split into small passages
(one article paragraph or one section each). The rules engine still makes every
decision. The corpus is only for showing the law behind a finding and for search.

| File | What it holds |
|---|---|
| `chunks.jsonl` | One passage per line: `id`, `source_id`, `ref`, `title`, `text`, `page`, amendment links |
| `vectors.npy`, `vectors.json` | One embedding per 150-word piece of text, and the model and corpus version they belong to |
| `manifest.json` | Each source's URL, pinned SHA-256, version and passage count |

## How it is built

```bash
pip install -r requirements-corpus.txt
python scripts/build_corpus.py           # download, check hashes, rebuild corpus/
python scripts/build_corpus.py --check   # fail if corpus/ is out of date
```

**The EU PDF needs one manual step.** EUR-Lex answers scripts with a browser check instead
of the file. Open the [EUR-Lex PDF](https://eur-lex.europa.eu/eli/reg/2024/1689/2026-07-27/eng/pdf)
in a browser and save it as `.cache/corpus/eu-aia.pdf` before running the script.
The browser names the download `eli_reg_2024_1689_2026-07-27_EN_TXT.pdf`, so rename it.
The two Sri Lankan PDFs download automatically.

1. Each PDF is kept in `.cache/corpus/` (not committed). Anything that is not a PDF is rejected.
2. Its SHA-256 must match the pinned hash. If the publisher changes the file,
   the build stops so a person can review the new version first.
3. pdfplumber (MIT licence) extracts the text. Page headers, consolidation markers
   and soft hyphens are removed. Sri Lankan section titles are read from the margin notes.
4. Passages from Act No. 22 of 2025 are linked to the PDPA sections they change
   (`amends` / `amended_by`).

After a change to the passages, rebuild the vectors, or the app refuses to start:

```bash
python scripts/download_model.py     # once
python -m scripts.build_vectors      # add --check to compare without writing
```

The app reads only these committed files at run time. pdfplumber is a build tool,
not a runtime dependency.

## Sources and reuse

| id | Document | Version | Reuse |
|---|---|---|---|
| `eu-aia` | Regulation (EU) 2024/1689 (AI Act), [EUR-Lex](https://eur-lex.europa.eu/eli/reg/2024/1689/2026-07-27/eng/pdf) | Consolidated text as at 27 Jul 2026 | © European Union, https://eur-lex.europa.eu. Reuse is allowed provided the source is acknowledged. |
| `lk-pdpa` | Personal Data Protection Act, No. 9 of 2022, [Data Protection Authority](https://www.dpa.gov.lk/acts/Data%20Protection%20Act%20SL%20-%20English%20(2).pdf) | As enacted | Official legislative texts have no copyright protection: Intellectual Property Act, No. 36 of 2003, s.8(b). |
| `lk-pdpa-amd-2025` | Personal Data Protection (Amendment) Act, No. 22 of 2025, [Data Protection Authority](https://www.dpa.gov.lk/acts/22-2025_E_251104_201549%20(1).pdf) | As enacted | As above. |

## Limits

- **Only the Official Journal of the EU is authentic.** The EUR-Lex consolidated
  text is a documentation tool, so a finding links to the official source as well.
- **The PDPA passages are not consolidated.** Sections changed by Act No. 22 of 2025
  keep their 2022 wording and list the amending section in `amended_by`. Read both.
  For example, s.26 (cross-border data flow) was replaced in full by s.10 of the 2025 Act.
- PDF extraction can still miss a word or a line break. Check the official PDF
  (page number in each passage) before relying on the exact wording.
