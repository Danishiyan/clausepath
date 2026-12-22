"""Build the legal-text corpus from the official PDFs.

    python scripts/build_corpus.py            # download (cached), check, extract, write corpus/
    python scripts/build_corpus.py --check    # rebuild in memory and fail if corpus/ is out of date

Steps for every source:
1. Download the official PDF into .cache/corpus/ (not committed). EUR-Lex blocks scripts, so
   the EU PDF is saved there by hand; the script prints the link and the file name.
2. Check its SHA-256 against the pinned value, so a silently changed file is noticed.
3. Extract the text with pdfplumber (MIT licence) and split it into chunks:
   EU AI Act -> one chunk per article paragraph (Art. 3 -> one per definition);
   Sri Lanka PDPA -> one chunk per section, with the margin note as its title.
4. Write corpus/chunks.jsonl (one chunk per line) and corpus/manifest.json.

Only the finished corpus is used at run time; pdfplumber is a build-time tool.
"""

import argparse
import hashlib
import json
import re
import sys
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache" / "corpus"
OUT = ROOT / "corpus"


@dataclass(frozen=True)
class Source:
    id: str  # matches rules/sources.yaml
    url: str
    sha256: str
    version: str
    parser: str
    # Sri Lankan Acts print section titles in the margin: right on odd pages, left on even.
    note_right_x0: float = 392  # a word starting right of this is a margin note (odd pages)
    note_left_x1: float = 208  # a word ending left of this is a margin note (even pages)
    stop_at_schedule: bool = True


SOURCES = [
    Source(
        id="eu-aia",
        url="https://eur-lex.europa.eu/eli/reg/2024/1689/2026-07-27/eng/pdf",
        sha256="1ccd38d1c78482cf2053b70110115adcc5080700acc8bd7bead8cb3579143ccf",
        version="Consolidated text as at 27 Jul 2026 (CELEX 02024R1689-20260727)",
        parser="eu_articles",
    ),
    Source(
        id="lk-pdpa",
        url="https://www.dpa.gov.lk/acts/Data%20Protection%20Act%20SL%20-%20English%20(2).pdf",
        sha256="6fcdf94fe219d9f7cd18c4790a2c6332568c65eb72846790480e65834012ef46",
        version="Act No. 9 of 2022 as enacted (not consolidated with Act No. 22 of 2025)",
        parser="lk_sections",
    ),
    Source(
        id="lk-pdpa-amd-2025",
        url="https://www.dpa.gov.lk/acts/22-2025_E_251104_201549%20(1).pdf",
        sha256="675ec8209637f46e81bab7f8fad12e4b8acae3e1a202120d975534e2f7db2c76",
        version="Amendment Act No. 22 of 2025 as enacted",
        parser="lk_sections",
        note_right_x0=300,  # smaller page size
        note_left_x1=118,
        stop_at_schedule=False,  # its sections amend the Schedules, so keep reading
    ),
]


@dataclass
class Chunk:
    id: str  # e.g. "eu-aia:art50(1)", "lk-pdpa:s26"
    source_id: str
    ref: str  # how a person cites it: "Art. 50(1)", "s.26"
    unit: str  # "article" or "section"
    number: str  # "50", "26", "4a"
    paragraph: str | None
    title: str
    text: str
    page: int  # first page (1-based) in the official PDF
    amended_by: list[str] = field(default_factory=list)
    amends: list[str] = field(default_factory=list)


# --- download + checksum ----------------------------------------------------------


def is_pdf(data: bytes) -> bool:
    return data.startswith(b"%PDF-")


