# AI-Proxy-Rules

统一维护 Loon 和 Mihomo 的候选域名规则。仅包含公开服务域名与通用分流规则，不包含任何节点、订阅链接或个人隐私信息。

## 规则集清单

| 规则集 | 说明 |
|---|---|
| `AI` | 主流 AI 工具、Google 全家桶、GitHub、Cursor/Windsurf 等。Loon 与 Mihomo 的 AI 规则都不再包含 YouTubeX 已有域名 |
| `YouTubeX` | YouTube 与 X/Twitter 独立分流。含精确域名 `youtubei.googleapis.com`、`youtube.googleapis.com`、`wide-youtube.l.google.com`、`youtube-ui.l.google.com`，以及图片域名 `ggpht.com`。不含 `x.ai` / Grok，也不含 `gvt1.com`。在 Loon 和 Mihomo 中都必须放在 `AI` 之前并保持启用 |
| `AppleAI` | Apple Intelligence、Siri 与 Private Cloud Compute（不含 `mzstatic.com`，避免 CDN 走代理） |
| `Copilot` | Microsoft Copilot / Bing AI 可选规则集（若与 `Microsoft365` 同用，放在其之前） |
| `Microsoft365` | Microsoft 365 / Teams / Outlook 等办公直连或独立分流规则 |
| `CNFallback` | 国内兜底规则（`DOMAIN-SUFFIX,cn` + `GEOIP,CN,no-resolve`），放在 `[Remote Rule]` 末尾、`FINAL` 之前 |

## Loon

在 `[Remote Rule]` 中按优先级从上到下引入（去广告放最顶，`YouTubeX` 必须在 `AI` 之前且保持启用，`CNFallback` 放在最底）：

```ini
https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Loon/YouTubeX.list, policy=YouTube与X, tag=YouTubeX, enabled=true
https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Loon/AI.list, policy=AI工具, tag=AI, enabled=true
https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Loon/Copilot.list, policy=AI工具, tag=Copilot, enabled=true
https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Loon/AppleAI.list, policy=AI工具, tag=AppleAI, enabled=true
# ... 其他规则（Apple 直连、流媒体、ChinaMaxNoIP、Global 等）...
https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Loon/CNFallback.list, policy=DIRECT, tag=CNFallback, enabled=true
```

## Mihomo

将以下配置合并到现有配置，不要删除节点及代理组。`YouTubeX` 必须写在 `AI` 之前，策略与 Loon 相同：

```yaml
rule-providers:
  YouTubeX:
    type: http
    behavior: classical
    format: yaml
    url: https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Mihomo/YouTubeX.yaml
    path: ./ruleset/youtubex.yaml
    interval: 86400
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
  - RULE-SET,YouTubeX,YouTube与X
  - RULE-SET,AI,AI-PROXY
  - MATCH,DIRECT
```

## 维护说明

- 公开仓库才可直接匿名下载上述 Raw URL。
- 修改 `source/domains.json` 后，可直接推送到 GitHub 由 Actions 自动生成，或本地运行 `python3 scripts/generate.py` 生成并提交。
- 参考语法：https://wiki.metacubex.one/config/rule-providers/ 和 https://nsloon.app/
- 生成 Loon `AI.list` 和 Mihomo `AI.yaml` 时都会去掉与 YouTubeX 完全相同的规则。`youtube.com`、`x.com`、`ggpht.com` 等只存在于 YouTubeX。两边都必须先加载 YouTubeX，再加载 AI。
- `x.ai`、`xai.com`、`grok.com`、`grokipedia.com` 只属于 AI，不要放进 YouTubeX。
- `youtubei.googleapis.com`、`youtube.googleapis.com`、`wide-youtube.l.google.com`、`youtube-ui.l.google.com` 使用精确 `DOMAIN`，避免把其它 Google API 卷进 YouTubeX。`google.com` 与 `googleapis.com` 后缀仍留在两边的 AI 规则中（Gemini 和其它 Google API 依赖它们）。因此这三个 YouTube 主机只有在 YouTubeX 排在 AI 之前且启用时才会走 YouTube与X；YouTubeX 未生效时，它们仍会被 AI 的 Google 后缀命中。
- 不收录 `gvt1.com`。Google 文档把它用于 Play 商店下载和 Chrome 更新（例如 `edgedl.me.gvt1.com`），不是 YouTube 专用。
- `ggpht.com` 覆盖 YouTube 头像和缩略图（如 `yt3.ggpht.com`），只写入 YouTubeX，不写入 Loon 或 Mihomo 的 AI。该后缀也会匹配 Play / Chrome 网上应用店使用的 `lh*.ggpht.com`。
- `yt3.googleusercontent.com` 仍会被 AI 的 `googleusercontent.com` 后缀命中。这次没有为它单列精确规则。不要把整个 `googleusercontent.com` 挪进 YouTubeX，否则会带上 Photos、Play 等其它用户内容。
