# 2moroBrief Factual Verification Standard & Production Guidelines

## Production-only scope for every model

A request to create a video authorizes editorial production and the narrow repairs necessary to complete that video. Read this file, PRODUCTION.md and CUTOUTS.md, then use the existing produce.ps1 workflow. Write the story brief, verified source records, captures, cutouts, thumbnail, upload metadata and review notes in that story's run directory. The shared pipeline may perform its normal staging, generated renderer-prop writes and cache updates.

Follow the existing pipeline and fix production errors on the spot. Correct story inputs/assets first when they cause a failure. If a defect in pipeline.py, produce.ps1, tools/, scripts/, Remotion components, configuration, or dependencies blocks the requested video or causes incorrect output, the user authorizes the smallest necessary repair without another permission request. Diagnose the cause, preserve unrelated behavior and existing work, run focused checks, and resume production. Briefly report what was repaired and how it was verified. This standing authorization does not include unrelated refactors, template redesigns, replacing the production stack, weakening factual/quality gates, or bypassing Final/publication requirements. Missing credentials, user-only sign-in consent, or unavailable capabilities must be reported when they cannot be resolved safely; never invent output or expose credentials.

Keep the approved moving wireframe globe and orbital streaks, acoustic caption alignment, cardboard cutouts, and lowered thumbnail titles. Resume an existing story from its status/error reports instead of starting a duplicate run. End ordinary production with a self-contained Draft and a concise review summary. Preserve separate Final approval and public-publication authorization. Any model needs this repository, shell access and the required image-generation capability to execute the whole flow; a standalone chat cannot do so from instructions alone.

## Official Channel Voice: local Kokoro v1.0 Heart

- **Official narrator**, selected by the user on October 6, 2026: Kokoro v1.0, American English female voice **Heart (`af_heart`)**, across every lane and future video.
- **Fixed production preset**: `kokoro==0.9.4`, `hexgrad/Kokoro-82M` revision `f3ff3571791e39611d31c381e3a41a3af07b4987`, CPU with eight threads, speed `1.0`, MKLDNN disabled in the narration process. Output is 24 kHz mono PCM16 WAV. Generate each planned sentence independently and preserve native speech timing.
- **Offline runtime**: `tools/kokoro/.venv/Scripts/python.exe`; verified local model and voice files in `tools/kokoro/models`. See PRODUCTION.md, Local Kokoro Heart setup.
- **Required route**: `pipeline.py` uses `tools/kokoro_tts.py`. `tools/narration.py` requires engine `kokoro`, voice `af_heart`, model `kokoro-v1_0`. Missing dependencies/assets stop with a setup error. Google TTS invocation and fallback are retired; legacy `NARRATION_ENGINE` variables cannot select Google.
- **Current reference and outro**: `reference/channel_voice_reference_20s.wav` and `reference/outro_narration.wav` use Heart. Every video ends with Heart speaking *Like, subscribe, and stay ahead of tomorrow.* The reference is for listening, not voice cloning.
- Archived media and audition history retain their original audio. Gemini research/image workflows and YouTube credentials remain available. Final approval and publication gates remain unchanged.

## Channel scope: editorial lanes (updated November 24, 2026)

2moroBrief is a dossier-style mysteries, unexplained phenomena, and frontier-technology channel covering five active lanes: `"uap"`, `"supernatural"`, `"conspiracy"`, `"tech"`, and `"scifi"` (legacy lanes `"ai"`, `"future"`, `"politics"`, and `"explainer"` remain accepted in `pipeline.py` only for archived runs/tests). Every `brief.json` declares its `"lane"`. The same `produce.ps1` flow, primary-source dossier standard, rotating planet + newspaper broadsheet + `newsprint-cutout-v7` cutout visual style, Draft/Final/publication gates, and upload workflow apply to every lane.

**Editorial standard (dossier rigor across every lane):** Every video still uses 100% genuine, unaltered primary-source screenshots (3× Retina mobile-column captures at `360×640` @ `3x` DPR → `1080×1920` PNG) and real ISO dates—never fabricated documents, fake headlines, or invented quotes. For mysteries, UAPs, supernatural case files, conspiracies, and sci-fi concepts, clearly distinguish documented government/agency/scientific records and eyewitness testimony from unconfirmed hypotheses or theories.

**Source Recency Rule:**
- **Archival & Declassified Lanes (`uap`, `supernatural`, `conspiracy`, `scifi`, plus legacy `explainer`)**: Sources of any real, non-future ISO date are permitted (declassified CIA/FBI/DoD/AARO/FOIA files, National Archives, NASA reports, peer-reviewed physics papers, historical newspapers), while preferring breaking updates when covering brand-new UAP disclosures or releases.
- **Breaking Tech Lane (`tech`)**: Covers current technology advancements, AI, quantum, biotech, space, and robotics breakthroughs published within the current week (at most 7 days old, preferably today or yesterday).

