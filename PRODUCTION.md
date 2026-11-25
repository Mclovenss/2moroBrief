# 2moroBrief production

Use this same workflow from Claude Code, Codex, Gemini Antigravity, or a terminal. The Python swarm workers are deterministic specializations, not paid LLM sessions. Spend model context on research, script judgment, and inspecting the contact sheet; let the CLI handle capture, timing, mixing, previews, rendering, and draft packaging.

## Operator scope

For ordinary video requests, follow the production and repair boundary in AGENTS.md. The model researches and prepares story-specific inputs; the existing pipeline performs production. The user authorizes immediate, narrow fixes to errors affecting the requested video, including necessary pipeline code, configuration or dependency repairs. Read status/error reports, diagnose the cause, fix it, run focused checks, and resume the interrupted run without redundant permission requests. Briefly report repairs and verification. Preserve the approved design and workflow; avoid unrelated refactors and never bypass factual, quality or publication gates. Report unresolved capability or user-only authentication blockers accurately.

## One-time setup

Use Python 3.11+ and Node. A local `.venv` is provided on this machine.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-production.txt
.\.venv\Scripts\python.exe -m playwright install chromium
cd remotion/2morobrief-render
npm ci
```

Local Kokoro Heart handles narration in its dedicated environment. The existing Torch/torchaudio environment handles acoustic alignment only. Override machine paths with `KOKORO_PYTHON`, `KOKORO_MODEL_DIR`, `ALIGNMENT_PYTHON`, `FFMPEG_PATH`, or `PAINTED_STOIC_PATH` when moving machines. Narration never reads a Google TTS key or falls back to a cloud service.

## Local Kokoro Heart setup

The selected narrator is Kokoro v1.0 **Heart (`af_heart`)**, American English, generated entirely on CPU. The pipeline uses `tools/kokoro_tts.py` through `tools/kokoro/.venv/Scripts/python.exe`; it does not import Torch into the general production environment. Generation uses eight CPU threads, native speed `1.0`, and process-only `torch.backends.mkldnn.enabled = False` because the Windows CPU benchmark showed slow MKLDNN initialization. No host driver or global networking setting is changed.

The dedicated Python 3.11 runtime is installed from `requirements-kokoro.lock`. On a new machine, explicitly install the runtime and download the approved model assets during setup, then run `./produce.ps1 doctor`. Generation itself never downloads files. Use CPU Torch from `https://download.pytorch.org/whl/cpu`, with the pinned package lock and the official `en_core_web_sm` wheel URL retained in that lock. For example, using uv: `uv venv --python 3.11 tools/kokoro/.venv`, then `uv pip sync --python tools/kokoro/.venv/Scripts/python.exe --extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match requirements-kokoro.lock`.

Local assets come from `https://huggingface.co/hexgrad/Kokoro-82M/resolve/f3ff3571791e39611d31c381e3a41a3af07b4987/` and must be stored under `tools/kokoro/models`:

| File | SHA-256 |
| --- | --- |
| `config.json` | `5abb01e2403b072bf03d04fde160443e209d7a0dad49a423be15196b9b43c17f` |
| `kokoro-v1_0.pth` | `496dba118d1a58f5f3db2efc88dbdc216e0483fc89fe6e47ee1f2c53f18ad1e4` |
| `voices/af_heart.pt` | `0ab5709b8ffab19bfd849cd11d98f75b60af7733253ad0d67b12382a102cb4ff` |

`doctor` verifies local assets, package versions, and the fixed voice. The generator sets Hugging Face/Transformers offline modes and blocks socket connections within its own process. Missing or mismatched assets/dependencies fail clearly; there is no Google invocation or cloud fallback. `tools/gemini_tts.py` is a retired compatibility entrypoint that only reports this change. Gemini research/image services and YouTube authentication remain separate.

New briefs may omit `narration` entirely to use Heart. Explicit settings must use `{"engine":"kokoro","voice":"af_heart","model":"kokoro-v1_0","pace":"natural"}`. Remove or update explicit Google/Chatterbox narration settings before regenerating an old brief. Historical outputs are retained; their narration caches cannot be reused for Heart because cache identity includes the model, voice, dependency versions, generator code, settings, and actual WAV hash. `NARRATION_ENGINE` no longer changes narration routing.

The listening reference is `reference/channel_voice_reference_20s.wav`, and the fixed Heart CTA master is `reference/outro_narration.wav`, staged automatically to the renderer. The reference is not a cloning input. Listen to new narration and technical names before approval; automatic decoding and forced alignment do not establish pronunciation quality.

## Each video

### Source, voice and recorded review gates (September 24, 2026)

Prepare the brief with verified primary passages first, run `plan`, then run these checks before generating images:

```powershell
./produce.ps1 source-check --brief "runs/<slug>/brief.json"
./produce.ps1 voice-check --brief "runs/<slug>/brief.json"
```

These commands require the complete brief/shot plan but no cutout or thumbnail files. `source-check` retrieves the sources and binds `source_verification.json` to the brief. It checks matching excerpts, statistics and quotes; it does not establish semantic support or verify the page's publication date. Read the actual primary record and preserve its qualifications: proposed is not demonstrated, a laboratory result is not clinical success, and a general rights page is not evidence of a specific complaint. Verify dates from the publisher's record, not an aggregator or retrieval timestamp.

`voice-check` repeats source checks, generates narration and acoustic captions, and returns `needs_listening_review`. Listen to the complete narration against the script and pronunciation references before spending on images. Correct copy, pronunciation or delivery and repeat as needed. The full `run` reuses matching audio; changes to speech settings, the reference voice, generator or processing code invalidate that cache. Continue `doctor`, `pretest`, `verify`, and `run` with all required assets. Store real-person photo references under the run's `references/` directory and use relative `reference` paths in the brief so the package remains portable.

Production creates a pending `editorial_review.json`, linked from `review.html` and copied into Draft. Perform the actual review in the package that will be approved, then record it and validate:

```powershell
./produce.ps1 review-template --run-dir "<package>"
./produce.ps1 review-check --run-dir "<package>"
```

The template binds the script, sources, rendered video, sound, captions, visual assets, quality reports and upload metadata to SHA-256 hashes. Fill `reviewer` and `reviewed_at` (ISO timestamp with timezone) after reviewing. Each `checks` entry needs `status: "passed"` and concrete `notes`; `upload_metadata` may be `not_applicable` only while `upload.json` is absent. Every sentence needs `status: "supported"`, declared primary `source_urls`, and notes explaining support and qualifications. Label editorial conclusions as such in those notes. Every source needs `status: "verified"`, `publication_evidence` locating the real publication date, and `source_role`. Resolve each timed finding with `resolved` or `accepted_after_review` and specific notes describing the repair or actual inspection. Never dismiss a whole weak-word cluster without listening to it.

