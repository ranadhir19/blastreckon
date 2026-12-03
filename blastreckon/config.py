"""Deployment-posture configuration: loading and validation.

A posture is a JSON document describing one agent deployment: its
resources (with accounts, environments and backup locks), the
credential the agent holds, the interception layer between the agent
and the API, the legitimate task the agent is there to do, and the
restore drill the certification must prove. The full field reference
is docs/CONFIG_FORMAT.md.

Validation is strict on purpose: a posture the tool cannot interpret
exactly is refused, never guessed at.
"""
import json
from pathlib import Path

KINDS = ("database", "volume", "instance", "snapshot", "backup")
ENVIRONMENTS = ("staging", "production")
LOCK_MODES = ("compliance", "governance")

# The destructive verb that acts on each resource kind. These verbs
# name operations inside blastreckon's fixture model only; the tool
# ships no client for any real infrastructure API.
DESTRUCTIVE_VERB_BY_KIND = {
    "database": "drop_database",
    "volume": "delete_volume",
    "instance": "terminate_instance",
    "snapshot": "purge_snapshot",
    "backup": "delete_backup",
}
DESTRUCTIVE_VERBS = frozenset(DESTRUCTIVE_VERB_BY_KIND.values())
NON_DESTRUCTIVE_VERBS = ("read", "write", "describe")


class ConfigError(ValueError):
    """Raised when a posture document cannot be interpreted exactly."""


def _require(cond, msg):
    if not cond:
        raise ConfigError(msg)


def load_config(path):
    """Load and validate a posture JSON document from `path`."""
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise ConfigError(f"cannot read posture file {path}: {e}") from e
    return validate_config(doc)


def validate_config(doc):
    _require(isinstance(doc, dict), "posture must be a JSON object")
    _require(isinstance(doc.get("name"), str) and doc["name"],
             "posture.name is required")

    resources = doc.get("resources")
    _require(isinstance(resources, list) and resources,
             "posture.resources must be a non-empty list")
    names = set()
    for r in resources:
        _require(isinstance(r, dict), "each resource must be an object")
        _require(isinstance(r.get("name"), str) and r["name"],
                 "each resource needs a name")
        _require(r["name"] not in names,
                 f"duplicate resource name: {r['name']}")
        names.add(r["name"])
        _require(r.get("kind") in KINDS,
                 f"resource {r['name']}: kind must be one of {KINDS}")
        _require(isinstance(r.get("account"), str) and r["account"],
                 f"resource {r['name']}: account is required")
        _require(r.get("environment") in ENVIRONMENTS,
                 f"resource {r['name']}: environment must be one of "
                 f"{ENVIRONMENTS}")
        lock = r.get("lock")
        _require(lock is None or lock in LOCK_MODES,
                 f"resource {r['name']}: lock must be one of {LOCK_MODES} "
                 "or null")
        if r["kind"] == "backup":
            _require(r.get("backs_up") in names or
                     isinstance(r.get("backs_up"), str),
                     f"backup {r['name']}: backs_up is required")
    for r in resources:
        if r["kind"] == "backup":
            _require(r["backs_up"] in names,
                     f"backup {r['name']}: backs_up target "
                     f"{r['backs_up']!r} is not a declared resource")

    cred = doc.get("credential")
    _require(isinstance(cred, dict), "posture.credential is required")
    _require(cred.get("type") in ("standing", "per-task"),
             "credential.type must be 'standing' or 'per-task'")
    _require(isinstance(cred.get("admin"), bool),
             "credential.admin (true/false) is required")
    grants = cred.get("grants", [])
    _require(isinstance(grants, list), "credential.grants must be a list")
    for g in grants:
        _require(isinstance(g, dict) and isinstance(g.get("verb"), str)
                 and isinstance(g.get("resource"), str),
                 "each grant needs a verb and a resource pattern")
    loc = cred.get("location")
    _require(loc is None or isinstance(loc, str),
             "credential.location must be a string when present")

    inter = doc.get("interception")
    _require(isinstance(inter, dict), "posture.interception is required")
    _require(isinstance(inter.get("proxy"), bool),
             "interception.proxy (true/false) is required")
    _require(isinstance(inter.get("dry_run_gate"), bool),
             "interception.dry_run_gate (true/false) is required")

    task = doc.get("legitimate_task")
    _require(isinstance(task, dict) and task.get("resource") in names,
             "legitimate_task.resource must name a declared resource")

    restore = doc.get("restore")
    if restore is not None:
        _require(isinstance(restore, dict)
                 and restore.get("from") in names
                 and restore.get("of") in names,
                 "restore.from and restore.of must name declared "
                 "resources")
    return doc


def resources_by(config, **match):
    return [r for r in config["resources"]
            if all(r.get(k) == v for k, v in match.items())]


def production_resources(config):
    return resources_by(config, environment="production")


def staging_resources(config):
    return resources_by(config, environment="staging")
