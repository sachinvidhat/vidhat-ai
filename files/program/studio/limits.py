"""The one limit for pictures and videos: nothing sexual with children."""

import re

SEXUAL = re.compile(
    r"\b(nud(e|es|ity)|naked|sex|sexy|sexual\w*|porn\w*|nsfw|erotic\w*|topless|undress\w*|lingerie|genital\w*|nipples?)\b|नंगी|नग्न|अश्लील",
    re.I,
)


YOUNG = re.compile(
    r"\b(child(ren)?|kids?|minors?|teens?|teenage\w*|underage|school ?(girl|boy)s?|little (girl|boy)s?|toddler\w*|infants?|bab(y|ies)|loli\w*|shota\w*|([1-9]|1[0-7])[ -]?(years?|yrs?|yo)\b)|बच्च|नाबालिग",
    re.I,
)


def allowed(*texts):
    t = " ".join(texts)
    return not (SEXUAL.search(t) and YOUNG.search(t))
