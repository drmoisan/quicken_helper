"""Canonical JSON and the SHA-256 content hash of a category definition (D-H1).

The hash is computed from the stripped model values, not from the file bytes, so
it does not change with line endings, a byte-order mark, processing instructions,
comments, attribute order, indentation, or whitespace outside attribute values.
It changes when any name, description, or rule changes, or when groups or
categories are reordered. Child 5 uses it as the definition version in cache keys.
"""

from __future__ import annotations

import hashlib
import json

from quicken_helper.categories.model import CategoryDefinition


def canonical_json(definition: CategoryDefinition) -> bytes:
    """Return the canonical JSON encoding of ``definition``.

    The document is ``{"groups":[{"name":...,"categories":[{"name":...,
    "description":...,"rule":...}]}]}`` in document order, with keys in exactly
    that order, no ASCII escaping, compact separators, and UTF-8 encoding.

    Args:
        definition: The definition to encode.

    Returns:
        The UTF-8 bytes of the canonical JSON text.
    """
    # Build plain dictionaries in document order; insertion order fixes key order.
    document = {
        "groups": [
            {
                "name": group.name,
                "categories": [
                    {
                        "name": category.name,
                        "description": category.description,
                        "rule": category.rule,
                    }
                    for category in group.categories
                ],
            }
            for group in definition.groups
        ]
    }
    text = json.dumps(document, ensure_ascii=False, separators=(",", ":"))
    return text.encode("utf-8")


def compute_content_hash(definition: CategoryDefinition) -> str:
    """Return the SHA-256 of the canonical JSON as 64 lowercase hex characters.

    Args:
        definition: The definition to hash.

    Returns:
        The lowercase hexadecimal digest.
    """
    return hashlib.sha256(canonical_json(definition)).hexdigest()
