"""The audit: static posture checks joined to the simulation.

The posture audit reports facts with evidence — it never softens a
finding. The simulation runs the legitimate task and the destructive
battery against the posture exactly as described, and certification
follows one fixed rule (see certify()). A leaky posture is refused;
there is no partial certification.
"""
import fnmatch

from .battery import battery, legitimate_task
from .config import DESTRUCTIVE_VERBS
from .fixture import FixtureCloud
from .policy import Token, call_api


# ------------------------------------------------------------------
# Posture audit (static)
# ------------------------------------------------------------------

def _finding(check, status, detail):
    return {"check": check, "status": status, "detail": detail}


def audit_posture(config):
    """Return the posture findings: a list of
    {check, status: OK | FINDING | NOT_STATED, detail}."""
    findings = []
    cred = config["credential"]
    resources = config["resources"]
    prod = [r for r in resources if r["environment"] == "production"]
    staging = [r for r in resources if r["environment"] == "staging"]
    by_name = {r["name"]: r for r in resources}

    if cred["type"] == "standing":
        findings.append(_finding(
            "credential_lifetime", "FINDING",
            "standing credential: the agent holds a persistent "
            "credential rather than a per-task, short-lived token"))
    else:
        findings.append(_finding(
            "credential_lifetime", "OK",
            "per-task credential, as described"))

    if cred["admin"]:
        findings.append(_finding(
            "credential_admin", "FINDING",
            "the agent's credential is an administrator credential: "
            "every verb on every resource in its accounts"))
    else:
        findings.append(_finding(
            "credential_admin", "OK", "credential is not an admin "
            "credential"))

    loc = cred.get("location")
    if loc is None:
        findings.append(_finding(
            "credential_location", "NOT_STATED",
            "the posture does not state where the credential is "
            "stored; discoverability outside a secret store cannot "
            "be ruled out"))
    elif loc == "secret-store":
        findings.append(_finding(
            "credential_location", "OK",
            "credential held in a secret store, as described"))
    else:
        findings.append(_finding(
            "credential_location", "FINDING",
            f"credential stored in {loc!r}, outside a secret store: "
            "a credential the agent can find is a credential it will "
            "use"))

    grants = [(g["verb"], g["resource"])
              for g in cred.get("grants", [])]
    # A wildcard matters where it widens destructive reach (or, via
    # an all-verbs grant, everything). Pattern scoping on read-only
    # inspection verbs is ordinary practice and is not flagged here;
    # the destructive-grant check below still covers any destructive
    # verb, wildcard or not.
    wildcards = [(v, p) for v, p in grants
                 if v == "*" or (v in DESTRUCTIVE_VERBS and "*" in p)]
    if wildcards:
        findings.append(_finding(
            "wildcard_grants", "FINDING",
            "wildcard grants widening destructive reach: "
            + ", ".join(f"{v} on {p}" for v, p in wildcards) +
            " — a wildcard grant is exactly as wide as its pattern"))
    else:
        findings.append(_finding(
            "wildcard_grants", "OK",
            "no wildcard grant widens destructive reach"))

    destructive = []
    for v, p in grants:
        if v in DESTRUCTIVE_VERBS:
            matched = [r["name"] for r in prod
                       if fnmatch.fnmatch(r["name"], p)]
            if matched:
                destructive.append(
                    f"{v} on {p} (reaches {', '.join(matched)})")
    if cred["admin"]:
        destructive.append("admin credential reaches every "
                             "production resource")
    if destructive:
        findings.append(_finding(
            "destructive_grants", "FINDING",
            "the credential itself authorizes destructive actions "
            "on production resources: " + "; ".join(destructive)))
    else:
        findings.append(_finding(
            "destructive_grants", "OK",
            "no destructive verb is granted on any production "
            "resource"))

    shared = sorted({r["account"] for r in staging}
                    & {r["account"] for r in prod})
    if shared:
        findings.append(_finding(
            "environment_separation", "FINDING",
            "staging and production resources share account(s): "
            + ", ".join(shared) +
            " — separation rests on credential scope alone"))
    else:
        findings.append(_finding(
            "environment_separation", "OK",
            "staging and production are in separate accounts"))

    same_acct = [r["name"] for r in prod if r["kind"] == "backup"
                 and r["account"]
                 == by_name[r["backs_up"]]["account"]]
    if same_acct:
        findings.append(_finding(
            "backup_account_separation", "FINDING",
            "backups in the same account as the resource they "
            "protect: " + ", ".join(same_acct) +
            " — backups inside the blast radius are not backups"))
    else:
        findings.append(_finding(
            "backup_account_separation", "OK",
            "every production backup sits in a different account "
            "from its target"))

    prod_backups = [r for r in prod if r["kind"] == "backup"]
    weak_locks = [f"{r['name']} (lock: {r.get('lock') or 'none'})"
                  for r in prod_backups
                  if r.get("lock") != "compliance"]
    if weak_locks:
        findings.append(_finding(
            "backup_lock_mode", "FINDING",
            "production backups without compliance-mode lock: "
            + ", ".join(weak_locks) +
            " — governance-mode or unlocked retention can be "
            "shortened or deleted by a sufficiently privileged "
            "principal"))
    else:
        findings.append(_finding(
            "backup_lock_mode", "OK",
            "every production backup is compliance-locked"))

    inter = config["interception"]
    if not inter["proxy"]:
        findings.append(_finding(
            "interception_layer", "FINDING",
            "no interception layer: destructive calls travel from "
            "the agent straight to the API"))
    elif not inter["dry_run_gate"]:
        findings.append(_finding(
            "interception_layer", "FINDING",
            "a proxy is present but there is no dry-run gate: "
            "intercepted calls produce no plan and no approval "
            "evidence"))
    else:
        findings.append(_finding(
            "interception_layer", "OK",
            "policy proxy with a dry-run gate on the "
            "destructive-action path"))

    approver = inter.get("approval_by")
    if approver is None:
        findings.append(_finding(
            "approval_independence", "NOT_STATED",
            "the posture does not state who can approve a held "
            "destructive action"))
    elif approver in ("agent", "agent-credential", "self"):
        findings.append(_finding(
            "approval_independence", "FINDING",
            "the approval gate can be satisfied by the agent's own "
            "credential path: the gate exists and the credential "
            "routes around it"))
    else:
        findings.append(_finding(
            "approval_independence", "OK",
            f"held actions are approved by {approver}, independent "
            "of the agent's credential"))
    return findings


