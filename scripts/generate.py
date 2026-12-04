"""Build Loon and Mihomo rule files from domains.json and vendored upstream snapshots."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from rulelib import (
    EXACT_YOUTUBE_HOSTS,
    blocked_gvt,
    canonicalize_youtube,
    for_client,
    normalize_hand_entry,
    render,
    unique_sorted,
)

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / "source" / "upstream"

# Identical YouTubeX rules are removed from AI for both clients.
OMIT_DUPLICATE_OF = {"AI": "YouTubeX"}

AI_ONLY = (
    "DOMAIN-SUFFIX,x.ai",
    "DOMAIN-SUFFIX,xai.com",
    "DOMAIN-SUFFIX,grok.com",
    "DOMAIN-SUFFIX,grokipedia.com",
    "DOMAIN-SUFFIX,google.com",
    "DOMAIN-SUFFIX,googleapis.com",
)

COPILOT_IN_AI = (
    "DOMAIN-SUFFIX,copilot.microsoft.com",
    "DOMAIN-SUFFIX,copilot.cloud.microsoft",
    "DOMAIN-SUFFIX,m365.cloud.microsoft",
    "DOMAIN-SUFFIX,sydney.bing.com",
    "DOMAIN-SUFFIX,edgeservices.bing.com",
)

YOUTUBEX_REQUIRED = (
    "DOMAIN,youtubei.googleapis.com",
    "DOMAIN,youtube.googleapis.com",
    "DOMAIN,youtubeembeddedplayer.googleapis.com",
    "DOMAIN,wide-youtube.l.google.com",
    "DOMAIN,youtube-ui.l.google.com",
    "DOMAIN-SUFFIX,ggpht.com",
    "DOMAIN-SUFFIX,ggpht.cn",
    "DOMAIN-SUFFIX,video.google.com",
    "DOMAIN-SUFFIX,youtube.com",
    "DOMAIN-SUFFIX,x.com",
    "DOMAIN-SUFFIX,twitter.com",
    "USER-AGENT,YouTube*",
)

RETIRED = (
    ("Loon", "Copilot.list"),
    ("Mihomo", "Copilot.yaml"),
)


def load_snapshot(name: str) -> list[str]:
    path = UPSTREAM / f"{name}.list"
    if not path.is_file():
        raise SystemExit(f"Missing {path}. Run python3 scripts/sync_upstream.py")
    rules = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rules.append(line.strip())
    return rules


def build_sets(custom: dict[str, list[str]]) -> dict[str, list[str]]:
    youtube_upstream = []
    for rule in load_snapshot("YouTube"):
        rewritten = canonicalize_youtube(rule)
        if rewritten:
            youtube_upstream.append(rewritten)
    youtube_custom = []
    for rule in custom["YouTubeX"]:
        rewritten = canonicalize_youtube(rule)
        if rewritten:
            youtube_custom.append(rewritten)
    sets = {
        "AdvertisingLite": load_snapshot("AdvertisingLite"),
        "YouTubeX": unique_sorted(youtube_custom + youtube_upstream),
        "AI": unique_sorted(custom["AI"]),
        "AppleAI": unique_sorted(custom["AppleAI"]),
        "AppleProxy": load_snapshot("AppleProxy"),
        "Apple": load_snapshot("Apple"),
        "TikTok": load_snapshot("TikTok"),
        "ChinaMaxNoIP": load_snapshot("ChinaMaxNoIP"),
        "CNFallback": unique_sorted(custom["CNFallback"]),
        "Microsoft365": unique_sorted(custom["Microsoft365"]),
    }
    for name, source in OMIT_DUPLICATE_OF.items():
        banned = set(sets[source])
        sets[name] = [rule for rule in sets[name] if rule not in banned]
    return sets


def check_invariants(sets: dict[str, list[str]]) -> None:
    youtube_x = set(sets["YouTubeX"])
    ai = set(sets["AI"])
    missing = [rule for rule in YOUTUBEX_REQUIRED if rule not in youtube_x]
    if missing:
        raise SystemExit(f"YouTubeX missing required rules: {missing}")
    for host in EXACT_YOUTUBE_HOSTS:
        if f"DOMAIN-SUFFIX,{host}" in youtube_x:
            raise SystemExit(f"{host} must stay an exact DOMAIN rule")
    if any(blocked_gvt(rule) for rule in youtube_x):
        raise SystemExit("gvt1.com and gvt2.com must not be in YouTubeX")
    if any(rule.startswith("DOMAIN-SET,") for rules in sets.values() for rule in rules):
        raise SystemExit("DOMAIN-SET stubs are not allowed")
    for rule in AI_ONLY + COPILOT_IN_AI:
        if rule not in ai:
            raise SystemExit(f"{rule} must stay in AI")
        if rule in youtube_x:
            raise SystemExit(f"{rule} must stay out of YouTubeX")
    overlap = sorted(youtube_x & ai)
    if overlap:
        raise SystemExit(f"AI still repeats YouTubeX rules: {overlap}")
    for rule in ("DOMAIN-SUFFIX,youtube.com", "DOMAIN-SUFFIX,x.com", "DOMAIN-SUFFIX,ggpht.com"):
        if rule not in youtube_x or rule in ai:
            raise SystemExit(f"{rule} must be in YouTubeX only")
    china = sets["ChinaMaxNoIP"]
    if len(china) < 50000:
        raise SystemExit(f"ChinaMaxNoIP is too small ({len(china)} rules)")
    if any(rule.startswith("IP-CIDR") or rule.startswith("GEOIP,") for rule in china):
        raise SystemExit("ChinaMaxNoIP must not contain IP or GEOIP rules")
    if "GEOIP,CN,no-resolve" not in sets["CNFallback"] or "DOMAIN-SUFFIX,cn" not in sets["CNFallback"]:
        raise SystemExit("CNFallback must keep DOMAIN-SUFFIX,cn and GEOIP,CN,no-resolve")
    if len(sets["AdvertisingLite"]) < 30000:
        raise SystemExit("AdvertisingLite is too small")
    if not any(rule.startswith("URL-REGEX,") for rule in sets["AdvertisingLite"]):
        raise SystemExit("AdvertisingLite must keep URL-REGEX rules")


def header_for(name: str, client: str) -> list[str]:
    common = [
        "Derived from blackmatrix7/ios_rule_script where noted. License: GPL-2.0-only.",
        "https://github.com/blackmatrix7/ios_rule_script",
        "See NOTICE for attribution and local modifications.",
    ]
    notes = {
        "AdvertisingLite": "Merged AdvertisingLite.list with AdvertisingLite_Domain.list. URL-REGEX is kept for Loon; HTTPS matching needs MITM (Loon/AdvertisingLite_MITM.plugin).",
        "YouTubeX": "Upstream YouTube plus this repo's X/Twitter rules. Leak hosts stay exact DOMAIN rules. gvt1.com and gvt2.com are removed.",
        "AI": "Maintained in source/domains.json, including the former Copilot.list domains. YouTubeX rules are not repeated here.",
        "AppleAI": "Maintained in source/domains.json. Load before AppleProxy and Apple.",
        "AppleProxy": "Upstream AppleProxy (App Store, iTunes, TestFlight, News, developer, Private Relay hosts).",
        "Apple": "Merged Apple.list with Apple_Domain.list. Load after AppleAI and AppleProxy.",
        "TikTok": "Upstream TikTok.",
        "ChinaMaxNoIP": "Merged ChinaMaxNoIP.list with ChinaMaxNoIP_Domain.list. No IP-CIDR. Load before CNFallback.",
        "CNFallback": "Maintained in source/domains.json. GEOIP,CN stays here even if DOMAIN-SUFFIX,cn is also in ChinaMaxNoIP.",
        "Microsoft365": "Maintained in source/domains.json. Optional; not part of the default load order.",
    }
    lines = common + [notes[name]]
    if client == "Mihomo":
        lines.append("USER-AGENT and URL-REGEX are omitted; Mihomo classical rule-providers do not support them.")
    return lines


def main() -> None:
    data = json.loads((ROOT / "source" / "domains.json").read_text(encoding="utf-8"))
    custom = {
        name: unique_sorted([normalize_hand_entry(entry) for entry in entries])
        for name, entries in data.items()
    }
    sets = build_sets(custom)
    check_invariants(sets)
    for name, rules in sets.items():
        for client, ext in (("Loon", "list"), ("Mihomo", "yaml")):
            target = ROOT / client / f"{name}.{ext}"
            target.parent.mkdir(exist_ok=True)
            target.write_text(
                render(client, for_client(rules, client), header_for(name, client)),
                encoding="utf-8",
            )
    plugin_src = UPSTREAM / "AdvertisingLite_MITM.plugin"
    plugin_dst = ROOT / "Loon" / "AdvertisingLite_MITM.plugin"
    plugin_body = plugin_src.read_text(encoding="utf-8")
    plugin_header = (
        "# Upstream: blackmatrix7/ios_rule_script rule/Loon/AdvertisingLite/AdvertisingLite_MITM.plugin\n"
        "# License: GPL-2.0-only. See NOTICE.\n"
    )
    if not plugin_body.startswith("# Upstream:"):
        plugin_body = plugin_header + plugin_body
    plugin_dst.write_text(plugin_body, encoding="utf-8")
    for folder, filename in RETIRED:
        stale = ROOT / folder / filename
        if stale.exists():
            stale.unlink()


if __name__ == "__main__":
    main()
