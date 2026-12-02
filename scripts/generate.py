import json
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
data = json.loads((root / "source/domains.json").read_text(encoding="utf-8"))
for name, domains in data.items():
    domains = sorted(set(domains))
    assert all(re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", d) for d in domains)
    for folder, ext, content in [
        ("Loon", "list", "".join(f"DOMAIN-SUFFIX,{d}\n" for d in domains)),
        ("Mihomo", "yaml", "payload:\n" + "".join(f"  - 'DOMAIN-SUFFIX,{d}'\n" for d in domains)),
    ]:
        target = root / folder / f"{name}.{ext}"
        target.parent.mkdir(exist_ok=True)
        target.write_text(content, encoding="utf-8")
