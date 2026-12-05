# Instamart Trust Radar

**Where is Swiggy losing customer trust — food or Instamart, which problems, and when?**

An end-to-end analysis of ~367,000 Google Play reviews of Swiggy, Instamart, Blinkit and Zepto (June–December 2026), combining a SQL pipeline with a validated LLM classifier.

> Status: work in progress — data pipeline and classifier complete; full tagging and core analysis underway.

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

## Findings so far

1. **Over the whole period, the standalone Instamart app rates about the same as Blinkit** (16.4% vs 15.2% 1-star). Zepto is highest (37.1%), partly because its reviewers write longer, more deliberate reviews (only 30% are under 10 characters, vs 43–50% for the others) — a review-prompting bias.
2. **FSSAI's notices on 11 July 2026 did not move Instamart's public ratings**, which stayed at 15–18% 1-star before and after; Blinkit (control) was also flat.
3. **The main Swiggy app had a sharp spike on 23–25 July** (55% 1-star on 24 July vs ~27% normally). Word-lift analysis ("students" ×82, "shame" ×17) and news dating traced it to online boycott calls during protests at Jantar Mantar, Delhi. Estimated **~520 excess 1-star reviews in three days**; most longer reviews in that window still described real service problems. Blinkit and Instamart did not spike.
4. **Public review replies do not measure complaint handling.** All four apps reply to 1-star reviews within minutes (median 0–12 min), mostly with templates.
5. **Emerging theme:** many complaints are about what happens *after* something goes wrong — support bots, chats closed without resolution, refunds far below the loss.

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
sql/
  01_schema.sql          reviews table
  02_sample.sql          stratified sample + review_tags table
  03_gold.sql            gold-set sample for human labelling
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
- [ ] Tag full 30k sample (Batch API)
- [ ] Theme shares by app; FSSAI before/after with competitor controls; churn drivers; food vs Instamart
- [ ] Order value at risk (with stated assumptions)
- [ ] One-page memo + Streamlit dashboard
- [ ] Part B: Instamart assistant on Swiggy's MCP API
