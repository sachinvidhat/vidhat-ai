"""Works through all the asks of one message, and through workflows."""

import os
import re
import time

import abilities
import job_runner
import pc_tools
import websearch
from server import chat_files
from server.create import create
from server.documents import document
from server.facts import careful
from server.jobs import do_job, hold, is_job
from server.messages import lookup, typed, words_of
from server.patterns_question import HARD
from server.research import research
from server.sorting import sort_asks
from server.texts import MARK, PASS
from server.thinking import chatter, think


def several(n, body, parts, step):
    """Works through the parts. Questions first, then jobs, because changing the model takes a minute; a part that needs another waits for it."""
    ms = body["messages"]
    base = next((m["content"] for m in ms if m.get("role") == "system" and isinstance(m.get("content"), str)), "")
    past = [m for m in ms[1:-1] if m.get("role") in ("user", "assistant") and m.get("content")][-4:]
    past = [{**m, "content": words_of(m)[:1500]} for m in past]
    media = [p for p in ms[-1]["content"] if p.get("type") != "text"] if isinstance(ms[-1].get("content"), list) else []
    done = {}
    names_ = {
        "chat": "answer",
        "facts": "look up",
        "research": "research",
        "job": "do on this PC",
        "image": "create the picture",
        "video": "create the video",
        "document": "make the file",
        "setup": "set up",
        "workflow": "work in stages",
    }
    if len(parts) > 1:
        step(
            "I see "
            + str(len(parts))
            + " asks: "
            + "; ".join(f"{i}. {p['ask'][:70]} ({names_[p['way']]})" for i, p in enumerate(parts, 1))
        )
    left = list(range(len(parts)))
    while left:
        ready = [i for i in left if all(k - 1 in done for k in parts[i]["after"])] or left[:1]
        i = min(
            ready,
            key=lambda i: (
                (
                    ["image", "video", "job"].index(parts[i]["way"]) + 1
                    if parts[i]["way"] in ("image", "video", "job")
                    else 0
                ),
                i,
            ),
        )
        left.remove(i)
        p = parts[i]
        q = p["ask"]
        if len(parts) > 1:
            step(f"Part {i + 1} of {len(parts)}: {q[:120]}")
        need = "\n\n".join(
            f"Result of part {k} ({parts[k - 1]['ask'][:120]}):\n{done[k - 1].split(MARK)[0][:6000]}"
            for k in p["after"]
            if k - 1 in done
        )
        try:
            if p["way"] == "workflow":
                t = workflow(n, base, q, step, past, media)
            elif p["way"] == "job":
                t = do_job(
                    n,
                    past
                    + [
                        {
                            "role": "user",
                            "content": [{"type": "text", "text": q + ("\n\nUse this:\n" + need if need else "")}]
                            + media,
                        }
                    ],
                    step,
                    chat=ms,
                )
            else:
                hold(n)
                t = None
                if p["way"] == "research":
                    t = research(n, base, q, step, need)
                elif p["way"] == "setup":
                    t = abilities.manage(chatter(n), past + [{"role": "user", "content": q}], step)
                elif p["way"] == "document":
                    t = document(
                        n,
                        base,
                        q,
                        "\n\n".join(done[k - 1] for k in p["after"] if k - 1 in done)
                        or (
                            next(
                                (
                                    words_of(m)
                                    for m in reversed(ms[:-1])
                                    if m.get("role") == "assistant" and words_of(m)
                                ),
                                "",
                            )
                            if len(parts) == 1
                            and re.search(r"\b(this|that|it|above|answer|chat)\b", words_of(ms[-1]), re.I)
                            else ""
                        ),
                        step,
                        typed(ms[-1]),
                        chat_files.material(ms),
                    )
                elif p["way"] in ("image", "video"):
                    t = create(n, q, step, p["way"], ms[:-1], need)
                elif p["way"] == "facts" and not websearch.off():
                    t = careful(
                        n,
                        {
                            **body,
                            "messages": [{"role": "system", "content": base}]
                            + (
                                [{"role": "user", "content": need}, {"role": "assistant", "content": "Noted."}]
                                if need
                                else []
                            )
                            + [{"role": "user", "content": q}],
                        },
                        q,
                        step,
                    )
                if t is None or t is PASS:
                    t = think(
                        n,
                        [{"role": "system", "content": base}]
                        + past
                        + [
                            {
                                "role": "user",
                                "content": (
                                    [{"type": "text", "text": (need + "\n\n" if need else "") + q}] + media
                                    if media
                                    else (need + "\n\n" if need else "") + q
                                ),
                            }
                        ],
                        3500,
                        bool(HARD.search(q)),
                        0.3,
                    )
        except TimeoutError:
            t = "Not done. A film render kept the graphics card busy for 30 minutes. Send this part again later."
        except PermissionError:
            t = "Not done. You pressed No. Nothing was changed."
        except OSError:
            raise
        except Exception as e:
            t = f"This part failed: {type(e).__name__}: {e}"
        done[i] = t.strip()
    if len(parts) == 1:
        return done[0]
    return "\n\n".join(
        f"## {i + 1}. {p['ask'][:110].rstrip('.')}\n\n"
        + re.sub(r"^(#{1,4}) ", r"##\1 ", done[i].replace(MARK, "\n\n"), flags=re.M)
        for i, p in enumerate(parts)
    )