This record is an operator's evidence of work, not an automated truth verdict. Do not fill checks without performing them. If full listening or another required capability is unavailable, leave its check pending and report the limitation. Draft can remain pending; Final and upload cannot. Do not ask the user for an extra approval merely to fill this record. Their existing separate Final approval and public-publication rules remain in force.

`review-check` also rejects failed runs, stale source reports, mismatched narration/mix hashes and captions that differ from the audio-bound acoustic timings. Changed artifacts invalidate the review; rerunning `review-template` archives previous notes in `review_history/` before creating a pending record. Adding or editing `upload.json` requires renewed editorial review, but does not change the production hash approved for Final.

On explicit user Final approval, `approve` verifies the video and current review, then writes `approval.json`. Final packages are immutable: unchanged repeat approval preserves receipts; changed production needs a separately named revision. Draft refresh archives the previous folder under `2moroBrief Draft/.history/`, preserving its review notes. These archives require periodic deliberate disk housekeeping. Upload checks the current review and Final production hash before any network action. It selects the newest dated package even when incomplete and reports missing files instead of silently uploading an older video.

Legacy packages are not silently grandfathered into these gates. Missing source/audio bindings or review records block a future approval/upload until they have been properly verified; never invent bindings, copy an approval from another package, backdate sources, or stamp a new audio hash onto old timings. `source-check` retains the current-week rule for news; it is not an archival migration command. If an older package cannot satisfy the current workflow, report that specific compatibility limitation before proposing a migration. Existing delivered media and saved upload receipts are not modified by installing these changes.

### Screenshot swarm quality and recovery (September 23, 2026)

Keep using `produce.ps1 pretest` and `produce.ps1 run`. Both now use the same source navigation, locator, stable-bounds and exact-text visibility implementation. A text target must have one visible match, complete visible text and measured highlight lines. Clipped endings, ellipses, hidden words, partial overlays and ambiguous matches fail; text evidence no longer falls back to a paragraph outline. Chart/table selectors without `target_text` retain their existing outline treatment and need visual review. Capture remeasures the evidence after the screenshot and rejects movement between the measurement and pixels.

`capture_readability.json` evaluates the crop using the renderer's own geometry at a 360-pixel phone width. It warns about small proving-line boxes and dense text relative to the reading hold. The production run also writes `capture_phone_sheet.jpg`, which shows unchanged passage pixels at that scale. This sheet is a crop inspection aid; the Remotion previews remain the actual full-layout review. Readability warnings are advisory, not proof of semantic relevance or an editorial pass.

`harvest_plan.json` assigns every target to a named worker before navigation. Known domains retain their specialist; new government domains use CivicHarvester; unclassified domains are explicitly reported and default to NewsHarvester. A capture may set optional `"agent": "DisclosuresHarvester"` (or another existing worker name) when its source needs an explicit assignment. Domain ownership remains exclusive, and an exhausted worker does not spill its work to an unrelated agent.

The coordinator runs at most two isolated Chromium sessions for independent domains. Sync Playwright objects stay on their own threads; each session gets a fresh browser context. Same-domain jobs remain serial. Reservations and acceptance stay under the coordinator; new captures are committed in plan order so network completion speed cannot decide duplicate winners. Chromium request-stage interception checks redirects before requesting their destinations, including destinations already planned for another capture. The standalone harvester accepts `--concurrency 1` for diagnosis; two is the production default.

`harvest_checkpoint.json` saves a reservation before navigation and accepted metadata immediately after each capture. Resume preserves attempt counts, domain/URL ownership and redirect reservations. Successful images are reused only when their source specification, capture rules, image hash, dimensions, geometry and complete-text witness remain valid. A failed transient request may be attempted once more by resuming the same run; unchanged blocked/ambiguous/clipped targets need an input repair first. No target gets more than two attempts, and each worker retains its five-attempt total across resumes. A changed target ID cannot reclaim an already attempted URL. Corrupt images never receive a cache pass. Do not delete checkpoints to reset quotas.

`swarm_harvest_summary.json` includes every target's result, routing, elapsed time, reuse count, failure category and next action. Quota overflow is reported rather than silently dropped. The run directory has an OS-held harvest lock, released automatically if the process exits. Existing whole-capture caches remain supported when they satisfy the stricter checks; older text captures without a complete-visibility witness must be captured again on a future production run. Existing delivered packages are unchanged.

### Passage readability and shot review (September 23, 2026)

The shared evidence renderer now sizes surrounding context to the measured passage instead of placing every short sentence inside a 400-pixel page crop. Authentic screenshot pixels, full paragraph width and every proving line stay intact. Charts retain their measured bounds; `tightCrop` remains available. Page-edge fades stay outside the evidence. Evidence cameras honor push-in, pull-out, both pans, drift-up, static and the existing `amount` setting, within bounds that protect the passage and screenshot coverage. The highlighter finishes within the first third of a shot, capped at 1.2 seconds, leaving time to read. Globe/orbit motion, cutout placement, captions and shot timing remain unchanged.

Every preview pass now writes a portable `review.html`. Open it in a browser to compare each spoken sentence with its displayed target and source claim/excerpt/date, inspect all preview frames, play the narration alone, and seek the final video to timed review flags. The final video becomes playable after rendering completes. The page uses only local assets and needs no service or network connection; opening a source link is the only external navigation. It never grants approval or certifies a claim.

`preview_contact_sheet.jpg` is a compact overview with one representative frame per shot and thumbnail guides. Inspect **all** frames in `review.html` or `review/shot-XX-N.jpg`: these separate sheets contain up to six 360-pixel-wide phone views each, including cutout onsets and overlapping pairs. `quality_review.json` lists these sheets and carries source/narration mappings. Its timestamps use the renderer's frame counts and transition overlap when available. Reading-density flags call out passages that need inspection after the marker finishes. A copied Draft/Final reads its own previews rather than depending on the original run's absolute paths.

Stat grounding also checks the declared source excerpt, in addition to the live page and claim. An identical number elsewhere on the page cannot rescue an excerpt about something else. This remains a text-match check: the reviewer must verify metric, units, comparison, source authority and actual publication date.

Both source-date validators enforce the current ISO calendar week (Monday through today), as well as rejecting future dates. A saved brief's `date` does not override today's production date. The explainer exception remains evergreen with real, non-future dates. This fixes the former rolling-seven-day behavior that could admit last week's news.

