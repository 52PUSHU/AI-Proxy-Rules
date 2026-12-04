import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.rulelib import MIHOMO_SKIP, load_output_rules
LOAD_ORDER = [
    "AdvertisingLite",
    "YouTubeX",
    "AI",
    "AppleAI",
    "AppleProxy",
    "Apple",
    "TikTok",
    "ChinaMaxNoIP",
    "CNFallback",
]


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
        self.assertLess(loon.find("AppleAI.list"), loon.find("AppleProxy.list"))
        self.assertLess(loon.find("AppleProxy.list"), loon.find("Apple.list"))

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
                "DOMAIN-SUFFIX,google.com",
                "DOMAIN-SUFFIX,googleapis.com",
                "DOMAIN-SUFFIX,copilot.microsoft.com",
                "DOMAIN-SUFFIX,copilot.cloud.microsoft",
                "DOMAIN-SUFFIX,m365.cloud.microsoft",
                "DOMAIN-SUFFIX,sydney.bing.com",
                "DOMAIN-SUFFIX,edgeservices.bing.com",
            ):
                self.assertIn(rule, ai)
                self.assertNotIn(rule, youtube)

    def test_client_parity_and_loon_only_types(self) -> None:
        names = LOAD_ORDER + ["Microsoft365"]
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
        plugin = (ROOT / "Loon" / "AdvertisingLite_MITM.plugin").read_text(encoding="utf-8")
        self.assertIn("blackmatrix7", plugin)
        notice = (ROOT / "NOTICE").read_text(encoding="utf-8")
        self.assertIn("GPL-2.0", notice)
        self.assertIn("blackmatrix7/ios_rule_script", notice)
        self.assertTrue((ROOT / "licenses" / "GPL-2.0.txt").is_file())


if __name__ == "__main__":
    unittest.main()
