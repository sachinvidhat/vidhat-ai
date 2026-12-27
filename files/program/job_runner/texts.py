"""What the model is told for a job."""

import config

GUIDE = config.instructions("8 jobs on the PC")
MORE = """
- Skills are proven instructions for one kind of job. If one fits, call open_skill first and follow it. Skills here: {skills}.
- Connected tools (MCP) answer with text you can use directly; do not repeat with a program what a tool already gave you. Call use_tools with a name and its tools become available to you. Prefer them for what they are made for, a browser tool for live websites. Connected: {servers}.{memory}"""
