# 📊 AnalyzerSkill

## Mô tả
Skill phân tích dữ liệu đã scrape, tính toán các chỉ số SEO, thống kê nội dung, từ khóa, và gọi `SummarizerSkill` để phân tích ý chính. Trả về `AnalysisResult` chứa toàn bộ kết quả phân tích.

---

## Vị trí file
```
skills/analyzer_skill.py
```

---

## Input / Output

| | Kiểu | Mô tả |
|---|---|---|
| **Input** | `dict` | Kết quả `ScrapedData.to_dict()` |
| **Output** | `AnalysisResult` | Toàn bộ chỉ số phân tích |

### AnalysisResult fields (chính)

| Field | Kiểu | Mô tả |
|---|---|---|
| `word_count` | int | Số từ |
| `unique_word_count` | int | Số từ duy nhất |
| `reading_time_min` | float | Thời gian đọc ước tính (phút, ~200 từ/phút) |
| `paragraph_count` | int | Số đoạn văn |
| `avg_words_per_paragraph` | float | Trung bình số từ mỗi đoạn |
| `top_keywords` | list[dict] | Top 15 từ khóa: `{word, count, tf}` |
| `heading_counts` | dict | `{h1: N, h2: N, ..., h6: N}` |
| `heading_depth` | int | Cấp heading sâu nhất có nội dung |
| `internal_link_count` | int | Số liên kết nội bộ |
| `external_link_count` | int | Số liên kết ngoài |
| `link_ratio` | float | internal / total |
| `image_count` | int | Số hình ảnh |
| `images_with_alt` | int | Số hình có thuộc tính alt |
| `alt_coverage_pct` | float | % ảnh có alt |
| `seo_score` | int | Điểm SEO tổng (0–100) |
| `seo_grade` | str | Hạng: A / B / C / D / F |
| `seo_checklist` | dict | 14 tiêu chí SEO True/False |
| `warnings` | list[str] | Cảnh báo tự động |
| `suggestions` | list[str] | Gợi ý cải thiện SEO |
| `summary` | dict | Kết quả `SummarizerSkill` (ý chính) |

---

## SEO Scoring

Điểm SEO tính theo công thức: `Σ(weight_i × pass_i) / Σ(weight_i) × 100`

| Tiêu chí | Trọng số |
|---|---|
| Có thẻ Title | 8 |
| Độ dài Title (30–60 ký tự) | 5 |
| Có Meta Description | 10 |
| Độ dài Meta Desc (70–160 ký tự) | 5 |
| Có thẻ H1 | 10 |
| Chỉ có 1 H1 | 5 |
| Sử dụng HTTPS | 15 |
| Có thẻ Canonical | 5 |
| Có Open Graph Tags | 10 |
| Có Twitter Card Tags | 5 |
| Có JSON-LD Schema | 10 |
| Ảnh có alt ≥ 80% | 8 |
| Có liên kết nội bộ | 8 |
| Có Meta Keywords | 6 |

### Bảng xếp hạng

| Điểm | Hạng |
|---|---|
| ≥ 85 | **A** |
| ≥ 70 | **B** |
| ≥ 55 | **C** |
| ≥ 40 | **D** |
| < 40 | **F** |

---

## Quy trình xử lý

```
ScrapedData (dict)
 │
 ├─ _analyze_text()       → word_count, keywords (TF), reading_time
 ├─ _analyze_headings()   → heading_counts, heading_depth
 ├─ _analyze_links()      → internal/external counts, ratio
 ├─ _analyze_images()     → image_count, alt_coverage_pct
 ├─ _analyze_seo()        → SEOChecklist, seo_score, seo_grade
 ├─ _generate_hints()     → warnings, suggestions
 └─ _run_summarizer()     → gọi SummarizerSkill → r.summary
 │
 ▼ AnalysisResult
```

---

## Cách sử dụng

```python
from skills.scraper_skill import ScraperSkill
from skills.analyzer_skill import AnalyzerSkill

scraped  = ScraperSkill().run("https://example.com").to_dict()
analysis = AnalyzerSkill().run(scraped)

print(f"SEO: {analysis.seo_score}/100 ({analysis.seo_grade})")
print(f"Từ khóa: {[k['word'] for k in analysis.top_keywords[:5]]}")
print(analysis.to_dict())
```

---

## Phụ thuộc

| Module | Mục đích |
|---|---|
| `collections.Counter` | Đếm tần suất từ |
| `skills.summarizer_skill` | Phân tích ý chính (import lazy) |
