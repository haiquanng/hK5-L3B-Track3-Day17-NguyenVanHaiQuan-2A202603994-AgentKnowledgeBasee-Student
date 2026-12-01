# Lab completion plan

**Goal:** Complete the existing lab implementation, validate it, run the benchmark and record reproducible results.

**Spec:** README.md, Rubric.md, SUBMISSION.md and the existing offline tests.

**Architecture:** Keep the provided six systems, common generator and cached LLM client. Implement the documented interfaces in place, preserving the corpus and supplied tests.

**Constraints:** Python 3.11+, no credentials in tracked files, no edits to tests or questions, no hard-coded retrieval answers, no co-author trailers. Commit each verified component. No push requested.

**Review focus:** Malformed model JSON; empty documents/rankings; code-fence preservation; graph edge provenance and hubs; accounting and resumable indexing.

- [x] Configure OpenAI and establish the offline baseline (16 failed, 4 passed before implementation; live smoke successful).
- [x] Part 2: heading chunks, BM25 and RRF; run chunk/retrieval tests; commit.
- [x] Part 3: robust judge and bounded retrieval loop; run agentic tests; commit.
- [x] Part 4: notes, duplicates and compilation; run wiki tests; commit.
- [x] Part 5: deterministic, LLM, derived and optional similar edges; run graph construction tests; commit.
- [x] Parts 6–7: GraphRAG and metrics; run the entire offline suite; commit (20/20 supplied tests).
- [ ] Run small API experiments, full indexes and all 150 benchmark cases.
- [ ] Collect checkpoint evidence and bootstrap confidence intervals; report actual results and remaining human review; commit.
- [ ] Verify submission artifacts, secret exclusion, untouched tests/questions and commit trailers.

## Review ledger

Independent read-only review covered 8e098e0..59a7047. Six important issues were reproduced in `tools/check_edge_cases.py`: code-fence terminators, oversized prose, multiple API-call seeds, hybrid passage retention, index-cost writer concurrency and partially initialized LLM cache. All six were fixed in df26199.

Ruling: the review's two minor findings were promoted because malformed numeric scores can terminate a benchmark and current-model labels can misrepresent saved results. Both received failing regression checks and fixes. The full final suite after fixes passed 28/28; no supplied tests were edited.

Ruling: use the shared content cache for rebuilding notes/triples instead of trusting model-agnostic intermediate files. This preserves full index cost accounting after smoke tests and permits safe prompt/model changes; every rebuild still reparses all cached responses.

The review did not assess live build completeness, answer quality or optional embeddings. Live artifacts and answer evidence are checked separately below; embeddings are not enabled in this run. No further independent re-review is required after the reproductions passed.
