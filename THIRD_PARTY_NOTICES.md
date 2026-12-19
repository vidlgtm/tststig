# THIRD_PARTY_NOTICES — مصادر المقتبس وتراخيصها

## 1) ملفات منسوخة كما هي في `skills/` (نسخ حرفية، بلا مجلدات `agents/` الخاصة بـ Codex)
| المجلد | المصدر | الترخيص وحقوق النشر |
|---|---|---|
| `skills/` مهارات Matt Pocock (grilling، grill-me، grill-with-docs، diagnosing-bugs، tdd، code-review، research، prototype، domain-modeling، codebase-design، improve-codebase-architecture، wayfinder، to-spec، to-tickets، implement، implement-spec، setup-matt-pocock-skills، handoff، wait-what، writing-for-agents، retro، wizard، teach، to-questionnaire، git-guardrails-claude-code) | https://github.com/mattpocock/skills | MIT، Copyright (c) 2026 Matt Pocock، النص في `skills/_licenses/mattpocock-skills.LICENSE` |
| `skills/` مهارات superpowers (brainstorming، systematic-debugging، test-driven-development، verification-before-completion، writing-plans، executing-plans، requesting-code-review، receiving-code-review، dispatching-parallel-agents، subagent-driven-development) | https://github.com/obra/superpowers | MIT، Copyright (c) 2025 Jesse Vincent، النص في `skills/_licenses/obra-superpowers.LICENSE` |
| `skills/security-audit/` | https://github.com/cloudflare/security-audit-skill | MIT، Copyright (c) 2025-2026 Cloudflare, Inc.، النص في `skills/_licenses/cloudflare-security-audit-skill.LICENSE` |
| `skills/humanizer/` | https://github.com/blader/humanizer | MIT، Copyright (c) 2025 Siqi Chen، النص في `skills/_licenses/blader-humanizer.LICENSE` |

## 2) أفكار أُعيدت صياغتها بالعربية في `prompts/METHODS.md` (لا نص منقول)
مصدرها مهارات Matt Pocock وJesse Vincent المذكورة أعلاه، وفكرة «الكشف التدريجي» من https://github.com/thedotmack/claude-mem (Apache-2.0، Copyright 2026 Alex Newman). لم تُنسخ من claude-mem شيفرة ولا ملفات.

## 3) فُحصت ولم تُنسخ (خدمات تُثبَّت)
`thedotmack/claude-mem` و`mvanhorn/last30days-skill`: إضافات تعمل بخدمات وتحديث ذاتي، فنسخة جامدة منها لا تعمل. طريقة تثبيتهما في `skills/INDEX.md`.

## نموذج نص رخصة MIT
النصوص الأصلية الكاملة لكل مصدر (بحقوق نشره) في `skills/_licenses/`. هذا نموذج لنصها:
```
MIT License

Copyright (c) 2026 Matt Pocock
Copyright (c) 2025 Jesse Vincent

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
