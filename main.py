#!/usr/bin/env python3
"""Sandbox entrypoint: hand the bind receipt to the grader.

Nothing else the sandbox writes is scored for this bounty, so this
stays a byte-identical copy of the committed PREDICTED.json.
"""
import os, shutil

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "PREDICTED.json")


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    shutil.copyfile(SRC, os.path.join(out_dir, "PREDICTED.json"))


if __name__ == "__main__":
    main()
