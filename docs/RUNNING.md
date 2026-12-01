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

## Rà soát cá nhân bằng HTML

Mở `REVIEW.html` ở thư mục gốc bằng Chrome, Safari hoặc Firefox. File chạy độc lập, không cần server, mạng hay API key. Nó chứa bản sao báo cáo, bảng benchmark, 5 câu trả lời và các trang nguồn liên quan từ lần chạy đã lưu.

1. Đọc báo cáo, đối chiếu số liệu và ghi góp ý ở từng mục nếu cần.
2. Tự chọn điểm và giải thích cho 5 trường hợp. Điểm của judge chỉ mở sau khi bạn chấm và ghi lý do.
3. Điền 5 nhận xét bằng lời của bạn, kiểm tra các ô xác nhận rồi chọn **Tải JSON xác nhận**.
4. Gửi file `lab17-review-2A202603994.json` vào cuộc trò chuyện để cập nhật `REPORT.md` theo nội dung bạn điền. Xuất JSON chưa tự sửa báo cáo.

Form tự lưu nháp khi trình duyệt cho phép. **Tải bản nháp** dùng được cả khi chưa điền đủ; mục **Nhập JSON để làm tiếp** khôi phục file đã tải. Nên tải nháp trước khi đổi máy, di chuyển file HTML hoặc xóa dữ liệu trình duyệt. Điểm và nhận xét cá nhân ban đầu đều để trống.

JSON ghi phiên bản định dạng, mã băm của nguồn dữ liệu, điểm và lý do, điểm trước khi mở judge, nhận xét, góp ý từng mục và xác nhận của người điền. Mã băm giúp tránh ghép nhận xét với một lần chạy khác. Khi cập nhật báo cáo cần giữ ghi nhận AI hỗ trợ và tính lại mức đồng ý từ điểm người học đã chấm.

Lần rà soát ngày 01/12/2026 được lưu trong [personal-review.json](personal-review.json). File giữ nguyên nội dung và trạng thái bản nháp lúc xuất; mục `confirmation_followup` ghi xác nhận đủ cả bốn việc mà học viên gửi sau đó trong cuộc trò chuyện. `REPORT.md` đã cập nhật theo nội dung này. `REVIEW.html` vẫn giữ bản báo cáo trước khi nhận phản hồi, tại commit `7d68ace`, để tiếp tục mở được JSON đã xuất từ form đó.

Tạo lại HTML sau khi thay đổi báo cáo hoặc benchmark (cần có `out/bench_results.jsonl` tại máy):

```bash
python -m tools.build_review_form
```

Kiểm tra chức năng form bằng Chrome; dữ liệu giả và thư viện kiểm tra ở thư mục `out/` bị Git bỏ qua:

```bash
npm install --prefix out/review-qa --no-package-lock --ignore-scripts puppeteer-core
node tools/check_review_form.mjs
```

Đặt `CHROME_PATH` nếu Chrome ở vị trí khác. Các kiểm tra dùng hồ sơ trình duyệt riêng, không điền vào nháp của học viên.
