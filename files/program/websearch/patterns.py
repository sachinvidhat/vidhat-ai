"""Patterns that tell what a question needs."""

import re

NOW = re.compile(
    r"\b(now|today|current(ly)?|last|latest|recent(ly)?|this (week|month|year)|still|price|rate|news|who is the|ceo|president|prime minister|minister|chief|captain|champion|won|winner|202[5-9]|203\d)\b",
    re.I,
)
SKY = {
    0: "clear",
    1: "mostly clear",
    2: "partly cloudy",
    3: "overcast",
    45: "fog",
    48: "freezing fog",
    51: "light drizzle",
    53: "drizzle",
    55: "heavy drizzle",
    61: "light rain",
    63: "rain",
    65: "heavy rain",
    71: "light snow",
    73: "snow",
    75: "heavy snow",
    80: "showers",
    81: "showers",
    82: "violent showers",
    95: "thunderstorm",
    96: "thunderstorm with hail",
    99: "thunderstorm with hail",
}
STOP = set(
    "what which who whom whose when where why how is are was were do does did the a an of in on at to for from by with and or it its there right now currently exactly please tell about explain describe give source your happened happen kind generally usually has have had be been being can could would should compared usually roughly much many year date each every any some all new latest top story stories news headlines link links list show me my this that these those just".split()
)
HEALTH = re.compile(
    r"\b(medicine|tablet|dose|symptom|pain(?!t)|fever|disease|paracetamol|ibuprofen|drug|treatment|pregnan|vaccin|doctor(?!ate))",
    re.I,
)
STAKES = re.compile(
    HEALTH.pattern
    + r"|\b(tax(es|able)?|gst|itr|deductions?|80 ?[cd]|tds|legal(ly)?|illegal|penalt(y|ies)|punish\w*|lawsuit|bail|ipc|bns|crpc|contract act|companies act|\w+ act,? (1[89]|20)\d\d|(under|indian) law|section \d+\w*|loans?|emi|repo rate|bank rate|sebi|rbi|invest(ing|ment)?|mutual funds?|insurance|visa|passport|licen[cs]e|pension|epf|ppf|age of marriage|notice period|stamp duty|will and testament)\b",
    re.I,
)
MINE = re.compile(
    r"\b(can|should|may|must|do) i\b|\bi (have|take|took|am|feel|need)\b|\bmy\b|\b(dose|dosage|mg|how (much|many|often))\b|safe to|together|side effects?",
    re.I,
)
MEDICAL = re.compile(HEALTH.pattern, re.I)
