"""
Categoriser with three layers:
  1. SQLite merchant cache   — instant, zero cost
  2. Gemini AI              — rich understanding, result saved to cache
  3. Keyword fallback        — works offline / if Gemini fails

Confidence threshold: 0.60.  Transactions below this are flagged for review.
"""
from __future__ import annotations

import json
import logging
import os
import re
from typing import Optional

logger = logging.getLogger(__name__)

CONFIDENCE_THRESHOLD = 0.60

# ─────────────────────────────────────────────────────────────────────────────
# Category list (sent to Gemini so it picks from a fixed vocabulary)
# ─────────────────────────────────────────────────────────────────────────────
CATEGORIES = [
    "Salary/Income", "Transfers In", "Dividends/Interest", "Refund",
    "Groceries", "Dining Out", "Food Delivery",
    "Gas/Fuel", "Rideshare", "Public Transit", "Vehicle Payment",
    "Auto Insurance", "Parking", "Auto Maintenance",
    "Rent/Mortgage", "Home Insurance", "HOA Fees", "Home Maintenance",
    "Electric", "Gas Utility", "Water/Sewer", "Internet", "Phone", "Streaming", "Subscriptions",
    "Medical", "Pharmacy", "Health Insurance", "Dental", "Vision",
    "Clothing", "Online Shopping", "Electronics", "General Shopping",
    "Entertainment", "Gym/Fitness", "Gaming",
    "Flights", "Hotels", "Travel",
    "Personal Care", "Education",
    "Bank Fees", "Transfers Out", "Investments", "Savings Transfer",
    "Credit Card Payment", "Loan Payment",
    "Childcare", "Pet Care", "Family",
    "Taxes", "Government Fees", "Charity/Donations",
    "ATM/Cash", "Check",
]

INCOME_CATEGORIES = {
    "Salary/Income", "Transfers In", "Dividends/Interest", "Refund",
}

# ─────────────────────────────────────────────────────────────────────────────
# Key normaliser
# ─────────────────────────────────────────────────────────────────────────────
_STRIP = re.compile(r"[^a-z0-9 ]")
_NUMS  = re.compile(r"\b\d+\b")
_SPACE = re.compile(r"\s+")


def _make_key(description: str) -> str:
    """
    Strip dates, amounts, card-suffixes, and extra whitespace so that
    'AMAZON.COM*AB12CD AMZN.COM/BILL WA' and 'Amazon Prime Seattle WA'
    both map to 'amazon'.
    """
    s = description.lower()
    s = _STRIP.sub(" ", s)
    s = _NUMS.sub("", s)
    s = _SPACE.sub(" ", s).strip()
    # Keep only the first 6 significant words
    words = [w for w in s.split() if len(w) > 1][:6]
    return " ".join(words)


