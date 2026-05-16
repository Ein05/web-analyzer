"""
summarizer_skill.py
===================
Skill: Phân tích ý chính (main idea analysis) của trang web.

Kỹ thuật: Extractive Summarization thuần Python — không cần LLM/API.
  1. Tóm tắt trích xuất: chọn N câu quan trọng nhất theo điểm TF × vị trí
  2. Phát hiện chủ đề: nhóm từ khóa theo heading structure
  3. Cụm ý chính: phát hiện nhóm ngữ nghĩa (bigram/trigram nổi bật)
  4. Nhận xét tổng thể: loại nội dung, mức độ thông tin, trọng tâm

Đầu vào : ScrapedData dict + AnalysisResult dict
Đầu ra  : SummaryResult dict
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional


# ────────────────────────────────────────────────────────────
# Stopwords (vi + en)
# ────────────────────────────────────────────────────────────

_STOP_VI = {
    "và","của","là","có","được","trong","cho","với","một","các","này","không",
    "đã","khi","đó","hay","nhưng","vì","nên","thì","để","từ","tại","về","theo",
    "bởi","như","ra","vào","lên","xuống","đến","rằng","cũng","chỉ","đây","hơn",
    "sẽ","đang","những","mà","sau","trước","qua","cả","đều","hay","hoặc","lại",
    "rất","nhiều","ít","hãy","bạn","tôi","chúng","họ","bị","do","vậy","nếu",
}
_STOP_EN = {
    "the","a","an","and","or","but","in","on","at","to","for","of","with","by",
    "from","is","are","was","were","be","been","being","have","has","had","do",
    "does","did","will","would","shall","should","may","might","can","could",
    "not","this","that","these","those","it","its","as","if","so","than","then",
    "when","where","who","which","what","how","all","any","each","both","few",
    "more","most","other","some","such","no","nor","only","same","too","very",
    "just","about","above","after","before","between","into","through","during",
    "we","you","he","she","they","our","your","their","my","his","her","its",
    "also","however","therefore","thus","hence","while","since","although","though",
}
STOP = _STOP_VI | _STOP_EN


# ────────────────────────────────────────────────────────────
# Data Model
# ────────────────────────────────────────────────────────────

@dataclass
class SummaryResult:
    # Tóm tắt trích xuất (3–5 câu)
    key_sentences: List[str] = field(default_factory=list)

    # Chủ đề chính (phát hiện từ heading + keyword)
    main_topics: List[Dict[str, Any]] = field(default_factory=list)
    # [{"topic": str, "keywords": [str], "relevance_score": float}]

    # Cụm ý chính — bigram/trigram nổi bật
    key_phrases: List[Dict[str, Any]] = field(default_factory=list)
    # [{"phrase": str, "count": int}]

    # Phân loại nội dung
    content_type: str = "general"          # news | blog | docs | ecommerce | general
    content_type_confidence: float = 0.0

    # Nhận xét tổng thể
    overall_assessment: str = ""
    info_density: str = "medium"           # low | medium | high
    primary_focus: str = ""                # chủ đề trọng tâm chính

    # Meta
    sentence_count: int = 0
    summary_coverage_pct: float = 0.0     # % câu được chọn vào tóm tắt

    def to_dict(self) -> dict:
        return asdict(self)


# ────────────────────────────────────────────────────────────
# Core Skill
# ────────────────────────────────────────────────────────────

class SummarizerSkill:
    """
    Phân tích ý chính trang web hoàn toàn offline.

    Dùng thuật toán:
      - TextRank-lite: điểm câu = TF(từ trong câu) × position_weight
      - Bigram/Trigram frequency cho key phrases
      - Rule-based content classification
    """

    MAX_KEY_SENTENCES = 5
    MAX_KEY_PHRASES   = 10
    MAX_TOPICS        = 5

    def run(self, scraped: Dict[str, Any], analysis: Dict[str, Any]) -> SummaryResult:
        result = SummaryResult()

        paragraphs: list = scraped.get("paragraphs", [])
        headings:   dict = scraped.get("headings", {})
        all_text:   str  = scraped.get("all_text", "")
        top_kw:     list = analysis.get("top_keywords", [])

        # 1. Tách câu từ paragraphs
        sentences = self._split_sentences(paragraphs)
        result.sentence_count = len(sentences)

        # 2. Tóm tắt trích xuất
        if sentences:
            result.key_sentences = self._extract_key_sentences(sentences, top_kw)
            result.summary_coverage_pct = round(
                len(result.key_sentences) / max(len(sentences), 1) * 100, 1
            )

        # 3. Chủ đề chính từ heading + keyword clustering
        result.main_topics = self._detect_topics(headings, top_kw, all_text)

        # 4. Key phrases (bigram + trigram)
        result.key_phrases = self._extract_key_phrases(all_text)

        # 5. Phân loại nội dung
        result.content_type, result.content_type_confidence = \
            self._classify_content(scraped, analysis, all_text)

        # 6. Nhận xét tổng thể
        result.info_density   = self._info_density(analysis)
        result.primary_focus  = self._primary_focus(result.main_topics, top_kw)
        result.overall_assessment = self._build_assessment(result, analysis)

        return result

    # ── 1. Sentence Splitting ─────────────────────────────────

    def _split_sentences(self, paragraphs: list) -> List[str]:
        """Tách câu từ danh sách đoạn văn."""
        all_sents = []
        splitter = re.compile(r'(?<=[.!?])\s+(?=[A-ZÁÀẢÃẠĂẮẶẰẲẴÂẤẬẦẨẪĐÉÈẺẼẸÊẾỆỀỂỄÍÌỈĨỊÓÒỎÕỌÔỐỘỒỔỖƠỚỢỜỞỠÚÙỦŨỤƯỨỰỪỬỮÝỲỶỸỴ])')
        for para in paragraphs:
            para = para.strip()
            if not para or len(para) < 20:
                continue
            parts = splitter.split(para)
            for s in parts:
                s = s.strip()
                if len(s) > 30:
                    all_sents.append(s)
        return all_sents

    # ── 2. Extractive Summarization ───────────────────────────

    def _extract_key_sentences(
        self, sentences: List[str], top_kw: list
    ) -> List[str]:
        """
        TextRank-lite: điểm câu = tổng TF từ khóa × trọng số vị trí.
        Câu đầu trang được ưu tiên cao hơn (giả thuyết pyramid ngược).
        """
        kw_scores = {k["word"]: k["tf"] for k in top_kw}
        n = len(sentences)
        scored = []

        for i, sent in enumerate(sentences):
            words = re.findall(r'\w+', sent.lower())
            # TF score
            tf_sum = sum(kw_scores.get(w, 0) for w in words)
            # Position weight: câu đầu và cuối quan trọng hơn
            pos = i / max(n - 1, 1)
            pos_weight = 1.5 if pos < 0.2 else (1.2 if pos > 0.85 else 1.0)
            # Length penalty: câu quá ngắn hoặc quá dài bị phạt
            length_ok = 0.5 if len(words) < 6 or len(words) > 60 else 1.0
            score = tf_sum * pos_weight * length_ok
            scored.append((score, i, sent))

        # Sắp xếp theo điểm, giữ thứ tự gốc khi chọn
        scored.sort(key=lambda x: -x[0])
        top_indices = sorted(
            [idx for _, idx, _ in scored[:self.MAX_KEY_SENTENCES]]
        )
        return [sentences[i] for i in top_indices]

    # ── 3. Topic Detection ────────────────────────────────────

    def _detect_topics(
        self, headings: dict, top_kw: list, all_text: str
    ) -> List[Dict[str, Any]]:
        """
        Nhận diện chủ đề từ:
        - H2/H3 headings (cấu trúc nội dung)
        - Nhóm keyword nổi bật
        """
        topics = []
        kw_set = {k["word"] for k in top_kw[:20]}

        # Chủ đề từ heading H2/H3
        h2 = headings.get("h2", [])
        h3 = headings.get("h3", [])
        heading_topics = (h2 + h3)[:self.MAX_TOPICS]

        for h in heading_topics:
            h_words = [
                w.lower() for w in re.findall(r'\w+', h)
                if w.lower() not in STOP and len(w) > 2
            ]
            matched_kw = [w for w in h_words if w in kw_set]
            # Điểm liên quan: số keyword trùng / tổng keyword trong heading
            score = len(matched_kw) / max(len(h_words), 1)
            topics.append({
                "topic": h,
                "keywords": matched_kw[:5],
                "relevance_score": round(score, 2),
                "source": "heading",
            })

        # Nếu không có heading → dùng top keyword cluster
        if not topics and top_kw:
            # Nhóm keyword theo chữ cái đầu (proxy đơn giản)
            for kw in top_kw[:self.MAX_TOPICS]:
                topics.append({
                    "topic": kw["word"].capitalize(),
                    "keywords": [kw["word"]],
                    "relevance_score": round(min(kw["tf"] * 10, 1.0), 2),
                    "source": "keyword",
                })

        # Sắp xếp theo relevance
        topics.sort(key=lambda t: -t["relevance_score"])
        return topics[:self.MAX_TOPICS]

    # ── 4. Key Phrases ────────────────────────────────────────

    def _extract_key_phrases(self, text: str) -> List[Dict[str, Any]]:
        """Trích xuất bigram + trigram có ý nghĩa."""
        words = [
            w.lower() for w in re.findall(r'\b[a-zA-ZÀ-ỹ]{3,}\b', text)
        ]
        # Bigrams
        bigrams = [
            f"{words[i]} {words[i+1]}"
            for i in range(len(words) - 1)
            if words[i] not in STOP and words[i+1] not in STOP
        ]
        # Trigrams
        trigrams = [
            f"{words[i]} {words[i+1]} {words[i+2]}"
            for i in range(len(words) - 2)
            if words[i] not in STOP and words[i+2] not in STOP
        ]
        all_phrases = bigrams + trigrams
        freq = Counter(all_phrases)
        # Lọc: xuất hiện ít nhất 2 lần
        return [
            {"phrase": phrase, "count": count}
            for phrase, count in freq.most_common(self.MAX_KEY_PHRASES)
            if count >= 2
        ]

    # ── 5. Content Classification ─────────────────────────────

    _TYPE_SIGNALS = {
        "news": {
            "kw": {"tin tức","tin","bài viết","phóng viên","thông tin","báo","theo","ngày","hôm nay",
                   "news","article","reporter","published","editor","breaking"},
            "url_hints": ["news","tin","bao","vnexpress","dantri","tuoitre","thanhnien","bbc","cnn"],
        },
        "blog": {
            "kw": {"chia sẻ","kinh nghiệm","cá nhân","hướng dẫn","tips","trick","mình","tôi","blog",
                   "guide","tutorial","how to","my","experience","share","personal"},
            "url_hints": ["blog","medium","wordpress","blogspot","substack"],
        },
        "docs": {
            "kw": {"tài liệu","hướng dẫn","api","function","class","method","parameter","return",
                   "documentation","docs","reference","install","usage","example","syntax"},
            "url_hints": ["docs","documentation","dev","api","reference","readme"],
        },
        "ecommerce": {
            "kw": {"mua","bán","giá","sản phẩm","giỏ hàng","thanh toán","đặt hàng","khuyến mãi",
                   "buy","price","cart","checkout","product","shop","store","sale","discount"},
            "url_hints": ["shop","store","product","cart","buy","ecom","lazada","shopee","amazon","tiki"],
        },
    }

    def _classify_content(
        self, scraped: dict, analysis: dict, text: str
    ) -> tuple[str, float]:
        url     = scraped.get("url", "").lower()
        text_lc = text.lower()
        kw_set  = {k["word"] for k in analysis.get("top_keywords", [])}

        scores: Dict[str, int] = defaultdict(int)
        for ctype, signals in self._TYPE_SIGNALS.items():
            # URL hint
            for hint in signals["url_hints"]:
                if hint in url:
                    scores[ctype] += 3
            # Keyword match
            for kw in signals["kw"]:
                if kw in text_lc or kw in kw_set:
                    scores[ctype] += 1

        if not scores:
            return "general", 0.5

        best_type = max(scores, key=lambda t: scores[t])
        total = sum(scores.values()) or 1
        confidence = round(scores[best_type] / total, 2)
        return (best_type if confidence > 0.35 else "general"), confidence

    # ── 6. Assessment Helpers ─────────────────────────────────

    def _info_density(self, analysis: dict) -> str:
        wc = analysis.get("word_count", 0)
        unique = analysis.get("unique_word_count", 0)
        ratio = unique / max(wc, 1)
        if wc > 1500 and ratio > 0.35:
            return "high"
        if wc < 300 or ratio < 0.2:
            return "low"
        return "medium"

    def _primary_focus(self, topics: list, top_kw: list) -> str:
        if topics:
            best = max(topics, key=lambda t: t["relevance_score"])
            return best["topic"]
        if top_kw:
            return top_kw[0]["word"].capitalize()
        return "Chưa xác định"

    def _build_assessment(self, r: SummaryResult, analysis: dict) -> str:
        """Tạo nhận xét tổng thể dạng văn bản ngắn."""
        wc   = analysis.get("word_count", 0)
        lang = analysis.get("language", "unknown")
        seo  = analysis.get("seo_score", 0)

        type_labels = {
            "news":       "Trang tin tức / báo chí",
            "blog":       "Bài blog / chia sẻ kinh nghiệm",
            "docs":       "Tài liệu kỹ thuật / documentation",
            "ecommerce":  "Trang thương mại điện tử",
            "general":    "Trang web thông tin tổng quát",
        }
        density_labels = {
            "high":   "nhiều thông tin, nội dung chuyên sâu",
            "medium": "mật độ thông tin vừa phải",
            "low":    "nội dung còn khá thưa, ít thông tin",
        }
        type_label    = type_labels.get(r.content_type, "Trang web")
        density_label = density_labels.get(r.info_density, "")

        parts = [
            f"Đây là {type_label} ({lang.upper()}) với {wc:,} từ và {density_label}.",
        ]

        if r.primary_focus and r.primary_focus != "Chưa xác định":
            parts.append(f"Trọng tâm nội dung xoay quanh chủ đề: \"{r.primary_focus}\".")

        if r.main_topics:
            topic_names = [t["topic"] for t in r.main_topics[:3]]
            parts.append(f"Các chủ đề chính được đề cập: {', '.join(topic_names)}.")

        if seo < 55:
            parts.append("Trang cần cải thiện SEO để tăng khả năng tiếp cận.")
        elif seo >= 80:
            parts.append("SEO được tối ưu tốt.")

        return " ".join(parts)


# ────────────────────────────────────────────────────────────
# Quick test
# ────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import json, sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from skills.scraper_skill import ScraperSkill
    from skills.analyzer_skill import AnalyzerSkill

    url = "https://en.wikipedia.org/wiki/Artificial_intelligence"
    scraped  = ScraperSkill().run(url).to_dict()
    analysis = AnalyzerSkill().run(scraped).to_dict()
    summary  = SummarizerSkill().run(scraped, analysis)
    print(json.dumps(summary.to_dict(), indent=2, ensure_ascii=False))
