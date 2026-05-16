# 🔍 WebAnalyzer AI Pipeline

> **Pipeline tự động phân tích dữ liệu trang web** — Chỉ cần nhập URL, nhận ngay báo cáo trực quan đầy đủ.

---

## ✨ Tính năng

| Tính năng | Mô tả |
|-----------|-------|
| 🌐 Scrape tự động | Thu thập HTML, metadata, liên kết, hình ảnh |
| 📊 Phân tích SEO | Chấm điểm 0-100, xếp hạng A-F, checklist 14 tiêu chí |
| 🔤 Từ khóa | Trích xuất top 15 từ khóa, tần suất, TF |
| 📈 Biểu đồ Plotly | Gauge, Radar, Bar, Pie, Donut — dark theme |
| ⚡ Gợi ý cải thiện | Cảnh báo và đề xuất SEO cụ thể |
| 🔒 Bảo mật | Chặn SSRF, validate URL, giới hạn kích thước |
| 🎯 Deploy miễn phí | Streamlit Cloud / Hugging Face Spaces |

---

## 🏗️ Kiến trúc hệ thống

```
URL Input
    │
    ▼
┌─────────────────────────────────────────────────────┐
│              OrchestratorAgent                      │
│                                                     │
│  ┌─────────────────┐    ┌──────────────────────┐   │
│  │ InputValidator  │───▶│    ScraperAgent       │   │
│  │     Agent       │    │  (ScraperSkill)       │   │
│  └─────────────────┘    └──────────┬───────────┘   │
│                                     │                │
│                          ┌──────────▼───────────┐   │
│                          │   AnalyzerAgent       │   │
│                          │  (AnalyzerSkill)      │   │
│                          └──────────┬───────────┘   │
│                                     │                │
│                          ┌──────────▼───────────┐   │
│                          │  VisualizerAgent      │   │
│                          │ (VisualizerSkill)     │   │
│                          └──────────┬───────────┘   │
└─────────────────────────────────────┼───────────────┘
                                      │
                                      ▼
                              📄 HTML Report
```

---

## 📁 Cấu trúc thư mục

```
hackathon_ai/
├── app.py                        # 🖥️  Giao diện Streamlit
├── requirements.txt              # 📦 Dependencies
├── README.md                     # 📖 Tài liệu này
│
├── agents/
│   └── orchestrator_agent.py     # 🤖 Agent điều phối pipeline
│       ├── InputValidatorAgent   #    └─ Kiểm tra URL đầu vào
│       ├── ScraperAgent          #    └─ Gọi scraper skill
│       ├── AnalyzerAgent         #    └─ Gọi analyzer skill
│       └── VisualizerAgent       #    └─ Gọi visualizer skill
│
├── skills/
│   ├── scraper_skill.py          # 🌐 Thu thập dữ liệu HTML
│   ├── analyzer_skill.py         # 📊 Phân tích & tính điểm
│   └── visualizer_skill.py       # 🎨 Tạo báo cáo HTML + Plotly
│
└── rules/
    └── pipeline_rules.yaml       # 📋 Quy tắc điều phối pipeline
```

---

## 🚀 Chạy Local

```bash
# 1. Cài dependencies
pip install -r requirements.txt

# 2. Chạy ứng dụng
streamlit run app.py

# Hoặc chạy pipeline từ terminal
python -m agents.orchestrator_agent https://example.com
```

---

## ☁️ Deploy Miễn Phí

### Cách 1: Streamlit Community Cloud (Khuyến nghị)

1. Push code lên **GitHub repo** (public hoặc private)
2. Vào [share.streamlit.io](https://share.streamlit.io)
3. Kết nối GitHub → chọn repo → chọn `app.py`
4. Click **Deploy** → URL public trong 2 phút

### Cách 2: Hugging Face Spaces

1. Tạo Space mới tại [huggingface.co/spaces](https://huggingface.co/spaces)
2. Chọn SDK: **Streamlit**
3. Upload toàn bộ code hoặc kết nối GitHub
4. Tự động deploy, URL dạng `https://huggingface.co/spaces/<user>/<space>`

---

## 📊 Ví dụ kết quả

```
URL: https://example.com
─────────────────────────────
Điểm SEO  : 52 / 100 (Hạng C)
Số từ     : 1,247
Thời gian : 0.8 phút đọc
Hình ảnh  : 12 (83% có alt)
Liên kết  : 34 (nội bộ: 22, ngoài: 12)
HTTPS     : ✅
Tốc độ    : 312ms
─────────────────────────────
⚠️  Quá ít liên kết ngoài
💡 Thêm thẻ <meta name="description">
💡 Thêm JSON-LD Schema
```

---

## 🛠️ Công nghệ sử dụng

| Thành phần | Công nghệ |
|------------|-----------|
| Web UI | Streamlit |
| Scraping | requests + BeautifulSoup4 |
| NLP | langdetect |
| Charts | Plotly (CDN, offline-capable) |
| Deploy | Streamlit Cloud / HF Spaces |

---

## 👥 Nhóm phát triển — Hackathon PTIT
