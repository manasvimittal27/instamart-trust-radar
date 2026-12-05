CREATE OR REPLACE VIEW analysis AS
SELECT r.app, r.review_id, r.rating, r.reviewed_at,
       DATE_TRUNC('week', r.reviewed_at)::date            AS week,
       CASE WHEN r.reviewed_at < '2026-07-11' THEN 'pre' ELSE 'post' END AS fssai_period,
       t.primary_theme, t.secondary_themes, t.business_line,
       t.churn_intent, t.competitor_mentioned, t.language,
       t.primary_theme NOT IN ('positive', 'neutral_or_unclear')          AS is_negative,
       'support_failure'    = ANY (t.secondary_themes || t.primary_theme) AS any_support,
       'refund_problem'     = ANY (t.secondary_themes || t.primary_theme) AS any_refund,
       'delivery_problem'   = ANY (t.secondary_themes || t.primary_theme) AS any_delivery,
       'food_item_quality'  = ANY (t.secondary_themes || t.primary_theme) AS any_quality,
       'offer_not_honoured' = ANY (t.secondary_themes || t.primary_theme) AS any_offer,
       'fees_pricing'       = ANY (t.secondary_themes || t.primary_theme) AS any_fees
FROM reviews r
JOIN review_tags t USING (app, review_id)
WHERE t.prompt_version = 'v4'; 
