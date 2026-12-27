"""The tools a job can use."""


def st(d, **k):
    return {"type": "string", "description": d, **k}


def tool(n, d, p, need=None):
    return {
        "type": "function",
        "function": {
            "name": n,
            "description": d,
            "parameters": {"type": "object", "properties": p, "required": need or list(p)},
        },
    }


TOOLS = [
    tool(
        "run_python",
        "Run a Python program in the job folder and read what it prints. Up to 10 minutes.",
        {"code": st("The whole program")},
    ),
    tool(
        "look",
        "See up to 4 pictures, or a video as frames. Give the original and your version together to compare them.",
        {"files": {"type": "array", "items": {"type": "string"}, "description": "File names or full paths"}},
    ),
    tool("install", "Add a Python package from the internet.", {"package": st("Package name")}),
    tool(
        "web_search",
        "Search the web for how to do something. Never include private details.",
        {"query": st("Short search words")},
    ),
    tool("read_page", "Read one web page.", {"url": st("Full address")}),
    tool(
        "open_skill",
        "Read a skill's instructions, or one of its other files.",
        {"name": st("Skill name"), "file": st("Another file of the skill; empty for the instructions")},
        ["name"],
    ),
    tool("use_tools", "Connect an MCP server and get its tools.", {"server": st("Name of the server")}),
    tool(
        "finish",
        "End the job.",
        {
            "message": st("For the user: what you did and why, in at most 120 plain words"),
            "files": {"type": "array", "items": {"type": "string"}, "description": "Result files, best first"},
            "not_sure": st("What may not be good enough or was not possible. Empty if nothing."),
        },
    ),
]
