import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.rulelib import MIHOMO_SKIP, load_output_rules
LOAD_ORDER = [
    "AdvertisingLite",
    "YouTubeX",
    "GitHub",
    "Telegram",
    "GoogleAI",
    "AI",
    "AppleProxy",
    "Apple",
    "TikTok",
    "ChinaMaxNoIP",
    "CNFallback",
]

GITHUB_OMIT = {
    "DOMAIN-SUFFIX,githubcopilot.com",
    "DOMAIN-KEYWORD,github",
    "DOMAIN-SUFFIX,npm.community",
    "DOMAIN-SUFFIX,npmjs.com",
    "DOMAIN-SUFFIX,npmjs.org",
    "DOMAIN-SUFFIX,github-avatars.oss-cn-hongkong.aliyuncs.com",
}


def rules(folder: str, name: str) -> list[str]:
    ext = "list" if folder == "Loon" else "yaml"
    return load_output_rules((ROOT / folder / f"{name}.{ext}").read_text(encoding="utf-8"))


class RuleTests(unittest.TestCase):
    def test_load_order_and_local_urls(self) -> None:
        usage = (ROOT / "USAGE.md").read_text(encoding="utf-8")
        for url in [part for part in usage.split() if "raw.githubusercontent.com" in part]:
            self.assertIn("52PUSHU/AI-Proxy-Rules", url, url)
            self.assertNotIn("blackmatrix7", url)
        loon = usage.split("## Loon", 1)[1].split("## Mihomo", 1)[0]
        mihomo = usage.split("## Mihomo", 1)[1].split("## ", 1)[0]
        self.assert_order(loon, "Loon", "list")
        self.assert_order(mihomo, "Mihomo", "yaml")
        self.assertNotIn("Copilot.list", usage)
        self.assertNotIn("Copilot.yaml", usage)
        self.assertNotIn("Netflix.list", usage)
        self.assertNotIn("Global.list", usage)
        self.assertIn("MITM", usage)
        self.assertIn("REJECT", loon)
        self.assertIn("YouTube与X", loon)
        self.assertNotIn("Loon/AppleAI.list", loon)
        self.assertNotIn("Mihomo/AppleAI.yaml", mihomo)
        self.assertLess(loon.find("AppleProxy.list"), loon.find("Apple.list"))
        self.assertLess(loon.find("AdvertisingLite.list"), loon.find("GitHub.list"))
        self.assertLess(loon.find("GitHub.list"), loon.find("AI.list"))
        self.assertLess(loon.find("Telegram.list"), loon.find("CNFallback.list"))
        self.assertIn("代理选择", loon)
        self.assertIn("代理选择", mihomo)
        self.assertIn("collector-cdn.github.com", usage)
        self.assertIn("githubcopilot.com", usage)
        self.assertIn("策略由订阅者", usage)

    def assert_order(self, text: str, folder: str, ext: str) -> None:
        cursor = 0
        for name in LOAD_ORDER:
            token = f"{folder}/{name}.{ext}"
            found = text.find(token, cursor)
            self.assertGreaterEqual(found, 0, token)
            cursor = found + len(token)

    def test_youtube_x_and_ai_split(self) -> None:
        for folder in ("Loon", "Mihomo"):
            youtube = set(rules(folder, "YouTubeX"))
            ai = set(rules(folder, "AI"))
            for rule in (
                "DOMAIN,youtubei.googleapis.com",
                "DOMAIN,youtube.googleapis.com",
                "DOMAIN,youtubeembeddedplayer.googleapis.com",
                "DOMAIN,wide-youtube.l.google.com",
                "DOMAIN,youtube-ui.l.google.com",
                "DOMAIN-SUFFIX,ggpht.com",
                "DOMAIN-SUFFIX,ggpht.cn",
                "DOMAIN-SUFFIX,video.google.com",
                "DOMAIN-SUFFIX,youtube.com",
                "DOMAIN-SUFFIX,youtube.co.uk",
                "DOMAIN-SUFFIX,x.com",
                "DOMAIN-SUFFIX,twitter.com",
            ):
                self.assertIn(rule, youtube, folder)
                self.assertNotIn(rule, ai, folder)
            self.assertNotIn("DOMAIN-SUFFIX,googleapis.com", youtube)
            self.assertNotIn("DOMAIN-SUFFIX,google.com", youtube)
            self.assertTrue(any(rule.startswith("IP-CIDR,") for rule in youtube))
            self.assertFalse(any("gvt1.com" in rule or "gvt2.com" in rule for rule in youtube))
            for rule in (
                "DOMAIN-SUFFIX,x.ai",
                "DOMAIN-SUFFIX,xai.com",
                "DOMAIN-SUFFIX,grok.com",
                "DOMAIN-SUFFIX,grokipedia.com",
                "DOMAIN-SUFFIX,chatgpt.livekit.cloud",
                "DOMAIN-SUFFIX,copilot.microsoft.com",
                "DOMAIN-SUFFIX,copilot.cloud.microsoft",
                "DOMAIN-SUFFIX,m365.cloud.microsoft",
                "DOMAIN-SUFFIX,sydney.bing.com",
                "DOMAIN-SUFFIX,edgeservices.bing.com",
            ):
                self.assertIn(rule, ai)
                self.assertNotIn(rule, youtube)

    def test_apple_ai_siri_and_relay_hosts(self) -> None:
        ai_required = [
                "DOMAIN,gspe1-ssl.ls.apple.com",
                "DOMAIN,api-siri-prod.apple.com",
                "DOMAIN-SUFFIX,smp-device-content.apple.com",
                "DOMAIN-SUFFIX,issuer.apple.com",
                "DOMAIN-SUFFIX,ropes.apple.com",
                "DOMAIN,mask-api.icloud.com",
                "DOMAIN,mask-api.fe2.apple-dns.net",
                "DOMAIN,mask.icloud.com",
                "DOMAIN,mask-h2.icloud.com",
                "DOMAIN,ss-cleanup-proxy-prod.us-east-1m.app.apple.com",
                "DOMAIN-SUFFIX,app.apple.com",
                "DOMAIN-SUFFIX,apple-relay.apple.com",
                "DOMAIN,apple-relay.mask.apple-dns.net",
                "DOMAIN-SUFFIX,apple-relay.cloudflare.com",
                "DOMAIN,apple-carry-relay.cloudflare.com",
                "DOMAIN-SUFFIX,apple-relay.fastly-edge.com",
                "DOMAIN-SUFFIX,apple-relay.akamaized.net",
                "DOMAIN-SUFFIX,cp4.cloudflare.com"
        ]
        direct_required = [
                "DOMAIN-SUFFIX,guzzoni.apple.com",
                "DOMAIN-SUFFIX,siri.apple.com",
                "DOMAIN,dejavu.apple.com",
                "DOMAIN,sequoia.apple.com",
                "DOMAIN-SUFFIX,smoot.apple.com",
                "DOMAIN,identity.apple.com",
                "DOMAIN-SUFFIX,push.apple.com",
                "DOMAIN-SUFFIX,apple.com.edgekey.net"
        ]
        def matches(rule: str, host: str) -> bool:
            kind, _, value = rule.partition(",")
            if kind == "DOMAIN":
                return host == value
            if kind == "DOMAIN-SUFFIX":
                return host == value or host.endswith("." + value)
            if kind == "DOMAIN-KEYWORD":
                return value in host
            return False

        for folder in ("Loon", "Mihomo"):
            with self.subTest(folder=folder):
                ai = rules(folder, "AppleAI")
                proxy = rules(folder, "AppleProxy")
                direct = rules(folder, "Apple")
                self.assertEqual(set(ai_required), set(ai))
                self.assertTrue(set(ai_required) <= set(proxy))
                self.assertEqual(len(proxy), 36 if folder == "Loon" else 32)
                self.assertTrue(set(direct_required) <= set(direct))
                self.assertNotIn("DOMAIN-SUFFIX,akadns.net", direct)
                def route(host: str) -> str:
                    for name, rule_set in (("AppleProxy", proxy), ("Apple", direct)):
                        if any(matches(rule, host) for rule in rule_set):
                            return name
                    return "unmatched"

                for host in ("guzzoni.apple.com", "child.guzzoni.apple.com",
                             "seed.siri.apple.com", "dejavu.apple.com", "sequoia.apple.com",
                             "api-glb-sea.smoot.apple.com", "identity.apple.com", "api.push.apple.com",
                             "apps.apple.com", "buy.itunes.apple.com", "gateway.icloud.com",
                             "cdn.apple-cloudkit.com", "swcdn.apple.com", "ocsp.apple.com",
                             "cdn-apple.com", "www.digicert.com"):
                    self.assertEqual(route(host), "Apple", host)
                for host in ("gspe1-ssl.ls.apple.com", "api-siri-prod.apple.com",
                             "inference.issuer.apple.com", "mask-api.fe2.apple-dns.net",
                             "ss-cleanup-proxy-prod.us-east-1m.app.apple.com",
                             "apple-carry-relay.cloudflare.com", "apple-relay.mask.apple-dns.net"):
                    self.assertEqual(route(host), "AppleProxy", host)
                for host in ("news-client.apple.com", "testflight.apple.com",
                             "developer.apple.com", "tv.apple.com"):
                    self.assertEqual(route(host), "AppleProxy", host)
                for host in ("gemini.google.com", "chatgpt.com",
                             "unrelated.akadns.net", "unrelated-siri.example.com"):
                    self.assertEqual(route(host), "unmatched", host)

    def test_google_ai_split(self) -> None:
        google = rules("Loon", "GoogleAI")
        self.assertEqual(google, rules("Mihomo", "GoogleAI"))
        for folder in ("Loon", "Mihomo"):
            ai = set(rules(folder, "AI"))
            self.assertFalse(set(google) & (ai | set(rules(folder, "YouTubeX"))))
            for host in ("gemini.google.com", "notebooklm.google.com", "aistudio.google.com",
                         "generativelanguage.googleapis.com", "deepmind.com", "antigravity.google"):
                self.assertIn("DOMAIN-SUFFIX," + host, google)
            for host in ("google.com", "googleapis.com", "googleusercontent.com", "gstatic.com", "google.dev"):
                self.assertIn("DOMAIN-SUFFIX," + host, google)
                self.assertNotIn("DOMAIN-SUFFIX," + host, ai)

    def test_github_and_telegram(self) -> None:
        snapshot = [
            line.strip()
            for line in (ROOT / "source" / "upstream" / "GitHub.list").read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        for rule in ("DOMAIN-SUFFIX,githubcopilot.com", "DOMAIN-KEYWORD,github"):
            self.assertIn(rule, snapshot)
        for folder in ("Loon", "Mihomo"):
            github = rules(folder, "GitHub")
            telegram = rules(folder, "Telegram")
            ai = set(rules(folder, "AI"))
            ads = set(rules(folder, "AdvertisingLite"))
            self.assertEqual([rule for rule in snapshot if rule not in GITHUB_OMIT], github)
            for rule in GITHUB_OMIT:
                self.assertNotIn(rule, github)
            for rule in (
                "DOMAIN-SUFFIX,github.com",
                "DOMAIN-SUFFIX,githubusercontent.com",
                "DOMAIN-SUFFIX,githubassets.com",
                "DOMAIN-SUFFIX,githubcopilot.com",
            ):
                self.assertIn(rule, ai)
            self.assertIn("DOMAIN-SUFFIX,github.com", github)
            self.assertIn("DOMAIN-SUFFIX,githubusercontent.com", github)
            self.assertIn("DOMAIN-SUFFIX,githubassets.com", github)
            self.assertNotIn("DOMAIN-SUFFIX,collector-cdn.github.com", github)
            self.assertIn("DOMAIN-SUFFIX,collector-cdn.github.com", ads)
            self.assertNotIn("DOMAIN-SUFFIX,x.ai", github)
            self.assertNotIn("DOMAIN-SUFFIX,grok.com", github)
            self.assertTrue(all(rule.count(",") == 1 for rule in github))
            self.assertIn("DOMAIN-SUFFIX,telegram.org", telegram)
            self.assertIn("DOMAIN-SUFFIX,t.me", telegram)
            self.assertIn("IP-CIDR,91.108.0.0/16,no-resolve", telegram)
            self.assertIn("IP-CIDR6,2001:b28:f23c::/47,no-resolve", telegram)
            self.assertIn("IP-ASN,62041,no-resolve", telegram)
            ip_rules = [rule for rule in telegram if rule.split(",", 1)[0] in {"IP-CIDR", "IP-CIDR6", "IP-ASN"}]
            self.assertTrue(ip_rules)
            self.assertTrue(all(rule.endswith(",no-resolve") for rule in ip_rules))
            self.assertNotIn("代理选择", "\n".join(github + telegram))
            self.assertFalse(any("gvt1.com" in rule or "gvt2.com" in rule for rule in github + telegram))

    def test_client_parity_and_loon_only_types(self) -> None:
        names = LOAD_ORDER + ["Microsoft365", "AppleAI"]
        for name in names:
            loon = rules("Loon", name)
            mihomo = rules("Mihomo", name)
            self.assertEqual(
                [rule for rule in loon if rule.split(",", 1)[0] not in MIHOMO_SKIP],
                mihomo,
                name,
            )
        self.assertTrue(any(rule.startswith("USER-AGENT,") for rule in rules("Loon", "YouTubeX")))
        self.assertTrue(any(rule.startswith("URL-REGEX,") for rule in rules("Loon", "AdvertisingLite")))
        self.assertFalse(any(rule.startswith("URL-REGEX,") for rule in rules("Mihomo", "AdvertisingLite")))
        self.assertGreater(len(rules("Loon", "AdvertisingLite")), 30000)
        china = rules("Loon", "ChinaMaxNoIP")
        self.assertGreater(len(china), 50000)
        self.assertFalse(any(rule.startswith("IP-CIDR") or rule.startswith("DOMAIN-SET,") or rule.startswith("GEOIP,") for rule in china))
        self.assertIn("DOMAIN-SUFFIX,cn", china)
        fallback = rules("Loon", "CNFallback")
        self.assertIn("DOMAIN-SUFFIX,cn", fallback)
        self.assertIn("GEOIP,CN,no-resolve", fallback)
        self.assertGreater(len(rules("Loon", "Apple")), 1000)
        self.assertFalse((ROOT / "Loon" / "Copilot.list").exists())
        self.assertFalse((ROOT / "Mihomo" / "Copilot.yaml").exists())
        self.assertFalse((ROOT / "Loon" / "AdvertisingLite_MITM.plugin").exists())
        self.assertFalse((ROOT / "source" / "upstream" / "AdvertisingLite_MITM.plugin").exists())
        self.assertNotIn("AdvertisingLite_MITM.plugin", (ROOT / "USAGE.md").read_text(encoding="utf-8"))
        notice = (ROOT / "NOTICE").read_text(encoding="utf-8")
        self.assertIn("GPL-2.0", notice)
        self.assertIn("blackmatrix7/ios_rule_script", notice)
        self.assertTrue((ROOT / "licenses" / "GPL-2.0.txt").is_file())


if __name__ == "__main__":
    unittest.main()
