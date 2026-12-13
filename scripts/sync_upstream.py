"""Download blackmatrix7 Loon lists and store normalized snapshots.

Run this when refreshing upstream data. `generate.py` does not use the network;
it reads `source/upstream/`.
"""

from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from rulelib import parse_domain_line, parse_typed_line, unique_sorted

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM_DIR = ROOT / "source" / "upstream"
REPO = "blackmatrix7/ios_rule_script"
MIRRORS = (
    "https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/{path}",
    "https://cdn.jsdelivr.net/gh/blackmatrix7/ios_rule_script@master/{path}",
)

# Loon `.list` files are merged with `*_Domain.list` when that file exists.
# ChinaMaxNoIP is domain-only: IP rules are dropped even if upstream adds them.
SETS = {
    "AdvertisingLite": {
        "list": "rule/Loon/AdvertisingLite/AdvertisingLite.list",
        "domain": "rule/Loon/AdvertisingLite/AdvertisingLite_Domain.list",
        "drop_types": [],
        "min_rules": 30000,
    },
    "YouTube": {
        "list": "rule/Loon/YouTube/YouTube.list",
        "domain": None,
        "drop_types": [],
        "min_rules": 100,
    },
    "Apple": {
        "list": "rule/Loon/Apple/Apple.list",
        "domain": "rule/Loon/Apple/Apple_Domain.list",
        "drop_types": [],
        "min_rules": 1000,
    },
    "AppleProxy": {
        "list": "rule/Loon/AppleProxy/AppleProxy.list",
        "domain": None,
        "drop_types": [],
        "min_rules": 30,
    },
    "TikTok": {
        "list": "rule/Loon/TikTok/TikTok.list",
        "domain": None,
        "drop_types": [],
        "min_rules": 20,
    },
    "GitHub": {
        "list": "rule/Loon/GitHub/GitHub.list",
        "domain": None,
        "drop_types": [],
        "min_rules": 25,
    },
    "Telegram": {
        "list": "rule/Loon/Telegram/Telegram.list",
        "domain": None,
        "drop_types": [],
        "min_rules": 35,
    },
    "ChinaMaxNoIP": {
        "list": "rule/Loon/ChinaMaxNoIP/ChinaMaxNoIP.list",
        "domain": "rule/Loon/ChinaMaxNoIP/ChinaMaxNoIP_Domain.list",
        "drop_types": ["IP-CIDR", "IP-CIDR6", "GEOIP"],
        "min_rules": 50000,
    },
}

PLUGIN = "rule/Loon/AdvertisingLite/AdvertisingLite_MITM.plugin"


def fetch(path: str) -> str:
    errors: list[str] = []
    for template in MIRRORS:
        url = template.format(path=path)
        for attempt in range(3):
            try:
                request = urllib.request.Request(url, headers={"User-Agent": "AI-Proxy-Rules-sync"})
                with urllib.request.urlopen(request, timeout=120) as response:
                    body = response.read()
                if len(body) < 50:
                    raise RuntimeError(f"response too small ({len(body)} bytes)")
                return body.decode("utf-8")
            except (urllib.error.URLError, TimeoutError, RuntimeError, UnicodeError) as exc:
                errors.append(f"{url} attempt {attempt + 1}: {exc}")
                time.sleep(1 + attempt)
    raise SystemExit("Failed to download " + path + "\n" + "\n".join(errors))


def updated_stamp(text: str) -> str:
    for line in text.splitlines():
        if line.startswith("# UPDATED:"):
            return line.split(":", 1)[1].strip()
    return ""


def parse_list(text: str, rejected: list[str]) -> list[str]:
    rules = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("DOMAIN-SET,"):
            continue
        parsed = parse_typed_line(stripped)
        if parsed is None:
            if len(rejected) < 30:
                rejected.append(stripped)
            continue
        rules.append(parsed)
    return rules


def parse_domains(text: str, rejected: list[str]) -> list[str]:
    rules = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        parsed = parse_domain_line(stripped)
        if parsed is None:
            if len(rejected) < 30:
                rejected.append(stripped)
            continue
        rules.append(parsed)
    return rules


def upstream_commit() -> str:
    url = "https://api.github.com/repos/blackmatrix7/ios_rule_script/commits/master"
    request = urllib.request.Request(url, headers={"User-Agent": "AI-Proxy-Rules-sync", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.load(response)
        return payload.get("sha", "")
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError):
        return ""


def main() -> None:
    UPSTREAM_DIR.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, object] = {
        "upstream": "https://github.com/blackmatrix7/ios_rule_script",
        "license": "GPL-2.0-only",
        "license_file": "licenses/GPL-2.0.txt",
        "commit": upstream_commit(),
        "retrieved": date.today().isoformat(),
        "sets": {},
    }
    sets = manifest["sets"]
    assert isinstance(sets, dict)

    for name, spec in SETS.items():
        rejected: list[str] = []
        list_text = fetch(spec["list"])
        rules = parse_list(list_text, rejected)
        sources = [spec["list"]]
        if spec["domain"]:
            domain_text = fetch(spec["domain"])
            rules.extend(parse_domains(domain_text, rejected))
            sources.append(spec["domain"])
        drop = set(spec["drop_types"])
        rules = [rule for rule in rules if rule.split(",", 1)[0] not in drop]
        rules = unique_sorted(rules)
        if any(rule.startswith("DOMAIN-SET,") for rule in rules):
            raise SystemExit(f"{name} still contains DOMAIN-SET")
        if len(rules) < spec["min_rules"]:
            raise SystemExit(f"{name} has {len(rules)} rules, expected at least {spec['min_rules']}")
        if rejected:
            raise SystemExit(f"{name} has unparsed lines: {rejected}")
        (UPSTREAM_DIR / f"{name}.list").write_text("".join(f"{rule}\n" for rule in rules), encoding="utf-8")
        sets[name] = {
            "sources": sources,
            "updated": updated_stamp(list_text),
            "rules": len(rules),
            "dropped_types": spec["drop_types"],
        }
        print(f"{name}: {len(rules)} rules")

    plugin = fetch(PLUGIN)
    (UPSTREAM_DIR / "AdvertisingLite_MITM.plugin").write_text(plugin if plugin.endswith("\n") else plugin + "\n", encoding="utf-8")
    sets["AdvertisingLite_MITM"] = {
        "sources": [PLUGIN],
        "updated": "",
        "rules": 0,
        "dropped_types": [],
    }
    (UPSTREAM_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {UPSTREAM_DIR / 'manifest.json'}")


if __name__ == "__main__":
    main()
