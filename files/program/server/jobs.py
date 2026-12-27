"""Hands work on files and data to the job runner."""

import base64
import os
import re
import time

import abilities
import config
import job_runner
import pc_tools
from server import chat_files
from server.gpu import rendering
from server.links import download, inside, web
from server.messages import typed, words_of
from server.model_list import JOBBER, SMART
from server.patterns_question import MAKE
from server.patterns_request import DOING, HEAVY, THINGS
from server.runner import RUN
from server.thinking import chatter, think

WRITING = re.compile(
    r"^\W*(please |can you |now )*(write|tell|explain|give|draft|compose|rewrite|translate|say)\b", re.I
)  # words are wanted, nothing on the PC


def skill_note(q):
    """The skill that fits this question, for written answers."""
    k = abilities.skill_for(q) if q else ""
    return (
        f"\n\nFollow these instructions of the skill {k} where they fit the request:\n{abilities.open_skill(k)[:9000]}"
        if k
        else ""
    )


def is_job(n, ms):
    """Does this need work on real files, pictures, video or data, in more than one simple step?"""
    last = ms[-1]
    q = typed(last)
    pics = any(
        m.get("role") == "user"
        and isinstance(m.get("content"), list)
        and any(p.get("type") == "image_url" for p in m["content"])
        for m in ms[-8:]
    )
    worked = any("/jobs/" in words_of(m) for m in ms[-4:] if m.get("role") == "assistant")
    if (
        last.get("role") != "user"
        or not DOING.search(q)
        or not (pics or worked or THINGS.search(q) or MAKE.search(q))
        or WRITING.search(q)
        and not (pics or worked or THINGS.search(q))
        or len(q) > 6000
    ):
        return False  # the model sorts the rest; words alone cannot know every kind of job
    t = think(
        n,
        [
            {
                "role": "system",
                "content": "You sort requests. JOB: the user wants something real made, changed, repaired, organised, found, measured or analysed on files, folders, pictures, video, sound, data or this PC, so programs must be run and the result checked. That includes anything that ends as a file or picture, whatever it is called. CHAT: a written answer is enough: questions, explanations, opinions, descriptions of a picture, facts, advice, writing text, showing code. SIMPLE: one small step such as opening or saving one text file, listing one folder, a reminder, one Word document or one small Excel sheet from text in the chat. Reply with one word.",
            }
        ]
        + [
            {
                "role": "user",
                "content": "\n".join(
                    f"{m['role']}: {words_of(m)[:300]}" for m in ms[-5:-1] if m.get("role") in ("user", "assistant")
                )
                + (
                    f"\n[{sum(p.get('type') == 'image_url' for p in last['content'])} picture(s) attached]"
                    if isinstance(last.get("content"), list)
                    else ""
                )
                + "\nLatest request: "
                + q[:2000]
                + "\n\nJOB, CHAT or SIMPLE?",
            }
        ],
        6,
        False,
        0.0,
    )
    return bool(re.search(r"\bJOB\b", t))


def do_job(n, ms, step, heavy=False, chat=None, **how):
    """chat is the whole conversation, when ms is only a part of it: its files belong to the job."""
    media = []
    files = chat_files.newest(chat or ms)
    at = max(
        (
            i
            for i, m in enumerate(ms)
            if m.get("role") == "user"
            and isinstance(m.get("content"), list)
            and any(p.get("type") == "image_url" for p in m["content"])
        ),
        default=None,
    )
    if at is not None and not files:
        for p in ms[at]["content"]:
            u = (p.get("image_url") or {}).get("url") or ""
            k = re.match(r"data:image/([\w+]+);base64,(.+)", u, re.S)
            if k:
                media.append(("." + {"jpeg": "jpg", "svg+xml": "svg"}.get(k[1], k[1]), base64.b64decode(k[2])))
    step(
        "Working on this as a job"
        + (
            f". A Yes/No question is on your screen. No answer in {config.get('seconds_to_answer')} seconds counts as {'Yes' if pc_tools.WAIT_MEANS_YES else 'No'}"
            if config.get("ask") == "always"
            else ""
        )
    )
    talk = "\n".join(f"{m['role']}: {words_of(m)[:1200]}" for m in ms[-7:-1] if m.get("role") in ("user", "assistant"))

    def ready():  # after the Yes: change to the model that is better at jobs
        nonlocal n
        t = time.time()
        while (
            rendering() and time.time() - t < 1800
        ):  # a film has the graphics card: wait for it, jobs on the processor would take hours
            if int(time.time() - t) % 120 < 3:
                step(
                    f"A film render is using the graphics card. This job starts when it is free, waiting {int(time.time() - t) // 60} min so far"
                )
            time.sleep(3)
        if rendering():
            raise TimeoutError
        if (
            JOBBER
            and JOBBER != n
            and time.time() > getattr(RUN, "no_jobs_model", 0)
            and (
                heavy
                or media
                or any(re.search(r"\.(png|jpe?g|webp|bmp|gif)$", f, re.I) for f in files)
                or HEAVY.search(words_of(ms[-1])[:1500])
            )
        ):
            step("Loading the model for jobs, about a minute")
            RUN.release()
            n = JOBBER
            try:
                RUN.take(n, True)
            except Exception as e:  # not enough memory for it just now: the everyday model does the job
                print(e, flush=True)
                step("The model for jobs did not fit into memory. Working with the everyday model")
                n = SMART
                RUN.no_jobs_model = time.time() + 1800
                try:
                    RUN.take(n, True)
                except Exception:
                    with RUN.cv:
                        RUN.busy += 1  # the caller will release once more
                    raise
        return chatter(n)

    if chat and len(ms) < 3:
        talk = "\n".join(
            f"{m['role']}: {typed(m)[:1200]}" for m in chat[-7:-1] if m.get("role") in ("user", "assistant")
        )
    msg, files, folder, good = job_runner.run(
        typed(ms[-1]) if files else words_of(ms[-1]),
        talk,
        media,
        ready,
        step,
        files=files,
        about=chat_files.note(chat or ms),
        **how,
    )
    strong = heavy or n == JOBBER
    if msg.startswith("**Not finished") and not strong and JOBBER and JOBBER != n and "folder" not in how:
        step("That did not work out. Once more with the stronger model")
        return do_job(n, ms, step, True, chat, **how)
    show = "\n\n".join(
        f"![{os.path.basename(f)}]({web(f)})"
        for f in files
        if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".gif")) and inside(f)
    )
    return (
        msg
        + ("\n\n" + show if show else "")
        + (
            "\n\n**Files:**\n" + "\n".join(f"- {download(f)}" if inside(f) else f"- `{f}`" for f in files)
            if files
            else ""
        )
        + f"\n\nFolder: `{folder}`"
    )


def hold(n):
    """Back to the everyday model after a job."""
    if RUN.name == n and RUN.alive():
        return
    RUN.release()
    try:
        RUN.take(n, True)
    except Exception:
        with RUN.cv:
            RUN.busy += 1
        raise
