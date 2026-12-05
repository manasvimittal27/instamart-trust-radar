# Instamart Trust Radar

**Where is Swiggy losing customer trust — food or Instamart, which problems, and when?**

An end-to-end analysis of ~367,000 Google Play reviews of Swiggy, Instamart, Blinkit and Zepto (June–December 2026), combining a SQL pipeline with a validated LLM classifier.

> Status: analysis complete. Next: Streamlit dashboard and an Instamart assistant built on Swiggy's MCP API.

---

## Why this project

In July 2026 India's food regulator (FSSAI) issued nine notices to Swiggy Instamart over complaints about expired and unsafe food and poor grievance redressal. This project asks what public customer feedback reveals about Swiggy's trust problems, benchmarked against its two biggest quick-commerce competitors.

## Data

| App | Reviews | Period |
|---|---|---|
| Swiggy (main app) | 78,369 | 1 Jun – 1 Dec 2026 |
| Instamart (standalone) | 38,961 | 1 Jun – 1 Dec 2026 |
| Blinkit | 210,000 | 30 Jun – 1 Dec 2026 |
| Zepto | 40,001 | 1 Jun – 1 Dec 2026 |
| **Total** | **367,331** | |

- Collected with `google-play-scraper` (English, India store), newest first, saved in 5,000-review checkpoints with retries and a request timeout.
- Usernames and profile images are dropped at collection time.
- Raw data is **not** committed to this repo (size, and it is user-written content); run the scraper to reproduce it.

## Pipeline

```
Play Store ──► scrape_playstore.py ──► data/raw/*.csv
                                            │
                                    load_reviews.py (COPY)
                                            ▼
                                   PostgreSQL: reviews
                                            │
                        02_sample.sql (stratified 300/app/week)
                                            ▼
                                   tag_sample (30,000)
                                            │
                   taxonomy.py + tag_reviews.py / Batch API (OpenAI)
                                            ▼
                                   review_tags ──► analysis
```

- **Reconciliation:** row counts match at every stage (raw CSVs → database: 367,331 = 367,331).
- **Schema:** primary key `(app, review_id)`, `CHECK` constraints on app and rating, index on `(app, reviewed_at)`.
- **Secrets:** database password in `~/.pgpass`, OpenAI key in `.env`; neither is in code or git.

## LLM classification

Each review gets one **primary theme** (the root problem that started the complaint), optional **secondary themes**, a **business line** (food delivery / quick commerce), **churn intent**, **competitor mentioned** and **language** (English / Hinglish / Hindi). Output is enforced with structured outputs (Pydantic), so labels are always from a fixed list.

**Themes (v4):** `food_item_quality`, `missing_wrong_item`, `support_failure`, `refund_problem`, `delivery_problem`, `fees_pricing`, `offer_not_honoured`, `app_payment_bug`, `brand_public_event`, `negative_unspecified`, `positive`, `neutral_or_unclear`.

**Sampling:** reviews under 10 characters are excluded from tagging (no classifiable content). A reproducible stratified sample of up to 300 reviews per app per week (30,000 total) gives equal precision for every week.

### Validation against human labels

200 reviews (50 per app, half of them 1–2★) were hand-labelled **blind** before seeing model output.

| Prompt | Exact accuracy | Lenient accuracy* | Cohen's kappa | Churn agreement |
|---|---|---|---|---|
| v3 (original labels) | 82.0% | 89.5% | 0.76 | 99.5% |
| **v4 (adjudicated labels)** | **91.0%** | **94.0%** | **0.88** | **100%** |

\* Lenient = the human label appears in the model's primary **or** secondary themes.

Per-theme F1 (v4) for the themes the analysis relies on most: `positive` 0.98, `food_item_quality` 0.96, `delivery_problem` 0.90, `fees_pricing` 0.90.

**How the prompt improved**
- **v1 → v2:** `positive_or_none` merged praise with angry-but-vague reviews ("worst app"), so it was split into `positive`, `negative_unspecified` and `neutral_or_unclear`.
- **v2 → v3:** added a root-cause rule for reviews with several problems; rude delivery partners → `delivery_problem`; `brand_public_event` covers positive and negative reactions.
- **v3 → v4:** new theme `offer_not_honoured` (₹1 deals removed at checkout, cashback never credited), which appeared in ~10% of complaints in the test set but was previously split across three themes.

**Caveats**
- After the first pass, gold labels were **adjudicated against the written guidelines**: 25 of 200 were revised (documented in `src/apply_adjudication.py` and a `changed` column; originals kept in `gold_labeled_original.csv`). Because disagreements guided which labels were reviewed, the v4 score is likely somewhat optimistic; a fresh blind holdout set would give an unbiased estimate.
- Per-theme scores for rare themes (`refund_problem`, n=2; `neutral_or_unclear`, n=5) are not reliable. Support and refund issues are therefore measured as **mentioned anywhere** (primary or secondary), not primary only.

