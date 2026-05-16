"""
orchestrator_agent.py
=====================
Agent điều phối toàn bộ pipeline phân tích trang web.

Luồng:
  URL → InputValidatorAgent → ScraperAgent → AnalyzerAgent → VisualizerAgent → HTML Report

Dùng pattern Agent-as-function: mỗi agent là một class với method .run().
"""

from __future__ import annotations

import time
from typing import Any, Dict, Optional

from skills.scraper_skill import ScraperSkill
from skills.analyzer_skill import AnalyzerSkill
from skills.visualizer_skill import VisualizerSkill


# ──────────────────────────────────────────────
# Pipeline State
# ──────────────────────────────────────────────

class PipelineState:
    """Trạng thái chia sẻ giữa các agent trong pipeline."""

    def __init__(self, url: str):
        self.url: str = url
        self.scraped: Optional[Dict[str, Any]] = None
        self.analysis: Optional[Dict[str, Any]] = None
        self.report_html: Optional[str] = None
        self.errors: list[str] = []
        self.timing: Dict[str, float] = {}
        self.status: str = "pending"   # pending | running | partial | done | failed

    def fail(self, agent_name: str, reason: str) -> None:
        self.errors.append(f"[{agent_name}] {reason}")
        self.status = "failed"

    def to_summary(self) -> dict:
        return {
            "url": self.url,
            "status": self.status,
            "errors": self.errors,
            "timing_ms": self.timing,
            "seo_score": self.analysis.get("seo_score") if self.analysis else None,
            "seo_grade": self.analysis.get("seo_grade") if self.analysis else None,
            "word_count": self.analysis.get("word_count") if self.analysis else None,
            "has_report": self.report_html is not None,
        }


# ──────────────────────────────────────────────
# Sub-Agents
# ──────────────────────────────────────────────

class InputValidatorAgent:
    """
    Agent kiểm tra đầu vào hợp lệ trước khi pipeline chạy.
    Quy tắc lấy từ pipeline_rules.yaml (hardcoded ở đây để đơn giản).
    """
    NAME = "InputValidatorAgent"

    FORBIDDEN_PATTERNS = ["localhost", "127.0.0.1", "0.0.0.0"]
    MAX_URL_LEN = 2048

    def run(self, state: PipelineState) -> bool:
        url = state.url.strip()

        if not url:
            state.fail(self.NAME, "URL không được để trống")
            return False

        if not (url.startswith("http://") or url.startswith("https://")):
            state.fail(self.NAME, "URL phải bắt đầu bằng http:// hoặc https://")
            return False

        if len(url) > self.MAX_URL_LEN:
            state.fail(self.NAME, f"URL quá dài (tối đa {self.MAX_URL_LEN} ký tự)")
            return False

        for pattern in self.FORBIDDEN_PATTERNS:
            if pattern in url:
                state.fail(self.NAME, f"Không chấp nhận địa chỉ nội bộ: {pattern}")
                return False

        # Chuẩn hóa URL
        state.url = url
        return True


class ScraperAgent:
    """
    Agent gọi ScraperSkill và lưu kết quả vào state.
    Quy tắc: nếu lỗi → abort pipeline.
    """
    NAME = "ScraperAgent"

    def run(self, state: PipelineState) -> bool:
        t0 = time.monotonic()
        skill = ScraperSkill()
        result = skill.run(state.url)
        state.timing["scraper_ms"] = round((time.monotonic() - t0) * 1000, 1)

        if result.error:
            state.fail(self.NAME, result.error)
            return False

        state.scraped = result.to_dict()
        return True


class AnalyzerAgent:
    """
    Agent gọi AnalyzerSkill.
    Quy tắc: nếu lỗi → partial (vẫn tiếp tục với dữ liệu trống).
    """
    NAME = "AnalyzerAgent"

    def run(self, state: PipelineState) -> bool:
        if not state.scraped:
            state.fail(self.NAME, "Không có dữ liệu scrape để phân tích")
            return False

        t0 = time.monotonic()
        try:
            skill = AnalyzerSkill()
            result = skill.run(state.scraped)
            state.timing["analyzer_ms"] = round((time.monotonic() - t0) * 1000, 1)
            state.analysis = result.to_dict()
            return True
        except Exception as exc:
            state.timing["analyzer_ms"] = round((time.monotonic() - t0) * 1000, 1)
            state.errors.append(f"[{self.NAME}] {exc}")
            state.status = "partial"
            return False


