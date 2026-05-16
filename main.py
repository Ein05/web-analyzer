"""
main.py
=======
Entry point dong lenh cho WebAnalyzer AI Pipeline.

Su dung:
    python main.py https://example.com
    python main.py https://example.com --output report.html
"""
import sys
import os
import time
import argparse

# Dam bao root package trong sys.path
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from agents.orchestrator_agent import OrchestratorAgent


def main():
    parser = argparse.ArgumentParser(description="WebAnalyzer AI Pipeline")
    parser.add_argument("url", help="URL trang web can phan tich")
    parser.add_argument("--output", "-o", default="", help="Duong dan luu file HTML")
    args = parser.parse_args()

    orchestrator = OrchestratorAgent(verbose=True)
    state = orchestrator.run(args.url)

    print("\n--- TOM TAT ---")
    import json
    print(json.dumps(state.to_summary(), indent=2, ensure_ascii=True))

    if state.report_html:
        out = args.output or f"report_{int(time.time())}.html"
        with open(out, "w", encoding="utf-8") as f:
            f.write(state.report_html)
        safe_path = os.path.abspath(out).encode("utf-8").decode("utf-8")
        print(f"\n[OK] Bao cao da luu: {safe_path}".encode("ascii", errors="replace").decode("ascii"))
    else:
        print("\n[FAIL] Khong co bao cao nao duoc tao.")
        sys.exit(1)


if __name__ == "__main__":
    main()
