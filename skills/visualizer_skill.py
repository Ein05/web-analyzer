"""
visualizer_skill.py
===================
Skill: Tạo báo cáo HTML trực quan từ kết quả phân tích.

Đầu vào  : AnalysisResult (dict)
Đầu ra   : str (HTML đầy đủ, self-contained, dùng Plotly CDN)

Không cần cài đặt thêm thư viện ngoài plotly.
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Dict


# ──────────────────────────────────────────────
# Color Palette (Dark Theme)
# ──────────────────────────────────────────────

PALETTE = {
    "bg_dark":   "#0f1117",
    "bg_card":   "#1a1d27",
    "accent1":   "#6c63ff",
    "accent2":   "#00d4aa",
    "accent3":   "#ff6b6b",
    "accent4":   "#ffd93d",
    "text":      "#e2e8f0",
    "text_muted":"#94a3b8",
    "border":    "#2d3748",
}

GRADE_COLORS = {
    "A": "#00d4aa",
    "B": "#6c63ff",
    "C": "#ffd93d",
    "D": "#ff9f43",
    "F": "#ff6b6b",
}


# ──────────────────────────────────────────────
# Plotly Chart Builders (JSON specs)
# ──────────────────────────────────────────────

class _ChartBuilder:
    """Tạo Plotly figure specs (Python dict → JSON)."""

    @staticmethod
    def seo_gauge(score: int, grade: str) -> dict:
        color = GRADE_COLORS.get(grade, "#ffffff")
        return {
            "data": [{
                "type": "indicator",
                "mode": "gauge+number+delta",
                "value": score,
                "title": {"text": f"Điểm SEO — Hạng {grade}", "font": {"color": PALETTE["text"], "size": 16}},
                "gauge": {
                    "axis": {"range": [0, 100], "tickcolor": PALETTE["text_muted"]},
                    "bar": {"color": color},
                    "bgcolor": PALETTE["bg_card"],
                    "bordercolor": PALETTE["border"],
                    "steps": [
                        {"range": [0, 40],  "color": "#1e1e2e"},
                        {"range": [40, 70], "color": "#252535"},
                        {"range": [70, 100],"color": "#2a2a3e"},
                    ],
                    "threshold": {"line": {"color": color, "width": 4}, "value": score},
                },
                "number": {"font": {"color": color, "size": 48}},
            }],
            "layout": {
                "paper_bgcolor": PALETTE["bg_card"],
                "font": {"color": PALETTE["text"]},
                "height": 300,
                "margin": {"t": 60, "b": 20, "l": 20, "r": 20},
            }
        }

    @staticmethod
    def keyword_bar(keywords: list) -> dict:
        if not keywords:
            return {}
        words = [k["word"] for k in keywords[:10]]
        counts = [k["count"] for k in keywords[:10]]
        return {
            "data": [{
                "type": "bar",
                "x": counts[::-1],
                "y": words[::-1],
                "orientation": "h",
                "marker": {"color": PALETTE["accent1"], "opacity": 0.85},
                "text": counts[::-1],
                "textposition": "auto",
            }],
            "layout": {
                "title": {"text": "Top từ khóa xuất hiện nhiều nhất", "font": {"color": PALETTE["text"]}},
                "paper_bgcolor": PALETTE["bg_card"],
                "plot_bgcolor": PALETTE["bg_card"],
                "font": {"color": PALETTE["text"]},
                "xaxis": {"gridcolor": PALETTE["border"], "title": "Số lần xuất hiện"},
                "yaxis": {"gridcolor": PALETTE["border"]},
                "height": 350,
                "margin": {"l": 120, "r": 20, "t": 50, "b": 40},
            }
        }

    @staticmethod
    def link_pie(internal: int, external: int) -> dict:
        return {
            "data": [{
                "type": "pie",
                "labels": ["Liên kết nội bộ", "Liên kết ngoài"],
                "values": [internal, external],
                "marker": {"colors": [PALETTE["accent2"], PALETTE["accent3"]]},
                "hole": 0.45,
                "textinfo": "label+percent",
                "textfont": {"color": PALETTE["text"]},
            }],
            "layout": {
                "title": {"text": "Phân phối liên kết", "font": {"color": PALETTE["text"]}},
                "paper_bgcolor": PALETTE["bg_card"],
                "legend": {"font": {"color": PALETTE["text"]}},
                "height": 320,
                "margin": {"t": 60, "b": 20, "l": 20, "r": 20},
            }
        }

    @staticmethod
    def alt_donut(with_alt: int, without_alt: int) -> dict:
        return {
            "data": [{
                "type": "pie",
                "labels": ["Có thuộc tính alt", "Thiếu alt"],
                "values": [with_alt, without_alt],
                "marker": {"colors": [PALETTE["accent2"], PALETTE["accent3"]]},
                "hole": 0.55,
                "textinfo": "label+value",
                "textfont": {"color": PALETTE["text"]},
            }],
            "layout": {
                "title": {"text": "Độ phủ thuộc tính Alt của hình ảnh", "font": {"color": PALETTE["text"]}},
                "paper_bgcolor": PALETTE["bg_card"],
                "legend": {"font": {"color": PALETTE["text"]}},
                "height": 300,
                "margin": {"t": 60, "b": 20, "l": 20, "r": 20},
            }
        }

    @staticmethod
    def heading_bar(heading_counts: dict) -> dict:
        tags = [f"h{i}" for i in range(1, 7)]
        counts = [heading_counts.get(t, 0) for t in tags]
        colors = [PALETTE["accent1"], PALETTE["accent2"],
                  PALETTE["accent4"], PALETTE["accent3"],
                  "#a78bfa", "#67e8f9"]
        return {
            "data": [{
                "type": "bar",
                "x": tags,
                "y": counts,
                "marker": {"color": colors},
                "text": counts,
                "textposition": "auto",
            }],
            "layout": {
                "title": {"text": "Số lượng thẻ Heading", "font": {"color": PALETTE["text"]}},
                "paper_bgcolor": PALETTE["bg_card"],
                "plot_bgcolor": PALETTE["bg_card"],
                "font": {"color": PALETTE["text"]},
                "xaxis": {"gridcolor": PALETTE["border"]},
                "yaxis": {"gridcolor": PALETTE["border"], "title": "Số lượng"},
                "height": 300,
                "margin": {"t": 60, "b": 40, "l": 60, "r": 20},
            }
        }

    @staticmethod
    def seo_radar(checklist: dict) -> dict:
        labels = {
            "has_title": "Có Title",
            "title_length_ok": "Title đúng dài",
            "has_meta_description": "Có Meta Desc",
            "meta_desc_length_ok": "Meta Desc đúng dài",
            "has_h1": "Có H1",
            "single_h1": "Chỉ 1 H1",
            "uses_https": "HTTPS",
            "has_canonical": "Canonical",
            "has_og_tags": "OG Tags",
            "has_structured_data": "Schema",
            "images_have_alt": "Alt Images",
            "has_internal_links": "Liên kết nội",
        }
        cats = list(labels.values())
        vals = [1 if checklist.get(k, False) else 0 for k in labels]
        cats_closed = cats + [cats[0]]
        vals_closed = vals + [vals[0]]
        return {
            "data": [{
                "type": "scatterpolar",
                "r": vals_closed,
                "theta": cats_closed,
                "fill": "toself",
                "fillcolor": "rgba(108,99,255,0.25)",
                "line": {"color": PALETTE["accent1"]},
                "name": "SEO Checklist",
            }],
            "layout": {
                "title": {"text": "Radar SEO", "font": {"color": PALETTE["text"]}},
                "polar": {
                    "bgcolor": PALETTE["bg_card"],
                    "radialaxis": {"visible": True, "range": [0, 1], "gridcolor": PALETTE["border"]},
                    "angularaxis": {"gridcolor": PALETTE["border"]},
                },
                "paper_bgcolor": PALETTE["bg_card"],
                "font": {"color": PALETTE["text"]},
                "height": 380,
                "margin": {"t": 60, "b": 40, "l": 60, "r": 60},
            }
        }

    @staticmethod
    def key_phrases_bar(phrases: list) -> dict:
        """Bar chart cụm từ khóa nổi bật."""
        if not phrases:
            return {}
        labels  = [p["phrase"] for p in phrases[:10]][::-1]
        counts  = [p["count"]  for p in phrases[:10]][::-1]
        colors  = [PALETTE["accent2"]] * len(labels)
        return {
            "data": [{
                "type": "bar",
                "x": counts,
                "y": labels,
                "orientation": "h",
                "marker": {"color": colors, "opacity": 0.85},
                "text": counts,
                "textposition": "auto",
            }],
            "layout": {
                "title": {"text": "Cụm từ / cụm ý nổi bật", "font": {"color": PALETTE["text"]}},
                "paper_bgcolor": PALETTE["bg_card"],
                "plot_bgcolor":  PALETTE["bg_card"],
                "font": {"color": PALETTE["text"]},
                "xaxis": {"gridcolor": PALETTE["border"], "title": "Tần suất"},
                "yaxis": {"gridcolor": PALETTE["border"]},
                "height": 360,
                "margin": {"l": 180, "r": 20, "t": 50, "b": 40},
            }
        }

    @staticmethod
    def topic_radar(topics: list) -> dict:
        """Horizontal bar thể hiện điểm liên quan của từng chủ đề."""
        if not topics:
            return {}
        names  = [t["topic"][:40] for t in topics][::-1]
        scores = [t["relevance_score"] for t in topics][::-1]
        bar_colors = [PALETTE["accent1"], PALETTE["accent2"],
                      PALETTE["accent4"], PALETTE["accent3"], "#a78bfa"]
        colors = [bar_colors[i % len(bar_colors)] for i in range(len(names))]
        return {
            "data": [{
                "type": "bar",
                "x": scores,
                "y": names,
                "orientation": "h",
                "marker": {"color": colors, "opacity": 0.85},
                "text": [f"{s:.0%}" for s in scores],
                "textposition": "auto",
            }],
            "layout": {
                "title": {"text": "Mức độ liên quan của từng chủ đề", "font": {"color": PALETTE["text"]}},
                "paper_bgcolor": PALETTE["bg_card"],
                "plot_bgcolor":  PALETTE["bg_card"],
                "font": {"color": PALETTE["text"]},
                "xaxis": {"gridcolor": PALETTE["border"], "range": [0, 1.1], "title": "Tỷ lệ liên quan"},
                "yaxis": {"gridcolor": PALETTE["border"]},
                "height": 320,
                "margin": {"l": 200, "r": 20, "t": 50, "b": 40},
            }
        }


# ──────────────────────────────────────────────
# HTML Report Builder
# ──────────────────────────────────────────────

class VisualizerSkill:
    """
    Skill tạo báo cáo HTML tự chứa (self-contained) từ AnalysisResult.
    Dùng Plotly qua CDN — không cần cài đặt.
    """

    def run(self, analysis: Dict[str, Any]) -> str:
        """
        Trả về chuỗi HTML báo cáo đầy đủ.
        analysis: AnalysisResult.to_dict()
        """
        cb = _ChartBuilder()
        charts = {
            "seo_gauge":        cb.seo_gauge(analysis["seo_score"], analysis["seo_grade"]),
            "keyword_bar":      cb.keyword_bar(analysis.get("top_keywords", [])),
            "link_pie":         cb.link_pie(analysis["internal_link_count"], analysis["external_link_count"]),
            "alt_donut":        cb.alt_donut(
                                    analysis["images_with_alt"],
                                    analysis["image_count"] - analysis["images_with_alt"]
                                ),
            "heading_bar":      cb.heading_bar(analysis.get("heading_counts", {})),
            "seo_radar":        cb.seo_radar(analysis.get("seo_checklist", {})),
            "key_phrases_bar":  cb.key_phrases_bar(analysis.get("summary", {}).get("key_phrases", [])),
            "topic_radar":      cb.topic_radar(analysis.get("summary", {}).get("main_topics", [])),
        }
        return self._build_html(analysis, charts)

    # ── HTML Template ─────────────────────────

    def _build_html(self, a: dict, charts: dict) -> str:
        grade = a["seo_grade"]
        grade_color = GRADE_COLORS.get(grade, "#fff")
        now = datetime.now().strftime("%H:%M:%S %d/%m/%Y")
        seo = a.get("seo_checklist", {})
        warnings = a.get("warnings", [])
        suggestions = a.get("suggestions", [])

        def chart_json(key: str) -> str:
            c = charts.get(key, {})
            return json.dumps(c) if c else "null"

        def checklist_rows() -> str:
            items = {
                "has_title": "Có thẻ Title",
                "title_length_ok": "Độ dài Title (30-60 ký tự)",
                "has_meta_description": "Có Meta Description",
                "meta_desc_length_ok": "Độ dài Meta Desc (70-160 ký tự)",
                "has_h1": "Có thẻ H1",
                "single_h1": "Chỉ có 1 thẻ H1",
                "uses_https": "Sử dụng HTTPS",
                "has_canonical": "Có thẻ Canonical",
                "has_og_tags": "Có Open Graph Tags",
                "has_twitter_tags": "Có Twitter Card Tags",
                "has_structured_data": "Có JSON-LD Schema",
                "images_have_alt": "Ảnh có thuộc tính Alt ≥ 80%",
                "has_internal_links": "Có liên kết nội bộ",
                "has_meta_keywords": "Có Meta Keywords",
            }
            rows = ""
            for key, label in items.items():
                ok = seo.get(key, False)
                icon = "✅" if ok else "❌"
                status = "Đạt" if ok else "Chưa đạt"
                cls = "pass" if ok else "fail"
                rows += f"""
                <tr class="{cls}">
                  <td>{icon}</td>
                  <td>{label}</td>
                  <td><span class="badge-{cls}">{status}</span></td>
                </tr>"""
            return rows

        def hints_html(items: list, cls: str, title: str) -> str:
            if not items:
                return ""
            lis = "".join(f"<li>{item}</li>" for item in items)
            return f"""
            <div class="hints-box {cls}">
              <h4>{title}</h4>
              <ul>{lis}</ul>
            </div>"""

        def main_idea_section() -> str:
            sm = a.get("summary", {})
            if not sm or sm.get("error"):
                return ""

            # ── Nhận xét tổng thể ──
            assess    = sm.get("overall_assessment", "")
            density   = sm.get("info_density", "medium")
            ctype     = sm.get("content_type", "general")
            focus     = sm.get("primary_focus", "")
            sentences = sm.get("key_sentences", [])
            topics    = sm.get("main_topics", [])
            phrases   = sm.get("key_phrases", [])

            type_labels = {
                "news":      "Tin tức / Báo chí",
                "blog":      "Blog / Chia sẻ",
                "docs":      "Tài liệu kỹ thuật",
                "ecommerce": "Thương mại điện tử",
                "general":   "Thông tin chung",
            }
            density_vi = {"high": "Cao", "medium": "Trung bình", "low": "Thấp"}
            ctype_label   = type_labels.get(ctype, ctype)
            density_label = density_vi.get(density, density)

            # ── Câu tóm tắt ──
            sent_html = ""
            if sentences:
                lis = "".join(f"<li>{s}</li>" for s in sentences)
                sent_html = f"""
                <div class="key-sentences" style="margin-top:16px;">
                  <h4 style="font-size:.9rem;color:{PALETTE['text_muted']};margin-bottom:10px;">
                    Các câu quan trọng nhất (trích xuất tự động)
                  </h4>
                  <ol>{lis}</ol>
                </div>"""

            # ── Chủ đề ──
            topic_chips = ""
            if topics:
                chips = "".join(
                    f'<span class="topic-chip">{t["topic"]}</span>'
                    for t in topics
                )
                topic_chips = f"""
                <div style="margin-top:16px;">
                  <h4 style="font-size:.9rem;color:{PALETTE['text_muted']};margin-bottom:8px;">
                    Chủ đề phát hiện
                  </h4>
                  <div class="topic-chips">{chips}</div>
                </div>"""

            # ── Cụm từ ──
            phrase_tags = ""
            if phrases:
                tags = "".join(
                    f'<span class="phrase-tag">{p["phrase"]} <strong>×{p["count"]}</strong></span>'
                    for p in phrases[:12]
                )
                phrase_tags = f"""
                <div style="margin-top:16px;">
                  <h4 style="font-size:.9rem;color:{PALETTE['text_muted']};margin-bottom:8px;">
                    Cụm từ / ngữ nổi bật
                  </h4>
                  <div>{tags}</div>
                </div>"""

            return f"""
  <!-- ─── Y CHINH ─── -->
  <div class="section-title">&#129504; Phân tích Ý chính</div>

  <div class="summary-card">
    <!-- Meta badges -->
    <div style="margin-bottom:16px;display:flex;flex-wrap:wrap;align-items:center;gap:8px;">
      <span class="summary-badge">&#128196; {ctype_label}</span>
      <span class="summary-badge">&#127919; Trọng tâm: {focus}</span>
      <span class="density-badge density-{density}">Mật độ thông tin: {density_label}</span>
    </div>

    <!-- Nhận xét -->
    <div class="assessment-box">{assess}</div>

    {sent_html}
    {topic_chips}
    {phrase_tags}
  </div>

  <!-- Charts ý chính -->
  <div class="chart-grid">
    <div class="chart-box" id="topic-bar"></div>
    <div class="chart-box" id="key-phrases-bar"></div>
  </div>"""


        return f"""<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Báo cáo phân tích: {a['page_title'] or a['url']}</title>
  <script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap" rel="stylesheet">
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: 'Inter', sans-serif;
      background: {PALETTE['bg_dark']};
      color: {PALETTE['text']};
      min-height: 100vh;
    }}
    /* ─── Header ─── */
    .header {{
      background: linear-gradient(135deg, #1a1d27 0%, #0f1117 100%);
      border-bottom: 1px solid {PALETTE['border']};
      padding: 24px 40px;
    }}
    .header h1 {{
      font-size: 1.6rem;
      font-weight: 700;
      background: linear-gradient(90deg, {PALETTE['accent1']}, {PALETTE['accent2']});
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
      margin-bottom: 4px;
    }}
    .header .url {{
      font-size: 0.85rem;
      color: {PALETTE['text_muted']};
      word-break: break-all;
    }}
    .header .meta {{
      font-size: 0.78rem;
      color: {PALETTE['text_muted']};
      margin-top: 8px;
    }}
    /* ─── Layout ─── */
    .container {{
      max-width: 1280px;
      margin: 0 auto;
      padding: 32px 24px;
    }}
    .section-title {{
      font-size: 1.1rem;
      font-weight: 600;
      color: {PALETTE['accent2']};
      margin: 36px 0 16px;
      padding-bottom: 8px;
      border-bottom: 1px solid {PALETTE['border']};
      display: flex;
      align-items: center;
      gap: 8px;
    }}
    /* ─── Stat Cards ─── */
    .cards {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
      gap: 16px;
      margin-bottom: 8px;
    }}
    .card {{
      background: {PALETTE['bg_card']};
      border: 1px solid {PALETTE['border']};
      border-radius: 12px;
      padding: 20px 16px;
      transition: transform .2s, border-color .2s;
    }}
    .card:hover {{ transform: translateY(-3px); border-color: {PALETTE['accent1']}; }}
    .card .value {{
      font-size: 2rem;
      font-weight: 700;
      color: {PALETTE['accent1']};
    }}
    .card .label {{ font-size: 0.8rem; color: {PALETTE['text_muted']}; margin-top: 4px; }}
    /* Grade card */
    .grade-card .value {{ color: {grade_color}; font-size: 2.8rem; }}
    /* ─── Chart Grid ─── */
    .chart-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(480px, 1fr));
      gap: 20px;
      margin-bottom: 24px;
    }}
    .chart-box {{
      background: {PALETTE['bg_card']};
      border: 1px solid {PALETTE['border']};
      border-radius: 12px;
      padding: 8px;
      overflow: hidden;
    }}
    /* ─── Checklist Table ─── */
    .checklist-table {{
      width: 100%;
      border-collapse: collapse;
      background: {PALETTE['bg_card']};
      border-radius: 12px;
      overflow: hidden;
    }}
    .checklist-table th {{
      background: #252535;
      padding: 12px 16px;
      text-align: left;
      font-size: 0.82rem;
      color: {PALETTE['text_muted']};
      text-transform: uppercase;
      letter-spacing: .05em;
    }}
    .checklist-table td {{ padding: 10px 16px; font-size: 0.9rem; border-bottom: 1px solid {PALETTE['border']}; }}
    .badge-pass {{ background: rgba(0,212,170,.15); color: {PALETTE['accent2']}; padding: 2px 10px; border-radius: 999px; font-size: .78rem; }}
    .badge-fail {{ background: rgba(255,107,107,.15); color: {PALETTE['accent3']}; padding: 2px 10px; border-radius: 999px; font-size: .78rem; }}
    /* ─── Hints ─── */
    .hints-box {{ border-radius: 10px; padding: 16px 20px; margin: 12px 0; }}
    .hints-box h4 {{ font-size: .9rem; font-weight: 600; margin-bottom: 8px; }}
    .hints-box ul {{ list-style: none; display: flex; flex-direction: column; gap: 6px; }}
    .hints-box li {{ font-size: .88rem; color: {PALETTE['text']}; }}
    .warning  {{ background: rgba(255,107,107,.1); border: 1px solid rgba(255,107,107,.3); }}
    .warning h4 {{ color: {PALETTE['accent3']}; }}
    .suggest  {{ background: rgba(108,99,255,.1); border: 1px solid rgba(108,99,255,.3); }}
    .suggest h4 {{ color: {PALETTE['accent1']}; }}
    /* ─── Summary / Y chinh ─── */
    .summary-card {{
      background: {PALETTE['bg_card']};
      border: 1px solid {PALETTE['border']};
      border-radius: 12px;
      padding: 24px;
      margin-bottom: 20px;
    }}
    .summary-badge {{
      display: inline-block;
      background: rgba(108,99,255,.18);
      color: {PALETTE['accent1']};
      border: 1px solid rgba(108,99,255,.4);
      border-radius: 8px;
      padding: 6px 14px;
      font-size: .82rem;
      font-weight: 600;
      margin-right: 8px;
      margin-bottom: 8px;
    }}
    .density-badge {{
      display: inline-block;
      padding: 4px 12px;
      border-radius: 999px;
      font-size: .78rem;
      font-weight: 600;
    }}
    .density-high   {{ background: rgba(0,212,170,.2); color:{PALETTE['accent2']}; }}
    .density-medium {{ background: rgba(255,217,61,.2); color:{PALETTE['accent4']}; }}
    .density-low    {{ background: rgba(255,107,107,.2); color:{PALETTE['accent3']}; }}
    .assessment-box {{
      background: linear-gradient(135deg, rgba(108,99,255,.08), rgba(0,212,170,.06));
      border: 1px solid rgba(108,99,255,.25);
      border-radius: 10px;
      padding: 16px 20px;
      font-size: .92rem;
      line-height: 1.7;
      color: {PALETTE['text']};
      margin-bottom: 16px;
    }}
    .key-sentences ol {{
      padding-left: 20px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }}
    .key-sentences li {{
      font-size: .9rem;
      line-height: 1.65;
      color: {PALETTE['text']};
      padding: 8px 12px;
      background: rgba(255,255,255,.03);
      border-left: 3px solid {PALETTE['accent1']};
      border-radius: 0 6px 6px 0;
    }}
    .topic-chips {{ display: flex; flex-wrap: wrap; gap: 8px; margin: 12px 0; }}
    .topic-chip {{
      background: rgba(0,212,170,.12);
      color: {PALETTE['accent2']};
      border: 1px solid rgba(0,212,170,.3);
      border-radius: 999px;
      padding: 5px 14px;
      font-size: .82rem;
      font-weight: 500;
    }}
    .phrase-tag {{
      display: inline-block;
      background: rgba(255,217,61,.1);
      color: {PALETTE['accent4']};
      border: 1px solid rgba(255,217,61,.25);
      border-radius: 6px;
      padding: 4px 10px;
      font-size: .8rem;
      margin: 3px;
    }}
    /* ─── Footer ─── */
    .footer {{ text-align: center; padding: 32px; color: {PALETTE['text_muted']}; font-size: .8rem; margin-top: 40px; border-top: 1px solid {PALETTE['border']}; }}
  </style>