class VisualizerAgent:
    """
    Agent gọi VisualizerSkill để tạo báo cáo HTML.
    Quy tắc: nếu lỗi → thử lại 1 lần.
    """
    NAME = "VisualizerAgent"
    MAX_RETRIES = 1

    def run(self, state: PipelineState) -> bool:
        if not state.analysis:
            state.fail(self.NAME, "Không có kết quả phân tích để trực quan hóa")
            return False

        for attempt in range(self.MAX_RETRIES + 1):
            t0 = time.monotonic()
            try:
                skill = VisualizerSkill()
                html = skill.run(state.analysis)
                state.timing["visualizer_ms"] = round((time.monotonic() - t0) * 1000, 1)
                state.report_html = html
                return True
            except Exception as exc:
                if attempt < self.MAX_RETRIES:
                    time.sleep(0.5)
                    continue
                state.timing["visualizer_ms"] = round((time.monotonic() - t0) * 1000, 1)
                state.errors.append(f"[{self.NAME}] {exc}")
        return False


# ──────────────────────────────────────────────
# Orchestrator Agent
# ──────────────────────────────────────────────

class OrchestratorAgent:
    """
    Agent điều phối chính.
    Nhận URL → chạy pipeline theo thứ tự → trả về PipelineState.

    Sử dụng:
        orchestrator = OrchestratorAgent()
        state = orchestrator.run("https://example.com")
        if state.report_html:
            # Lưu / hiển thị báo cáo
    """

    MAX_PIPELINE_DURATION_SEC = 60

    def __init__(self, verbose: bool = True):
        self.verbose = verbose
        self._validators = [InputValidatorAgent()]
        self._scraper    = ScraperAgent()
        self._analyzer   = AnalyzerAgent()
        self._visualizer = VisualizerAgent()

    def run(self, url: str) -> PipelineState:
        state = PipelineState(url=url)
        state.status = "running"
        t_start = time.monotonic()

        self._log(f"[START] Bat dau pipeline cho: {url}")

        # ── Bước 1: Validate ───────────────────
        self._log("  [1/4] Kiem tra dau vao...")
        for validator in self._validators:
            if not validator.run(state):
                self._log(f"  [FAIL] Validation that bai: {state.errors[-1]}")
                return state

        # ── Bước 2: Scrape ─────────────────────
        self._log("  [2/4] Dang thu thap du lieu trang web...")
        if not self._scraper.run(state):
            self._log(f"  [FAIL] Scrape that bai: {state.errors[-1]}")
            return state
        self._log(f"  [OK] Scrape xong ({state.timing.get('scraper_ms', '?')}ms)")

        # ── Bước 3: Analyze ────────────────────
        self._log("  [3/4] Dang phan tich du lieu...")
        analyze_ok = self._analyzer.run(state)
        if analyze_ok:
            self._log(f"  [OK] Phan tich xong -- Diem SEO: {state.analysis.get('seo_score')}/100 (Hang {state.analysis.get('seo_grade')})")
        else:
            self._log(f"  [WARN] Phan tich partial: {state.errors[-1] if state.errors else 'unknown'}")

        # Kiểm tra timeout
        elapsed = time.monotonic() - t_start
        if elapsed > self.MAX_PIPELINE_DURATION_SEC:
            state.fail("OrchestratorAgent", f"Pipeline quá thời gian ({elapsed:.0f}s)")
            return state

        # ── Bước 4: Visualize ──────────────────
        self._log("  [4/4] Dang tao bao cao truc quan...")
        if self._visualizer.run(state):
            self._log("  [OK] Bao cao HTML da duoc tao")
        else:
            self._log("  [FAIL] Tao bao cao that bai")

        # ── Kết thúc ───────────────────────────
        state.timing["total_ms"] = round((time.monotonic() - t_start) * 1000, 1)
        if state.status != "partial":
            state.status = "done" if state.report_html else "failed"

        self._log(f"[DONE] Pipeline hoan thanh ({state.timing['total_ms']}ms) -- Trang thai: {state.status.upper()}")
        return state

    def _log(self, msg: str) -> None:
        if self.verbose:
            print(msg)


# ──────────────────────────────────────────────
# Quick test
# ──────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    import os

    # Thêm thư mục cha vào sys.path để import skills
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    url = sys.argv[1] if len(sys.argv) > 1 else "https://example.com"
    orchestrator = OrchestratorAgent(verbose=True)
    state = orchestrator.run(url)

    print("\n─── TÓM TẮT ───")
    import json
    print(json.dumps(state.to_summary(), indent=2, ensure_ascii=False))

    if state.report_html:
        out = f"report_{int(time.time())}.html"
        with open(out, "w", encoding="utf-8") as f:
            f.write(state.report_html)
        print(f"\n✅ Báo cáo đã lưu: {out}")
