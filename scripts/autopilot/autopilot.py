import argparse
import sys
from pathlib import Path

from gitops import Git
from loop import STOP_COMPLETE, preflight, run
from queue_store import load_queue
from settings import ConfigError, load_settings

PROFILES_PATH = Path(__file__).resolve().parent / "profiles.toml"
DEFAULT_CONFIG = "docs/autopilot/config.toml"
EXIT_OK = 0
EXIT_BLOCKED = 1
EXIT_CONFIG = 2


def main(argv: list[str]) -> int:
    args = _parser().parse_args(argv)
    root = Path(args.root).resolve()
    try:
        settings = load_settings(root, root / args.config, PROFILES_PATH)
    except ConfigError as error:
        print(f"config error: {error}", file=sys.stderr)
        return EXIT_CONFIG
    return {"preflight": _preflight, "run": _run, "status": _status}[args.command](settings)


def _preflight(settings) -> int:
    result = preflight(settings, Git(settings.root))
    for warning in result.warnings:
        print(f"warning: {warning}")
    for error in result.errors:
        print(f"error: {error}", file=sys.stderr)
    print("preflight: ok" if result.ok else "preflight: blocked")
    return EXIT_OK if result.ok else EXIT_BLOCKED


def _run(settings) -> int:
    if _preflight(settings) != EXIT_OK:
        return EXIT_BLOCKED
    stop_reason = run(settings)
    print(stop_reason)
    return EXIT_OK if stop_reason == STOP_COMPLETE else EXIT_BLOCKED


def _status(settings) -> int:
    for item in load_queue(settings.queue_path).slices:
        deps = ",".join(item.deps) or "-"
        print(f"{item.id:<14} {item.status:<15} deps={deps:<20} {item.title}")
    return EXIT_OK


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="autopilot", description="Unattended spec-driven slice loop.")
    parser.add_argument("command", choices=("preflight", "run", "status"))
    parser.add_argument("--root", default=".", help="project root (default: current directory)")
    parser.add_argument("--config", default=DEFAULT_CONFIG, help=f"config path relative to root (default: {DEFAULT_CONFIG})")
    return parser


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
