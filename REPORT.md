# Báo cáo Lab Day 17 — Agent Knowledge Base

**Họ tên:** Nguyễn Văn Hải Quân · **MSSV:** 2A202603994 · **Ngày chạy:** 01/12/2026.

**Cấu hình:** OpenAI; `MODEL_STRONG=MODEL_FAST=gpt-4.1-mini`; 4 workers; BM25, không embedding. **Nguồn:** lần chạy thực trên máy này, 150/150 trường hợp, 0 lỗi. Code và bản phân tích này được AI hỗ trợ thực hiện theo yêu cầu; học viên cần đọc, xác nhận và tự chịu trách nhiệm trước khi nộp. Phần đối chiếu bên dưới không được coi là đã có người học kiểm tra tay.

## 0. Đọc repo và phương pháp

Các hệ thống dùng chung `llm.chat`, generator và giới hạn đầu ra; khác nhau chủ yếu ở context. `Usage` riêng từng thread; `imap` gộp usage của worker về counter của thread cha qua `_merge`. Benchmark tách usage của judge khỏi chi phí trả lời. Cache phát lại usage/latency gốc để không làm lần chạy lại có vẻ miễn phí hoặc nhanh hơn. Hai tầng dùng cùng model trong thí nghiệm này nên chưa đo lợi ích của model điều khiển rẻ hơn.

Metadata gồm `url`, `title`, `section`, `prev`, `next`, `links`, `symbols`; loader thêm `slug`, `markdown`. `next` hỗ trợ điều hướng và cạnh `NEXT`; `links` dùng cho `follow_links`/`LINKS_TO`; `symbols` tạo Symbol, `MENTIONS`, `MEMBER_OF`; `prev` có sẵn nhưng graph hiện không tạo cạnh riêng. Bộ đề: single_hop 13, multi_hop 4, cross_component 3, aggregation 2, conflict 1, unanswerable 2. Không ghi dự đoán hồi cứu như dự đoán trước thí nghiệm; giả thuyết cần kiểm tra là retrieval một lượt có thể thiếu thông tin liên trang hoặc mâu thuẫn.

## 1. Corpus

| Section | Trang | Section | Trang |
|---|---:|---|---:|
| examples | 13 | about | 5 |
| graph-nexus | 3 | basics | 8 |
| best-practices | 7 | features | 12 |
| installing | 10 | integrations | 6 |
| timeline-js | 24 | timeline-react | 21 |
| site | 1 | **Tổng** | **110** |

Ngắn nhất: `examples-teammessages`, 105 ký tự; dài nhất: `graph-nexus-timeline-js-api`, 41.246 ký tự, tính trên body Markdown. Có 16 cặp gần trùng khác section và 16 trang bị gắn duplicate (Jaccard shingle 5 từ ≥0,5). Symbol phổ biến: `Chart.load` 12 trang, `Chart.layout` 10, `Chart.foreground` 8, `Graph.neighbours` và `Chart.options` cùng 6. Tài liệu JS/React gần trùng cạnh tranh vị trí top-k; các trang API dài và thông tin rải nhiều nguồn khiến tìm đúng trang chưa chắc lấy đúng đoạn.

## 2. Chunking và flat RAG

| Câu | Fixed: recall gold trong top-6 | Heading: recall gold trong top-6 |
|---|---:|---:|
| q01 | 1 | 1 |
| q04 | 1 | 1 |
| q06 | 1 | 1 |
| q11 | 0,667 | 1 |
| q14 | 1 | 1 |

Fixed tạo 499 chunk; heading tạo 809. Trên 23 câu có gold, recall trung bình lần lượt 92,03% và 93,48%; số câu lấy đủ mọi gold page là 19/23 và 20/23. Cả hai đều có ít nhất một gold page ở 23/23 câu. Breadcrumb giữ chủ đề trang/section trong mỗi chunk; tokenizer tách tên API camelCase/dotted giúp từ hỏi khớp với symbol. Heading giữ nguyên code fence, chia đoạn văn dài; code block dài có thể vượt ngưỡng để bảo toàn code.

## 3. Agentic retrieval

| Trường hợp | Trace thực | Dừng |
|---|---|---|
| q01 | judge → answer, 1 bước | sufficient |
| Điều hướng Map Mode, ngoài bộ 25 câu | search → open_page → follow_links → answer, 4 bước | sufficient |
| q24 | search → search → search, 3 bước | lần cuối không thêm evidence |
| q25 | search → search → search, 3 bước | lần cuối không thêm evidence |

Agentic dùng trung bình 2,16 lời gọi, so với flat 1; thêm 1,16 lời gọi/câu. Token trung bình tăng từ 1.000/86 lên 1.736/118 (vào/ra), accuracy vẫn 96%. q24/q25 trả lời từ chối thay vì bịa.

