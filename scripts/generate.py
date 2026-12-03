import json
import re
from pathlib import Path

DOMAIN_RE = re.compile(r"^[a-z0-9-]+(?:\.[a-z0-9-]+)+$")
RULE_PATTERNS = [
    re.compile(r"^DOMAIN,[a-z0-9-]+(?:\.[a-z0-9-]+)+$"),
    re.compile(r"^DOMAIN-SUFFIX,[a-z0-9-]+(?:\.[a-z0-9-]+)*$"),
    re.compile(r"^DOMAIN-KEYWORD,[a-z0-9-]+$"),
    re.compile(r"^IP-CIDR,\d{1,3}(?:\.\d{1,3}){3}/\d{1,2}(?:,no-resolve)?$"),
    re.compile(r"^GEOIP,[A-Z]{2}(?:,no-resolve)?$"),
]
RULE_ORDER = {
    "DOMAIN": 0,
    "DOMAIN-SUFFIX": 1,
    "DOMAIN-KEYWORD": 2,
    "IP-CIDR": 3,
    "GEOIP": 4,
}


def normalize_entry(entry: str) -> str:
    if "," not in entry:
        if not DOMAIN_RE.fullmatch(entry):
            raise ValueError(f"Invalid domain entry: {entry!r}")
        return f"DOMAIN-SUFFIX,{entry}"
    if not any(p.fullmatch(entry) for p in RULE_PATTERNS):
        raise ValueError(f"Invalid rule entry: {entry!r}")
    return entry


def sort_key(rule: str) -> tuple[int, str]:
    rule_type, _, rest = rule.partition(",")
    return (RULE_ORDER[rule_type], rest)


# Both clients load YouTubeX before AI and assign them to different policies.
# Drop identical rules from every AI output so those hosts stay only in YouTubeX.
OMIT_DUPLICATE_OF = {"AI": "YouTubeX"}

AI_ONLY = (
    "DOMAIN-SUFFIX,x.ai",
    "DOMAIN-SUFFIX,xai.com",
    "DOMAIN-SUFFIX,grok.com",
    "DOMAIN-SUFFIX,grokipedia.com",
    "DOMAIN-SUFFIX,google.com",
    "DOMAIN-SUFFIX,googleapis.com",
)

YOUTUBEX_REQUIRED = (
    "DOMAIN,youtubei.googleapis.com",
    "DOMAIN,youtube.googleapis.com",
    "DOMAIN,wide-youtube.l.google.com",
    "DOMAIN,youtube-ui.l.google.com",
    "DOMAIN-SUFFIX,ggpht.com",
)


def render(folder: str, rules: list[str]) -> str:
    if folder == "Loon":
        return "".join(f"{rule}\n" for rule in rules)
    if folder == "Mihomo":
        return "payload:\n" + "".join(f"  - '{rule}'\n" for rule in rules)
    raise ValueError(folder)


def emitted_rules(name: str, normalized: dict[str, list[str]]) -> list[str]:
    rules = normalized[name]
    source = OMIT_DUPLICATE_OF.get(name)
    if not source:
        return rules
    banned = set(normalized[source])
    return [rule for rule in rules if rule not in banned]


def check_invariants(normalized: dict[str, list[str]], emitted: dict[str, list[str]]) -> None:
    youtube_x = set(normalized["YouTubeX"])
    ai = set(emitted["AI"])
    missing = [rule for rule in YOUTUBEX_REQUIRED if rule not in youtube_x]
    if missing:
        raise SystemExit(f"YouTubeX missing required rules: {missing}")
    if any("gvt1.com" in rule for rules in normalized.values() for rule in rules):
        raise SystemExit("gvt1.com must not be added; it also serves Chrome and Play updates")
    for rule in AI_ONLY:
        if rule not in ai:
            raise SystemExit(f"{rule} must stay in AI")
        if rule in youtube_x:
            raise SystemExit(f"{rule} must stay out of YouTubeX")
    overlap = sorted(youtube_x & ai)
    if overlap:
        raise SystemExit(f"AI still repeats YouTubeX rules: {overlap}")
    for rule in ("DOMAIN-SUFFIX,youtube.com", "DOMAIN-SUFFIX,x.com", "DOMAIN-SUFFIX,ggpht.com"):
        if rule not in youtube_x:
            raise SystemExit(f"{rule} must stay in YouTubeX")
        if rule in ai:
            raise SystemExit(f"{rule} must not be in AI")


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / "source/domains.json").read_text(encoding="utf-8"))
    normalized = {
        name: sorted({normalize_entry(entry) for entry in entries}, key=sort_key)
        for name, entries in data.items()
    }
    emitted = {name: emitted_rules(name, normalized) for name in normalized}
    check_invariants(normalized, emitted)
    for name in normalized:
        for folder, ext in (("Loon", "list"), ("Mihomo", "yaml")):
            target = root / folder / f"{name}.{ext}"
            target.parent.mkdir(exist_ok=True)
            target.write_text(render(folder, emitted[name]), encoding="utf-8")


if __name__ == "__main__":
    main()
