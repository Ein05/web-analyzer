# 🤖 OrchestratorAgent

## Mô tả
Agent điều phối trung tâm của toàn bộ pipeline. Nhận URL đầu vào, gọi các sub-agent theo thứ tự, xử lý lỗi và trả về `PipelineState` chứa kết quả cuối cùng.

---

## Vị trí file
```
agents/orchestrator_agent.py
```

---

## Kiến trúc nội bộ

```
OrchestratorAgent
    │
    ├── InputValidatorAgent   → Kiểm tra URL hợp lệ
    ├── ScraperAgent          → Gọi ScraperSkill, abort nếu lỗi
    ├── AnalyzerAgent         → Gọi AnalyzerSkill, partial nếu lỗi
    └── VisualizerAgent       → Gọi VisualizerSkill, retry 1 lần nếu lỗi
```

---

## Input / Output

| | Kiểu | Mô tả |
|---|---|---|
| **Input** | `str` | URL trang web cần phân tích |
| **Output** | `PipelineState` | Trạng thái pipeline, báo cáo HTML, lỗi |

### PipelineState fields

| Field | Kiểu | Mô tả |
|---|---|---|
| `url` | str | URL gốc |
| `scraped` | dict | Dữ liệu scrape |
| `analysis` | dict | Kết quả phân tích |
| `report_html` | str | Báo cáo HTML hoàn chỉnh |
| `errors` | list | Danh sách lỗi xảy ra |
| `timing` | dict | Thời gian từng bước (ms) |
| `status` | str | `pending / running / done / partial / failed` |

---

## Luồng xử lý

```
URL
 │
 ▼ [1] InputValidatorAgent
    Kiểm tra scheme (http/https), độ dài, IP nội bộ
    ✗ → abort (trả về PipelineState.status = "failed")
    ✓ → tiếp tục
 │
 ▼ [2] ScraperAgent
    Gọi ScraperSkill.run(url)
    ✗ → abort
    ✓ → lưu vào state.scraped
 │
 ▼ [3] AnalyzerAgent
    Gọi AnalyzerSkill.run(state.scraped)
    ✗ → state.status = "partial", tiếp tục
    ✓ → lưu vào state.analysis
 │
 ▼ [4] VisualizerAgent
    Gọi VisualizerSkill.run(state.analysis)
    ✗ → retry 1 lần → nếu vẫn lỗi: ghi errors
    ✓ → lưu vào state.report_html
 │
 ▼ Trả về PipelineState
```

---

## Chính sách lỗi (Error Policy)

| Agent | Khi lỗi | Lý do |
|---|---|---|
| `InputValidatorAgent` | **Abort** | URL sai → không có gì để làm tiếp |
| `ScraperAgent` | **Abort** | Không có dữ liệu → không phân tích được |
| `AnalyzerAgent` | **Partial** | Vẫn có thể tạo báo cáo một phần |
| `VisualizerAgent` | **Retry × 1** | Lỗi render có thể là tạm thời |

---

## Cách sử dụng

```python
from agents.orchestrator_agent import OrchestratorAgent

orchestrator = OrchestratorAgent(verbose=True)
state = orchestrator.run("https://example.com")

if state.report_html:
    with open("report.html", "w", encoding="utf-8") as f:
        f.write(state.report_html)
```

---

## Cấu hình

| Tham số | Giá trị mặc định | Mô tả |
|---|---|---|
| `verbose` | `True` | In log ra console |
| `MAX_PIPELINE_DURATION_SEC` | `60` | Timeout toàn pipeline |

---

## Quan hệ phụ thuộc

```
OrchestratorAgent
    → ScraperSkill       (qua ScraperAgent)
    → AnalyzerSkill      (qua AnalyzerAgent)
    → SummarizerSkill    (qua AnalyzerAgent → AnalyzerSkill._run_summarizer)
    → VisualizerSkill    (qua VisualizerAgent)
    → pipeline_rules.yaml (rule tham chiếu, hardcoded một phần)
```