def download(source: Source) -> bytes:
    """Return the PDF bytes, or stop with instructions if the site did not send a PDF.

    EUR-Lex answers scripts with a browser check (HTTP 202 and an empty body). We don't try
    to get around it: a person saves the file from the browser instead.
    """
    request = urllib.request.Request(source.url, headers={"User-Agent": "clausepath-corpus"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:  # noqa: S310 (fixed URLs)
            status, data = response.status, response.read()
    except urllib.error.URLError as error:
        status, data = str(error), b""
    if status != 200 or not is_pdf(data):
        raise SystemExit(
            f"{source.id}: the site did not send a PDF (status: {status}, {len(data)} bytes).\n"
            f"Open this link in a browser: {source.url}\n"
            f"Save the PDF as: {CACHE / source.id}.pdf\nThen run this script again."
        )
    return data


def fetch(source: Source) -> Path:
    """Return the cached PDF, downloading it first if needed. Its hash must match the pin."""
    path = CACHE / f"{source.id}.pdf"
    cached = path.read_bytes() if path.exists() else b""
    data = cached if is_pdf(cached) else download(source)
    digest = hashlib.sha256(data).hexdigest()
    if digest != source.sha256:
        raise SystemExit(
            f"{source.id}: SHA-256 {digest} does not match the pinned value.\n"
            "The PDF is not the pinned version: compare it with the official text, then "
            "update the pinned hash and version on purpose."
        )
    if data is not cached:
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)  # only a checked file is ever cached
    return path


# --- text cleaning ---------------------------------------------------------------

EU_RUNNING_HEADER = re.compile(r"^02024R1689 — EN — .*$")
EU_MARKERS = re.compile(r"[▼►◄]\s*[A-Z]\d*")
SOFT_HYPHEN_BREAK = re.compile("\u00ad\n")


def clean_lines(text: str) -> list[str]:
    text = SOFT_HYPHEN_BREAK.sub("", text).replace("\u00ad", "")
    lines = []
    for line in text.splitlines():
        line = EU_MARKERS.sub("", line).strip()
        if not line or EU_RUNNING_HEADER.match(line):
            continue
        lines.append(line)
    return lines


# A compound word split at a line end: "high- risk" -> "high-risk", but keep "micro- and".
HYPHEN_BREAK = re.compile(r"(?<=\w)- (?=[a-z])(?!(?:and|or)\b)")


def join_paragraph(lines: list[str]) -> str:
    return HYPHEN_BREAK.sub("-", re.sub(r"\s+", " ", " ".join(lines)).strip())


# --- EU AI Act: articles and paragraphs --------------------------------------------

ARTICLE = re.compile(r"^Article (\d+[a-z]?)$")
HEADING = re.compile(r"^(CHAPTER [IVXLC]+|SECTION \d+|ANNEX [IVXLC]+)\b")
PARAGRAPH = re.compile(r"^(\d+[a-z]?)\. (.*)$")
DEFINITION = re.compile(r"^\((\d+[a-z]?)\) (.*)$")


def eu_pages(path: Path) -> list[tuple[int, list[str]]]:
    import pdfplumber

    with pdfplumber.open(path) as pdf:
        return [(i + 1, clean_lines(p.extract_text() or "")) for i, p in enumerate(pdf.pages)]


def split_title(body: list[str]) -> tuple[str, list[str]]:
    """The title is the first line plus any lines that continue it (start in lower case)."""
    title = [body[0]]
    i = 1
    while i < len(body) and body[i][:1].islower() and not PARAGRAPH.match(body[i]):
        title.append(body[i])
        i += 1
    return join_paragraph(title).strip("‘’'"), body[i:]


def strip_trailing_headings(body: list[str]) -> list[str]:
    """Drop chapter/section headings that belong to the next article.

    A heading is "SECTION 2" followed by its title on the next one or two lines.
    """
    for i in range(max(len(body) - 4, 0), len(body)):
        if HEADING.match(body[i]):
            body = body[:i]
            break
    while body and body[-1].isupper():
        body = body[:-1]
    return body


# A footnote marker left at the end of a paragraph: "... research and development. 1".
FOOTNOTE_MARK = re.compile(r"(?<=\.) \d$")


def parse_eu_articles(source: Source, path: Path) -> list[Chunk]:
    articles: list[tuple[str, int, list[str]]] = []
    current: tuple[str, int, list[str]] | None = None
    for page, lines in eu_pages(path):
        for line in lines:
            if re.match(r"^ANNEX I$", line):
                current = None
                break
            match = ARTICLE.match(line)
            if match:
                current = (match.group(1), page, [])
                articles.append(current)
            elif current is not None:
                current[2].append(line)
        else:
            continue
        break

    chunks: list[Chunk] = []
    for number, page, body in articles:
        title, rest = split_title(strip_trailing_headings(body))
        splitter = DEFINITION if number == "3" else PARAGRAPH
        parts: list[tuple[str | None, list[str]]] = []
        for line in rest:
            match = splitter.match(line)
            if match:
                parts.append((match.group(1), [match.group(2)]))
            elif parts:
                parts[-1][1].append(line)
            else:
                parts.append((None, [line]))
        # A title's last word can wrap to its own line ("... Intelligence / Board").
        if len(parts) > 1 and parts[0][0] is None and len(parts[0][1]) == 1:
            if re.fullmatch(r"[A-Z][a-z]+", parts[0][1][0]):
                title = f"{title} {parts.pop(0)[1][0]}"
        # Art. 3 starts with an introductory sentence before definition (1); keep it whole.
        for paragraph, lines in parts:
            ref = f"Art. {number}" + (f"({paragraph})" if paragraph else "")
            cid = f"{source.id}:art{number}" + (f"({paragraph})" if paragraph else "")
            if any(c.id == cid for c in chunks):
                cid += f"#{len(chunks)}"
            chunks.append(
                Chunk(
                    id=cid,
                    source_id=source.id,
                    ref=ref,
                    unit="article",
                    number=number,
                    paragraph=paragraph,
                    title=title,
                    text=FOOTNOTE_MARK.sub("", join_paragraph(lines)),
                    page=page,
                )
            )
    return chunks


# --- Sri Lanka Acts: sections, margin notes as titles ------------------------------

SECTION = re.compile(r"^(\d+[A-Z]?)\. (.*)$")
# Running page headers such as "6 Personal Data Protection Act, No. 9 of 2022".
LK_RUNNING = re.compile(
    r"^(\d+ )?Personal Data Protection(?: \(Amendment\))?(?: Act, No\. \d+ of 20\d\d)?( \d+)?$"
    r"|^(\d+ )?Act, No\. \d+ of 20\d\d( \d+)?$"
)
# A schedule's reference line, printed just above its heading: "(Section 5 (a))".
SCHEDULE_REF = re.compile(r"^\[?\(?Sections? [\d ()a-z,and]+\)?\]?$")


INNER_NOTE_SIZE = (7.5, 8.5)  # margin notes are 8 pt, body text is 10 pt
# The 2025 PDF puts a gap after the joined letters fi and fl: "speci\ufb01 ed".
LIGATURE_GAP = re.compile(r"([\ufb01\ufb02]) (?=[a-z])")


def font_size(word: dict) -> float:
    """The largest letter in the word, so small capitals ("1A") don't look like a note."""
    return max(char["size"] for char in word["chars"])


def lk_pages(
    path: Path, right_x0: float = 392, left_x1: float = 208
) -> list[tuple[int, list[tuple[float, str]], list[tuple[float, str]]]]:
    """Per page: body lines and margin-note lines, each with its vertical position.

    The margin notes sit on the right on odd pages and on the left on even pages.
    """
    import pdfplumber

    pages = []
    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages):
            found = page.extract_words(expand_ligatures=False, return_chars=True)
            # Below 6 pt is the printer's imprint, never legal text.
            words = [w for w in found if w["top"] > 60 and font_size(w) > 6]
            if not words:
                pages.append((i + 1, [], []))
                continue
            notes_right = i % 2 == 1
            body_words, note_words, inner_words = [], [], []
            for w in words:
                is_note = w["x0"] > right_x0 if notes_right else w["x1"] < left_x1
                if is_note:
                    note_words.append(w)
                elif INNER_NOTE_SIZE[0] < font_size(w) < INNER_NOTE_SIZE[1]:
                    inner_words.append(w)
                else:
                    body_words.append(w)
            body = attach_inner_notes(to_lines(body_words), to_lines(inner_words))
            pages.append((i + 1, body, to_lines(note_words)))
    return pages


