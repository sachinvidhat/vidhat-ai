# Models

## How they are chosen

The setup measures graphics memory, memory and free disk space and takes the first model in each group of `files/program/models.json` that fits.

| Your PC | Auto uses | Also installed |
|---|---|---|
| 8 GB memory, no graphics card | Qwen 3 VL 4B | voice typing |
| 16 GB memory | Ornith 1.5 9B | Fast, voice typing |
| 32 GB memory, card with 6 GB or more | Gemma 4 26B compact, shared between card and memory | Fast, voice typing, Qwen 4 35B for jobs |
| Card with 20 GB or more | Gemma 4 26B completely on the card | the same |

Pictures need a card with 4 GB and 16 GB of memory; videos 6 GB and 24 GB. The setup adds them when they fit:

| For | Model | Download |
|---|---|---|
| Pictures | Z-Image Turbo | 8.5 GB |
| Videos | Wan 2.2 5B Turbo (non-commercial licence) | 7.2 GB |
| Sounds and music | Stable Audio 3 small | 3.6 GB |
| Speech | Supertonic 3 | 0.5 GB |

See the choice for your PC without installing: `install.bat --plan`.

## Changing a model

`files/models.ini` lists the installed models. Add any GGUF model that llama.cpp can run:

```ini
[my-model]
role = main
name = My model
model = D:\models\my-model.gguf
ctx-size = 16384
fit-target = 500
load-on-startup = true
```

- `role` is `main` (used by Auto), `fast`, or `jobs` (photo, video and data jobs). Only one model per role; remove the role from the old one.
- `mmproj` is the extra file that lets a model see pictures.
- Every other line is passed to llama.cpp as an option.

Restart with `stop.bat` and `start.bat`.

To change what the setup offers, edit `files/program/models.json`: repository, file name, size, and the memory it needs.

## Uncensored models

The default models are versions whose refusals were removed by their makers. For the original behaviour, use the models of Google and Alibaba instead: search Hugging Face for "gemma GGUF" or "qwen GGUF".