| Lane | Subject | Primary sources | Tone | YouTube Category |
| --- | --- | --- | --- | --- |
| `uap` | UFOs, aliens, UAPs, declassified military encounters, AARO/Pentagon files, astrobiology & SETI | DoD (`defense.gov`), AARO (`aaro.mil`), NASA, National Archives (`archives.gov`), Congressional transcripts, FOIA releases, Smithsonian/The Debrief | Crisp investigative dossier; sticks to documented telemetry, filings, and official testimony | Science & Technology (`28`) |
| `supernatural` | Supernatural anomalies, unexplained phenomena, documented paranormal/cryptid case files & mysteries | National Archives, Library of Congress, historical newspapers, university/museum archives, documented field investigations | Atmospheric, curious, evidence-grounded storytelling | Education (`27`) |
| `conspiracy` | Real declassified covert operations, FOIA revelations & documented conspiracy theories | CIA Reading Room (`cia.gov`), FBI Vault (`vault.fbi.gov`), Senate Church Committee/Congressional reports, National Archives | Sharp dossier framing; separates proven declassified records from theory | Education (`27`) |
| `tech` | Breaking technology advancements: AI, quantum computing, fusion, robotics, biotech & spaceflight | Official lab/agency releases, peer-reviewed journals, NASA/ESA, hardware benchmarks | Forward-looking, clear, concrete specs over hype | Science & Technology (`28`) |
| `scifi` | Real science behind sci-fi concepts: warp drives, Dyson spheres, simulation theory, time dilation, BCIs | NASA, ESA, arXiv/peer-reviewed physics & cosmology papers, Scientific American, MIT/Stanford research | Mind-bending yet grounded in real equations and experiments | Science & Technology (`28`) |

Outro tagline: `"Unexplained files. Frontier tech."` / `"Stay ahead of tomorrow."` with official channel voice Kokoro v1.0 Heart (`af_heart`).

Political lane rules (US Politics & Very Liberal / Progressive Editorial Stance), mandatory for every model:

- **Permanent Strict Recency Invariant (This Week Only / Today or Yesterday)**: Every story pitched, scripted, or produced in the `politics` lane must cover news, legislation, roll-call votes, regulatory actions, hearings, or court decisions that occurred or were officially announced **THIS WEEK (at most 7 days prior to production, preferably today or yesterday)**. Older articles, historical cycles, past congressional sessions, past-year lawsuits, or retrospective events are strictly forbidden. The primary news hook must be breaking or from the current week.
- **US Politics Focus**: Focus primarily on United States national politics: Congress (House and Senate legislation, committee investigations, roll-call votes), the White House and executive orders, federal agency rulemakings (FTC, NLRB, EPA, CFPB, DOJ, SEC), the Supreme Court and federal judiciary, and national battles over labor, civil rights, and corporate monopoly power.
- **Very Liberal / Progressive Editorial Stance**: 2moroBrief approaches political and economic stories from an unapologetically progressive, very liberal perspective. We champion organized labor and union power, working-class economic relief, universal healthcare, corporate antitrust breakups, fair taxation of the ultra-wealthy, civil rights, LGBTQ+ equality, reproductive freedom, climate emergency action, and expanding voting access. We aggressively scrutinize and hold accountable corporate greed, monopoly price gouging, dark money in politics, anti-union lobbying, deregulation, right-wing judicial activism, and conservative policies that harm working people.
- **Strict Factual Grounding (Progressive Rigor)**: Progressive and liberal arguments are most devastating when backed by unimpeachable, primary-source facts. Never substitute hyperbole or rhetoric for verifiable evidence. Every claim must be grounded in primary documents: statutory bill text, roll-call voting tallies, official committee hearing transcripts, federal court opinions, agency rule filings, and official disclosures (e.g., FEC, SEC). Opinion pieces are never factual sources.
- **Exact Attribution & Quotes**: Never distort or fabricate quotes. Attribute every claim and quote public officials, lawmakers, and corporate leaders using their exact, unedited words from the official record or verified transcripts. When critiquing opposing positions or legislation, state what was proposed or voted on accurately and cite the source.
- **No Misinformation or Manipulated Media**: Zero tolerance for fabricated quotes, altered screenshots, or synthetic audio of real politicians or public figures. Stylized cartoon cutouts of politicians follow the real-photo-reference rule and must read clearly as editorial illustrations, never as documentary footage.
- **Voting Rights & Democratic Integrity**: Prioritize aggressive coverage of voter disenfranchisement, gerrymandering, campaign finance corruption, and threats to democracy using verified election data and official court records.
- **Upload category and disclosure** are automatic: `politics` lane packages upload as News & Politics (YouTube category 25) with YouTube's altered-or-synthetic-content disclosure set, because the narrator is synthetic and politicians appear as illustrations; `ai` and `future` upload as Science & Technology (28). Write lane-appropriate tags and hashtags (such as `#USPolitics`, `#PoliticsNews`, `#Progressive`, `#Liberal`) alongside `#2moroBrief`.

Good-future lane rules: only measured, published results with numbers taken from the paper, trial or agency report; state stage (lab, trial, deployed) and scale honestly; no cure or miracle language. **Strict Recency Invariant (This Week Only / Today or Yesterday)**: Breakthroughs, trial results, and agency datasets must have been published or announced **THIS WEEK (at most 7 days prior to production, preferably today or yesterday)**. Stale, past-year, or multi-year-old studies are prohibited. The channel remains one visual brand across lanes: same globe/orbital background, cardboard cutouts, captions and thumbnail clearance.

Explainer lane rules (evergreen educational videos, added September 18, 2026), mandatory for every model:

