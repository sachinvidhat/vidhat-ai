"""Small helpers that read a chat message."""

import re

import websearch
from server.patterns_proof import NUM
from server.patterns_question import COUNT, MAKE, OWN, SMALL, STUDY, SUM


def words_of(m):
    c = m.get("content") or ""
    return c if isinstance(c, str) else " ".join(p.get("text") or "" for p in c)


FILE_PART = re.compile(
    r"\s*-{3} [A-Z][\w ]{2,24}: "
)  # how the page writes an attached text, PDF or Excel file into the message
MAKES = re.compile(
    r"\b(make|create|convert|turn|edit|change|merge|combine|join|split|crop|resize|rotate|remove|erase|fix|repair|improve|enhance|retouch|brighten|brighter|darker|sharpen|colou?r|chart|plot|graph|excel|spreadsheet|csv|save|export|rename|compress|watermark|sign|fill|cut|trim|caption|subtitle|background|poster|thumbnail|pdf of|word file)\b",
    re.I,
)


def typed(m):
    """What the user typed, without the text of attached files."""
    c = m.get("content") or ""
    if isinstance(c, str):
        return re.split(r"\n+(?=-{3} [A-Z][\w ]{2,24}: )", c)[0]
    return " ".join(p.get("text") or "" for p in c if not FILE_PART.match(p.get("text") or "")).strip()


def brings_file(m):
    c = m.get("content")
    return isinstance(c, list) and any(p.get("type") != "text" or FILE_PART.match(p.get("text") or "") for p in c)


FIGURES = re.compile(
    r"\b(most|least|highest|lowest|biggest|smallest|largest|maximum|minimum|total|sum|average|mean|median|how (many|much)|count|percent\w*|difference|compare|growth|increase|decrease|per (unit|month|day|year|person)|rank|top \d+)\b|%",
    re.I,
)


def table_rows(m):
    """How many lines with at least two numbers an attached file has."""
    c = m.get("content")
    text = (
        "\n".join(p.get("text") or "" for p in c if FILE_PART.match(p.get("text") or "")) if isinstance(c, list) else ""
    )
    return sum(len(re.findall(r"\d+", line)) > 1 for line in text.splitlines())


def just_reads(m):
    """A question about an attached picture or file: the model reads it and answers, nothing has to be made or looked up."""
    q = typed(m)
    big = table_rows(m) > 30 and FIGURES.search(q)  # a long table is counted by a program, not by eye
    big = big or "[Cut here." in words_of(m)
    return m.get("role") == "user" and brings_file(m) and not MAKES.search(q) and not big


def maths(q):
    return len(COUNT.findall(q)) >= 2 and bool(SUM.search(q)) or bool(re.search(r"\d\s*(%\s*of|[-+*/x×÷^])\s*\d", q))


def lookup(q):
    """Could this need facts from outside? Questions about the user's own files or life stay on this PC."""
    if (
        websearch.STAKES.search(q)
        and not maths(q)
        and not MAKE.search(q)
        and len(q) <= 900
        and not re.search(
            r"\b(file|folder|pdf|document|attached|pasted)\b(?! (a |my |an |the )?(return|itr|case|suit))", q, re.I
        )
    ):
        return True  # never from memory, even when the question is about the user's own case
    if STUDY.search(q) and not websearch.NOW.search(q):
        return False
    return (
        (len(re.findall(r"\w+", q)) >= 2 or bool(re.match(r"\W*(why|how|when|where|who)\b", q, re.I)))
        and len(q) <= 900
        and not (
            OWN.search(q)
            or re.search(r"\b(summari[sz]e|shorten|explain|check) (this|the following|above|it)\b", q, re.I)
            or MAKE.search(q)
            and not re.search(
                r"\b(essay|article|report|blog|notes|analysis|speech|paragraph|summary) (on|about|of)\b", q, re.I
            )
            or SMALL.search(q)
            or maths(q)
        )
    )


def nums(t):
    return {
        x.replace(",", "").rstrip(".") for x in NUM.findall(re.sub(r"https?://\S+|^\s*\d+[.)]\s", " ", t, flags=re.M))
    }


def loose(draft, found):
    """Numbers in the answer that the sources never mention. Single digits are too common to judge."""
    have = nums(found)
    near = {x.split(".")[0] for x in have} | {str(round(float(x))) for x in have if len(x) < 15}
    flat = re.sub(
        r"[\s,\u00a0\u2009-]+",
        "",
        found.lower().replace("º", "°").replace("degrees", "°").replace("per cent", "%").replace("percent", "%"),
    )
    pair = [
        a + " " + b
        for a, b in re.findall(r"(?<![\d.,])(\d(?:\.\d+)?)\s*(°\s?[CF]|%|km|kg|million|billion|lakh|crore)", draft)
        if (a + b).replace(" ", "").lower() not in flat
    ]
    return list(dict.fromkeys(pair)) + [
        x
        for x in dict.fromkeys(nums(draft))
        if len(x.replace(".", "")) > 1 and x not in have and x not in near and x.lstrip("0") not in have
    ]


def attached(m):
    return isinstance(m.get("content"), list) and any(p.get("type") != "text" for p in m["content"])
