"""Fixed texts and what the models are told. The texts themselves are in the folder 'instructions'."""

import config

AUTO = "Use this for everything. Looks facts up, writes the answer from what it found, then checks it before you see it. Says so when it cannot prove something."
RULES = config.instructions("1 chat answers")
VOICE, SCREEN = config.instructions("2 live talk"), config.instructions("3 screen guide")
UNSURE = "**From the AI's own memory, not checked. It may be wrong.**\n\n"
MARK = "\n\n---\n"
PASS = object()  # PASS: no facts needed, answer normally
WRITE = config.instructions("7 answers from the web")
MEND = """No source passage was found for these sentences of your answer above:
{lost}{odd}

Now write the whole answer again as a fresh reply to the user.
- For each sentence in the list: if the SOURCES do show the fact, say it in words close to the source. If not, leave the fact out. If the whole question then stays open, say so in one short sentence.
- Keep everything else you wrote that the SOURCES show, and add an important point or side from the SOURCES that is missing.
- The first sentence answers the question. Introduce every person, law and event before you refer to it, so that nothing hangs in the air.
- Answer every part of the question. Never mention this check, "the sources" or "the provided text", or an earlier answer."""
PLAN = """Decide what to look up so the user's last message can be answered with checked facts. Reply with exactly these four lines and nothing else:
WIKI: <title of the English Wikipedia article most likely to hold the answer; if the question covers several events, places, people or sides, give up to three exact article titles about the most important ones, separated by semicolons. Prefer specific articles over general ones such as History of India>
WEB: <5 to 9 English search words, with the place, year and official body if useful>
PLACES: <only if the answer needs weather now or tonight: the towns, separated by commas; otherwise a dash>
ASSUMES: <if the question treats a specific claim as already true (someone won or lost something, a city lies on a river, a person said or did something, an event happened), write only that claim as a short plain sentence, such as: India lost the 1983 final. Otherwise a dash>
Use the scientific or official name, for example Rayleigh scattering for why the sky is blue. If it is a follow-up, use the earlier messages to fill in what it refers to. Leave out names or details of private people.
If the message needs no facts at all (small talk, opinions on the user's own life, creative writing), reply only: NONE"""
PROOF = """Prove the answer below, sentence by sentence, from the SOURCES. For each numbered sentence write one line:
number | the 6 to 20 consecutive words, copied exactly from one source, that show the sentence is true
If no source shows it, write: number | NONE
If it is only arithmetic, a definition taught in school, or settled school science, write: number | SCHOOL
Copy letter by letter. Do not explain. Places, people, dates, laws, prices and events are never SCHOOL.

"""
DECIDE = [
    x.split()
    for x in (
        "won win wins winning victory beat defeated",
        "lost lose loses losing defeat",
        "increase increased rise rose raised hike higher up grew",
        "decrease decreased fall fell cut reduced lower down dropped",
        "old",
        "new",
        "legal lawful allowed permitted",
        "illegal unlawful banned prohibited outlawed",
        "before",
        "after",
        "first",
        "last final",
        "north northern",
        "south southern",
        "east eastern",
        "west western",
        "born",
        "died death dead killed",
        "guilty convicted",
        "acquitted cleared innocent",
        "maximum most largest highest biggest",
        "minimum least smallest lowest",
        "more",
        "less fewer",
        "always",
        "only",
        "all every",
        "none",
        "safe",
        "unsafe dangerous harmful",
        "founded established created",
        "ended abolished closed",
        "hot warm warmer hotter",
        "cold cool colder cooler",
        "male men man boys",
        "female women woman girls",
    )
]
# ---- One message, several asks: split it, give every part the right way of working, and keep each part's reading out of the others' memory ----
SORT = config.instructions("6 sorting a message")
STRICT = "I don't make sexual pictures or videos of children or of real people. Anything else is fine: change the request and send it again."
MAKER = config.instructions("4 pictures")
FILMER = config.instructions("5 videos")
OWNER = ".chat"  # holds the number of the chat that made a result folder
SECRET = ".incognito"  # marks the result folders of incognito chats, so they never outlive the chat
