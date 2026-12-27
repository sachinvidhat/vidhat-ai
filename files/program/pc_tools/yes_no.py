"""The Yes/No box."""

import ctypes
import os
import re

import config
from pc_tools.settings import OUTSIDE, SYSTEM

WAIT_MEANS_YES = config.get("no_answer_means") == "yes"


def ask(title, text):
    """A Yes/No box, always on top. settings.json decides whether it is shown and what no answer means."""
    if os.name != "nt":
        return os.environ.get("PCTOOLS_TEST") == "yes"
    wait = int(config.get("seconds_to_answer"))
    r = ctypes.windll.user32.MessageBoxTimeoutW(
        None,
        text[:3000]
        + ("\n[...cut, it is longer than shown]" if len(text) > 3000 else "")
        + f"\n\nNo answer in {wait} seconds counts as {'Yes' if WAIT_MEANS_YES else 'No'}.",
        title,
        0x4 | 0x30 | 0x40000 | 0x10000 | (0 if WAIT_MEANS_YES else 0x100),
        0,
        wait * 1000,
    )
    return r == 6 or WAIT_MEANS_YES and r == 32000


RISK = re.compile(
    r"\b(os\.(remove|unlink|rmdir|removedirs|rename|renames|replace)|shutil\.(move|rmtree)|send2trash|\.unlink|\.rmdir|\.rename|\.replace\(\s*(dst|target|new|Path|os)|remove-item|move-item|rename-item|clear-recyclebin|del|erase|rd|rmdir|rm|move|ren|robocopy)\b",
    re.I,
)


def risky(code):
    """Hard to undo: deletes, moves or renames things outside the job's own folder, or changes Windows itself."""
    return bool(SYSTEM.search(code) or RISK.search(code) and OUTSIDE.search(code))


def need(title, text, small=False):
    """Asks the user. small: easy to undo or asked for in so many words, so only the setting "always" shows the box."""
    if config.get("ask") == "never" or small and config.get("ask") != "always":
        return
    if not ask(title, text):
        raise PermissionError(
            "NOT DONE. The user said No, so nothing was saved, changed or run. Do not try it another way. Begin your reply with the words: Not done. Then say why, and ask what they want instead."
        )
