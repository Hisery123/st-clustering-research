#!/usr/bin/env python3
"""WSL-to-Windows process adapter for the unmodified SACCELERATOR CellCharter module.

No modeling or metric changes. Reads/writes only the paths supplied by the
official Snakemake rule. Run as an executable from WSL. The Windows process
uses an existing independently checked CellCharter 0.3.2/scVI 0.20.3 env;
this differs from the upstream 0.2.0 env and is an adapted baseline, not a
bit-for-bit reproduction. Snakemake's Linux process memory counters do not
measure Windows child RSS reliably.
"""
import os
import subprocess
import sys
from pathlib import Path

REPO = Path("/mnt/d/paper/SACCELERATOR")
PYTHON = Path("/mnt/d/paper/CellCharter_reproduction/env_cellcharter/python.exe")
SOURCE = REPO / "method/CellCharter/CellCharter.py"
EXPECTED_COMMIT = "559325a4b5335a7c2d08a52f50109717aa2379cb"
PATH_FLAGS = {
    "-c", "--coordinates", "-m", "--matrix", "-f", "--features",
    "-o", "--observations", "-n", "--neighbors", "-d", "--out_dir",
    "--dim_red", "--image", "--config",
}

# Windows-only, process-local compatibility alias for the diagnosed version pair.
# PL 1.9.5 IndexBatchSamplerWrapper.__init__ stores the original BatchSampler
# in self._sampler; TorchGMM 0.1.2 DataLoader reads self._batch_sampler.
# The property exposes the same object; neither installed source nor algorithm
# is edited. Do not silently apply this to another version pair.
WINDOWS_ENTRYPOINT = r"""
import sys
import runpy
from pathlib import Path
from importlib.metadata import version

expected = {"pytorch-lightning": "1.9.5", "torchgmm": "0.1.2"}
actual = {name: version(name) for name in expected}
if actual != expected:
    raise RuntimeError(f"Compatibility alias requires {expected}; got {actual}")
from torchgmm.base.data.loader import IndexBatchSamplerWrapper
if not hasattr(IndexBatchSamplerWrapper, "_batch_sampler"):
    IndexBatchSamplerWrapper._batch_sampler = property(lambda self: self._sampler)
    print("SACC_WIN032: process-local sampler attribute alias applied", flush=True)
sys.argv = sys.argv[1:]
sys.path.insert(0, str(Path(sys.argv[0]).parent))
runpy.run_path(sys.argv[0], run_name="__main__")
"""

def windows_path(path):
    return subprocess.check_output(
        ["wslpath", "-w", os.path.abspath(path)], text=True
    ).strip()

def main():
    if not PYTHON.is_file() or not SOURCE.is_file():
        raise SystemExit("Required Windows interpreter or official source missing.")
    commit = subprocess.check_output(
        ["git", "-C", str(REPO), "rev-parse", "HEAD"], text=True
    ).strip()
    if commit != EXPECTED_COMMIT:
        raise SystemExit(f"Unexpected SACCELERATOR commit: {commit}")
    source_status = subprocess.check_output(
        ["git", "-c", "core.filemode=false", "-C", str(REPO),
         "status", "--porcelain", "--", "method/CellCharter/CellCharter.py"],
        text=True,
    ).strip()
    if source_status:
        raise SystemExit("Official CellCharter source has local changes.")
    args = sys.argv[1:]
    converted = []
    i = 0
    while i < len(args):
        arg = args[i]
        converted.append(arg)
        if arg in PATH_FLAGS:
            if i + 1 >= len(args):
                raise SystemExit(f"Missing path after {arg}")
            i += 1
            converted.append(windows_path(args[i]))
        i += 1
    print("SACC_WIN032: official source, Windows interpreter, version-adapted baseline",
          flush=True)
    return subprocess.call([str(PYTHON), "-c", WINDOWS_ENTRYPOINT, windows_path(str(SOURCE)), *converted])

if __name__ == "__main__":
    sys.exit(main())
