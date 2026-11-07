#!/usr/bin/env python3
"""Start the local prototype:  python run.py   (then open http://127.0.0.1:8000)

  ANTHROPIC_API_KEY=sk-ant-...  python run.py     # live evaluation
  python run.py                                    # demo mode, no key, no cost
  python run.py --port 8010
"""
import argparse

from app.server import serve

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    serve(port=ap.parse_args().port)
