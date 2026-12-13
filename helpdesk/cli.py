"""Run one synthetic Stellia request."""

import argparse
import json

from . import llm
from .agent import run_agent
from .fake import fake_chat


def main() -> int:
    parser = argparse.ArgumentParser(description="Stellia helpdesk demo (offline by default)")
    parser.add_argument("question", help="Synthetic question only. Never include personal data or secrets.")
    parser.add_argument("--real", action="store_true", help="Send to the configured HTTPS model provider")
    parser.add_argument("--budget", type=int, default=6, help="Maximum loop model turns (default 6)")
    parser.add_argument("--trace", action="store_true", help="Show classification, turns and observations")
    args = parser.parse_args()
    if args.budget < 1 or not args.question.strip():
        parser.error("Use a positive budget and a non-empty question.")

    if args.real:
        try:
            llm.load_config()
        except (OSError, UnicodeError):
            parser.error("Could not read the project configuration.")
    result = run_agent(args.question, budget=args.budget, chat=llm.chat if args.real else fake_chat)
    print("Mode:", result.mode)
    if args.trace:
        print("Query:", json.dumps(result.query, ensure_ascii=False))
        print("Classification:", json.dumps(result.classification))
        print("Classification attempts:", result.classification_attempts)
        for event in result.events:
            call = f"{event['tool']}({json.dumps(event['args'])})"
            print(f"Turn {event['turn']}: {call} -> {json.dumps(event['observation'])}")
        print("Loop turns:", result.turns)
    print("Answer:", result.answer)
    print("Stop:", result.stop_reason)
    return 0 if result.stop_reason in ("completed", "clarification", "unsupported") else 1


if __name__ == "__main__":
    raise SystemExit(main())
