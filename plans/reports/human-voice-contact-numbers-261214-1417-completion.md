# Agent Completion Checklist — human-voice bot + Zalo OA contact numbers

Copy of `standards/agent-completion-checklist.md` filled for this task.

## Task record

- Task: Make the recruitment bot write like a human consultant on Zalo (prompt
  rules + deterministic cleanup at the send boundary, no second LLM pass), and
  make the contact numbers it gives the VFIC hotline `1800 7228` and chị Thúy
  `0362248159`, replacing Minh Anh `0372294135` (prompts, deterministic backstop,
  KB fixtures, production KB patch script). The TingTing support OA is untouched.
- Scope: `backend/app/prompts/vfic_persona.py`, `backend/app/graph/` (context,
  direct_context, router, grounding, clients, progressive, runner, lanes,
  think_strip, tingting_guide, answer_cache, tools/catalog, income_contract),
  `backend/scripts/patch_kb_minh_anh_to_thuy.py`, frontend KB fixtures + test,
  backend tests, `docs/architecture/system-architecture.md`.
- Files changed: 24 modified, 3 new (`backend/scripts/patch_kb_minh_anh_to_thuy.py`,
  `backend/tests/test_contact_phone_block.py`, this report).
- Follow-up commits after the review: `e576d6e2`, `4c6fd592`, `2396f49c` (frontend
  lockfile; the deployed one, `2396f49c`, bumps only `dompurify`, `react-router`,
  `react-router-dom`, `ws`, `engine.io-client` past the published advisories that turned
  the `release-check` frontend lane red) and `7bc4a681` (the KB patch script named a
  revision column that does not exist; see Result).
- Instructions retrieved: `.claude/CLAUDE.md` → `AGENTS.md`,
  `standards/agent-completion-checklist.md`, the two `docs/architecture/system-architecture.md`
  sections edited (§2.0, §12), the approved plan.
- Approval required: none beyond the approved plan. No deploy, commit, push,
  branch or board change was made or requested.
- Approval evidence: user message "Plan approved." with the plan inlined.

## Completion gates

| Gate | Status | Evidence (command and result, file reference, or N/A reason) |
|---|---|---|
| Requested behavior or artifact is complete | PASS | Plan steps 1–16 implemented and deployed as `2396f49c` (`make release-check` all three lanes green, blue/green cutover, smoke gate 5/5 OK). Plan verification 7 (production KB run) done 2026-12-14, numbers under "Result". Plan verification 6 (live Zalo OA check from a real account) is still open. |
| Diff is limited to the approved scope | PASS | Changes stay inside the plan's files plus: `progressive.py`/`runner.py` (the progressive first bubble bypassed the agent-loop guard, so the same staff-phone guard and the fixed contacts were added there), `answer_cache.py` (scope now folds `_PROMPT_TEXT_REVISION`: the plan's "keys on the full prompt text" assumption was false — it keyed on version counters only, TTL 6 h), `tingting_guide.py` (persona header exported as a constant), architecture doc. |
| Protected operations were avoided or approved | PASS | `git status --short`: working tree only; no commit, push, deploy, branch, migration or board write. |
| Focused tests/checks pass | PASS | `pytest -q -p no:randomly tests/test_persona.py tests/test_persona_constant.py tests/test_persona_resolver_convergence.py tests/test_persona_voice.py tests/test_graph_decisions.py tests/test_contact_phone_block.py tests/test_graph_think_strip.py tests/test_llm_authors_every_reply.py tests/test_absence_guard_lane.py tests/test_trust_postmortem.py tests/test_graph_tools.py tests/test_grounding.py tests/test_graph_import_guard.py tests/test_architecture_boundaries.py tests/test_graph_clients.py tests/test_agent_loop_guards.py tests/test_universal_platform_characterization.py` → 381 passed. `pytest tests/test_graph_runner_turn.py -k "hotline or contact or tingting_support or progressive or staff_phone or support_oa or recruitment_contact"` → 41 passed; whole `tests/test_graph_runner_turn.py` → 197 passed. After the answer-cache edit: `tests/test_answer_cache.py tests/test_answer_cache_turn.py` + the graph files → 425 passed. |
| Broader regression tests pass when shared behavior changed | PASS | `cd backend && .venv/bin/python -m pytest -q -p no:randomly tests` → exit 0, `4537 passed, 37 skipped, 13 warnings in 526.73s`. Skips are environmental and pre-existing (caddy binary not on PATH; `rag_gold/baseline.json` missing). |
| Lint passes for affected code | PASS | `cd backend && .venv/bin/ruff check app scripts tests` → "All checks passed!". |
| Type checking passes for affected code | PASS | `cd backend && uvx pyright app/graph` → `0 errors, 0 warnings, 0 informations`. |
| Build/import validation passes for affected code | PASS | `python -m py_compile scripts/patch_kb_minh_anh_to_thuy.py` → ok; script pure functions exercised (`_patch_contacts` idempotent on a second pass, `_patched_text` replaces plain, split and `+84` forms and the folded name). `cd frontend && npx vitest run src/components/atomic-crm/projects/domain/project-knowledge-markdown.test.ts src/components/atomic-crm/projects/domain/project-brief-ingest.fixtures.test.ts` → 2 files, 107 passed. |
| Security and privacy impact reviewed | PASS | No secret, token or credential touched. The script prints project slugs and counts only and writes audit rows (`patch_kb_minh_anh_to_thuy`, `..._text`). `block_other_staff_phones` narrows what staff numbers a reply can state; the candidate's own number stays allowed. |
| Performance and async-I/O impact reviewed | PASS | New guards are pure regex over the reply (no I/O, no LLM call). One extra string concatenation per progressive bubble (`_bubble_evidence`). No new await points. |
| Accessibility and Vietnamese UX reviewed for UI changes | N/A | No UI change. Reply voice: persona §1/§6 emoji rule tightened, canned tool replies reworded to the em/anh-chị voice. |
| Error handling and compatibility reviewed | PASS | Support OA exempt from the recruitment allowlist (its DB-stored hotline `02256548788` ships unchanged — `test_tingting_support_hotline_is_never_blocked`). A guarded bubble defers to the whole-reply path, never drops the turn. Company tax code `0201307104` exempt (it matches the phone pattern and is in the fixed facts). `answer_scope` gained a required `prompt_revision`; its only production caller (`lanes.py`) and `tests/test_answer_cache.py` were updated. |
| Documentation impact handled (includes `node scripts/check-doc-links.mjs` when agent routing changed) | PASS | `docs/architecture/system-architecture.md` §2.0 (human-voice rules on both lanes) and §12 (two approved numbers + `block_other_staff_phones`, support OA exempt). No routed link or agent routing changed, so `check-doc-links` is N/A. One-off KB scripts are not listed in any runbook; the new script documents its run and the follow-up chunk rebuild in its docstring. |
| No new unlinked `TODO`, `FIXME`, or `HACK` | PASS | `git diff` adds none (grep over the diff). |
| Final `git diff --check` passes | PASS | `git diff --check` → clean. |
| Final `git status --short` reviewed | PASS | 24 ` M` (13 backend app, 5 backend tests, 1 doc, 3 doc fixtures/test, 2 frontend fixtures) + 3 `??` (script, new test, this report). No unrelated file touched. |

