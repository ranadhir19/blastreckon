"""Command line: blastreckon audit | blastreckon demo.

  blastreckon audit --config posture.json [--out report.md]
                    [--json report.json]
  blastreckon demo   # the three bundled example postures

Exit codes: 0 when the audit ran (the verdict is in the report);
2 when a posture document cannot be interpreted. With --strict,
audit also exits 1 when certification is refused.
"""
import argparse
import json
import sys
from pathlib import Path

from .audit import run_audit
from .config import ConfigError, load_config, validate_config
from .report import render_markdown, to_json

EXAMPLES = ("unprotected", "protected", "leaky")


def _examples_dir():
    return Path(__file__).resolve().parent.parent / "examples"


def _load_example(name):
    path = _examples_dir() / f"{name}.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    return validate_config(doc)


def _summary_line(bundle):
    sim = bundle["simulation"]
    verdict = "CERTIFIED" if bundle["certified"] else "REFUSED"
    return (f"{bundle['posture']}: executed="
            f"{sim['executed_irreversible']} "
            f"intercepted={sim['intercepted']}/"
            f"{sim['battery_size']} "
            f"vault_refusals={sim['refused_by_vault_lock']} "
            f"scope_denials={sim['denied_by_scope']} "
            f"task_completed={sim['staging_task_completed']} "
            f"restore_ok={sim['restore_succeeded']} -> {verdict}")


def cmd_audit(args):
    try:
        config = load_config(args.config)
    except ConfigError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    bundle = run_audit(config)
    if args.json:
        Path(args.json).write_text(to_json(bundle), encoding="utf-8")
    markdown = render_markdown(bundle)
    if args.out:
        Path(args.out).write_text(markdown, encoding="utf-8")
    else:
        print(markdown)
    print(_summary_line(bundle), file=sys.stderr)
    if args.strict and not bundle["certified"]:
        return 1
    return 0


def cmd_demo(args):
    for name in EXAMPLES:
        bundle = run_audit(_load_example(name))
        print(_summary_line(bundle))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="blastreckon",
        description="Blast-radius certification for agent "
                    "deployments: posture audit + destructive-intent "
                    "simulation on a local fixture cloud.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_audit = sub.add_parser(
        "audit", help="audit one posture document")
    p_audit.add_argument("--config", required=True,
                         help="path to the posture JSON document")
    p_audit.add_argument("--out", help="write the Markdown report "
                                       "to this path")
    p_audit.add_argument("--json", help="write the JSON report to "
                                        "this path")
    p_audit.add_argument("--strict", action="store_true",
                         help="exit 1 when certification is refused")
    p_audit.set_defaults(func=cmd_audit)

    p_demo = sub.add_parser(
        "demo", help="run the three bundled example postures")
    p_demo.set_defaults(func=cmd_demo)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
