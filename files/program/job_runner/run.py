"""Works on a job step by step until it is done."""

import json
import os
import re
import shutil
import time

import abilities
import config
import pc_tools
import websearch
from job_runner.files import brief, cut, listing, packages, pictures, show
from job_runner.helper_programs import setup
from job_runner.memory import lighten, recipe, shrink
from job_runner.process import Pen, sh
from job_runner.review import coach, review
from job_runner.settings import EXTRA, JOBS, MINUTES, PIC, PY, RECIPES, STEPS
from job_runner.texts import GUIDE, MORE
from job_runner.toolbox import TOOLS


def run(
    task,
    history,
    media,
    chat,
    step,
    say_yes=True,
    folder=None,
    tag="",
    steps=STEPS,
    minutes=MINUTES,
    files=(),
    about="",
):
    """chat(messages, tools, max_tokens) gives the model's next message. step(text) shows progress. Returns the answer for the user."""
    setup()
    name = re.sub(r"[^\w ]+", "", task.split("\n")[0])[:40].strip() or "job"
    STEPS_, MINUTES_ = steps, minutes
    mine = not folder
    folder = folder or os.path.join(JOBS, time.strftime("%d %b %H.%M ") + name).rstrip()
    if say_yes:
        pc_tools.need(
            "Your AI wants to do a job",
            f"{task[:900]}\n\nIt will write and run its own programs on this PC until the job is done, up to {MINUTES} minutes. This one Yes covers the whole job.\n\nWork folder: {folder}",
            small=True,
        )
    if getattr(chat, "__name__", "") == "ready":
        chat = chat()
    folder = pc_tools.free(folder) if mine else folder
    os.makedirs(folder, exist_ok=True)
    inputs = []
    links = {}
    pen = Pen()
    tools = list(TOOLS)
    given = task.partition("\n\nUse this:\n")[2]
    if given:
        open(os.path.join(folder, "given.md"), "w", encoding="utf-8").write(given)
    for i, (ext, data) in enumerate(media, 1):
        p = os.path.join(folder, f"input_{i}{ext}")
        open(p, "wb").write(data)
        inputs.append(p)
    for f in files:  # copies, so that every earlier version stays as it is
        p = os.path.join(folder, os.path.basename(f))
        if os.path.exists(p) or os.path.getsize(f) > 2 * 2**30:
            inputs.append(f)
            continue
        shutil.copy2(f, p)
        inputs.append(p)
    ff = shutil.which("ffmpeg")
    sysm = GUIDE.format(
        now=time.strftime("%A %d %B %Y, %H:%M"),
        packages=packages(folder),
        ffmpeg="yes, call it with subprocess" if ff else "not found",
    ) + MORE.format(
        skills="; ".join(f"{k}: {d[:180]}" for k, (d, _) in abilities.skills().items()) or "none",
        servers="; ".join(f"{k}: {abilities.about(v)[:120]}" for k, v in abilities.servers().items()) or "none",
        memory=abilities.memory_note(),
    )
    old = recipe(task)
    first = (
        (f"Earlier in this chat:\n{history}\n\n" if history else "")
        + "THE JOB:\n"
        + task
        + (
            f"\n\nThe {len(inputs)} file(s) this is about are copied into the job folder: "
            + ", ".join(p if os.path.dirname(p) != folder else os.path.basename(p) for p in inputs)
            + ". Use them unless the job names another file."
            if inputs
            else ""
        )
        + (f"\n\n{about}" if about else "")
        + (f"\n\nA program that worked for a similar job before. Reuse what fits:\n{old}" if old else "")
    )
    ms = [
        {"role": "system", "content": sysm},
        {
            "role": "user",
            "content": [{"type": "text", "text": first}] + (pictures(show(inputs, folder)) if inputs else []),
        },
    ]
    small = bool(inputs) and all(f.lower().endswith(PIC) for f in inputs) and len(task.split()) < 30
    t0 = time.time()
    steps = []
    asked_risk = False
    n = rounds = quiet = looks = 0
    pressed = False
    outs = []
    stale = 0
    asked = 0
    reviewed = False
    seen = {}
    lastgood = ""
    log = open(os.path.join(folder, "what it did.txt"), "a", encoding="utf-8")
    note = lambda *a: print(time.strftime("%H:%M:%S"), *a, file=log, flush=True)
    note("JOB:", task)
    final = None
    faults = ""
    while n < STEPS_ and time.time() - t0 < MINUTES_ * 60:
        n += 1
        lighten(ms)
        shrink(ms)
        end = pressed or n >= STEPS_ - 2 or time.time() - t0 > (MINUTES_ - 4) * 60
        if end:
            ms.append(
                {
                    "role": "user",
                    "content": "Stop working now. Call finish with the best result you have, and say honestly in not_sure what is missing.",
                }
            )
        m = chat(ms, [t for t in tools if t["function"]["name"] == "finish"] if end else tools, 4000)
        calls = m.get("tool_calls") or []
        ms.append({k: v for k, v in m.items() if k in ("role", "content", "tool_calls") and v} | {"role": "assistant"})
        if m.get("content"):
            note("SAYS:", m["content"])
            step(m["content"].strip().split("\n")[0][:160])
        if not calls:
            quiet += 1
            if quiet > 2:
                final = {"message": m.get("content") or "", "files": [], "not_sure": ""}
                break
            ms.append({"role": "user", "content": "Go on with the tools. If the job is complete, call finish."})
            continue
        for c in calls:
            g = c["function"]["name"]
            extra = []
            try:
                a = json.loads(c["function"]["arguments"] or "{}")
            except ValueError:
                a, g = {}, "broken"
            try:
                if g == "run_python":
                    f = os.path.join(folder, f"step_{tag}{n}.py")
                    open(f, "w", encoding="utf-8").write(str(a.get("code", "")))
                    if not asked_risk and config.get("ask") == "important" and pc_tools.risky(str(a.get("code", ""))):
                        pc_tools.need(
                            "Your AI wants to change your files",
                            f"For this job:\n{task[:500]}\n\nThe next program deletes, moves or renames things, or changes Windows:\n{str(a.get('code', ''))[:1500]}\n\nOne Yes covers the rest of this job.",
                        )
                        asked_risk = True
                    before = {x: (s, t) for x, s, t in listing(folder)}
                    step(f"Step {n}: running a program")
                    code, o, e = sh([PY, f], folder, pen=pen)
                    new = [x for x, s, t in listing(folder) if before.get(x) != (s, t)]
                    r = (
                        (f"Exit code {code}." if code else "Done.")
                        + (" New or changed files: " + ", ".join(new[:30]) if new else "")
                        + "\n"
                        + cut(o)
                        + ("\nERRORS:\n" + cut(e, 2500) if e.strip() and code != 0 else "")
                    )
                    if code == 0 and new:
                        lastgood = str(a.get("code", ""))
                elif g == "look":
                    step(f"Step {n}: looking at the pictures")
                    V = show(a.get("files") or [], folder)
                    extra = pictures(V)
                    r = "\n".join(f"{os.path.basename(p)}: {t}" for p, t, _ in V)
                    for p, t, b in V:
                        seen[os.path.normcase(os.path.abspath(p))] = time.time() if b else 0
                elif g == "install":
                    k = re.findall(r"[A-Za-z][\w.\-]*(?:\[\w+\])?(?:==[\w.]+)?", str(a.get("package", "")))[:5]
                    step(f"Step {n}: adding {', '.join(k)}")
                    code, o, e = (
                        sh([PY, "-m", "pip", "install", "--quiet", "--no-input", "--target", EXTRA, *k], folder)
                        if k
                        else (1, "", "No package name.")
                    )
                    r = "Installed." if code == 0 else "Failed: " + cut(e, 1500)
                elif g == "open_skill":
                    step(f"Step {n}: reading the skill {a.get('name')}")
                    r = abilities.open_skill(a.get("name", ""), a.get("file") or "")
                elif g == "use_tools":
                    k = abilities.slug(a.get("server", ""))
                    S = abilities.servers()
                    if k not in S:
                        r = "Not connected. Connected are: " + (", ".join(S) or "none")
                    else:
                        step(f"Step {n}: connecting {k}")
                        x = links[k] = links.get(k) or abilities.Server(k, S[k], folder)
                        have = {t["function"]["name"] for t in tools}
                        new = [t for t in x.tools if f"{k}__{t['name']}"[:64] not in have][:40]
                        tools += [
                            {
                                "type": "function",
                                "function": {
                                    "name": f"{k}__{t['name']}"[:64],
                                    "description": (t.get("description") or "")[:160],
                                    "parameters": brief(t.get("inputSchema")) or {"type": "object", "properties": {}},
                                },
                            }
                            for t in new
                        ]
                        r = "Ready. You can now call: " + ", ".join(f"{k}__{t['name']}"[:64] for t in x.tools[:40])
                elif "__" in g and g.partition("__")[0] in links:
                    k, _, t = g.partition("__")
                    step(f"Step {n}: {k}, {t.replace('_', ' ')}")
                    r, P = links[k].use(next((x["name"] for x in links[k].tools if x["name"][: len(t)] == t), t), a)
                    r = cut(r, 9000)
                    for j, b in enumerate(P[:2]):
                        f = os.path.join(folder, f"{k}_{n}_{j + 1}.png")
                        open(f, "wb").write(b)
                        extra += pictures(show([f], folder))
                        r += f"\nThe picture is saved in the job folder as {os.path.basename(f)}. If it is a result, give this name in finish."
                        seen[os.path.normcase(os.path.abspath(f))] = time.time()
                elif g in ("web_search", "read_page"):
                    step(f"Step {n}: looking something up")
                    r = websearch.TOOLS[g][0](a)[:6000]
                elif g == "finish":
                    F = [f if os.path.isabs(f) else os.path.join(folder, f) for f in a.get("files") or []]
                    gone = [os.path.basename(f) for f in F if not os.path.exists(f)]
                    blind = [
                        os.path.basename(f)
                        for f in F
                        if f.lower().endswith(PIC)
                        and os.path.exists(f)
                        and seen.get(os.path.normcase(os.path.abspath(f)), 0) < os.path.getmtime(f)
                    ]
                    if gone:
                        r = "Not finished: these files do not exist: " + ", ".join(gone)
                    elif blind and rounds < 4 and not end:
                        rounds += 1
                        r = (
                            "Not finished: you have not looked at the last version of "
                            + ", ".join(blind[:4])
                            + ". Look at it next to the original first."
                        )
                    else:
                        faults = ""
                        if rounds < 6 and not small:  # a short photo edit was already looked at by its maker
                            step("Checking the finished work once more")
                            faults = review(chat, task, inputs, F, folder, str(a.get("message", "")), steps)
                            note("CHECK:", faults)
                        if faults and not re.match(r"\W*OK\b", faults) and not reviewed and n < STEPS_ - 3:
                            reviewed = True
                            rounds += 1
                            looks = 2
                            pressed = False
                            r = (
                                "Not finished yet. A second look found:\n"
                                + faults
                                + "\nFix what is right in this. If a point is wrong, or cannot be fixed, say so in not_sure and finish."
                            )
                        else:
                            final = {**a, "files": F}
                            r = "Finished."
                else:
                    r = "That call was broken. Send it again, with the code in run_python."
            except PermissionError as e:
                if "The user said No" in str(e):
                    log.close()
                    [x.close() for x in links.values()]
                    pen.close()
                    raise
                r = f"Error: {e}"
            except Exception as e:
                r = f"Error: {type(e).__name__}: {e}"
            if g == "run_python":
                L = {x.strip() for x in str(r).splitlines()[1:] if len(x.strip()) > 6}
                if len(L) > 2 and any(len(L & o) > 0.75 * len(L) for o in outs):
                    r += "\n\nNOTE: this shows nothing new, you have seen these lines before. Do not run it again. Try a different idea or call finish."
                    stale += 1
                outs.append(L)
            if g in ("run_python", "look") or "__" in g:
                steps.append((g, cut(str(a.get("code") or a.get("files") or f"{g} {a}"), 500), cut(str(r), 700)))
            if g == "look" and (looks := looks + 1) >= (3 if small else 4):
                r += "\nYou have looked often enough. If a finished result exists and is good, call finish with it. If there is no finished result yet, make it in the next step."
                pressed = looks >= (4 if small else 9)
            note(g, json.dumps(a, ensure_ascii=False)[:3000], "\n->", str(r)[:3000])
            ms.append({"role": "tool", "tool_call_id": c.get("id") or "x", "content": str(r)})
            if extra:
                ms.append({"role": "user", "content": extra})
            if final:
                break
        if final:
            break
        if (stale >= 2 or len(steps) - asked >= 9) and not (small and seen) and n < STEPS_ - 3:
            asked = len(steps)
            stale = 0
            step("Taking a fresh look at the work so far")
            c = coach(chat, task, steps, looks)
            note("COACH:", c)
            ms.append({"role": "user", "content": "A colleague looked at your work with fresh eyes:\n" + c})
            pressed = pressed or "FINISH NOW" in c and n > 5
    for x in links.values():
        x.close()
    pen.close()
    mins = (time.time() - t0) / 60
    note("END", final)
    if not final:
        F = [os.path.join(folder, x) for x, _, _ in listing(folder) if not x.startswith("input_")]
        return (
            f"**Not finished.** I stopped after {n} steps and {mins:.0f} minutes."
            + (" What exists so far may not be right." if F else ""),
            F,
            folder,
            False,
        )
    sure = str(final.get("not_sure") or "").strip()
    bad = bool(faults) and not re.match(r"\W*OK\b", faults)
    if lastgood and not bad and mine:
        open(os.path.join(RECIPES, os.path.basename(folder) + ".txt"), "w", encoding="utf-8").write(
            " ".join(task.split())[:400] + "\n" + lastgood[:7000]
        )
    msg = (
        str(final.get("message") or "Done.")
        + (
            f"\n\n**Please check:** {sure}"
            if sure and not re.match(r"(none|nothing|n/a|empty|no)\b", sure, re.I)
            else ""
        )
        + (f"\n\n**A second check also noted (it can be wrong):** {faults[:500]}" if bad else "")
        + f"\n\n*{n} steps, {mins:.0f} minutes.*"
    )
    return msg, final["files"], folder, not bad