## Key findings

**Headline: Instamart's retention risk is not product quality, speed or price, where it matches or beats Blinkit. It is what happens after an order goes wrong.**

| # | Finding | Evidence |
|---|---|---|
| 1 | Instamart matches or beats Blinkit on product quality (6.8% vs 6.8%), delivery (-1.5 pts) and fees (-1.7 pts) | Two-proportion z-tests, 29 Jun - 29 Nov 2026 |
| 2 | Instamart trails Blinkit on recovery: support failures +3.0 pts (95% CI +2.1 to +3.9), refunds +1.8, missing items +1.7 | All p < 0.001; robust to using negative reviews only; survives Bonferroni correction |
| 3 | Support failure is the strongest driver of churn intent (odds ratio 2.4), then refund problems (1.9); fees and offers have no effect | Logistic regression on negative reviews, controlling for app and other themes |
| 4 | Unhappy Instamart customers say they will leave twice as often as Blinkit's (14.5% vs 7.3%) | Churn-intent rate among negative reviews |
| 5 | Each extra 1% of Instamart monthly users retained is worth ~Rs 264-369 Cr a year in order value | Swiggy Q2 FY27 shareholder letter (14.8M MTU, Rs 6,594 Cr NOV per quarter) |
| 6 | Offer-not-honoured complaints have halved since June (6.5% to 3.3%) but remain 3-4x Blinkit's every month; they do not drive churn, so they are a trust and compliance risk | Monthly trend + regression |
| 7 | FSSAI's notices (11 Jul 2026) did not change ratings, quality complaints or growth | Difference-in-differences vs Zepto: -1.2 pts (95% CI -4.1 to +1.7); Q2 FY27 NOV +13.4% QoQ |

**Other observations**
- The main Swiggy app's complaints are overwhelmingly about food delivery (92% of negative reviews with an identifiable business line), led by delivery problems.
- A 23-25 July spike in the main Swiggy app's 1-star reviews (55% on 24 July vs ~27% normally) came from online boycott calls tied to a news event, not a change in service: an example of how outside events distort rating-based metrics.
- All four apps reply to 1-star reviews within minutes using templates, so public replies do not measure complaint handling.

**Deliverables:** one-page memo (link in profile / on request), analysis notebook `notebooks/01_analysis.ipynb`, charts in `reports/`.

## Limitations

- Reviews are self-selected and influenced by when each app prompts for ratings; comparisons use percentages and competitor benchmarks rather than raw counts.
- English-language reviews only (`lang="en"`), though many are Hinglish.
- Blinkit coverage starts 30 June (collection limit); Zepto serves as a full-period control.
- Reviews say nothing about order volumes; any business-impact estimate will state its assumptions.

## Repository structure

```
src/
  scrape_playstore.py    collect reviews (per app, checkpointed)
  check_raw.py           row counts, date ranges, rating mix
  load_reviews.py        bulk-load CSVs into PostgreSQL (idempotent)
  taxonomy.py            themes, output schema and prompt (single source of truth)
  tag_reviews.py         tag reviews one by one (pilot / gold set)
  evaluate.py            accuracy, kappa, per-theme report, confusion matrix
  apply_adjudication.py  documented corrections to gold labels
  batch_prepare.py       build OpenAI Batch API request files
  batch_submit.py        upload and start batches
  batch_collect.py       check status, save results to review_tags
notebooks/
  01_analysis.ipynb      core analysis, tests, regression, charts
sql/
  01_schema.sql          reviews table
  02_sample.sql          stratified sample + review_tags table
  03_gold.sql            gold-set sample for human labelling
  04_analysis_view.sql   analysis view with 'mentioned anywhere' flags
```

## Reproduce

```bash
python -m venv .venv && source .venv/bin/activate
python -m pip install google-play-scraper pandas "psycopg[binary]" openai pydantic python-dotenv scikit-learn
python src/scrape_playstore.py instamart        # repeat for swiggy, blinkit, zepto
createdb instamart_trust
psql -d instamart_trust -f sql/01_schema.sql
python src/load_reviews.py
psql -d instamart_trust -f sql/02_sample.sql
# .env needs OPENAI_API_KEY and OPENAI_MODEL
python src/tag_reviews.py gold && python src/evaluate.py
```

## Roadmap

- [x] Data collection and PostgreSQL pipeline
- [x] Exploratory analysis and anomaly root-cause
- [x] LLM classifier validated against human labels
- [x] Tag full 30k sample (OpenAI Batch API, 0 failures)
- [x] Theme shares by app, significance tests, churn drivers, FSSAI difference-in-differences, food vs Instamart
- [x] Value of retention (with stated assumptions)
- [x] One-page memo
- [ ] Streamlit dashboard
- [ ] Part B: Instamart assistant on Swiggy's MCP API
