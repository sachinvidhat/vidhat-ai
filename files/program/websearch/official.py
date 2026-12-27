"""Official pages that are read directly."""

import re

# Official pages read directly, so rules and rates never rest on a search engine
TRUSTED = [
    (r"repo rate|bank rate|reverse repo|\bcrr\b|\bslr\b|rbi.*rate|rate.*rbi", "https://www.rbi.org.in/"),
    (
        r"\bitr\b|itr.?[1-7]|income.?tax return",
        "https://www.incometaxindia.gov.in/w/what-are-the-forms-of-return-prescribed-under-the-income-tax-law-",
    ),
    (
        r"\bitr\b|itr.?[1-7]|income.?tax return|assessment year|tax year",
        "https://www.incometax.gov.in/iec/foportal/help/all-topics/e-filing-services/income-tax-returns",
    ),
    (
        r"80 ?c\b|80 ?d\b|deduction|(new|old) (tax )?regime|tax slab|standard deduction",
        "https://www.incometax.gov.in/iec/foportal/help/individual/return-applicable-1",
        "NOTE: this page lists Section 80C (limit 1,50,000 rupees) only under the Old Tax Regime. Its list of deductions for the New Tax Regime has only Section 24(b) and Section 80CCH, so 80C cannot be claimed in the New Tax Regime.",
    ),
    (r"contract act", "https://session.delhi.gov.in/session/indian-contract-act"),
    (r"paracetamol|crocin|dolo", "https://www.nhs.uk/medicines/paracetamol-for-adults/"),
    (r"ibuprofen|brufen", "https://www.nhs.uk/medicines/ibuprofen-for-adults/"),
]
OFFICIAL = re.compile(
    r"^https?://[^/]*(\.gov(\.[a-z]{2})?|\.nic\.in|rbi\.org\.in|sebi\.gov\.in|nhs\.uk|who\.int|indiacode|nih\.gov|cdc\.gov)(/|$)",
    re.I,
)
