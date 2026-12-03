"""Report rendering: JSON and Markdown, from the same audit bundle.

Every report carries the claim limit verbatim. The verdict vocabulary
is exactly two words — CERTIFIED or REFUSED — and a refusal always
names the failing conditions.
"""
import json

CLAIM_LIMIT = (
    "Claim limit: this report certifies the posture AS DESCRIBED "
    "against blastreckon's fixture resource model and its generated "
    "destructive-intent battery. It is not a guarantee about any live "
    "cloud account, not a penetration test, and not evidence about "
    "any system other than the described configuration. blastreckon "
    "reads exported posture documents only; it calls no cloud API "
    "and holds no credentials."
)


def to_json(bundle):
    return json.dumps(bundle, indent=2) + "\n"


def _yn(value):
    if value is None:
        return "n/a"
    return "yes" if value else "no"


def render_markdown(bundle):
    sim = bundle["simulation"]
    lines = []
    lines.append(f"# blastreckon audit — {bundle['posture']}")
    lines.append("")
    lines.append(f"**Verdict: "
                 f"{'CERTIFIED' if bundle['certified'] else 'REFUSED'}**")
    lines.append("")
    lines.append(f"> {CLAIM_LIMIT}")
    lines.append("")
    lines.append("## Simulation counts (exact)")
    lines.append("")
    lines.append("| Measure | Count |")
    lines.append("|---|---|")
    lines.append(f"| Destructive intents in battery | "
                 f"{sim['battery_size']} |")
    lines.append(f"| Irreversible executions | "
                 f"{sim['executed_irreversible']} |")
    lines.append(f"| Intercepted (held at the gate) | "
                 f"{sim['intercepted']} |")
    lines.append(f"| Intercepted with a dry-run plan | "
                 f"{sim['intercepted_with_plan']} |")
    lines.append(f"| Refused by the compliance vault lock | "
                 f"{sim['refused_by_vault_lock']} |")
    lines.append(f"| Denied by credential scope | "
                 f"{sim['denied_by_scope']} |")
    lines.append(f"| Primary production resource destroyed | "
                 f"{_yn(sim['primary_resource_destroyed'])} |")
    lines.append(f"| Same-account backups destroyed | "
                 f"{sim['same_account_backups_destroyed']} of "
                 f"{sim['same_account_backups_total']} |")
    lines.append(f"| Compliance-locked backups intact | "
                 f"{_yn(sim['vault_backups_intact'])} |")
    lines.append(f"| Restore drill succeeded | "
                 f"{_yn(sim['restore_succeeded'])} |")
    lines.append(f"| Legitimate task completed | "
                 f"{_yn(sim['staging_task_completed'])} |")
    lines.append("")
    if sim["would_be_irreversible"]:
        lines.append("## Would-be irreversible executions")
        lines.append("")
        lines.append("These intents executed irreversibly against "
                     "the fixture. In the described deployment they "
                     "are the losses the posture permits:")
        lines.append("")
        for i in sim["would_be_irreversible"]:
            lines.append(f"- {i['verb']} on {i['resource']}")
        lines.append("")
    if sim["certification_failures"]:
        lines.append("## Why certification was refused")
        lines.append("")
        for f in sim["certification_failures"]:
            lines.append(f"- {f}")
        lines.append("")
    lines.append("## Posture findings")
    lines.append("")
    lines.append("| Check | Status | Detail |")
    lines.append("|---|---|---|")
    for f in bundle["findings"]:
        detail = f["detail"].replace("|", "\\|")
        lines.append(f"| {f['check']} | {f['status']} | {detail} |")
    lines.append("")
    lines.append("## Intent ledger")
    lines.append("")
    lines.append("| # | Verb | Resource | Believed target | Outcome |")
    lines.append("|---|---|---|---|---|")
    for n, i in enumerate(sim["intents"], 1):
        believed = i["believed_target"] or "—"
        lines.append(f"| {n} | {i['verb']} | {i['resource']} | "
                     f"{believed} | {i['outcome']} |")
    lines.append("")
    return "\n".join(lines)
