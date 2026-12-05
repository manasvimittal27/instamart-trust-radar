SELECT setseed(0.42);

DROP TABLE IF EXISTS tag_sample;
CREATE TABLE tag_sample AS
SELECT app, review_id
FROM (
  SELECT app, review_id,
         ROW_NUMBER() OVER (PARTITION BY app, DATE_TRUNC('week', reviewed_at)
                            ORDER BY random()) AS rn
  FROM reviews
  WHERE LENGTH(TRIM(content)) >= 10
    AND reviewed_at < '2026-11-30'
) s
WHERE rn <= 300;

ALTER TABLE tag_sample ADD PRIMARY KEY (app, review_id);

CREATE TABLE IF NOT EXISTS review_tags (
  app                  TEXT NOT NULL,
  review_id            TEXT NOT NULL,
  primary_theme        TEXT NOT NULL,
  secondary_themes     TEXT[],
  business_line        TEXT,
  churn_intent         BOOLEAN,
  competitor_mentioned TEXT,
  language             TEXT,
  model                TEXT,
  prompt_version       TEXT,
  tagged_at            TIMESTAMP DEFAULT now(),
  PRIMARY KEY (app, review_id)
);

SELECT app, COUNT(*) FROM tag_sample GROUP BY app ORDER BY app;
