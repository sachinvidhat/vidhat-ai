# Vidhat AI

A private AI assistant that runs completely on your own Windows PC. It answers questions, researches the web, works with your files, and does whole jobs by itself. No account, no subscription, no chat history on anyone's server.

![The chat page](docs/page.png)

## What it can do

- **Answer with sources.** Facts are looked up on the web and every sentence is checked against what was read.
- **Handle several requests in one message.** Each part gets the right way of working: a quick answer, a lookup, research, a document or a job on the PC.
- **Do whole jobs.** It writes and runs its own programs to edit photos and videos, clean up data, rename files, make charts and more, then checks the result.
- **Create pictures and videos.** From a sentence, with sound and music. Ask for changes in the chat. New names and trends are looked up first.
- **Make documents.** Any answer becomes a PDF, Word or Excel file with a download link.
- **Learn new abilities in the chat.** Install a skill from GitHub, let it write its own skill, connect MCP tools such as Playwright, save workflows, and tell it what to remember.
- **See, hear and speak.** Talk with it aloud in English, Hindi and more. Share your screen and it guides you step by step.
- **Keep things private.** Incognito chats, complete deletion with all files, a "No internet" switch and private search through Tor.

## Requirements

| | Minimum | Recommended |
|---|---|---|
| Windows | 10 or 11, 64-bit | 11 |
| Memory | 8 GB | 32 GB |
| Graphics card | not needed | NVIDIA, 6 GB or more |
| Free disk space | 20 GB | 120 GB |

AMD and Intel cards with their own memory are used through Vulkan. Without a graphics card everything works, only slower.

## Install

1. [Download this project](../../archive/refs/heads/main.zip) and unpack it, or clone it.
2. Double-click **install.bat**.
3. Check the plan it shows and press Enter.
4. Double-click **start.bat**. The chat opens at `http://127.0.0.1:8090`. **stop.bat** turns it off.

The setup looks at your graphics card, memory and disk, picks the models that fit, downloads them and checks every file. Everything stays inside this folder: to remove it, run **stop.bat** and delete the folder.

Details: [Installation](docs/installation.md)

## Examples

```
Compare the best phones under 30,000 rupees, make it a one page PDF, and tell me when Diwali is.
These photos are too dark. Make them ready for Instagram.
Find duplicate files in my Downloads folder.
Install this skill: https://github.com/anthropics/skills/tree/main/skills/pdf
Add the Playwright MCP.
Remember that I prefer short answers.
Build a small habit tracker in stages. Show me the plan first.
```

Begin a message with **quick** to get a direct answer without lookups.

## Privacy

The models run on your PC. Pictures, videos, sound and speech are made there too. Only when something is looked up do the search words and the requests for the pages leave it. Nothing else is sent, and chats stay in your browser. See [Privacy](docs/privacy.md) for the complete list.

## Before you use it

- The default models are **uncensored** versions: they rarely refuse. You are responsible for what you ask and what you do with the answers. To use other models, see [Models](docs/models.md).
- Jobs run real programs with your Windows rights. A Yes/No box asks first, and no answer counts as No. You can limit it to risky steps in the [settings](docs/settings.md). Keep backups of important files.
- Some models have licences with conditions. The video model is **for non-commercial use**. See [THIRD_PARTY.md](THIRD_PARTY.md).
- AI makes mistakes. Check important facts, above all on health, law and money.

## Documentation

| Page | About |
|---|---|
| [Installation](docs/installation.md) | Setup, updating, moving, removing, common problems |
| [Using it](docs/using-it.md) | Questions, research, documents, jobs, voice |
| [Skills, tools, workflows, memory](docs/abilities.md) | Everything you can add |
| [Models](docs/models.md) | How models are chosen, changing them |
| [Settings](docs/settings.md) | Every setting |
| [Privacy](docs/privacy.md) | What leaves the PC and what does not |
| [How it works](docs/how-it-works.md) | The parts and how a message travels |
| [What every file does](docs/files.md) | Every file, prompt and limit |

## Licence

[MIT](LICENSE). It builds on [llama.cpp](https://github.com/ggml-org/llama.cpp) and its chat page. Models and other parts have their own licences, listed in [THIRD_PARTY.md](THIRD_PARTY.md).