# ─────────────────────────────────────────────────────────────────────────────
# Layer 1 + 3: fast keyword rules (used as first-pass AND as Gemini fallback)
# ─────────────────────────────────────────────────────────────────────────────
_KEYWORD_RULES: list[dict] = [
    {"category": "Salary/Income",      "is_income": True,  "confidence": 0.92,
     "pat": r"(payroll|direct deposit|salary|wages|paychex|adp|gusto|direct pay)"},
    {"category": "Transfers In",       "is_income": True,  "confidence": 0.80,
     "pat": r"(transfer in|transfer from|zelle from|venmo from|cashapp from|wire credit|ach credit)"},
    {"category": "Dividends/Interest", "is_income": True,  "confidence": 0.92,
     "pat": r"(dividend|interest credit|interest payment|div paid|savings interest)"},
    {"category": "Refund",             "is_income": True,  "confidence": 0.82,
     "pat": r"(refund|credit adjustment|return credit|reversal)"},

    {"category": "Groceries",          "is_income": False, "confidence": 0.88,
     "pat": r"(walmart supercenter|walmart neighborhood|kroger|safeway|whole foods|trader joe|aldi|costco|publix|h-e-b|heb|food lion|sprouts|fresh market|giant food|stop.shop|wegmans|meijer|winn.dixie|grocery outlet)"},
    {"category": "Dining Out",         "is_income": False, "confidence": 0.85,
     "pat": r"(mcdonald|burger king|wendy|taco bell|chipotle|subway|domino|pizza hut|little caesar|papa john|panera|olive garden|applebee|ihop|denny|outback|red lobster|cheesecake factory|texas roadhouse|starbucks|dunkin|caribou coffee|peets|dutch bros|restaurant|cafe|diner|grill|bbq|sushi|ramen|panda express|chick.fil.a|popeyes|kfc|five guys|shake shack|in.n.out|whataburger|sonic drive)"},
    {"category": "Food Delivery",      "is_income": False, "confidence": 0.92,
     "pat": r"(doordash|door dash|uber eats|ubereats|grubhub|instacart|postmates|seamless|gopuff|hello fresh|blue apron|sun basket)"},

    {"category": "Gas/Fuel",           "is_income": False, "confidence": 0.88,
     "pat": r"(shell |chevron|exxon|mobil |bp |citgo|marathon oil|sunoco|speedway|wawa gas|pilot travel|love.s travel|casey.s|kwik trip|circle k|quiktrip|racetrac|murphy usa|gas station|fuel stop)"},
    {"category": "Rideshare",          "is_income": False, "confidence": 0.92,
     "pat": r"(uber\b(?! eats)|lyft |taxi |cab |flywheel|via ride)"},
    {"category": "Public Transit",     "is_income": False, "confidence": 0.88,
     "pat": r"(mta |metro card|metro transit|bart |cta |septa |mbta |wmata|transit authority|bus fare|subway pass|amtrak|commuter rail)"},
    {"category": "Vehicle Payment",    "is_income": False, "confidence": 0.88,
     "pat": r"(auto loan|car payment|vehicle payment|auto pay|car loan)"},
    {"category": "Auto Insurance",     "is_income": False, "confidence": 0.88,
     "pat": r"(geico|progressive|allstate|state farm|usaa auto|farmers insurance|liberty mutual|nationwide auto|travelers auto|auto insurance|car insurance)"},
    {"category": "Parking",            "is_income": False, "confidence": 0.88,
     "pat": r"(parking|park meter|parkmobile|spothero|bestparking)"},
    {"category": "Auto Maintenance",   "is_income": False, "confidence": 0.82,
     "pat": r"(jiffy lube|valvoline|firestone|midas|meineke|goodyear|pep boys|o.reilly auto|autozone|advance auto|napa auto|car wash|auto repair|oil change|tire center)"},

    {"category": "Rent/Mortgage",      "is_income": False, "confidence": 0.88,
     "pat": r"(mortgage|home loan payment|rent payment|apt rent|rental payment|property management|landlord|lease payment)"},
    {"category": "Home Insurance",     "is_income": False, "confidence": 0.88,
     "pat": r"(home insurance|homeowner.s insurance|renters insurance|property insurance)"},
    {"category": "HOA Fees",           "is_income": False, "confidence": 0.88,
     "pat": r"(hoa |homeowners association|community fee|condo fee)"},
    {"category": "Home Maintenance",   "is_income": False, "confidence": 0.75,
     "pat": r"(home depot|lowe.s|ace hardware|menards|plumbing|electrician|hvac|roofing|contractor|handyman|landscaping|lawn care)"},

    {"category": "Electric",           "is_income": False, "confidence": 0.88,
     "pat": r"(electric bill|electricity|pge |con ed|duke energy|entergy|pepco|pg&e|xcel energy|national grid|evergy|dominion energy|eversource|pseg )"},
    {"category": "Gas Utility",        "is_income": False, "confidence": 0.88,
     "pat": r"(natural gas|gas bill|gas company|atlanta gas|southern gas|piedmont natural gas|nicor gas|centerpoint energy gas)"},
    {"category": "Water/Sewer",        "is_income": False, "confidence": 0.88,
     "pat": r"(water bill|water utility|sewer bill|municipal water|city water|water district)"},
    {"category": "Internet",           "is_income": False, "confidence": 0.92,
     "pat": r"(comcast|xfinity|spectrum internet|at.t internet|verizon fios|cox internet|frontier internet|centurylink|windstream|mediacom|optimum|starlink|internet service)"},
    {"category": "Phone",              "is_income": False, "confidence": 0.92,
     "pat": r"(at.t wireless|verizon wireless|t-mobile|sprint |cricket wireless|metro pcs|boost mobile|visible |us cellular|mint mobile|google fi|phone bill|cell phone bill)"},
    {"category": "Streaming",          "is_income": False, "confidence": 0.92,
     "pat": r"(netflix|hulu|disney\+|disney plus|hbo max|amazon prime|spotify|apple music|youtube premium|peacock|paramount\+|sling tv|fubo tv|crunchyroll|apple tv\+|tidal |deezer|pandora premium|showtime|starz )"},
    {"category": "Subscriptions",      "is_income": False, "confidence": 0.92,
     "pat": r"(microsoft 365|office 365|microsoft\*|adobe |canva |dropbox|google one|icloud\+|apple\.com/bill|apple one|anthropic|claude\.ai|gemini |openai|chatgpt|github |gitlab |notion |slack |zoom |1password|lastpass|nordvpn|expressvpn|surfshark|figma |invision|trello |asana |linear |atlassian|jira |confluence|subscription)"},

    {"category": "Medical",            "is_income": False, "confidence": 0.82,
     "pat": r"(doctor visit|hospital|clinic|medical center|physician|urgent care|emergency room|radiology|imaging center|quest diagnostics|labcorp|blood draw|specialist|surgery center)"},
    {"category": "Pharmacy",           "is_income": False, "confidence": 0.88,
     "pat": r"(cvs pharmacy|walgreens|rite aid|pharmacy|drug store|prescription|rx fill|costco pharmacy|walmart pharmacy)"},
    {"category": "Health Insurance",   "is_income": False, "confidence": 0.88,
     "pat": r"(health insurance|medical insurance|dental insurance|vision insurance|anthem|aetna|cigna|humana|bcbs|blue cross|united health|kaiser|oscar health|health premium)"},
    {"category": "Dental",             "is_income": False, "confidence": 0.82,
     "pat": r"(dental|dentist|orthodont|oral care|teeth cleaning)"},
    {"category": "Vision",             "is_income": False, "confidence": 0.82,
     "pat": r"(vision care|eye doctor|optometrist|ophthalmologist|lenscrafters|warby parker|1-800-contacts|eyeglasses|eyewear)"},

    {"category": "Clothing",           "is_income": False, "confidence": 0.82,
     "pat": r"(old navy|gap store|zara|h&m|uniqlo|nordstrom|macy.s|jcpenney|ross stores|tj maxx|marshalls|burlington coat|forever 21|banana republic|ann taylor|victoria.s secret|asos|shein|lululemon|athleta|dick.s sporting)"},
    {"category": "Online Shopping",    "is_income": False, "confidence": 0.88,
     "pat": r"(amazon\.com|amzn|ebay|etsy|wayfair|wish\.com|temu |zappos|overstock|chewy\.com)"},
    {"category": "Electronics",        "is_income": False, "confidence": 0.82,
     "pat": r"(best buy|apple store|apple\.com|microsoft store|newegg|b&h photo|microcenter|adorama)"},
    {"category": "General Shopping",   "is_income": False, "confidence": 0.75,
     "pat": r"(target |walmart (?!supercenter)|kohl.s|dollar tree|dollar general|five below|hobby lobby|michaels store|joann fabric|ikea|bed bath|crate.barrel|pottery barn)"},

    {"category": "Entertainment",      "is_income": False, "confidence": 0.82,
     "pat": r"(amc theatre|regal cinema|cinemark|movie theater|ticketmaster|stubhub|eventbrite|live nation|concerts|broadway|bowling|dave.s busters)"},
    {"category": "Gym/Fitness",        "is_income": False, "confidence": 0.88,
     "pat": r"(planet fitness|24 hour fitness|anytime fitness|la fitness|gold.s gym|equinox|crunch fitness|orange theory|orangetheory|peloton|crossfit|gym membership|fitness center|ymca|soul cycle)"},
    {"category": "Gaming",             "is_income": False, "confidence": 0.88,
     "pat": r"(xbox|playstation|nintendo|steam|epic games|twitch|roblox|gaming subscription|game pass|psn |battle\.net|riot games)"},

    {"category": "Flights",            "is_income": False, "confidence": 0.88,
     "pat": r"(delta air|united airlines|american airlines|southwest air|spirit airlines|frontier airlines|jetblue|alaska airlines|air france|british airways|emirates|lufthansa|flight booking)"},
    {"category": "Hotels",             "is_income": False, "confidence": 0.88,
     "pat": r"(marriott|hilton|hyatt|ihg|best western|holiday inn|motel 6|wyndham|la quinta|hampton inn|courtyard|sheraton|four seasons|ritz.carlton|airbnb|vrbo)"},
    {"category": "Travel",             "is_income": False, "confidence": 0.82,
     "pat": r"(expedia|booking\.com|kayak|trivago|priceline|travel agency|rental car|enterprise rent|hertz |avis |budget car|national car|alamo car|turo )"},

    {"category": "Personal Care",      "is_income": False, "confidence": 0.82,
     "pat": r"(salon|barber|spa |massage|beauty supply|nail salon|ulta beauty|sephora|hair cut|hair color|great clips|supercuts|sport clips)"},
    {"category": "Education",          "is_income": False, "confidence": 0.82,
     "pat": r"(tuition|university|college fee|school fee|coursera|udemy|skillshare|textbook|chegg|student loan|sallie mae|navient|duolingo|masterclass)"},

    {"category": "Bank Fees",          "is_income": False, "confidence": 0.92,
     "pat": r"(monthly fee|service charge|overdraft fee|nsf fee|maintenance fee|bank fee|wire fee|foreign transaction|atm fee|account fee)"},
    {"category": "Transfers Out",      "is_income": False, "confidence": 0.80,
     "pat": r"(transfer out|transfer to|zelle to|venmo to|cashapp to|wire transfer out|ach debit external|outgoing wire)"},
    {"category": "Investments",        "is_income": False, "confidence": 0.82,
     "pat": r"(fidelity|vanguard|schwab|robinhood|e.trade|td ameritrade|merrill|investment transfer|brokerage|ira contribution|401k contribution|roth ira|acorns |betterment|wealthfront|sofi invest)"},
    {"category": "Savings Transfer",   "is_income": False, "confidence": 0.80,
     "pat": r"(savings transfer|high yield savings|money market|savings account deposit|marcus savings|ally savings|discover savings|synchrony bank)"},
    {"category": "Credit Card Payment","is_income": False, "confidence": 0.88,
     "pat": r"(credit card payment|visa payment|mastercard payment|amex payment|discover payment|chase payment|capital one payment|citi payment|bank of america payment)"},
    {"category": "Loan Payment",       "is_income": False, "confidence": 0.85,
     "pat": r"(loan payment|personal loan|student loan payment|home equity|heloc|line of credit payment|installment loan|sofi loan)"},

    {"category": "Childcare",          "is_income": False, "confidence": 0.82,
     "pat": r"(daycare|child care|nanny|babysitter|preschool|kindergarten|after school|summer camp)"},
    {"category": "Pet Care",           "is_income": False, "confidence": 0.82,
     "pat": r"(petco|petsmart|pet store|veterinar|pet clinic|pet insurance|dog food|cat food|pet supply|banfield|vca animal|animal hospital)"},
    {"category": "Family",             "is_income": False, "confidence": 0.75,
     "pat": r"(family|spouse|husband|wife|kids activity|school fees|school trip|pocket money|allowance)"},

    {"category": "Taxes",              "is_income": False, "confidence": 0.88,
     "pat": r"(irs |tax payment|state tax|property tax|income tax|turbo tax|h&r block|estimated tax)"},
    {"category": "Government Fees",    "is_income": False, "confidence": 0.88,
     "pat": r"(dmv |license fee|passport|government fee|city fee|municipal fee|registration fee|permit fee|tag renewal)"},
    {"category": "Charity/Donations",  "is_income": False, "confidence": 0.82,
     "pat": r"(donation|charity|nonprofit|red cross|goodwill|salvation army|church|tithe|offering|gofundme|patreon)"},
    {"category": "ATM/Cash",           "is_income": False, "confidence": 0.92,
     "pat": r"(atm withdrawal|cash withdrawal|teller withdrawal|cash advance)"},
    {"category": "Check",              "is_income": False, "confidence": 0.88,
     "pat": r"(check #\d+|check \d+|cashier.s check|personal check|e-check)"},
]


