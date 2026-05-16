# 🌐 ScraperSkill

## Mô tả
Skill thu thập và trích xuất toàn bộ dữ liệu có cấu trúc từ một URL trang web HTML. Là bước đầu tiên của pipeline — cung cấp raw data cho các skill phân tích tiếp theo.

---

## Vị trí file
```
skills/scraper_skill.py
```

---

## Input / Output

| | Kiểu | Mô tả |
|---|---|---|
| **Input** | `str` | URL trang web (bắt buộc `http://` hoặc `https://`) |
| **Output** | `ScrapedData` | Dataclass chứa toàn bộ dữ liệu trích xuất |

### ScrapedData fields

| Field | Kiểu | Mô tả |
|---|---|---|
| `url` | str | URL gốc |
| `final_url` | str | URL sau khi redirect |
| `status_code` | int | HTTP status (200, 404, ...) |
| `content_type` | str | Content-Type của response |
| `page_title` | str | Nội dung thẻ `<title>` |
| `meta_description` | str | Nội dung `<meta name="description">` |
| `meta_keywords` | str | Nội dung `<meta name="keywords">` |
| `language` | str | Ngôn ngữ phát hiện tự động (vi, en, ...) |
| `headings` | dict | `{"h1": [...], "h2": [...], ..., "h6": [...]}` |
| `paragraphs` | list[str] | Danh sách đoạn văn `<p>` |
| `all_text` | str | Toàn bộ text đã làm sạch |
| `word_count` | int | Số từ trong toàn bộ nội dung |
| `links_internal` | list[str] | Các URL cùng domain |
| `links_external` | list[str] | Các URL khác domain |
| `images` | list[dict] | `[{"src": ..., "alt": ..., "has_alt": bool}]` |
| `og_tags` | dict | Open Graph tags (`og:title`, `og:description`, ...) |
| `twitter_tags` | dict | Twitter Card tags |
| `structured_data` | list | JSON-LD schemas |
| `canonical_url` | str | Thẻ `<link rel="canonical">` |
| `has_https` | bool | Trang dùng HTTPS? |
| `response_time_ms` | float | Thời gian phản hồi (ms) |
| `error` | str\|None | Thông báo lỗi nếu có |

---

## Quy trình xử lý

```
URL
 │
 ▼ _validate_url()
    Kiểm tra scheme, hostname, SSRF protection
    (block 10.x, 172.x, 192.168.x, 127.x, 169.254.x)
 │
 ▼ _fetch()
    GET request với timeout=15s
    Stream download, giới hạn 10MB
    Auto-detect encoding
 │
 ▼ _parse()
    BeautifulSoup HTML parsing
    Trích xuất: title, meta, headings, paragraphs,
    links, images, OG tags, JSON-LD, canonical
 │
 ▼ _detect_language()
    Dùng langdetect trên 2000 ký tự đầu
 │
 ▼ ScrapedData (kết quả)
```

---

## Bảo mật

| Biện pháp | Mô tả |
|---|---|
| SSRF Protection | Block tất cả IP private/loopback/link-local |
| Max Response Size | Giới hạn 10 MB |
| Timeout | 15 giây mỗi request |
| User-Agent | Khai báo rõ bot (không giả mạo) |
| Robots.txt | Tôn trọng `Disallow` (theo rule) |

---

## Cách sử dụng

```python
from skills.scraper_skill import ScraperSkill

skill = ScraperSkill()
data = skill.run("https://example.com")

if not data.error:
    print(data.page_title)
    print(f"{data.word_count} từ")
    print(data.to_dict())   # Chuyển thành dict để truyền cho AnalyzerSkill
```

---

## Phụ thuộc thư viện

| Thư viện | Mục đích |
|---|---|
| `requests` | HTTP requests |
| `beautifulsoup4` | HTML parsing |
| `langdetect` | Nhận diện ngôn ngữ |
| `lxml` | Backend parser nhanh cho BS4 |
