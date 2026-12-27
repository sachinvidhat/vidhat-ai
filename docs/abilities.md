# Skills, tools, workflows and memory

All of these are plain files in the `AI files` folder. Ask for them in the chat, or edit the files yourself. Each can be turned off: "turn off memory".

## Skills

A skill is a folder with a `SKILL.md`: instructions for one kind of work. The format is the one used by Claude, Copilot and others, so their skills work here too.

| Say | Result |
|---|---|
| Install this skill: *GitHub address* | Installs it. Also works with a zip, a `SKILL.md` link or a folder |
| Find a skill for making presentations | Searches GitHub and the web |
| Make a skill for my weekly report from what we just did | Writes a new skill |
| Change the skill weekly-report: always add a chart | Updates it |

A fitting skill is used by itself. To be sure, name it in your request.

## MCP tools

MCP servers are programs that give the assistant new tools. The file `AI files\MCP tools.json` has the same format as in Claude, Cursor and VS Code:

```json
{
  "mcpServers": {
    "playwright": { "command": "npx", "args": ["-y", "@playwright/mcp@latest", "--allow-unrestricted-file-access"] },
    "example": { "url": "https://example.com/mcp", "headers": { "Authorization": "Bearer KEY" } }
  }
}
```

Say "Add the Playwright MCP" and it is added and tested. Node.js and uv are fetched into this folder if the PC has none. Then ask for something that needs it: "Open example.com with Playwright and take a screenshot."

## Workflows

**Work in stages.** For larger work, ask for stages: "Build a habit tracker in stages." It writes `requirements.md`, `design.md` and `tasks.md`, then does the tasks one by one and ticks them off. Add "show me the plan first" to read and change the files before the work starts, then write "go on with the tasks".

**Your own steps.** "Save a workflow called monthly report: 1. read the sales file in Documents, 2. make a chart, 3. write a one page PDF." Start it with "Run the workflow monthly report for November."

## Memory

"Remember that I live in Pune." "Forget that I live in Pune." "What do you remember?" Everything is in `AI files\Memory.md`. Passwords and card numbers are not saved.

## Safety

Skills and MCP servers from the internet can contain programs that run with your Windows rights. Install only what you trust. Before anything is added, a box shows where it comes from and whether it brings programs. Remote MCP servers receive what you ask them.
