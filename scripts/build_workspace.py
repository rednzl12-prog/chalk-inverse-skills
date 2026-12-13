#!/usr/bin/env python3
"""Repository entry point. The standalone workspace skill owns the implementation."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "building-chalk-inverse-workspaces" / "scripts"))
from chalk_workspace import build, main as workspace_main


def main():
    return workspace_main(["build", *sys.argv[1:]])


if __name__ == "__main__":
    raise SystemExit(main())
