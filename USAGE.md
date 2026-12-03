# AI-Proxy-Rules

统一维护 Loon 和 Mihomo 的候选域名规则。仅包含公开服务域名与通用分流规则，不包含任何节点、订阅链接或个人隐私信息。

## 规则集清单

| 规则集 | 说明 |
|---|---|
| `AI` | 主流 AI 工具、Google 全家桶、GitHub、Cursor/Windsurf 等（为兼容现有 Mihomo 配置仍保留基础 YouTube/X 域名） |
| `YouTubeX` | YouTube（含 `youtubei.googleapis.com`）与 X/Twitter 独立分流；在 Loon 中放在 `AI` 之前可实现单独走指定线路 |
| `AppleAI` | Apple Intelligence、Siri 与 Private Cloud Compute（不含 `mzstatic.com`，避免 CDN 走代理） |
| `Copilot` | Microsoft Copilot / Bing AI 可选规则集（若与 `Microsoft365` 同用，放在其之前） |
| `Microsoft365` | Microsoft 365 / Teams / Outlook 等办公直连或独立分流规则 |
| `CNFallback` | 国内兜底规则（`DOMAIN-SUFFIX,cn` + `GEOIP,CN,no-resolve`），放在 `[Remote Rule]` 末尾、`FINAL` 之前 |

## Loon

在 `[Remote Rule]` 中按优先级从上到下引入（去广告放最顶，`YouTubeX` 必须在 `AI` 之前，`CNFallback` 放在最底）：

```ini
https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Loon/YouTubeX.list, policy=YouTube与X, tag=YouTubeX, enabled=true
https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Loon/AI.list, policy=AI工具, tag=AI, enabled=true
https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Loon/Copilot.list, policy=AI工具, tag=Copilot, enabled=true
https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Loon/AppleAI.list, policy=AI工具, tag=AppleAI, enabled=true
# ... 其他规则（Apple 直连、流媒体、ChinaMaxNoIP、Global 等）...
https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Loon/CNFallback.list, policy=DIRECT, tag=CNFallback, enabled=true
```

## Mihomo

将以下配置合并到现有配置，不要删除节点及代理组：

```yaml
rule-providers:
  AI:
    type: http
    behavior: classical
    format: yaml
    url: https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Mihomo/AI.yaml
    path: ./ruleset/ai.yaml
    interval: 86400
  Microsoft365:
    type: http
    behavior: classical
    format: yaml
    url: https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Mihomo/Microsoft365.yaml
    path: ./ruleset/microsoft365.yaml
    interval: 86400
rules:
  - RULE-SET,Microsoft365,DIRECT
  - RULE-SET,AI,AI-PROXY
  - MATCH,DIRECT
```

## 维护说明

- 公开仓库才可直接匿名下载上述 Raw URL。
- 修改 `source/domains.json` 后，可直接推送到 GitHub 由 Actions 自动生成，或本地运行 `python3 scripts/generate.py` 生成并提交。
- 参考语法：https://wiki.metacubex.one/config/rule-providers/ 和 https://nsloon.app/
