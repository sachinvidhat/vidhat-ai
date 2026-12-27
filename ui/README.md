# The chat page

`files/program/app` is the chat page of llama.cpp with changes: name and logo, colour sets, chats that do not reopen after a refresh, buttons for screen sharing and live talk, and stricter privacy rules.

To build it:

```
git clone https://github.com/ggml-org/llama.cpp && cd llama.cpp
git checkout 525dba5653262812d0a607e9ef1d81a9c74a2fee
git apply ../ui/changes.patch
cd ui && npm install
cd apps/chat && npm run build
python ../../../../ui/finish_page.py dist ../../../../files/program/app ../../../../ui
```

The name comes from `VITE_PUBLIC_APP_NAME`, the logo from `apps/chat/brand`.
