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
- [x] Run small API experiments, full indexes and all 150 benchmark cases (110 indexed pages, 22 topics, 0 benchmark errors).
- [x] Collect checkpoint evidence and bootstrap confidence intervals; report actual results and remaining human review.
- [x] Verify submission artifacts, secret exclusion from the branch history, untouched tests/questions and commit trailers.

## Review ledger

Independent read-only review covered 8e098e0..59a7047. Six important issues were reproduced in `tools/check_edge_cases.py`: code-fence terminators, oversized prose, multiple API-call seeds, hybrid passage retention, index-cost writer concurrency and partially initialized LLM cache. All six were fixed in df26199.

Ruling: the review's two minor findings were promoted because malformed numeric scores can terminate a benchmark and current-model labels can misrepresent saved results. Both received failing regression checks and fixes. The full final suite after fixes passed 28/28; no supplied tests were edited.

Ruling: use the shared content cache for rebuilding notes/triples instead of trusting model-agnostic intermediate files. This preserves full index cost accounting after smoke tests and permits safe prompt/model changes; every rebuild still reparses all cached responses.

The review did not assess live build completeness, answer quality or optional embeddings. Live artifacts and answer evidence are checked separately below; embeddings are not enabled in this run. No further independent re-review is required after the reproductions passed.

## Final evidence and handoff

- 20 course tests plus 9 supplemental regression checks passed. No files under `tests/` or `data/questions.json` changed.
- Full benchmark: 150 unique system/question pairs, 25 per system, 0 runtime errors. Accuracy: closed_book 38%, flat 96%, agentic 96%, wiki 82%, graph 90%, hybrid 96%.
- Both complete index cost records are present; corpus has 110 pages. Wiki: 22 topics; graph: 1,451 nodes / 4,148 edges.
- The default controller did not naturally use follow_links. A separately labeled experiment with `gpt-4.1` and the original algorithm/prompt produced search → open_page → follow_links → answer. Its rows were never mixed with the benchmark.
- The five-answer inspection in REPORT.md was performed with AI assistance; the learner must verify and take responsibility for the analysis before individual submission.
- The key was moved out of the tracked example into ignored `.env`. Current tracked files and reachable commit history of main/origin/main do not contain the current key. No co-author trailer was added.
- Ruling: preserve the user's GitHub remote and make local commits only. The personal repository's current name differs from SUBMISSION.md; renaming/publishing remains a user-facing submission step, rather than an unrequested remote mutation.
