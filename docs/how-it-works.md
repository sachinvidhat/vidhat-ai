# How it works

```mermaid
flowchart LR
  P[Chat page] --> S[server]
  S --> E[llama.cpp, one model at a time]
  S --> W[websearch]
  S --> J[job_runner]
  S --> C[studio: pictures, videos, sounds]
  S --> D[documents]
  S --> A[abilities]
  J --> T[Own Python programs, MCP tools, skills]
```

## A message

1. **Sorting.** The model splits the message into its separate requests and gives each a way of working: chat, facts, research, document, job, setup or workflow. A single simple question skips this.
2. **Order.** Requests that need another's result wait for it. Jobs come last, because they may need another model.
3. **Own memory.** Each request works with only what it needs, so long tasks do not fill the model's memory.
4. **Proof.** For every factual sentence the model must copy the words from a source that show it. The program checks that those words exist and that names and numbers agree. What cannot be proven is removed or marked.

## A job

The model gets a folder and a few general tools: run a program, look at pictures, install a package, search, read a skill, connect a tool. It works in small steps, sees every result, and gets a review by a fresh copy of itself before it finishes. A second look also comes when it repeats itself. Good solutions are kept and offered again for similar jobs.

## Files

| Folder | Task |
|---|---|
| `files/program/server` | Page, API, model loading, sorting, answers, research, workflows |
| `files/program/job_runner` | Whole jobs |
| `files/program/studio` | Pictures, videos, sounds |
| `files/program/websearch` | Search and reading pages |
| `files/program/abilities` | Skills, MCP tools, workflows, memory |
| `files/program/pc_tools` | Files, commands, Word, Excel, audio, video |
| `files/program/documents` | Markdown and HTML to PDF or picture |
| `files/program/setup.py`, `models.json` | Hardware check, model choice, downloads |
| `files/program/app` | The built chat page |
| `files/instructions` | What the models are told |
| `ui` | Changes to the llama.cpp chat page and how to build it |

[What every file does](files.md) goes through them one by one.

## Development

The server needs only Python's standard library. Run the tests with `python -m unittest discover tests`.
