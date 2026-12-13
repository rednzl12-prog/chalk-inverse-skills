#!/usr/bin/env python3
"""Repository entry point. The standalone workspace skill owns the implementation."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "building-chalk-inverse-workspaces" / "scripts"))
from chalk_workspace import validate, main as workspace_main


def main():
    return workspace_main(["validate", *sys.argv[1:]])


if __name__ == "__main__":
    raise SystemExit(main())
