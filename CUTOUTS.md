# Shared cutout standard

Applies to Claude, Codex, Gemini/Antigravity and any other operator of this repository. Read AGENTS.md and PRODUCTION.md for the complete production and approval process. Use the shared CLI; do not build a replacement producer or remove gates to complete a run.

## Required in every new video

- **Unique per-sentence & per-video relevance (Mandatory)**: Generate fresh, sentence-specific cutouts for every new video so each cutout directly illustrates the exact concept spoken in its assigned sentence at the moment it appears. Never recycle the same generic cutouts across consecutive videos or force an off-topic prop onto an unrelated sentence. Every body sentence on a Short (shots 1–3) and every sentence on a Long-Form (up to 10 shots in the right rail) should have its own distinct, topic-matched cutout; track used cutouts in `cloud_history.json` so even cloud fallbacks never repeat recent videos.
- Prepare 3-6 distinct, relevant cutouts on Shorts (up to 10 on Long-Form) on stat/evidence shots. Choose each subject to explain what the narrator says, not merely to decorate the topic.
- Each brief entry needs `file`, `subject`, `purpose`, `provenance`, `shot`, `narrationPhrase`, and `duration`. The complete schema and timing limits are in PRODUCTION.md.
- Store original PNGs in the run's `cutouts/` directory. Require actual alpha transparency and at least 1024 pixels per side. Do not upscale a small asset to manufacture detail. Prefer native 1024–1536px assets with a substantial subject and clean margins.
- Choose an exact, unique narration phrase that names or explains the subject. The pipeline derives its appearance from word cues and checks the assigned shot. Timing uses automatic acoustic alignment of the actual narration, or a reviewed aligned transcript matching that audio. Never fall back to estimated word timing; see PRODUCTION.md, Sound and captions.
- Record the generator and creation date, or the origin and usage rights of a reused asset. Reuse relevant high-quality assets to reduce generation cost. A matching phrase alone does not prove semantic relevance: review the image and narration together.

## Asset generation prompt

Adapt the following to the sourced story; use an available image generator. Do not add unrelated people or depict an invented real-world event.

> Create one premium editorial cutout of [specific subject], illustrating the narrator's phrase “[exact phrase]”. Recognizable silhouette and clear chunky forms readable on a phone, three-quarter view, realistic material detail such as brushed metal, glass, subtle surface texture and crisp edges where appropriate. Teal/cyan and violet accents, controlled contrast, soft studio key light and clean rim lighting. Complete subject occupying roughly 75–85% of the frame with transparent margin on all four sides; nothing may touch the canvas edge. For a person, frame a head-and-shoulders bust (face roughly forty to fifty percent of the image height), never a full body. Native square 1024–1536px PNG with actual alpha transparency. No text, logos, fake screenshot, background scenery, floating decorative arrows, opaque rectangle, checkerboard, baked shadow, halo or paper border. The renderer supplies the paper and shadow. Conceptual illustration, not documentary evidence of a particular event.

Preserve recognizable factual features of products and people; use appropriate references when needed. Surface detail must support readability rather than add tiny clutter. Do not fake transparency with a checkerboard or erase difficult edges by hiding them in a dark box.

## Renderer treatment — automatic

`src/components/Cutout.tsx` applies `newsprint-cutout-v7` (upgraded from `cardboard-subject-fit-v6`) as part of the Newspaper Broadsheet + Planet visual theme. `tools/cutout_assets.py` stages a faceted scissor-cut warm newsprint silhouette (`#f6f1e5`) with subtle paper-fiber grain, a charcoal press rim, a layered `#c6bba6` thickness bevel, and a 4px editorial halftone screen pass on the staged subject; enclosed holes receive solid paper while original PNGs remain untouched. In Remotion, `Cutout.tsx` pins each cutout with a translucent masking-tape tab, an optional stamped monospace figure strip (`subject`), and a stop-motion stepped twos slap entrance (`cutoutMotion.ts`) that settles cleanly within 0.4 seconds before holding steady. Solo cutouts in `9:16` Shorts have a 448x400 box ending at y=472 above evidence at y=480; `16:9` widescreen (`"format": "longform"`) places cutouts in the dedicated right editorial rail (`x: 1316..1828`) clear of the left primary evidence card.

## Production and review

1. Follow the shared doctor/verify/run commands from PRODUCTION.md. Missing cutouts, invalid transparency/resolution, missing provenance, ambiguous phrases and out-of-shot timing must be fixed before continuing.
2. Inspect `cutout_manifest.json`, `quality_review.json`, and the onset/active previews. Confirm the asset matches the spoken concept, edges are clean, glow is restrained, and neither evidence nor captions are obscured.
3. Watch/listen to the Draft to check the voice against the visuals, especially proper names and phrase onsets, even when acoustic alignment succeeds. Do not claim acoustic alignment from a text match or a still preview.
4. Keep the complete assets and reports in the Draft package. Final approval and public publication remain explicit user actions under AGENTS.md.

For a fresh model session, use: “Work in the 2moroBrief repository. Follow AGENTS.md, PRODUCTION.md and CUTOUTS.md. Use produce.ps1 for the full production flow, including required narration-matched cutouts and visual review.”