</head>
<body>

<div class="header">
  <h1>🔍 Báo cáo Phân tích Trang Web</h1>
  <div class="url">🌐 {a['url']}</div>
  <div class="meta">
    Tiêu đề: <strong style="color:{PALETTE['text']}">{a['page_title'] or '—'}</strong> &nbsp;|&nbsp;
    Ngôn ngữ: <strong>{a['language'].upper()}</strong> &nbsp;|&nbsp;
    Tạo lúc: {now}
  </div>
</div>

<div class="container">

  <!-- ─── OVERVIEW ─── -->
  <div class="section-title">📊 Tổng quan</div>
  <div class="cards">
    <div class="card grade-card">
      <div class="value">{grade}</div>
      <div class="label">Hạng SEO</div>
    </div>
    <div class="card">
      <div class="value" style="color:{PALETTE['accent2']}">{a['seo_score']}</div>
      <div class="label">Điểm SEO / 100</div>
    </div>
    <div class="card">
      <div class="value">{a['word_count']:,}</div>
      <div class="label">Tổng số từ</div>
    </div>
    <div class="card">
      <div class="value">{a['reading_time_min']}'</div>
      <div class="label">Thời gian đọc</div>
    </div>
    <div class="card">
      <div class="value">{a['image_count']}</div>
      <div class="label">Hình ảnh</div>
    </div>
    <div class="card">
      <div class="value">{a['total_link_count']}</div>
      <div class="label">Liên kết</div>
    </div>
    <div class="card">
      <div class="value">{a['response_time_ms']:.0f}ms</div>
      <div class="label">Tốc độ phản hồi</div>
    </div>
    <div class="card">
      <div class="value">{'🔒' if a['has_https'] else '⚠️'}</div>
      <div class="label">{'HTTPS' if a['has_https'] else 'HTTP (Không an toàn)'}</div>
    </div>
  </div>

  <!-- ─── SEO GAUGE + RADAR ─── -->
  <div class="section-title">🎯 Điểm SEO</div>
  <div class="chart-grid">
    <div class="chart-box" id="seo-gauge"></div>
    <div class="chart-box" id="seo-radar"></div>
  </div>

  <!-- ─── CONTENT ─── -->
  <div class="section-title">📝 Phân tích nội dung</div>
  <div class="cards">
    <div class="card">
      <div class="value">{a['paragraph_count']}</div>
      <div class="label">Số đoạn văn</div>
    </div>
    <div class="card">
      <div class="value">{a['unique_word_count']:,}</div>
      <div class="label">Từ duy nhất</div>
    </div>
    <div class="card">
      <div class="value">{a['avg_words_per_paragraph']}</div>
      <div class="label">TB từ/đoạn</div>
    </div>
    <div class="card">
      <div class="value">{a['heading_depth']}</div>
      <div class="label">Độ sâu Heading</div>
    </div>
  </div>
  <div class="chart-grid">
    <div class="chart-box" id="keyword-bar"></div>
    <div class="chart-box" id="heading-bar"></div>
  </div>

  <!-- ─── LINKS + IMAGES ─── -->
  <div class="section-title">🔗 Liên kết & 🖼️ Hình ảnh</div>
  <div class="chart-grid">
    <div class="chart-box" id="link-pie"></div>
    <div class="chart-box" id="alt-donut"></div>
  </div>

  <!-- ─── SEO CHECKLIST ─── -->
  <div class="section-title">✅ SEO Checklist chi tiết</div>
  <table class="checklist-table">
    <thead>
      <tr><th>Trạng thái</th><th>Tiêu chí</th><th>Kết quả</th></tr>
    </thead>
    <tbody>
      {checklist_rows()}
    </tbody>
  </table>

  <!-- ─── Y CHINH ─── -->
  {main_idea_section()}

  <!-- ─── HINTS ─── -->
  {hints_html(warnings, 'warning', '⚠️ Cảnh báo')}
  {hints_html(suggestions, 'suggest', '💡 Gợi ý cải thiện')}

