# Shadowrocket rules

Use one saved proxy node with two routing profiles. Choose the mainland China or Hong Kong module manually when you change regions. Both protect OpenAI, Claude, and their listed sign-in and verification hosts.

## Routing order

**Proxy** sends a connection through your selected node. **Direct** uses your current Wi-Fi or cellular connection. Shadowrocket applies the first matching rule to each destination. Signing in and playing a video in the same app can take different routes.

| Destination | Mainland China | Hong Kong | Who maintains the list? |
| --- | --- | --- | --- |
| OpenAI and Claude, including API hosts and OpenAI Voice | Proxy | Proxy | Project entries plus v2fly’s OpenAI and Anthropic lists, ma-wenqian’s Claude list, and OpenAI’s Voice IP feed. |
| Known sign-in, verification, and payment hosts, including Google Accounts, Apple sign-in, Persona, and Stripe | Proxy | Proxy | The project maintains these exceptions in [policy.json](rules/policy.json). |
| Other listed AI services, including Gemini and Perplexity | Proxy | Direct | The project selects domains from v2fly’s international AI list and adds local entries. |
| Listed Apple services | Direct | Direct | The project maintains the Apple domain list. The sign-in exceptions above take priority. |
| Zoom Meetings | Direct | Direct | Zoom supplies the IP ranges. proxyBug supplies the domain list and a separate copy of the ranges used for cross-checking. |
| Mainland services such as Taobao and Tencent Meeting | Direct | Direct | The project filters and merges ACL4SSR and DuskWander87 lists, then adds selected v2fly domains, Tencent Meeting hosts from Tencent’s feed, and local entries. |
| Listed Hong Kong services such as gov.hk | Direct | Direct | The project maintains local entries and selects additional v2fly domains. |
| Additional services selected for Hong Kong, including WhatsApp, LINE, and YouTube media hosts | Proxy | Direct | Project-maintained entries and selected domains from v2fly’s messaging, media, and other service lists. |
| Any destination that matches no rule | Proxy | Proxy | The project sets the fallback in [base.conf](rules/base.conf). |