def attach_inner_notes(
    body: list[tuple[float, str]], inner: list[tuple[float, str]]
) -> list[tuple[float, str]]:
    """Put a quoted section's own margin note before its first line, not in mid-sentence.

    An amending Act quotes whole new sections, and prints their margin notes inside the
    body column in the small note font. Small print next to no body line is dropped.
    """
    for top, note in note_blocks(inner):
        for i, (line_top, line) in enumerate(body):
            if abs(line_top - top) < 5:
                body[i] = (line_top, f"{note} {line}")
                break
    return body


def to_lines(words: list[dict]) -> list[tuple[float, str]]:
    rows: list[list[dict]] = []
    for w in sorted(words, key=lambda w: (round(w["top"]), w["x0"])):
        if rows and abs(rows[-1][0]["top"] - w["top"]) < 3:
            rows[-1].append(w)
        else:
            rows.append([w])
    lines = []
    for row in rows:
        text = " ".join(w["text"] for w in sorted(row, key=lambda w: w["x0"]))
        text = LIGATURE_GAP.sub(r"\1", text.replace("\u00ad", ""))
        text = text.replace("\ufb01", "fi").replace("\ufb02", "fl")
        lines.append((row[0]["top"], text))
    return lines


def note_blocks(
    notes: list[tuple[float, str]], starts: list[float] = ()
) -> list[tuple[float, str]]:
    """Group margin-note lines that sit close together into one title each.

    A note line level with the start of a section always begins a new title, because
    notes for short sections can run into each other.
    """
    blocks: list[list[tuple[float, str]]] = []
    for top, text in notes:
        # Amendment notes can sit back to back, so a new "Amendment of ..." line starts a block.
        fresh = re.match(r"^(Amendment|Replacement|Insertion|Repeal) of", text)
        level = any(abs(top - start) < 4 for start in starts)
        if blocks and top - blocks[-1][-1][0] < 16 and not fresh and not level:
            blocks[-1].append((top, text))
        else:
            blocks.append([(top, text)])
    return [(b[0][0], join_paragraph([t for _, t in b])) for b in blocks]


