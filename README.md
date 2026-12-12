<div align="center">

![AdvisorPPC](assets/logo-192.png)

# AdvisorPPC

**Audit Google Ads and report on Google Analytics 4, Search Console, Tag Manager and YouTube from Claude.**

AdvisorPPC connects Claude to your own ad and analytics accounts through one
hosted connector. It reads campaigns, search terms, traffic and tags to run
audits and build reports. With the required plan and permissions, the connector
can also change ad delivery and spend, send messages, publish or remove content,
and change access. No API keys in config. No local server to run.

[Website](https://advisorppc.com) · [Documentation](https://advisorppc.com/docs) · [Install](#install) · [Plans](#plans) · [Security](SECURITY.md) · [Support](SUPPORT.md)

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-black.svg)](https://advisorppc.com/docs)
[![Version](https://img.shields.io/badge/version-0.3.9-informational.svg)](CHANGELOG.md)

</div>

---

## Overview

AdvisorPPC connects Claude Code to the accounts a performance marketer actually
works in. Once connected, Claude can pull live data and run structured audits.
The hosted connector can also carry out the actions described below when your
plan and connected account permit them. See [what the hosted connector can
change](#what-the-hosted-connector-can-change) before approving a change.

This repository is where the plugin is published. It contains
the plugin manifest, the marketplace definition, and the bundled skills. The
connector itself runs as a hosted service at `mcp.advisorppc.com`, operated by
Advisor Media.

## Capabilities

| Area | What Claude can do |
| --- | --- |
| **Google Ads** | Account and campaign audits, wasted-spend analysis, search-term review, recommendations, change history; budget and campaign management on paid plans |
| **Google Analytics 4** | Traffic and conversion reporting, cross-channel performance context |
| **Search Console** | Query and page performance, indexing insight for organic-vs-paid analysis |
| **Tag Manager** | Container and tag setup inspection |
| **YouTube** | Channel and video performance review |

## What's in the box

- **Remote MCP server** (`advisorppc`): the hosted connector at
  `https://mcp.advisorppc.com/claude`. Authentication is browser OAuth on first
  use; credentials never live in your config files.
- **Skills** that teach Claude proven, repeatable workflows:
  - `google-ads-audit`: structured account and campaign audits covering baseline,
    wasted spend, search terms, recommendations, change history.
  - `ppc-reporting`: cross-platform performance reports over Ads, Analytics,
    Search Console, and YouTube, as prose or as a shareable dashboard page.
  - `getting-connected`: first-run setup, plans and billing, applying changes, troubleshooting.

## Install

From the terminal:

```
claude plugin marketplace add advisorppc/advisorppc-plugin
claude plugin install advisorppc@advisorppc
```

Or interactively inside Claude Code:

```
/plugin marketplace add advisorppc/advisorppc-plugin
/plugin install advisorppc@advisorppc
```

## First run

1. Install the plugin and start a new Claude Code session.
2. Run `/mcp`. The AdvisorPPC server (`plugin:advisorppc:advisorppc`) appears; connecting it opens OAuth
   sign-in in your browser.
3. After consent, connect your ad accounts in the
   [dashboard](https://mcp.advisorppc.com/dashboard). Sign in to the ad platform
   with an identity that has access to the account.
4. Ask Claude to list your accounts to confirm everything works.

Try one of these requests after connecting the relevant platform:

- “Audit my selected Google Ads account for wasted spend over the last 30 days.”
- “Compare the two rolling Search Console windows for my verified property
  using a 28-day setting. Show the actual dates returned for each window.”
- “Build a GA4-only dashboard for last month and show me what it will contain
  before saving.”

For a headless or remote machine, use an interactive terminal and follow the
[headless login steps](skills/getting-connected/SKILL.md#headless-or-remote-machine),
including pasting the localhost redirect URL back into the login prompt.

## Plans

| Plan | Includes |
| --- | --- |
| **Free** | Reads on connected platforms, within your allowance. Account setup, settings and support are also available. No card required. |
| **Paid** | Larger allowances and, on eligible plans, writes for the platforms the plan covers. |

Ask Claude "what plan am I on?" to see your plan, what it includes, and any
allowance status provided by `plan_tool`. To upgrade, ask Claude:
it shows your current plan, asks which plan you want (the plans are listed at
[mcp.advisorppc.com/pricing](https://mcp.advisorppc.com/pricing)), and then
hands over a secure link that opens Stripe Checkout for the plan you name.
Manage invoices and payment methods on the AdvisorPPC billing page. To cancel,
Claude explains when renewal stops, then gives you the AdvisorPPC cancellation
page after you confirm in chat. Finish cancellation on that page.

## What the hosted connector can change

The audit and reporting skills use read-only tools. The hosted server at
`https://mcp.advisorppc.com/claude` also exposes tools that make changes,
including through its write dispatcher (`advisor_write`). It uses the
provider permissions granted to your signed-in AdvisorPPC account. Which
actions are available depends on the platform connection, plan or add-on, and
the provider's own permissions and availability.

- **Ads and spend.** The connector can launch, pause and enable campaigns,
  edit ads and keywords, and change budgets and bids on eligible accounts.
  Launching or enabling ads can start delivery and incur charges from the ad
  platform. Budget and bid changes can increase or decrease future spend. A
  change to a shared budget can affect every campaign using it.
- **Send.** It can email your submitted support message to
  `support@advisorppc.com` with your sign-in address for replies, user ID and
  plan. Its preview shows up to 500 characters, and support sends are
  limited to five attempts per 24 hours. Review the full message before
  approving. Other available tools can email ad reports and
  alerts to your sign-in address or a workspace member,
  send replies or messages through connected business accounts, and send
  conversion events or audience lists to connected ad and analytics providers.
- **Publish.** It can publish a Tag Manager container version, which can
  change which tags run on your site. Eligible tools can also post content or
  upload videos to connected social accounts. Posts and videos can be visible
  to other people according to the provider and the visibility you approve.
- **Delete or remove.** It can remove provider resources such as Google Ads
  campaigns, ads and keywords, GA4 streams or key events, and YouTube videos
  or playlists. Covered permanent removals require three written
  confirmations. If scheduled, the resource can be paused immediately and
  the response gives the removal time. The current hold is 90 minutes.
  Cancelling during the hold can restore the previous status, including
  resuming an ad paused for removal. A confirmed disconnect deletes the
  selected platform's saved AdvisorPPC grant, stopping its tools until you
  reconnect. The accounts and data at the provider are retained.
- **Change access or settings.** It can choose a different linked login or
  working account, set defaults, lock account selection, and change saved
  preferences such as account emails. A Google identity change uses one of
  three lifetime switches on each service that moves. A Google identity
  selection that newly locks a service can notify AdvisorPPC support. Eligible
  GA4 administrators can also grant a named email address a role on a GA4
  property.
- **Billing and payment.** Chat tools show plan details and return links. You
  complete payment on Stripe Checkout, manage billing from the AdvisorPPC
  billing page, or confirm cancellation of renewal on AdvisorPPC's cancel page.
  Chat tools do not collect card details, charge you for a subscription, or
  cancel it.

Before a change, review the account, target, destination and proposed effect.
You can decline or stop at the preview. The write dispatcher previews by
default and only dispatches when confirmed. Some direct tools change state on
the first call. Tell Claude to show you the proposed change in chat and wait
for your explicit approval before calling one. Some actions require additional
approval.

## What the plugin runs and saves

- The plugin ships one remote MCP connection and no local executables, hooks,
  scripts or server. The setup skill describes the Claude Code controls and
  terminal login command for you to run. Tool requests and results pass through
  AdvisorPPC, which uses the connected providers' APIs. Remove Claude Code's
  saved OAuth connection in `/mcp`.
- For a dashboard, Claude shows what account data the page will contain and
  where it will go, then waits for your approval. It saves one static HTML
  artifact (private until you share it) or one local `.html` file. The page
  loads no external resources.

## Security

- All product code runs server-side in the hosted connector; this repository
  contains only manifests and documentation, with no executable server code and no
  secrets.
- Authentication is OAuth 2.1 in your own browser. The plugin never asks for,
  stores, or transmits API keys or passwords through configuration files.
- Provider changes are subject to the connector's plan and provider permission
  checks. Managing your own connections and contacting support are available
  separately from paid provider writes.

To report a vulnerability, see [SECURITY.md](SECURITY.md).

## Troubleshooting

Opening `https://mcp.advisorppc.com/claude` directly in a browser returns
**401, and this is expected**: it is an MCP endpoint, not a web page. For anything
else, see the `getting-connected` skill bundled with this plugin, the
[docs](https://advisorppc.com/docs), or [SUPPORT.md](SUPPORT.md).

## License

The contents of this repository (manifests, skills, and documentation) are
released under the [MIT License](LICENSE). The AdvisorPPC hosted service, its
server code, name, and logo remain the property of Advisor Media.

---

<div align="center">
<sub>© 2026 Advisor Media · <a href="https://advisorppc.com">advisorppc.com</a></sub>
</div>