The project sets the route in both regions for every row. [Source files, revisions, and licenses](#third-party-sources) are listed below.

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

The build combines community rule lists and vendor network data with this project's [routing policy](rules/policy.json) and [base configuration](rules/base.conf). The table describes the bundled seed. Each community link identifies the revision used. Online builds resolve fresh revisions. The [snapshot](rules/seed/sources.json) records each input URL and SHA-256 digest, including the individual v2fly files. The [collector](rules/sources.py) parses the inputs and the [generator](rules/build.py) selects the rules and assigns their order and routing actions.

| Source | How the build uses it | Attribution and terms |
| --- | --- | --- |
| [ACL4SSR, ChinaDomain.list](https://github.com/ACL4SSR/ACL4SSR/blob/079be51298965266e62a319d2f5770622314fc10/Clash/ChinaDomain.list) | Filters and combines mainland rules in `mainland.list`. | [CC BY-SA 4.0](https://github.com/ACL4SSR/ACL4SSR/blob/079be51298965266e62a319d2f5770622314fc10/LICENCE). The generated list identifies the modifications and carries the same license. |
| [DuskWander87, ChinaDirect.list](https://github.com/DuskWander87/shadowrocket-config/blob/271b9fe31248e64d7a73fb5c99f91ef739f74b4c/rules/ChinaDirect.list) | Filters and merges mainland entries into `mainland.list`. | [MIT](https://github.com/DuskWander87/shadowrocket-config/blob/271b9fe31248e64d7a73fb5c99f91ef739f74b4c/LICENSE). The list includes the notice. |
| [v2fly, domain-list-community](https://github.com/v2fly/domain-list-community/tree/f3813aaebe12433cbbe0489cdc0fdec72e677aa7/data) | Follows service-list includes, selects approved domain names and keeps their matcher types in the mainland, HK services, HK personal, media and international AI lists. Both modules also embed the OpenAI and Anthropic lists as priority PROXY rules, alongside the login and verification hosts in the project policy. | [MIT](https://github.com/v2fly/domain-list-community/blob/f3813aaebe12433cbbe0489cdc0fdec72e677aa7/LICENSE). Each affected list and module includes the notice. |
| [ma-wenqian, claude.list](https://github.com/ma-wenqian/ai-proxy-rules/blob/b8054cd055813f9a1b04f5113eef3f0ca13022f2/rules/claude.list) | Inserts community-maintained Claude rules directly into both modules with the PROXY action. | [MIT](https://github.com/ma-wenqian/ai-proxy-rules/blob/b8054cd055813f9a1b04f5113eef3f0ca13022f2/LICENSE). Both modules include the notice. |
| [proxyBug, zoom-rules](https://github.com/proxyBug/zoom-rules/tree/21bc9ee44303d61913becdd70689650fa2ad5cca) | Takes domain suffixes from `ZoomDomains.list` for `zoom.list`. Uses `rule/Shadowrocket/ZoomMeetings.list` to cross-check Zoom's IP feeds. A mismatch stops the build. | The upstream [NOTICE](https://github.com/proxyBug/zoom-rules/blob/21bc9ee44303d61913becdd70689650fa2ad5cca/NOTICE.md) attributes the network data to Zoom and limits its MIT grant to original code and documentation. |
| [Zoom Meetings IPv4](https://assets.zoom.us/docs/ipranges/ZoomMeetings.txt) and [IPv6](https://assets.zoom.us/docs/ipranges/ZoomMeetings-IPv6.txt) | Supply the CIDRs in `zoom.list`. | Vendor feeds. |
| [Tencent Meeting firewall data](https://cdn.meeting.tencent.com/upload/firewall/domain_ip.json) | Selects exact hostnames on designated Tencent Meeting tenants for `mainland.list`. | Vendor feed. |
| [OpenAI ChatGPT Voice](https://openai.com/chatgpt-voice.json) | Adds the published Voice networks to the protected PROXY rules in both modules. | Vendor feed. |

The vendor feeds have no license text in the bundled snapshot. The [GitHub Actions workflow](.github/workflows/rules.yml) uses [actions/checkout](https://github.com/actions/checkout/tree/v4) to fetch this repository. The Python scripts run with the standard library.

### Lists replaced in the current build

Two subscriptions carried over: ma-wenqian’s Claude list and proxyBug’s Zoom domains. Both appear in the current source table above. Four other subscriptions changed:

| Previously subscribed list | What supplies those rules today |
| --- | --- |
| DDcat2025’s [OpenAI Precise](https://github.com/DDcat2025/openai-shadowrocket-rules/blob/main/rule/Shadowrocket/OpenAI/OpenAI_Precise.list) | Project-maintained hosts and v2fly’s OpenAI domain list |
| DDcat2025’s [OpenAI Voice](https://github.com/DDcat2025/openai-shadowrocket-rules/blob/main/rule/Shadowrocket/OpenAI/OpenAI_Voice.list) | OpenAI’s own Voice IP feed |
| blackmatrix7’s [Tencent](https://github.com/blackmatrix7/ios_rule_script/blob/master/rule/Shadowrocket/Tencent/Tencent_Domain.list) and [Alibaba](https://github.com/blackmatrix7/ios_rule_script/blob/master/rule/Shadowrocket/Alibaba/Alibaba_Domain.list) | The combined mainland list draws on ACL4SSR, DuskWander87, selected v2fly records, and local entries. Dedicated Tencent Meeting hosts also come from Tencent’s feed. |

### Profiles consulted during design

Johnshall’s [lazy.conf](https://johnshall.github.io/Shadowrocket-ADBlock-Rules-Forever/lazy.conf) and DuskWander87’s [regional configuration](https://github.com/DuskWander87/shadowrocket-config/blob/271b9fe31248/shadowrocket.conf) served as comparison profiles. LingJingMaster’s [AI and regional lists](https://github.com/LingJingMaster/Shadowrocket-Rules) helped identify services for review. The build assigns routing actions locally. Each linked work retains its own terms. This repository currently specifies no separate license for its original scripts or policy.
