"""Patterns used when an answer is checked against its sources."""

import re

NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
HEDGE = re.compile(
    r"could not|found nothing|not supported|isn't supported|cannot confirm|can't confirm|not confirm|do(es)? not (say|state|give|mention)|don't (say|state|give)|no (source|evidence|record)|hasn't happened|\?\s*$",
    re.I,
)
FILL = set(
    "the and for that this with from was were are is has have had its their his her they them which who whom when where also into than then been being about over under more most such only very much many some other each both but not can could will would may might there these those because while after before during between through".split()
)
NEG = re.compile(
    r"\b(not|never|no|none|neither|didn't|isn't|wasn't|cannot|can't|without|false|myth|denied|rejected)\b", re.I
)
POINTS = re.compile(
    r"\s*[*_]*(it|its|this|that|these|those|he|she|they|his|her|their|such|despite|both|the latter)\b", re.I
)  # needs the sentence before it
CITE = re.compile(r"\[\d+(, ?\d+)*\]")
PLANLINE = re.compile(
    r"^\W*(day \d|morning|afternoon|evening|night|lunch|dinner|breakfast|early|late|visit|drive|walk|take|start|stop|stay|go|head|see|explore|return|check|book|carry|pack|try|leave|reach|arrive|spend|eat|have|enjoy|hike|trek|overnight|optional|option)\b",
    re.I,
)  # a line of a plan is a proposal, not a claim
ADVICE = re.compile(
    r"\b(recommend|suggest|i would|i'd|if you|choose|should|worth|better (for|choice)|best (for|choice|pick)|depends|overall|consider)\b",
    re.I,
)  # a judgement built on facts: it has no passage of its own
