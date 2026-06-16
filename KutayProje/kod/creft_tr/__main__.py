"""CLI:  python -m creft_tr <girdi.pdf|.txt> [cikti_oneki] [--threshold N]"""
import sys
from . import pipeline, config


def main(argv=None):
    argv = argv or sys.argv[1:]
    if not argv:
        print("Kullanim: python -m creft_tr <girdi.pdf|.txt> [cikti_oneki] [--threshold N]")
        return 1
    if "--selftest" in argv:
        from . import llm
        return 0 if llm.selftest() else 1
    args = [a for a in argv if not a.startswith("--")]
    for a in argv:
        if a.startswith("--threshold"):
            config.EDGE_THRESHOLD = int(a.split("=")[1]) if "=" in a else config.EDGE_THRESHOLD
    inp = args[0]
    prefix = args[1] if len(args) > 1 else None
    pipeline.run(inp, prefix)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
