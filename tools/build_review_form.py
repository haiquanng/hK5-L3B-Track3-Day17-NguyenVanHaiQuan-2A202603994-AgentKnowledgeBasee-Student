"""Bundle the measured lab artifacts into one offline, self-contained HTML form.

No LLM calls. Does not modify REPORT.md, the supplied tests, or the question set.
Run: python -m tools.build_review_form
"""
from __future__ import annotations

import hashlib
import html
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parent.parent
CASES = [("flat", "q01"), ("flat", "q07"), ("wiki", "q11"), ("closed_book", "q24"), ("agentic", "q25")]


def inline(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    # The offline copy retains link labels without requiring external files.
    return re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)


def markdown(text: str) -> str:
    """Render the report's limited Markdown vocabulary, always escaping raw HTML."""
    out, paragraph, table, items = [], [], [], []

    def flush():
        if paragraph:
            out.append("<p>" + inline(" ".join(paragraph)) + "</p>")
            paragraph.clear()
        if table:
            headers = [c.strip() for c in table[0].strip("|").split("|")]
            out.append('<div class="table-scroll" tabindex="0" role="region" aria-label="Bảng trong báo cáo"><table><thead><tr>'
                       + "".join("<th scope=\"col\">" + inline(c) + "</th>" for c in headers) + "</tr></thead><tbody>")
            for row in table[1:]:
                cells = [c.strip() for c in row.strip("|").split("|")]
                if all(re.fullmatch(r"[:\- ]+", c) for c in cells):
                    continue
                out.append("<tr>" + "".join("<td>" + inline(c) + "</td>" for c in cells) + "</tr>")
            out.append("</tbody></table></div>")
            table.clear()
        if items:
            out.append("<ul>" + "".join("<li>" + inline(i) + "</li>" for i in items) + "</ul>")
            items.clear()

    for line in text.splitlines():
        if not line.strip():
            flush()
        elif line.startswith("|"):
            if paragraph or items:
                flush()
            table.append(line)
        elif line.startswith("- "):
            if paragraph or table:
                flush()
            items.append(line[2:])
        elif line.startswith("> "):
            flush()
            out.append("<blockquote>" + inline(line[2:]) + "</blockquote>")
        elif line.startswith("#"):
            flush()
            out.append("<h3>" + inline(line.lstrip("# ")) + "</h3>")
        else:
            if table or items:
                flush()
            paragraph.append(line)
    flush()
    return "\n".join(out)


def build() -> Path:
    report = (ROOT / "REPORT.md").read_text()
    questions = {q["id"]: q for q in json.loads((ROOT / "data/questions.json").read_text())}
    results = [json.loads(line) for line in (ROOT / "out/bench_results.jsonl").read_text().splitlines() if line.strip()]
    latest = {(r["system"], r["id"]): r for r in results}
    snapshots = {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                 for name in ("REPORT.md", "data/questions.json", "out/bench_results.jsonl", "out/index_costs.json")}
    person = re.search(r"\*\*Họ tên:\*\* (.*?) · \*\*MSSV:\*\* (.*?) ·", report)
    if not person:
        raise ValueError("Student identity missing in REPORT.md")
    cases = []
    for system, qid in CASES:
        q, row = questions[qid], latest[system, qid]
        sources = []
        for slug in q["gold_pages"]:
            text = (ROOT / "data/raw" / f"{slug}.md").read_text()
            sources.append({"slug": slug, "text": text.split("---\n", 2)[-1].strip()})
        cases.append({"case_id": f"{system}/{qid}", "system": system, "question_id": qid,
                      "question": q["question"], "reference": q["expected"], "answer": row["answer"],
                      "judge_score": row["score"], "judge_reason": row["reason"], "sources": sources})
    summary = []
    for system in ("closed_book", "flat", "agentic", "wiki", "graph", "hybrid"):
        rows = [r for (s, _), r in latest.items() if s == system]
        recall = [r["recall"] for r in rows if r["recall"] is not None]
        summary.append({"system": system, "n": len(rows), "accuracy": sum(r["score"] for r in rows) / len(rows),
                        "recall": sum(recall) / len(recall), "calls": sum(r["calls"] for r in rows) / len(rows),
                        "cost_per_question": sum(r["cost_usd"] for r in rows) / len(rows)})
    parts = re.split(r"^## (.+)$", report, flags=re.M)
    sections = [{"id": str(i // 2), "title": parts[i], "html": markdown(parts[i + 1])} for i in range(1, len(parts), 2)]
    bundle = {"schema_version": 1, "artifact_type": "lab17_personal_review",
              "student": {"full_name": person.group(1), "student_id": person.group(2)},
              "source_snapshot": {"files": snapshots, "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()},
              "model": next(iter(latest.values()))["model_strong"], "case_count": len(latest),
              "summary": summary, "cases": cases, "sections": sections, "intro_html": markdown(parts[0]),
              "index_costs": json.loads((ROOT / "out/index_costs.json").read_text())}
    payload = json.dumps(bundle, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    template = (ROOT / "tools/review_form.template.html").read_text()
    target = ROOT / "REVIEW.html"
    target.write_text(template.replace("__LAB_BUNDLE__", payload))
    print(f"Wrote {target.name}: {len(cases)} review cases, {len(latest)} benchmark rows, embedded source text.")
    return target


if __name__ == "__main__":
    build()
