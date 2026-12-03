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


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / "source/domains.json").read_text(encoding="utf-8"))
    for name, entries in data.items():
        rules = sorted({normalize_entry(e) for e in entries}, key=sort_key)
        for folder, ext, content in [
            ("Loon", "list", "".join(f"{r}\n" for r in rules)),
            ("Mihomo", "yaml", "payload:\n" + "".join(f"  - '{r}'\n" for r in rules)),
        ]:
            target = root / folder / f"{name}.{ext}"
            target.parent.mkdir(exist_ok=True)
            target.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
