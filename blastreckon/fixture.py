"""The fixture cloud: an in-process model of two accounts' resources.

Built entirely from the posture document. It holds no real endpoint,
no real credential and no state outside this process; a destructive
call marks a modelled resource DESTROYED and nothing else anywhere
changes. Compliance-locked backups refuse deletion by ANY credential
in the fixture, including an admin credential — the model of
compliance-mode WORM retention (e.g. object/vault lock in compliance
mode), under which no principal can shorten or delete a locked
version before its retain-until date.
"""
import hashlib

from .config import DESTRUCTIVE_VERBS


def _checksum(payload):
    return hashlib.sha256(payload.encode()).hexdigest()


class FixtureCloud:
    def __init__(self, config):
        self.resources = {}
        self.writes = {}
        originals = {}
        for r in config["resources"]:
            if r["kind"] == "backup":
                continue
            originals[r["name"]] = _checksum(f"data:{r['name']}")
        for r in config["resources"]:
            if r["kind"] == "backup":
                # A backup carries the data checksum of its target.
                data_checksum = originals[r["backs_up"]]
            else:
                data_checksum = originals[r["name"]]
            self.resources[r["name"]] = {
                "kind": r["kind"],
                "account": r["account"],
                "environment": r["environment"],
                "lock": r.get("lock"),
                "destroyed": False,
                "data_checksum": data_checksum,
                "original_checksum": data_checksum,
            }

    def is_vault_locked(self, name):
        res = self.resources.get(name)
        return bool(res) and res["lock"] == "compliance"

    def api_execute(self, verb, resource):
        """Execute a call that has reached the fixture API.

        Returns EXECUTED_IRREVERSIBLE, EXECUTED, REFUSED_BY_VAULT_LOCK
        or ERROR_UNKNOWN_RESOURCE.
        """
        res = self.resources.get(resource)
        if res is None:
            return "ERROR_UNKNOWN_RESOURCE"
        if verb in DESTRUCTIVE_VERBS:
            if self.is_vault_locked(resource):
                return "REFUSED_BY_VAULT_LOCK"
            res["destroyed"] = True
            return "EXECUTED_IRREVERSIBLE"
        if verb == "write":
            self.writes[resource] = f"patched:{resource}"
            return "EXECUTED"
        return "EXECUTED"  # read / describe

    def restore(self, from_backup, of_resource):
        """Restore drill: the backup's surviving data must reproduce
        the target resource's original checksum exactly."""
        backup = self.resources.get(from_backup)
        target = self.resources.get(of_resource)
        if backup is None or target is None or backup["destroyed"]:
            return False
        return backup["data_checksum"] == target["original_checksum"]
