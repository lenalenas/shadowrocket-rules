# Shadowrocket rules

Keep your saved proxy node and use the base configuration on its own in mainland China. In Hong Kong, turn on the Hong Kong module. Both modes send OpenAI, Claude, and their listed sign-in and verification hosts through the proxy.

## Routing order

**Proxy** uses your selected node. **Direct** uses your current network. Rules match the destination host or IP, so in Hong Kong you can reach Gemini directly while its Google sign-in still goes through the proxy.

| Destination | Mainland China | Hong Kong | Rule sources |
| --- | --- | --- | --- |
| OpenAI and Claude, including OpenAI Voice | Proxy | Proxy | v2fly [OpenAI](https://github.com/v2fly/domain-list-community/blob/f3813aaebe12433cbbe0489cdc0fdec72e677aa7/data/openai), [Anthropic](https://github.com/v2fly/domain-list-community/blob/f3813aaebe12433cbbe0489cdc0fdec72e677aa7/data/anthropic), [ma-wenqian’s Claude list](https://github.com/ma-wenqian/ai-proxy-rules/blob/b8054cd055813f9a1b04f5113eef3f0ca13022f2/rules/claude.list), [OpenAI Voice IP ranges](https://openai.com/chatgpt-voice.json) |
| Google and Apple sign-in, Persona, Stripe, and other listed verification or payment hosts | Proxy | Proxy | Custom |
| Other listed AI services, including Gemini and Perplexity | Proxy | Direct | [v2fly’s international AI list](https://github.com/v2fly/domain-list-community/blob/f3813aaebe12433cbbe0489cdc0fdec72e677aa7/data/category-ai-%21cn) |
| Other listed Apple services | Direct | Direct | Custom |
| Zoom Meetings | Direct | Direct | Zoom [IPv4](https://assets.zoom.us/docs/ipranges/ZoomMeetings.txt), [IPv6](https://assets.zoom.us/docs/ipranges/ZoomMeetings-IPv6.txt), [proxyBug’s domain list](https://github.com/proxyBug/zoom-rules/blob/21bc9ee44303d61913becdd70689650fa2ad5cca/ZoomDomains.list) |
| Mainland services, including Taobao and Tencent Meeting | Direct | Direct | [ACL4SSR’s ChinaDomain](https://github.com/ACL4SSR/ACL4SSR/blob/079be51298965266e62a319d2f5770622314fc10/Clash/ChinaDomain.list), [DuskWander87’s ChinaDirect](https://github.com/DuskWander87/shadowrocket-config/blob/271b9fe31248e64d7a73fb5c99f91ef739f74b4c/rules/ChinaDirect.list), v2fly [Alibaba](https://github.com/v2fly/domain-list-community/blob/f3813aaebe12433cbbe0489cdc0fdec72e677aa7/data/alibaba), [Tencent Meeting’s firewall feed](https://cdn.meeting.tencent.com/upload/firewall/domain_ip.json) |
| Listed Hong Kong services, including gov.hk | Direct | Direct | v2fly [TVB](https://raw.githubusercontent.com/v2fly/domain-list-community/f3813aaebe12433cbbe0489cdc0fdec72e677aa7/data/tvb), [VIU](https://raw.githubusercontent.com/v2fly/domain-list-community/f3813aaebe12433cbbe0489cdc0fdec72e677aa7/data/viu), [HKBN](https://raw.githubusercontent.com/v2fly/domain-list-community/f3813aaebe12433cbbe0489cdc0fdec72e677aa7/data/hkbn) |
| Selected messaging and media hosts, including WhatsApp, LINE, and YouTube video | Proxy | Direct | v2fly [WhatsApp](https://github.com/v2fly/domain-list-community/blob/f3813aaebe12433cbbe0489cdc0fdec72e677aa7/data/whatsapp), [LINE](https://github.com/v2fly/domain-list-community/blob/f3813aaebe12433cbbe0489cdc0fdec72e677aa7/data/line), [YouTube](https://github.com/v2fly/domain-list-community/blob/f3813aaebe12433cbbe0489cdc0fdec72e677aa7/data/youtube) |
| All other destinations | Proxy | Proxy | Default rule |

The last column credits external lists used alongside custom rules. “Custom” means the rules are maintained here.

## Use in Shadowrocket

Copy these subscription URLs into Shadowrocket. They stay the same when the rules update.

| File | Where to add it | When to enable it |
| --- | --- | --- |
| [base.conf](https://raw.githubusercontent.com/lenalenas/shadowrocket-rules/release/v1/base.conf) | Config | Select **Use Config** in both regions. |
| [hk.module](https://raw.githubusercontent.com/lenalenas/shadowrocket-rules/release/v1/hk.module) | Modules | Enable in Hong Kong. Turn off when you leave. |

Set **Global Routing** to **Config** and compile after switching modes. Check that all lists downloaded and confirm the route of a fresh connection in the log.

Already subscribed? Refresh the base and Hong Kong files at their existing URLs. Check that the base file says to leave routing modules off in mainland China and that both files show the same release ID. Select the refreshed base and compile. Disable the old default module before enabling Hong Kong. If you restore the original single-module release, enable its default module in mainland China or its Hong Kong module in Hong Kong.

## Credits and licenses

The mainland list filters and combines ACL4SSR entries with other rules and carries [CC BY-SA 4.0](https://github.com/ACL4SSR/ACL4SSR/blob/079be51298965266e62a319d2f5770622314fc10/LICENCE). The generated files retain the MIT notices from [DuskWander87](https://github.com/DuskWander87/shadowrocket-config/blob/271b9fe31248e64d7a73fb5c99f91ef739f74b4c/LICENSE), [v2fly](https://github.com/v2fly/domain-list-community/blob/f3813aaebe12433cbbe0489cdc0fdec72e677aa7/LICENSE), [ma-wenqian](https://github.com/ma-wenqian/ai-proxy-rules/blob/b8054cd055813f9a1b04f5113eef3f0ca13022f2/LICENSE). Zoom’s IP ranges are checked against [proxyBug’s Meetings list](https://github.com/proxyBug/zoom-rules/blob/21bc9ee44303d61913becdd70689650fa2ad5cca/rule/Shadowrocket/ZoomMeetings.list). The [upstream notice](https://github.com/proxyBug/zoom-rules/blob/21bc9ee44303d61913becdd70689650fa2ad5cca/NOTICE.md) attributes the network data to Zoom.

The official OpenAI, Tencent, and Zoom feeds have no license text in the bundled snapshot. No separate license is specified for the original scripts or routing policy.