def workflow(n, base, q, step, past, media):
    """A saved workflow, or a large piece of work in stages: requirements, design, tasks, then the tasks one by one. Every stage is a file the user can read and change."""
    F = abilities.flows()
    low = " " + abilities.slug(q) + "-"
    name = next((k for k in sorted(F, key=len, reverse=True) if k in low), None)
    if name:
        parts = []
        for i, x in enumerate(abilities.flow_steps(F[name])):
            m = [{"role": "user", "content": x}]
            P = sort_asks(n, m)
            way = P[0]["way"] if len(P) == 1 else "job" if P or is_job(n, m) else "facts" if lookup(x) else "chat"
            parts.append(
                {
                    "ask": f"{x}\n(Part of the workflow {name}. The user started it with: {q})",
                    "way": "chat" if way in ("setup", "workflow") else way,
                    "after": list(range(max(1, i - 1), i + 1)),
                }
            )
        return (
            several(
                n,
                {
                    "messages": [{"role": "system", "content": base}]
                    + past
                    + [{"role": "user", "content": [{"type": "text", "text": q}] + media}]
                },
                parts,
                step,
            )
            if parts
            else f"The workflow {name} has no steps yet. Its file is in {abilities.FLOWS}."
        )
    file = lambda d, f: os.path.join(d, f + ".md")
    open_ = [
        d
        for d in (
            os.path.join(job_runner.JOBS, x)
            for x in (os.listdir(job_runner.JOBS) if os.path.isdir(job_runner.JOBS) else [])
        )
        if re.search(r"\[[ !]\]", abilities.read(file(d, "tasks")))
    ]
    if open_ and re.search(
        r"\b(continue|go on|carry on|resume|start (it|the tasks?)|do the (rest|tasks?)|approved?|go ahead|yes)\b",
        q,
        re.I,
    ):
        folder = max(open_, key=os.path.getmtime)
        step("Going on with " + os.path.basename(folder))
    else:
        w = lambda what, u, k: think(
            n,
            [
                {
                    "role": "system",
                    "content": base
                    + "\n\nYou plan a piece of work that an assistant will then carry out alone on this Windows PC with Python programs. Write short, exact Markdown. No remarks around it.",
                },
                {"role": "user", "content": u + "\n\n" + what},
            ],
            k,
            False,
            0.2,
        )
        folder = pc_tools.free(
            os.path.join(
                job_runner.JOBS, time.strftime("%d %b %H.%M ") + "Project " + re.sub(r"[^\w ]+", "", q)[:34].strip()
            )
        )
        os.makedirs(folder)
        save = lambda f, t: abilities.write(file(folder, f), re.sub(r"^```\w*\n|\n```$", "", t) + "\n")
        ask = f"THE USER WANTS:\n{q}\n" + (
            "\nEarlier in the chat:\n" + "\n".join(words_of(m) for m in past)[-3000:] if past else ""
        )
        step("Stage 1 of 4: what is needed")
        a = w(
            "Write requirements.md: # title; the goal in two sentences; 4 to 9 numbered requirements, each with one check that shows it is met (When ..., then ...); what is left out; what you assumed.",
            ask,
            1100,
        )
        save("requirements", a)
        step("Stage 2 of 4: the design")
        b = w(
            "Write design.md: the simplest design that meets the requirements: the files to be made and what each does, the data and its shape, the libraries (few, common), how errors are handled, how it is tested.",
            ask + "\n\n" + a,
            1100,
        )
        save("design", b)
        step("Stage 3 of 4: the task list")
        c = w(
            "Write tasks.md: # Tasks, then as few lines as sensible, 2 to 5. One small file or page is ONE task with all its functions; a new task only for a separate file or a part of more than about 150 lines. Each line exactly like: - [ ] what to make or do, with file names, and how to check it (requirement 1, 3). In the order of work; each task leaves something that runs. The last task tests everything against the requirements and writes README.md with how to use it. Only these lines.",
            ask + "\n\n" + a + "\n\n" + b,
            700,
        )
        save("tasks", c)
        if re.search(
            r"\b(only|just|first)\b.{0,30}\b(plan|spec|requirements|design|tasks?)\b|\b(plan|spec)\b.{0,20}\b(only|first)\b|approv|before you (start|build)|wait for",
            q,
            re.I,
        ):
            return f"{a}\n\n---\n\n{b}\n\n---\n\n{c}\n\nThe three files are in `{folder}`. Change them if you like, then write **go on with the tasks**."
    todo = [l for l in abilities.read(file(folder, "tasks")).splitlines() if re.search(r"\[[ !]\]", l)]
    told, last = [], ""
    for i, l in enumerate(todo, 1):
        x = l.split("]", 1)[1].strip()
        step(f"Stage 4 of 4, task {i} of {len(todo)}: {x[:120]}")
        try:
            last = do_job(
                n,
                [
                    {
                        "role": "user",
                        "content": f"{x}\n\nThis is one task of a project. The job folder is the project folder; requirements.md, design.md and tasks.md in it say what is wanted. Read them and the files that exist first. Do only this task.",
                    }
                ],
                step,
                heavy=True,
                folder=folder,
                tag=f"t{i}_",
                say_yes=i == 1,
                steps=14,
                minutes=15,
            )
            good = not last.startswith("**Not finished")
        except (PermissionError, TimeoutError, OSError):
            raise
        except Exception as e:
            last = f"This task failed: {type(e).__name__}: {e}"
            good = False
            step(last)
        t = abilities.read(file(folder, "tasks"))
        abilities.write(
            file(folder, "tasks"), t.replace(l, re.sub(r"\[[ !]\]", "[x]" if good else "[!]", l, count=1), 1)
        )
        told.append(f"- {'Done' if good else '**Not finished**'}: {x}")
    return (
        "**What was done**\n"
        + "\n".join(told)
        + "\n\n"
        + (last or "Nothing was left to do.")
        + (f"\n\nPlan and results: `{folder}`" if folder not in last else "")
    )
