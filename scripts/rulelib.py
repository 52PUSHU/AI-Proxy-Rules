"""Shared rule parsing for hand-written lists and vendored upstream lists."""

from __future__ import annotations

import re

RULE_ORDER = {
    "DOMAIN": 0,
    "DOMAIN-SUFFIX": 1,
    "DOMAIN-KEYWORD": 2,
    "USER-AGENT": 3,
    "URL-REGEX": 4,
    "IP-CIDR": 5,
    "IP-CIDR6": 6,
    "IP-ASN": 7,
    "GEOIP": 8,
}

# Classical Mihomo rule-providers have no USER-AGENT or URL-REGEX.
MIHOMO_SKIP = {"USER-AGENT", "URL-REGEX"}

EXACT_YOUTUBE_HOSTS = {
    "youtubei.googleapis.com",
    "youtube.googleapis.com",
    "youtubeembeddedplayer.googleapis.com",
    "wide-youtube.l.google.com",
    "youtube-ui.l.google.com",
}

LABEL_RE = re.compile(r"^(?=.{1,63}$)[\w-]+$", re.UNICODE)
DOMAIN_RE = re.compile(r"^[a-z0-9-]+(?:\.[a-z0-9-]+)+$")
HAND_PATTERNS = [
    re.compile(r"^DOMAIN,[a-z0-9-]+(?:\.[a-z0-9-]+)+$"),
    re.compile(r"^DOMAIN-SUFFIX,[a-z0-9-]+(?:\.[a-z0-9-]+)*$"),
    re.compile(r"^DOMAIN-KEYWORD,[a-z0-9-]+$"),
    re.compile(r"^IP-CIDR,\d{1,3}(?:\.\d{1,3}){3}/\d{1,2}(?:,no-resolve)?$"),
    re.compile(r"^GEOIP,[A-Z]{2}(?:,no-resolve)?$"),
]


def sort_key(rule: str) -> tuple[int, str]:
    rule_type, _, rest = rule.partition(",")
    return (RULE_ORDER.get(rule_type, 99), rest)


def normalize_hand_entry(entry: str) -> str:
    if "," not in entry:
        if not DOMAIN_RE.fullmatch(entry):
            raise ValueError(f"Invalid domain entry: {entry!r}")
        return f"DOMAIN-SUFFIX,{entry}"
    if not any(pattern.fullmatch(entry) for pattern in HAND_PATTERNS):
        raise ValueError(f"Invalid rule entry: {entry!r}")
    return entry


def valid_host(host: str) -> bool:
    if not host or len(host) > 253 or host.startswith(".") or host.endswith("."):
        return False
    if any(char in host for char in " /\\:*?\"<>|,@ \t"):
        return False
    return all(LABEL_RE.fullmatch(label) for label in host.split("."))


def parse_domain_line(line: str) -> str | None:
    text = line.strip()
    if not text or text.startswith("#") or text.startswith("!") or text.startswith("@"):
        return None
    if "," in text and text.split(",", 1)[0] in RULE_ORDER:
        return parse_typed_line(text)
    suffix = text.startswith(".")
    host = text[1:] if suffix else text
    host = host.strip().strip(".").lower()
    if not valid_host(host):
        return None
    return f"DOMAIN-SUFFIX,{host}" if suffix else f"DOMAIN,{host}"


def parse_typed_line(line: str) -> str | None:
    text = line.strip()
    if not text or text.startswith("#"):
        return None
    if text.startswith("DOMAIN-SET,"):
        return None
    rule_type, sep, rest = text.partition(",")
    if not sep or rule_type not in RULE_ORDER:
        return None
    rest = rest.strip()
    if not rest:
        return None
    if rule_type in {"DOMAIN", "DOMAIN-SUFFIX"}:
        host = rest.split(",", 1)[0].strip().lower()
        if not valid_host(host):
            return None
        return f"{rule_type},{host}"
    return f"{rule_type},{rest}"


def blocked_gvt(rule: str) -> bool:
    host = rule.split(",", 1)[-1].split(",", 1)[0].strip().lower().strip(".")
    return host == "gvt1.com" or host.endswith(".gvt1.com") or host == "gvt2.com" or host.endswith(".gvt2.com")


def canonicalize_youtube(rule: str) -> str | None:
    if blocked_gvt(rule):
        return None
    rule_type, _, rest = rule.partition(",")
    host = rest.split(",", 1)[0].strip().lower()
    if host in EXACT_YOUTUBE_HOSTS and rule_type in {"DOMAIN", "DOMAIN-SUFFIX"}:
        return f"DOMAIN,{host}"
    return rule


def unique_sorted(rules: list[str]) -> list[str]:
    return sorted(set(rules), key=sort_key)


def for_client(rules: list[str], client: str) -> list[str]:
    if client == "Loon":
        return list(rules)
    if client == "Mihomo":
        return [rule for rule in rules if rule.split(",", 1)[0] not in MIHOMO_SKIP]
    raise ValueError(client)


def render(client: str, rules: list[str], header: list[str]) -> str:
    lines = [f"# {line}" for line in header]
    lines.append("")
    if client == "Loon":
        lines.extend(rules)
    elif client == "Mihomo":
        lines.append("payload:")
        for rule in rules:
            lines.append(f"  - '{rule.replace(chr(39), chr(39) * 2)}'")
    else:
        raise ValueError(client)
    return "\n".join(lines) + "\n"


def load_output_rules(text: str) -> list[str]:
    rules = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped == "payload:":
            continue
        if stripped.startswith("- "):
            stripped = stripped[2:].strip()
            if stripped.startswith("'") and stripped.endswith("'"):
                stripped = stripped[1:-1].replace("''", "'")
        rules.append(stripped)
    return rules