- **Purpose**: teach one concept or one long-run comparison in plain English so a viewer can explain it to someone else afterwards. The title is a question or a "what is / why does" promise, the opening states the answer in one sentence, the body proves it, and the takeaway restates it. Progressive framing applies exactly as in every other lane, but definitions come before argument and opposing definitions or counter-explanations are stated accurately from the record before they are rebutted.
- **Recency is waived, dating is not**: this is the only lane exempt from the seven-day limit. `pipeline.py load_brief` and `tools/verify_sources.py` accept sources of any age when `"lane": "explainer"`, but every source still needs its real ISO publication or dataset date (no guessed, backdated or future dates) and the same claim, publisher, URL and excerpt fields. Prefer the most recent edition of a dataset (for example, the current FRED series, the latest CBO or CRS report) so numbers are current even though the subject is timeless. When an explainer is tied to a live news hook, produce it in the news lane instead and cite the current source.
- **Sources**: every number, comparison and definition traces to a primary dataset, official record, original text or peer-reviewed paper. Encyclopedias (Stanford Encyclopedia of Philosophy, Britannica) may define terms; they never carry a statistic. Partisan think tanks, op-eds and explainer articles from other outlets are background only, never a `sources` entry. For historical comparisons (stock returns by president, jobs by party, deficits by administration) compute or quote from the underlying series (FRED, BEA, BLS, S&P index history) or from a named peer-reviewed or CRS analysis, state the exact window and measure, and say plainly what the comparison does and does not prove (a president does not control the market; the record is a record, not a law).
- **Visuals**: the `ReferenceHarvester` swarm worker owns FRED, BEA, Census, CBO, CRS, Treasury, NBER, National Archives, Library of Congress, Stanford Encyclopedia, Britannica and marxists.org, with its own five-capture quota alongside `CivicHarvester` and `ScienceHarvester`. Charts and tables from those pages are the authentic source pixels; editorial headings sit beside them, never over them. Historical figures (Marx, FDR, presidents) follow the real-photo-reference cutout rule like any other person. Explainer captures must frame the passage, table or chart that proves the sentence, never the page title: `pipeline.py check_explainer_evidence` (added September 21, 2026) rejects an explainer brief unless every capture has `target_text` and every source has an `excerpt`, and the live grounding check verifies that excerpt on the page. Make `target_text` the complete proving sentence: the harvester measures its exact line boxes (`highlights` in assets.json) and the evidence card sweeps a highlighter stroke over those lines and zooms to them, so a short locator fragment produces a short, meaningless mark. Chart and table captures use a container `selector` instead (FRED: `.highcharts-container`), which the card frames with an outline rather than a fill. The harvester also records `highlight_theme` from the page pixels under the lines: light pages get a multiply-blended yellow marker, dark pages a screen-blended one, so the stroke stays visible on either. Line boxes are clipped to the measured element, so an ellipsis-truncated row never leaks a stray box, and the card fades its top and bottom edges so a line cut by the crop window reads as a vignette. Verified September 21, 2026 on a headline capture, a dark page, and a cutout plus headline plus highlight combination. Pre-test targets with the harvester helpers before spending attempts: Stanford Encyclopedia wraps sentences in 25px spans (target the paragraph text), Britannica money pages float a quick-facts box over the lead paragraph (use a body paragraph or another source), and a computed comparison with no page that states it belongs in a `stat` or `quote` shot with `source_url`, not an `evidence` card.
- **Upload**: packages upload as Education (YouTube category 27) with the altered-or-synthetic-content disclosure set, because the narrator is synthetic and public figures appear as illustrations. Use tags such as `explainer`, `explained`, the concept name, `progressive`, `2moroBrief` and hashtags such as `#Explainer`, `#Explained`, `#Progressive`, `#2moroBrief`.

Cross-lane stories (an AI bill, a climate technology vote) pick the lane that best describes the audience promise of the title and follow both rule sets. The `CivicHarvester` swarm worker owns government, legislature, court and regulator domains and the `ScienceHarvester` owns journals, agencies, polling and public-data domains, so a politics or future story keeps two independent five-capture quotas; the `NewsHarvester` list now includes AP, Politico, The Hill, NPR and BBC. Verified September 16, 2026: congress.gov, senate.gov, supremecourt.gov, whitehouse.gov, federalregister.gov, AP, NPR and Politico load in the harvester; Reuters and The Hill block headless capture, so plan those captures from another verified source. Give government pages an explicit `selector` or `target_text` (bill title, vote heading), because several official pages have no `h1` for the fallback locator. The live source audit falls back to the same Chromium browser when a primary source rejects plain HTTP clients, and reads PDF primary records such as court opinions and bill text; screenshots of PDF-only records still need an HTML page (the opinion listing, govinfo.gov bill text, or a verified report). Existing published videos are not rebuilt.

## Shared automation entry point

For screenshot capture, follow PRODUCTION.md, Screenshot swarm quality and recovery. Pretest and capture share strict complete-text visibility checks; fix ambiguous or clipped targets instead of accepting paragraph-outline fallback. Inspect `capture_readability.json` and the production `capture_phone_sheet.jpg`, then the actual Remotion previews. The same workers now use at most two independent browser sessions with central reservations and acceptance. Resume the same run using `harvest_checkpoint.json`; keep saved attempt counts and domain/URL ownership. Never delete checkpoints to reset the two-attempt target limit or five-attempt worker limit. Read `harvest_plan.json` and categorized failure/next-action records before changing a target.

After previews, open `review.html` for the sentence/evidence/source comparison and timed video review. `preview_contact_sheet.jpg` is now an overview; inspect all frames in the per-shot sheets listed by `quality_review.json`, including cutout onsets. The renderer automatically uses passage-sized context and bounded camera moves. Do not equate cleaner framing, matched words or a passed source audit with factual/semantic approval. See PRODUCTION.md, Passage readability and shot review.

For new production, run `./produce.ps1 plan --brief <brief>` during preparation and read its `story_plan.md` before generating assets. It accepts partial briefs and gives offline pacing, evidence-mapping and visual-variety advice without changing inputs. Production refreshes it after measured sentence timing. Review `review_checklist.md` and timed `quality_review.json` priorities before delivery. See PRODUCTION.md, Story plan and review improvements. Advice never replaces primary-source verification, actual visual/listening review, or approval gates.

