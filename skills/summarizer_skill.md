# 🧠 SummarizerSkill

## Mô tả
Skill phân tích ý chính (main idea analysis) của trang web — **hoàn toàn offline, không cần API trả phí**. Sử dụng kỹ thuật Extractive Summarization kết hợp phát hiện chủ đề dựa trên cấu trúc heading và tần suất từ khóa.

---

## Vị trí file
```
skills/summarizer_skill.py
```

---

## Input / Output

| | Kiểu | Mô tả |
|---|---|---|
| **Input 1** | `dict` | `ScrapedData.to_dict()` — dữ liệu thô |
| **Input 2** | `dict` | `AnalysisResult.to_dict()` — kết quả phân tích (cần `top_keywords`) |
| **Output** | `SummaryResult` | Kết quả phân tích ý chính |

### SummaryResult fields

| Field | Kiểu | Mô tả |
|---|---|---|
| `key_sentences` | list[str] | 3–5 câu quan trọng nhất (trích xuất) |
| `main_topics` | list[dict] | Chủ đề chính: `{topic, keywords, relevance_score, source}` |
| `key_phrases` | list[dict] | Cụm từ nổi bật: `{phrase, count}` (bigram + trigram) |
| `content_type` | str | Loại nội dung: `news / blog / docs / ecommerce / general` |
| `content_type_confidence` | float | Độ tin cậy phân loại (0–1) |
| `overall_assessment` | str | Nhận xét tổng thể dạng văn bản |
| `info_density` | str | Mật độ thông tin: `low / medium / high` |
| `primary_focus` | str | Chủ đề trọng tâm chính |
| `sentence_count` | int | Tổng số câu trong trang |
| `summary_coverage_pct` | float | % câu được đưa vào tóm tắt |

---

## Thuật toán

### 1. Extractive Summarization (TextRank-lite)

Mỗi câu được tính điểm theo công thức:

```
score(câu) = Σ TF(từ_trong_câu) × position_weight × length_ok
```

| Yếu tố | Giá trị |
|---|---|
| `TF(từ)` | Term Frequency từ AnalyzerSkill |
| `position_weight` | 1.5 nếu câu đầu (top 20%), 1.2 nếu câu cuối (bottom 15%), 1.0 còn lại |
| `length_ok` | 0.5 nếu < 6 hoặc > 60 từ (penalty câu quá ngắn/dài), 1.0 bình thường |

Chọn **top 5 câu** điểm cao nhất, giữ đúng thứ tự gốc.

### 2. Topic Detection

Nguồn ưu tiên:
1. **H2/H3 headings** → tính `relevance_score = matched_keywords / heading_words`
2. **Top keywords** (fallback nếu không có heading)

### 3. Key Phrases (Bigram + Trigram)

- Tách tất cả token alpha (bỏ stopword)
- Tạo bigram và trigram
- Đếm tần suất, giữ các cụm xuất hiện ≥ 2 lần

### 4. Content Classification (Rule-based)

| Loại | Tín hiệu URL | Tín hiệu từ khóa |
|---|---|---|
| `news` | news, tin, vnexpress, bbc, cnn | tin tức, phóng viên, ngày, hôm nay |
| `blog` | blog, medium, wordpress | chia sẻ, kinh nghiệm, hướng dẫn, tips |
| `docs` | docs, api, reference | tài liệu, function, class, install |
| `ecommerce` | shop, store, cart, lazada, shopee | mua, giá, sản phẩm, thanh toán |

Điểm URL hint: +3 | Điểm keyword match: +1

### 5. Info Density

| Mức | Điều kiện |
|---|---|
| `high` | > 1500 từ VÀ tỷ lệ từ duy nhất > 35% |
| `low` | < 300 từ HOẶC tỷ lệ từ duy nhất < 20% |
| `medium` | Còn lại |

---

## Cách sử dụng

```python
from skills.scraper_skill import ScraperSkill
from skills.analyzer_skill import AnalyzerSkill
from skills.summarizer_skill import SummarizerSkill

scraped  = ScraperSkill().run("https://en.wikipedia.org/wiki/AI").to_dict()
analysis = AnalyzerSkill().run(scraped).to_dict()
summary  = SummarizerSkill().run(scraped, analysis)

print("Nhận xét:", summary.overall_assessment)
print("Trọng tâm:", summary.primary_focus)
for sent in summary.key_sentences:
    print(" -", sent[:100])
```

> **Lưu ý:** `AnalyzerSkill` đã tự động gọi `SummarizerSkill` bên trong. Kết quả nằm ở `AnalysisResult.summary`.

---

## Phụ thuộc

| Module | Mục đích |
|---|---|
| `re` | Tách câu, tokenize |
| `collections.Counter` | Đếm bigram/trigram |
| Không cần API ngoài | ✅ Hoàn toàn offline |
