"""Deletes results for good, and those of incognito chats when they close."""

import os
import shutil

import job_runner
from server.texts import OWNER, SECRET


def wipe(folders, everything=False):
    """Deletes result folders for good, not into the bin. Only folders directly inside Jobs."""
    root = os.path.realpath(job_runner.JOBS)
    n = 0
    recipes = (
        job_runner.settings.RECIPES
    )  # programs that worked, kept to do similar jobs faster: they go with their job
    for f in os.listdir(recipes) if os.path.isdir(recipes) else []:
        if everything or f[:-4] in {str(x).split("/")[0] for x in folders}:
            os.remove(os.path.join(recipes, f))
    for f in (os.listdir(root) if everything and os.path.isdir(root) else {str(x).split("/")[0] for x in folders}):
        d = os.path.realpath(os.path.join(root, f))
        if os.path.dirname(d) == root and os.path.isdir(d):
            shutil.rmtree(d, ignore_errors=True)
            n += not os.path.exists(d)
    return n


def sweep():
    root = job_runner.JOBS
    return wipe(
        [f for f in (os.listdir(root) if os.path.isdir(root) else []) if os.path.exists(os.path.join(root, f, SECRET))]
    )


def folders_of(chats):
    """The result folders these chats made, also those of stopped jobs."""
    found = []
    for f in os.listdir(job_runner.JOBS) if os.path.isdir(job_runner.JOBS) else []:
        try:
            with open(os.path.join(job_runner.JOBS, f, OWNER)) as h:
                if h.read().strip() in chats:
                    found.append(f)
        except OSError:
            pass
    return found