Workflow gates, September 24, 2026: follow PRODUCTION.md, Source, voice and recorded review gates. Run `source-check` and `voice-check` against the prepared brief before image generation. Listen and repair narration early; production reuses matching audio. Record actual sentence/source/date, complete audio/video, phone readability, likeness/provenance and timed finding checks in artifact-bound `editorial_review.json`, then run `review-check`. Never invent listening or approval. Pending review permits Draft but blocks Final and upload. Keep photo references inside package-local `references/`. Final repeat approval preserves receipts; changed production needs a separate revision. Draft refresh preserves old notes under `.history/`. Manual `aligned_words.json` must contain the exact narration `audio_sha256` and reviewed `words`. Legacy packages need real verification, not fabricated bindings or backdated sources.

### Evidence targets: one proving beat per sentence (every lane, added September 21, 2026)

A review of the September 15 to 18 news-lane runs found every capture targeting `h1`, every shot a static evidence card, and no source excerpts: the headline proved sentence one and the numbers, quotes and details in sentences two to five were never on screen (three outlets' versions of one headline filled the gaps). The rules below apply to `ai`, `future`, `politics` and `explainer` alike:

- **`pipeline.py check_evidence_targets`** rejects any brief where a capture lacks `target_text` (or a chart/table `selector`) or a source lacks an `excerpt`. `target_text` is the complete sentence that proves the narration: the harvester measures its exact line boxes and the evidence card sweeps a highlighter over them and pushes in toward them. A headline is a valid `target_text` only for the sentence the headline proves.
- **The highlight must prove the sentence spoken over it (hard gate, added September 22, 2026).** A review of the September 21 and 22 runs found 19 of 41 evidence shots highlighting a sentence unrelated to the narration: an offshore wind line under a mining sentence, an NLRB firing clause under a consumer pricing sentence, an EPA newsroom blurb, a CISA AI guidance line. Pages were chosen because they loaded, not because they proved anything. With `shotTiming: "sentences"`, `pipeline.py check_shot_relevance` (run by `pretest`, `verify` and `run`) rejects any evidence, full-bleed or split shot whose `target_text` shares fewer than two content words with its own sentence (numbers match as digits or words; stat and quote shots and chart `selector` captures are exempt). Plan each shot the other way round: find the primary-source sentence first, then write the narration in its words. If no page states a sentence's fact, cut or change the sentence; never fill the slot with a nearby page. Passing the gate proves shared words, not meaning, so still read each highlight against its sentence on the contact sheet.
- **Numbers go on a `stat` card, quotes on a `quote` card.** Give the shot `source_url`; the live grounding check verifies the digit or the exact wording on that page. `verify` warns when a sentence speaks a number and its shot is a plain evidence card.
- **One headline, then primary records.** The second and later captures come from the court order, the docket, the bill text, the agency page, the dataset or the paper table, not another outlet's version of the same headline. `verify` warns when two capture targets share most of their words.
- **Let the camera move.** Omit `camera` so the shot takes the automatic push-in cycle; `static` is for a shot that genuinely needs a still frame. `verify` warns when every shot is static.
- **One `headline` beat per video.** Put the progressive framing in the optional `headline` field of one evidence shot (two short lines above the authentic pixels), not in every card and never over the source.
- **Pre-test before harvesting:** `./produce.ps1 pretest --brief runs/<slug>/brief.json` runs every capture target through the harvester's locator, climb, overlay and line-box checks in headless Chromium and writes `pretest_targets.json`. Fix or replace failing targets before `run`; the harvester still allows at most two attempts per target.
- **Measure:** after a package is uploaded, `./produce.ps1 retention --run-dir "<package>"` writes `retention_report.json` with YouTube's audience watch ratio per shot, aligned to `shot_timing.json`. The largest drop identifies a moment to inspect; retention data alone cannot establish why viewers left or whether a screenshot mismatched narration. The shared token needs the `yt-analytics.readonly` scope, granted by a one-time `youtube-auth --connect`.

### Approved polished production flow and unique screenshots

The user confirmed the polished flow on September 13, 2026. Carry it forward: a concise opening and takeaway, short readable editorial headings separate from authentic evidence, clean passage crops, clearly attributed exact quotes, narration-matched cardboard cutouts, acoustically aligned captions with short-gap continuity, measured speech-first sound, and thumbnails with the established title clearance. Review phone-size previews, the complete video/audio, and thumbnail crops before Draft delivery. Follow PRODUCTION.md for renderer options and retain the moving globe/orbital background.

**No screenshot may appear twice in the same video. No exceptions for opening/closing callbacks.** This includes split-screen panels and reuse with different crops, zooms, labels, or renamed files. Plan a distinct, relevant capture for every screenshot appearance. Screenshot workers retain domain ownership, URL exclusivity, SHA-256 and perceptual deduplication, measured bounds, and attempt quotas. If a unique capture is unavailable, find another verified source or revise the shot plan; never duplicate an existing screenshot or fabricate evidence to fill the gap. Continuous display during one shot is one appearance. Existing delivered videos are not retroactively rebuilt by this forward-looking rule.

### Natural-language upload command (all models)

Always put relevant hashtags in YouTube titles. Follow PRODUCTION.md: the uploader appends the reviewed upload.json hashtags without duplicating existing tags and checks the complete 100-character title limit. Prefer 1–3 focused hashtags and leave room when writing the title. Keep hashtags in descriptions as well. Apply this to future uploads; do not alter published titles without a request.

When the user says **upload**, execute the YouTube workflow in `PRODUCTION.md` using `./produce.ps1 upload`. This is authorization to upload privately, including the SEO title, description, source links, keyword tags, hashtags, and `thumbnail.jpg`. It is not Final approval or live-publication authorization. This standing workflow applies to Claude, Codex, and Gemini/Antigravity working in this project.

Use the Final package identified in the conversation; otherwise use the newest dated Final package. If multiple packages share the newest date, ask which video. Never silently choose an older video because the newest is missing metadata or assets. Never promote a Draft merely to satisfy an upload request.

Before upload, read the selected `brief.json` and source verification report. Create `upload.json` inside that package if missing (schema in PRODUCTION.md): write a concise, searchable, accurate title; an engaging description grounded in the verified story; relevant keyword tags; and 1â€“5 hashtags. Use the current model for this editorial work, without a separate model API. Verify any new claims against primary sources; never invent claims for SEO. Preserve existing reviewed metadata unless asked to revise it. Run `upload --dry-run --run-dir <Final-package>` to validate, then execute the upload without asking for redundant permission. If factual verification fails, fix the evidence before uploading.

Only **publish live** or an equally explicit public-publication request authorizes `--publish`. Reuse `youtube_upload.json` for retries; never blindly delete receipts or locks to force a new upload. Report the returned YouTube URL, actual privacy, and thumbnail result. Do not claim completion when YouTube rejects a thumbnail. Google sign-in consent must be completed by the user when needed. Credentials stay in `~/.hermes`, outside run/Draft/Final packages, and must never be printed.

For Claude, Codex, and Gemini Antigravity, read `PRODUCTION.md` and run `./produce.ps1 doctor`, then use `./produce.ps1 run --brief <brief.json> --run-dir <run>`. Prefer this shared pipeline over new one-off producer scripts. Read `status`, `error.json`, and contact sheets before consuming full logs. The production swarm uses deterministic Python workers, requiring no separate model calls. Preserve source review, thumbnail generation, Draft staging, explicit Final approval, and publication gates below.

For quality review, inspect `preview_contact_sheet.jpg` and `quality_review.json` first. Camera cues can use shot-local seconds to follow narration; preserve reading holds and target visibility. Use `camera.move: "static"` for dense content when helpful. See PRODUCTION.md for supported options. Review measured audio rather than assuming a successful render sounds good. Do not claim retention improvements without analytics. Existing shared upload metadata and publication gates remain in force.

This document governs all automated research, scriptwriting, editorial asset creation, and video production for **2moroBrief**. It enforces a non-negotiable standard of 100% factual accuracy and verifiable live grounding across all channel content.

---

## 1. Mandatory Pre-Flight Verification Workflow

1. **Primary Source First (No Unverified Scripts)**:
   - Before writing any script, the agent **must** execute live verification via `python tools/verify_sources.py --query "<topic>"` or direct primary source retrieval.
   - Scripts may only be built from verified primary sources: official company announcements (e.g., OpenAI, NVIDIA, Google DeepMind, Anthropic), public filings/disclosures, direct verified statements on X/social, or established investigative journalism. For the `politics` lane, official government records, court opinions and wire services; for the `future` lane, peer-reviewed papers and agency reports. See Channel scope above.
   - Extrapolations, imagined future dates, synthetic versions (e.g., never use a projected model name before a primary source confirms it exists; GPT-6 Astra and GPT-6.1 Astra are confirmed by OpenAI/major outlets as of Sept 2026), or unconfirmed industry rumors are strictly prohibited.

2. **Permanent Recency Invariant (This Week Only / Today or Yesterday; explainer lane evergreen)**:
   - 2moroBrief is a daily brief. We **ONLY grab news and everything that happened THIS WEEK**, preferably **TODAY OR YESTERDAY**.
   - Absolutely NEVER pitch, script, or produce stories based on events, lawsuits, or articles from past years (e.g. 2024, 2025) or older weeks.
   - Every entry in `sources` for news lanes (`politics`, `ai`, `future`) must carry a verified ISO `date` from the current calendar week (at most 7 days old relative to the production date); `pipeline.py load_brief` and `verify_sources.py` abort on older dates.
   - Choose the story by event date, not discovery date. Always run `python tools/verify_sources.py --query "<topic>" --days 2` first to grab news from today or yesterday. A week-old story is a last resort, not a default.
   - Older historical context may only be mentioned if a primary source published today/this week reports it; cite that current source. Never backdate or guess dates.

3. **Mandatory `sources` Provenance in Every Brief (Hard Invariant)**:
   - Every `brief.json` must include a top-level `"sources"` array mapping key script claims to verified URLs, publishers, and publication dates.
   - Example structure:
     ```json
     "sources": [
       {
         "claim": "GPT-Live-1 released in API at $0.05/minute with 0.8s turn-taking latency",
         "publisher": "OpenAI / Neowin",
         "date": "2026-09-10",
         "url": "https://..."
       }
     ]
     ```
   - **Hard Pipeline Gate**: `pipeline.py load_brief` will abort with a `StageError` if `"sources"` is missing, empty, or lacks valid URLs/publishers/claims.

4. **Pre-Render Brief Audit & Verification**:
   - The brief must pass:
     ```powershell
     python pipeline.py verify --brief <path-to-brief.json>
     python tools/verify_sources.py --brief <path-to-brief.json>
     ```
   - Confirms that all statistical figures (`statValue`, percentages, latencies, GPU counts) and direct quotes are grounded in primary sources before any audio synthesis or video rendering begins.

---

## 2. Strict Content & Editorial Integrity Rules

1. **Zero Fictional Media Context**:
   - **Never** fabricate simulated news articles, mock author bylines, or fictional publication dates (e.g., never create a mock "Bloomberg Scoop" with real reporters' names on an unverified date).
   - All editorial cards must truthfully identify what they are: official company releases, verified technical benchmark telemetry, or authentic industry reports.

2. **Accurate Hardware, Energy, and Infrastructure Reporting**:
   - **Hardware scale & timeline**: Always state exact milestones as documented by primary sources. Distinguish between initial launches (e.g., Colossus's initial 100,000 GPU cluster built in 122 days) and subsequent expansions (scaling to 200,000 GPUs).
   - **Energy infrastructure**: Accurately report energy arrangements. For example, for xAI Memphis Colossus:
     - **Do NOT** claim traditional utility expansion deals with the TVA.
     - **Accurately report** that xAI bypassed regional grid bottlenecks and interconnection delays by deploying an independent array of on-site natural gas turbine generators and Tesla Megapacks.
   - **Model families**: Do not invent speculative version increments. Reference verified active model families (e.g., Grok models, GPT-Live-1) documented in primary sources or `reference/frontier_models.json`.

3. **Verifiable Quotes Only**:
   - Direct quote slides must use the exact, unparaphrased wording published by the speaker or official release (e.g., Elon Musk's public statement: *"Colossus is the most powerful training system in the world. Nice work by xAI team, NVIDIA and our many partners/suppliers."*).

4. **Accurate Visual Depiction of Real People (Cartoon Grounding Standard)**:
   - When depicting real-world figures (CEOs, executives, researchers, founders, politicians, judges, officials) in cutouts or thumbnails, create a stylized cartoon or character illustration.
   - The agent **must** use the web to retrieve an actual live/real photograph of the person first and provide it as reference (`ImagePaths`), ensuring the cartoon accurately reflects their recognizable real-world likeness (hairstyle, eyeglasses, facial shape, and characteristic attire). Never fabricate a generic substitute or dress tech founders in generic formal suits when their real-world persona is different.

5. **Script Punctuation & Speech Continuation Standard (Hard TTS Invariant)**:
   - **Allowed Characters Only**: Narration scripts must contain **ONLY spoken words, commas (`,`), periods (`.`), and quotation marks (`"` or `'`)**.
   - **Strictly Prohibited**: **Never use hyphens (`-`), em-dashes (`â€”`), en-dashes (`â€“`), colons (`:`), semicolons (`;`), parentheses `()`, brackets `[]`, slashes (`/`), ellipses (`...`), or special symbols (`$`, `%`, `&`, `+`, `@`, `#`)**.
   - **Speech Continuity Rationale**: Non-standard punctuation like hyphens, dashes, and colons can disrupt speech preparation and caption word tokens; retain the approved punctuation rules and review Kokoro pronunciation.
   - **Formatting Conversions**:
     - Hyphens in compound words and numbers must be replaced with spaces (e.g., `twenty four billion` instead of `twenty-four billion`; `three point five` instead of `three-point-five`; `open weight` instead of `open-weight`; `co founder` instead of `co-founder`).
     - Em-dashes and en-dashes must be replaced with commas or periods (e.g., `dollars, cementing` instead of `dollarsâ€”cementing`).
     - Colons and semicolons must be replaced with commas or periods (e.g., `strategic evolution, expanding` instead of `strategic evolution:`).
     - Currency, numbers, and percentages must be spelled out fully in words (`twenty four billion dollars`, `sixty four percent`).

---

## 3. Production Lifecycle & Approval Gates

1. **Mandatory High-Impact AI Thumbnail (In-Flow Standard)**:
   - Every video must include an eye-catching, broadcast-quality AI thumbnail generated via Nano Banana Pro / Imagen 3 (`generate_image`).
   - The thumbnail must be in 9:16 vertical format, featuring key real-world figures relevant to the story (e.g. Sam Altman, Elon Musk, a named senator or judge), subject-appropriate broadcast art in the channel palette (holographic telemetry for AI stories; the Capitol, a gavel, a ballot or a bill for politics; a lab, satellite, turbine or clinic for good-future stories), and **mandatory bold, punchy title typography** (e.g. 2â€“5 high-contrast words rendered directly on the thumbnail within the upper or center safe zone, clearly legible on mobile feeds).
   - **Thumbnail full-bleed & Shorts safe frame standard (user update September 18, 2026)**: The thumbnail background art must cover the whole page edge-to-edge (100% full bleed, zero letterboxing or borders). Only the headline text and key characters (illustrated figures, faces, or focal props) must be composed safely within the central Shorts frame: keep all title lettering, outlines, and drop shadows strictly below the top 15% of the canvas (at least 288px down on 1080x1920), with the complete title block between 18% and 38% canvas height and at least 8% side margins. Key characters and faces must sit in the central area, clear of the bottom 20–25% where YouTube overlays the channel avatar, sound badge, description, and subscription buttons. Both text and characters must be fully framed and visible inside the centered 2:3 crop (and mobile feeds).
   - Thumbnails must be stored inside the run directory as `thumbnail.jpg` (and `thumbnail_*.jpg` for alternative options) so they are automatically packaged with the video.

2. **Draft Staging by Default**:
   - Every newly rendered video and run package is automatically staged into a self-contained folder in **`Documents/2moroBrief Draft/YYYY-MM-DD_<slug>/`**.
   - No automated system or agent may ever bypass draft staging or promote directly to **`Final`**.

3. **Explicit Approval & Self-Contained Folder in Final**:
   - A video is only promoted to `Documents/2moroBrief Final` when explicitly commanded by the user via:
     ```powershell
     python pipeline.py approve --run-dir runs/<run_dir>
     ```
   - **Self-Contained Video Folder**: Promotion creates a dedicated folder `Documents/2moroBrief Final/YYYY-MM-DD_<slug>/` containing:
     - The video file (`YYYY-MM-DD_<slug>.mp4` and `final.mp4`)
     - The AI thumbnail(s) (`thumbnail.jpg`, `thumbnail_*.jpg`)
     - Complete run assets (`brief.json`, `script.txt`, `narration.wav`, `captures/`, telemetry)
   - **Zero Root Clutter**: No loose `.mp4` or `.jpg` files may be left in the root of `Documents/2moroBrief Final/`. Everything related to the video must be neatly housed within its dedicated folder.

4. **Explicit Approval for Live Publication**:
   - Publishing live to YouTube via `scripts/youtube_upload.py` requires:
     1. Video must already be promoted to `Final`.
     2. An explicit user command to publish live.

---

## 4. Multi-Agent Swarm Screenshot Harvesting Standard (LLM-Agnostic)

When gathering visual evidence and live site captures, every production run activates an **Agent Swarm** with strict non-overlapping rules. The architecture is explicitly **LLM-agnostic**â€”it operates cleanly whether commanded by Antigravity, Claude Code, ChatGPT / Operator, or terminal CLI.

1. **Autonomous Harvester Specialization**:
   - The swarm coordinates specialized worker agents:
     - **`NewsHarvester`**: Primary investigative and breaking journalism (`cyberscoop.com`, `reuters.com`, `wsj.com`, `bloomberg.com`, etc.).
     - **`PlatformHarvester`**: Code repositories and package ecosystems (`rubygems.org`, `pypi.org`, `npmjs.com`, `github.com`, etc.).
     - **`DisclosuresHarvester`**: Official lab announcements, executive statements, and regulatory filings (`openai.com`, `deepmind.google`, `sec.gov`, etc.).
     - **`TelemetryHarvester`**: Security research, CVE databases, and benchmark telemetry (`nvd.nist.gov`, `cve.org`, etc.).
     - **`CivicHarvester`**: Government records, legislation, courts, elections and regulation (`congress.gov`, `supremecourt.gov`, `federalregister.gov`, `gov.uk`, `europa.eu`, etc.) for the politics lane.
     - **`ScienceHarvester`**: Peer-reviewed journals, agencies, polling and public data (`nature.com`, `science.org`, `who.int`, `nasa.gov`, `pewresearch.org`, `ourworldindata.org`, etc.) for the good-future lane.

2. **Strict Quota & Deduplication Invariants (Zero Redundancy)**:
   - **Per-Agent Quota**: Each agent gathers a maximum of **5 screenshots** per run (`--max-per-agent 5`).
   - **Domain Exclusivity (No Shared Sites)**: No two agents may screenshot or claim the same domain. The first agent to claim a domain holds exclusive rights to it for the duration of the run.
   - **URL Exclusivity**: No exact URL may be visited or captured more than once across the entire swarm.
   - **Perceptual & Cryptographic Image Hashing**:
     - Bit-for-bit duplicate detection via SHA-256.
     - Visual perceptual duplicate detection via 64-bit difference hashing (`dHash`). Any image with Hamming distance $\le 5$ ($>92\%$ visual similarity) is rejected automatically to eliminate near-duplicate crops or redundant layouts.
   - **Bounding Box Quality Gate**: Every capture must measure real rendered elements using Playwright, enforcing $w \ge 40$, $h \ge 30$, and clean ad/overlay dismissal.

3. **Universal CLI & Codebase Invocation**:
   - Any LLM or human runner can execute:
     ```powershell
     python tools/swarm_screenshot_harvester.py --run-dir runs/<run_dir> --targets-file <targets.json> --max-per-agent 5
     ```
   - All captures, bboxes, and contact sheets are output to `assets.json`, `contact_sheet.png`, and audited in `swarm_harvest_summary.json`.


## Permanent editorial cutouts

Every new shared-pipeline video requires 3-6 relevant transparent PNG cutouts and top-level `cutouts` planning/provenance in the brief. Follow the Permanent cutout production standard in `PRODUCTION.md`. This is mandatory across Claude, Codex and Gemini Antigravity, not an optional workflow. Audition narration with `voice-check` before images, then prepare all assets before the full `run`; never bypass missing-asset gates. Inspect the dedicated active-time cutout previews, screenshot/caption clearance and alpha edges. Use stat/evidence shots with the reserved layout. Preserve primary-source, thumbnail, Draft, Final and publication gates.


### Cross-model cutout handoff
Read `CUTOUTS.md` before preparing visual assets. It is the shared cutout art-direction and review guide for all models. Use `produce.ps1` so Python validates 3-6 assets, transparency, native resolution, provenance and narration phrases, and Remotion applies the same cardboard-subject-fit-v6 treatment. Never bypass checks with one-off renders. A chat without this repository and shell access cannot execute this workflow.


Cutouts use seeded left/center/right safe slots with no consecutive repeats. Follow CUTOUTS.md for placement bounds and review; narration timing stays unchanged.


Current cutout behavior: follow CUTOUTS.md for cardboard-subject-fit-v6. Multiple cutouts may share a scene (up to two simultaneous, more sequentially within the 3-6 per-video total); no on-screen ILLUSTRATION label. Use pipeline-assigned lanes and retain narration/provenance checks.

### Permanent moving globe background
Use the approved option A transparent wireframe Earth in the current teal/blue/purple palette for all future shared-pipeline videos. Earth rotates continuously and nine orbital light streaks move continuously, with no visible satellite bodies or icons, including through shot transitions and static foreground camera holds. Follow PRODUCTION.md and the shared renderer; preserve readable evidence/caption layers and visible background margins. Do not restore static or screenshot-reflection backgrounds.

### Acoustic caption timing
Future shared-pipeline videos must use the automatic local acoustic alignment of narration.wav (or a reviewed aligned_words.json matching that audio). Do not use estimated word-length timing for highlights. See PRODUCTION.md; alignment failures must be corrected before rendering.

## Required references before every video

Read these shared rules before planning or resuming production; they apply to every model:

- `AGENTS.md`, Recency: cover events from today or yesterday; every source date within seven days or the brief is rejected (the `explainer` lane is exempt from the age limit but still needs real dates).
- `AGENTS.md`, Channel scope: declare the brief `lane` (`ai`, `future`, `politics`, `explainer`) and follow that lane's sourcing, tone, and US politics / very liberal, progressive editorial standards.
- `AGENTS.md`, Production-only scope for every model: follow `produce.ps1`, fix production errors immediately with focused repairs, verify and resume.
- `PRODUCTION.md`, Permanent orbital background and Approved reusable background master: approved transparent moving Earth, existing teal/blue/purple colors, nine moving orbital streaks, no satellite bodies/icons. Use continuous composition timing; the optional 65-second master is for manual edits.
- `PRODUCTION.md`, Sound and captions and Caption highlighting going forward: acoustic word timing from the actual narration, including cutout timing; no estimated highlight fallback. Review synchronization.
- `PRODUCTION.md`, Thumbnail standard for future videos: full-bleed background art covering the whole page edge-to-edge; title text and key characters safely inside the Shorts frame (top 15% clear, title between 18–38% height, characters clear of bottom overlays, at least 8% side margins, all key elements inside centered 2:3 crop).
- `CUTOUTS.md`: current cardboard-subject-fit-v6 treatment, 3â€“6 relevant transparent assets, authentic photo references for illustrated people, provenance and narration-matched placement.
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


### Primary producer: Gemini/Antigravity
Gemini/Antigravity is the normal editorial producer. Maintain its `GEMINI.md` and `.agents/rules/2morobrief-production.md` handoff whenever shared production behavior changes. Implement reusable improvements through `produce.ps1` and the shared Python/Remotion pipeline, with no dependence on Codex-only tools. Read `cutout_plan.md` after planning and use `produce.ps1 cutout-check --file <first-native-PNG>` to inspect the first asset before generating the rest. Pixel checks never replace real-photo references, provenance, likeness/semantic review, the complete cutout gate or Draft/Final/publication rules.

### Narration clarity

Follow PRODUCTION.md, Narration clarity. Start around 60–75 words, fewer for technical stories. Prefer short sentences, explain unfamiliar terms plainly, and never rush speech to meet a fixed runtime. `plan` writes `narration_plan.json`; inspect difficult terms, density and pronunciation needs before assets. The shared pipeline synthesizes each sentence independently at native Heart speed with measured sentence timing. Optional sourced `narration.pronunciations` affect only speech input; captions retain correct spelling and actual acoustic timing. Verify pronunciation references, listen to the generated terms and inspect `narration_review.json` plus timed review flags. Do not treat slower speech or successful forced alignment as proof that words are correct. Keep current voice, visuals, factual gates and separate Final/publication approvals.

### Standardized Outro & Call to Action (September 26, 2026)

Every 2moroBrief video ends with the standardized, acoustically-aligned glassmorphic Outro (`type: "outro"`, 105 frames / 3.5 seconds at 30 fps):
- **Permanent Narration & Voice**: Spoken by official channel voice local Kokoro v1.0 Heart (`af_heart`) using the exact identical phrase across every video: *"Like, subscribe, and stay ahead of tomorrow."* Master audio is stored at `reference/outro_narration.wav` and staged automatically to `remotion/2morobrief-render/public/outro_narration.wav`.
- **Transparent Sheer Glass Aesthetic**: Uses `GlassmorphicOutro.tsx` with high-transparency sheer glass (`rgba(255, 255, 255, 0.03)`, minimal blur) centered over the rotating wireframe Earth globe and orbital streaks.
- **Acoustic Event Synchronization**:
  - `frames 10–17` ("Like,"): Cursor taps LIKE button at frame 14 with electric cyan flash, morphing button to "LIKED!" with spring bounce.
  - `frames 28–42` ("subscribe,"): Cursor moves to SUBSCRIBE button; clicks down at frame 36–37 with flash, morphing crimson button to graphite "SUBSCRIBED" with teal glowing checkmark and golden notification bell.
  - `frames 54–89` ("and stay ahead of tomorrow."): Golden notification bell rings with acoustic wave arcs, and the tagline *"Stay ahead of tomorrow."* illuminates with high-contrast electric cyan/teal glow.
- **Pipeline Integration**: `pipeline.py` natively supports `type: "outro"`, exempts it from screenshot capture requirements and relevancy checks, and `tools/audio_master.py` extends the music bed so the soundtrack sustains under the outro speech and fades out cleanly over the final 2.5 seconds.

Heart outro timing was recalibrated from local acoustic alignment on October 6, 2026. The native three-second speech is padded with trailing silence to the existing 3.5-second outro. See `reference/outro_narration_alignment.json` for measured word spans and animation events. No voice speed or visual layout is changed; listen/view during each draft review.
