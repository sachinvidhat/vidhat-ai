# Installation

## Steps

1. Put the folder where it may stay, on a drive with enough space. A path without special characters is best.
2. Run `install.bat`. It needs no administrator rights.
3. Run `start.bat`. The first start takes up to a minute. It runs in the background without a window; `stop.bat` turns it off.

`install.bat` can be closed and run again at any time. Finished files are kept and a broken download continues.

| Command | What it does |
|---|---|
| `install.bat` | Shows the plan, asks, installs |
| `install.bat --plan` | Only shows which models fit this PC |
| `install.bat --yes` | Installs without asking |
| `install.bat --small` | Leaves out the 28 GB model for photo, video and data jobs |

## What is downloaded

| Part | From | Goes to |
|---|---|---|
| Python 3.12 and packages | Astral, PyPI | `python`, `app\tools` |
| llama.cpp, for NVIDIA, Vulkan or processor | GitHub | `app\engine` |
| ffmpeg, if it is missing | GitHub | `app\tools` |
| Models | Hugging Face | `app\models` |

Model files are checked with the SHA-256 value that Hugging Face publishes.

## Updating

Replace the program files with the new version and run `install.bat` again. Your models, settings and the `AI files` folder stay.

## Moving

Move the whole folder, delete `python` in it, and run `install.bat` again. Models are not downloaded twice.

## Removing

Run `stop.bat`, then delete the folder.

## Common problems

| Problem | What to do |
|---|---|
| "Vidhat AI did not start" | The reason is in `app\server.log`. |
| The model does not load | See `app\engine.log`. Usually memory is short: close large programs, or run `install.bat --small`. |
| Answers are slow | Check that other programs do not use the graphics card or the processor heavily. The speed is shown under every answer. |
| "The web search did not answer" | The free search services limit how often they answer. Wait 15 minutes, or add a key (see [Settings](settings.md)). |
| Windows warns about the .bat file | Files from the internet are marked. Right-click the file, Properties, Unblock. |
| Port 8090 is in use | Another program uses it. Close that program and start again. |
