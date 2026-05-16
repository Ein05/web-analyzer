"""
analyzer_skill.py
=================
Skill: Phân tích dữ liệu đã scrape và tính toán các chỉ số.

Đầu vào  : ScrapedData (dict hoặc dataclass)
Đầu ra   : AnalysisResult (dict) chứa điểm SEO, từ khóa, thống kê
"""

from __future__ import annotations

import re
import math
from collections import Counter
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List


# ──────────────────────────────────────────────
# Stopwords đơn giản (vi + en)
# ──────────────────────────────────────────────

_STOPWORDS_VI = {
    "và", "của", "là", "có", "được", "trong", "cho", "với", "một",
    "các", "này", "không", "đã", "khi", "đó", "hay", "nhưng", "vì",
    "nên", "thì", "để", "từ", "tại", "về", "theo", "bởi", "như",
    "ra", "vào", "lên", "xuống", "đến", "rằng", "cũng", "chỉ",
}
_STOPWORDS_EN = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to",
    "for", "of", "with", "by", "from", "is", "are", "was", "were",
    "be", "been", "being", "have", "has", "had", "do", "does", "did",
    "will", "would", "shall", "should", "may", "might", "can", "could",
    "not", "this", "that", "these", "those", "it", "its", "as", "if",
    "so", "than", "then", "when", "where", "who", "which", "what",
}
STOPWORDS = _STOPWORDS_VI | _STOPWORDS_EN


# ──────────────────────────────────────────────
# Data Models
# ──────────────────────────────────────────────

@dataclass
class SEOChecklist:
    has_title: bool = False
    title_length_ok: bool = False           # 30-60 ký tự
    has_meta_description: bool = False
    meta_desc_length_ok: bool = False       # 70-160 ký tự
    has_h1: bool = False
    single_h1: bool = False
    uses_https: bool = False
    has_canonical: bool = False
    has_og_tags: bool = False
    has_twitter_tags: bool = False
    has_structured_data: bool = False
    images_have_alt: bool = False           # > 80% ảnh có alt
    has_internal_links: bool = False
    has_meta_keywords: bool = False

    def score(self, weights: Dict[str, int] | None = None) -> int:
        """Tính điểm SEO (0–100)."""
        default_weights: Dict[str, int] = {
            "has_title": 8,
            "title_length_ok": 5,
            "has_meta_description": 10,
            "meta_desc_length_ok": 5,
            "has_h1": 10,
            "single_h1": 5,
            "uses_https": 15,
            "has_canonical": 5,
            "has_og_tags": 10,
            "has_twitter_tags": 5,
            "has_structured_data": 10,
            "images_have_alt": 8,
            "has_internal_links": 8,
            "has_meta_keywords": 6,
        }
        w = weights or default_weights
        total = sum(w.values())
        gained = sum(v for k, v in w.items() if getattr(self, k, False))
        return round(gained / total * 100)

    def grade(self) -> str:
        s = self.score()
        if s >= 85: return "A"
        if s >= 70: return "B"
        if s >= 55: return "C"
        if s >= 40: return "D"
        return "F"


@dataclass
class AnalysisResult:
    url: str = ""
    page_title: str = ""
    meta_description: str = ""
    language: str = "unknown"
    word_count: int = 0
    paragraph_count: int = 0
    unique_word_count: int = 0
    avg_words_per_paragraph: float = 0.0
    reading_time_min: float = 0.0           # ~200 từ/phút

    # Headings
    heading_counts: Dict[str, int] = field(default_factory=dict)
    heading_depth: int = 0                  # Cấp heading sâu nhất

    # Keywords
    top_keywords: List[Dict[str, Any]] = field(default_factory=list)  # [{word, count, tfidf}]

    # Links
    internal_link_count: int = 0
    external_link_count: int = 0
    total_link_count: int = 0
    link_ratio: float = 0.0                 # internal / total

    # Images
    image_count: int = 0
    images_with_alt: int = 0
    alt_coverage_pct: float = 0.0

    # SEO
    seo_checklist: Dict[str, Any] = field(default_factory=dict)
    seo_score: int = 0
    seo_grade: str = "F"

    # Performance hints
    warnings: List[str] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)

    # Raw meta
    og_tags: Dict[str, str] = field(default_factory=dict)
    has_https: bool = False
    response_time_ms: float = 0.0

    # Main idea analysis (từ SummarizerSkill)
    summary: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


