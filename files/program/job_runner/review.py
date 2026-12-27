"""The second look at a finished job."""

import os
import re

import pc_tools
from job_runner.files import pictures, show
from job_runner.settings import PIC


def review(chat, task, inputs, files, folder, message="", steps=()):
    """A second look by the same model with a clean head: it sees only the request, the original and the result."""
    R = [f for f in files if f.lower().endswith(PIC)][:2]
    T = [f for f in files if not f.lower().endswith(PIC)][:3]
    parts = [{"type": "text", "text": f"The user asked:\n{task[:1500]}\n\nHere is the work of an assistant."}]
    if R:
        O = [f for f in inputs if f.lower().endswith(PIC)][:2]
        for l, F in (("ORIGINAL", O), ("RESULT", R)):
            parts += (
                [{"type": "text", "text": l}]
                + pictures([(p, re.sub(r"sharpness \d+; ?", "", t), b) for p, t, b in show(F, folder)])
                if F
                else []
            )
    for f in T:
        try:
            t = pc_tools.open_file({"path": f})[:3500]
        except Exception as e:
            t = f"({os.path.getsize(f)} bytes, cannot be read as text: {e})"
        parts.append({"type": "text", "text": f"RESULT FILE {os.path.basename(f)}:\n{t}"})
    parts.append(
        {
            "type": "text",
            "text": (
                f"What the assistant tells the user:\n{message}\n\nWhat it really did, last steps:\n"
                + "\n".join(f"{k}: {w}\n-> {o}" for k, w, o in steps[-5:])[-5000:]
                + "\n\n"
            )
            + "Judge like the user who has to use or publish this. Is every statement to the user really shown by the steps, or was something never checked (a folder inside a folder, lost rows, a part of the request)? Look for: something asked for that is missing; things left over that should be gone; smears, halos, odd edges, wrong colours, lost sharpness, a changed face, bad crop; wrong or invented content. If it is good, reply only: OK. Otherwise list at most 3 concrete faults with the fix, in at most 60 words together. A picture may only be a preview; the real work can be files at another place, see the steps. Judge pictures by what you see: the measured sharpness number falls by itself when printed text is removed or light and size change, so it alone is never a fault. Do not invent faults, and do not complain about taste.",
        }
    )
    return (chat([{"role": "user", "content": parts}], None, 500).get("content") or "").strip()


def coach(chat, task, log, looks):
    """A fresh look at work that takes long: what was overlooked, and is it time to stop?"""
    t = "\n\n".join(f"{i}. {k}: {w}\n-> {o}" for i, (k, w, o) in enumerate(log, 1))[-9000:]
    return (
        chat(
            [
                {
                    "role": "user",
                    "content": f"A colleague works on this job:\n{task[:1500]}\n\nThe steps so far, with what came out:\n{t}\n\nLook at it with fresh eyes. In at most 5 short lines: 1) what is already proven or done, 2) what was overlooked or assumed without a check (for example folders inside folders, another format, another reading of the request), 3) the one next step that brings the most. If the job is really done, or more steps only repeat, write FINISH NOW and say which result to give.",
                }
            ],
            None,
            350,
        ).get("content")
        or ""
    ).strip()
