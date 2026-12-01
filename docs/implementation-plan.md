# Lab completion plan

**Goal:** Complete the existing lab implementation, validate it, run the benchmark and record reproducible results.

**Spec:** README.md, Rubric.md, SUBMISSION.md and the existing offline tests.

**Architecture:** Keep the provided six systems, common generator and cached LLM client. Implement the documented interfaces in place, preserving the corpus and supplied tests.

**Constraints:** Python 3.11+, no credentials in tracked files, no edits to tests or questions, no hard-coded retrieval answers, no co-author trailers. Commit each verified component. No push requested.

**Review focus:** Malformed model JSON; empty documents/rankings; code-fence preservation; graph edge provenance and hubs; accounting and resumable indexing.

- [ ] Configure OpenAI and establish the offline baseline.
- [ ] Part 2: heading chunks, BM25 and RRF; run chunk/retrieval tests; commit.
- [ ] Part 3: robust judge and bounded retrieval loop; run agentic tests; commit.
- [ ] Part 4: notes, duplicates and compilation; run wiki tests; commit.
- [ ] Part 5: deterministic, LLM, derived and optional similar edges; run graph construction tests; commit.
- [ ] Parts 6–7: GraphRAG and metrics; run the entire offline suite; commit.
- [ ] Run small API experiments, full indexes and all 150 benchmark cases.
- [ ] Collect checkpoint evidence and bootstrap confidence intervals; report actual results and remaining human review; commit.
- [ ] Verify submission artifacts, secret exclusion, untouched tests/questions and commit trailers.
