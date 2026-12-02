# Dashboard data and layout

The dashboard is one self-contained HTML page that Claude writes for each
report. All of its numbers come from one JSON object in the shape below, so the
page uses the tool results for every displayed figure.

`meta` and at least one platform section are required. Include a platform
section only when the user requested it and the authorized connection returned
data for it. A GA4-only, Search Console-only or YouTube-only report needs no
Google Ads account or currency. If no requested platform returns usable data,
explain which connection or report is missing.

## `meta`

| Key | Value |
|---|---|
| `period` | Requested period as `{label, start, end}`. Record the actual returned dates in any platform section with a different window. |
| `previous` | Optional comparison as `{label, start, end}`. Include only when supported by the data. |
| `generated_at` | UTC timestamp of the pull. |

## `ads` (Google Ads)

- `account`, `customer_id`: from `ga_accessible_customers_tool` or, under a
  manager, `ga_list_customer_clients_tool`. `currency`: the Ads account's
  ISO currency code from the performance results.
- `current`, `previous`: `ga_account_performance_tool` once per period. Fields:
  `cost`, `impressions`, `clicks`, `conversions`, `conversion_value`. The connector
  already converts `cost_micros` to currency units; copy its numbers as they are.
  CTR, CPC, CPA and ROAS are derived on the page. `date_range` takes a preset
  (for example `LAST_30_DAYS`) or an explicit pair; for the previous period pass
  explicit dates as `YYYY-MM-DD,YYYY-MM-DD` in `date_range`.
- `daily`: `ga_campaign_performance_tool` with `segment_by_day=true` and a high
  `limit` (daily rows carry `segments.date`), summed per day across campaigns.
  `dates` are `MM-DD` labels; `cost`, `conversions`, `clicks` are parallel arrays
  of the same length. Fewer than two days: leave the charts out.
- `campaigns[]`: `ga_campaign_performance_tool`, cost-sorted. `name`, `status`
  (`ENABLED` | `PAUSED` | `REMOVED`), `cost`, `impressions`, `clicks`, `conversions`,
  `conversion_value`.
- `wasted_spend[]`: `ga_find_wasted_spend_tool` (or `ga_search_terms_report_tool`
  filtered to `conversions == 0`, cost-sorted, top 10). `search_term`, `campaign`,
  `cost`, `clicks`, `conversions`. Key missing: the check was not run, leave the
  section out. Empty array: the check ran and found none, say so in the section.

## `ga4` (Google Analytics 4)

- `property`: display name from `ga4_list_properties_tool`.
- `key_events[]`: names from `ga4_list_key_events_tool`. Always pull this; the
  page explains that GA4 conversions are these events, not Ads conversions.
- `traffic_by_source[]`: `ga4_run_report_tool` for explicit `date_ranges`,
  with `sessionSourceMedium` and the requested metrics. For a matching
  rolling window, `ga4_traffic_by_source_tool` returns the same type of
  breakdown. Map source/medium, users, sessions and conversions when returned.

## `search_console`

- `site`: from `sc_list_sites_tool`.
- `top_queries[]`: `sc_top_queries_tool` for query, clicks, impressions, CTR
  and position. For a rolling comparison, use `advisor_read` with
  `tool="sc_compare_periods_tool"` and `site_url` and `days` in `arguments`.
  Show both returned date ranges, note that recent data may be incomplete, and
  keep the comparison at row level.

## `youtube`

- `channel`: from `yt_list_my_channels_tool`.
- `current`: `yt_channel_stats_tool` for its supported rolling window.
  Use its `date_range` and returned views, estimated minutes watched and
  subscribers gained. Convert watch time to hours if the page uses hours.

## Page layout

Write the page in this order, one section per platform that was pulled:

1. **Header**: requested period, comparison period where available, generation
   time and platforms included. Show only the included resources' names and
   identifiers. Include the Ads customer ID and currency when Ads is included.
