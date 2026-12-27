"""Folders, Python and limits of a job."""

import os
import sys

import config
import pc_tools

HERE = config.HERE
JOBS = os.path.join(pc_tools.OUT, "Jobs")
EXTRA = os.path.join(HERE, "job packages")
RECIPES = os.path.join(HERE, "program", "recipes")
PY = next(
    (
        p
        for p in (
            os.environ.get("JOB_PYTHON"),
            os.path.join(HERE, "workshop", "Scripts", "python.exe"),
            config.get("job_python"),
        )
        if p and os.path.exists(p)
    ),
    sys.executable,
)
PIC = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff")
STEPS, MINUTES = 24, 30
