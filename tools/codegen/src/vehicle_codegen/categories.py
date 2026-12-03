"""Signal category taxonomy (derived/signal_categories.yaml): one ordered list for every
DID, sensor and derived signal. The entries carry their own `group`; this module only
loads and checks the list, and the generators emit it."""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Any

from . import config
from .yaml_checks import load_yaml

_ID = re.compile(r"^[a-z][a-z_]*$")
MAX_CATEGORIES = 14


@lru_cache(maxsize=1)
def load() -> tuple[dict[str, str], ...]:
    """The categories in display order: id, label, description."""
    doc = load_yaml(config.CATEGORIES_YAML)
    return tuple(dict(c) for c in doc["categories"])


def ids() -> list[str]:
    return [c["id"] for c in load()]


def check_categories(doc: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if doc.get("schema_version") != 1:
        errors.append("signal_categories: schema_version must be 1")
    cats = doc.get("categories")
    if not isinstance(cats, list) or not cats:
        return errors + ["signal_categories: `categories` must be a non-empty list"]
    if len(cats) > MAX_CATEGORIES:
        errors.append(f"signal_categories: at most {MAX_CATEGORIES} categories")
    seen: set[str] = set()
    for c in cats:
        if not isinstance(c, dict) or set(c) != {"id", "label", "description"}:
            errors.append(f"signal_categories: {c!r} needs exactly id, label, description")
            continue
        if not (isinstance(c["id"], str) and _ID.match(c["id"])) or c["id"] in seen:
            errors.append(f"signal_categories: id {c['id']!r} must be unique snake_case")
        seen.add(c["id"])
        if not all(isinstance(c[k], str) and c[k].strip() for k in ("label", "description")):
            errors.append(f"signal_categories: {c['id']} needs a label and a description")
    return errors


def dart_list() -> list[str]:
    def q(text: str) -> str:
        return "'" + text.replace("\\", "\\\\").replace("'", "\\'").replace("$", "\\$") + "'"

    out = ["const List<VehicleSignalCategory> vehicleSignalCategories = <VehicleSignalCategory>["]
    for c in load():
        out += [
            "  VehicleSignalCategory(",
            f"    id: {q(c['id'])},",
            f"    label: {q(c['label'])},",
            f"    description: {q(c['description'])},",
            "  ),",
        ]
    return [*out, "];"]
