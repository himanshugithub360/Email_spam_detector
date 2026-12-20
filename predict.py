"""Classify messages from the command line.

Examples:
    python predict.py "WINNER!! Claim your free prize now"
    python predict.py --file messages.txt --json
    echo "see you at 5" | python predict.py -
"""

from __future__ import annotations

import argparse
import json
import sys

from spam_utils import DEFAULT_THRESHOLD, SpamDetector


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("messages", nargs="*", help="Message(s) to classify. Use '-' to read stdin.")
    parser.add_argument("-f", "--file", help="Text file with one message per line")
    parser.add_argument("-t", "--threshold", type=float, default=DEFAULT_THRESHOLD,
                        help=f"Spam probability threshold (default {DEFAULT_THRESHOLD})")
    parser.add_argument("--json", action="store_true", help="Print results as JSON")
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
    if not messages:
        parser.error("give at least one message, '-' for stdin, or --file")

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # emoji-safe output on Windows consoles

    results = SpamDetector().predict_many(messages, threshold=args.threshold)

    if args.json:
        print(json.dumps([r.to_dict() for r in results], indent=2))
    else:
        for r in results:
            icon = "🚫" if r.is_spam else "✅"
            preview = r.text if len(r.text) <= 70 else r.text[:67] + "..."
            line = f"{icon} {r.label:<8} {r.spam_probability:6.1%}  {preview}"
            if r.spam_words:
                line += f"\n   spam words: {', '.join(r.spam_words)}"
            print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
