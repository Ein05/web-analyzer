"""
app.py
======
Giao diện Streamlit cho WebAnalyzer AI Pipeline.

Deploy miễn phí:
  - Streamlit Community Cloud: https://streamlit.io/cloud
  - Hugging Face Spaces (SDK=Streamlit)

Chạy local:
  streamlit run app.py
"""

import sys
import os
import time
import tempfile
import base64

import streamlit as st

# ── Path setup ────────────────────────────────
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from agents.orchestrator_agent import OrchestratorAgent

# ──────────────────────────────────────────────
# Page Config
# ──────────────────────────────────────────────
st.set_page_config(
    page_title="WebAnalyzer AI — Phân tích trang web",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ──────────────────────────────────────────────
# Custom CSS
# ──────────────────────────────────────────────
st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap');

  html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

  .main-title {
    font-size: 2.4rem;
    font-weight: 800;
    background: linear-gradient(90deg, #6c63ff, #00d4aa);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 4px;
  }
  .subtitle {
    color: #94a3b8;
    font-size: 1rem;
    margin-bottom: 24px;
  }
  .metric-card {
    background: #1a1d27;
    border: 1px solid #2d3748;
    border-radius: 12px;
    padding: 16px;
    text-align: center;
  }
  .metric-value { font-size: 1.8rem; font-weight: 700; color: #6c63ff; }
  .metric-label { font-size: 0.8rem; color: #94a3b8; margin-top: 2px; }
  .grade-badge {
    display: inline-block;
    font-size: 3rem;
    font-weight: 800;
    padding: 8px 24px;
    border-radius: 12px;
  }
  .step-indicator {
    display: flex;
    gap: 12px;
    margin: 16px 0;
    flex-wrap: wrap;
  }
  .step {
    padding: 6px 14px;
    border-radius: 20px;
    font-size: 0.82rem;
    font-weight: 600;
    border: 1px solid #2d3748;
    color: #94a3b8;
  }
  .step.active { background: #6c63ff20; border-color: #6c63ff; color: #6c63ff; }
  .step.done   { background: #00d4aa20; border-color: #00d4aa; color: #00d4aa; }
  .step.error  { background: #ff6b6b20; border-color: #ff6b6b; color: #ff6b6b; }
  .tip-box {
    background: #1a1d27;
    border-left: 4px solid #6c63ff;
    padding: 14px 18px;
    border-radius: 0 8px 8px 0;
    margin: 12px 0;
    font-size: 0.88rem;
    color: #94a3b8;
  }
</style>
""", unsafe_allow_html=True)

# ──────────────────────────────────────────────
# Header
# ──────────────────────────────────────────────
st.markdown('<div class="main-title">🔍 WebAnalyzer AI Pipeline</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">Nhập URL bất kỳ — nhận báo cáo phân tích trực quan trong vài giây</div>', unsafe_allow_html=True)

# ──────────────────────────────────────────────
# Input Section
# ──────────────────────────────────────────────
col_input, col_btn = st.columns([5, 1])
with col_input:
    url = st.text_input(
        label="URL trang web",
        placeholder="https://example.com",
        label_visibility="collapsed",
    )
with col_btn:
    analyze_btn = st.button("🚀 Phân tích", use_container_width=True, type="primary")

st.markdown("""
<div class="tip-box">
  💡 <strong>Thử với:</strong>
  <code>https://vnexpress.net</code> &nbsp;|&nbsp;
  <code>https://github.com</code> &nbsp;|&nbsp;
  <code>https://wikipedia.org</code>
</div>
""", unsafe_allow_html=True)

# ──────────────────────────────────────────────
# Analysis Pipeline
# ──────────────────────────────────────────────
if analyze_btn and url:
    url = url.strip()

    # ── Progress UI ──
    steps_placeholder = st.empty()
    status_text = st.empty()
    progress_bar = st.progress(0)

    def update_steps(active: int, failed: bool = False):
        labels = ["✅ Validate" if active > 0 else "⬜ Validate",
                  "✅ Scrape"   if active > 1 else ("❌ Scrape" if failed and active == 1 else "⬜ Scrape"),
                  "✅ Analyze"  if active > 2 else ("❌ Analyze" if failed and active == 2 else "⬜ Analyze"),
                  "✅ Visualize" if active > 3 else ("❌ Visualize" if failed and active == 3 else "⬜ Visualize")]
        steps_html = "".join(
            f'<span class="step {"done" if "✅" in l else ("error" if "❌" in l else "")}">{l}</span>'
            for l in labels
        )
        steps_placeholder.markdown(
            f'<div class="step-indicator">{steps_html}</div>',
            unsafe_allow_html=True,
        )

    update_steps(0)
    status_text.info("🔍 Đang kiểm tra URL...")
    progress_bar.progress(10)
    time.sleep(0.3)

    update_steps(1)
    status_text.info("🌐 Đang thu thập dữ liệu trang web...")
    progress_bar.progress(30)

    # ── Run Pipeline ──
    orchestrator = OrchestratorAgent(verbose=False)
    with st.spinner(""):
        state = orchestrator.run(url)

    progress_bar.progress(80)
    update_steps(2)
    status_text.info("📊 Đang tạo biểu đồ...")
    time.sleep(0.4)

    progress_bar.progress(100)
    update_steps(4)
    status_text.empty()
    progress_bar.empty()
    steps_placeholder.empty()

    # ── Results ──────────────────────────────
    if state.status == "failed":
        st.error(f"❌ Pipeline thất bại: {', '.join(state.errors)}")

    elif state.analysis:
        a = state.analysis
        grade_colors = {"A": "#00d4aa", "B": "#6c63ff", "C": "#ffd93d", "D": "#ff9f43", "F": "#ff6b6b"}
        grade_color = grade_colors.get(a["seo_grade"], "#fff")

        st.success(f"✅ Phân tích hoàn thành trong {state.timing.get('total_ms', 0):.0f}ms")

        # ── Metric Cards ──
        cols = st.columns(8)
        metrics = [
            (a["seo_grade"], "Hạng SEO"),
            (f"{a['seo_score']}/100", "Điểm SEO"),
            (f"{a['word_count']:,}", "Từ"),
            (f"{a['reading_time_min']}'", "Đọc"),
            (str(a['image_count']), "Hình ảnh"),
            (str(a['total_link_count']), "Liên kết"),
            (f"{a['response_time_ms']:.0f}ms", "Tốc độ"),
            ("🔒" if a['has_https'] else "⚠️", "HTTPS"),
        ]
        for col, (val, label) in zip(cols, metrics):
            col.markdown(
                f'<div class="metric-card"><div class="metric-value">{val}</div>'
                f'<div class="metric-label">{label}</div></div>',
                unsafe_allow_html=True,
            )

        st.divider()

        # ── Tabs: Báo cáo đầy đủ | Ý chính ──
        tab_report, tab_summary = st.tabs(["📋 Báo cáo trực quan đầy đủ", "🧠 Phân tích Ý chính"])

        with tab_report:
            if state.report_html:
                st.components.v1.html(state.report_html, height=2400, scrolling=True)
                b64 = base64.b64encode(state.report_html.encode()).decode()
                filename = f"report_{int(time.time())}.html"
                href = (
                    f'<a href="data:text/html;base64,{b64}" download="{filename}" style="text-decoration:none;">'
                    f'<button style="background:#6c63ff;color:#fff;border:none;padding:10px 24px;'
                    f'border-radius:8px;cursor:pointer;font-weight:600;margin-top:12px;">⬇️ Tải báo cáo HTML</button></a>'
                )
                st.markdown(href, unsafe_allow_html=True)

        with tab_summary:
            sm = a.get("summary", {})
            if not sm or sm.get("error"):
                st.info("Không có dữ liệu phân tích ý chính.")
            else:
                type_labels = {
                    "news":      "📰 Tin tức / Báo chí",
                    "blog":      "✍️ Blog / Chia sẻ",
                    "docs":      "📖 Tài liệu kỹ thuật",
                    "ecommerce": "🛒 Thương mại điện tử",
                    "general":   "🌐 Thông tin chung",
                }
                density_colors = {"high": "green", "medium": "orange", "low": "red"}
                density_labels = {"high": "🟢 Cao", "medium": "🟡 Trung bình", "low": "🔴 Thấp"}

                ctype   = sm.get("content_type", "general")
                density = sm.get("info_density", "medium")
                focus   = sm.get("primary_focus", "—")

                # ── Meta row ──
                c1, c2, c3 = st.columns(3)
                c1.metric("Loại nội dung", type_labels.get(ctype, ctype))
                c2.metric("Mật độ thông tin", density_labels.get(density, density))
                c3.metric("Trọng tâm chính", focus)

                st.markdown("---")

                # ── Nhận xét tổng thể ──
                assessment = sm.get("overall_assessment", "")
                if assessment:
                    st.markdown(
                        f'<div style="background:linear-gradient(135deg,rgba(108,99,255,.1),rgba(0,212,170,.07));'
                        f'border:1px solid rgba(108,99,255,.3);border-radius:10px;padding:16px 20px;'
                        f'font-size:.95rem;line-height:1.7;margin-bottom:16px;">{assessment}</div>',
                        unsafe_allow_html=True,
                    )

                # ── Câu tóm tắt ──
                sentences = sm.get("key_sentences", [])
                if sentences:
                    with st.expander("📌 Các câu quan trọng nhất (trích xuất tự động)", expanded=True):
                        for i, sent in enumerate(sentences, 1):
                            st.markdown(
                                f'<div style="border-left:3px solid #6c63ff;padding:8px 14px;'
                                f'margin:6px 0;background:rgba(255,255,255,.03);border-radius:0 6px 6px 0;">'
                                f'<strong style="color:#94a3b8;">#{i}</strong> {sent}</div>',
                                unsafe_allow_html=True,
                            )

                # ── Chủ đề + Key Phrases ──
                col_topics, col_phrases = st.columns(2)

                with col_topics:
                    topics = sm.get("main_topics", [])
                    if topics:
                        st.markdown("**🏷️ Chủ đề phát hiện**")
                        for t in topics:
                            score_pct = int(t.get("relevance_score", 0) * 100)
                            st.markdown(
                                f'<div style="display:flex;justify-content:space-between;align-items:center;'
                                f'background:rgba(0,212,170,.08);border:1px solid rgba(0,212,170,.2);'
                                f'border-radius:8px;padding:8px 14px;margin:4px 0;">'
                                f'<span style="color:#00d4aa;font-size:.88rem;">{t["topic"]}</span>'
                                f'<span style="color:#94a3b8;font-size:.78rem;">{score_pct}%</span>'
                                f'</div>',
                                unsafe_allow_html=True,
                            )

                with col_phrases:
                    phrases = sm.get("key_phrases", [])
                    if phrases:
                        st.markdown("**💬 Cụm từ / ngữ nổi bật**")
                        tags_html = "".join(
                            f'<span style="display:inline-block;background:rgba(255,217,61,.12);'
                            f'color:#ffd93d;border:1px solid rgba(255,217,61,.3);border-radius:6px;'
                            f'padding:4px 10px;margin:3px;font-size:.82rem;">'
                            f'{p["phrase"]} <strong>×{p["count"]}</strong></span>'
                            for p in phrases[:12]
                        )
                        st.markdown(f'<div style="line-height:2.2;">{tags_html}</div>', unsafe_allow_html=True)

        # ── Warnings / Suggestions ──
        if a.get("warnings"):
            with st.expander("⚠️ Cảnh báo", expanded=True):
                for w in a["warnings"]:
                    st.warning(w)

        if a.get("suggestions"):
            with st.expander("💡 Gợi ý cải thiện"):
                for s in a["suggestions"]:
                    st.info(s)

elif analyze_btn and not url:
    st.warning("⚠️ Vui lòng nhập URL trước khi phân tích")

# ──────────────────────────────────────────────
# Footer
# ──────────────────────────────────────────────
st.divider()
st.markdown(
    "<div style='text-align:center;color:#475569;font-size:.8rem;'>"
    "WebAnalyzer AI Pipeline — Hackathon PTIT | "
    "Deploy miễn phí trên <a href='https://streamlit.io/cloud' style='color:#6c63ff;'>Streamlit Cloud</a> "
    "hoặc <a href='https://huggingface.co/spaces' style='color:#6c63ff;'>Hugging Face Spaces</a>"
    "</div>",
    unsafe_allow_html=True,
)
