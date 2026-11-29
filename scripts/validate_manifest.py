#!/usr/bin/env python3
"""Compatibility entry point for validation-only runs.

Equivalent to scripts/build_dataset.py --check. This wrapper never writes the
metadata JSONL file.
"""

from __future__ import annotations

import sys

from build_dataset import main


if __name__ == "__main__":
    if "--build" in sys.argv[1:]:
        raise SystemExit("validate_manifest.py is validation-only; use build_dataset.py --build to write JSONL.")
    if "--check" not in sys.argv[1:]:
        sys.argv.append("--check")
    raise SystemExit(main())
