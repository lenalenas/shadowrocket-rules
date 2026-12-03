# Shadowrocket rules

Use one saved proxy node with two routing profiles. Choose the mainland China or Hong Kong module manually when you change regions. Both protect OpenAI, Claude, and their listed sign-in and verification hosts.

## Routing order

**Proxy** sends a connection through your selected node. **Direct** uses your current Wi-Fi or cellular connection. Shadowrocket applies the first matching rule to each destination. Signing in and playing a video in the same app can take different routes.

| Destination | Mainland China | Hong Kong | Rule sources |
| --- | --- | --- | --- |
| OpenAI and Claude, including API hosts and OpenAI Voice | Proxy | Proxy | [Local entries](rules/policy.json); v2fly’s [OpenAI](https://github.com/v2fly/domain-list-community/blob/f3813aaebe12433cbbe0489cdc0fdec72e677aa7/data/openai) and [Anthropic](https://github.com/v2fly/domain-list-community/blob/f3813aaebe12433cbbe0489cdc0fdec72e677aa7/data/anthropic) lists; [ma-wenqian’s Claude list](https://github.com/ma-wenqian/ai-proxy-rules/blob/b8054cd055813f9a1b04f5113eef3f0ca13022f2/rules/claude.list); [OpenAI Voice IP ranges](https://openai.com/chatgpt-voice.json). |
| Known sign-in, verification, and payment hosts, including Google Accounts, Apple sign-in, Persona, and Stripe | Proxy | Proxy | [Local sign-in, verification, and payment exceptions](rules/policy.json). |
| Other listed AI services, including Gemini and Perplexity | Proxy | Direct | [Local entries](rules/policy.json) and selected domains from [v2fly’s international AI list](https://github.com/v2fly/domain-list-community/blob/f3813aaebe12433cbbe0489cdc0fdec72e677aa7/data/category-ai-%21cn). |
| Listed Apple services | Direct | Direct | [Local Apple domain rules](rules/policy.json). Sign-in exceptions take priority. |
| Zoom Meetings | Direct | Direct | Zoom’s [IPv4](https://assets.zoom.us/docs/ipranges/ZoomMeetings.txt) and [IPv6](https://assets.zoom.us/docs/ipranges/ZoomMeetings-IPv6.txt) ranges and [proxyBug’s domain list](https://github.com/proxyBug/zoom-rules/blob/21bc9ee44303d61913becdd70689650fa2ad5cca/ZoomDomains.list). Range cross-check: [proxyBug’s Meetings list](https://github.com/proxyBug/zoom-rules/blob/21bc9ee44303d61913becdd70689650fa2ad5cca/rule/Shadowrocket/ZoomMeetings.list). |
| Mainland services such as Taobao and Tencent Meeting | Direct | Direct | [Local entries](rules/policy.json), [ACL4SSR’s ChinaDomain](https://github.com/ACL4SSR/ACL4SSR/blob/079be51298965266e62a319d2f5770622314fc10/Clash/ChinaDomain.list), [DuskWander87’s ChinaDirect](https://github.com/DuskWander87/shadowrocket-config/blob/271b9fe31248e64d7a73fb5c99f91ef739f74b4c/rules/ChinaDirect.list), selected v2fly lists such as [Alibaba](https://github.com/v2fly/domain-list-community/blob/f3813aaebe12433cbbe0489cdc0fdec72e677aa7/data/alibaba), and [Tencent Meeting’s firewall feed](https://cdn.meeting.tencent.com/upload/firewall/domain_ip.json). |
| Listed Hong Kong services such as gov.hk | Direct | Direct | [Local entries](rules/policy.json) and selected v2fly domains from [TVB](https://raw.githubusercontent.com/v2fly/domain-list-community/f3813aaebe12433cbbe0489cdc0fdec72e677aa7/data/tvb), [VIU](https://raw.githubusercontent.com/v2fly/domain-list-community/f3813aaebe12433cbbe0489cdc0fdec72e677aa7/data/viu), [HKBN](https://raw.githubusercontent.com/v2fly/domain-list-community/f3813aaebe12433cbbe0489cdc0fdec72e677aa7/data/hkbn). |
| Additional services selected for Hong Kong, including WhatsApp, LINE, and YouTube media hosts | Proxy | Direct | [Local entries](rules/policy.json) and selected v2fly lists, including [WhatsApp](https://github.com/v2fly/domain-list-community/blob/f3813aaebe12433cbbe0489cdc0fdec72e677aa7/data/whatsapp), [LINE](https://github.com/v2fly/domain-list-community/blob/f3813aaebe12433cbbe0489cdc0fdec72e677aa7/data/line), [YouTube](https://github.com/v2fly/domain-list-community/blob/f3813aaebe12433cbbe0489cdc0fdec72e677aa7/data/youtube). |
| Any destination that matches no rule | Proxy | Proxy | Default rule in [base.conf](rules/base.conf). |

The [regional modules](rules/build.py) assign the routes shown above. [Source files, revisions, and licenses](#third-party-sources) are listed below.

The profiles match domains and IP ranges. For example, in Hong Kong, Google sign-in still uses the proxy even when the Gemini product host connects directly. See the [domain policy](rules/policy.json), [tested examples](rules/fixtures.tsv), and [DNS settings](rules/base.conf).

<a id="first-publication"></a>

## Use in Shadowrocket

**Preview, December 3, 2026.** The first stable release is pending device testing. Keep your working configuration and use a saved proxy node. Copy the three links from the same preview into Shadowrocket.

| File | Where to add it | When to enable it |
| --- | --- | --- |
| [base.conf](https://raw.githubusercontent.com/lenalenas/shadowrocket-rules/release/r/772b36529949ac32c3f6d65af525b89754792f2ac6374150dd0ce7764d1129c6/base.conf) | Config | Select **Use Config** in both regions. |
| [default.module](https://raw.githubusercontent.com/lenalenas/shadowrocket-rules/release/r/772b36529949ac32c3f6d65af525b89754792f2ac6374150dd0ce7764d1129c6/default.module) | Modules | Mainland China only. |
| [hk.module](https://raw.githubusercontent.com/lenalenas/shadowrocket-rules/release/r/772b36529949ac32c3f6d65af525b89754792f2ac6374150dd0ce7764d1129c6/hk.module) | Modules | Hong Kong only. |

Set **Global Routing** to **Config**. Disable your previous routing module, enable one regional module, and compile the configuration. Check that all referenced lists downloaded. Open a fresh connection and compare its log entry with the table above. If a check fails, switch back to the configuration you saved. Download availability on mainland networks still needs local testing. [Preview details](https://github.com/lenalenas/shadowrocket-rules/issues/3)

<a id="daily-updates"></a>

The preview links above stay on the version you test. Once the first stable version is published, use the three subscription URLs under `release/v1/` for ongoing updates. Each module references the lists built for its own version. [Release files](https://github.com/lenalenas/shadowrocket-rules/tree/release)

## Third-party sources

The build combines community rule lists and vendor network data with the [local routing policy](rules/policy.json) and [base configuration](rules/base.conf). The table describes the bundled seed. Each community link identifies the revision used. Online builds resolve fresh revisions. The [snapshot](rules/seed/sources.json) records each input URL and SHA-256 digest, including the individual v2fly files. The [collector](rules/sources.py) parses the inputs and the [generator](rules/build.py) selects the rules and assigns their order and routing actions.

| Source | How the build uses it | Attribution and terms |
| --- | --- | --- |
| [ACL4SSR, ChinaDomain.list](https://github.com/ACL4SSR/ACL4SSR/blob/079be51298965266e62a319d2f5770622314fc10/Clash/ChinaDomain.list) | Filters and combines mainland rules in `mainland.list`. | [CC BY-SA 4.0](https://github.com/ACL4SSR/ACL4SSR/blob/079be51298965266e62a319d2f5770622314fc10/LICENCE). The generated list identifies the modifications and carries the same license. |
| [DuskWander87, ChinaDirect.list](https://github.com/DuskWander87/shadowrocket-config/blob/271b9fe31248e64d7a73fb5c99f91ef739f74b4c/rules/ChinaDirect.list) | Filters and merges mainland entries into `mainland.list`. | [MIT](https://github.com/DuskWander87/shadowrocket-config/blob/271b9fe31248e64d7a73fb5c99f91ef739f74b4c/LICENSE). The list includes the notice. |
| [v2fly, domain-list-community](https://github.com/v2fly/domain-list-community/tree/f3813aaebe12433cbbe0489cdc0fdec72e677aa7/data) | Follows service-list includes, selects approved domain names and keeps their matcher types in the mainland, HK services, HK personal, media and international AI lists. Both modules also embed the OpenAI and Anthropic lists as priority PROXY rules, alongside the login and verification hosts in [policy.json](rules/policy.json). | [MIT](https://github.com/v2fly/domain-list-community/blob/f3813aaebe12433cbbe0489cdc0fdec72e677aa7/LICENSE). Each affected list and module includes the notice. |
| [ma-wenqian, claude.list](https://github.com/ma-wenqian/ai-proxy-rules/blob/b8054cd055813f9a1b04f5113eef3f0ca13022f2/rules/claude.list) | Inserts community-maintained Claude rules directly into both modules with the PROXY action. | [MIT](https://github.com/ma-wenqian/ai-proxy-rules/blob/b8054cd055813f9a1b04f5113eef3f0ca13022f2/LICENSE). Both modules include the notice. |
| [proxyBug, zoom-rules](https://github.com/proxyBug/zoom-rules/tree/21bc9ee44303d61913becdd70689650fa2ad5cca) | Takes domain suffixes from `ZoomDomains.list` for `zoom.list`. Uses `rule/Shadowrocket/ZoomMeetings.list` to cross-check Zoom's IP feeds. A mismatch stops the build. | The upstream [NOTICE](https://github.com/proxyBug/zoom-rules/blob/21bc9ee44303d61913becdd70689650fa2ad5cca/NOTICE.md) attributes the network data to Zoom and limits its MIT grant to original code and documentation. |
| [Zoom Meetings IPv4](https://assets.zoom.us/docs/ipranges/ZoomMeetings.txt) and [IPv6](https://assets.zoom.us/docs/ipranges/ZoomMeetings-IPv6.txt) | Supply the CIDRs in `zoom.list`. | Vendor feeds. |
| [Tencent Meeting firewall data](https://cdn.meeting.tencent.com/upload/firewall/domain_ip.json) | Selects exact hostnames on designated Tencent Meeting tenants for `mainland.list`. | Vendor feed. |
| [OpenAI ChatGPT Voice](https://openai.com/chatgpt-voice.json) | Adds the published Voice networks to the protected PROXY rules in both modules. | Vendor feed. |

The vendor feeds have no license text in the bundled snapshot. The [GitHub Actions workflow](.github/workflows/rules.yml) uses [actions/checkout](https://github.com/actions/checkout/tree/v4) to fetch this repository. The Python scripts run with the standard library.

This repository specifies no separate license for its original scripts or routing policy.
