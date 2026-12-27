"""Writes PDF and Word files."""

import os
import re
import time

import documents
import job_runner
import pc_tools
from server.chat_files import PLACE
from server.links import download, web
from server.patterns_proof import CITE
from server.texts import MARK
from server.thinking import think


def document(n, base, q, text, step, whole="", source=""):
    """Written text as a PDF or Word file. The layout is ready-made, so this takes seconds."""
    q = PLACE.sub("the file", q)
    if re.search(r"\b(answer|reply|above|what you (said|wrote|found))\b", whole or q, re.I):
        source = ""  # the answer itself is wanted, not the file
    names = whole or q  # the user's own words: the sorted request may leave the file type out
    word = bool(
        re.search(
            r"\b(in|to|as) word\b|docx|\bword[ -]?(file|doc\w*|summary|report|letter|version|format|page|table|note|copy)",
            names,
            re.I,
        )
        or re.search(r"\bWord\b", names)
    ) and not (re.search(r"\bpdf\b", names, re.I) and not re.search(r"\bword\b|docx", q, re.I))
    one = bool(re.search(r"\b(one|1|single)[ -]?(page|pager|sheet)", q, re.I))
    body = re.sub(
        r"\n*\*(I (removed|could not)|Research:|Please check|Used:).*?\*(?=\n|$)",
        "",
        text.replace(MARK, "\n\n"),
        flags=re.S,
    ).strip()
    if (
        not body
        or source
        or one
        and len(body) > 2300
        or re.search(r"summar|short|translat|hindi|formal|letter|only|without|add ", q, re.I)
    ):
        step("Writing the document")
        body = think(
            n,
            [
                {
                    "role": "system",
                    "content": base
                    + "\n\nYou write finished documents in Markdown: begin with one # title, then ## headings, short paragraphs, lists, and tables where they help. A letter, application or email has no headings at all except the title: write it as a real letter, with the user's name from what you know, and leave out lines you know nothing about instead of writing [placeholders]. Only the document, no remarks about it, no code fences, no source numbers in brackets.",
                },
                {
                    "role": "user",
                    "content": (
                        (
                            "EARLIER ANSWER, only if the request is about it"
                            if source
                            else "TEXT TO USE. Take every fact and figure from it, add none"
                        )
                        + f":\n{body[:14000]}\n\n"
                        if body
                        else ""
                    )
                    + (
                        f"THE FILE IT IS ABOUT. Take every fact and figure from it, add none:\n{source}\n\n"
                        if source
                        else ""
                    )
                    + f"THE REQUEST: {q}\n\n"
                    + (
                        "It must fit one A4 page: at most 380 words, tables included. Keep what the reader will use: days, places, times, costs, totals, warnings."
                        if one
                        else "Write the complete document."
                    ),
                },
            ],
            1300 if one else 3500,
            False,
            0.2,
        )
        body = re.sub(r"^```\w*\n|\n```$", "", body)
    else:
        body = CITE.sub("", body) if not re.search(r"^\d+\. \[", body, re.M) else body
    m = re.match(r"\s*#\s+(.+)", body)
    about_ = re.sub(
        r"\b((in)?to|as|in) (a|an|one)?\s*((one|single|1)[- ]?page )?(clean |nice )?(pdf|word)( (file|document|doc))?\b.*",
        "",
        re.sub(
            r"^\W*(please )?(put|make|turn|save|convert|write|create|export|give me|lay out)\b\s*(me )?(the|this|that|my|an?|it)?\b",
            "",
            q,
            flags=re.I,
        ),
        flags=re.I,
    )
    title = re.sub(r"[^\w &-]+", "", m[1] if m else about_).strip()[:60].strip() or "Document"
    title = title[0].upper() + title[1:]
    if not re.match(r"\s*#\s", body):
        body = f"# {title}\n\n{body}"
    step("Laying it out")
    folder = pc_tools.free(os.path.join(job_runner.JOBS, time.strftime("%d %b %H.%M ") + title[:40].strip()))
    os.makedirs(folder)
    f = os.path.join(folder, title + (".docx" if word else ".pdf"))
    pic = ""
    if word:
        f = pc_tools.make_word({"markdown": body, "name": title, "folder": folder})[5:]
    else:
        page = documents.document(body, f, one)
        try:
            pic = documents.render(page, os.path.join(folder, "preview.png"), scale=1)
        except Exception as e:
            print("no preview:", e, flush=True)
    return (
        f"Your {'Word file' if word else 'PDF'} is ready: **{os.path.basename(f)}**\n\n{download(f)}"
        + (f"\n\n![Preview]({web(pic)})" if pic else "")
        + f"\n\nFolder: `{folder}`"
    )
