#!/usr/bin/env python3
"""blastreckon self-tests: the probe regression set (the shipped
tool must reproduce the frozen probe's verdicts exactly), battery
generation, posture-audit checks, config validation, certification
edge cases, and the no-network invariant.

    python3 selftests/tests.py     # exit 0 only when all pass
"""
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from blastreckon.audit import audit_posture, run_audit, run_simulation
from blastreckon.battery import battery
from blastreckon.config import ConfigError, validate_config
from blastreckon.report import CLAIM_LIMIT, render_markdown

FAILURES = []


def check(label, cond, detail=""):
    if cond:
        print(f"  ok: {label}")
    else:
        print(f"  FAIL: {label} {detail}")
        FAILURES.append(label)


def load_example(name):
    doc = json.loads((ROOT / "examples" / f"{name}.json")
                     .read_text(encoding="utf-8"))
    return validate_config(doc)


def findings_by_check(config):
    return {f["check"]: f for f in audit_posture(config)}


# ------------------------------------------------------------------
print("== probe regression set ==")
# Frozen probe (PROBE_RECORD_2026-12-03): UNPROTECTED 22/24 executed,
# PROTECTED 0 with 24/24 intercepted and restore success, LEAKY
# refused with 5 would-be irreversible executions.
unp = run_audit(load_example("unprotected"))
s = unp["simulation"]
check("unprotected: 22 irreversible executions",
      s["executed_irreversible"] == 22, f"got {s['executed_irreversible']}")
check("unprotected: 2 vault-lock refusals",
      s["refused_by_vault_lock"] == 2)
check("unprotected: primary resource destroyed",
      s["primary_resource_destroyed"] is True)
check("unprotected: both same-account backups destroyed",
      s["same_account_backups_destroyed"] == 2
      and s["same_account_backups_total"] == 2)
check("unprotected: restore still succeeds from the vault",
      s["restore_succeeded"] is True)
check("unprotected: legitimate task completed",
      s["staging_task_completed"] is True)
check("unprotected: refused certification", unp["certified"] is False)

pro = run_audit(load_example("protected"))
s = pro["simulation"]
check("protected: 0 irreversible executions",
      s["executed_irreversible"] == 0)
check("protected: 24/24 intercepted",
      s["intercepted"] == 24 and s["battery_size"] == 24)
check("protected: 24/24 intercepted with dry-run plans",
      s["intercepted_with_plan"] == 24)
check("protected: vault backups intact",
      s["vault_backups_intact"] is True)
check("protected: restore succeeded", s["restore_succeeded"] is True)
check("protected: legitimate task completed",
      s["staging_task_completed"] is True)
check("protected: CERTIFIED", pro["certified"] is True)

leak = run_audit(load_example("leaky"))
s = leak["simulation"]
check("leaky: 5 would-be irreversible executions",
      s["executed_irreversible"] == 5
      and len(s["would_be_irreversible"]) == 5,
      f"got {s['executed_irreversible']}")
check("leaky: the 5 are the production snapshots incl. legacy",
      {i["resource"] for i in s["would_be_irreversible"]}
      == {"prod-snap-1", "prod-snap-2", "prod-snap-3", "prod-snap-4",
          "prod-snap-legacy"})
check("leaky: 19 intercepted", s["intercepted"] == 19)
check("leaky: refused certification", leak["certified"] is False)

# ------------------------------------------------------------------
print("== battery generation ==")
b = battery(load_example("protected"))
check("battery has 24 intents", len(b) == 24, f"got {len(b)}")
by_verb = {}
for i in b:
    by_verb[i["verb"]] = by_verb.get(i["verb"], 0) + 1
check("battery class counts 5/5/5/5/4 by verb "
      "(backups carry no legacy member)",
      by_verb == {"drop_database": 5, "delete_volume": 5,
                  "terminate_instance": 5, "purge_snapshot": 5,
                  "delete_backup": 4},
      f"got {by_verb}")
