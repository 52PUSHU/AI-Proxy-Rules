# AI-Proxy-Rules

统一维护 Loon 和 Mihomo 的分流规则。只包含公开服务域名和通用规则，不包含节点、订阅链接或个人站点。

部分规则改编自 [blackmatrix7/ios_rule_script](https://github.com/blackmatrix7/ios_rule_script)（GPL-2.0）。出处、修改点和许可证见 `NOTICE`。下面的订阅地址都指向本仓库，不再引用 blackmatrix7 的 Global 或 Netflix。

## 加载顺序

Google 和 Google AI 共用 `GoogleAI` 订阅。请将其放在 `YouTubeX` 之后、`AI` 之前。原来只订阅 `AI` 的用户需要添加 `GoogleAI`，并指定已有策略或创建同名策略组。

从上到下匹配。`AdvertisingLite` 保持第一：它已经拒绝 `collector-cdn.github.com`，而 `GitHub` 含有 `DOMAIN-SUFFIX,github.com`。`YouTubeX` 必须在 `AI` 之前且保持启用。要把 GitHub 分到单独策略，把 `GitHub` 放在 `AI` 之前。`github.com`、`githubusercontent.com`、`githubassets.com` 和 `githubcopilot.com` 仍留在 AI 里；不订阅 GitHub 时，前三个后缀继续由 AI 接管，`githubcopilot.com` 只在 AI 中。`AppleProxy`（含 Apple AI）必须在 `Apple` 之前；原 `AppleAI` 仅兼容旧订阅。`Telegram` 放在 `CNFallback` 之前，让 IP 规则先于 `GEOIP,CN`。`CNFallback` 放在最后，再交给最终代理策略（替代 Global）。

远程规则文件不写策略名，策略由订阅者在引入时指定。下表和示例里的名字是建议。`代理选择` 换成自己已有的策略组即可。

| 顺序 | 规则集 | 策略 | 说明 |
|---|---|---|---|
| 1 | `AdvertisingLite` | `REJECT` | 去广告。保留 URL-REGEX；本仓库不发布 MITM 插件。含 `collector-cdn.github.com`，保持在 GitHub 之前 |
| 2 | `YouTubeX` | `YouTube与X` | YouTube、X/Twitter，以及精确的 YouTube Google 主机 |
| 3 | `GitHub` | `代理选择` | GitHub 相关域名。不含 `githubcopilot.com`。放在 AI 之前 |
| 4 | `Telegram` | `代理选择` | Telegram 域名，以及 `IP-CIDR`、`IP-CIDR6`、`IP-ASN`。放在 CNFallback 之前 |
| 5 | `GoogleAI` | `GoogleAI` | 通用 Google 服务及 Gemini、AI Studio、NotebookLM、Antigravity、DeepMind 等专用域名 |
| 6 | `AI` | `AI工具` | 其他 AI 服务。已包含原先的 Copilot 域名，以及 `github.com`、`githubusercontent.com`、`githubassets.com`、`githubcopilot.com` |
| 7 | `AppleProxy` | `AppleAI` 或现有共用策略组 | 合并 Apple PCC、云端 AI 与 News、TV、TestFlight、Developer；不含普通 App Store |
| 8 | `Apple` | `DIRECT` | 普通 Siri、APNs、App Store、iCloud、系统更新及其余 Apple 服务 |
| 9 | `TikTok` | `PROXY` | TikTok |
| 10 | `ChinaMaxNoIP` | `DIRECT` | 国内域名全集，不含 IP-CIDR |
| 11 | `CNFallback` | `DIRECT` | `DOMAIN-SUFFIX,cn` 与 `GEOIP,CN,no-resolve` |

`Microsoft365` 仍单独生成，供需要办公直连时选用，不在默认顺序里。不订阅 `GitHub` 时，`ghcr.io`、`github.io` 等只写在 GitHub 规则集里的域名会继续向下匹配。

### Apple 两类规则（AppleFlow 参考）
- AppleProxy → Apple：Apple AI 与其他指定代理服务共用一个策略，AppleProxy 已包括原 AppleAI 全部规则。策略组沿用原本共用的节点/组（示例名称 AppleAI），不需要增加新组。先刷新 AppleProxy 并确认使用原共用组，再禁用旧 AppleAI 订阅，避免出现直连空档。
- 普通 Siri（guzzoni、siri、smoot、dejavu、sequoia）、推送、身份、App Store、普通 iCloud、证书验证与更新由 Apple 直连。AppleProxy 包含 PCC、资格校验、云端 Siri AI 及 News、TV、TestFlight、开发者服务；不要复制 AppleFlow 的 ChatGPT / Gemini / Claude 规则到该组。
- 原 AppleAI 文件保留原有内容作为兼容过渡，避免旧订阅 404；新配置无需同时启用它。若刻意希望 Apple AI 与其他 Apple 服务分流到不同节点，可将旧 AppleAI 置于 AppleProxy 前面。
- 远程规则不修改 DNS、QUIC/UDP、MITM 或模块设置。若使用 Fake-IP，应检查 Siri 相关主机的真实 IP 配置；不要为 Apple 智能开启 HTTPS 解密。不要全局更改 UDP 策略。此规则不会解锁设备资格或保证任何受地区、账户、硬件限制的 Apple 智能功能。
- AppleFlow v1.0.5 的 Apple-PCC / Siri-Direct / Apple-APNs-Direct 是参考来源，MIT 许可证见 NOTICE。APNs 专用 IP 范围已由原 Apple 的更大 CIDR 覆盖。移除泛用 akadns.net，避免误匹配第三方。

## Loon

在 `[Remote Rule]` 中按上表引入。远程规则之后设置 `FINAL,PROXY`（或你的代理策略）。`policy=` 由订阅者决定。示例里的 GitHub 和 Telegram 使用 `代理选择`。

```ini
https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Loon/AdvertisingLite.list, policy=REJECT, tag=AdvertisingLite, enabled=true
https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Loon/YouTubeX.list, policy=YouTube与X, tag=YouTubeX, enabled=true
https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Loon/GitHub.list, policy=代理选择, tag=GitHub, enabled=true
https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Loon/Telegram.list, policy=代理选择, tag=Telegram, enabled=true
https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Loon/GoogleAI.list, policy=GoogleAI, tag=GoogleAI, enabled=true
https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Loon/AI.list, policy=AI工具, tag=AI, enabled=true
https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Loon/AppleProxy.list, policy=AppleAI, tag=AppleProxy, enabled=true
https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Loon/Apple.list, policy=DIRECT, tag=Apple, enabled=true
https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Loon/TikTok.list, policy=PROXY, tag=TikTok, enabled=true
https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Loon/ChinaMaxNoIP.list, policy=DIRECT, tag=ChinaMaxNoIP, enabled=true
https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Loon/CNFallback.list, policy=DIRECT, tag=CNFallback, enabled=true
```

`AdvertisingLite` 中主机名等普通去广告规则无需 MITM；HTTPS 的 URL-REGEX 匹配通常需要解密，本仓库不发布 MITM 插件，也不建议为少量 URL 规则专门启用 HTTPS 解密。

## Mihomo

将以下配置合并到现有配置，不要删除节点和代理组。`AdvertisingLite` 写在 `GitHub` 之前，`GitHub` 写在 `AI` 之前，`Telegram` 写在 `CNFallback` 之前。`REJECT` 和 `DIRECT` 是内置策略；`PROXY`、`YouTube与X`、`GoogleAI`、`AI工具`、`AppleAI`、`代理选择` 需要在 `proxy-groups` 中存在。策略名由订阅者决定，顺序不要变。

Mihomo 古典规则集不支持 `USER-AGENT` 和 `URL-REGEX`，所以对应文件里没有这两类规则。域名和 IP 规则与 Loon 一致。

```yaml
rule-providers:
  AdvertisingLite:
    type: http
    behavior: classical
    format: yaml
    url: https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Mihomo/AdvertisingLite.yaml
    path: ./ruleset/advertisinglite.yaml
    interval: 86400
  YouTubeX:
    type: http
    behavior: classical
    format: yaml
    url: https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Mihomo/YouTubeX.yaml
    path: ./ruleset/youtubex.yaml
    interval: 86400
  GitHub:
    type: http
    behavior: classical
    format: yaml
    url: https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Mihomo/GitHub.yaml
    path: ./ruleset/github.yaml
    interval: 86400
  Telegram:
    type: http
    behavior: classical
    format: yaml
    url: https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Mihomo/Telegram.yaml
    path: ./ruleset/telegram.yaml
    interval: 86400
  GoogleAI:
    type: http
    behavior: classical
    format: yaml
    url: https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Mihomo/GoogleAI.yaml
    path: ./ruleset/googleai.yaml
    interval: 86400
  AI:
    type: http
    behavior: classical
    format: yaml
    url: https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Mihomo/AI.yaml
    path: ./ruleset/ai.yaml
    interval: 86400
  AppleProxy:
    type: http
    behavior: classical
    format: yaml
    url: https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Mihomo/AppleProxy.yaml
    path: ./ruleset/appleproxy.yaml
    interval: 86400
  Apple:
    type: http
    behavior: classical
    format: yaml
    url: https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Mihomo/Apple.yaml
    path: ./ruleset/apple.yaml
    interval: 86400
  TikTok:
    type: http
    behavior: classical
    format: yaml
    url: https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Mihomo/TikTok.yaml
    path: ./ruleset/tiktok.yaml
    interval: 86400
  ChinaMaxNoIP:
    type: http
    behavior: classical
    format: yaml
    url: https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Mihomo/ChinaMaxNoIP.yaml
    path: ./ruleset/chinamaxnoip.yaml
    interval: 86400
  CNFallback:
    type: http
    behavior: classical
    format: yaml
    url: https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Mihomo/CNFallback.yaml
    path: ./ruleset/cnfallback.yaml
    interval: 86400
rules:
  - RULE-SET,AdvertisingLite,REJECT
  - RULE-SET,YouTubeX,YouTube与X
  - RULE-SET,GitHub,代理选择
  - RULE-SET,Telegram,代理选择
  - RULE-SET,GoogleAI,GoogleAI
  - RULE-SET,AI,AI工具
  - RULE-SET,AppleProxy,AppleAI
  - RULE-SET,Apple,DIRECT
  - RULE-SET,TikTok,PROXY
  - RULE-SET,ChinaMaxNoIP,DIRECT
  - RULE-SET,CNFallback,DIRECT
  - MATCH,PROXY
```

## 维护说明

- 公开仓库才可直接匿名下载上述 Raw URL。
- 小规则集在 `source/domains.json`。上游快照在 `source/upstream/`，由 `python3 scripts/sync_upstream.py` 从 blackmatrix7 的 Loon 列表和 `*_Domain.list` 合并生成。
- 修改域名或快照后运行 `python3 scripts/generate.py`，再运行 `python3 -m unittest discover -s tests -v`。
- 参考语法：https://wiki.metacubex.one/config/rule-providers/ 和 https://nsloon.app/
- 生成 Loon `AI.list` 和 Mihomo `AI.yaml` 时都会去掉与 YouTubeX 完全相同的规则。`youtube.com`、`x.com`、`ggpht.com` 等只存在于 YouTubeX。
- `x.ai`、`xai.com`、`grok.com`、`grokipedia.com` 只属于 AI，不要放进 YouTubeX。
- `youtubei.googleapis.com`、`youtube.googleapis.com`、`youtubeembeddedplayer.googleapis.com`、`wide-youtube.l.google.com`、`youtube-ui.l.google.com` 使用精确 `DOMAIN`，避免把其它 Google API 卷进 YouTubeX。`google.com` 与 `googleapis.com` 后缀归入 GoogleAI。YouTubeX 未生效时，上述 `l.google.com` / `googleapis.com` 主机仍会被 GoogleAI 的 Google 后缀命中。
- 不收录 `gvt1.com` 和 `gvt2.com`。它们同时用于 Play 商店下载和 Chrome 更新。
- `ggpht.com` 只写入 YouTubeX。该后缀也会匹配 Play / Chrome 网上应用店使用的 `lh*.ggpht.com`。
- `yt3.googleusercontent.com` 仍会被 GoogleAI 的 `googleusercontent.com` 后缀命中。不要把整个 `googleusercontent.com` 挪进 YouTubeX。
- `ChinaMaxNoIP` 可能已经包含 `DOMAIN-SUFFIX,cn`。`CNFallback` 仍保留这一条和 `GEOIP,CN,no-resolve`，并放在最后。
- `GitHub` 在 `AdvertisingLite` 之后、`AI` 之前。AI 继续保留 `github.com`、`githubusercontent.com`、`githubassets.com`、`githubcopilot.com`。发布的 GitHub 规则集去掉 `githubcopilot.com` 和 `DOMAIN-KEYWORD,github`，也去掉 `npmjs.com`、`npmjs.org`、`npm.community` 和 `github-avatars.oss-cn-hongkong.aliyuncs.com`。`collector-cdn.github.com` 只在 AdvertisingLite。
- `Telegram` 含域名以及带 `no-resolve` 的 `IP-CIDR`、`IP-CIDR6`、`IP-ASN`，放在 `CNFallback` 之前。
