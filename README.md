# Fitness Evidence Studio

A research and drafting workbench built on the original Fitness RAG prototype.
The default English workspace turns a fitness question into a source-linked draft,
five-card carousel script, review checklist, and exportable text pack. The Chinese
workspace retains the local textbook and Xiaohongshu workflows.

> This is a coursework prototype built from synthetic model-generated text. It is
> not a medical fact-checker and must not be used for health decisions.

## Try the Xiaohongshu workflow offline

Run this from the repository root with Python 3.12. No package installation,
model download, API key or social account is needed.

```sh
python -X utf8 scripts/demo_offline.py
```

The [demo](scripts/demo_offline.py) starts with two fictional cards about
logging rest periods. Both point to the same topic. The real normaliser keeps
one, the query planner generates two searches, and a fixture supplies overlapping
results. The evidence is deliberately weak so you can see the review flags.

```text
Unique topics: 1
Query: resistance training systematic review meta-analysis
Query: resistance training guideline consensus randomized trial
Unique sources: 2
Review flag: Fewer than three usable web sources were found.
Review flag: Fewer than two authoritative or academic sources were found.
Export before approval: blocked
Export after simulated approval (sample copy only):
```

The remaining output is a Chinese text pack with a caption, hashtags, five
numbered cards and a source list. The demo simulates approval inside a temporary
directory. It cannot read your draft history or post to an account.

## From a topic to a reviewed post

| Step | What happens in the application | Where to inspect it |
| --- | --- | --- |
| Discover | A user starts the collector. It reads visible cards, normalises links and saves topic candidates locally. | [Collector](fitness_rag/xiaohongshu.py) |
| Research | A selected topic becomes two academic queries. The service removes duplicate URLs, checks relevance and flags thin evidence. | [PubMed and Crossref](fitness_rag/evidence.py), [ranking](fitness_rag/research.py) |
| Draft | A template or optional language model prepares a caption and five cards. Citation markers are checked against the selected sources. | [Draft generation](fitness_rag/content.py) |
| Review and export | A reviewer opens the sources and acknowledges review. Export is blocked until approval. The author publishes separately. | [API](app.py), [export](fitness_rag/drafts.py), [tests](tests/test_portfolio_demo.py) |

### What the retrieval benchmark measures

On **300 held-out synthetic queries**, the 512-dimensional BGE model retrieved
a matching topic pair in its top three results **83.67%** of the time, compared
with **80.67%** for TF-IDF. The 2,700 indexed records and 300 queries share
no normalised claim text. These scores describe retrieval on the synthetic
collection. The drafting workflow uses external research links for citations.