**Thí nghiệm bổ sung:** trong bộ 25 câu, controller mini không gọi `follow_links`; hai thử nghiệm điều hướng với mini cũng kết luận đủ quá sớm. Giữ nguyên thuật toán/prompt và đổi riêng controller sang `gpt-4.1`, hỏi danh sách slug trong metadata liên kết của `graph-nexus-basics-map-mode`: trace thực đi search → open_page → follow_links → answer, 5 calls gồm generator. Kết quả gồm `graph-nexus-api`, `graph-nexus-best-practices-cross-origin-images-cors`, `graph-nexus-basics-time-bar`. Thí nghiệm này ngoài benchmark, không trộn số liệu/model vào bảng 150 lượt; chưa đủ chứng minh model mới tốt hơn nói chung. Có thêm test offline riêng kiểm nhánh.

## 4. Compiled wiki

110 trang → 22 chủ đề; 16 duplicate; 3 dòng có nhãn `CONFLICT:`. Một dòng thực từ `map-mode.md`:

> CONFLICT: PDF export has no external dependencies as PDF writer is built-in [graph-nexus-features-pdf-export] vs PDF export requires importing PDFKit and optionally SVG-to-PDFKit as third-party plugins [graph-nexus-about-security].

Kiểm lại: PDF Export, mục Dependencies nói không cần cài/import thêm; Security yêu cầu PDFKit; Third-party Libraries cũng nói PDF export dùng PDFKit. Mâu thuẫn có thật. Tuy nhiên wiki `dependencies-security` tự suy diễn rằng plugin chỉ cần cho tính năng mở rộng, trong khi nguồn không xác nhận cách hòa giải đó. q11 vì vậy vẫn chỉ đạt 0,5. Chi phí index: 132 calls, 197.409/53.400 token, **$0,1644**.

## 5. Knowledge graph

Graph có **1.451 node, 4.148 cạnh**. Node cấu trúc: Page 110, Section 11, Symbol 266, Object 54. Node ngữ nghĩa: Feature 297, Option 255, Value 199, Method 97, Component 53, Library 49, Event 38, Mode 22.

| Lớp | Số cạnh | Quan hệ và số lượng |
|---|---:|---|
| deterministic | 1.242 | IN_SECTION 110; NEXT 95; LINKS_TO 347; MENTIONS 434; MEMBER_OF 256 |
| llm | 981 | CONFIGURED_BY 369; REQUIRES 193; PART_OF 149; DEFAULT_IS 145; IGNORES 52; ALTERNATIVE_TO 42; INCOMPATIBLE_WITH 18; REPLACED_BY 13 |
| derived | 1.925 | MENTIONED_IN 1.407; RELATED 518 |

Trong 1.023 candidate, loại 23 vì schema/ontology (2,25%), 19 vì evidence (1,86%), giữ 981. Unknown entity type được chuẩn hóa thành Feature theo docstring. Ba triple hữu ích: `3D view —INCOMPATIBLE_WITH→ map mode` (3D View); `map mode —REQUIRES→ Leaflet.js` (Map Mode); `PDF Export —IGNORES→ on-canvas overlays` (PDF Export).

Triple sai lọt lưới: `Nexus —REQUIRES→ SVG-to-PDFKit` từ Security. Nguồn nói SVG-to-PDFKit là **optional**, áp dụng PDF export, không phải yêu cầu chung của Nexus. Bộ lọc kiểm quan hệ thuộc ontology và từ trong evidence, không kiểm phạm vi/ngữ nghĩa bắt buộc. Index graph: 110 calls, 138.211/69.087 token, **$0,1658**. `SIMILAR_TO` đã triển khai tùy chọn nhưng không bật trong benchmark; không đo bonus community summaries.

## 6. GraphRAG và hub

q11: subgraph có 250 node/472 cạnh, chạm 47 trang; có đủ PDF Export, Security, Third-party Libraries. Flat top-6 gồm `integrations-third-party-libraries`, `about-security`, `basics-architecture`, `graph-nexus`, `features-chart-export`, `features-pdf-export` (các slug có tiền tố `graph-nexus-` trừ trang gốc). Cả flat và graph có recall 1 nhưng điểm 0,5: nguồn được trích có thể chỉ cung cấp một fact, chưa bảo đảm đoạn nói mâu thuẫn xuất hiện trong context hoặc được generator dùng.

Bỏ cutoff 40: tăng lên 445 node/963 cạnh; context 2.529 → 2.491 token do giới hạn 40 facts/6 passages đổi thứ hạng. Câu trả lời vẫn chọn phía cần PDFKit, không nêu mâu thuẫn. Mở rộng nhiều hơn không tự cải thiện câu này.

## 7. Benchmark, chi phí và độ tin cậy

