"""Turn bank statement text into a readable name and a likely category.

Everything runs here on the server from a fixed word list and the person's own
past entries. Statement text is never sent to another service.
"""
import re

# First match wins, so put the specific name before the general one.
_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    ("Groceries", ("instamart", "zepto", "blinkit", "grofers", "bigbasket", "big basket", "bbnow", "dmart",
                   "avenue supermart", "jiomart", "reliance fresh", "reliance smart", "more retail",
                   "spencer", "nature basket", "country delight", "milkbasket", "kirana", "supermarket",
                   "provision", "vegetable", "dairy", "amul", "mother dairy", "nandini")),
    ("Food & Drink", ("swiggy", "zomato", "dominos", "domino's", "pizza", "mcdonald", "burger", "kfc",
                      "starbucks", "cafe", "coffee", "chaayos", "chai", "tea stall", "restaurant", "bakery",
                      "biryani", "eatclub", "eatsure", "dhaba", "sweets", "juice", "food")),
    ("EMI & Loans", ("emi", "loan", "bajaj fin", "hdb fin", "home credit", "muthoot", "manappuram", "nach",
                     "credit card", "cred club", "cred.club", "billdesk card", "cc payment")),
    ("Insurance", ("insurance", "lic of india", "licindia", "policybazaar", "acko", "digit gen",
                   "star health", "hdfc ergo", "premium")),
    ("Savings", ("zerodha", "groww", "kuvera", "coin by", "mutual fund", "bse star", "iccl", "indian clearing",
                 "ppf", "nps", "sip ", "recurring deposit", "fixed deposit", "smallcase", "indmoney", "upstox")),
    ("Transport", ("uber", "ola ", "olacabs", "ani technologies", "rapido", "namma yatri", "metro", "dmrc",
                   "bmtc", "petrol", "diesel", "fuel", "indian oil", "indianoil", "iocl", "hpcl", "bpcl",
                   "bharat petro", "hindustan petro", "shell", "fastag", "parking", "auto ")),
    ("Travel", ("irctc", "indian railway", "makemytrip", "goibibo", "cleartrip", "ixigo", "redbus", "indigo",
                "interglobe", "air india", "akasa", "oyo", "airbnb", "booking.com", "hotel", "yatra")),
    ("Housing & Bills", ("rent", "electricity", "bescom", "tata power", "adani elec", "msedcl", "bses", "torrent power",
                         "gas", "indane", "airtel", "jio", "vodafone", "vi prepaid", "bsnl", "act fibernet",
                         "hathway", "broadband", "recharge", "water", "maintenance", "society", "nobroker",
                         "mygate", "tata play", "dth", "urban company", "urbanclap")),
    ("Health", ("pharm", "medic", "apollo", "1mg", "netmeds", "practo", "hospital", "clinic", "diagnos",
                "lal path", "dental", "cult.fit", "curefit", "gym")),
    ("Entertainment", ("netflix", "hotstar", "prime video", "spotify", "youtube", "sonyliv", "zee5",
                       "bookmyshow", "pvr", "inox", "jiosaavn", "gaana", "google play", "steam")),
    ("Shopping", ("amazon", "flipkart", "myntra", "ajio", "meesho", "nykaa", "tatacliq", "croma",
                  "reliance digital", "decathlon", "ikea", "lenskart", "snapdeal", "firstcry", "westside",
                  "zudio", "lifestyle", "shoppers stop", "titan", "tanishq")),
    ("Education", ("school", "college", "university", "tuition", "byju", "unacademy", "udemy", "coursera",
                   "physicswallah", "vedantu", "fees")),
    ("Personal Care", ("salon", "parlour", "spa ", "barber", "naturals", "lakme")),
    ("Gifts & Donations", ("temple", "donation", "trust", "giveindia", "ketto", "milaap")),
]
_INCOME_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    ("Salary", ("salary", "sal cr", "payroll", "stipend")),
    ("Investment Returns", ("interest", "int.pd", "int pd", "dividend", "redemption", "int.credit")),
]

# Words people type themselves. Kept apart so that bank text is not matched against them.
_EVERYDAY: list[tuple[str, tuple[str, ...]]] = [
    ("Groceries", ("milk", "doodh", "sabzi", "sabji", "veggies", "fruit", "atta", "rice", "eggs", "bread", "ration",
                   "grocery", "groceries", "oil")),
    ("Food & Drink", ("tea", "lunch", "dinner", "breakfast", "snack", "nashta", "samosa", "dosa", "momo", "beer",
                      "ice cream", "tiffin")),
    ("Transport", ("cab", "taxi", "bus", "rickshaw", "riksha", "toll", "ola")),
    ("Travel", ("train", "flight")),
    ("Housing & Bills", ("maid", "bai", "cook", "driver", "bijli", "wifi", "mobile bill", "phone bill", "dhobi")),
    ("Health", ("doctor", "dawai", "tablet", "blood test")),
    ("Entertainment", ("movie", "game", "concert")),
    ("Shopping", ("clothes", "shoes", "kurta", "saree")),
    ("Personal Care", ("haircut", "facial")),
    ("Family", ("mummy", "papa", "parents", "kids", "ghar bheja")),
    ("Gifts & Donations", ("gift", "shagun", "mandir")),
    ("EMI & Loans", ("instalment", "installment")),
]