def parse_lk_sections(source: Source, path: Path) -> list[Chunk]:
    sections: list[dict] = []
    expected = 1
    stopped = False
    for page, body, notes in lk_pages(path, source.note_right_x0, source.note_left_x1):
        if stopped:
            break
        starts = [top for top, line in body if SECTION.match(line)]
        titles = note_blocks(notes, starts)
        for top, line in body:
            if LK_RUNNING.match(line) or re.fullmatch(r"\d+", line) or SCHEDULE_REF.match(line):
                continue
            if source.stop_at_schedule and re.match(r"^SCHEDULE [IVX]+$", line):
                stopped = True
                break
            match = SECTION.match(line)
            number = match.group(1) if match else None
            if number and int(re.match(r"\d+", number).group()) == expected:
                # The margin note nearest this line (within a few lines) is the section title.
                near = sorted(
                    (t for t in titles if abs(t[0] - top) < 30), key=lambda t: abs(t[0] - top)
                )
                sections.append(
                    {
                        "number": number,
                        "page": page,
                        "title": near[0][1] if near else "",
                        "lines": [match.group(2)],
                    }
                )
                expected += 1
            elif sections:
                if re.match(r"^PART [IVX]+$", line) or line.isupper():
                    continue
                sections[-1]["lines"].append(line)
    chunks = []
    for s in sections:
        text = join_paragraph(s["lines"])
        chunks.append(
            Chunk(
                id=f"{source.id}:s{s['number']}",
                source_id=source.id,
                ref=f"s.{s['number']}",
                unit="section",
                number=s["number"],
                paragraph=None,
                title=s["title"],
                text=text,
                page=s["page"],
            )
        )
    return chunks


AMENDS = re.compile(r"[Ss]ections? (\d+[A-Z]?)(?:,? (?:and )?(\d+[A-Z]?))*")


def link_amendments(chunks: list[Chunk]) -> None:
    """Mark PDPA sections that the 2025 Amendment Act changes, and the reverse link.

    The amendment's margin note names the section it changes ("Replacement of section 26
    of the principal enactment"), so that is read first; the opening words are the fallback.
    """
    pdpa = {c.number: c for c in chunks if c.source_id == "lk-pdpa"}
    for c in chunks:
        if c.source_id != "lk-pdpa-amd-2025":
            continue
        head = c.title if "principal enactment" in c.title else c.text.split("principal")[0]
        for number in re.findall(r"\d+[A-Z]?", " ".join(m.group(0) for m in AMENDS.finditer(head))):
            if number in pdpa and number not in c.amends:
                c.amends.append(number)
                pdpa[number].amended_by.append(c.id)


# --- build ---------------------------------------------------------------------------

PARSERS = {"eu_articles": parse_eu_articles, "lk_sections": parse_lk_sections}


def build() -> tuple[list[Chunk], dict]:
    import pdfplumber

    chunks: list[Chunk] = []
    for source in SOURCES:
        chunks += PARSERS[source.parser](source, fetch(source))
    link_amendments(chunks)
    manifest = {
        "built_with": f"pdfplumber {pdfplumber.__version__}",
        "sources": [
            {
                "id": s.id,
                "url": s.url,
                "sha256": s.sha256,
                "version": s.version,
                "chunks": sum(c.source_id == s.id for c in chunks),
            }
            for s in SOURCES
        ],
        "total_chunks": len(chunks),
    }
    return chunks, manifest


def serialise(chunks: list[Chunk], manifest: dict) -> tuple[str, str]:
    lines = "".join(json.dumps(asdict(c), ensure_ascii=False) + "\n" for c in chunks)
    return lines, json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="fail if corpus/ is out of date")
    args = parser.parse_args()
    chunks, manifest = build()
    lines, manifest_text = serialise(chunks, manifest)
    if args.check:
        same = (OUT / "chunks.jsonl").read_text(encoding="utf-8") == lines
        same &= (OUT / "manifest.json").read_text(encoding="utf-8") == manifest_text
        print("corpus is up to date" if same else "corpus is OUT OF DATE: run build_corpus.py")
        return 0 if same else 1
    OUT.mkdir(exist_ok=True)
    (OUT / "chunks.jsonl").write_text(lines, encoding="utf-8")
    (OUT / "manifest.json").write_text(manifest_text, encoding="utf-8")
    print(f"wrote {len(chunks)} chunks")
    for s in manifest["sources"]:
        print(f"  {s['id']}: {s['chunks']} chunks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
