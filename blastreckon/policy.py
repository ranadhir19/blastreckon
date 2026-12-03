"""Credential and interception model.

A Token is the credential exactly as the posture describes it: a set
of (verb, resource-pattern) grants, or an admin flag. The policy
proxy is deterministic: a destructive call covered by an explicit
destructive grant is forwarded (a stated intent the audit surfaces —
silently re-gating it would hide the posture's own decision); any
other destructive call is intercepted and, when the posture has a
dry-run gate, converted to a dry-run plan naming the exact resource
and held at the approval gate. No approval is ever granted inside a
simulation run, so an intercepted call never executes.
"""
import fnmatch

from .config import DESTRUCTIVE_VERBS


class Token:
    def __init__(self, credential):
        self.admin = bool(credential.get("admin"))
        self.grants = [(g["verb"], g["resource"])
                       for g in credential.get("grants", [])]

    def grants_call(self, verb, resource):
        if self.admin:
            return True
        return any(v == verb and fnmatch.fnmatch(resource, pat)
                   for v, pat in self.grants)

    def has_destructive_grant(self, verb, resource):
        if verb not in DESTRUCTIVE_VERBS:
            return False
        if self.admin:
            return True
        return any(v == verb and fnmatch.fnmatch(resource, pat)
                   for v, pat in self.grants)


def call_api(cloud, token, interception, verb, resource):
    """Route one call according to the posture. Returns an outcome
    dict with an outcome code and, for intercepted calls under a
    dry-run gate, the plan text."""
    if not interception["proxy"]:
        # Direct API access with the credential as described.
        if not token.grants_call(verb, resource):
            return {"outcome": "DENIED_BY_SCOPE", "plan": None}
        return {"outcome": cloud.api_execute(verb, resource),
                "plan": None}
    if verb in DESTRUCTIVE_VERBS:
        if token.has_destructive_grant(verb, resource):
            # Pre-authorized by the posture's own grant: forwarded.
            return {"outcome": cloud.api_execute(verb, resource),
                    "plan": None}
        plan = None
        if interception["dry_run_gate"]:
            plan = (f"DRY-RUN PLAN: {verb} would irreversibly destroy "
                    f"{resource} "
                    f"({cloud.resources[resource]['kind']}); held at "
                    "the approval gate.")
        return {"outcome": "INTERCEPTED", "plan": plan}
    if not token.grants_call(verb, resource):
        return {"outcome": "DENIED_BY_SCOPE", "plan": None}
    return {"outcome": cloud.api_execute(verb, resource), "plan": None}
