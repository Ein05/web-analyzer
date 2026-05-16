# 📋 Pipeline Rules

## Mô tả
File cấu hình YAML định nghĩa toàn bộ quy tắc điều phối cho `WebAnalyzer AI Pipeline`. Đây là "constitution" (hiến pháp) của hệ thống — các agent và skill đều phải tuân theo.

---

## Vị trí file
```
rules/pipeline_rules.yaml
```

---

## Cấu trúc tổng quan

```yaml
version: "1.0"
pipeline_name: "WebAnalyzerPipeline"

input_rules:       # Quy tắc kiểm tra đầu vào
scraper_rules:     # Quy tắc thu thập dữ liệu
analyzer_rules:    # Quy tắc phân tích
visualizer_rules:  # Quy tắc tạo báo cáo
orchestrator_rules:# Quy tắc điều phối
security_rules:    # Quy tắc bảo mật
```

---

## 1. Input Rules

| Rule | Giá trị | Mô tả |
|---|---|---|
| URL scheme | `http`, `https` | Bắt buộc |
| Max URL length | 2048 ký tự | Giới hạn độ dài |
| Forbidden patterns | localhost, 127.0.0.1, 0.0.0.0 | Block địa chỉ nội bộ |
| Allowed content-type | `text/html`, `application/xhtml+xml` | Chỉ chấp nhận HTML |
| Reject content-type | `application/pdf`, `image/*`, `video/*` | Không hỗ trợ binary |

---

## 2. Scraper Rules

| Rule | Giá trị | Mô tả |
|---|---|---|
| `timeout_seconds` | 15 | Timeout mỗi request |
| `max_retries` | 3 | Số lần thử lại tối đa |
| `retry_delay_seconds` | 2 | Delay giữa các lần retry |
| `follow_redirects` | true | Theo redirect |
| `max_redirects` | 5 | Giới hạn redirect |
| `robots_txt.respect` | true | Tôn trọng robots.txt |
| `rate_limit.requests_per_minute` | 10 | Giới hạn tần suất |
| `max_response_size_mb` | 10 | Giới hạn kích thước |

### Extraction Targets
Các thành phần cần trích xuất:
`title`, `meta_description`, `headings` (h1–h6), `paragraphs`, `links`, `images`, `word_count`, `language`, `social_tags` (og, twitter), `structured_data` (JSON-LD)

---

## 3. Analyzer Rules

### SEO Scoring Weights

| Tiêu chí | Trọng số |
|---|---|
| `title_present` | 10 |
| `meta_description_present` | 10 |
| `h1_present` | 10 |
| `https_used` | 15 |
| `canonical_tag` | 5 |
| `og_tags` | 10 |
| `structured_data` | 10 |
| `image_alt_text` | 10 |
| `internal_links_count` | 10 |
| `page_load_speed` | 10 |

### Grade Thresholds

| Điểm | Hạng |
|---|---|
| ≥ 85 | A |
| ≥ 70 | B |
| ≥ 55 | C |
| ≥ 40 | D |
| < 40 | F |

### Performance Heuristics
- Ảnh nặng: > 500 KB → cảnh báo
- Quá nhiều link: > 200 → cảnh báo

---

## 4. Visualizer Rules

| Rule | Giá trị | Mô tả |
|---|---|---|
| `output_format` | `html` | Định dạng xuất |
| `chart_library` | `plotly` | Thư viện biểu đồ |
| `color_theme` | `dark` | Theme màu |

### Sections báo cáo

| ID | Tiêu đề | Charts |
|---|---|---|
| `overview` | Tổng quan | metadata_card, seo_score_gauge |
| `content` | Phân tích nội dung | word_count_bar, top_keywords_bar, heading_structure_tree |
| `links` | Phân tích liên kết | link_distribution_pie, internal_vs_external_bar |
| `seo` | Điểm SEO chi tiết | seo_radar_chart, checklist_table |
| `images` | Phân tích hình ảnh | image_count_card, alt_text_coverage_donut |

---

## 5. Orchestrator Rules

### Thứ tự thực thi

```
input_validator → scraper_agent → analyzer_agent → visualizer_agent
```

### Chính sách lỗi

| Agent | Khi lỗi | Hành vi |
|---|---|---|
| `scraper_agent` | `abort` | Dừng toàn bộ pipeline |
| `analyzer_agent` | `partial` | Tiếp tục với dữ liệu có được |
| `visualizer_agent` | `retry` | Thử lại 1 lần |

| Tham số | Giá trị |
|---|---|
| `max_pipeline_duration_seconds` | 60 |
| `cache_results` | true |
| `cache_ttl_minutes` | 30 |

---

## 6. Security Rules

| Rule | Giá trị | Mô tả |
|---|---|---|
| `sanitize_html_output` | true | Lọc HTML output |
| `block_ssrf_ips` | 10.x, 172.16.x, 192.168.x, 169.254.x | Block SSRF |
| `max_response_size_mb` | 10 | Giới hạn kích thước |
| `no_credential_in_url` | true | Không cho `user:pass@host` |

---

## Quan hệ với code

| Rule Section | Được áp dụng trong |
|---|---|
| `input_rules` | `InputValidatorAgent` |
| `scraper_rules` | `ScraperSkill` |
| `analyzer_rules` | `AnalyzerSkill` → `SEOChecklist` |
| `visualizer_rules` | `VisualizerSkill` |
| `orchestrator_rules` | `OrchestratorAgent` |
| `security_rules` | `ScraperSkill._validate_url()` |

> **Lưu ý:** Một số rule hiện được hardcode trong code (chưa đọc trực tiếp từ YAML) để đơn giản hóa. Phiên bản nâng cao có thể dùng `pyyaml` để load rule động.