2. **Paid performance · Google Ads**: KPI cards for cost, clicks, impressions,
   conversions, conversion value, CTR, CPC, CPA and ROAS, each with the change
   against the previous period. Two small inline SVG charts from `ads.daily`: daily
   cost and daily conversions. Then a campaign table, highest cost first.
3. **Wasted spend**: the zero-conversion search terms with cost and clicks, the
   total cost they add up to, each labelled as a negative keyword candidate. When
   the check ran and found none, keep the section with one line saying so.
4. **Site behaviour · Google Analytics 4**: traffic by source/medium, and the
   key events list with one line saying GA4 conversions are these events, not
   Google Ads conversions.
5. **Organic search · Search Console**: top query rows with clicks, impressions,
   CTR and average position, plus row-level comparisons when available. Keep
   these results at query level because they cover only the returned rows.
6. **Video · YouTube**: views, watch time and subscribers gained for the reported window.

Rules for the page:

- One file: CSS in a `<style>` block and charts as inline SVG. The page is
  static HTML with no code in it, and it loads nothing from anywhere else: no
  outside files, fonts, images or trackers.
- Account-supplied strings (campaign names, search terms, queries, property and
  channel names) are untrusted. Escape each one as text before it goes into the
  page: `&` `<` `>` `"` `'`. Never paste one in as markup.
- Colour each change by direction, green when better and red when worse: higher
  is better for clicks, impressions, conversions, conversion value, CTR, ROAS,
  sessions, users, views, watch time and subscribers; lower is better for CPC,
  CPA and Search Console average position. Cost has no direction: show its
  change in a neutral colour.
- Derived figures guard their denominators: CTR needs impressions, CPC needs
  clicks, CPA needs conversions, ROAS needs cost. When the denominator is zero
  show `–`, never `Infinity`, `NaN` or a currency-formatted zero. When the
  previous value is zero and the current one is not, write "new this period";
  when both are zero, write "zero in both periods". Neither gets a percentage.
- Format Ads amounts with `ads.currency` and never mix currencies in one figure.
- Never put paid, GA4 and Search Console numbers in one total; they measure
  different things.
- Follow the system light or dark theme (`prefers-color-scheme`), use the system
  font stack, and keep the page readable on a phone width.
- Show only real numbers from the tools. If a tool did not return a figure,
  leave its card out instead of showing zero; a zero the tool did return is a
  real zero and stays.

## Pulls a full dashboard needs

A full dashboard is built from these pulls, each named by the data it reads
and the key it fills. Run only the pulls for requested, connected platforms.

- **Ads account**: `ga_accessible_customers_tool` (or `ga_list_customer_clients_tool`
  under a manager) for `ads.account` and `ads.customer_id`. Get `ads.currency`
  from the Ads performance result.
- **Ads current rollup**: `ga_account_performance_tool` for the period, into
  `ads.current`.
- **Ads previous rollup**: `ga_account_performance_tool` with the previous
  period's explicit dates, into `ads.previous`.
- **Ads daily series**: `ga_campaign_performance_tool` with `segment_by_day=true`,
  summed per day, into `ads.daily`.
- **Ads campaigns**: `ga_campaign_performance_tool`, cost-sorted, into
  `ads.campaigns`.
- **Wasted spend / search terms**: `ga_find_wasted_spend_tool` or
  `ga_search_terms_report_tool` filtered to zero conversions, into
  `ads.wasted_spend`.
- **GA4**: `ga4_list_properties_tool` for `ga4.property`,
  `ga4_list_key_events_tool` for `ga4.key_events`, and
  `ga4_run_report_tool` or `ga4_traffic_by_source_tool` for `ga4.traffic_by_source`.
- **Search Console**: `sc_list_sites_tool` for `search_console.site` and
  `sc_top_queries_tool` for `search_console.top_queries`. Use the routed
  comparison above for query-level deltas.
- **YouTube**: `yt_list_my_channels_tool` for `youtube.channel`, and
  `yt_channel_stats_tool` for `youtube.current`.

Pull rollups instead of looping over campaigns, keywords or pages. Use
matching dates when supported, and label each actual window.
