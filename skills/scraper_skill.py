"""
scraper_skill.py
================
Skill: Thu thập và trích xuất dữ liệu từ một URL trang web.

Đầu vào  : URL (str)
Đầu ra   : ScrapedData (dict) chứa metadata, nội dung, liên kết, hình ảnh
Phụ thuộc: requests, beautifulsoup4, langdetect
"""

from __future__ import annotations

import re
import time
import socket
import ipaddress
from dataclasses import dataclass, field, asdict
from typing import Optional
from urllib.parse import urlparse, urljoin

import requests
from bs4 import BeautifulSoup

# ──────────────────────────────────────────────
# Data Models
# ──────────────────────────────────────────────

@dataclass
class ScrapedData:
    url: str
    final_url: str = ""          # URL sau redirect
    status_code: int = 0
    content_type: str = ""
    page_title: str = ""
    meta_description: str = ""
    meta_keywords: str = ""
    language: str = "unknown"
    headings: dict = field(default_factory=dict)   # {"h1": [...], "h2": [...], ...}
    paragraphs: list = field(default_factory=list)
    all_text: str = ""
    word_count: int = 0
    links_internal: list = field(default_factory=list)
    links_external: list = field(default_factory=list)
    images: list = field(default_factory=list)     # [{"src": ..., "alt": ..., "has_alt": bool}]
    og_tags: dict = field(default_factory=dict)
    twitter_tags: dict = field(default_factory=dict)
    structured_data: list = field(default_factory=list)  # JSON-LD schemas
    canonical_url: str = ""
    has_https: bool = False
    response_time_ms: float = 0.0
    error: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)


# ──────────────────────────────────────────────
# SSRF Protection
# ──────────────────────────────────────────────

_PRIVATE_NETWORKS = [
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("::1/128"),
]

def _is_private_ip(hostname: str) -> bool:
    """Kiểm tra SSRF: block IP nội bộ."""
    try:
        ip = ipaddress.ip_address(socket.gethostbyname(hostname))
        return any(ip in net for net in _PRIVATE_NETWORKS)
    except Exception:
        return False


# ──────────────────────────────────────────────
# Core Scraper Skill
# ──────────────────────────────────────────────

class ScraperSkill:
    """
    Skill thu thập dữ liệu HTML từ một URL.
    Tất cả logic scraping nằm trong lớp này để agent có thể gọi.
    """

    HEADERS = {
        "User-Agent": "WebAnalyzerBot/1.0 (Educational Purpose)",
        "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "vi,en;q=0.9",
    }
    TIMEOUT = 15
    MAX_RESPONSE_MB = 10

    # ── Public API ──

    def run(self, url: str) -> ScrapedData:
        """
        Entry point của skill.
        Trả về ScrapedData kể cả khi có lỗi (error field được điền).
        """
        data = ScrapedData(url=url)
        try:
            self._validate_url(url, data)
            if data.error:
                return data
            self._fetch(url, data)
            if data.error:
                return data
            return data
        except Exception as exc:
            data.error = f"Lỗi không xác định: {exc}"
            return data

    # ── Internal Steps ──

    def _validate_url(self, url: str, data: ScrapedData) -> None:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https"):
            data.error = "URL phải bắt đầu bằng http:// hoặc https://"
            return
        if not parsed.hostname:
            data.error = "URL không hợp lệ (thiếu hostname)"
            return
        if _is_private_ip(parsed.hostname):
            data.error = "Không được phép truy cập địa chỉ IP nội bộ"
            return
        data.has_https = parsed.scheme == "https"

    def _fetch(self, url: str, data: ScrapedData) -> None:
        t0 = time.monotonic()
        try:
            resp = requests.get(
                url,
                headers=self.HEADERS,
                timeout=self.TIMEOUT,
                allow_redirects=True,
                stream=True,
            )
            data.response_time_ms = round((time.monotonic() - t0) * 1000, 1)
            data.status_code = resp.status_code
            data.final_url = resp.url
            data.content_type = resp.headers.get("Content-Type", "")

            if resp.status_code >= 400:
                data.error = f"HTTP {resp.status_code}"
                return

            # Giới hạn dung lượng tải về
            content_bytes = b""
            size = 0
            for chunk in resp.iter_content(8192):
                size += len(chunk)
                if size > self.MAX_RESPONSE_MB * 1024 * 1024:
                    data.error = "Trang quá lớn (> 10 MB)"
                    return
                content_bytes += chunk

            html = content_bytes.decode(resp.encoding or "utf-8", errors="replace")
            self._parse(html, data)

        except requests.Timeout:
            data.error = f"Timeout sau {self.TIMEOUT}s"
        except requests.ConnectionError as e:
            data.error = f"Không kết nối được: {e}"

    def _parse(self, html: str, data: ScrapedData) -> None:
        soup = BeautifulSoup(html, "html.parser")

        # Title
        title_tag = soup.find("title")
        data.page_title = title_tag.get_text(strip=True) if title_tag else ""

        # Meta tags
        for meta in soup.find_all("meta"):
            name = (meta.get("name") or meta.get("property") or "").lower()
            content = meta.get("content", "")
            if name == "description":
                data.meta_description = content
            elif name == "keywords":
                data.meta_keywords = content
            elif name.startswith("og:"):
                data.og_tags[name] = content
            elif name.startswith("twitter:"):
                data.twitter_tags[name] = content

        # Canonical
        canonical = soup.find("link", rel="canonical")
        if canonical:
            data.canonical_url = canonical.get("href", "")

        # Headings
        for tag in ["h1", "h2", "h3", "h4", "h5", "h6"]:
            data.headings[tag] = [
                h.get_text(strip=True) for h in soup.find_all(tag)
            ]

        # Paragraphs & text
        data.paragraphs = [
            p.get_text(strip=True)
            for p in soup.find_all("p")
            if p.get_text(strip=True)
        ]
        data.all_text = " ".join(
            soup.get_text(separator=" ", strip=True).split()
        )
        data.word_count = len(data.all_text.split())

        # Language detection
        data.language = self._detect_language(data.all_text)

        # Links
        base = data.final_url or data.url
        parsed_base = urlparse(base)
        for a in soup.find_all("a", href=True):
            href = urljoin(base, a["href"])
            parsed_href = urlparse(href)
            if parsed_href.netloc == parsed_base.netloc:
                data.links_internal.append(href)
            elif parsed_href.scheme in ("http", "https"):
                data.links_external.append(href)

        # Images
        for img in soup.find_all("img"):
            src = img.get("src", "")
            alt = img.get("alt", "")
            data.images.append({
                "src": urljoin(base, src) if src else "",
                "alt": alt,
                "has_alt": bool(alt.strip()),
            })

        # Structured data (JSON-LD)
        import json
        for script in soup.find_all("script", type="application/ld+json"):
            try:
                data.structured_data.append(json.loads(script.string or "{}"))
            except json.JSONDecodeError:
                pass

    @staticmethod
    def _detect_language(text: str) -> str:
        try:
            from langdetect import detect
            return detect(text[:2000]) if len(text) > 20 else "unknown"
        except Exception:
            return "unknown"


# ──────────────────────────────────────────────
# Quick test (chạy trực tiếp)
# ──────────────────────────────────────────────
if __name__ == "__main__":
    import json
    skill = ScraperSkill()
    result = skill.run("https://example.com")
    print(json.dumps(result.to_dict(), indent=2, ensure_ascii=False))
