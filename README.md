# Shadowrocket rules

These profiles let you keep one saved proxy node and switch routing rules when you travel between mainland China and Hong Kong. Both profiles send OpenAI, Claude, and their listed sign-in and identity-verification services through the proxy. The Hong Kong profile allows more services to connect directly.

## Install on iPhone

**Preview as of December 3, 2026.** The first stable release awaits device testing. The [preview issue](https://github.com/lenalenas/shadowrocket-rules/issues/3) links all three files for the same build. You need Shadowrocket and a working proxy node.

1. Keep a copy of your working configuration. Under **Config**, add the preview URL ending in `base.conf` and select **Use Config**. Under **Modules**, add the URLs ending in `default.module` and `hk.module`.
2. Set **Global Routing** to **Config** and select your saved node. Enable just the module for your location. Disable any previous routing module, compile the configuration, and check that all referenced lists downloaded.
3. Make a fresh connection and check its route in the log. For example, Google sign-in should use the proxy in both profiles, while Gemini should connect directly in the Hong Kong profile. If a download or a route check fails, switch back to your saved configuration. Downloads from mainland China still need on-device verification.

## Routing order

Enable one module at a time. Each module applies the first matching rule. The [generator](rules/build.py) sets the order shown below. The [base configuration](rules/base.conf) sends unmatched traffic through the saved proxy node.

| First matching group, in order | Mainland module | Hong Kong module |
| --- | --- | --- |
| Protected services, including OpenAI, Claude, login and identity verification | PROXY | PROXY |
| Other selected international AI services | PROXY | DIRECT |
| Selected Apple, Zoom, mainland China and Hong Kong services | DIRECT | DIRECT |
| Additional Hong Kong services and media selected for the Hong Kong module | Fall through | DIRECT |
| All remaining traffic | PROXY | PROXY |

For example, `api.anthropic.com`, Google OAuth, Apple sign-in, and listed Persona hosts take precedence over direct rules. In Hong Kong, selected YouTube media hosts can connect directly while the listed account hosts still use the proxy. Routing follows the destination host or IP, so two requests from one app can take different routes. A domain rule also applies to other apps contacting that host. See the [tested examples](rules/fixtures.tsv).

DIRECT uses the device’s current network. PROXY uses the selected node. Direct domains use system DNS. The base configuration sends its encrypted DNS queries through the proxy and defaults unmatched connections to remote DNS. See [base.conf](rules/base.conf).

The modules carry their protected rules inline so these take precedence even when the phone has no cached lists. Regional exceptions and approved upstream domains are in [policy.json](rules/policy.json).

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

### Earlier lists and design references

The earlier configuration subscribed to ma-wenqian’s Claude list and proxyBug’s Zoom domains, both credited above. It also used DDcat2025’s [OpenAI Precise](https://github.com/DDcat2025/openai-shadowrocket-rules/blob/main/rule/Shadowrocket/OpenAI/OpenAI_Precise.list) and [OpenAI Voice](https://github.com/DDcat2025/openai-shadowrocket-rules/blob/main/rule/Shadowrocket/OpenAI/OpenAI_Voice.list), and blackmatrix7’s [Tencent](https://github.com/blackmatrix7/ios_rule_script/blob/master/rule/Shadowrocket/Tencent/Tencent_Domain.list) and [Alibaba](https://github.com/blackmatrix7/ios_rule_script/blob/master/rule/Shadowrocket/Alibaba/Alibaba_Domain.list) lists. The current build gets Voice networks directly from OpenAI and selected service domains from the inputs above.

Johnshall’s [lazy.conf](https://johnshall.github.io/Shadowrocket-ADBlock-Rules-Forever/lazy.conf) and DuskWander87’s [regional configuration](https://github.com/DuskWander87/shadowrocket-config/blob/271b9fe31248/shadowrocket.conf) served as comparison profiles. LingJingMaster’s [AI and regional lists](https://github.com/LingJingMaster/Shadowrocket-Rules) helped identify services for review. The build assigns routing actions locally. Each linked work retains its own terms. This repository currently specifies no separate license for its original scripts or policy.

## Reproduce a build

From the repository root, run the following with Python 3. The first command runs the tests. The second builds the bundled snapshot and writes the three entry files, their seven lists, and a manifest to a new or empty directory. Add `--online` to check current upstream data.

```sh
python3 -m unittest discover -s rules
python3 rules/build.py --output ./build
```

## First publication

These steps are for the repository maintainer. Subscribers can use the stable URLs below once the first preview has been approved.

1. Open **Actions → Shadowrocket rules → Run workflow** on the default branch. Select **seed** to build the bundled, checked inputs. A successful run opens an issue with three preview URLs.
2. On iPhone, keep the working configuration. Import the preview conf in Config and the two preview modules in Modules. Enable one regional module at a time, compile and confirm all rule sets download. Confirm protected logins use PROXY in both profiles and the intended local services use DIRECT.
3. Once the preview passes, run the workflow again with **approve**. Copy the full candidate ID and the current v1 ID from the issue. Use **none** as the current ID for the first publication. Approval promotes the exact preview files and never rebuilds them. Close the review issue after promotion.
4. Use these stable URLs for daily updates:

```text
https://raw.githubusercontent.com/lenalenas/shadowrocket-rules/release/v1/base.conf
https://raw.githubusercontent.com/lenalenas/shadowrocket-rules/release/v1/default.module
https://raw.githubusercontent.com/lenalenas/shadowrocket-rules/release/v1/hk.module
```

## Daily updates

The scheduled job checks upstream at 20:00 UTC (04:00 Taipei). GitHub schedules may run late. Download, validation and test failures stop publication. Unchanged output leaves the branch alone. Comment-only changes can advance v1 automatically. Changes to the international AI list require review because Hong Kong routes that list DIRECT. Other routing changes and missing approved domains leave v1 in place and trigger a review issue. The release branch retains the versioned rules used by older modules. To return to a tested version, run **rollback** with its ID and the current live ID. The withdrawn release requires explicit approval before it can become live again.

Enable Actions and Issues in the repository. The workflow requests contents and issues write permissions. The repository does not need Pages, a PAT or SSH keys. In account notification settings, enable email for failed Actions runs and mentions for review issues. A missed schedule has no failed run to notify you about. See [GitHub scheduling](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule) and [GitHub Actions notifications](https://docs.github.com/en/actions/concepts/workflows-and-actions/notifications-for-workflow-runs).
