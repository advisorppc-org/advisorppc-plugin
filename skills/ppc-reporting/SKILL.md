---
name: ppc-reporting
description: This skill should be used when the user asks to "pull a performance report", "how did my ads do last month", "show me traffic by source", "top search queries", "compare this month to last month", "YouTube channel stats", "show me a dashboard", "build my PPC dashboard", or wants marketing performance data from Google Ads, Google Analytics, Search Console, or YouTube via the AdvisorPPC connector.
version: 0.3.0
---

# Cross-Platform PPC Reporting

Pull performance reports from the signed-in user's own accounts across Google Ads, Google Analytics 4, Search Console, and YouTube using the AdvisorPPC connector. Every tool this skill uses is read-only: it reads and proposes, and never applies changes itself (see "From a finding to a change" below).

## Reporting workflow

1. Pin the reporting period first (for example last 30 days, or a named month). Use matching dates where the tools support them. Show each platform's actual dates if they differ, and leave out any comparison the tools cannot supply.
2. Discover the right resource IDs before reporting (each platform has its own discovery tool — see below).
3. Pull each platform's report, then merge into one narrative: paid performance → site behavior → organic search → video.
4. Present real numbers with period-over-period deltas where available. Monetary values are in the account's own currency.

## Tools by platform

### Google Ads (paid performance)

- Discovery: `ga_accessible_customers_tool`, then `ga_list_customer_clients_tool` for MCC client accounts.
- `ga_account_performance_tool` — account-level rollup for a `date_range`.
- `ga_campaign_performance_tool` — cost-sorted campaign rows.
- `ga_keyword_performance_tool` — keyword-level traffic, cost, and CPA (`min_impressions` filters noise).
- `ga_search_terms_report_tool` — actual queries that generated paid traffic.

### Google Analytics 4 (site behavior)

- Discovery: `ga4_list_properties_tool` — property IDs, names, currencies.
- `ga4_run_report_tool` — general reports: pass `property_id`, `metrics`, `dimensions`, `date_ranges`, `limit`.
- `ga4_traffic_by_source_tool` — source/medium rows with users, sessions, conversions for the last `days`.
- `ga4_realtime_tool` — current active users, for "is the site getting traffic right now".
- `ga4_list_key_events_tool` — which conversion events the property actually measures; check this before reporting "conversions" from GA4.

### Search Console (organic search)

- Discovery: `sc_list_sites_tool` — verified sites and permission levels.
- `sc_query_performance_tool` — clicks, impressions, CTR, position by chosen `dimensions`.
- `sc_top_queries_tool` / `sc_top_pages_tool` — leading queries and pages for the period.
- For a rolling comparison, call `advisor_read` with `tool="sc_compare_periods_tool"` and the site's exact `site_url` and `days` in `arguments`. It compares a rolling window ending today with the preceding window. Show the two returned date ranges and mention that recent Search Console data may be incomplete.
- `sc_inspect_url_tool` — indexing and coverage detail for a single URL when a page's traffic drop needs a technical explanation.

### YouTube (video)

- Discovery: `yt_list_my_channels_tool` — channels owned by the signed-in identity.
- `yt_channel_stats_tool` — views, watch time, subscribers, engagement for `days`.
- `yt_top_videos_tool` — leading videos in the period.
- `yt_traffic_sources_tool` — where video views come from.

### Tag Manager (measurement verification)

When conversion numbers look wrong, verify the measurement layer with `gtm_list_accounts_tool`, `gtm_list_containers_tool`, `gtm_list_workspaces_tool` and `gtm_list_tags_tool` (note paused tags). To inspect triggers, call `advisor_read` with `tool="gtm_list_triggers_tool"` and the selected `account_id`, `container_id` and `workspace_id` in `arguments`.

## Dashboard output

When the user asks for a dashboard, a visual report, or something to share with a client or a manager, build the report as one dashboard page instead of prose.

1. Pull the data for the requested platforms using their discovered resources. Record the actual date range for each rollup.
2. Collect the numbers as one JSON object in the shape of `references/dashboard-data.md`, key by key.
3. Write one self-contained HTML page from that object, following the layout in `references/dashboard-data.md`: inline CSS and inline SVG charts, nothing loaded from elsewhere, and every account-supplied text (campaign names, search terms, queries) escaped.
4. Leave out any platform the user has not connected; drop its section rather than showing empty numbers.
5. Before publishing or saving, tell the user what the page will contain (the account names and ids, campaign names and search terms it shows) and where it will go, and get a clear yes. Asking for a visual or shareable report is not that yes. With a yes, publish it as an artifact when the session has the Artifact tool (a private page on claude.ai until the user shares it), otherwise save it as one `.html` file in the current working folder and give the user its path to open themselves; do not run a command to open it. Say where it is and which period and account it covers.

Show each included platform under its own heading with any available comparisons. For Google Ads, show daily cost and conversions, cost-sorted campaigns, and zero-conversion search terms as negative keyword candidates when those results were returned.

## Gotchas

- Paid (Ads), behavioral (GA4), and organic (Search Console) numbers measure different things — never sum them; present each channel under its own heading.
- Free includes read-only provider tools with no card required. AdvisorPPC account management and support tools are available separately. `plan_tool` with action `"status"` shows plan details and any available allowance status. Pull one rollup per platform rather than looping over entities, and use `limit`/`row_limit` parameters.
- **From a finding to a change**: this skill only reads and proposes; it never applies a change itself. When the user asks to apply a fix, follow "Applying a change and plans" in the `getting-connected` skill.
- GA4 conversions depend on configured key events — confirm with `ga4_list_key_events_tool` before comparing GA4 conversions to Ads conversions.
