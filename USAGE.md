# AI-Proxy-Rules

统一维护 Loon 和 Mihomo 的候选域名规则。仅包含公开服务域名，不包含节点或凭据。规则并非厂商完整端点清单，尚未经过客户端实测。

## Loon
在现有配置中创建 AI-PROXY 策略组，并将以下条目合并到 [Remote Rule]，放在其他宽泛规则之前。确保 [Rule] 最终规则为 FINAL,DIRECT。

```ini
https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Loon/Microsoft365.list, policy=DIRECT, tag=Microsoft365, enabled=true
https://raw.githubusercontent.com/52PUSHU/AI-Proxy-Rules/main/Loon/AI.list, policy=AI-PROXY, tag=AI, enabled=true
```

## Mihomo
将以下配置合并到现有配置，不要删除节点及代理组。替换旧 rules（如确实希望其他流量全部直连）。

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

Copilot 单独提供可选规则集。若经公司授权需要独立策略，应放在 Microsoft365 之前；默认不启用。m365.cloud.microsoft 等域名也可能承载其他办公功能。地区限制不保证通过网络配置解决。

Google、GitHub、X、YouTube 采用较宽域名范围，不限 AI。若需严格 AI-only，请缩小源列表。

公开仓库才可直接匿名下载上述 URL。修改 source/domains.json 后执行 python3 scripts/generate.py 并提交生成文件。FlClash 脚本需要将 rule-providers 与 rules 写入最终配置，单独添加 YAML 不一定适用于脚本模式。

参考语法：https://wiki.metacubex.one/config/rule-providers/ 和 https://nsloon.app/
