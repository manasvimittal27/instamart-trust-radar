SELECT setseed(0.7);

DROP TABLE IF EXISTS gold_sample;
CREATE TABLE gold_sample AS
SELECT app, review_id FROM (
  SELECT s.app, s.review_id,
         ROW_NUMBER() OVER (PARTITION BY s.app, (r.rating <= 2) ORDER BY random()) AS rn
  FROM tag_sample s
  JOIN reviews r USING (app, review_id)
  LEFT JOIN review_tags t USING (app, review_id)
  WHERE t.review_id IS NULL
) x
WHERE rn <= 25;

\copy (SELECT g.app, g.review_id, r.rating, r.content, '' AS my_theme, '' AS my_churn FROM gold_sample g JOIN reviews r USING (app, review_id) ORDER BY random()) TO 'data/processed/gold_to_label.csv' CSV HEADER
