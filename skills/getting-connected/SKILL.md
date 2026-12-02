---
name: getting-connected
description: This skill should be used when the user asks "how do I connect AdvisorPPC", "set up the AdvisorPPC plugin", "authorize my Google account", "why am I getting a 401", "the connector won't connect", "what plan am I on", "how much do I have left", "what's left on my plan", "how do I upgrade", "change my billing", "cancel my plan", "can you apply this fix", or has first-run, authentication, plan, billing, or applying-a-change questions about the AdvisorPPC connector.
version: 0.1.0
---

# Getting Connected to AdvisorPPC

First-run setup, authentication, plans, applying changes, and troubleshooting for the AdvisorPPC remote connector bundled with this plugin.

## What happens on first run

1. Installing this plugin registers the AdvisorPPC remote MCP server (endpoint `https://mcp.advisorppc.com/claude`). No local process runs; the server is hosted.
2. On first tool use (or via the `/mcp` command), Claude Code starts the connector's OAuth flow in the browser. Sign in, then approve the connection on the consent screen.
3. **After consent, link your accounts in the dashboard** at https://mcp.advisorppc.com/dashboard. Sign in to the ad platform there with an identity that has access to the account. More than one Google identity can be linked. The connector needs the linked identity's provider permissions to read an account or change it.
4. The connection persists across sessions. Tools appear automatically; verify with `/mcp`. The AdvisorPPC server should list its tools (for example `ga_accessible_customers_tool`).

For a Google Ads connection, call `ga_accessible_customers_tool` with no inputs and verify that the intended customer appears. For another platform, use its account discovery tool to verify the intended resource.

## Plans