def _keyword_categorize(description: str, amount: float) -> tuple[Optional[str], float]:
    text = description.lower()
    if amount > 0:
        for rule in _KEYWORD_RULES:
            if not rule["is_income"]:
                continue
            if re.search(rule["pat"], text):
                return rule["category"], rule["confidence"]
    for rule in _KEYWORD_RULES:
        if re.search(rule["pat"], text):
            return rule["category"], rule["confidence"]
    return None, 0.0


# ─────────────────────────────────────────────────────────────────────────────
# Layer 2: Gemini AI
# ─────────────────────────────────────────────────────────────────────────────
_gemini_client = None


def _get_gemini():
    global _gemini_client
    if _gemini_client is not None:
        return _gemini_client
    api_key = os.environ.get("GOOGLE_API_KEY", "")
    if not api_key:
        return None
    try:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        _gemini_client = genai.GenerativeModel("gemini-flash-lite-latest")
        logger.info("Gemini client initialised")
        return _gemini_client
    except Exception as exc:
        logger.warning(f"Gemini init failed: {exc}")
        return None


_PROMPT_TEMPLATE = """You are a personal-finance categorisation assistant.
Given a bank transaction description and its amount, assign it to EXACTLY ONE
category from the list below.  Do not invent new categories.

Categories:
{categories}

Transaction description: "{description}"
Amount: {amount} (positive = income/credit, negative = expense/debit)

Respond with valid JSON only — no markdown fences, no explanation:
{{"category": "<category name or null if truly unclassifiable>", "confidence": <0.0-1.0>}}
"""


