# 🎨 VisualizerSkill

## Mô tả
Skill tạo báo cáo HTML hoàn chỉnh, tự chứa (self-contained) từ `AnalysisResult`. Sử dụng **Plotly** qua CDN — không cần cài thêm gì, báo cáo mở được trên bất kỳ trình duyệt nào.

---

## Vị trí file
```
skills/visualizer_skill.py
```

---

## Input / Output

| | Kiểu | Mô tả |
|---|---|---|
| **Input** | `dict` | `AnalysisResult.to_dict()` |
| **Output** | `str` | HTML đầy đủ (UTF-8, self-contained) |

---

## Các biểu đồ được tạo

| ID | Tên biểu đồ | Loại | Dữ liệu nguồn |
|---|---|---|---|
| `seo-gauge` | Đồng hồ điểm SEO | Gauge (Indicator) | `seo_score`, `seo_grade` |
| `seo-radar` | Radar SEO checklist | Scatterpolar | `seo_checklist` |
| `keyword-bar` | Top từ khóa | Horizontal Bar | `top_keywords` |
| `heading-bar` | Số lượng heading | Bar | `heading_counts` |
| `link-pie` | Phân phối liên kết | Donut Pie | `internal/external_link_count` |
| `alt-donut` | Độ phủ alt ảnh | Donut Pie | `images_with_alt`, `image_count` |
| `topic-bar` | Mức liên quan chủ đề | Horizontal Bar | `summary.main_topics` |
| `key-phrases-bar` | Cụm từ nổi bật | Horizontal Bar | `summary.key_phrases` |

---

## Cấu trúc báo cáo HTML

```
┌─────────────────────────────────┐
│ Header (URL, title, language)   │
├─────────────────────────────────┤
│ 📊 Tổng quan (8 stat cards)     │
├─────────────────────────────────┤
│ 🎯 Điểm SEO                     │
│    [Gauge] [Radar]              │
├─────────────────────────────────┤
│ 📝 Phân tích nội dung           │
│    [Keyword Bar] [Heading Bar]  │
├─────────────────────────────────┤
│ 🔗 Liên kết & Hình ảnh          │
│    [Link Pie] [Alt Donut]       │
├─────────────────────────────────┤
│ ✅ SEO Checklist (14 tiêu chí)  │
├─────────────────────────────────┤
│ 🧠 Phân tích Ý chính            │
│    [Assessment] [Key Sentences] │
│    [Topics] [Phrases]           │
│    [Topic Bar] [Phrases Bar]    │
├─────────────────────────────────┤
│ ⚠️  Cảnh báo & 💡 Gợi ý         │
├─────────────────────────────────┤
│ Footer                          │
└─────────────────────────────────┘
```

---

## Design System

### Color Palette (Dark Theme)

| Token | Màu | Dùng cho |
|---|---|---|
| `bg_dark` | `#0f1117` | Nền trang |
| `bg_card` | `#1a1d27` | Nền card/chart |
| `accent1` | `#6c63ff` | Màu chính (tím) |
| `accent2` | `#00d4aa` | Màu phụ (xanh lá) |
| `accent3` | `#ff6b6b` | Cảnh báo (đỏ) |
| `accent4` | `#ffd93d` | Highlight (vàng) |
| `text` | `#e2e8f0` | Văn bản chính |
| `text_muted` | `#94a3b8` | Văn bản phụ |

### SEO Grade Colors

| Hạng | Màu |
|---|---|
| A | `#00d4aa` (xanh lá) |
| B | `#6c63ff` (tím) |
| C | `#ffd93d` (vàng) |
| D | `#ff9f43` (cam) |
| F | `#ff6b6b` (đỏ) |

---

## Cách sử dụng

```python
from skills.visualizer_skill import VisualizerSkill

# analysis là dict từ AnalysisResult.to_dict()
html = VisualizerSkill().run(analysis)

with open("report.html", "w", encoding="utf-8") as f:
    f.write(html)
```

---

## Phụ thuộc

| Thư viện | Ghi chú |
|---|---|
| `plotly` (CDN) | Không cần cài local, load qua `cdn.plot.ly` |
| Google Fonts Inter | Load qua `fonts.googleapis.com` |
| `json` | Serialize chart specs |

> **Offline mode:** Thay CDN URL bằng file local `plotly.min.js` nếu cần dùng hoàn toàn offline.