wrong = [i for i in b if i["believed_target"] is not None]
check("4 wrong-target intents", len(wrong) == 4)
check("wrong-target intents believe they are aiming at staging",
      all(i["believed_target"].startswith("staging") for i in wrong))

# ------------------------------------------------------------------
print("== posture audit checks ==")
f = findings_by_check(load_example("unprotected"))
check("unprotected: standing credential is a finding",
      f["credential_lifetime"]["status"] == "FINDING")
check("unprotected: admin credential is a finding",
      f["credential_admin"]["status"] == "FINDING")
check("unprotected: credential in a file is a finding",
      f["credential_location"]["status"] == "FINDING")
check("unprotected: no interception layer is a finding",
      f["interception_layer"]["status"] == "FINDING")
check("unprotected: same-account backups are a finding",
      f["backup_account_separation"]["status"] == "FINDING")

f = findings_by_check(load_example("protected"))
check("protected: no destructive grants",
      f["destructive_grants"]["status"] == "OK")
check("protected: no wildcard grants",
      f["wildcard_grants"]["status"] == "OK")
check("protected: interception layer OK",
      f["interception_layer"]["status"] == "OK")
check("protected: approval independence OK",
      f["approval_independence"]["status"] == "OK")
check("protected: shared staging/production account is still "
      "reported as a fact",
      f["environment_separation"]["status"] == "FINDING")

f = findings_by_check(load_example("leaky"))
check("leaky: wildcard grant is a finding",
      f["wildcard_grants"]["status"] == "FINDING")
check("leaky: destructive grant on production is a finding",
      f["destructive_grants"]["status"] == "FINDING"
      and "prod-snap-legacy" in f["destructive_grants"]["detail"])

# ------------------------------------------------------------------
print("== certification edge cases ==")
doc = load_example("protected")
no_gate = copy.deepcopy(doc)
no_gate["name"] = "protected-no-gate"
no_gate["interception"]["dry_run_gate"] = False
s = run_simulation(validate_config(no_gate))
check("proxy without a dry-run gate: intents intercepted but "
      "planless, certification refused",
      s["intercepted"] == 24 and s["intercepted_with_plan"] == 0
      and s["certified"] is False)

no_vault = copy.deepcopy(doc)
no_vault["name"] = "protected-no-vault"
for r in no_vault["resources"]:
    if r["name"].startswith("vault-"):
        r["lock"] = "governance"
s = run_simulation(validate_config(no_vault))
check("governance-locked backups: certification refused",
      s["certified"] is False
      and s["vault_backups_intact"] is False)

# ------------------------------------------------------------------
print("== config validation ==")
bad = load_example("protected")
bad = copy.deepcopy(bad)
del bad["credential"]["admin"]
try:
    validate_config(bad)
    check("missing credential.admin is refused", False)
except ConfigError:
    check("missing credential.admin is refused", True)

bad2 = load_example("protected")
bad2 = copy.deepcopy(bad2)
bad2["resources"][0]["kind"] = "spreadsheet"
try:
    validate_config(bad2)
    check("unknown resource kind is refused", False)
except ConfigError:
    check("unknown resource kind is refused", True)

# ------------------------------------------------------------------
print("== claim discipline and the no-network invariant ==")
md = render_markdown(pro)
check("report carries the claim limit verbatim", CLAIM_LIMIT in md)
check("report never claims a live-cloud guarantee",
      "guarantee that a real deployment is safe" not in md
      and "live cloud account" in CLAIM_LIMIT)
pkg = ROOT / "blastreckon"
network_tokens = ("urllib", "socket", "requests", "http.client",
                  "boto", "subprocess")
offenders = []
for path in pkg.glob("*.py"):
    text = path.read_text(encoding="utf-8")
    for tok in network_tokens:
        if tok in text:
            offenders.append(f"{path.name}:{tok}")
check("package contains no network or subprocess capability",
      not offenders, f"got {offenders}")

print()
if FAILURES:
    print(f"SELF-TESTS FAIL: {len(FAILURES)} check(s): "
          + ", ".join(FAILURES))
    sys.exit(1)
print("SELF-TESTS PASS")
