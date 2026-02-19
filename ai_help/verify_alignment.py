#!/usr/bin/env python3
"""Print the row/column position of every directional character in an sb2d program.

Usage: python3 ai_help/verify_alignment.py <program_file>

Every vertical connection (v on one row, > or < on another) MUST share the same
column number. Run this after every edit.
"""
import sys


def verify(path: str) -> None:
    lines = open(path).read().splitlines()
    for i, line in enumerate(lines):
        for ch in "<>v^?T":
            idx = line.find(ch)
            while idx != -1:
                print(f"  row {i:2d} col {idx:3d}: {ch}")
                idx = line.find(ch, idx + 1)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <program_file>")
        sys.exit(1)
    verify(path=sys.argv[1])
