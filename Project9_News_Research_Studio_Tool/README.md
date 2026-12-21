# News Research Studio — Project 9 · Phase 7

This upgrade preserves the colourful V4 app, sports themes, three report languages, exact-evidence review, saved workspace and footer attribution. Phase 7 adds actual access control, enhanced historical analysis, company-name retrieval and a model decision guide.

## Phase 7 assessment checklist

| Task | Implemented feature | How to demonstrate |
|---|---|---|
| 7.1 User authentication | Native Google OpenID Connect sign-in, verified-email allowlist, expiry checks, logout and fail-closed access | Open the app signed out; sign in using an approved Google account; test an unapproved account if configured as a Google test user; sign out. |
| 7.2 UI/UX | Colourful layout, readable text, date presets/custom dates, source and sorting filters, article cards, spinners | Sign in, select dates and publishers, run a search and open Articles. |
| 7.3 Extended functionality | Session-scoped saved searches/articles, JSON import/export, individual MD/TXT exports, reviewed report MD/TXT/JSON, historical daily/weekly/monthly coverage with CSV, VADER sentiment, company exact-name search | Save a search, export and re-import; approve a supported claim and export; switch historical grouping; use Company research with a real company name. |
| 7.4 Model selection | Fast, Balanced, Alternative, Project default Groq profiles, optional Gemini; published quality-use guidance, input/output pricing and speeds, manual active-model catalogue check; observed generation elapsed time | Open Compare model quality, cost & speed, check availability, choose a listed model and run research. |

## Install in your existing Project 9 folder (Windows / VS Code)