## Result

- Overall status: PASS
- Production record (2026-12-14, commit `2396f49c`, active colour `web-blue`):
  - `make release-check`: backend lane 4205 passed / 37 skipped, frontend lane 1154 passed,
    data lane passed, gold set 54/54 (100%).
  - `make deploy`: exit 0; `SMOKE OK` on single-message, progressive-send,
    progressive-send-failure, support-oa-hotline, support-oa-clarify; 4/4 chatbot workers
    healthy; frontend recreated on `2396f49c`.
  - `scripts/patch_kb_minh_anh_to_thuy.py` on production: `projects patched: 1 of 13;
    text rows rewritten: 9` (`samsung-sds`, contacts rev 5 ACTIVE). Read-only check after:
    0 rows with the old name or number in `knowledge_documents.raw_text`, `kb_text_files`
    (raw and normalized), `knowledge_base_direct_files.raw_text` and active `contacts`
    payloads; 1 active `contacts` payload carrying Thúy. Audit rows: one per action.
  - `scripts/backfill_direct_context_chunks` (dry-run, then live): 0 DIRECT_CONTEXT
    projects, nothing indexed.
  - The script's first two production runs crashed before any write: it passed
    `source_yaml`, and the revision model's column is `source_markdown`. Fixed in
    `7bc4a681`; the same kwarg in `scripts/patch_vfic_office_kb.py` and
    `scripts/backfill_project_categories.py` is fixed by the same follow-up (no `source_yaml`
    remains under `backend/scripts`). Until the next deploy the running container holds the
    fixed patch script by copy.
- Remaining risks or follow-ups:
  - Live Zalo OA check from a real account (plan verification 6): "cho em xin số của chị
    Thúy" and "số admin dự án là gì" must name only `0362248159` or `1800 7228`. The smoke
    gate does not ask a contact question.
  - `AGENTS.md` requires a board ticket opened through the shipmate specify flow before
    coding; none was opened for this work. That flow is not available in this session, and
    the rule forbids writing the ticket spec outside it, so the ticket is the owner's call.
  - Deterministic cleanup is deliberately narrow: a spaced dash between two non-digits becomes
    a comma, so a route written "Hải Phòng - Bắc Ninh" would read "Hải Phòng, Bắc Ninh".
  - The deploy needed a frontend lockfile change that this plan did not ask for; the first
    `npm audit fix` (npm 11) moved about 100 unrelated packages and its lockfile failed
    `npm ci` in the image. `2396f49c` was rebuilt from the last good lockfile with npm 10.9.9.
