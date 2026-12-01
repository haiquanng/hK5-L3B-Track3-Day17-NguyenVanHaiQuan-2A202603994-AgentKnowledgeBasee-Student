"""Additional regression checks; the course's tests/ directory stays unchanged.

Run: python -m pytest -q tools/check_edge_cases.py
"""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from types import SimpleNamespace
import time

import networkx as nx

from kb import agentic_rag, benchmark, chunking, compile_wiki, config, graph_rag, llm


def test_only_bare_fence_closes_code():
    page = {"slug": "p", "title": "P", "markdown": "## A\n```markdown\n```python\n# still code\n```\n\n## B\ntext"}
    chunks = chunking.heading_chunks(page)
    assert [c["breadcrumb"] for c in chunks] == ["P > A", "P > B"]
    assert "# still code" in chunks[0]["text"]


def test_large_plain_paragraph_splits_but_code_stays_whole():
    page = {"slug": "p", "title": "P", "markdown": "word " * 1000}
    chunks = chunking.heading_chunks(page, max_chars=1000)
    assert len(chunks) >= 5
    assert all(len(c["text"]) <= 1003 for c in chunks)
    page["markdown"] = "```\n" + "code " * 1000 + "\n```"
    chunks = chunking.heading_chunks(page, max_chars=1000)
    assert len(chunks) == 1 and chunks[0]["text"].count("```") == 2


def test_question_keeps_multiple_api_calls(monkeypatch):
    graph = nx.MultiDiGraph()
    for name in ("chart.load", "chart.layout"):
        graph.add_node(name, type="Symbol", label=name)
    monkeypatch.setattr(graph_rag, "get_retriever", lambda: SimpleNamespace(search=lambda *a: []))
    assert set(graph_rag.seeds("Compare chart.layout() with chart.load()", graph)) == set(graph)


def test_hybrid_preserves_flat_passage_from_fact_cited_page(monkeypatch):
    monkeypatch.setattr(graph_rag, "graph", lambda: nx.MultiDiGraph())
    monkeypatch.setattr(graph_rag, "seeds", lambda *a: [])
    monkeypatch.setattr(graph_rag, "expand", lambda *a: (set(), []))
    monkeypatch.setattr(graph_rag, "textualize", lambda *a: ("[p] one short fact", ["p"]))
    monkeypatch.setattr(graph_rag, "get_retriever", lambda: SimpleNamespace(
        search=lambda *a: [{"id": "p#0", "slug": "p", "text": "required passage"}]))
    monkeypatch.setattr(graph_rag, "generate", lambda question, context: context)
    answer = graph_rag.answer("question", hybrid=True)
    assert "required passage" in answer["answer"] and answer["pages"] == ["p"]


def test_concurrent_index_cost_writers_preserve_all_entries(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "OUT", tmp_path)
    path = tmp_path / "index_costs.json"
    path.write_text("{}")
    original = Path.read_text

    def slow_read(self, *args, **kwargs):
        value = original(self, *args, **kwargs)
        if self == path:
            time.sleep(0.03)
        return value

    monkeypatch.setattr(Path, "read_text", slow_read)
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda n: compile_wiki._save_index_cost(str(n), {"calls": n}), range(8)))
    assert len(json.loads(path.read_text())) == 8


def test_cache_published_only_after_loading(monkeypatch, tmp_path):
    path = tmp_path / "cache.jsonl"
    path.write_text(json.dumps({"key": "prior", "text": "cached"}) + "\n")
    monkeypatch.setattr(llm, "_CACHE_FILE", path)
    monkeypatch.setattr(llm, "_cache", None)
    original = Path.read_text

    def slow_read(self, *args, **kwargs):
        if self == path:
            time.sleep(0.03)
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", slow_read)
    with ThreadPoolExecutor(max_workers=8) as pool:
        present = list(pool.map(lambda _: "prior" in llm._load_cache(), range(8)))
    assert all(present)


def test_judge_huge_numeric_score_falls_back(monkeypatch):
    monkeypatch.setattr(llm, "chat", lambda *a, **kw: json.dumps({"score": 10 ** 400}))
    assert benchmark.judge({"question": "q", "expected": "a"}, "a")["score"] == 0.0


def test_report_uses_recorded_model(monkeypatch, tmp_path):
    monkeypatch.setattr(benchmark, "RESULTS", tmp_path / "results.jsonl")
    monkeypatch.setattr(benchmark, "REPORT", tmp_path / "benchmark.md")
    monkeypatch.setattr(config, "OUT", tmp_path)
    monkeypatch.setattr(config, "MODEL_STRONG", "different-model")
    row = {"system": "flat", "id": "q01", "type": "single_hop", "score": 1, "recall": 1,
           "latency_s": 1, "llm_seconds": 1, "calls": 1, "input_tokens": 10, "output_tokens": 10,
           "cost_usd": 0.01, "error": None, "model_strong": "recorded-model"}
    benchmark.RESULTS.write_text(json.dumps(row) + "\n")
    text = benchmark.report()
    assert "recorded-model" in text and "different-model" not in text


def test_agentic_follow_links_branch(monkeypatch):
    verdicts = iter([
        {"sufficient": False, "missing": "links", "action": "follow_links", "arg": "start"},
        {"sufficient": True, "missing": "", "action": "answer", "arg": ""},
    ])
    monkeypatch.setattr(agentic_rag, "judge", lambda *args: next(verdicts))
    monkeypatch.setattr(agentic_rag, "tool_search", lambda *args: [{"id": "start#0", "slug": "start", "text": "Start"}])
    monkeypatch.setattr(agentic_rag, "_pages", lambda: {
        "start": {"slug": "start", "links": ["target"]}, "target": {"title": "Target"}})
    monkeypatch.setattr(agentic_rag, "generate", lambda question, context: context)
    result = agentic_rag.answer("Which pages are linked?")
    assert result["steps"] == 2 and result["trace"][0]["action"] == "follow_links"
    assert result["trace"][0]["added"] == ["start#links"]
    assert "target: Target" in result["answer"]