[Full comparison including MRR and nDCG@3](#reproduced-evaluation) ·
[Saved metrics](artifacts/evaluation_metrics.json) ·
[Dataset design](DATASET_CARD.md) · [Run the web app](#quick-start)

## Agent workflow

Open `/` or `/en` for the English workbench and `/zh` for the Chinese workspace.
**Community Questions** loads public posts from the Mastodon fitness and strength
training hashtag timelines when opened or refreshed. English-language posts with
question marks appear as possible topics. Open the original post and enter your
own question. The original link is stored with the draft as topic provenance.
The workbench uses academic search for citations.

```text
editorial question -> two planned PubMed/Crossref searches -> deduplicate + topic relevance
      -> source-tier ranking
      -> research packet
      -> template or LLM draft -> citation checks -> human review
      -> approval -> text export
```

The research path uses the free PubMed E-utilities and Crossref REST API by
default; no research API key is required. Without a content-model key, the
application still produces a deterministic, reviewable template. Set
`CONTENT_API_KEY` or `DEEPSEEK_API_KEY` to enable LLM drafting. Brave remains an
explicit opt-in fallback through `RESEARCH_PROVIDER=brave` plus your own key.

The current integration uses PubMed abstracts and Crossref metadata as research
leads. Reviewers must open the original URLs before approval; excerpts are not
treated as complete papers. Runtime drafts are stored under the ignored `runtime/`
directory. Queries with a known ambiguity, such as fasted cardio, also require
every retained source to match the defining topic concepts before drafting.

## Read-only Xiaohongshu trend collector

The optional collector opens a visible local Chrome window and reads a small number
of public search-result cards from the rendered page. It does not call private
mobile APIs, intercept network traffic, bypass verification, or like, follow,
comment, message, or publish. It stops if Xiaohongshu requests login or presents a
risk-control challenge. The local browser profile and SQLite trend database stay
under the ignored `runtime/` directory.

First, open a reusable local browser profile and scan the login QR code yourself:

```powershell
python scripts\xiaohongshu_login.py
```

For the most stable demo path, collect up to 20 fitness-related cards from the
public personalized home feed:

```powershell
python scripts\xiaohongshu_collect.py --home-fitness --limit 20
```

Keyword mode is also available, but Xiaohongshu's search page may return no cards
when its public web UI changes:

```powershell
python scripts\xiaohongshu_collect.py "空腹有氧" --limit 20
```

The collector has a hard cap of 30 notes and five scrolls per run. Home-feed mode
labels its records `首页健身筛选`; it does not claim they are exact search results.
The website's
`Local Xiaohongshu Trend Radar` reads those saved cards; it never launches a
background collector from the server.

## Private textbook OCR pilot

Private, legally obtained reference books can be evaluated as a separate local
corpus. Raw PDFs, OCR text, and any resulting index stay under ignored `runtime/`
paths and are not part of the public repository. Install the optional local OCR
dependencies, then run a representative-page pilot:

```powershell
pip install -r requirements-ocr.txt
python scripts\ocr_pilot.py --source "C:\path\to\book.pdf" --source-id book_edition --sample-count 20
```

The report separates OCR readability from RAG eligibility. It records page-type and
layout warnings, excludes image-only and reference pages, and routes tables and
split layouts for manual review. No sampled page is auto-ingested: terminology,
reading order, tables, and citations must be verified before a book can enter the
textbook layer of the RAG corpus.

Selected sections can then be extracted into a separate local staging corpus. Every
chunk retains the book, section, PDF page, printed page, and review status. The
private index is separate from the 2,700-record synthetic benchmark and remains
under ignored `runtime/private_corpus/` paths:

```powershell
python scripts\extract_private_textbook.py --source "C:\path\to\book.pdf" --source-id book_section --title "Book title" --section-id section_name --section-title "Section title" --start-page 10 --end-page 20 --printed-page-offset 5
python scripts\build_private_textbook_index.py --source-id book_section
python scripts\evaluate_private_textbook_retrieval.py
```

The staged index is retrieval-only until its OCR terminology and reconstructed page
order have been reviewed. Table-heavy pages are excluded from this first text index.
The app exposes the measured-better staging retriever at
`GET /api/private-library/search?q=...`; it returns local excerpts with printed-page
citations and never sends book text to the web research or cloud content model.
The review queue records explicit approve/reject decisions in an ignored local
SQLite database. Source-page previews are rendered only from PDFs registered in
the local source registry. The approved index builder refuses to run until at
least one chunk has been human-approved:

```powershell
python scripts\configure_private_source_registry.py --source "book_section=C:\path\to\book.pdf"
python scripts\build_approved_private_textbook_index.py
```

## Legacy RAG architecture

```text
claim -> BAAI/bge-small-zh-v1.5 -> ChromaDB cosine top-3
      -> expert-label aggregation -> extractive synthetic rebuttal
                                  -> optional DeepSeek synthesis
```

The application runs without an API key in conservative offline extractive mode.
If `DEEPSEEK_API_KEY` is present, it can synthesize a response using only the
retrieved context.

## Reproduced evaluation

The repository includes 3,000 synthetic records. Split v2 indexes 2,700 and holds
out 300 queries, stratifies by unordered topic pair, and keeps identical normalized
rumor text on only one side of the split.

<!-- FINAL_METRICS_START -->
| Metric | Dense BGE | TF-IDF | Absolute gain |
|---|---:|---:|---:|
| Topic-pair Precision@3 | 0.6256 | 0.5833 | +0.0423 |
| Topic-pair Recall@3 | 0.0458 | 0.0424 | +0.0034 |
| Topic-pair Hit@3 | 83.67% | 80.67% | +3.00 pp |
| MRR | 0.7383 | 0.6939 | +0.0444 |
| Expert-label Hit@3 | 85.00% | 82.00% | +3.00 pp |
| nDCG@3 | 0.6337 | 0.5890 | +0.0447 |
<!-- FINAL_METRICS_END -->

The labels and text are synthetic. These values measure topic-pair retrieval—not
medical correctness or answer quality. See `PROJECT_EVIDENCE.md` and
`artifacts/evaluation_metrics.json` for the complete configuration and caveats.

## Quick start

Python 3.12 is the verified runtime.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python scripts\build_knowledge_base.py
python scripts\evaluate_retrieval.py
uvicorn app:app --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000>.

For optional DeepSeek synthesis, copy `.env.example` for reference and set the
environment variable in your shell. The application does not automatically load
`.env` files.

```powershell
$env:DEEPSEEK_API_KEY = "your-own-key"
```

Do not paste keys into source files or browser JavaScript. With the server running,
open the homepage and use **Create a sourced draft**. The API endpoints are:

- `GET /api/community/questions`: load possible community topics and report unavailable feeds
- `POST /api/content/drafts`: create a draft with `language` (`en` or `zh`) and optional HTTPS `community_source_url`. Requests without a language use the legacy Chinese default.
- `GET /api/content/drafts/{id}`: inspect a persisted draft
- `POST /api/content/drafts/{id}/approve`: acknowledge source review
- `GET /api/content/drafts/{id}/export`: export the text pack
- `GET /api/trends?keyword=空腹有氧`: inspect locally collected public cards

For a longer walkthrough with a configured index and local sources, see
[the interactive demo](PORTFOLIO_DEMO.md).

## Verification

The core tests run with `requirements-ci.txt`. Two integration tests also
require the full dependencies and a local vector store built in [Quick start](#quick-start).

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
python scripts\check_release.py
```

The unit tests check dataset size, complete/disjoint split coverage, absence of
normalized-rumor leakage, index membership when a local vector store exists, the
stored evaluation design, and an offline analysis smoke test.

## Repository contents

- `fitness_mock_3000.jsonl`: synthetic dataset
- `fitness_rag/`: configuration, data splitting, and RAG service
- `scripts/`: index builder, evaluator, and release guard
- `web/`: browser interface
- `fitness_rag/evidence.py`: free PubMed and Crossref adapters
- `fitness_rag/research.py`: provider selection, source policy, and research plan
- `fitness_rag/xiaohongshu.py`: bounded visible-browser trend collector and local store
- `fitness_rag/content.py`: grounded content drafting and citation checks
- `fitness_rag/drafts.py`: local draft, approval, and export state
- `tests/`: unit and integration checks
- `artifacts/`: fixed split and measured retrieval results
- `DATASET_CARD.md`: provenance and limitations
- `PROJECT_EVIDENCE.md`: portfolio claim-to-proof map

The original coursework folder also contained a virtual environment, multiple
vector stores, demo videos, submission packages, credential material, and
third-party PDFs. None of those files are part of this repository.

## Limitations

- No human-validated medical knowledge base or clinical evaluation
- No labeled answer-quality evaluation
- No calibrated out-of-domain rejection threshold
- Expert routing is a majority vote over retrieved synthetic metadata
- Optional DeepSeek generation has not been benchmarked for quality, cost, or latency
- Synthetic expert labels are imbalanced
- Academic excerpts/metadata are discovery evidence and require original-page review
- Xiaohongshu DOM selectors may change and require maintenance
- Trend cards describe popularity/positioning, not scientific evidence
- No unattended social-media publishing or analytics integration

## License

MIT. See `LICENSE`.