- **Free plan**: read-only provider tools, no card required. AdvisorPPC account setup, settings and support tools are available separately. Prefer rollup report tools over per-entity loops to make the allowance go further.
- **Paid plans** include larger allowances. On eligible plans or add-ons, the connector can change ad delivery and spend, send reports or business messages, publish content, remove platform resources, and grant GA4 access where the platform connection and provider permissions allow. AdvisorPPC account setup, settings and support are available on Free and paid plans. See [What the hosted connector can change](../../README.md#what-the-hosted-connector-can-change).
- **Showing the plan and availability**: call `plan_tool` with action `"status"`. It returns the current plan and what it includes. For Free or an eligible trial it can show whether calls are available and when the allowance resets. Use the returned status and avoid guessing a remaining call count.
- Never state a plan name, price, trial, discount, allowance or date that a tool result or the user did not give you.
- When a tool result refuses a call for plan reasons, report the reason to the user verbatim, and offer the plan steps below only if the user wants them.

## Buying, changing or cancelling a plan

`plan_tool` returns information or links. You complete payment on Stripe Checkout. Billing management and cancellation start on AdvisorPPC pages. Keep card details out of chat.

- **Upgrade or change plan**:
  1. Call `plan_tool` with action `"status"` and tell the user their current plan.
  2. Ask which plan they want.
  3. If they do not know the plans, give them https://mcp.advisorppc.com/pricing to choose from. (Calling `"upgrade"` without a `plan` returns only the status card and that pricing link, with no plan names.)
  4. When the user names a plan, call `plan_tool` with action `"upgrade"` and that `plan`. Hand over the signed link to Stripe Checkout if one is returned, or explain the tool's availability result.
- **Billing, invoices or payment method**: call `plan_tool` with action `"manage"` and hand over the AdvisorPPC billing page link.
- **Cancel renewal**: call `plan_tool` with action `"cancel"` and `confirm=false` first, and share its explanation. Only after the user says yes, call it again with `confirm=true` and hand over the AdvisorPPC cancellation link. The user confirms on that page to stop renewal at the end of the current paid period or trial.
- Name only plans that a tool result or the user named. Never invent plan names, prices or terms.

## Applying a change and plans

The `google-ads-audit` and `ppc-reporting` skills only read and propose; they never apply a change themselves. When the user asks to apply a fix (for example pausing, a budget, negative keywords or bids):

1. Call `plan_tool` with action `"status"` to see whether the plan includes changes.
2. If the plan covers the change, identify the exact operation, account, target, arguments and effect. Use `advisor_tool_help` to inspect a routed operation's schema. If using `advisor_write`, call it with `confirm=false` for a preview. For a directly listed tool, use its own preview when available. Get the user's explicit yes for that change before dispatching it. Some direct tools apply on the first call, and some actions require additional confirmations.
3. If the change tool's result refuses the change for plan reasons, report that reason verbatim. Offer the upgrade steps above only if the user wants them.
4. If the plan does not include changes, or the operation is unavailable directly and through `advisor_write`, explain and give the proposal as a list the user can apply by hand in the ad platform.

Upgrading changes what the connector's change tools allow; it never makes these skills apply changes themselves, so do not present checkout that way. Never push a plan when the user only wants to read, never claim savings the data does not show, and suggest the upgrade path only when it answers the user's actual need.

## Headless or remote machine

These steps are for the user to run themselves; Claude does not run them. A plugin-installed server is named `plugin:advisorppc:advisorppc` (the user can confirm the name in `/mcp`). The user runs the login command in an **interactive terminal** on the machine running Claude Code:

```
claude mcp login --no-browser plugin:advisorppc:advisorppc
```

Use the bare name (`claude mcp login --no-browser advisorppc`) only for a manual, non-plugin install that registered the server as `advisorppc`. `--no-browser` prints the authorization URL but still needs a TTY; piped stdin, scripts and `claude -p` are not a documented unattended login path.

1. Keep that terminal open and open the printed authorization URL in your browser.
2. Check the signed-in AdvisorPPC account, then approve consent.
3. The browser redirect targets `localhost` on the machine running Claude Code. With a browser on a different machine, its own localhost cannot reach that callback. Copy the full redirect URL from the browser address bar and paste it into the waiting Claude Code terminal when prompted, even if the browser shows a connection error. Paste it only into that login prompt; it contains a short-lived authorization code.
4. After authentication, link your ad accounts in the dashboard as described above. Confirm in `/mcp` that the AdvisorPPC server shows as connected. Claude Code keeps this OAuth connection for later sessions.

OAuth login belongs to the Claude Code configuration profile used for that session. Do not copy another person's credentials into an agent profile.

## Troubleshooting

- **401 when opening `https://mcp.advisorppc.com/claude` in a browser: EXPECTED.** That URL is an MCP endpoint for MCP clients, not a web page. A bare browser GET returning 401 means the server is up and correctly refusing unauthenticated non-MCP traffic. Do not treat it as an outage.
- **Server missing from `/mcp`**: ask the user to check in `/plugin` that AdvisorPPC is installed and enabled, then restart Claude Code. MCP configuration loads at session start. Claude does not run these steps.
- **Authentication loop or stale connection**: the user can open `/mcp` and reconnect the AdvisorPPC server, which restarts the OAuth flow cleanly. Reconnecting does not change which Google identities or ad accounts are linked.
- **Tools connect but return no accounts, or not the accounts you expected**: open https://mcp.advisorppc.com/dashboard and link the intended ad platform, Google identity and account. Check that you signed in to the right AdvisorPPC account. If the accounts sit under another linked Google identity, choose **Use this login** under Connected accounts. The hosted connector also exposes an account-switch tool. This setup workflow leaves that choice to you in the dashboard.
- **Deeper help**: public docs at https://advisorppc.com/docs.

## Gotchas

- Never paste credentials, tokens, or client secrets into chat or config for this connector. Authentication is entirely browser OAuth.
- Link ad accounts and identities in the dashboard after signing in to the connector. Switching to a different Google identity uses one of three lifetime changes on each affected service. Reconnecting the MCP server keeps the existing identity selection.