_JUNK = {
    "upi", "dr", "cr", "p2m", "p2a", "neft", "imps", "rtgs", "pos", "ach", "nach", "ecom", "vps", "mb", "ib",
    "payment", "paid", "pay", "to", "by", "from", "via", "transfer", "debit", "credit", "ref", "no", "na",
    "sent", "using", "collect", "request", "p2v", "me", "tpt", "inb", "wdl", "tfr", "dep", "india", "ltd",
    "limited", "pvt", "private", "null", "oid", "txn", "bank", "hdfc", "icici", "sbi", "sbin", "axis", "utib",
    "kotak", "kkbk", "yes", "yesb", "yespay", "paytm", "ptm", "okaxis", "oksbi", "okhdfcbank", "okicici", "ybl",
    "ibl", "axl", "apl", "upiintent", "upi intent", "phonepe", "gpay", "bharatpe", "barb", "pnb", "punb", "cnrb",
}


def clean_note(raw: str) -> str:
    """'UPI/DR/111629929187/SAGARS/HDFC/...' becomes 'Sagars'. Falls back to the text as given."""
    raw = re.sub(r"\s+", " ", raw or "").strip()
    if raw.lower() == "nan":
        return ""
    if not re.match(r"(?i)^(by |to )?(transfer.{0,8})?(upi|imps|neft|rtgs|pos|ach|nach|ecom|vps|mb|ib)\b", raw):
        return raw[:120]
    for part in re.split(r"[/|:\-*]+", raw):
        part = part.split("@")[0]
        words = [
            w for w in re.split(r"[\s._]+", part)
            if w and not re.search(r"\d{3,}", w) and w.lower() not in _JUNK
            and not re.fullmatch(r"(?i)[a-z]{4}0[a-z0-9]*", w)
        ]
        name = " ".join(words)
        if len(re.sub(r"[^A-Za-z]", "", name)) >= 3:
            return name.title()[:120]
    return raw[:120]


def _find(text: str, table) -> str | None:
    padded = " " + re.sub(r"[^a-z0-9.&' ]+", " ", text.lower()) + " "
    for category, words in table:
        for word in words:
            # Short words must stand alone: "emi" is not in "premium", "gas" is not in "gastro"
            if (" " + word.strip() + " " in padded) if len(word.strip()) <= 4 else (word in padded):
                return category
    return None


def suggest_one(note: str, kind: str, categories: list[dict], history: list[dict]) -> dict:
    """The category for a line the person typed, such as 'auto to station'."""
    row = suggest([{"txn_date": "", "type": kind, "amount": 0, "note": note}], categories, history, {})[0]
    if row["category_from"] == "none" and kind == "expense":
        name = _find(note, _EVERYDAY)
        match = next((c["id"] for c in categories if c["name"] == name), None)
        if match:
            return {"category_id": match, "category_from": "name"}
    return {"category_id": row["category_id"], "category_from": row["category_from"]}


def suggest(rows: list[dict], categories: list[dict], history: list[dict], existing: dict) -> list[dict]:
    """Fill in a clean note, a category and a possible-repeat flag for each parsed row.

    history: past (note, type, category_id) with the most used last.
    existing: how many entries already exist per (date, type, amount).
    """
    by_name = {c["name"]: c["id"] for c in categories}
    learned = {((h["note"] or "").strip().lower(), h["type"]): h["category_id"] for h in history}
    left = dict(existing)
    out = []
    for r in rows:
        note = clean_note(r["note"])
        amount = round(float(r["amount"]), 2)
        category_id, source = learned.get((note.lower(), r["type"])), "you"
        if not category_id or not note:
            table = _INCOME_KEYWORDS if r["type"] == "income" else _KEYWORDS
            name = _find(note + " " + r["note"], table)
            category_id, source = by_name.get(name or ""), "name"
        if not category_id:
            category_id, source = by_name["Other"], "none"
        key = (r["txn_date"], r["type"], amount)
        repeat = left.get(key, 0) > 0
        if repeat:
            left[key] -= 1
        out.append({
            "txn_date": r["txn_date"], "type": r["type"], "amount": amount, "note": note,
            "category_id": category_id, "category_from": source, "repeat": repeat,
        })
    return out