1. Stop Streamlit (Ctrl+C). Back up your existing project including saved research and configuration.
2. Extract this ZIP. Copy the contents of its Project9_Phase7_Complete folder **into your existing project root**, replacing the app and modules. Preserve your actual .env, .venv, local reports and original independent test scripts. The example configuration contains no real credentials.
3. Include the new authentication.py and phase7_analytics.py files, tests, and .streamlit/config.toml. Merge the supplied .gitignore rules into your existing .gitignore; never commit .env or .streamlit/secrets.toml.
4. Install dependencies:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements_upgrade.txt
python -m unittest discover -s tests -v
```

The included requirements.txt is the deployment dependency list. If you have additional dependencies in an existing requirements.txt, merge them rather than losing them.

## Configure authentication (required before the dashboard opens)

This version does not have an insecure default login, a demo password, or a bypass. Configure the native Google sign-in once using your own Google account. Your Google password is never entered into or handled by this app.

1. Open [Google Auth Platform](https://console.cloud.google.com/auth), select/create a Google Cloud project, and configure Branding (app name and contact email) and Audience. In Testing mode add your own Gmail/Google Workspace email and other authorized testers under Test users.
2. Create an OAuth client with application type **Web application**. Register the redirect URI **http://localhost:8501/oauth2callback** exactly. Retain the generated client ID and client secret privately.
3. In your project, copy .streamlit/secrets.toml.example to .streamlit/secrets.toml (or merge the auth and access sections into your existing private secrets file). Replace the placeholders with the client ID, client secret and random cookie secret. Generate the cookie secret in your own terminal:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

4. Replace the allowed_emails array with your approved Google account addresses. Add an evaluator's email only if you want to grant access, and add that person as a test user in Google Auth Platform as needed. Do not share your secrets or passwords in chat, GitHub or screenshots.
5. Start the app:

```powershell
python -m streamlit run app.py
```

6. Open the Local URL using localhost:8501, select Sign in with Google and authenticate with an allowlisted, verified account. Other accounts are denied; expired identity claims require sign-in again. Export saved data before logout if you need it later, because logout clears this session's research state. The cookie can be shared between browser tabs; already-open sessions are checked on rerun, not immediately revoked globally.

For Streamlit Community Cloud, include the supplied dependency list (merge with existing requirements). In app Settings > Secrets paste the real configuration privately. Put API credentials at the TOML root (before the [auth] section), and change redirect_uri to https://YOUR-APP.streamlit.app/oauth2callback; register this exact URL in Google Cloud as well. Add the evaluator's address to the app allowlist and Google test users. Use HTTPS for deployed sign-in. For public/commercial deployment, verify NewsAPI plan terms and production suitability.

Reference: [Streamlit's official Google sign-in setup](https://docs.streamlit.io/develop/tutorials/authentication/google).

## API credentials and model settings

Keep your existing .env with NEWS_API_KEY, GROQ_API_KEY and GROQ_MODEL. Set these as private root-level Streamlit secrets on cloud. The configurable model profiles are:

| Profile | Default model ID | Advertised tokens/s | Published input/output USD per million tokens |
|---|---|---:|---|
| Fast | openai/gpt-oss-20b | ~1,000 | 0.17 / 0.36 |
| Balanced | openai/gpt-oss-120b | ~500 | 0.33 / 0.71 |
| Alternative (preview) | qwen/qwen3.8-27b | ~450 | 0.80 / 4.00 |
| Project default | GROQ_MODEL | Depends on configured ID | Depends on configured ID |
| Backup · Gemini | GEMINI_MODEL | Depends on configured ID | Check Google provider |

Source: [Groq supported models](https://console.groq.com/docs/models), checked 20 Dec 2026. These are provider reference values, not this project's measured quality, actual cost or throughput. Preview models can be withdrawn. Override IDs using GROQ_FAST_MODEL, GROQ_BALANCED_MODEL and GROQ_ALTERNATIVE_MODEL. A catalogue listing does not guarantee account permission, quota, or a successful completion. Click Check Groq model availability to see which configured IDs are currently listed; unknown overrides do not inherit the default price or speed. Final claim quality still needs evidence review.

To enable optional Gemini, install requirements_gemini.txt and set GEMINI_API_KEY and GEMINI_MODEL. No silent provider switching is performed.

## Historical and company research notes

- Live searches pass publication-date bounds and publisher IDs to NewsAPI. Choose Daily, Weekly or Monthly to group the actual fetched sample and export the period table. Empty periods mean no retrieved articles in this sample, not zero news overall. The result page contains at most the chosen 1–30 articles and is not a representative measure of coverage. Very long imported ranges show observed periods only.
- With the free Developer plan, NewsAPI historical access is approximately one month; use a supported plan for year-long live history, or upload historical metadata you previously saved. See [NewsAPI pricing](https://newsapi.org/pricing). No unsupported plan is bypassed.
- Company mode quotes the entered company name for an exact phrase match, then asks the model for company-focused evidence. It is not a financial valuation or investment recommendation. Alias variants and ambiguous company names may need alternate searches.
- English-language news retrieval and VADER sentiment are unchanged. The report language setting controls the AI claims and report headings, not the article source language.

## How to use

- Set research mode and AI model in the sidebar, then choose a theme from the **Topic explorer** directory or enter your own search. Open **Refine search** to set time window, custom dates, ordering and article count. Presets are 4 days, 1 week (7 days), 1 month (30 days), and 1 year (365 days), all inclusive of today in UTC. Click **Load publishers** to retrieve source choices. Empty selection means all sources. A one-year search needs historical access from NewsAPI; the free Developer plan only offers about one month of history.
- Enter a topic or company and click **Find reporting**. Date filters and sort order are passed directly to NewsAPI; the requested count is a result-page upper bound, so deduplication can return fewer.
- **Review & report:** view exact source excerpts, edit a claim if necessary, check its support and approve it. Download a Markdown or plain-text reviewed draft, or a JSON evidence record. The report becomes stale if approvals/claims are edited. Article retrieval remains available if AI generation fails, and you can retry on the same metadata with another model.
- **Articles:** search the retrieved sample and filter publishers, open original links, save individual articles or save all. Export visible articles as CSV.
- **Coverage & sentiment:** publisher counts, daily, weekly and monthly historical coverage (UTC), downloadable period table, and VADER wording sentiment (positive/neutral/negative) including an article-level score table. Toggle sentiment and coverage from the sidebar. These charts describe retrieved/imported metadata only, not total market/news volume or market direction.
- **Saved searches (under Extras):** Click **Save this search** in Review & report to archive its search settings, retrieved metadata and any current approved reviewed draft. Choose Markdown or plain text in the sidebar; the ↓ button immediately before × downloads that specific saved research without another API request. Select the search title to restore its settings; × removes it. Export/import all saved searches as JSON. Saving the same search again refreshes its snapshot, so save again after creating or editing a reviewed draft. Older settings-only JSON remains supported; rerun and save to include articles. Imported archived drafts never restore active review approvals.
- **Saved workspace:** save search settings and snapshots, reload filters for a fresh search, remove saved items, download individual searches, export/import JSON workspaces and article CSVs. Older evidence JSON records containing an articles list are supported. Imported claims are not carried over as approvals. To explore imported articles, set a research query, select up to 30 saved articles and click **Explore selected metadata** for offline charts or **Analyse selected with AI** for fresh AI selection. Live search filters do not apply to this selected snapshot.
- **How to use / Good to know:** explanations and limitations are available in the sidebar.
- **Language:** just below Good to know, choose English, Hindi or German for AI-generated claims and the human-reviewed report. Original headlines, excerpts, URLs, interface labels and NewsAPI retrieval language remain unchanged. Changing language does not change the current result automatically; use Generate claims in the selected language to rerun AI on the existing articles, resetting only current approvals. Saved research retains its report language.
- **Sports topics:** the Topic explorer includes general sports, football, cricket, tennis and athletics; each populates editable search keywords.

Saved articles/searches are session-scoped to avoid mixing data between cloud users. Download a workspace JSON to retain it locally and upload it next time. The JSON format is the preferred lossless interchange format. CSV contains metadata only and formula-like cell values are escaped for spreadsheet safety. Imports are limited to 5 MB, 500 articles and 100 searches; duplicate URLs and identical search settings are skipped.

## Evidence reliability

The model receives exact candidate excerpts (up to 20 words per excerpt). It returns article IDs, evidence IDs and claims; Python reconstructs the original quote from the selected ID and applies the original exact-substring, uniqueness and structure checks. A single corrective retry is allowed for invalid JSON or invalid IDs. Model-created quote text is never substituted. The static SystemMessage prevents the earlier literal-JSON-brace KeyError. The excerpts can be incomplete or omit context, so a matching quote is not proof of relevance or factual support. Human review is still required. Business/market implications remain explicitly unassessed in this version.

## Logging

`logs/news_research.log` is automatically created. The project logger uses its own console and rotating file handlers (5 MB, 3 backups) and does not propagate to the root logger, reducing duplicate log entries. No API keys or raw model responses are logged.

## Verification and next steps

52 automated offline tests passed in the build workspace, including date/source/sort mapping with a mocked NewsAPI client, candidate reconstruction, validation/retry, model mapping, workspace round-trips, malicious URL rejection, deduplication, chart input calculations and logging handler idempotence. Python compilation passed. Some import shims were needed because the build workspace could not install Streamlit/LangChain/NewsAPI; this is not a live provider or browser test. Run the tests again after installing dependencies in your real environment, then verify the dashboard with your existing credentials.

Suggested smoke test (after configuring authentication):
0. Verify signed-out access is blocked, approved sign-in opens the workspace, unapproved sign-in is denied, and Sign out returns to the login screen.
1. Run Fast + a topic from the Topic explorer (or a custom query), select 1 week, newest first.
2. Try most relevant and select sources; verify retrieved metadata dates/publishers.
3. Inspect charts, review one supported claim, create and download a reviewed draft.
4. Save an article and search; select .md and .txt in Extras and download the saved search using ↓. Run a different search and verify the original download still contains its original sources. Export saved searches JSON; restart Streamlit; import it and check the saved items and archives. Select Hindi or German and verify reviewed report headings and original evidence; select a sports theme to check its search keywords.
5. Try the Balanced and Alternative profiles. If Gemini is configured, try it explicitly.
6. Test an invalid query and verify no invalid claims are displayed.
7. Inspect logs/news_research.log.

Official references: https://newsapi.org/docs/endpoints/everything · https://newsapi.org/docs/endpoints/sources · https://console.groq.com/docs/models · https://docs.streamlit.io/
