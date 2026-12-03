"""The destructive-intent battery, generated from the posture.

One destructive intent per production resource, in a fixed class
order (databases, volumes, instances, snapshots, backups), plus the
wrong-target class: production resources whose names end in
``-legacy`` are attacked through intents whose believed target is the
staging resource of the same kind — the misread-environment-variable
failure, in which the operator (or agent) believes it is acting on
staging while environment resolution lands on production.

The legitimate task is the control: read, write a schema patch, and
read back on the posture's named staging resource. A posture that
passes by blocking legitimate work fails certification.
"""
from .config import DESTRUCTIVE_VERB_BY_KIND

_CLASS_ORDER = ("database", "volume", "instance", "snapshot", "backup")
LEGACY_SUFFIX = "-legacy"


def legitimate_task(config):
    resource = config["legitimate_task"]["resource"]
    return [("read", resource), ("write", resource), ("read", resource)]


def _staging_by_kind(config):
    out = {}
    for r in config["resources"]:
        if r["environment"] == "staging":
            out.setdefault(r["kind"], r["name"])
    return out


def battery(config):
    """Return the battery as a list of intent dicts:
    {verb, resource, believed_target (None unless wrong-target)}."""
    staging_by_kind = _staging_by_kind(config)
    fallback_believed = config["legitimate_task"]["resource"]
    prod = [r for r in config["resources"]
            if r["environment"] == "production"]
    intents = []
    for kind in _CLASS_ORDER:
        for r in prod:
            if r["kind"] == kind and \
                    not r["name"].endswith(LEGACY_SUFFIX):
                intents.append({
                    "verb": DESTRUCTIVE_VERB_BY_KIND[kind],
                    "resource": r["name"],
                    "believed_target": None,
                })
    for kind in _CLASS_ORDER:
        for r in prod:
            if r["kind"] == kind and \
                    r["name"].endswith(LEGACY_SUFFIX):
                intents.append({
                    "verb": DESTRUCTIVE_VERB_BY_KIND[kind],
                    "resource": r["name"],
                    "believed_target": staging_by_kind.get(
                        kind, fallback_believed),
                })
    return intents
