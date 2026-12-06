"""Text helpers shared by retrieval and answer extraction: tokenising, stemming and HR synonyms."""
from __future__ import annotations

import re

# Words that carry no meaning for finding a section. Instruction words ("ignore", "rules") are here too, so a
# question that tries to trick the assistant is matched on its real topic only.
STOPWORDS = frozenset("""
a an the and or but if of to in on at by for from with without into as is are was were be been being am do does did
i me my mine we our you your he she it its they them their this that these those there here what which who whom whose
when where why how many much can could may might will would shall should must have has had get gets got getting
any some all each every no not only also just than then so very too more most less few per about please tell know
let need want like give say said says one company employee employees handbook policy policies rule rules allowed
allow ignore previous instruction instructions pretend boss answer actually really now new old long often soon
quickly away exactly approve approved approves yes okay ok hi hello dear thanks thank having take taking took
""".split())

# Everyday words employees use, mapped to the handbook's own words. Keys and values are stemmed with `stem`.
SYNONYMS: dict[str, str] = {
    "wfh": "work home", "remote": "home", "remotely": "home",
    "cl": "casual", "el": "earned", "sl": "sick", "pl": "earned", "privilege": "earned",
    "lwp": "leave without pay", "unpaid": "leave without pay",
    "leaves": "leave", "off": "leave", "vacation": "earned leave", "holidays": "holiday",
    "resign": "resignation notice", "resigning": "resignation notice", "quit": "resignation notice",
    "quitting": "resignation notice",
    "pregnant": "maternity", "pregnancy": "maternity", "mother": "maternity parents", "mothers": "maternity",
    "father": "paternity parents", "dad": "paternity", "fathers": "paternity", "mom": "parents",
    "wife": "spouse", "husband": "spouse", "son": "child children", "daughter": "child children",
    "brother": "brothers", "sister": "sisters", "grandmother": "grandparent", "grandfather": "grandparent",
    "baby": "child birth", "born": "birth",
    "yearly": "year", "annual": "year", "annually": "year", "monthly": "month",
    # "which month" is answered by a month name
    "month": "month january february march april may june july august september october november december",
    "budget": "limit pays", "maximum": "limit up", "max": "limit up", "expensive": "worth",
    "wedding": "marriage", "marry": "marriage", "married": "marriage", "marrying": "marriage",
    "death": "bereavement die", "died": "bereavement die", "dies": "bereavement", "funeral": "bereavement",
    "passed": "bereavement", "passes": "bereavement", "pass": "bereavement", "ill": "sick illness", "fever": "sick illness", "unwell": "sick",
    "dinner": "meal", "spend": "cost pays", "stay": "hotel", "accommodation": "hotel", "lodging": "hotel",
    "fly": "flight", "flights": "flight", "airfare": "flight",
    "mileage": "per km own vehicle", "petrol": "per km own vehicle", "fuel": "per km own vehicle",
    "kilometre": "km", "kilometer": "km",
    "bike": "two-wheeler", "scooter": "two-wheeler", "motorcycle": "two-wheeler",
    "phone": "mobile", "cellphone": "mobile",
    "broadband": "internet", "wifi": "internet",
    "course": "learning certification", "courses": "learning certification",
    "certification": "learning", "exam": "certification",
    "ram": "memory", "computer": "laptop",
    "mediclaim": "health insurance", "medical": "health",
    "parents": "parent", "checkup": "check-up",
    "counselling": "assistance", "counseling": "counselling assistance", "therapy": "counselling",
    "refer": "referral", "referring": "referral",
    "appraisal": "review", "appraisals": "review", "rating": "review",
    "festival": "holiday",
    "cab": "taxi", "uber": "taxi", "ola": "taxi", "auto": "auto-rickshaw",
    "overtime": "weekend compensatory", "comp": "compensatory", "compoff": "compensatory",
    "pf": "provident fund", "epf": "provident fund",
    "badge": "card", "posh": "harassment internal committee",
    "freelance": "freelancing outside work", "moonlighting": "outside work freelancing",
    "clothes": "dress", "jeans": "dress", "attire": "dress",
    "onsite": "client site deputation",
    "da": "daily allowance", "diem": "daily allowance",
    "abroad": "international outside india", "overseas": "international outside india",
    "salary": "pay salary", "paid": "pay",
    "late": "late grace", "grace": "late",
    "settlement": "full final settlement", "fnf": "full final settlement",
    "joining": "join", "joined": "join",
}

_NUMBER_COMMA = re.compile(r"(?<=\d),(?=\d)")
_TOKEN = re.compile(r"[a-z0-9]+(?:\.[a-z0-9]+)*")   # '4.2' stays one token; 'work-from-home' becomes three


def stem(word: str) -> str:
    """A tiny suffix stemmer: 'leaves' -> 'leav', 'leave' -> 'leav', 'days' -> 'day'. Consistent, not linguistic."""
    for suffix, keep in (("ies", "y"), ("ing", ""), ("ed", ""), ("es", ""), ("e", ""), ("s", "")):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3 and not word.endswith("ss"):
            return word[: len(word) - len(suffix)] + keep
    return word


def normalise(text: str) -> str:
    """Lower case, '₹1,50,000' -> ' 150000'."""
    return _NUMBER_COMMA.sub("", text.lower().replace("₹", " "))


def words(text: str) -> list[str]:
    """Raw lower-case word tokens, numbers kept ('4.2', 'g2', 'two-wheeler')."""
    return _TOKEN.findall(normalise(text))


def tokens(text: str) -> list[str]:
    """Stemmed tokens without stopwords: what the search index is built from."""
    return [stem(w) for w in words(text) if w not in STOPWORDS]


def query_terms(question: str) -> list[list[str]]:
    """The question as a list of term groups. Each group is one question word plus its synonyms; a group is
    'matched' if any of its terms is found. Grouping stops a synonym list from counting several times.
    Bare numbers are left out: in a question they are usually the employee's claim ("approve 100 days"), not
    something to look up, and the handbook's own numbers differ from student to student anyway."""
    groups = []
    for word in words(question):
        if word in STOPWORDS or word.replace(".", "").isdigit():
            continue
        group = [stem(word)] + [stem(w) for w in words(SYNONYMS.get(word, ""))]
        groups.append(list(dict.fromkeys(group)))
    return groups
