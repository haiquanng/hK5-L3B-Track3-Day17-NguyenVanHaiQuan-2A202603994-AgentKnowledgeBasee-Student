# Reproduce this run

Python 3.11+ is required. Create `.venv`, install `requirements.txt`, copy `.env.example` to `.env`, and put the OpenAI key only in `.env`. The checked-in example has no key. This run uses `gpt-4.1-mini` for both logical tiers and BM25 without embeddings. API access was verified on 2026-12-01; model availability can change.

```bash
source .venv/bin/activate
python check_setup.py
pytest -q
python -m pytest -q tools/check_edge_cases.py
python -m kb.compile_wiki
python -m kb.graph_build
python -m kb.benchmark
python -m tools.experiments --hub-ablation
python -m kb.viz --entity "map mode"
```

The experiment command writes `out/experiments.json`: corpus counts, all fixed/heading retrieval results, extraction rejection counts, graph expansion with/without the hub cutoff, agentic traces, paired bootstrap intervals (1,000 resamples; seed 17) and cost break-even. `--hub-ablation` makes one additional cached generator call. It never edits the question set or retrieval behavior for particular questions.

Build smoke tests may use `--limit 10`; rebuild both indexes without limits before benchmarking. The LLM content cache replays prior responses and token usage, so full index costs include pages already processed during smoke tests. These are estimated logical workload costs, not an account billing statement; benchmark judge calls and smoke-only requests are not included in per-question cost.

Benchmark resumes completed `(system, question)` pairs. Before changing code/model/corpus for a comparison, archive `out/bench_results.jsonl` to a different filename and start a new benchmark. The report records model and token prices from the saved rows. Never combine runs with different configurations into one comparison.

Only `out/benchmark.md` and `out/index_costs.json` are submission artifacts under `out/`. Cache, raw experiment JSON, graph files and generated wiki stay ignored. The report identifies AI-assisted inspection separately from learner-confirmed manual assessment.

Token prices used: $0.40 input / $1.60 output per million tokens, from the [OpenAI model documentation](https://developers.openai.com/api/docs/models/gpt-4.1-mini). Local cached responses incur no new API request; estimated costs still replay the original usage. Provider-side cached-input discounts are not separately modeled.

The extra real `follow_links` trace used a stronger controller, with the original algorithm and prompt. It is separate from the 150-case benchmark:

```bash
python -m tools.navigation_experiment --controller-model gpt-4.1 'Using the link metadata of graph-nexus-basics-map-mode, list all documentation page slugs it links to. Do not infer the link list from mentions in the body.'
```

This records the exact question, controller/generator models, steps, actions and token counts in ignored `out/navigation-trace.json`. It does not alter `.env` or benchmark rows. The default mini controller's early sufficiency decision is retained as an observed limitation.