| System | Accuracy | Recall | Latency s | Calls | Token vào/ra | USD/câu | Lỗi |
|---|---:|---:|---:|---:|---:|---:|---:|
| closed_book | 38% | 0% | 1,61 | 1,0 | 52/48 | 0,000098 | 0 |
| flat | 96% | 93% | 1,79 | 1,0 | 1.000/86 | 0,000537 | 0 |
| agentic | 96% | 92% | 3,03 | 2,16 | 1.736/118 | 0,000883 | 0 |
| wiki | 82% | 80% | 1,71 | 1,0 | 1.560/74 | 0,000743 | 0 |
| graph | 90% | 87% | 1,90 | 1,0 | 2.514/85 | 0,001142 | 0 |
| hybrid | 96% | 96% | 1,88 | 1,0 | 2.778/96 | 0,001264 | 0 |

Flat/agentic/hybrid cùng đứng đầu single_hop (100%), cross_component (100%), aggregation (75%). Mọi hệ có retrieval đều đạt multi_hop/unanswerable 100%, conflict 50%. q14: graph từ chối nên 0, hybrid thêm chunk nên 1; q11: mọi hệ đều không xử lý trọn mâu thuẫn. q07: flat có recall 1 nhưng bỏ sót betweenness dùng hướng liên kết, chỉ đạt 0,5. Recall trang do đó chưa đo đủ chất lượng đoạn bằng chứng và tổng hợp.

Hòa vốn so flat: `N = chi phí index / (chi phí flat/câu − chi phí hệ/câu)`, chỉ có nghĩa nếu mẫu số dương. Mẫu số wiki −$0,000206, graph −$0,000605, hybrid −$0,000727; **không hòa vốn theo chi phí trong cấu hình này**. Tổng 150 lượt trả lời ước tính $0,11668; cộng hai index là $0,44688, chưa gồm judge, smoke và thí nghiệm phụ. Giá từ [tài liệu model](https://developers.openai.com/api/docs/models/gpt-4.1-mini): $0,40/$1,60 mỗi triệu token vào/ra; đây là chi phí workload ước tính, không phải hóa đơn.

Đọc đối chiếu **do AI hỗ trợ**, cần học viên xác nhận:

| Case | Judge | Đối chiếu | Lý do |
|---|---:|---:|---|
| flat/q01 | 1 | 1 | Đúng `GraphNexus.webGLSupport()` |
| flat/q07 | 0,5 | 0,5 | Thiếu tính hướng của betweenness |
| wiki/q11 | 0,5 | 0,5 | Tự hòa giải mâu thuẫn không có căn cứ |
| closed_book/q24 | 0 | 0 | Bịa giá $200/seat |
| agentic/q25 | 1 | 1 | Từ chối câu không có tài liệu |

Đồng ý 5/5 trên mẫu đọc này, **chưa phải tỷ lệ đồng ý của người học**. Judge cùng model có thể ưu tiên cách diễn đạt quen thuộc/đáp án dài; shortcut abstention còn có thể cho điểm dù câu trả lời chứa thêm thông tin sai.

Bootstrap ghép cặp 1.000 lần trên 25 câu, seed 17, hiệu so flat (điểm phần trăm): agentic 0, CI95% [0;0]; hybrid 0 [0;0]; wiki −14 [−26;−4]; graph −6 [−16;0]; closed_book −58 [−74;−42]. Graph chưa có bằng chứng hơn/kém flat theo CI này; wiki kém trong mẫu hiện tại. [0;0] chỉ vì điểm từng câu trùng hoàn toàn, không chứng minh tương đương trên mọi corpus. Một câu thay đổi toàn phần tương ứng 4 điểm phần trăm; 25 câu, một lần chạy và judge tự động hạn chế khả năng khái quát.

## 8. Khuyến nghị và tái lập

Ưu tiên flat BM25 cho corpus SDK này: accuracy đồng hạng cao nhất, ít calls và chi phí thấp hơn. Chỉ thêm agentic khi chứng minh controller tìm được bằng chứng mới; q11 cho thấy sufficient-context có thể quá tự tin. Graph/wiki cần cải thiện kiểm ngữ nghĩa triple, giữ chi tiết khi nén và cách trình bày mâu thuẫn trước khi trả thêm chi phí index. Đây là kết luận trên cấu hình và mẫu đã đo.

Tái lập theo [docs/RUNNING.md](docs/RUNNING.md). Chi tiết đầy đủ: [out/benchmark.md](out/benchmark.md), [out/index_costs.json](out/index_costs.json); `python -m tools.experiments --hub-ablation` tái tạo thống kê trong `out/experiments.json`. 20 test gốc và 9 kiểm tra bổ sung đều pass; không sửa tests/câu hỏi. Còn cần học viên đọc và xác nhận phần phân tích/kiểm tra tay trước khi nộp.
