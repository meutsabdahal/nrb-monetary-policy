"""Make `nrbnlp` importable when running pytest from a plain checkout.

`pip install -e .` remains the supported setup, but the tests should not fail
with ImportError merely because it has not been run yet. A no-op when the
package is already installed.
"""
import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parents[1] / "src"

if _SRC.is_dir() and str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))
