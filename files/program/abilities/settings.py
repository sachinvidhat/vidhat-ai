"""Folders and known MCP tools."""

import os

import config
import pc_tools

HERE = config.HERE
SKILLS, FLOWS = os.path.join(pc_tools.OUT, "Skills"), os.path.join(pc_tools.OUT, "Workflows")
MEMORY, SERVERS, SWITCHES = (os.path.join(pc_tools.OUT, f) for f in ("Memory.md", "MCP tools.json", "Switches.json"))
KINDS = ("skills", "mcp", "workflows", "memory")
KNOWN = {
    "playwright": {
        "command": "npx",
        "args": ["-y", "@playwright/mcp@latest", "--allow-unrestricted-file-access"],
        "about": "opens websites in a browser: click, type, fill in forms, read, take screenshots",
    },
    "context7": {
        "command": "npx",
        "args": ["-y", "@upstash/context7-mcp"],
        "about": "current documentation of programming libraries",
    },
    "sequential-thinking": {
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-sequential-thinking"],
        "about": "step by step thinking for hard problems",
    },
}
