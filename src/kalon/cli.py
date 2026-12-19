"""Command-line entry point."""

import argparse
import os
import sys
from collections.abc import Sequence
from importlib.metadata import version

MODEL_ENV = "KALON_MODEL"


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser."""
    parser = argparse.ArgumentParser(
        prog="kalon",
        description="Kalon, an early-stage Python project.",
    )
    parser.add_argument("--version", action="version", version=f"kalon {version('kalon')}")

    commands = parser.add_subparsers(dest="command")
    chat = commands.add_parser("chat", help="Send a prompt to an LLM and stream the reply.")
    chat.add_argument("prompt", help="Prompt to send.")
    chat.add_argument("-m", "--model", help=f"LiteLLM model string (default: ${MODEL_ENV}).")
    chat.add_argument("--system", help="Optional system prompt.")
    chat.add_argument(
        "--no-stream",
        action="store_true",
        help="Disable streaming and wait for the full response before printing.",
    )
    return parser


def chat(prompt: str, model: str, system: str | None = None, stream: bool = True) -> None:
    """Stream or print a reply from ``model`` to stdout using litellm.Router."""
    from kalon.router import completion_stream

    try:
        for chunk in completion_stream(prompt, model=model, system=system, stream=stream):
            print(chunk, end="", flush=True)
    except Exception as exc:  # provider errors vary widely; report rather than traceback
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    print()


def main(argv: Sequence[str] | None = None) -> None:
    """Run the CLI."""
    from kalon.router import load_environment

    load_environment()

    args = build_parser().parse_args(argv)
    if args.command != "chat":
        print(f"kalon {version('kalon')}")
        return

    model = args.model or os.environ.get(MODEL_ENV)
    if not model:
        print(f"error: no model specified; use --model or set {MODEL_ENV}", file=sys.stderr)
        raise SystemExit(2)

    chat(args.prompt, model, args.system, stream=not args.no_stream)
