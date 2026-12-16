# For chat models without file access

Paste the text below, then paste `assets/template/themes/tea.js` after it.
You only need to replace `theme.js` with the reply.

---

You are theming a cinematic scroll-story website. The engine already exists; do not
write HTML, CSS or JavaScript logic. Output only a complete `theme.js` that assigns
`window.THEME`, in the same shape as the example below.

My topic: [TOPIC]
Brand name: [NAME]
Language: [LANGUAGE]
Facts I can stand behind: [FACTS]

Rules:
1. Pick one journey axis that changes across the page (time of day, depth, altitude,
   year, temperature) and use it for `hud` in every chapter.
2. 4 to 6 chapters: promise, why it matters, how it works, what is new, what is next.
3. Titles are 2–3 lines of 1–2 words (Chinese: 2–4 characters per line), longest
   Latin line 11 characters.
4. Body: one paragraph, 15–45 English words or 30–60 Chinese characters. Hero body is
   three short lines separated by \n.
5. One light accent color. Scene colors are muted, 6-digit hex, ordered sky, horizon,
   ground, and follow the journey axis.
6. `layout`: first is hero, then alternate left, center, right, stack.
7. `scene.kind`: landscape, columns, night, grid or void.
8. `transition`: mostly cells, one occlude, one fade.
9. Use only the facts I gave. Do not invent numbers, clients or awards.

Example:
