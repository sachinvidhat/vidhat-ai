"""Patterns that tell what kind of question a message is."""

import re

DEEP = re.compile(
    r"in.?depth|deep(ly| dive| analysis| research)|detailed (analysis|report|comparison)|thorough|comprehensive|research (report|paper)|html|web ?(page|site)|landing page|interactive|dashboard|\bcode\b|\bcoding\b|python|javascript|\bcss\b|\bsql\b|script|program|debug|refactor|\bapp\b|write (a|an|me) (long|full)|essay|business plan|strategy",
    re.I,
)
HARD = re.compile(
    r"\b(why|how come|explain|compare|difference|analy[sz]e|reason|prove|solve|calculate|plan|pros and cons|step by step|should i|strategy|evaluate)\b|क्यों|समझा|तुलना|\d\s*[-+*/x×÷%]\s*\d",
    re.I,
)  # worth thinking before answering
# Small models state wrong facts with confidence, so Auto looks things up unless the message clearly needs no facts.
SKIP = re.compile(
    r"\b(my|me|mine|i|i'm|we|our|your|you|yourself|this|that|these|those|above|file|folder|pc|computer|disk|joke|poem|story|write|draft|rewrite|translate|summari[sz]e|email|letter|code|html|script|make|create|build|hello|hi|hey|thanks|thank|ok|okay)\b|\d\s*[-+*/x×÷%]|%|दोस्त|मेर|आप|मुझे",
    re.I,
)
SKY = re.compile(r"weather|temperature|fog|rain|humid|forecast|wind|मौसम|तापमान|कोहर", re.I)
OWN = re.compile(
    r"\b(my|mine)\b|\bour (house|family|company|team|shop|trip|wedding|project|channel|files?|pc)\b|\b(the|a|this|that) (file|folder|disk|drive|desktop|screen)\b|[a-z]:\\\\",
    re.I,
)
MAKE = re.compile(
    r"^\W*((can|could|will|would) you |please |now |ok |just )*(write|draft|make|create|build|rewrite|translate|generate|code|fix|open|run|play|say|draw|remind|find files?|tell me a (joke|story))\b|\b(joke|poem)\b",
    re.I,
)
SMALL = re.compile(
    r"^\W*(hi|hello|hey|thanks|thank you|ok|okay|good (morning|night|evening)|yes|no|cool|great|nice|bye|how are you|who are you|what can you do)\b.{0,25}$",
    re.I | re.S,
)
SUM = re.compile(
    r"how (much|many|long|old)|average|speed|chance|probab|interest|percent|total|cost|price|profit|loss|discount|ratio|sum|area|volume|emi|left|share|together",
    re.I,
)
COUNT = re.compile(r"\d[\d,.]*|\b(two|three|four|five|six|seven|eight|nine|ten|each|half|twice|double)\b", re.I)
TITLE = re.compile(r"(generate|write|create|give)[^\n]{0,60}\btitle\b", re.I)
NOFACT = re.compile(
    r"\b(joke|poem|story|rewrite|translate|email|letter|code|html|script|hello|hi|hey|thanks|thank|caption|title)\b",
    re.I,
)
LOOK = {"web_search", "read_page", "weather", "news_search", "wikipedia"}
LATEST = re.compile(
    r"\b(latest|top|breaking|today'?s?|newest|recent|current|new)\b.{0,50}\b(news|stories|headlines)\b|\b(news|headlines)\b.{0,30}\b(today|now|latest|this week)\b|\bwhat('s| is) (new|happening)\b|\b(launched|released|announced)\b.{0,25}\b(today|now|this week|just|recently|minutes|hours?)\b",
    re.I,
)
NAMEY = re.compile(
    r"(?<=[\w,;:] )[A-Z][a-z]{2,}|[\"\u201c]\w+|\b(trend(ing|s)?|viral|meme|bhai|baba|challenge|song|movie|series|character|influencer|celebrity|brand)\b|[\u0900-\u097F]{2,} (भाई|बाबा|जी)"
)  # may hold a name or a trend
OPENQ = re.compile(
    r"^\W*((can|could|will|would) you |please )*(describe|list|which|what (are|were|is|was|happened)|what (do|does) .{2,60} (mean|do|cost|cover|protect|say about)|tell me about|explain|is|are|was|were|do|does|compare|summari[sz]e|give|name)\b",
    re.I,
)  # these ask what is known; there is no hidden claim to test
NAMED = re.compile(
    r"[\"\u201c\u2018]|(^|\s)'\w|summari[sz]e|\b(did|does|has) .{3,60} (say|said|write|wrote)\b|\b(paper|book|study|article|speech) (by|called|titled)\b",
    re.I,
)  # a named text or quote: memory invents these
PAST = re.compile(
    r"histor|centur|medieval|mughal|sultan|empire|jizya|conversion|convert(ed|s)? to|coloni|british (rule|raj)|partition|massacre|invasion|(?<!act )(?<!act, )\b(1[0-8]\d\d|19[0-4]\d)\b",
    re.I,
)  # history, not advice: tax or law words there are part of the story

# Subjects that do not change from day to day. The large model knows them well, so it answers at once.
STUDY = re.compile(
    r"\b(explain|teach|learn|understand|how (do|does|is|are|to|can)|what (is|are|does)|why|difference|example|show me|basics|introduction|beginner)\b.*\b(transformers?|neural|attention|embeddings?|tokens?|gradient|back.?propagation|machine (code|language|learning)|deep learning|assembly|assembler|x86|arm64|registers?|cpu|gpu|memory|cache|pointers?|binary|hexadecimal|compilers?|operating system|kernel|algorithm|recursion|data structures?|programming|python|javascript|c\+\+|rust|sql|regex|git|encryption|cryptograph\w*|hash(es|ing)?|block ?chain|bitcoin|mining|proof of work|private keys?|calculus|algebra|probability|statistics|physics|quantum|chemistry|grammar|photosynthesis|gravity)\b",
    re.I | re.S,
)
