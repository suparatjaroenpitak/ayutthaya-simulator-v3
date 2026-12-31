"""Finds the installed skills (image-to-3d-skills) next to this repo or through IM3D_SKILLS."""
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SK = Path(os.environ.get("IM3D_SKILLS", REPO.parent / "image-to-3d-skills/.agents/skills"))
if not (SK / "image-to-3d-model/scripts/im3d").is_dir():
    sys.exit(f"skills not found in {SK}: set IM3D_SKILLS to the .agents/skills folder")
for d in ("image-to-3d-model", "realistic-architecture", "realistic-hard-surface"):
    sys.path.insert(0, str(SK / d / "scripts"))
OUT = REPO / "public/assets"
WORK = Path(os.environ.get("IM3D_WORK", REPO / "build"))


def squeeze(name, data):
    """Store a binary file gzip-compressed; the game unpacks it itself, so no server setting is needed."""
    import gzip
    (OUT / name).write_bytes(gzip.compress(data, 9, mtime=0))
