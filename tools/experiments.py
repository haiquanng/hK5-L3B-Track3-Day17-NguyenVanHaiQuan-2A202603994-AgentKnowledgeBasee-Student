"""Reproduce checkpoint measurements from the corpus and completed benchmark.

Run `python -m tools.experiments` after indexing and benchmarking.
Use `--hub-ablation` to also generate an answer with the graph hub cutoff disabled.
Results stay in ignored out/experiments.json; the supplied corpus/questions are read-only.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict

import numpy as np

from kb import config, graph_build, graph_rag, llm
from kb.benchmark import RESULTS, load_questions, page_recall
from kb.compile_wiki import find_near_duplicates, shingles
from kb.crawl import load_pages
from kb.retriever import get_retriever


def collect(hub_ablation: bool = False) -> dict:
    pages, questions = load_pages(), load_questions()
    lengths = sorted((len(p["markdown"]), p["slug"]) for p in pages)
    word_sets = [shingles(p["markdown"]) for p in pages]
    near_pairs = sum(
        bool(a | b) and len(a & b) / len(a | b) >= 0.5
        for i, a in enumerate(word_sets) for j, b in enumerate(word_sets[i + 1:], i + 1)
        if pages[i]["section"] != pages[j]["section"])
    data = {"corpus": {"sections": dict(Counter(p["section"] for p in pages)),
                       "shortest": lengths[0], "longest": lengths[-1],
                       "near_duplicate_pairs": near_pairs,
                       "duplicate_mapping": find_near_duplicates(pages),
                       "top_symbols": Counter(s for p in pages for s in set(p["symbols"])).most_common(10)},
            "question_types": dict(Counter(q["type"] for q in questions))}
    retrieval = []
    for q in questions:
        row = {"id": q["id"], "type": q["type"], "gold": q["gold_pages"]}
        for strategy in ("fixed", "heading"):
            hits = get_retriever(strategy).search(q["question"], 6)
            slugs = list(dict.fromkeys(h["slug"] for h in hits))
            row[strategy] = {"pages": slugs, "recall": page_recall(slugs, q["gold_pages"])}
        retrieval.append(row)
    data["retrieval"] = retrieval
    graph = graph_build.load()
    audit = Counter()
    for page in pages:
        path = config.OUT / "extraction_audit" / f"{page['slug']}.json"
        if path.exists():
            audit.update(json.loads(path.read_text()))
    data["graph"] = {"nodes": graph.number_of_nodes(), "edges": graph.number_of_edges(),
                     "node_types": dict(Counter(d.get("type") for _, d in graph.nodes(data=True))),
                     "edge_layers": dict(Counter(d.get("layer") for *_, d in graph.edges(data=True))),
                     "relations": dict(Counter(d["relation"] for *_, d in graph.edges(data=True))),
                     "extraction_audit": dict(audit)}
    # Select the documented conflict experiment by type, without changing any retrieval code.
    conflict = next(q for q in questions if q["type"] == "conflict")
    starts = graph_rag.seeds(conflict["question"], graph)
    nodes, edges = graph_rag.expand(graph, starts)
    context, used = graph_rag.textualize(graph, conflict["question"], nodes, edges)
    cutoff = graph_rag.HUB_DEGREE
    try:
        graph_rag.HUB_DEGREE = float("inf")
        wide_nodes, wide_edges = graph_rag.expand(graph, starts)
        wide_context, wide_used = graph_rag.textualize(graph, conflict["question"], wide_nodes, wide_edges)
        ablation = graph_rag.answer(conflict["question"]) if hub_ablation else None
    finally:
        graph_rag.HUB_DEGREE = cutoff
    data["hub_ablation"] = {"question_id": conflict["id"], "cutoff": cutoff,
                            "with_cutoff": {"nodes": len(nodes), "edges": len(edges), "used_pages": used,
                                            "reached_pages": sorted(n[5:] for n in nodes if n.startswith('page:')),
                                            "context_tokens": llm.approx_tokens(context)},
                            "without_cutoff": {"nodes": len(wide_nodes), "edges": len(wide_edges),
                                               "used_pages": wide_used, "context_tokens": llm.approx_tokens(wide_context)},
                            "answer_without_cutoff": ablation}
    if RESULTS.exists():
        latest = {(r["system"], r["id"]): r for r in map(json.loads, RESULTS.read_text().splitlines())}
        data["agentic_traces"] = [r for (s, _), r in latest.items() if s == "agentic"]
        rows_by_system = defaultdict(list)
        for row in latest.values():
            rows_by_system[row["system"]].append(row)
        data["summary"] = {s: {"accuracy": float(np.mean([r["score"] for r in rs])),
                               "cost_per_question": float(np.mean([r["cost_usd"] for r in rs])),
                               "calls": float(np.mean([r["calls"] for r in rs]))}
                           for s, rs in rows_by_system.items()}
        data["bootstrap"] = {}
        qids = [q["id"] for q in questions]
        rng = np.random.default_rng(17)
        indices = rng.integers(0, len(qids), size=(1000, len(qids)))
        for system in rows_by_system:
            if system == "flat" or any((s, q) not in latest for q in qids for s in (system, "flat")):
                continue
            differences = np.array([latest[system, q]["score"] - latest["flat", q]["score"] for q in qids])
            ci = np.quantile(differences[indices].mean(axis=1), [0.025, 0.975])
            data["bootstrap"][system + "-flat"] = {"mean": float(differences.mean()), "ci95": ci.tolist()}
        costs_file = config.OUT / "index_costs.json"
        costs = json.loads(costs_file.read_text()) if costs_file.exists() else {}
        data["break_even"] = {}
        for system in ("wiki", "graph", "hybrid"):
            if system in data["summary"] and "flat" in data["summary"]:
                saving = data["summary"]["flat"]["cost_per_question"] - data["summary"][system]["cost_per_question"]
                initial = costs.get("graph" if system == "hybrid" else system, {}).get("cost_usd")
                data["break_even"][system] = {"saving_per_question": saving, "index_cost": initial,
                                              "questions": int(np.ceil(initial / saving)) if saving > 0 and initial is not None else None}
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hub-ablation", action="store_true")
    args = parser.parse_args()
    result = collect(args.hub_ablation)
    target = config.OUT / "experiments.json"
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print(f"Wrote {target.name}; {sum(result['corpus']['sections'].values())} pages measured.")
