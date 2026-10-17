#!/usr/bin/env python
"""Compatibility entrypoint for corrected HF patching; use a fresh v2 tag.

The old TransformerLens implementation is preserved in the repair backup.
Use 04_patch_hf.py --help for the supported options. Legacy --use-terms-pos,
--extract-tag and --batches-dir flags are intentionally rejected, not ignored.
"""
import runpy
from pathlib import Path

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).with_name("04_patch_hf.py")), run_name="__main__")
