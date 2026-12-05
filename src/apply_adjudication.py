import pandas as pd

PATH = "data/processed/gold_labeled.csv"

# review_id -> corrected theme, decided against the written v4 rules
CHANGES = {
    # clear labelling slips
    "b34f7fb7-7d26-461c-9335-4f4b948a68dd": "positive",            # good and timing perfect
    "ea4e184a-3223-4a41-b883-41610d5d9368": "delivery_problem",    # cheated, late, not delivered
    "68f9c755-6677-4274-b479-c085b4958f30": "positive",            # good service
    "2864db69-aa7b-413f-84a5-5b68ff3ce790": "food_item_quality",   # damaged products
    # root-cause rule
    "88088695-2351-424e-8826-a85254219598": "food_item_quality",   # coconut
    "38ea7574-f8ff-4c3a-bfb9-61a1995dcfc6": "food_item_quality",   # damaged/used product, reorder fees
    "6e9e502b-24b1-4fca-b905-bc02156327b7": "food_item_quality",   # defective, no refund
    "e8e8ab76-8dd0-45e0-a57d-cd98d0a5862e": "food_item_quality",   # nariyal pani kharab
    "55d235f2-c3f0-4b60-87c9-371c0216ca54": "food_item_quality",   # rotten vegetables + missing
    "513a75fc-5698-4d81-b305-afcf8953e71d": "missing_wrong_item",  # item not delivered, no refund
    "dd9cce8f-136b-4ef0-a68d-9522ac923f35": "missing_wrong_item",  # groceries not received
    # delivery rules
    "2557beb7-952d-4707-a116-b806109885eb": "delivery_problem",    # cannot cancel
    "1a874a26-9c36-44e2-9823-ccd149534f83": "delivery_problem",    # no change
    "35399746-5f2f-4fa3-a274-bc52592bef52": "delivery_problem",    # gunda delivery boy
    "dd74d319-9980-466a-b2e4-b1647a927f28": "delivery_problem",    # partners inappropriate
    # offers / cashback not honoured
    "855b1bfd-a420-4393-a649-016d09861898": "offer_not_honoured",  # no cashback
    "a08ca67b-1072-4c70-b0d2-ae2bb4858ae2": "offer_not_honoured",  # cashback never credited
    "57149bdd-f8ad-471a-9e1e-05d35b7c54ca": "offer_not_honoured",  # nothing received in rs 1
    "d62c3553-f03e-4f40-b088-c56553ab4cbe": "offer_not_honoured",  # rs 1 sale not delivered
    "95fa3dc3-2fe2-4e4f-8431-0209375390cc": "offer_not_honoured",  # soya chips removed
    "bb7c3d71-4332-4890-915c-65b7e256f854": "offer_not_honoured",  # deals not working
    "4a03cf4c-ac21-41aa-8be3-6bb36934d52c": "offer_not_honoured",  # Hindi rs 1 offer
    # other v4 definitions
    "1fb35bcb-4168-4fea-ac76-1378bd4e7377": "brand_public_event",  # ambulance thanks
    "a040b00b-06e5-47d7-9821-a814b1654dbf": "fees_pricing",        # dark patterns
    "52f62e8d-a717-4872-bce4-38f408a0e647": "neutral_or_unclear",  # suggestion about change
}

df = pd.read_csv(PATH, dtype=str)
if "changed" not in df.columns:
    df["changed"] = ""
df["changed"] = df["changed"].fillna("")

missing = set(CHANGES) - set(df["review_id"])
if missing:
    print("These IDs were not found - check the file:", missing)
    raise SystemExit

mask = df["review_id"].isin(CHANGES)
df.loc[mask, "my_theme"] = df.loc[mask, "review_id"].map(CHANGES)
df.loc[mask, "changed"] = "yes"
df.to_csv(PATH, index=False)

print(f"Updated {mask.sum()} rows")
print(df["my_theme"].value_counts())
