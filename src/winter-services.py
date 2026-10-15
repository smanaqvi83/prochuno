"""Winter service evidence registry: loading and strict validation.

Directory service evidence stays separate from PPIB source data. This registry
is empty at first, so no thermal / cleaning / lithium / tilt badge is assigned
without the company's own website evidence. A populated entry must name a real
company website and a date on which that page was checked.

Shape of src/winter-services.json:
    {
      "<installer-slug>": [
        {"service": "thermal", "source_url": "https://example.com/services",
         "checked_on": "2026-10-14"}
      ]
    }

Every failure raises ValueError. Nothing here writes the registry; callers
pass a parsed mapping so the build check can use fixtures without touching the
real file.
"""

import datetime
import json
import re

KNOWN_SERVICES = {
    # Winter-relevant categories only. Each is a service *category*; the
    # registry never asserts a specific provider, price or certification.
    "thermal": "Solar thermal / water heating",
    "cleaning": "Solar panel cleaning",
    "lithium": "Lithium battery storage",
    "tilt": "Tilt / seasonal mounting adjustment",
}

_HAS_SCHEME = re.compile(r"^https://", re.IGNORECASE)


def host(url):
    """Registrable host of a URL, without scheme or www, for domain matching."""
    return re.sub(r"^https?://(www\.)?", "", str(url or ""), flags=re.IGNORECASE).split("/")[0].lower()


def load(path="src/winter-services.json"):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError("winter-services registry must be a JSON object")
    return data


def record_index(records):
    """slug -> record, for the records supplied by the build."""
    return {r["slug"]: r for r in records}


def validate(registry, records):
    """Validate a parsed registry against installer records.

    Raises ValueError on the first problem. Returns a normalized mapping
    slug -> sorted list of services with at least one valid piece of evidence.
    """
    if not isinstance(registry, dict):
        raise ValueError("winter-services registry must be an object")
    known_slugs = record_index(records)
    normalized = {}
    for slug, entries in registry.items():
        if slug not in known_slugs:
            raise ValueError(f"winter-services: unknown installer slug {slug!r}")
        if not isinstance(entries, list):
            raise ValueError(f"winter-services: {slug} must map to a list of evidence entries")
        rec = known_slugs[slug]
        rec_host = host(rec.get("web", ""))
        if not rec_host:
            raise ValueError(f"winter-services: {slug} has no website on its record, so its evidence cannot be matched")
        seen = set()
        for i, entry in enumerate(entries):
            if not isinstance(entry, dict):
                raise ValueError(f"winter-services: {slug}[{i}] must be an object")
            unknown = set(entry) - {"service", "source_url", "checked_on"}
            if unknown:
                raise ValueError(f"winter-services: {slug}[{i}] has unexpected keys {sorted(unknown)}")
            service = entry.get("service")
            if service not in KNOWN_SERVICES:
                raise ValueError(f"winter-services: {slug}[{i}] unknown service {service!r}; known: {sorted(KNOWN_SERVICES)}")
            url = entry.get("source_url")
            if not isinstance(url, str) or not _HAS_SCHEME.match(url):
                raise ValueError(f"winter-services: {slug}[{i}] source_url must be an https URL")
            url_host = host(url)
            if url_host != rec_host:
                raise ValueError(
                    f"winter-services: {slug}[{i}] source domain {url_host!r} does not match the record website {rec_host!r}")
            checked = entry.get("checked_on")
            if not isinstance(checked, str):
                raise ValueError(f"winter-services: {slug}[{i}] checked_on must be an ISO date string")
            try:
                datetime.date.fromisoformat(checked)
            except ValueError as exc:
                raise ValueError(f"winter-services: {slug}[{i}] checked_on {checked!r} is not an ISO date") from exc
            seen.add(service)
        if seen:
            normalized[slug] = sorted(seen)
    return normalized


def evidence_count(registry):
    """Distinct installer/service pairs, matching the rendered badge count."""
    return sum(len({row['service'] for row in entries}) for entries in registry.values())
