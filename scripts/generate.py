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

# Keep regional optional services separate from common Apple traffic.
APPLE_PROXY_KEEP = frozenset({
    "DOMAIN,developer.apple.com",
    "DOMAIN,devimages-cdn.apple.com",
    "DOMAIN,devstreaming-cdn.apple.com",
    "DOMAIN,docs-assets.developer.apple.com",
    "DOMAIN,hls-svod.itunes.apple.com",
    "DOMAIN,news-assets.apple.com",
    "DOMAIN,news-client.apple.com",
    "DOMAIN,news-edge.apple.com",
    "DOMAIN,news-events.apple.com",
    "DOMAIN,testflight.apple.com",
    "DOMAIN,tv.applemusic.com",
    "DOMAIN,uts-api.itunes.apple.com",
    "DOMAIN-SUFFIX,apple.news",
    "DOMAIN-SUFFIX,tv.apple.com",
    "USER-AGENT,AppleNews*",
    "USER-AGENT,AppleTV*",
    "USER-AGENT,com.apple.news*",
    "USER-AGENT,com.apple.tv*",
})
APPLE_DIRECT_OMIT = {"DOMAIN-SUFFIX,akadns.net"}

# Identical YouTubeX rules are removed from AI for both clients.
OMIT_DUPLICATE_OF = {"AI": "YouTubeX"}

AI_ONLY = (
    "DOMAIN-SUFFIX,x.ai",
    "DOMAIN-SUFFIX,xai.com",
    "DOMAIN-SUFFIX,grok.com",
    "DOMAIN-SUFFIX,grokipedia.com",
)

COPILOT_IN_AI = (
    "DOMAIN-SUFFIX,copilot.microsoft.com",
    "DOMAIN-SUFFIX,copilot.cloud.microsoft",
    "DOMAIN-SUFFIX,m365.cloud.microsoft",
    "DOMAIN-SUFFIX,sydney.bing.com",
    "DOMAIN-SUFFIX,edgeservices.bing.com",
)

# These stay in source/upstream/GitHub.list and are removed from the published set.
# githubcopilot.com stays on the AI policy. DOMAIN-KEYWORD,github would still match it.
# The npm hosts and the Aliyun avatar host are outside the prepared GitHub set.
GITHUB_OMIT = frozenset({
    "DOMAIN-SUFFIX,githubcopilot.com",
    "DOMAIN-KEYWORD,github",
    "DOMAIN-SUFFIX,npm.community",
    "DOMAIN-SUFFIX,npmjs.com",
    "DOMAIN-SUFFIX,npmjs.org",
    "DOMAIN-SUFFIX,github-avatars.oss-cn-hongkong.aliyuncs.com",
})

GITHUB_STILL_IN_AI = (
    "DOMAIN-SUFFIX,github.com",
    "DOMAIN-SUFFIX,githubusercontent.com",
    "DOMAIN-SUFFIX,githubassets.com",
    "DOMAIN-SUFFIX,githubcopilot.com",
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
        "GitHub": [rule for rule in load_snapshot("GitHub") if rule not in GITHUB_OMIT],
        "Telegram": load_snapshot("Telegram"),
        "GoogleAI": unique_sorted(custom["GoogleAI"]),
        "AI": unique_sorted(custom["AI"]),
        "AppleAI": unique_sorted(custom["AppleAI"]),
        "AppleProxy": [rule for rule in load_snapshot("AppleProxy") if rule in APPLE_PROXY_KEEP],
        "Apple": unique_sorted([rule for rule in load_snapshot("Apple") if rule not in APPLE_DIRECT_OMIT] + custom["AppleDirect"]),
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
    google_ai = set(sets["GoogleAI"])
    if not {"DOMAIN-SUFFIX,google.com", "DOMAIN-SUFFIX,googleapis.com"} <= google_ai:
        raise SystemExit("GoogleAI must include shared Google domains")
    if google_ai & (ai | youtube_x):
        raise SystemExit("GoogleAI must be nonempty and distinct from AI and YouTubeX")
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
    github_snapshot = set(load_snapshot("GitHub"))
    github = set(sets["GitHub"])
    for rule in ("DOMAIN-SUFFIX,githubcopilot.com", "DOMAIN-KEYWORD,github"):
        if rule not in github_snapshot:
            raise SystemExit(f"GitHub snapshot must keep {rule} so the published set can omit it")
    leaked = sorted(GITHUB_OMIT & github)
    if leaked:
        raise SystemExit(f"GitHub must omit: {leaked}")
    for rule in GITHUB_STILL_IN_AI:
        if rule not in ai:
            raise SystemExit(f"{rule} must stay in AI")
    if "DOMAIN-SUFFIX,collector-cdn.github.com" not in set(sets["AdvertisingLite"]):
        raise SystemExit("AdvertisingLite must keep collector-cdn.github.com")
    if "DOMAIN-SUFFIX,collector-cdn.github.com" in github:
        raise SystemExit("collector-cdn.github.com stays in AdvertisingLite, not GitHub")
    for rule in (
        "DOMAIN-SUFFIX,telegram.org",
        "DOMAIN-SUFFIX,t.me",
        "IP-CIDR,91.108.0.0/16,no-resolve",
        "IP-CIDR6,2001:b28:f23c::/47,no-resolve",
        "IP-ASN,62041,no-resolve",
    ):
        if rule not in sets["Telegram"]:
            raise SystemExit(f"Telegram missing {rule}")
    for rule in sets["Telegram"]:
        kind = rule.split(",", 1)[0]
        if kind in {"IP-CIDR", "IP-CIDR6", "IP-ASN"} and not rule.endswith(",no-resolve"):
            raise SystemExit(f"Telegram IP rule must keep no-resolve: {rule}")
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
        "GitHub": "Upstream GitHub list. githubcopilot.com and DOMAIN-KEYWORD,github are omitted so Copilot stays on the AI policy. npm hosts and github-avatars.oss-cn-hongkong.aliyuncs.com are omitted. Load after AdvertisingLite and before AI.",
        "Telegram": "Upstream Telegram list. IP-CIDR, IP-CIDR6, and IP-ASN keep no-resolve. Load before CNFallback.",
        "GoogleAI": "Google and Google AI services. Load after YouTubeX.",
        "AI": "Maintained in source/domains.json, including the former Copilot.list domains. YouTubeX rules are not repeated here. github.com, githubusercontent.com, githubassets.com, and githubcopilot.com stay here.",
        "AppleAI": "Apple PCC and specific cloud AI endpoints (AppleFlow MIT). Load before AppleProxy and Apple; ordinary Siri stays direct.",
        "AppleProxy": "Optional regional News, TV, TestFlight and developer services. Ordinary store, iCloud, Siri and certificate traffic stay direct.",
        "Apple": "Apple upstream plus specific Siri, identity and APNs direct domains (AppleFlow MIT); omit generic akadns.net. Load after AppleAI and AppleProxy.",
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
