"""Check messages from the command line.

Examples:
    python predict.py "WINNER!! Claim your free prize now"
    python predict.py --file messages.txt --json
    python predict.py --email suspicious.eml
    echo "see you at 5" | python predict.py -
"""

from __future__ import annotations

import argparse
import json
import sys

from analyzer import Analyzer
from spam_utils import DEFAULT_THRESHOLD

ICONS = {"danger": "⛔", "spam": "🚫", "caution": "⚠️ ", "safe": "✅"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("messages", nargs="*", help="Message(s) to check. Use '-' to read stdin.")
    parser.add_argument("-f", "--file", help="Text file with one message per line")
    parser.add_argument("-e", "--email", action="append", default=[], help="An email saved as .eml (repeatable)")
    parser.add_argument("-t", "--threshold", type=float, default=DEFAULT_THRESHOLD,
                        help=f"Risk threshold for calling a message spam (default {DEFAULT_THRESHOLD})")
    parser.add_argument("--json", action="store_true", help="Print full reports as JSON")
    args = parser.parse_args(argv)

    messages: list[str] = []
    for m in args.messages:
        if m == "-":
            messages.extend(line for line in sys.stdin.read().splitlines() if line.strip())
        else:
            messages.append(m)
    if args.file:
        with open(args.file, encoding="utf-8") as f:
            messages.extend(line.strip() for line in f if line.strip())
    for path in args.email:
        with open(path, encoding="utf-8", errors="replace") as f:
            messages.append(f.read())
    if not messages:
        parser.error("give at least one message, '-' for stdin, --file or --email")

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # emoji-safe output on Windows consoles

    analyzer = Analyzer()
    reports = [analyzer.analyze(m, threshold=args.threshold) for m in messages]

    if args.json:
        print(json.dumps(reports, indent=2, ensure_ascii=False))
        return 0
    for r in reports:
        text = " ".join(r["text"].split())
        preview = text if len(text) <= 70 else text[:67] + "..."
        print(f"{ICONS[r['level']]} {r['level_label']:<15} {r['risk_score']:6.1%}  {preview}")
        if r["scam_type"]:
            print(f"   type: {r['scam_type']['label']}")
        for s in [s for s in r["signals"] if s["weight"] > 0][:4]:
            print(f"   - {s['title']}")
        for link in [lk for lk in r["links"] if lk["level"] != "safe"][:3]:
            print(f"   link {link['display']}: {link['reasons'][0] if link['reasons'] else link['level']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
