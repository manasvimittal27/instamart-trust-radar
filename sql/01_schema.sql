DROP TABLE IF EXISTS reviews;

CREATE TABLE reviews (
    review_id              TEXT        NOT NULL,
    app                    TEXT        NOT NULL CHECK (app IN ('swiggy','instamart','blinkit','zepto')),
    rating                 SMALLINT    NOT NULL CHECK (rating BETWEEN 1 AND 5),
    content                TEXT,
    thumbs_up              INTEGER     DEFAULT 0,
    app_version            TEXT,
    review_created_version TEXT,
    reviewed_at            TIMESTAMP   NOT NULL,
    reply_content          TEXT,
    replied_at             TIMESTAMP,
    PRIMARY KEY (app, review_id)
);

CREATE INDEX idx_reviews_app_date ON reviews (app, reviewed_at);
