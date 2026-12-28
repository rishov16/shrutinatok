---
title: Shruti Natok API
emoji: 🎙️
colorFrom: indigo
colorTo: yellow
sdk: docker
app_port: 7860
pinned: false
---

The API behind Shruti Natok (https://github.com/rishov16/shrutinatok): any Bengali story into a directed,
full-cast audio drama. The web app on Vercel talks to this Space.

Set these in Settings → Variables and secrets:
- `SARVAM_API_KEY`, `GEMINI_API_KEY` (secrets)
- `ALLOWED_ORIGINS`: the Vercel site's URL, e.g. `https://shrutinatok.vercel.app`
- optional caps: `PUBLIC_VISITOR_RS` (default 25), `PUBLIC_DAILY_RS` (default 60)