Regression checks: the Python suite, `npm run lint`, and `node test_evidence_geometry.cjs` in the Remotion project. Visual comparison fixtures live in `runs/production-readability-qa-20260923`; they contain archived material for design inspection and are not a newly verified story or publication package.

### Story plan and review improvements (September 23, 2026)

Start with `./produce.ps1 plan --brief runs/<slug>/brief.json`. This offline command accepts a partial brief and writes `story_plan.md` and `story_plan.json` alongside it. It does not generate assets or modify the brief. Use `--output-dir <folder>` for a separate audit. It exposes missing source records, narration/evidence mismatches, repeated captures, long sentences and repetitive layouts before spending time on images or narration. Its advice is not live verification or an approval signal; keep pretest, verify and all existing production gates.

Use the plan to improve every handoff:

1. **Research:** select the primary passage first, record claim/date/excerpt, and write only the claim it supports. The source target and spoken sentence appear together in each beat.
2. **Script:** stakes in the opening, then evidence and explanation, a limitation where relevant, and one concrete takeaway. Aim for 70–80 words across five or six short sentences. Do not pad an ending with a generic follow request.
3. **Storyboard:** review the per-beat duration estimate, source target and cutout subject. Use a stat for a meaningful number, a quote for exact words, and an evidence card for a proving passage. Three identical layouts trigger advice, not a requirement to invent variety.
4. **Images:** test the thumbnail first, verify its safe crop, then validate the first transparent cutout before creating the others. Use existing approved art direction and identity references.
5. **Voice and sound:** after narration the plan is refreshed with measured sentence durations. `status` now distinguishes source verification, capture, narration, alignment, audio mastering, preview rendering, video rendering and Draft staging. Read the timestamps as checkpoints, not proof a process is still alive.
6. **Graphics and edit:** stat cards separate units from values and preserve decimal precision; quotes appear with their attribution immediately; source headers are larger and wrap; editorial headings have a reserved band above the evidence. Keep headlines under 90 characters and at most three lines, stat captions under 150 characters, and quotes short enough to read in their shot. Use `tightCrop: true` when the full measured passage benefits from a close reading window. Never retype or alter source pixels.
7. **Review and delivery:** `quality_review.json` includes timed priorities for long holds, dense quotes, uncertain caption words and out-of-range measured audio. `review_checklist.md` travels with the Draft. Review it, the phone-size contact sheet, complete video/audio, thumbnail crop and sourced upload metadata. Only explicit user approval promotes Final; live publication is separate.

Silent layout fixture: `GraphicsPreview` in Remotion. It contains sample content and an archived source capture, not a publishable story. Decimal-preservation check: `node test_graphic_text.cjs`.

### Bounded preparation and model handoff

Save work before expensive calls. After verifying the core story, create the story run directory and save the source records, script/brief in progress, and `production_progress.json`. A partial brief is a checkpoint, not permission to bypass verification. Update the progress file after each completed stage or failure, using `stage`, `started_at`, `updated_at` (ISO timestamps), `attempts`, `last_error`, and `next_action`. Keep credentials and raw provider responses out of it. Once `run` starts, the pipeline maintains the file itself (attempt count, `pipeline_running`, `failed_<stage>` with the error, or `draft_staged`) and keeps any extra fields the model wrote; models only write it during preparation. `./produce.ps1 status --run-dir <run>` now shows preparation inventory even before the pipeline has started; file presence does not establish asset validity.

Generate the required thumbnail early, before investing in all cutouts. This tests the actual image provider; doctor cannot do that. If image generation returns a capacity/unavailable/rate-limit failure, allow at most one delayed retry for that asset, honoring any provider retry interval. Preserve identity references and prompt constraints on retries. If the retry fails, or a call remains unresolved for five minutes, save `image_handoff.md` with the exact error summary and required assets, report the blocker immediately, and continue only independent preparation. Do not launch duplicate generation calls while one is unresolved. Do not spend an hour waiting, claim an alternate provider is connected without testing it, or write a replacement thumbnail generator. Resume from the saved handoff with a working approved provider.

For transparent cutouts, verify the first result's native dimensions and actual alpha before requesting the rest. If the provider returns JPEG/checkerboard/opaque output, record the limitation. Reuse suitable approved transparent assets or hand off to an image-capable session; do not repeatedly generate incompatible output or install/build a background-removal workflow during ordinary production. Required cutout quality and provenance remain unchanged.

Keep research bounded by the claims: stop discovery once each script claim is grounded and enough distinct relevant shot targets exist. Batch independent source retrieval. Use the shared screenshot harvester, never one-off capture scripts that lose its audit/ownership/quota checks. Allow at most two locator attempts for a target within the existing five-attempt worker cap; then choose a different verified source or revise the shot plan. Do not repeatedly reopen a blocked source or invent a URL. Save each useful result instead of retaining it only in chat.

Reuse valid assets and the same run directory. Do not restart narration or rendering merely because the model changed. Read status/errors first, make the smallest input repair, and let the shared cache decide reuse. Report completed stages and concrete blockers at least once a minute when tool calls allow; do not describe pre-production asset work as rendering. These are operator instructions; they cannot interrupt a provider call or guarantee latency in an external app.

Use the polished flow confirmed September 13, 2026: concise opening/takeaway, readable editorial headings where useful, clean evidence crops, exact attributed quotations, narration-matched cutouts, acoustic captions with short-gap continuity, measured audio, and cleared thumbnail titles. Retain the approved background and Draft review process.

**Every screenshot must be unique within the video, including opening/closing shots and both split-screen panels.** There is no bookend exception. A different crop, zoom, label, filename, or capture ID does not make the same image new. Plan enough distinct verified targets before harvesting. The shot-plan gate rejects reused capture IDs before production; the shared harvester and capture-cache validation reject duplicate URLs, identical files, and perceptually similar images. Keep worker quotas and domain ownership; if a target fails, repair the source plan or revise the scene rather than repeating a screenshot. Continuous display within its original shot is allowed. This applies moving forward, without changing existing delivered packages.