Antigravity also has an always-on workspace rule at `.agents/rules/2morobrief-production.md`, following its [documented workspace rule location](https://antigravity.google/docs/rules-workflows). Claude Code uses CLAUDE.md; Gemini CLI uses GEMINI.md; Codex uses AGENTS.md. Open this repository as the workspace so those entry points are available. The CLI gates enforce production inputs; instructions alone cannot guarantee that an arbitrary chat or a model using another renderer follows the process.


Cutout placement now varies automatically among left, center and right slots in the reserved foreground-free top band. Solo boxes are 448x400; paired lanes are 368x400. Each contains the art, paper, shadow and animation and ends at y=472, above evidence at y=480. Positions are seeded from story/asset inputs, so previews and final renders agree, and consecutive cutouts use different slots. Each appearance holds its position and remains tied to its narration phrase. No on-screen cutout label is displayed. Keep screenshots, captions, progress and platform margins outside the cutout area. Placement is derived by the shared pipeline; do not manually choose unverified coordinates.


## White cardboard backing (required)
Every cutout now receives a solid warm-white silhouette backing, an 8px paper border and a soft raised shadow in the shared renderer. This replaces the colored rim treatment. Keep original PNGs transparent; do not bake in a rectangle or generate a new background. The backing, subject and shadow remain clipped to the existing safe placement box. This applies to every model through the same renderer.


## Editorial improvement standard
Choose concrete subjects recognizable at mobile size. Each of the required 3-6 cutouts must explain a different spoken idea; record that purpose. Prefer one strong silhouette over collections of tiny objects. Use narration phrases naming the subject and the shared acoustic word alignment; supply a reviewed aligned-word override only when needed. Keep the hold steady so viewers can read evidence. Evaluate future changes using comparable Shorts retention and viewed-versus-swiped-away data; do not claim a visual treatment guarantees subscriber growth.


## Multiple cutouts per scene
The required 3-6 distinct cutouts per video may share the same zero-based `shot` index. Each keeps its own narrationPhrase, duration, purpose and provenance. The pipeline assigns full-size left/right lanes in scenes containing multiple cutouts, permits up to two simultaneous appearances, and rejects three-way overlap. Use later narration phrases or shorter holds for additional appearances. Single-cutout scenes retain seeded left/center/right placement. Each asset and overlapping pair receives a review preview. No ILLUSTRATION text is rendered. Conceptual-illustration provenance remains in the package. Legacy single-cutout renderer props remain supported.


## Subject selection: people, objects and living things
Cutouts may depict any relevant person or subject, not only technology props. Match the concrete subject in the narration: a named tech CEO should use a recognizable cutout of that CEO; a tree should use a tree; a chip, robot, animal, building or product should depict that subject.

**People reference rule (Mandatory)**: When depicting referenced people (e.g. CEOs, executives, researchers, founders), create a stylized cartoon or editorial character illustration of that person. The agent **must** use the web to retrieve an actual live/real photograph of the person first and provide it as reference (`ImagePaths`), ensuring the cartoon accurately captures their recognizable real-world likeness (such as distinctive curly/straight hair, specific glasses, facial structure, and typical clothing). Never invent a generic person or dress tech founders in generic formal suits when their real-world persona is different. Frame people as head-and-shoulders busts: the cutout has about 320px of subject height, so a full-body figure leaves the face about 60px tall and unrecognizable, and a body cropped at the canvas edge cuts the cardboard outline flat (`verify` warns when an asset touches the edge). The renderer stages each cutout cropped to its alpha bounds, so transparent margins no longer shrink the subject.

Use suitable reference imagery when identity or product accuracy matters, record origin and usage rights, and do not invent a real event or endorsement. Tie each asset to its own exact narration phrase and explain the connection in purpose. Generate or source clean transparent assets using the shared art direction; white cardboard backing and motion remain automatic. This semantic match requires visual/editorial review, beyond the automatic phrase check.


## Preparation and review upgrade

`produce.ps1 plan` now writes `cutout_plan.md` and `cutout_plan.json` alongside the story plan, with one generation prompt per subject/phrase/purpose and the real-photo reference requirement. These prompts do not certify references or provenance. Generate a recognizable upper-shoulder portrait for a named person, or one complete concrete object; avoid tiny emblem collections, decorative graphs/arrows and unnecessary props. Reuse suitable existing assets with recorded provenance.

Staging writes `cutout_quality.json` and `cutout_contact_sheet.jpg`. Inspect original-alpha art against dark and light backgrounds, the staged cardboard at actual 360px phone scale, the subject's native pixel dimensions, clipped contours, sparse silhouettes and faint stray pixels. Flags are advisory and appear at the spoken phrase in `quality_review.json` and `review.html`. Transparent padding does not restore a cropped head or missing branches, and measurements cannot establish identity or semantic relevance.

Every new-layer cutout receives onset, settled, active and exit previews, plus overlapping-pair previews. Check the phrase, subject and provenance in the existing review page, then watch/listen to the full Draft. The globe/orbits, screenshot capture and evidence layout, acoustic captions, 3–6 assets, two-at-once limit, and Final/publication gates remain in place.


## Check the first generated PNG from any model

Run `./produce.ps1 cutout-check --file "runs/<slug>/cutouts/<asset>.png"` before generating the remaining cutouts. This checks one file with the same native PNG, alpha and subject thresholds used by `verify`/`run`, without requiring a complete three-asset plan. It writes `cutout_check.json` and a dark/light/phone-scale `cutout_check.jpg` under `cutouts/checks/<asset>/`, or an explicit `--output-dir`. Exit 1 means invalid/unreadable art; exit 0 still requires visual, likeness, provenance and phrase review. Original image bytes are unchanged. This is an early inspection command, not an exemption from the complete production gates.