</div>

<div class="footer">
  Tạo bởi <strong>WebAnalyzer AI Pipeline</strong> — Hackathon PTIT
</div>

<script>
  const cfg = {{responsive: true, displayModeBar: false}};

  function renderChart(divId, spec) {{
    if (spec && document.getElementById(divId)) {{
      Plotly.newPlot(divId, spec.data, spec.layout, cfg);
    }}
  }}

  renderChart('seo-gauge',      {chart_json('seo_gauge')});
  renderChart('seo-radar',      {chart_json('seo_radar')});
  renderChart('keyword-bar',    {chart_json('keyword_bar')});
  renderChart('heading-bar',    {chart_json('heading_bar')});
  renderChart('link-pie',       {chart_json('link_pie')});
  renderChart('alt-donut',      {chart_json('alt_donut')});
  renderChart('key-phrases-bar',{chart_json('key_phrases_bar')});
  renderChart('topic-bar',      {chart_json('topic_radar')});
</script>

</body>
</html>"""


# ──────────────────────────────────────────────
# Quick test
# ──────────────────────────────────────────────
if __name__ == "__main__":
    from skills.scraper_skill import ScraperSkill
    from skills.analyzer_skill import AnalyzerSkill

    scraped = ScraperSkill().run("https://vnexpress.net").to_dict()
    analysis = AnalyzerSkill().run(scraped).to_dict()
    html = VisualizerSkill().run(analysis)

    out_path = "report_test.html"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"✅ Báo cáo đã lưu: {out_path}")