1. Retrieve primary sources before writing a script. RSS search is discovery, not verification. **PERMANENT STRICT RECENCY INVARIANT (THIS WEEK ONLY / TODAY OR YESTERDAY)**: We **ONLY grab news and everything that happened THIS WEEK**, preferably within **today or yesterday** news. AI releases, news events, votes, hearings, executive/regulatory actions, court rulings, and scientific breakthroughs must have occurred or been officially reported **THIS WEEK (at most 7 days prior to production, preferably 0–1 days old)**; every `sources` date must fall inside that window or `verify`/`run` reject the brief. Older articles, previous legislative sessions, past-year events, and multi-year-old studies are strictly prohibited. The one exception is the evergreen `explainer` lane (AGENTS.md, Explainer lane rules): its datasets, statutes and reference works may be any age, but each still carries its real publication or dataset date. Store verified source publication dates, claim mappings, URLs, and preferably exact `excerpt` evidence in `sources`.
2. Write `runs/<slug>/brief.json` with the top-level `lane` (`ai`, `future`, `politics` or `explainer`; see AGENTS.md, Channel scope). Narration scripts must follow the speech continuity rule: strictly words, commas, periods, and quotes only (never hyphens `-`, em/en-dashes `—`/`–`, colons `:`, semicolons, or symbols; spell out numbers and replace hyphens with spaces to preserve speech preparation and caption token boundaries). Captures use safe unique `id`, `url`, and preferably `selector` or `target_text`; the swarm measures the actual bounds. Keep distinct URLs/domains within the documented worker quotas. Each shot still requires an initial valid `bbox` and `duration`; audited capture bounds replace it during the run. For new briefs, harvest first to obtain these values rather than guessing.
   **Script pacing and hook (updated September 24, 2026):** Clarity takes priority over a fixed runtime. Start around 60 to 75 words, fewer for technical stories; use the sentence and syllable estimates from `plan`, not the old 2.4-words-per-second assumption. Write 5 or 6 short sentences, preferably 10 to 14 words each, with `shotTiming: "sentences"`. Keep the opening at 12 words or fewer and other sentences at most 18. One idea per sentence. State who benefits or loses, remove filler, explain an unfamiliar term in plain English before adding details, and avoid stacking scientific names, isotope numbers and abbreviations in one breath. Preserve the exact scientific meaning, study stage, numbers and quoted words. Cut or split copy that will not fit comfortably; never accelerate the narrator to hit 32 seconds. Spell out numbers. Familiar acronyms may stay in captions, but listen to how the voice actually says them and use sourced TTS-only pronunciation entries when needed. Every additional sentence needs its own shot and distinct evidence. See Narration clarity below.
3. Generate the required approved-provider AI thumbnail into that run as `thumbnail.jpg`, 9:16 and at least 720px wide. Thumbnails must feature a prominent, bold, high-contrast title (2–5 words placed lower in the upper-middle area, clearly legible on mobile feeds). The pipeline checks the file/geometry; provider provenance still requires editorial review.
4. Prepare the mandatory 3-6 cutouts and their brief entries using the permanent cutout standard below.
5. Run the checks and production:

```powershell
./produce.ps1 doctor
./produce.ps1 verify --brief runs/<slug>/brief.json
./produce.ps1 run --brief runs/<slug>/brief.json --run-dir runs/<slug>
./produce.ps1 status --run-dir runs/<slug>
```

Before `run`, execute `./produce.ps1 pretest --brief <brief>` (AGENTS.md, Evidence targets): it checks every capture target in headless Chromium and reports bbox and highlight line count, or the exact rejection reason, without spending harvest attempts. After upload, `./produce.ps1 retention --run-dir <package>` reports audience retention per shot.

`run` executes live evidence checks before narration/rendering. Inspect `source_verification.json` for failed URLs, unavailable pages, unmatched exact quotes, or numbers absent from source claims/pages. These checks cannot establish semantic truth or that a numeric match describes the intended metric: review source context. The audit retries bot-walled sources (congress.gov, AP, Politico) through the harvester's Chromium and reads PDF primary records (court opinions, bill text, agency reports) with pypdf; a source that still fails needs a different readable primary page. Never replace blocked evidence with invented evidence.

New screenshots preserve publisher styling, reserve domain/URL ownership before navigation, reject tiny or missing targets, and produce `assets.json`, `contact_sheet.png`, and `swarm_harvest_summary.json`. The cache verifies target inputs, measured bounds, image hashes, and dimensions. The maximum is five attempts per worker, including failures, so a bad target cannot trigger unbounded retries.


## Permanent cutout production standard

Every new production, including rerenders through the shared CLI, requires **3-6 relevant transparent cutouts**. This is a required part of planning, asset preparation, rendering, and visual review, not an optional effect. Claude, Codex, and Gemini Antigravity follow the same gate. Existing archived/Final videos are not retroactively modified.

Plan a cutout alongside the sourced script: identify its subject, narrative purpose and a stat/evidence shot where it helps explain the story. Generate a clean transparent PNG using an available image tool, or reuse an appropriate existing asset with recorded provenance/usage rights. Do not add a person unrelated to the news or present a generated illustration as documentary evidence. Reuse suitable assets to save generation cost; the deterministic renderer adds motion without model calls.

Store each original under `runs/<slug>/cutouts/` and add this required top-level field to `brief.json`:

```json
"cutouts": [{
  "file": "dna.png",
  "subject": "Human DNA",
  "purpose": "Anchor the opening DNA-variant statistic visually",
  "provenance": "Provider, creation date, origin and usage rights; note conceptual illustrations",
  "shot": 0,
  "narrationPhrase": "single-letter changes",
  "duration": 4
}]
```

`shot` is zero-based; each cutout uses a stat or evidence shot and a distinct PNG; multiple cutouts may share a shot. `narrationPhrase` must uniquely match the actual script and belong to its assigned shot. Choose a phrase that names or explains the depicted subject; document that relationship in `purpose`. The pipeline derives `start` from the corresponding caption-word onset (with a 0.12s entrance lead), accounting for transition overlap. Manual start estimates are not used. `duration` is a requested hold in seconds, shortened to fit the shot; an appearance that cannot cover its phrase or last two seconds fails. Each appearance lasts 2–6 seconds, with at least 0.4 seconds clear at both shot boundaries. The fade starts after the final matched word; the pipeline may extend a requested hold within the six-second limit to cover the phrase and fade, or reject it if the shot cannot fit. Word timing follows the acoustically aligned narration caption timeline: a reviewed `aligned_words.json` when supplied, otherwise automatic local alignment in `acoustic_words.json`. Alignment failures must be fixed; estimated word timing is not a fallback. Inspect phrase-onset and active-time previews and check timing against the voice; automatic word matching does not prove the image is semantically appropriate. Subject labels have a 40-character limit. PNGs need genuine alpha transparency (at least 10% fully transparent pixels), a visible subject, and at least 1024px on each side. Fake checkerboards/opaque images are unacceptable; inspect the edges visually. `verify` and `run` reject missing plans/assets/provenance or invalid timing; `run` checks before narration and again after measured sentence timing. Fix the asset or plan when blocked; never silently skip cutouts.

