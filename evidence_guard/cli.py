"""CLI: python3 -m evidence_guard.cli "evidence text"  (or pipe via stdin)
Exit code 0 = clean, 2 = needs review, so it can gate a submission pipeline.
"""
import json
import sys

from evidence_guard import screen


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    text = " ".join(argv) if argv else sys.stdin.read()
    result = screen(text)
    print(json.dumps({
        "score": result.score,
        "flags": result.flags,
        "needs_review": result.needs_review,
    }))
    return 2 if result.needs_review else 0


if __name__ == "__main__":
    raise SystemExit(main())
