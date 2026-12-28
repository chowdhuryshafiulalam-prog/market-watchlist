# Market Intelligence & Watchlist

**Live site** · [ailab2-watchlist.netlify.app](https://ailab2-watchlist.netlify.app/) · [Run the watchlist update](https://github.com/chowdhuryshafiulalam-prog/market-watchlist/actions/workflows/watchlist.yml)

This installation uses Netlify Drop with a same-origin proxy to GitHub main. Use the workflow for data changes. No redeployment is needed for daily data. The setup instructions below are for a fresh Git-connected installation. For the existing site, updates to code or configuration require rebuilding the public folder and uploading it to the existing project's Deploys page. Keep PUBLIC_REPO set to chowdhuryshafiulalam-prog/market-watchlist when building. Keep the deployed _headers file alongside _redirects. No GitHub app access is required for this deployment.

On a long weekend an empty symbol may receive a provider observation less than 96 hours old. Observations 36 hours or older are marked stale and never replace an existing quote. No earnings dates, trading plans or headlines are generated from quotes.

A static edition of the Google Sites watchlist. Its 16 symbols, four tiers, five checks, plan details, options notes and source references carry over. The starting files contain no sample market claims. A blank screen of prices marked with dashes is expected before your first update.

## Go live in five steps

1. Extract the repository ZIP into a clean folder. Keep the hidden .github folder. At [GitHub](https://github.com/new) create an empty public repository named market-watchlist with main as the default branch. Leave README, license and gitignore unchecked. Use only public, redistributable material.
2. In GitHub Desktop choose File → Clone repository, select the empty repository and a separate empty folder. Copy the contents of the extracted folder there. Check that index.html is at the root and all eight files appear in Changes, including .github/workflows/watchlist.yml. Commit to main and Push origin. In the GitHub web interface confirm Actions → Watchlist appears. If prompted, enable Actions for this repository. The workflow needs contents write access on main. Branch rules may prevent its push.
3. In your [Netlify dashboard](https://app.netlify.com/) select a Free team → Add new project → Import a Git repository → GitHub. Grant access only to market-watchlist. Select main, leave base directory blank, set build command to `python3 scripts/update_watchlist.py --build` and publish directory to `public`. These are also in netlify.toml. Under Environment variables add PUBLIC_REPO. Copy the exact owner/repository part of your GitHub URL, without github.com, a leading slash or .git. This is a public identifier. Never use a token.
4. Select Deploy and wait for Published. Open the generated HTTPS netlify.app URL. Expect four groups and Screener · 16. Open /data/latest.json on the same host to verify the proxy returns JSON. If you see 404, open data/latest.json on GitHub in a signed-out window, check main and PUBLIC_REPO, then redeploy only if configuration changed.
5. Run the daily routine below. Refresh after the action finishes and check the source time. If the banner says Manual Override, export any local edits you want to keep, then select Reset to latest.json. For an optional domain you already own, go to Domain management → Production domains → Add a domain → Add a domain you already own. Enter an unused subdomain such as watch.ailab2.com. At GoDaddy DNS add a CNAME named watch pointing to the exact generated netlify.app hostname without https:// or a path. Leave existing records alone. Verify DNS and HTTPS in Netlify. No domain purchase is required.

## Daily routine with under two minutes of hands-on work

- **Local only**. Choose Daily Data / Import, replace the text with a prepared JSON snapshot or CSV, then Save manual override. This persists on the current browser and origin. An override is a complete local copy and hides subsequent published changes until reset. Export active JSON saves the current view. Copy compact JSON copies the editor text after parsing. For a quote-only CSV, copy before saving to publish only those quotes.
- **Publish**. Open GitHub → Actions → Watchlist → Run workflow → main. Paste compact one-line JSON into snapshot, then Run workflow. Use the dashboard's Copy compact JSON for multiline CSV or JSON. Leave the input blank to try the free quote fetch. A successful job with “No newer data” leaves files unchanged. Queue time, upstream caching and provider availability are outside the two-minute target. Refresh after a few minutes if necessary.
- **Email**. Choose Email Digest → Copy formatted email and paste in a draft. Copy HTML gives raw markup for an HTML editor. Review before sending. This app sends nothing.
- **If the feed fails**. Check the job log. Use your own timestamped quotes. Do not change timestamps to remove a stale warning. Download the repository again or pull before editing locally after an Action.

## Data contract

Use UTF-8. The original screener price field is a check mark, never a dollar amount. For quote CSV use the following header and one row per symbol. Supply a positive numeric USD price and the actual quote time in UTC ISO format with seconds ending in Z. Source is optional.

    ticker,close,asOf,source

For screener CSV use the original columns plus asOf. Use one common editorial review time. Optional earnings is the next report date in YYYY-MM-DD. Use double quotes around text with commas. Both CSV types can be combined by adding close and source when timestamps match.

    ticker,tier,news,trade,skip,price,chart,score,verdict,asOf,earnings

Check values are ✓, ✕, ! or -. Only News and Chart allow ! as a qualified pass. Score is an optional integer 0–5 and never determines eligibility. Heavy trading, catalyst, confirmed close and skip checks are supplied by the reviewer. SPY is the benchmark. An earnings date within five calendar days including today blocks clearance. Missing or past dates require verification. The five-day window and 36-hour wall-clock stale limit are configurable defaults, including on weekends. Opening thresholds, options expiry, post-earnings stability and narrative levels require manual review.

For JSON use data/latest.json as the empty template. A quote-only object has a quotes map keyed by configured ticker. Each value has numeric value, string source and UTC asOf. Quotes merge by symbol. An editorial import replaces the editorial sections in full. Omitted quotes are retained with their own dates. A newer provider quote can replace a published manual price. Browser overrides remain separate.

The original Google Sites Daily Data → Export JSON can be opened locally. Undated reviews display as stale. For publication remove any sample claims, verify all content and add a top-level asOf for the actual review. Original fields are title, subtitle, meta (marketTrend, sectorMix, plansEnd), screener, picks, news and sources. Each screener row needs ticker. Each of up to three picks must have a distinct matching ticker. Optional pick text fields include setupLabel, chartLabel, catalyst, buyZone, priorCloseLabel, priorClose, exitWrongLabel, exitWrong, exitRightLabel, exitRight and skipRule. Use dollar strings for the three single-price fields. details is a map of text values. options accepts expiry, expectedMove, ivText, spreadTitle, spreadStats, note and a one-based numeric sourceIdx. Each news entry uses tag, text and optional sourceIdx. Each source needs title and an HTTPS url. Verify text manually. The validator cannot substantiate claims or parse trading rules written in prose.

## Local use and troubleshooting

For a future interface change, use Python 3.11+ for the build. In PowerShell run the following from the repository root, then upload only watchlist-deploy.zip to the existing Netlify project's Deploys page. The generated archive and public directory are build outputs. Leave them out of commits.

    $env:PUBLIC_REPO = "chowdhuryshafiulalam-prog/market-watchlist"
    py -3 scripts/update_watchlist.py --build

Run from the extracted root with Python 3.10 or later. On Windows substitute py for python if needed. No pip packages are required.

    python -m http.server 8000 --bind 127.0.0.1

Visit [the local site](http://127.0.0.1:8000/). Opening index.html directly from disk can block fetch. In a separate terminal choose one command.

    python scripts/update_watchlist.py --check
    python scripts/update_watchlist.py --fetch
    python scripts/update_watchlist.py --import -
    python scripts/update_watchlist.py --import snapshot.csv
    python scripts/update_watchlist.py --import snapshot.json

For stdin paste UTF-8 and finish with Ctrl+Z then Enter on Windows or Ctrl+D on macOS/Linux. In PowerShell 7 you can also use `Get-Clipboard -Raw | python scripts/update_watchlist.py --import -`. Keep input files outside the public repository or move them out before committing. Only commit data/latest.json and the changed UTC history file for a data update. Include [skip netlify] in the commit message. Same-day changes replace that day's file. Git retains previous commits. --check fails for stale data. Imports reject stale, future or older incoming data. Existing stale rows remain flagged. The starter archive uses the setup date in Dallas.

## Cost, reliability and privacy

The Netlify build publishes only the page, config and a forced /data/latest.json rewrite to public GitHub raw content on main. Workflow commits include [skip netlify] to avoid production deployments. Changes to code or config need a normal deploy. No schedules run by default. If intentionally enabled, the commented weekday cron uses UTC and does not account for exchange holidays.

No API key, paid service or payment card is part of this setup. Use a Free team. Do not accept a paid upgrade or add billing for this project. Public GitHub standard runners are free. Netlify traffic, requests and production deploys consume shared credits. Free projects may pause when the team runs out. Check Usage & billing, especially if other sites share the team.

The optional Yahoo Finance chart endpoint is unofficial, can be blocked or delayed and is not a licensed redistribution service. Confirm permissions before republishing any market data. Prefer your own authorized snapshot. The fetch reads regularMarketPrice and regularMarketTime, not a guaranteed closing print. Failure preserves previous values. No provider generates or verifies the editorial, earnings or options sections. No brokerage integration exists.

Keep personal notes, credentials and positions out of public files, input fields and history. Local storage is unencrypted. Only trusted collaborators should have repository write access. The workflow uses GitHub's temporary repository token. No separate secret is needed.

[Netlify deployment](https://docs.netlify.com/start/quickstarts/deploy-from-repository/) · [Skip deploys](https://docs.netlify.com/deploy/manage-deploys/manage-deploys-overview/) · [Proxy rewrites](https://docs.netlify.com/manage/routing/redirects/rewrites-proxies/) · [Pricing](https://www.netlify.com/pricing/) · [GitHub runner billing](https://docs.github.com/en/actions/concepts/billing-and-usage)