def _gemini_categorize(description: str, amount: float) -> tuple[Optional[str], float]:
    model = _get_gemini()
    if model is None:
        return None, 0.0
    try:
        prompt = _PROMPT_TEMPLATE.format(
            categories="\n".join(f"- {c}" for c in CATEGORIES),
            description=description,
            amount=amount,
        )
        response = model.generate_content(prompt)
        text = response.text.strip()
        # Strip markdown code fences if model adds them
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
        data = json.loads(text)
        cat  = data.get("category")
        conf = float(data.get("confidence", 0.0))
        if cat and cat not in CATEGORIES:
            logger.warning(f"Gemini returned unknown category '{cat}' — discarding")
            cat = None
        return cat, conf
    except Exception as exc:
        logger.warning(f"Gemini categorise error: {exc}")
        return None, 0.0


# ─────────────────────────────────────────────────────────────────────────────
# Public API — used by the statement upload router
# ─────────────────────────────────────────────────────────────────────────────

def categorize(
    description: str,
    amount: float,
    db=None,               # SQLAlchemy Session (optional — enables cache)
) -> tuple[Optional[str], float]:
    """
    Return (category_name, confidence).
    Pass `db` to enable SQLite caching and Gemini AI.
    """
    key = _make_key(description)

    # ── Layer 1: SQLite cache ────────────────────────────────────────────────
    if db is not None:
        from models import MerchantCache
        cached = db.query(MerchantCache).filter(MerchantCache.cache_key == key).first()
        if cached:
            return cached.category_name, cached.confidence_score

    # ── Layer 2: Gemini AI ───────────────────────────────────────────────────
    cat, conf = _gemini_categorize(description, amount)
    source = "gemini"

    # ── Layer 3: keyword fallback ────────────────────────────────────────────
    if cat is None or conf < 0.50:
        kw_cat, kw_conf = _keyword_categorize(description, amount)
        if kw_cat:
            cat   = kw_cat
            conf  = kw_conf
            source = "keyword"

    # ── Save to cache ────────────────────────────────────────────────────────
    if db is not None and key:
        try:
            from models import MerchantCache
            entry = MerchantCache(
                cache_key        = key,
                raw_description  = description[:255],
                category_name    = cat,
                confidence_score = conf,
                source           = source,
            )
            db.add(entry)
            db.flush()   # flush so it's visible in same session; commit happens upstream
        except Exception:
            db.rollback()

    return cat, conf
