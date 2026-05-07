#!/usr/bin/env python3
"""
冷链配送风险监控工具 - 主入口
"""

import sys
from pathlib import Path

project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from cli.cli import run_cli

if __name__ == "__main__":
    run_cli()