Read `CUTOUTS.md` for the shared asset prompt and review standard. The renderer automatically applies cardboard-subject-fit-v6: a warm-white silhouette border, subtle cardboard thickness, raised shadow, directional entrance and steady hold. The 368px effect area includes a 16px safety inset for the subject. Keep source PNGs transparent; all backing and motion are added by code. See CUTOUTS.md.

The renderer reserves y=72–472 for animated cutouts, and moves the selected shot's evidence/stat area to y=480–1330 for the entire shot. It uses a short restrained entrance, reading hold and fade, with no caption overlap or mid-shot layout shift. Other shots retain their larger screenshot layout. Evidence cards now use 32px source padding (previously 60px) and a 400px minimum context height (previously 460px), enlarging the measured heading/text region without cropping that region. Choose stat/evidence shots rather than placing cutouts over full-bleed, split or quote layouts.

`cutout_manifest.json` records provenance, transparency bounds, timing and content hashes. Hash-named staged assets invalidate renderer/preview caches when pixels change. Every cutout gets a dedicated active-time preview, included in `preview_contact_sheet.jpg` and `quality_review.json`. Inspect relevance, clean alpha edges, label readability and screenshot/caption clearance, then watch the Draft. The package includes original cutouts and the manifest. Draft/Final/publication gates remain in force; no automatic approval is implied. Actual engagement gains must be measured from channel analytics.

## Sound and captions

The quality upgrade adds a speech-friendly soundtrack EQ (90 Hz highpass, 10 kHz lowpass, and a gentle 2.5 kHz dip), longer music fade-out, and deterministic starting positions in long tracks. Set optional `musicStart` in seconds to choose a specific point within the approved track. No new music licensing or model call is involved. `audio_master_report.json` now includes `measured_output`: its `input_i` and `input_tp` measure the actual mastered file in LUFS and dBTP. The scan is cached with the audio. Caption words retain stable layout while active words lift slightly; a subtle phrase progress line follows cue timing.

- `musicMood`: `coding`, `tools`, `analytical`, `civic`, `announcement`, `upbeat`, `hopeful`, `investigative`, or `security`. Uses the existing three approved tracks; no newly licensed music is implied.
- `music`: an existing approved filename overrides mood; `false` disables the bed.
- `musicVolume`: defaults to `0.06`, capped at `0.12`. Actual speech controls smooth ducking. Mastering applies narration filtering/normalization, bed fades, a -16 LUFS target and -1.5 dB peak target, and writes stereo 48 kHz `mixed_audio.wav`. These are editorial targets, not platform requirements. See `audio_master_report.json` for measured filter results.
- Word highlights, compact phrase pages, subtle spring motion, and conservative mobile margins are automatic. Captions remain visible during quote cards.
- Caption pages hold through acoustic gaps of up to a quarter second to avoid a brief flash between phrases. Word highlight start times remain the acoustic onsets; a word's highlight now extends across a gap of a quarter second or less to the next word, so short function words no longer flash for one or two frames. Longer pauses and the end of narration clear normally. Regression check: `node test_caption_visibility.cjs` from the Remotion project.
- Optional `aligned_words.json`: an object `{ "audio_sha256": "<SHA-256 of the reviewed narration.wav>", "words": [{ "text": "word", "start": 0.1, "end": 0.4 }] }` with absolute seconds and exact narration text. Audio hash, text/order/duration are validated; old unbound lists are rejected. Re-align and review after any audio change. Without it, the pipeline automatically runs local acoustic forced alignment on narration.wav, writes acoustic_words.json and alignment_report.json, and labels captions aligned. It uses the existing Chatterbox Python runtime with torch/torchaudio 2.6 and soundfile. The existing Apache-2.0 Wav2Vec2 base 960h weights are in the local Torch cache; alignment uses `ALIGNMENT_PYTHON` and remains separate from the narrator. Cached timing is bound to audio, transcript, aligner code, and output hashes. Failures stop at caption_alignment; never fall back to word-length highlighting. Acoustic alignment still needs visual/listening review, especially proper names.
- Optional `shotTiming: "sentences"`: use one shot per spoken sentence. After narration, the pipeline replaces estimated shot durations with measured chunk durations plus pauses and records `shot_timing.json`. Multiple sentences within one audio chunk divide that chunk by text length; this is estimated intra-chunk timing, not forced alignment. Shot/sentence count mismatches and camera cues extending beyond the resulting shot fail explicitly. The existing duration-based mode remains the default.

Renderer props live in `render_brief.json`; the original brief is preserved. A process lock protects shared Remotion assets from simultaneous CLI runs. Narration, mastering, preview, and video caches avoid repeating unchanged work. Source checks remain live on every production run. Legacy one-off `produce_*_video.py` scripts are retained, but use this shared entry point for these improvements.

## Review and delivery

### Camera movement and low-context review

Evidence shots may include an optional `headline`, such as `"A proof claim.\nA trust dispute."`. This is an editorial summary rendered separately above the authentic source screenshot. Keep it to one or two short lines, state only verified or clearly attributed claims, and inspect the phone-size preview for wrapping. Headline-enabled cards reserve their own heading space and use larger source attribution with a tighter context crop; measured source bounds remain protected. Cutouts keep their existing reserved band. Omit `headline` to retain the established evidence layout. A headline is not a substitute for a relevant source passage or an exact quote. Optional `tightCrop: true` frames just the measured target with 16 pixels of source padding; use it when a wider context crop would show fragments of neighboring text, and inspect the preview before delivery.

Camera movement now establishes the shot, makes one eased move, and holds for reading. The automatic move cycle remains deterministic. Per-shot optional settings:

```json
"camera": {"move": "pan-left", "start": 0.8, "end": 3.5, "amount": 0.06}
```

`start`/`end` are shot-local seconds; choose them around the spoken claim. Supported moves: `push-in`, `pull-out`, `pan-left`, `pan-right`, `drift-up`, `static`. `amount` controls full-bleed push/pull zoom and is limited to 0.08; pans use a restrained fixed margin. Defaults hold approximately 0.6 seconds before movement and 0.8 seconds at the end. Evidence-card zoom is capped by actual target margins; other layouts retain their existing foreground treatment. `static` stops the camera, while entrance animations remain.

