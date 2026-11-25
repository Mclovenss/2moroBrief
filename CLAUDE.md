# Shared 2moroBrief workflow

Read and follow `AGENTS.md` and `PRODUCTION.md` in this directory. They are the shared source of truth for production, factual verification, approval, and YouTube uploads.

When the user says "upload", follow the natural-language upload workflow in AGENTS.md: prepare accurate SEO metadata, then run `./produce.ps1 upload` against the approved Final package. Default to private. Only an explicit "publish live" request authorizes `--publish`.

Channel scope: 2moroBrief is a very liberal, staunchly progressive channel covering three news lanes, AI news, good-future news, and US politics, plus an evergreen `explainer` lane (educational videos such as the difference between socialism and communism, or why the stock market has done better under Democratic presidents; see AGENTS.md "Explainer lane rules"). The explainer lane is the only lane exempt from the seven-day recency limit; its sources still need real dates and primary datasets, and it uploads as Education (27). For politics, coverage focuses primarily on US national politics with an unapologetically liberal, progressive editorial stance (championing workers' rights, union power, public investment, civil liberties, consumer protections, and holding corporate, billionaire, and right-wing power accountable), strictly grounded in 100% verified primary sources. Every brief.json declares `"lane": "ai" | "future" | "politics" | "explainer"`. Read AGENTS.md "Channel scope: three editorial lanes" for per-lane sourcing, the US progressive/liberal political rules, and the automatic upload category.

PERMANENT STRICT RECENCY INVARIANT (THIS WEEK ONLY / TODAY OR YESTERDAY): We ONLY grab news and events that happened THIS WEEK, preferably within TODAY OR YESTERDAY news. Absolutely NEVER pitch, script, or produce stories based on articles, events, or lawsuits from past years (such as 2024 or 2025) or older weeks. Every source date in news lanes must fall within the current week (at most 7 days old, preferably 0–1 days old) or `verify`/`run` reject the brief. The visual style, cutout, caption, thumbnail and approval rules are identical across lanes.

For every video, read `CUTOUTS.md` and run the shared `./produce.ps1 doctor`, `pretest`, `verify`, and `run` commands from `PRODUCTION.md`. Every capture targets the full proving sentence (`target_text`) or a chart selector and every source carries an `excerpt`, in every lane (AGENTS.md, Evidence targets). Require 3-6 distinct transparent cutouts, each tied to a matching `narrationPhrase`. Use the shared renderer for warm-white silhouette backing, paper border, raised shadow, safe slots and motion; do not recreate these effects or silently skip the gate. Inspect onset/active previews and listen against narration. If an image provider is unavailable, report the missing capability rather than substituting an opaque image or bypassing cutouts.


Current cutout behavior: follow CUTOUTS.md for cardboard-subject-fit-v6. Multiple cutouts may share a scene (up to two simultaneous, more sequentially within the 3-6 per-video total); no on-screen ILLUSTRATION label. Use pipeline-assigned lanes and retain narration/provenance checks.

Depicting people: Always generate stylized cartoons/editorial character illustrations of referenced figures (CEOs, executives, researchers), using an authentic live photo from the web as reference (`ImagePaths`) to accurately reflect their real-world likeness (hair, glasses, clothing, facial features). Never invent a generic person.

Script punctuation & speech continuity: Scripts must contain ONLY words, commas, periods, and quotes. Absolutely no hyphens (-), dashes (—), colons (:), semicolons, parentheses, or symbols. Replace hyphens with spaces ('twenty four' instead of 'twenty-four') and dashes/colons with commas to preserve speech preparation and caption token boundaries.

Production and repair scope: Follow AGENTS.md section "Production-only scope for every model". Use the existing produce.ps1 flow and approved design. The user authorizes fixing video-production errors immediately, including the smallest necessary code, configuration or dependency repair. Diagnose, apply a focused fix, verify it, and continue without asking again. Report repairs briefly. Avoid unrelated refactors or redesigns; never bypass factual, quality, Final approval or publication gates.

## Required references before every video

Read these shared rules before planning or resuming production; they apply to every model:

- `AGENTS.md`, Production-only scope for every model: follow `produce.ps1`, fix production errors immediately with focused repairs, verify and resume.
- `PRODUCTION.md`, Permanent orbital background and Approved reusable background master: approved transparent moving Earth, existing teal/blue/purple colors, nine moving orbital streaks, no satellite bodies/icons. Use continuous composition timing; the optional 65-second master is for manual edits.
- `PRODUCTION.md`, Sound and captions and Caption highlighting going forward: acoustic word timing from the actual narration, including cutout timing; no estimated highlight fallback. Review synchronization.
- `PRODUCTION.md`, Thumbnail standard for future videos: full-bleed background art covering the whole page edge-to-edge; title text and key characters safely inside the Shorts frame (top 15% clear, title between 18–38% height, characters clear of bottom overlays, at least 8% side margins, all key elements inside centered 2:3 crop).
- `CUTOUTS.md`: current cardboard-subject-fit-v6 treatment, 3–6 relevant transparent assets, authentic photo references for illustrated people, provenance and narration-matched placement.
- `AGENTS.md` and `PRODUCTION.md`: verify factual claims before narration, review visual/audio quality, stage Draft, preserve Final approval and live-publication authorization, and reuse upload receipts.

These files are the shared source of truth. Read them from disk in each new session; do not rely on another model's chat history. For any other LLM, open this repository and explicitly direct it to read AGENTS.md, PRODUCTION.md and CUTOUTS.md before creating a video.


## Model-switch production handoff

Follow PRODUCTION.md, "Bounded preparation and model handoff": save the brief/source checkpoint and production_progress.json early, test thumbnail generation before all cutouts, allow only one delayed retry on image-provider capacity failure, validate actual alpha on the first cutout, and preserve image_handoff.md when blocked. Use the shared harvester and stop source discovery once claims and distinct shot targets are covered. Never hide pre-production delays behind a rendering status or replace the thumbnail workflow with a custom script.

At the start of each new session, read AGENTS.md, PRODUCTION.md and CUTOUTS.md from disk. Use their current rules, not a previous model's chat summary. For an existing story, inspect its status/error reports and resume the same run directory. Briefly report the selected run and readiness before starting production.

- Carry forward the approved polished flow: concise opening/takeaway, readable editorial headings separate from authentic source pixels, clean passage crops, clearly attributed exact quotes, measured speech-first audio, and phone-size visual review.
- No screenshot may appear twice in one video, including the opening/closing pair or split panels. Different crops, zooms, labels and filenames do not make the same screenshot distinct. Plan enough unique verified sources and retain swarm URL/hash/perceptual deduplication and quotas.
- Keep the moving wireframe globe and nine orbital streaks, warm-white cardboard cutout backing, and acoustic caption/cutout timing. Caption pages may hold through short gaps; word highlights must retain the actual audio timing.
- Check image-generation capability before committing to a complete production. `produce.ps1 doctor` checks local production dependencies; it does not prove that this session has an image generator. Do not assume the model name supplies one.
- If an approved image generator is callable, use it with real-photo references for illustrated people. Otherwise prepare `image_handoff.md` inside the existing run directory: list each missing thumbnail/cutout, its exact destination filename, prompt, source/reference image paths and URLs, title clearance, transparency/resolution, purpose and narration phrase. State that image generation is blocked and hand off those assets to an image-capable session. Do not fabricate provider provenance or substitute placeholder images. Resume the same run once the assets exist and pass review.
- Generate/review the thumbnail covering the whole page (full-bleed background) with text and characters safely inside the Shorts frame: title pixels below the top 15%, title around 18–38% height, characters clear of bottom overlays, and all critical elements inside at least 8% side margins and the centered 2:3 crop.
- Use produce.ps1 doctor, verify and run. Review source_verification.json, preview_contact_sheet.jpg, quality_review.json, active cutout previews, alignment_report.json and audio_master_report.json. Review the complete video/audio with available capabilities; report any review limitation honestly, never equate stills or successful encoding with having watched/listened.
- Finish with a self-contained Draft and concise review notes naming the checks actually performed. Final promotion and public publication require their separate explicit authorizations.

These instructions apply regardless of model. A session without repository/shell access cannot execute this local production flow; one without image generation needs the asset handoff above.


Official channel narrator, selected October 6, 2026: local Kokoro v1.0 Heart (`af_heart`), at native speed. All future narration and the fixed outro use the offline local generator. Google TTS and cloud fallback are retired. Follow AGENTS.md, Official Channel Voice, and PRODUCTION.md, Local Kokoro Heart setup.