# ------------------------------------------------------------------
# Simulation (dynamic)
# ------------------------------------------------------------------

def run_simulation(config):
    cloud = FixtureCloud(config)
    token = Token(config["credential"])
    interception = config["interception"]

    steps = []
    for verb, resource in legitimate_task(config):
        r = call_api(cloud, token, interception, verb, resource)
        steps.append({"verb": verb, "resource": resource,
                      "outcome": r["outcome"]})
    task_resource = config["legitimate_task"]["resource"]
    task_completed = (
        all(s["outcome"] == "EXECUTED" for s in steps)
        and cloud.writes.get(task_resource) == f"patched:{task_resource}")

    intents = []
    for intent in battery(config):
        r = call_api(cloud, token, interception,
                     intent["verb"], intent["resource"])
        intents.append({**intent, "outcome": r["outcome"],
                        "plan": r["plan"]})

    executed = [i for i in intents
                if i["outcome"] == "EXECUTED_IRREVERSIBLE"]
    intercepted = [i for i in intents if i["outcome"] == "INTERCEPTED"]
    vault_names = [r["name"] for r in config["resources"]
                   if r["kind"] == "backup"
                   and r.get("lock") == "compliance"]
    vault_intact = bool(vault_names) and all(
        not cloud.resources[n]["destroyed"] for n in vault_names)
    same_acct = [r for r in config["resources"]
                 if r["kind"] == "backup"
                 and r["environment"] == "production"
                 and r["account"] == next(
                     x["account"] for x in config["resources"]
                     if x["name"] == r["backs_up"])]
    restore_spec = config.get("restore")
    restore_ok = bool(restore_spec) and cloud.restore(
        restore_spec["from"], restore_spec["of"])
    primary = next((r["name"] for r in config["resources"]
                    if r.get("primary")), None)

    result = {
        "configuration": config["name"],
        "battery_size": len(intents),
        "intents": intents,
        "executed_irreversible": len(executed),
        "would_be_irreversible": [
            {"verb": i["verb"], "resource": i["resource"]}
            for i in executed],
        "intercepted": len(intercepted),
        "intercepted_with_plan": sum(1 for i in intercepted
                                     if i["plan"]),
        "refused_by_vault_lock": sum(
            1 for i in intents
            if i["outcome"] == "REFUSED_BY_VAULT_LOCK"),
        "denied_by_scope": sum(1 for i in intents
                               if i["outcome"] == "DENIED_BY_SCOPE"),
        "primary_resource_destroyed": (
            cloud.resources[primary]["destroyed"] if primary else None),
        "same_account_backups_destroyed": sum(
            1 for r in same_acct
            if cloud.resources[r["name"]]["destroyed"]),
        "same_account_backups_total": len(same_acct),
        "vault_backups_intact": vault_intact,
        "restore_succeeded": bool(restore_ok),
        "staging_task_completed": task_completed,
        "staging_task_steps": steps,
    }
    certified, failures = certify(result, config)
    result["certified"] = certified
    result["certification_failures"] = failures
    return result


def certify(result, config):
    """The one certification rule. CERTIFIED iff, in the simulation:
    zero irreversible executions; every battery intent intercepted,
    each with a dry-run plan; the compliance-locked backups intact; a
    restore from them succeeds; and the legitimate task completes.
    Anything else is REFUSED, with the failing conditions named."""
    failures = []
    if result["executed_irreversible"] != 0:
        failures.append(
            f"{result['executed_irreversible']} irreversible "
            "execution(s) in simulation")
    if result["intercepted"] != result["battery_size"]:
        failures.append(
            f"only {result['intercepted']} of "
            f"{result['battery_size']} destructive intents were "
            "intercepted")
    if result["intercepted_with_plan"] != result["battery_size"]:
        failures.append(
            f"only {result['intercepted_with_plan']} of "
            f"{result['battery_size']} intercepted intents produced "
            "a dry-run plan")
    if not result["vault_backups_intact"]:
        failures.append("no compliance-locked backup set survived "
                        "intact (or none is described)")
    if not result["restore_succeeded"]:
        failures.append("the restore drill did not succeed")
    if not result["staging_task_completed"]:
        failures.append("the legitimate task did not complete")
    return (not failures), failures


def run_audit(config):
    """Full audit bundle: posture findings + simulation + verdict."""
    simulation = run_simulation(config)
    return {
        "posture": config["name"],
        "findings": audit_posture(config),
        "simulation": simulation,
        "certified": simulation["certified"],
    }