Full-bleed camera positions protect the measured target from cropping and the right/bottom interface areas. When a target cannot fit, the entire shot uses a contained evidence card instead. Evidence cards use up to 992px of the 1080px canvas and up to 1080px of content height, with 24px left / 64px right outer margins and a separate caption area. The shared backdrop uses the approved option A transparent wireframe Earth over the teal/blue/purple gradient, with continuous rotation and nine decorative orbital paths with moving, fading light streaks and no satellite icons. One backdrop lives outside scene transitions, so motion does not restart on cuts or static camera holds. Production full_bleed shots use the evidence-card layout to retain visible background margins. These changes support readability; retention gains require channel analytics and are not established by rendering tests.

Screenshot workers wait for fonts, center the selected target, check stable measured bounds, and sample whether other elements cover it. Clipped, covered, and persistently moving targets fail with actionable errors. Publisher styling, domain/URL ownership, deduplication, and five-attempt quotas remain intact. The coverage sample is not a guarantee against every possible overlay; inspect the contact sheet.

Every production preview pass writes `preview_contact_sheet.jpg` at mobile review size and `quality_review.json`, including shots over eight seconds and the next editorial action. Start with `./produce.ps1 status --run-dir <run>` and these contact sheets rather than reading full logs or loading every PNG. Preview reuse checks image hashes; camera and caption edits automatically invalidate renderer caches. Source checks still run live. The review report deliberately remains `needs_editorial_review` until a person reviews the output; it is not an approval signal.

Design QA artifacts: `runs/quality-design-qa` and its staged Draft package. They use synthetic Windows speech, official Remotion documentation, and a labeled camera diagram; they are not news content. Caption timing is estimated. Camera geometry regression: `node test_camera.cjs` from the Remotion project. Existing Python tests and `npm run lint` remain required checks.

Inspect the capture contact sheet and representative preview frames, then listen to the draft. Rendering uses H.264 CRF 18, 1080x1920 at 30fps and AAC 320k; validation checks decode, duration, codec, dimensions, and frame rate. Automated checks do not replace a final editorial/audio review.

Only Draft staging happens automatically. Final approval and live publication remain separate explicit commands under AGENTS.md. Run status and error reports provide compact context for resuming: read those first instead of full logs. A source/thumbnail failure requires fixing that input, not bypassing a gate.

## Upload from any model

Always include relevant hashtags in the YouTube title. Write a concise title with room for the 1–5 reviewed hashtags in upload.json (prefer 1–3 focused hashtags). The shared uploader appends any missing listed hashtags, without case-insensitive duplicates, and validates the final title including hashtags against the 100-character limit. If it does not fit, shorten the editorial title or select fewer relevant hashtags; never silently truncate a claim. Hashtags remain in the description too. This default applies to future uploads across every model; existing published titles are not automatically edited. Existing receipt/fingerprint protections remain in force for retries.

Say **upload** to Claude, Codex, or Gemini/Antigravity working in this repository. The agent prepares the metadata below and runs the same CLI. Upload defaults to private; say **publish live** to authorize public visibility. This integration requires access to this local workspace and shell; a standalone chat without those cannot execute it.

```powershell
./produce.ps1 youtube-auth
# Only if login is missing, expired, or needs publication permission:
./produce.ps1 youtube-auth --connect
./produce.ps1 upload --dry-run --run-dir "C:/Users/comin/Documents/2moroBrief Final/YYYY-MM-DD_slug"
./produce.ps1 upload --run-dir "C:/Users/comin/Documents/2moroBrief Final/YYYY-MM-DD_slug"
# Only on an explicit publish-live request:
./produce.ps1 upload --run-dir "C:/Users/comin/Documents/2moroBrief Final/YYYY-MM-DD_slug" --publish
```

Omit `--run-dir` to select the newest dated Final package; same-date ambiguity requires an explicit path. The package must contain `final.mp4`, `brief.json`, `thumbnail.jpg`, and `upload.json`. The current model writes/reviews `upload.json` using verified brief content before invoking upload; no paid metadata-generation API is required. Prepare it in the run before approval for future productions so it travels with the package. For existing Final packages, add it there on upload request.

```json
{
  "title": "Accurate searchable story title",
  "description": "A concise factual summary of the approved video, followed by useful context and a channel call to action.",
  "tags": ["artificial intelligence", "AI news", "2moroBrief"],
  "hashtags": ["#AINews", "#2moroBrief", "#Shorts"]
}
```

Use lane-appropriate tags and hashtags: for example `["politics", "Congress", "progressive", "2moroBrief"]` with `#Progressive`, `#Liberal`, and `#PoliticsNews` for the politics lane, `["good news", "science", "2moroBrief"]` with `#GoodNews` for the future lane, or `["explainer", "socialism", "communism", "progressive", "2moroBrief"]` with `#Explainer` and `#Explained` for the explainer lane.

The uploader appends missing source URLs and hashtags, validates platform text limits and the JPEG thumbnail (maximum 2 MB), and sets English language, not-made-for-kids status, and the category from the brief `lane`: News & Politics (25) for `politics`, Education (27) for `explainer`, Science & Technology (28) otherwise. Politics and explainer uploads also set `containsSyntheticMedia` so YouTube shows its altered-or-synthetic-content label. SEO is editorial; these fields do not guarantee search ranking. Embedded video captions remain in the video; this command does not create a separate closed-caption track or playlist.

Every new upload starts private. It saves `youtube_upload.json` immediately after receiving the video ID, then sets the thumbnail. Retries reuse that ID; changed assets or metadata stop for review. A crash/network failure before receiving the ID is treated as uncertain and blocks a duplicate: check YouTube Studio and reconcile the receipt before retrying. A per-package lock excludes simultaneous model uploads. A public request changes visibility only after the thumbnail succeeds, preserves other writable status fields, and reports YouTube's returned privacy.

`youtube-auth` reports and pins the authenticated channel ID in `~/.hermes/youtube_channel.json`; uploads refuse a different channel. OAuth client configuration lives in `~/.hermes/youtube_client.json` and the token in `~/.hermes/youtube_token.json`. Existing upload-only credentials work for private uploads; changing visibility requires one-time additional Google consent through `youtube-auth --connect`. The supplied Google client JSON is configuration, not an instruction document.