# ──────────────────────────────────────────────
# Core Analyzer Skill
# ──────────────────────────────────────────────

class AnalyzerSkill:
    """
    Skill phân tích dữ liệu scrape thành chỉ số có ý nghĩa.
    """

    WORDS_PER_MINUTE = 200

    def run(self, scraped: Dict[str, Any]) -> AnalysisResult:
        """
        Entry point.
        scraped: kết quả ScrapedData.to_dict()
        """
        result = AnalysisResult(
            url=scraped.get("url", ""),
            page_title=scraped.get("page_title", ""),
            meta_description=scraped.get("meta_description", ""),
            language=scraped.get("language", "unknown"),
            has_https=scraped.get("has_https", False),
            response_time_ms=scraped.get("response_time_ms", 0.0),
            og_tags=scraped.get("og_tags", {}),
        )

        self._analyze_text(scraped, result)
        self._analyze_headings(scraped, result)
        self._analyze_links(scraped, result)
        self._analyze_images(scraped, result)
        self._analyze_seo(scraped, result)
        self._generate_hints(scraped, result)
        self._run_summarizer(scraped, result)
        return result

    # ── Text ──────────────────────────────────

    def _analyze_text(self, s: dict, r: AnalysisResult) -> None:
        all_text: str = s.get("all_text", "")
        paragraphs: list = s.get("paragraphs", [])

        words = all_text.lower().split()
        r.word_count = len(words)
        r.paragraph_count = len(paragraphs)
        r.unique_word_count = len(set(w for w in words if w.isalpha()))

        if paragraphs:
            para_word_counts = [len(p.split()) for p in paragraphs if p]
            r.avg_words_per_paragraph = round(
                sum(para_word_counts) / len(para_word_counts), 1
            )

        r.reading_time_min = round(r.word_count / self.WORDS_PER_MINUTE, 1)
        r.top_keywords = self._extract_keywords(words)

    def _extract_keywords(self, words: list, top_n: int = 15) -> list:
        """TF với lọc stopword và ký tự đặc biệt."""
        clean = [
            w for w in words
            if w.isalpha() and len(w) > 2 and w not in STOPWORDS
        ]
        total = len(clean) or 1
        freq = Counter(clean)
        return [
            {
                "word": word,
                "count": count,
                "tf": round(count / total, 4),
            }
            for word, count in freq.most_common(top_n)
        ]

    # ── Headings ──────────────────────────────

    def _analyze_headings(self, s: dict, r: AnalysisResult) -> None:
        headings: dict = s.get("headings", {})
        r.heading_counts = {tag: len(lst) for tag, lst in headings.items()}
        # Tìm cấp heading sâu nhất có nội dung
        for depth in range(6, 0, -1):
            if headings.get(f"h{depth}"):
                r.heading_depth = depth
                break

    # ── Links ─────────────────────────────────

    def _analyze_links(self, s: dict, r: AnalysisResult) -> None:
        internal = s.get("links_internal", [])
        external = s.get("links_external", [])
        r.internal_link_count = len(internal)
        r.external_link_count = len(external)
        r.total_link_count = r.internal_link_count + r.external_link_count
        if r.total_link_count:
            r.link_ratio = round(r.internal_link_count / r.total_link_count, 2)

    # ── Images ────────────────────────────────

    def _analyze_images(self, s: dict, r: AnalysisResult) -> None:
        images: list = s.get("images", [])
        r.image_count = len(images)
        r.images_with_alt = sum(1 for img in images if img.get("has_alt"))
        if r.image_count:
            r.alt_coverage_pct = round(r.images_with_alt / r.image_count * 100, 1)

    # ── SEO ───────────────────────────────────

    def _analyze_seo(self, s: dict, r: AnalysisResult) -> None:
        title = s.get("page_title", "")
        meta_desc = s.get("meta_description", "")
        h1s = s.get("headings", {}).get("h1", [])
        images = s.get("images", [])

        checklist = SEOChecklist(
            has_title=bool(title),
            title_length_ok=30 <= len(title) <= 60,
            has_meta_description=bool(meta_desc),
            meta_desc_length_ok=70 <= len(meta_desc) <= 160,
            has_h1=len(h1s) > 0,
            single_h1=len(h1s) == 1,
            uses_https=s.get("has_https", False),
            has_canonical=bool(s.get("canonical_url")),
            has_og_tags=bool(s.get("og_tags")),
            has_twitter_tags=bool(s.get("twitter_tags")),
            has_structured_data=bool(s.get("structured_data")),
            images_have_alt=(
                r.alt_coverage_pct >= 80 if r.image_count else True
            ),
            has_internal_links=r.internal_link_count > 0,
            has_meta_keywords=bool(s.get("meta_keywords")),
        )

        r.seo_checklist = asdict(checklist)
        r.seo_score = checklist.score()
        r.seo_grade = checklist.grade()

    # ── Summarizer ────────────────────────────

    def _run_summarizer(self, s: dict, r: AnalysisResult) -> None:
        """Chạy SummarizerSkill và lưu kết quả vào r.summary."""
        try:
            from skills.summarizer_skill import SummarizerSkill
            sr = SummarizerSkill().run(s, r.to_dict())
            r.summary = sr.to_dict()
        except Exception as exc:
            r.summary = {"error": str(exc)}

    # ── Hints ─────────────────────────────────

    def _generate_hints(self, s: dict, r: AnalysisResult) -> None:
        # Warnings
        if not r.has_https:
            r.warnings.append("⚠️  Trang dùng HTTP — thiếu bảo mật SSL/TLS")
        if r.response_time_ms > 3000:
            r.warnings.append(f"⚠️  Trang tải chậm ({r.response_time_ms:.0f}ms)")
        if r.total_link_count > 200:
            r.warnings.append(f"⚠️  Quá nhiều liên kết ({r.total_link_count}) — ảnh hưởng SEO")
        if r.alt_coverage_pct < 50 and r.image_count > 0:
            r.warnings.append(f"⚠️  Chỉ {r.alt_coverage_pct}% ảnh có thuộc tính alt")

        # Suggestions
        if not r.seo_checklist.get("has_meta_description"):
            r.suggestions.append("💡 Thêm thẻ <meta name='description'> để cải thiện SEO")
        if not r.seo_checklist.get("has_og_tags"):
            r.suggestions.append("💡 Thêm Open Graph tags để tối ưu chia sẻ mạng xã hội")
        if not r.seo_checklist.get("has_structured_data"):
            r.suggestions.append("💡 Thêm JSON-LD Schema để Google hiểu nội dung tốt hơn")
        if r.word_count < 300:
            r.suggestions.append("💡 Nội dung quá ngắn — hãy viết ít nhất 300 từ")
        if not r.seo_checklist.get("single_h1"):
            r.suggestions.append("💡 Mỗi trang nên có đúng một thẻ <h1>")


# ──────────────────────────────────────────────
# Quick test
# ──────────────────────────────────────────────
if __name__ == "__main__":
    import json
    from skills.scraper_skill import ScraperSkill

    scraped = ScraperSkill().run("https://vnexpress.net").to_dict()
    result = AnalyzerSkill().run(scraped)
    print(json.dumps(result.to_dict(), indent=2, ensure_ascii=False))
