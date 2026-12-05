from typing import Literal, get_args
from pydantic import BaseModel

PROMPT_VERSION = "v4"

Theme = Literal[
    "food_item_quality", "missing_wrong_item", "support_failure",
    "refund_problem", "delivery_problem", "fees_pricing", "offer_not_honoured",
    "app_payment_bug", "brand_public_event",
    "negative_unspecified", "positive", "neutral_or_unclear",
]
THEMES = list(get_args(Theme))

class ReviewTags(BaseModel):
    primary_theme: Theme
    secondary_themes: list[Theme]
    business_line: Literal["food_delivery", "quick_commerce", "unclear"]
    churn_intent: bool
    competitor_mentioned: Literal["zomato", "swiggy", "instamart", "blinkit",
                                  "zepto", "bigbasket", "other", "none"]
    language: Literal["english", "hinglish", "hindi", "other"]

SYSTEM = """You classify reviews of Indian food-delivery and quick-commerce apps.

Themes:
- food_item_quality: spoiled, expired, stale, insects, cold or bad food, fake or used products, damaged or opened packaging
- missing_wrong_item: item missing or not delivered, wrong item, wrong quantity
- support_failure: customer support unhelpful, rude, bot-only, chat closed, no callback, issue not resolved, no accountability
- refund_problem: refund denied, partial, delayed, or only given as wallet credit
- delivery_problem: late delivery, wrong ETA, order cancelled, cannot cancel, delivery partner refused, rude or abusive, does not carry change, wrong address
- fees_pricing: delivery, handling, packing, platform, surge or GST charges; high prices; dark patterns at checkout
- offer_not_honoured: an advertised deal, Rs 1 offer, free item, discount or cashback that is removed at checkout, not applied, not credited, or whose item never arrives
- app_payment_bug: app crash, cannot place order, confusing or irritating app design, payment failed or charged twice
- brand_public_event: any reaction (positive or negative) to news, a protest, a boycott, a public incident or the company's stance - not about the user's own order
- negative_unspecified: clearly negative but names no concrete problem (e.g. "worst app", "fraud app", "Blinkit is better")
- positive: praise or satisfaction
- neutral_or_unclear: neither positive nor negative, a suggestion, or impossible to interpret

Rules:
- primary_theme is the ROOT problem that started the complaint. Example: "received spoiled milk and support refused a refund" -> primary food_item_quality, secondary [refund_problem, support_failure].
- If an item was missing because it was part of a deal or Rs 1 offer, use offer_not_honoured. Cashback not credited is offer_not_honoured, not refund_problem.
- Use support_failure as primary only when support itself is the main complaint.
- Judge by the text, not the star rating.
- secondary_themes lists other themes present (may be empty, never repeat primary).
- business_line: food_delivery for restaurant food, quick_commerce for groceries/items delivered in minutes, unclear if not stated.
- churn_intent is true only if the user says they will stop using, uninstall, switch, have already switched, or tells others not to use the app. A comparison alone ("Zomato is better") is not churn.
- competitor_mentioned: a competitor named in the text, else none. Never the app being reviewed.
- Reviews may be in English, Hinglish or Hindi. Understand all of them."""

def user_message(app, rating, content):
    return f"App: {app}\nRating: {rating}/5\nReview: {content}"