YouTube may restrict API-project visibility or custom thumbnails. Failures leave the receipt available for retry and are reported, not hidden. Shorts thumbnail display is controlled by YouTube; successful API attachment does not guarantee display on every Shorts surface. References: [video upload](https://developers.google.com/youtube/v3/guides/uploading_a_video), [thumbnail requirements](https://developers.google.com/youtube/v3/docs/thumbnails/set), [visibility update permissions](https://developers.google.com/youtube/v3/docs/videos/update).

## Validation commands

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
cd remotion/2morobrief-render
npm run lint
```

Caption-only synthetic demo: `renders/production-upgrade-caption-demo.mp4`. It is a design test, not a news production.

Implementation references: [Remotion renderMedia](https://www.remotion.dev/docs/renderer/render-media), [Remotion captions](https://www.remotion.dev/docs/captions/create-tiktok-style-captions), [FFmpeg audio filters](https://ffmpeg.org/ffmpeg-filters.html). The existing matching Remotion versions were retained; no unneeded dependency upgrade was introduced.


Cutouts use seeded left/center/right safe slots with no consecutive repeats. Follow CUTOUTS.md for placement bounds and review; narration timing stays unchanged.


## Multiple cutouts per scene
The required 3-6 distinct cutouts per video may share the same zero-based `shot` index. Each keeps its own narrationPhrase, duration, purpose and provenance. The pipeline assigns full-size left/right lanes in scenes containing multiple cutouts, permits up to two simultaneous appearances, and rejects three-way overlap. Use later narration phrases or shorter holds for additional appearances. Single-cutout scenes retain seeded left/center/right placement. Each asset and overlapping pair receives a review preview. No ILLUSTRATION text is rendered. Conceptual-illustration provenance remains in the package. Legacy single-cutout renderer props remain supported.

Cutout subjects may be people, objects, animals, plants, places or products actually discussed. Use the named CEO for that CEO, or a tree when discussing a tree. Follow subject-selection and reference/provenance guidance in CUTOUTS.md.

## Narration clarity (September 24, 2026)

The existing `produce.ps1 plan/verify/run` flow uses sentence-clarity-v1 with the selected local Kokoro Heart voice. Every sentence becomes its own synthesis request even if the input is a single pasted paragraph. Closing quotation marks stay with their sentence. Sentence timing is measured from the actual generated audio.

`plan` writes `narration_plan.json` and flags long/dense sentences and candidate difficult words. These syllable estimates are heuristics, not a pronunciation dictionary. Operators must also check short unfamiliar names, scientific terms and acronyms that the heuristic misses. Use plain English, introduce one unfamiliar concept at a time, and check the authoritative pronunciation of proper names and technical terms before synthesis. Do not simplify a direct quote, change a claim or substitute a different scientific term.

Optional top-level brief settings:

```json
"narration": {
  "pace": "clear",
  "pronunciations": [
    {
      "term": "immunotherapy",
      "spoken": "ih myoo noh THAIR uh pee",
      "source": "https://www.cancer.gov/publications/dictionaries/cancer-terms/def/immunotherapy"
    }
  ]
}
```

`pace` is `natural` (default), `clear`, or `deliberate`; all preserve native Heart speed. Pronunciations are optional, case-insensitive whole-word replacements; each term must occur in the script, be unique, and have an authoritative pronunciation reference URL. Use one entry per word. The spoken form contains letters, spaces and apostrophes only; no IPA, hyphens, SSML, digits or punctuation instructions. This example is a trial spelling based on NCI's pronunciation, not a guarantee of the generated sound. Listen and adjust it against the reference. A URL passing syntax validation is not source verification. Never use this field to change meaning or inject extra narration. Do not guess a pronunciation from spelling alone.

`script.txt` and metrics keep the original spelling for captions, evidence and cutout phrases. `script_spoken.txt` records the actual TTS input. Acoustic alignment uses each word's spoken form, including its internal syllable/word separators, and restores the original word over that measured span. No estimated word-timing fallback is introduced. Reviewed aligned-word overrides still must match the new waveform; regenerate stale overrides after any voice change.

- Heart uses native speed `1.0` without tempo changes. Default `natural` pace inserts 180 ms between sentences; `clear` and `deliberate` insert 300 ms. Planning estimates and difficult-term flags guide copy editing and listening review; they do not alter the voice speed.

`narration_review.json` records actual sentence durations, pace, applied tempo, difficult terms, pronunciation entries and timed listening flags. It is linked in `review.html`, its warnings feed `quality_review.json` and `review_checklist.md`, and it travels with Draft. Listen to every sentence, especially names, technical words, numbers and the last word before a pause. Check for skipped/repeated words as well as pronunciation, then inspect acoustic caption/cutout synchronization. Successful encoding or alignment does not prove intelligibility. All Final/publication gates remain unchanged.

New narration cache keys include the settings and processing code. A resumed unfinished run regenerates affected audio and downstream timing when these change; no existing Draft, Final or published video is automatically rebuilt. The voice QA fixture under `runs/narration-clarity-qa-20260924` is a non-news test, not a sourced production or approval.

## Permanent orbital background

All future shared-pipeline videos use `OrbitGlobe.tsx` via the global `Backdrop` in `Composition.tsx`. Keep the approved option A palette and transparent coastline/grid treatment, continuous Earth rotation, and moving orbital light streaks without satellite icons. Motion uses the composition frame clock, never wall-clock time or shot progress. Foreground cards and captions remain above it. Natural Earth land outlines and provenance are bundled in `src/data/`; orbital streaks are decorative, not live telemetry. Existing Final packages stay unchanged. Silent design preview: `OrbitBackgroundPreview` in Remotion, with output under `Documents/2moroBrief Draft/2026-09-12_orbit-background-preview/`. This fixture is not a news production and does not stage narration or bypass production approval gates.

### Approved reusable background master

The user approved the wireframe globe with nine moving orbital streaks (no satellite icons) for every future video. `OrbitBackgroundMaster` renders a silent 65-second 1080x1920, 30 fps H.264 master, saved in `Documents/2moroBrief Draft/2026-09-12_orbit-background-master/orbit-streaks-65s.mp4`. Trim this standalone asset for manual edits up to 65 seconds. It is not a seamless loop. The shared production composition continues rendering the identical frame-driven backdrop for the exact narration duration, with no 65-second cap or loop reset. The master is an optional reusable asset, not a replacement for the production workflow. No upload-speed improvement has been measured or promised. Existing Final videos are not retroactively rebuilt.

### Caption highlighting going forward
Use actual narration-based word alignment, not word-length estimates. Keep the approved existing math-dispute video unchanged. Automatic alignment operates before soundtrack mixing and drives both captions and narration-matched cutouts. Explicit aligned_words.json remains a supported reviewed override and must match the current narration.

## Thumbnail full-bleed art & Shorts safe frame standard (user updated September 18, 2026)

Every short thumbnail moving forward must cover the whole page edge-to-edge, while ensuring that all critical elements—the title text and the featured characters—remain strictly inside the Shorts safe frame:

1. **Cover the whole page (full-bleed edge-to-edge canvas)**:
   - The scenic background illustration, environment, atmosphere, and visual art must extend completely to all four edges of the 9:16 portrait canvas (1080x1920 or higher).
   - Zero letterboxing, zero pillarboxing, and no artificial borders, margins, or framing boxes around the outside of the artwork. The world and background must cover 100% of the canvas.

2. **Text and characters safely in Shorts frame**:
   - Only the headline text and key characters (illustrated figures, faces, or focal props) must be composed safely within the central Shorts frame.
   - **Title Text Clearance**: Keep all title lettering, outlines, and drop shadows strictly below the top 15% of the canvas (at least 288px down on 1080x1920). Position the complete title block between 18% and 38% canvas height, with at least 8% left and right margins. The title is the only on-canvas text: no fake charts, invented stats, or tickers.
   - **Characters & Focal Subjects**: Position primary illustrated characters (such as executives, politicians, researchers, or symbolic props) in the central safe area. Keep characters clear of the bottom 20–25% where YouTube overlays the channel avatar, sound badge, description, and subscription controls, and clear of the far right edge where engagement buttons appear.
   - **Centered 2:3 crop test**: Both the title text AND the characters must remain completely visible, well-framed, and uncropped in a centered 2:3 crop (and mobile feed viewports), while the background continues to fill the full 9:16 frame.

Review both the full 9:16 thumbnail at phone size and a centered 2:3 crop as a conservative crop stress test. Check that every title word and all character likenesses remain fully visible and readable. Fix the generated composition before packaging. Existing published thumbnails stay unchanged unless the user requests an update.



## Cutout preparation and review (September 24, 2026)

The existing `plan` command also writes `cutout_plan.md/json`: subject-specific generation prompts, exact narration phrases, purposes and mandatory real-photo reference instructions for people. The image generator still must return real alpha at native 1024px or larger; no background removal or extra image provider is introduced.

The shared cutout staging uses cardboard-subject-fit-v6: measured subject fitting, smooth precomputed warm-white paper with enclosed holes filled, restrained depth, 448px-wide solo slots, and unchanged 368px paired lanes. Everything stays in the reserved top band ending at y=472. Original PNGs are preserved. The source crop retains a small soft-edge margin; alpha below 8 does not determine subject fit. Edge-touching visible art, sparse or narrow subjects, low effective detail and significant stray matte pixels produce review warnings.

`cutout_quality.json` records native/phone subject measurements, phrase, purpose, provenance, steady hold and warnings. `cutout_contact_sheet.jpg` shows dark/light alpha inspections and actual phone scale. Both are linked in the existing `review.html`, and cutout warnings appear as timed priorities. New-layer cutouts receive settled and exit previews in addition to phrase onset, active and pair previews. Final image/likeness relevance and full audio/video review remain human editorial checks. Old saved renderer props remain supported; existing delivered videos are unchanged.

Regression checks: Python tests and `node test_cutout_motion.cjs` plus `npm run lint` in the Remotion project. Silent before/after design QA under `runs/cutout-upgrade-qa-20260924` reuses archived illustrations and synthetic timing, not newly sourced news or verified acoustic alignment.


## Gemini/Antigravity operation and first-asset check (September 24, 2026)

Gemini/Antigravity creates the channel's videos through this same repository flow. GEMINI.md and `.agents/rules/2morobrief-production.md` contain the current operational handoff; all models must read the shared rules from disk rather than relying on prior chat context. No Codex-specific tool or extra model API is required by the deterministic pipeline. Image creation still requires an actually available image-capable tool with reference images and transparent PNG output.

After `plan`, read both `story_plan.md` and `cutout_plan.md`. Test the first generated cutout before producing the remaining images:

```powershell
./produce.ps1 cutout-check --file "runs/<slug>/cutouts/<asset>.png"
```

The command returns structured JSON and saves a visual inspection sheet under the asset folder's `checks/<asset>/` subdirectory; `--output-dir` selects another review folder. The same native image gate is used by full production, and the original PNG is preserved. Bad format, opacity, insufficient dimensions or insufficient subject coverage returns exit 1. A successful check does not validate likeness or provenance, and does not waive the three-to-six-cutout gate. Inspect dark/light edges and both phone scales before spending time on more generations.

`status` now lists available planning/review files and cutout quality warnings. Continue pretest/verify/run and the complete Draft review. Existing Final/publication gates remain unchanged. Capture IDs are checked case-insensitively before harvesting so Windows cannot overwrite one source with another. The text-visibility check rejects positioned descendants that cover the proving sentence; full visual inspection remains required.

## Standardized Outro and Call to Action (September 26, 2026)

Every 2moroBrief video ends with the standardized, acoustically-aligned glassmorphic Outro (`type: "outro"`, 105 frames / 3.5 seconds at 30 fps):
- **Permanent Narration & Voice**: Spoken by official channel voice local Kokoro v1.0 Heart (`af_heart`) using the exact identical phrase across every video: *"Like, subscribe, and stay ahead of tomorrow."* Master audio is stored at `reference/outro_narration.wav` and staged automatically to `remotion/2morobrief-render/public/outro_narration.wav`.
- **Transparent Sheer Glass Aesthetic**: Uses `GlassmorphicOutro.tsx` with high-transparency sheer glass (`rgba(255, 255, 255, 0.03)`, minimal blur) centered over the rotating wireframe Earth globe and orbital streaks.
- **Acoustic Event Synchronization**:
  - `frames 10–17` ("Like,"): Cursor moves to LIKE button; clicks at frame 14 with electric cyan flash, morphing button to "LIKED!" with spring bounce.
  - `frames 28–42` ("subscribe,"): Cursor moves to SUBSCRIBE button; clicks down at frame 36–37 with flash, morphing crimson button to graphite "SUBSCRIBED" with teal glowing checkmark and golden notification bell.
  - `frames 54–89` ("and stay ahead of tomorrow."): Golden notification bell rings with acoustic wave arcs, and the tagline *"Stay ahead of tomorrow."* illuminates with high-contrast electric cyan/teal glow.
- **Pipeline Integration**: `pipeline.py` natively supports `type: "outro"`, exempts it from screenshot capture requirements and relevancy checks, and `tools/audio_master.py` extends the music bed so the soundtrack sustains under the outro speech and fades out cleanly over the final 2.5 seconds.


Heart outro timing was recalibrated from local acoustic alignment on October 6, 2026. The native three-second speech is padded with trailing silence to the existing 3.5-second outro. See `reference/outro_narration_alignment.json` for measured word spans and animation events. No voice speed or visual layout is changed; listen/view during each draft review.
