# Settings

Look and chat settings are on the page under **Settings**. The rest is in `files/settings.json`. Restart after a change.

| Setting | Default | Meaning |
|---|---|---|
| `country` | empty | Makes answers fit where you live |
| `ask` | `"always"` | When a Yes/No box asks first. `"always"`: every job, command, change and installation. `"important"`: only what is hard to undo, such as deleting, moving or overwriting your files, opening saved passwords, or changing Windows. `"never"`: no box |
| `no_answer_means` | `"no"` | What counts when nobody answers the box: `"no"` or `"yes"` |
| `seconds_to_answer` | `120` | How long the box waits |
| `voice` | `"F1"` | The voice of Live: `F1` to `F5` or `M1` to `M5` |
| `voice_names` | empty | Names that voice typing should spell correctly |
| `aliases` | `{}` | Other names for the models, for programs that use the API: `{"gpt-4": "main"}` |
| `gpu_lock` | empty | A file `{"pid": 123}` another program writes while it needs the graphics card. The assistant then steps aside |
| `job_python` | empty | Another Python for the job programs |

`"important"` recognises risky steps by reading the program before it runs. That catches the usual ways, not every possible one. With `"never"`, or `no_answer_means` set to `"yes"`, work continues without your approval. Do this only on a PC with good backups.

## What the models are told

Every instruction is a plain text file in `files/instructions`. Change it and restart. [What every file does](files.md) lists all prompts and limits.

## Search key (optional)

Search works without a key. For heavy use, put a free [Tavily](https://tavily.com) key into `files/search key.txt`.

## Using it from other programs

The address `http://127.0.0.1:8090/v1` understands the OpenAI format: chat completions, pictures, JSON output, tools and audio transcriptions. Use `Auto` or a name from `models.ini` as the model. Only programs on this PC can reach it.
