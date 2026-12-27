# Third-party parts

| Part | Licence | How it is used |
|---|---|---|
| [llama.cpp](https://github.com/ggml-org/llama.cpp) and its chat page | MIT, Copyright (c) 2023-2026 The ggml authors | `files/program/app` is a changed build; the engine is downloaded |
| [ffmpeg](https://ffmpeg.org) ([builds](https://github.com/BtbN/FFmpeg-Builds)) | LGPL | downloaded |
| [uv](https://github.com/astral-sh/uv), [Python](https://python.org) | MIT or Apache 2.0, PSF | downloaded |
| Python packages in `requirements.txt` | see each package | downloaded |
| [LaMa](https://github.com/opencv/opencv_zoo) for removing things from photos | Apache 2.0 | downloaded when first needed |
| [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp) | MIT | downloaded |
| [audio.cpp](https://github.com/0xShug0/audio.cpp) | Apache 2.0 | downloaded |
| [Tor](https://www.torproject.org) | BSD 3-clause | downloaded |
| [Z-Image Turbo](https://huggingface.co/unsloth/Z-Image-Turbo-GGUF), pictures | Apache 2.0 | downloaded |
| [Wan 2.2 5B Turbo](https://huggingface.co/hum-ma/Wan2.2-TI2V-5B-Turbo-GGUF), videos | [CC BY-NC-SA 4.0](https://huggingface.co/quanhaol/Wan2.2-TI2V-5B-Turbo): **non-commercial** | downloaded |
| [Stable Audio 3 small](https://huggingface.co/audio-cpp/audio.cpp-gguf), sounds and music | Stability AI Community License: free below 1 million US dollars yearly revenue | downloaded |
| [Supertonic 3](https://huggingface.co/Supertone/supertonic-3), speech | OpenRAIL-M | downloaded |
| Gemma 4, Qwen 3, Qwen 4, Ornith and their changed versions | see each model page on Hugging Face | downloaded |

The licence text of llama.cpp:

> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions: The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software. THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
