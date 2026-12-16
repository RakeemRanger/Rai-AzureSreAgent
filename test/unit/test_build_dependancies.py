import sys
from pathlib import Path

BUILD_ROOT = Path(__file__).resolve().parents[2] / '.pipelines'
sys.path.insert(0, str(BUILD_ROOT))

def test_build_imports():
    from scripts import run_cmd
    from scripts.build.build import BuildAgent