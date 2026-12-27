# Third-party parts

| Part | Licence | How it is used |
|---|---|---|
| [llama.cpp](https://github.com/ggml-org/llama.cpp) and its chat page | MIT, Copyright (c) 2023-2026 The ggml authors | `app/page` is a changed build; the engine is downloaded |
| [ffmpeg](https://ffmpeg.org) ([builds](https://github.com/BtbN/FFmpeg-Builds)) | LGPL | downloaded |
| [uv](https://github.com/astral-sh/uv), [Python](https://python.org) | MIT or Apache 2.0, PSF | downloaded |
| Python packages in `requirements.txt` | see each package | downloaded |
| [LaMa](https://github.com/opencv/opencv_zoo) for removing things from photos | Apache 2.0 | downloaded when first needed |
| Gemma 4, Qwen 3, Qwen 4, Ornith and their changed versions | see each model page on Hugging Face | downloaded |

The licence text of llama.cpp:

> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions: The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software. THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
