(() => {
  const state = {
    tab: 'studio',
    videos: [],
    selectedVideo: null, // { bucket, slug }
    selectedDetail: null,
    inspectorTab: 'beats',
    editingScript: false,
    jobs: [],
    queue: [],
    selectedJobId: null,
    cutouts: [],
    radarLane: 'tech',
    radarItems: [],
    slotTimes24: ['07:00', '11:00', '15:00', '19:00'],
    cacheBust: Date.now(),
    form: {
      format: 'short',
      lane: 'tech',
      freshness: 'breaking_48h',
      mode: 'draft',
    },
  };

  const $ = (sel) => document.querySelector(sel);
  const $$ = (sel) => Array.from(document.querySelectorAll(sel));

  function toast(msg) {
    const el = $('#toast');
    el.textContent = msg;
    el.style.display = 'block';
    clearTimeout(el._t);
    el._t = setTimeout(() => { el.style.display = 'none'; }, 3800);
  }

  function esc(str) {
    return String(str ?? '').replace(/[&<>"']/g, (m) => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
    }[m]));
  }

  function fileToDataUrl(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = () => reject(new Error('Failed to read file'));
      reader.readAsDataURL(file);
    });
  }

  async function api(url, opts = {}) {
    const res = await fetch(url, {
      headers: { 'Content-Type': 'application/json' },
      ...opts,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
    return data;
  }

  function statusBadge(status) {
    const map = {
      live_public: ['badge-public', 'Live Public'],
      live_private: ['badge-private', 'Private'],
      live_unlisted: ['badge-unlisted', 'Unlisted'],
      ready_to_publish: ['badge-ready', 'Ready to Publish'],
      draft_rendered: ['badge-draft', 'Draft Rendered'],
      draft: ['badge-draft', 'Draft'],
      failed: ['badge-failed', 'Failed'],
    };
    const [cls, label] = map[status] || ['badge-draft', status || 'Unknown'];
    return `<span class="badge ${cls}">${esc(label)}</span>`;
  }

  function fmtTime(sec) {
    if (sec === null || sec === undefined || Number.isNaN(Number(sec))) return '';
    const s = Math.max(0, Number(sec));
    const m = Math.floor(s / 60);
    const rem = (s % 60).toFixed(1).padStart(4, '0');
    return `${m}:${rem}`;
  }

  function pacingInfo(text, beatIdx, isLong) {
    const words = String(text || '').trim().split(/\s+/).filter(Boolean).length;
    const estSec = (words / 2.9).toFixed(1);
    const minW = beatIdx === 0 ? 7 : (isLong ? 12 : 10);
    const maxW = beatIdx === 0 ? 12 : (isLong ? 22 : 17);
    const ok = words >= minW && words <= maxW;
    return { words, estSec, ok, label: `${words}w · ~${estSec}s` };
  }

  // In-App Media Lightbox
  function openLightbox(src, title = 'Asset Preview', sub = '') {
    const modal = $('#lightbox-modal');
    if (!modal) return;
    $('#lightbox-img').src = src;
    $('#lightbox-title').textContent = title;
    $('#lightbox-sub').textContent = sub;
    $('#lightbox-open-raw').href = src;
    modal.classList.remove('hidden');
  }
  function closeLightbox() {
    const modal = $('#lightbox-modal');
    if (modal) modal.classList.add('hidden');
  }
  if ($('#btn-lightbox-close')) $('#btn-lightbox-close').addEventListener('click', closeLightbox);
  if ($('#lightbox-modal')) {
    $('#lightbox-modal').addEventListener('click', (e) => {
      if (e.target === $('#lightbox-modal')) closeLightbox();
    });
  }

  // Global Command Palette (Ctrl+K)
  let cmdSelectedIdx = 0;
  let cmdFilteredItems = [];

  function buildCommandItems() {
    const items = [
      { group: 'Navigate', title: 'One-Click Studio', sub: 'Create videos & scan live breaking radar', run: () => switchTab('studio') },
      { group: 'Navigate', title: 'Video Review Deck', sub: 'Watch HD renders, edit scripts & publish', run: () => switchTab('review') },
      { group: 'Navigate', title: 'Autopilot & Analytics', sub: '4 daily slots, retention charts & rescue', run: () => switchTab('autopilot') },
      { group: 'Navigate', title: 'Cutout Vault', sub: 'Browse & upload 1024px transparent props', run: () => switchTab('cutouts') },
      { group: 'Preset', title: 'Load Preset: Breaking Tech Short (48h)', sub: 'Short 9:16 · Tech · 48h Breaking', run: () => { switchTab('studio'); applyPreset('tech_short'); } },
      { group: 'Preset', title: 'Load Preset: Space / Sci-Fi Short (48h)', sub: 'Short 9:16 · Sci-Fi · 48h Breaking', run: () => { switchTab('studio'); applyPreset('scifi_short'); } },
      { group: 'Preset', title: 'Load Preset: Declassified UAP Dossier', sub: 'Short 9:16 · UAP · Archival', run: () => { switchTab('studio'); applyPreset('uap_dossier'); } },
      { group: 'Preset', title: 'Load Preset: 16:9 Investigative Deep Dive', sub: 'Long-Form 16:9 · FOIA · Archival', run: () => { switchTab('studio'); applyPreset('deep_dive'); } },
      { group: 'Action', title: '⚡ Create Latest Breaking Story Now', sub: 'Produce the #1 freshest story from Breaking Radar immediately', run: () => { switchTab('studio'); createLatestBreaking(); } },
      { group: 'Action', title: '⚡ Queue 5 Fresh Videos Instantly', sub: 'Start #1 now and queue 4 more sequentially', run: () => { switchTab('studio'); queueFiveVideos(false); } },
      { group: 'Action', title: 'Adjust Daily Schedule Times', sub: 'Change Windows Task Scheduler run times for all 4 slots', run: () => switchTab('autopilot') },
      { group: 'Action', title: 'Reconnect YouTube OAuth', sub: 'Open Google sign-in to refresh expired YouTube upload token', run: () => triggerAction('/api/actions/youtube-reauth', 'Opening Google OAuth browser sign-in...') },
      { group: 'Action', title: 'Refresh Live YouTube Analytics', sub: 'Pull latest views & retention insights', run: () => triggerAction('/api/actions/refresh-analytics', 'Refreshing live YouTube Analytics...') },
      { group: 'Action', title: 'Preview 48h Underperformer Rescue (Dry Run)', sub: 'Check stalled videos without applying', run: () => triggerAction('/api/actions/rescue', 'Previewing 48h Rescue candidates (Dry Run)...', { dry_run: true }) },
      { group: 'Action', title: 'Clean Disk (14-Day Hygiene)', sub: 'Prune old draft folders safely', run: () => triggerAction('/api/actions/hygiene', 'Running 14-day disk hygiene...') },
    ];
    for (const v of state.videos.slice(0, 35)) {
      items.push({
        group: 'Video',
        title: v.title,
        sub: `${v.date} · ${v.lane.toUpperCase()} · ${v.format === 'longform' ? '16:9' : '9:16'} · ${v.status.replace(/_/g, ' ')}`,
        run: () => { switchTab('review'); selectVideo(v.bucket, v.slug); },
      });
    }
    return items;
  }

  function renderCmdResults() {
    const q = ($('#cmd-search-input').value || '').trim().toLowerCase();
    const all = buildCommandItems();
    cmdFilteredItems = q
      ? all.filter((it) => it.title.toLowerCase().includes(q) || it.sub.toLowerCase().includes(q) || it.group.toLowerCase().includes(q)).slice(0, 14)
      : all.slice(0, 12);
    cmdSelectedIdx = Math.min(cmdSelectedIdx, Math.max(0, cmdFilteredItems.length - 1));
    const box = $('#cmd-results');
    if (!cmdFilteredItems.length) {
      box.innerHTML = `<div style="padding:20px;text-align:center;color:var(--muted);font-size:13px;">No matching commands or videos.</div>`;
      return;
    }
    box.innerHTML = cmdFilteredItems.map((it, i) => `
      <button class="cmd-row ${i === cmdSelectedIdx ? 'selected' : ''}" data-cmd-idx="${i}">
        <div style="min-width:0;">
          <div class="cmd-row-title">${esc(it.title)}</div>
          <div class="cmd-row-sub">${esc(it.sub)}</div>
        </div>
        <span class="badge badge-draft">${esc(it.group)}</span>
      </button>
    `).join('');
    box.querySelectorAll('[data-cmd-idx]').forEach((b) => b.addEventListener('click', () => {
      const picked = cmdFilteredItems[Number(b.dataset.cmdIdx)];
      closeCmdPalette();
      if (picked) picked.run();
    }));
  }

  function openCmdPalette() {
    const modal = $('#cmd-palette');
    if (!modal) return;
    modal.classList.remove('hidden');
    $('#cmd-search-input').value = '';
    cmdSelectedIdx = 0;
    renderCmdResults();
    setTimeout(() => $('#cmd-search-input').focus(), 10);
  }
  function closeCmdPalette() {
    const modal = $('#cmd-palette');
    if (modal) modal.classList.add('hidden');
  }
  if ($('#btn-open-cmd')) $('#btn-open-cmd').addEventListener('click', openCmdPalette);
  if ($('#cmd-palette')) {
    $('#cmd-palette').addEventListener('click', (e) => {
      if (e.target === $('#cmd-palette')) closeCmdPalette();
    });
  }
  if ($('#cmd-search-input')) {
    $('#cmd-search-input').addEventListener('input', () => { cmdSelectedIdx = 0; renderCmdResults(); });
    $('#cmd-search-input').addEventListener('keydown', (e) => {
      if (e.key === 'ArrowDown') {
        e.preventDefault();
        cmdSelectedIdx = (cmdSelectedIdx + 1) % Math.max(1, cmdFilteredItems.length);
        renderCmdResults();
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        cmdSelectedIdx = (cmdSelectedIdx - 1 + Math.max(1, cmdFilteredItems.length)) % Math.max(1, cmdFilteredItems.length);
        renderCmdResults();
      } else if (e.key === 'Enter') {
        e.preventDefault();
        const picked = cmdFilteredItems[cmdSelectedIdx];
        closeCmdPalette();
        if (picked) picked.run();
      } else if (e.key === 'Escape') {
        closeCmdPalette();
      }
    });
  }

  // Global Keyboard Shortcuts
  document.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault();
      if ($('#cmd-palette') && !$('#cmd-palette').classList.contains('hidden')) closeCmdPalette();
      else openCmdPalette();
      return;
    }
    if (e.key === 'Escape') {
      closeCmdPalette();
      closeLightbox();
      return;
    }
    const tag = (document.activeElement && document.activeElement.tagName || '').toLowerCase();
    if (tag === 'input' || tag === 'textarea' || tag === 'select') return;
    if (e.key === '1') switchTab('studio');
    else if (e.key === '2') switchTab('review');
    else if (e.key === '3') switchTab('autopilot');
    else if (e.key === '4') switchTab('cutouts');
    else if (state.tab === 'review' && (e.key === 'j' || e.key === 'k')) {
      stepSelectedVideo(e.key === 'j' ? 1 : -1);
    }
  });

  // Navigation
  function switchTab(tab) {
    state.tab = tab;
    $$('.nav-btn').forEach((b) => b.classList.toggle('active', b.dataset.tab === tab));
    $$('.tab-panel').forEach((p) => p.classList.toggle('hidden', p.id !== `tab-${tab}`));
    if (tab === 'review' && !state.videos.length) loadVideos();
    if (tab === 'autopilot') { loadSchedule(); loadAnalytics(); }
    if (tab === 'cutouts' && !state.cutouts.length) loadCutouts();
  }
  $$('.nav-btn').forEach((btn) => btn.addEventListener('click', () => switchTab(btn.dataset.tab)));

  // Pill groups & Viral Presets
  function setFormValue(groupId, key, val) {
    state.form[key] = val;
    const group = $(`#${groupId}`);
    if (group) {
      group.querySelectorAll('.choice-pill').forEach((b) => b.classList.toggle('active', b.dataset.val === val));
    }
    if (key === 'format') {
      const badge = $('#badge-est-runtime');
      if (badge) badge.textContent = val === 'longform' ? '~3m Long-Form' : '~26s Short';
    }
    if (key === 'lane') {
      setRadarLane(val, true);
    }
  }

  function setRadarLane(lane, triggerScan = true) {
    state.radarLane = lane;
    const tabs = $('#radar-lane-tabs');
    if (tabs) {
      tabs.querySelectorAll('[data-rlane]').forEach((b) => b.classList.toggle('active', b.dataset.rlane === lane));
    }
    if (triggerScan) scanRadar(false);
  }

  function bindPills(groupId, key) {
    const group = $(`#${groupId}`);
    if (!group) return;
    group.addEventListener('click', (e) => {
      const btn = e.target.closest('.choice-pill');
      if (!btn) return;
      setFormValue(groupId, key, btn.dataset.val);
    });
  }
  bindPills('grp-format', 'format');
  bindPills('grp-lane', 'lane');
  bindPills('grp-freshness', 'freshness');
  bindPills('grp-mode', 'mode');

  const PRESETS = {
    tech_short: { format: 'short', lane: 'tech', freshness: 'breaking_48h', mode: 'draft', label: 'Breaking Tech Short (48h)' },
    scifi_short: { format: 'short', lane: 'scifi', freshness: 'breaking_48h', mode: 'draft', label: 'Breaking Space/Sci-Fi Short (48h)' },
    uap_dossier: { format: 'short', lane: 'uap', freshness: 'archival', mode: 'draft', label: 'Declassified UAP Dossier Short' },
    mystery_short: { format: 'short', lane: 'supernatural', freshness: 'breaking_7d', mode: 'draft', label: 'Unexplained Mystery Short (7d)' },
    deep_dive: { format: 'longform', lane: 'conspiracy', freshness: 'archival', mode: 'draft', label: '16:9 Investigative Deep Dive' },
  };
  function applyPreset(key) {
    const p = PRESETS[key];
    if (!p) return;
    setFormValue('grp-format', 'format', p.format);
    setFormValue('grp-lane', 'lane', p.lane);
    setFormValue('grp-freshness', 'freshness', p.freshness);
    setFormValue('grp-mode', 'mode', p.mode);
    scanRadar(false);
    toast(`Preset loaded: ${p.label}`);
  }
  if ($('#preset-bar')) {
    $('#preset-bar').addEventListener('click', (e) => {
      const btn = e.target.closest('[data-preset]');
      if (!btn) return;
      applyPreset(btn.dataset.preset);
    });
  }

  if ($('#radar-lane-tabs')) {
    $('#radar-lane-tabs').addEventListener('click', (e) => {
      const btn = e.target.closest('[data-rlane]');
      if (!btn) return;
      setRadarLane(btn.dataset.rlane, true);
    });
  }

  // Discovery Tabs (Breaking Radar | AI Idea Pitcher)
  if ($('#discovery-tabs')) {
    $('#discovery-tabs').addEventListener('click', (e) => {
      const btn = e.target.closest('[data-dtab]');
      if (!btn) return;
      const tab = btn.dataset.dtab;
      $('#discovery-tabs').querySelectorAll('[data-dtab]').forEach((b) => b.classList.toggle('active', b.dataset.dtab === tab));
      $('#dtab-radar').classList.toggle('hidden', tab !== 'radar');
      $('#dtab-pitcher').classList.toggle('hidden', tab !== 'pitcher');
      $('#btn-scan-radar').classList.toggle('hidden', tab !== 'radar');
      $('#btn-pitch-ideas').classList.toggle('hidden', tab !== 'pitcher');
    });
  }

  // Lower Shelf Tabs (Recent Creations | Today's 4 Auto Slots)
  if ($('#shelf-tabs')) {
    $('#shelf-tabs').addEventListener('click', (e) => {
      const btn = e.target.closest('[data-stab]');
      if (!btn) return;
      const tab = btn.dataset.stab;
      $('#shelf-tabs').querySelectorAll('[data-stab]').forEach((b) => b.classList.toggle('active', b.dataset.stab === tab));
      $('#stab-recent').classList.toggle('hidden', tab !== 'recent');
      $('#stab-slots').classList.toggle('hidden', tab !== 'slots');
    });
  }

  // Collapsible Broadcast Pipeline Console
  let pipelineManuallyToggled = false;
  function setPipelineExpanded(expanded) {
    const body = $('#pipeline-body');
    const btn = $('#btn-toggle-pipeline');
    if (!body || !btn) return;
    body.classList.toggle('hidden', !expanded);
    btn.textContent = expanded ? 'Hide Console' : 'Show Console';
  }
  if ($('#btn-toggle-pipeline')) {
    $('#btn-toggle-pipeline').addEventListener('click', () => {
      pipelineManuallyToggled = true;
      const isHidden = $('#pipeline-body').classList.contains('hidden');
      setPipelineExpanded(isHidden);
    });
  }

  $('#btn-clear-url').addEventListener('click', () => {
    $('#inp-source-url').value = '';
    $('#wrap-source-url').classList.add('hidden');
  });

  // Live Studio Clock & Next Auto Slot Countdown
  function updateHeroClock() {
    const now = new Date();
    const clk = $('#hero-clock');
    if (clk) {
      clk.textContent = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    }
    const cd = $('#hero-countdown');
    if (cd) {
      const parsed = (state.slotTimes24 || ['07:00', '11:00', '15:00', '19:00'])
        .map((t) => {
          const m = /^(\d{2}):(\d{2})$/.exec(t || '');
          return m ? [Number(m[1]), Number(m[2])] : null;
        })
        .filter(Boolean)
        .sort((a, b) => a[0] * 60 + a[1] - (b[0] * 60 + b[1]));
      const times = parsed.length ? parsed : [[7, 0], [11, 0], [15, 0], [19, 0]];
      let target = null;
      for (const [h, m] of times) {
        const cand = new Date(now);
        cand.setHours(h, m, 0, 0);
        if (cand > now) { target = cand; break; }
      }
      if (!target) {
        target = new Date(now);
        target.setDate(target.getDate() + 1);
        target.setHours(times[0][0], times[0][1], 0, 0);
      }
      const minsTotal = Math.max(0, Math.round((target - now) / 60000));
      const hh = Math.floor(minsTotal / 60);
      const mm = minsTotal % 60;
      const lbl = target.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
      cd.textContent = `${lbl} • ${hh}h ${String(mm).padStart(2, '0')}m`;
    }
  }

  // Today's 4-Slot Broadcast Strip
  async function loadTodaySlots() {
    const strip = $('#today-slot-strip');
    if (!strip) return;
    try {
      const data = await api('/api/today-slots');
      const slots = data.slots || [];
      const activeTimes = slots.filter((s) => s.task_state !== 'Disabled' && s.time_24).map((s) => s.time_24);
      if (activeTimes.length) {
        state.slotTimes24 = activeTimes;
        updateHeroClock();
      }
      const pubCount = slots.filter((s) => s.status === 'published').length;
      const pill = $('#slots-summary-pill');
      if (pill) pill.textContent = `${pubCount}/${slots.length || 4}`;
      strip.innerHTML = slots.map((s) => {
        const pill = s.status === 'published'
          ? '<span class="badge badge-public">✓ Published</span>'
          : s.status === 'running'
            ? '<span class="badge badge-ready pulsing">● Running</span>'
            : s.status === 'disabled'
              ? '<span class="badge badge-draft">Paused</span>'
              : '<span class="badge badge-draft">Scheduled</span>';
        const thumb = s.thumbnail_url
          ? `<img class="slot-mini-thumb" src="${esc(s.thumbnail_url)}?t=${state.cacheBust}" alt="" />`
          : '';
        const body = s.youtube_url
          ? `<div class="slot-title"><a href="${esc(s.youtube_url)}" target="_blank" rel="noopener">${esc(s.title || s.slug)}</a></div>`
          : `<div class="slot-title" style="color:var(--muted);">${esc(s.format.toUpperCase())} &middot; ${esc(s.lane.toUpperCase())}</div>`;
        const action = s.status === 'published' && s.slug
          ? `<button class="btn btn-sm" data-open-slug="${esc(s.slug)}">Review</button>`
          : s.status !== 'running'
            ? `<button class="btn btn-sm btn-primary" data-quick-slot="${esc(s.slot)}">Run Now</button>`
            : '';
        return `
          <div class="slot-tile ${esc(s.status)}">
            <div class="slot-top">
              <span class="slot-time">${esc(s.time)} MT</span>
              ${pill}
            </div>
            <div class="slot-body">
              ${thumb}
              <div style="min-width:0;flex:1;">
                ${body}
                <div style="display:flex;justify-content:space-between;align-items:center;margin-top:6px;">
                  <span class="badge badge-lane">${esc(s.lane)}</span>
                  ${action}
                </div>
              </div>
            </div>
          </div>
        `;
      }).join('');

      strip.querySelectorAll('[data-open-slug]').forEach((b) => b.addEventListener('click', async () => {
        await loadVideos();
        const found = state.videos.find((v) => v.slug === b.dataset.openSlug);
        switchTab('review');
        if (found) selectVideo(found.bucket, found.slug);
      }));
      strip.querySelectorAll('[data-quick-slot]').forEach((b) => b.addEventListener('click', async () => {
        const res = await api('/api/schedule/run', {
          method: 'POST',
          body: JSON.stringify({ slot: b.dataset.quickSlot, privacy: 'public' }),
        });
        state.selectedJobId = res.job.id;
        toast(`Started slot: ${b.dataset.quickSlot}`);
        pollJobs();
      }));
    } catch (_) {}
  }

  // Overview KPIs
  async function loadOverview(force = false) {
    try {
      const d = await api(force ? '/api/overview?refresh=1' : '/api/overview');
      $('#kpi-public').textContent = d.counts.live_public;
      $('#kpi-ready').textContent = d.counts.ready_to_publish;
      $('#kpi-total').textContent = d.counts.total;
      $('#kpi-jobs').textContent = d.active_jobs + (d.queued_jobs || 0);
      $('#pill-active-jobs').textContent = `${d.active_jobs} jobs`;
      $('#pill-ready-count').textContent = d.counts.ready_to_publish;
      if (d.channel && $('#hero-channel-badge')) {
        const eng = d.auth_engine ? ` • ${d.auth_engine}` : '';
        $('#hero-channel-badge').textContent = `${d.channel}${eng}`;
      }
      const ytBanner = $('#yt-auth-banner');
      if (ytBanner && d.youtube_auth) {
        const expired = d.youtube_auth.ok === false;
        ytBanner.classList.toggle('hidden', !expired);
        if (expired && $('#yt-auth-error')) {
          $('#yt-auth-error').textContent = d.youtube_auth.error || 'Click Reconnect to re-authorize YouTube publishing.';
        }
      }
    } catch (err) {
      console.error(err);
    }
  }

  // Launch One-Click Production OR Queue
  function buildProducePayload(override = {}) {
    return {
      format: override.format || state.form.format,
      lane: override.lane || state.form.lane,
      freshness: override.freshness || state.form.freshness,
      mode: override.mode || state.form.mode,
      topic: override.topic !== undefined ? override.topic : $('#inp-topic').value.trim(),
      source_url: override.source_url !== undefined ? override.source_url : $('#inp-source-url').value.trim(),
    };
  }

  async function launchProduce(override = {}) {
    try {
      const res = await api('/api/produce', { method: 'POST', body: JSON.stringify(buildProducePayload(override)) });
      if (res.queued) {
        state.queue = res.queue || [];
        renderQueue();
        toast(`Another render is active — queued next automatically (${state.queue.length} waiting)`);
      } else if (res.job) {
        state.selectedJobId = res.job.id;
        toast(`Started: ${res.job.label}`);
      }
      setPipelineExpanded(true);
      switchTab('studio');
      await pollJobs();
    } catch (err) {
      toast(`Error: ${err.message}`);
    }
  }

  async function addToQueue(override = {}) {
    try {
      const res = await api('/api/queue/add', { method: 'POST', body: JSON.stringify(buildProducePayload(override)) });
      if (res.started_job) {
        state.selectedJobId = res.started_job.id;
        toast(`Queue idle — started immediately: ${res.started_job.label}`);
      } else {
        toast(`Added to sequential queue (${(res.queue || []).length} waiting)`);
      }
      state.queue = res.queue || [];
      renderQueue();
      setPipelineExpanded(true);
      await pollJobs();
    } catch (err) {
      toast(`Queue error: ${err.message}`);
    }
  }

  async function queueBatchSpecs(specs, label = 'Batch') {
    if (!specs.length) return toast('No stories available to queue.');
    try {
      const res = await api('/api/queue/batch', {
        method: 'POST',
        body: JSON.stringify({ items: specs }),
      });
      if (res.started_job) {
        state.selectedJobId = res.started_job.id;
        toast(`${label}: started #1 immediately + ${(res.queue || []).length} queued next!`);
      } else {
        toast(`${label}: added ${res.added_count} videos to sequential queue (${(res.queue || []).length} waiting)`);
      }
      state.queue = res.queue || [];
      renderQueue();
      setPipelineExpanded(true);
      await pollJobs();
      await loadOverview();
    } catch (err) {
      toast(`Batch queue error: ${err.message}`);
    }
  }

  function getFreshRadarStories() {
    const fresh = (state.radarItems || []).filter((it) => !it.already_used);
    return fresh.length ? fresh : (state.radarItems || []);
  }

  async function createLatestBreaking() {
    const pool = getFreshRadarStories();
    if (!pool.length) {
      toast('Scanning Breaking Radar first...');
      await scanRadar(true);
    }
    const latest = getFreshRadarStories()[0];
    if (!latest) return toast('No breaking stories found in this lane yet.');
    await launchProduce({
      format: state.form.format,
      lane: state.radarLane,
      freshness: 'breaking_48h',
      mode: state.form.mode,
      topic: latest.title,
      source_url: latest.url,
    });
  }

  async function queueFiveVideos(fromRadarOnly = false) {
    const lane = fromRadarOnly ? state.radarLane : state.form.lane;
    const days = state.form.freshness === 'breaking_7d' ? 7 : 3;
    let pool = [];
    if (fromRadarOnly && state.radarItems.length) {
      pool = getFreshRadarStories();
    } else if (!fromRadarOnly && lane === state.radarLane && state.radarItems.length) {
      pool = getFreshRadarStories();
    } else {
      try {
        const params = new URLSearchParams({ lane, days: String(days), q: '', refresh: '0' });
        const data = await api(`/api/trending?${params.toString()}`);
        const items = data.items || [];
        const fresh = items.filter((it) => !it.already_used);
        pool = fresh.length ? fresh : items;
      } catch (_) {
        pool = [];
      }
    }
    const specs = [];
    const seenUrls = new Set();
    const baseTopic = !fromRadarOnly ? $('#inp-topic').value.trim() : '';
    const baseUrl = !fromRadarOnly ? $('#inp-source-url').value.trim() : '';

    if (baseTopic) {
      specs.push(buildProducePayload({ topic: baseTopic, source_url: baseUrl }));
      if (baseUrl) seenUrls.add(baseUrl);
    }

    for (const it of pool) {
      if (specs.length >= 5) break;
      if (it.url && seenUrls.has(it.url)) continue;
      if (it.url) seenUrls.add(it.url);
      specs.push({
        format: state.form.format,
        lane,
        freshness: fromRadarOnly ? 'breaking_48h' : state.form.freshness,
        mode: state.form.mode,
        topic: it.title,
        source_url: it.url,
      });
    }

    // Fill any remaining slots up to 5 with auto-selected diverse lanes if radar had < 5 items
    const fallbackLanes = [lane, 'tech', 'scifi', 'uap', 'supernatural', 'conspiracy'];
    let fi = 0;
    while (specs.length < 5) {
      specs.push({
        format: state.form.format,
        lane: fallbackLanes[fi % fallbackLanes.length],
        freshness: state.form.freshness,
        mode: state.form.mode,
        topic: '',
        source_url: '',
      });
      fi += 1;
    }

    await queueBatchSpecs(specs, fromRadarOnly ? 'Top 5 Breaking' : `5-Video ${lane.toUpperCase()} Batch`);
  }

  $('#btn-launch-produce').addEventListener('click', () => launchProduce());
  if ($('#btn-add-queue')) $('#btn-add-queue').addEventListener('click', () => addToQueue());
  if ($('#btn-queue-5')) $('#btn-queue-5').addEventListener('click', () => queueFiveVideos(false));
  if ($('#btn-radar-create-top')) $('#btn-radar-create-top').addEventListener('click', () => createLatestBreaking());
  if ($('#btn-radar-queue-5')) $('#btn-radar-queue-5').addEventListener('click', () => queueFiveVideos(true));
  if ($('#btn-clear-queue')) {
    $('#btn-clear-queue').addEventListener('click', async () => {
      const res = await api('/api/queue', { method: 'DELETE' });
      state.queue = res.queue || [];
      renderQueue();
      loadOverview();
      toast(`Cleared ${res.removed || 0} queued video(s)`);
    });
  }

  // AI Executive Producer Idea Pitcher
  if ($('#btn-pitch-ideas')) {
    $('#btn-pitch-ideas').addEventListener('click', async () => {
      const btn = $('#btn-pitch-ideas');
      const box = $('#pitch-container');
      btn.disabled = true;
      btn.textContent = 'Pitching...';
      box.innerHTML = `<div style="grid-column:1/-1;color:var(--muted);padding:20px;text-align:center;">Gemini Executive Producer is analyzing live <strong>${esc(state.form.lane.toUpperCase())}</strong> stories...</div>`;
      try {
        const res = await api('/api/studio/pitch-ideas', {
          method: 'POST',
          body: JSON.stringify({ lane: state.form.lane, freshness: state.form.freshness }),
        });
        const ideas = res.ideas || [];
        if (!ideas.length) {
          box.innerHTML = `<div style="grid-column:1/-1;color:var(--muted);padding:16px;text-align:center;">No fresh story seeds found. Try switching Freshness to <strong>This Week (7d)</strong> or <strong>Archival</strong>.</div>`;
        } else {
          box.innerHTML = ideas.map((id, i) => `
            <div class="pitch-card">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
                <span class="badge badge-ready">✨ ${esc(id.why_viral)}</span>
                <span class="badge badge-draft">${esc(id.recommended_format.toUpperCase())} &middot; ${esc(id.publisher || id.lane)}</span>
              </div>
              <div class="pitch-title">${esc(id.title)}</div>
              <div class="pitch-angle">${esc(id.angle)}</div>
              <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:auto;">
                <button class="btn btn-sm btn-primary" data-pitch-go="${i}">⚡ Produce Now</button>
                <button class="btn btn-sm" data-pitch-q="${i}">+ Queue</button>
                <button class="btn btn-sm" data-pitch-load="${i}">Load Form</button>
              </div>
            </div>
          `).join('');

          box.querySelectorAll('[data-pitch-go]').forEach((b) => b.addEventListener('click', () => {
            const it = ideas[Number(b.dataset.pitchGo)];
            launchProduce({ format: it.recommended_format, lane: it.lane, freshness: it.freshness, mode: state.form.mode, topic: it.topic, source_url: it.source_url });
          }));
          box.querySelectorAll('[data-pitch-q]').forEach((b) => b.addEventListener('click', () => {
            const it = ideas[Number(b.dataset.pitchQ)];
            addToQueue({ format: it.recommended_format, lane: it.lane, freshness: it.freshness, mode: state.form.mode, topic: it.topic, source_url: it.source_url });
          }));
          box.querySelectorAll('[data-pitch-load]').forEach((b) => b.addEventListener('click', () => {
            const it = ideas[Number(b.dataset.pitchLoad)];
            $('#inp-topic').value = it.topic;
            if (it.source_url) {
              $('#inp-source-url').value = it.source_url;
              $('#wrap-source-url').classList.remove('hidden');
            }
            toast('Loaded pitched topic into Creator');
          }));
        }
      } catch (err) {
        box.innerHTML = `<div style="grid-column:1/-1;color:var(--red);padding:16px;">Pitch error: ${esc(err.message)}</div>`;
      } finally {
        btn.disabled = false;
        btn.textContent = '✨ Pitch 4 Ideas';
      }
    });
  }

  // Breaking News Radar
  function renderRadarItems() {
    const list = $('#radar-list');
    const hideCovered = $('#chk-hide-covered') && $('#chk-hide-covered').checked;
    const lane = state.radarLane;
    const shown = hideCovered ? state.radarItems.filter((it) => !it.already_used) : state.radarItems;
    if (!shown.length) {
      list.innerHTML = `<div style="color:var(--muted);padding:24px;text-align:center;">No breaking stories match this filter. Try unchecking <strong>Fresh only</strong> or switching to <strong>Last 7d</strong>.</div>`;
      return;
    }
    list.innerHTML = shown.map((it, idx) => `
      <div class="radar-item">
        <div class="radar-meta">
          <span><strong>${esc(it.publisher || it.domain)}</strong> &middot; ${esc(it.date)}</span>
          ${it.already_used ? '<span class="badge badge-draft">Already Covered</span>' : '<span class="badge badge-public">Fresh</span>'}
        </div>
        <div class="radar-title"><a href="${esc(it.url)}" target="_blank" rel="noopener">${esc(it.title)}</a></div>
        ${it.summary ? `<div class="radar-summary">${esc(it.summary)}</div>` : ''}
        <div class="radar-actions">
          <button class="btn btn-sm btn-primary" data-radar-short="${idx}">⚡ Produce</button>
          <button class="btn btn-sm" data-radar-q="${idx}">+ Queue</button>
          <button class="btn btn-sm" data-radar-load="${idx}">Load into Form</button>
        </div>
      </div>
    `).join('');

    list.querySelectorAll('[data-radar-short]').forEach((b) => b.addEventListener('click', () => {
      const it = shown[Number(b.dataset.radarShort)];
      launchProduce({ format: state.form.format, lane, freshness: 'breaking_48h', mode: state.form.mode, topic: it.title, source_url: it.url });
    }));
    list.querySelectorAll('[data-radar-q]').forEach((b) => b.addEventListener('click', () => {
      const it = shown[Number(b.dataset.radarQ)];
      addToQueue({ format: state.form.format, lane, freshness: 'breaking_48h', mode: state.form.mode, topic: it.title, source_url: it.url });
    }));
    list.querySelectorAll('[data-radar-load]').forEach((b) => b.addEventListener('click', () => {
      const it = shown[Number(b.dataset.radarLoad)];
      $('#inp-topic').value = it.title;
      $('#inp-source-url').value = it.url;
      $('#wrap-source-url').classList.remove('hidden');
      toast('Loaded breaking story into Creator');
    }));
  }

  async function scanRadar(forceRefresh = false) {
    const lane = state.radarLane;
    const days = $('#sel-radar-days').value;
    const q = $('#inp-radar-query').value.trim();
    const list = $('#radar-list');
    list.innerHTML = `<div style="color:var(--muted);padding:24px;text-align:center;">Scanning live breaking feeds for <strong>${esc(q || lane.toUpperCase())}</strong>...</div>`;
    try {
      const params = new URLSearchParams({ lane, days, q, refresh: forceRefresh ? '1' : '0' });
      const data = await api(`/api/trending?${params.toString()}`);
      state.radarItems = data.items || [];
      renderRadarItems();
    } catch (err) {
      list.innerHTML = `<div style="color:var(--red);padding:16px;">Radar error: ${esc(err.message)}</div>`;
    }
  }
  $('#btn-scan-radar').addEventListener('click', () => scanRadar(true));
  $('#inp-radar-query').addEventListener('keydown', (e) => { if (e.key === 'Enter') scanRadar(true); });
  $('#sel-radar-days').addEventListener('change', () => scanRadar(false));
  if ($('#chk-hide-covered')) $('#chk-hide-covered').addEventListener('change', renderRadarItems);

  // Queue & Jobs polling
  function renderQueue() {
    const wrap = $('#queue-wrap');
    const list = $('#queue-list');
    if (!wrap || !list) return;
    $('#queue-count').textContent = state.queue.length;
    wrap.classList.toggle('hidden', state.queue.length === 0);
    list.innerHTML = state.queue.map((it, idx) => `
      <div class="queue-row">
        <div>
          <strong>#${idx + 1} ${esc(it.format.toUpperCase())} &middot; ${esc(it.lane.toUpperCase())}</strong>
          <span style="color:var(--muted);margin-left:6px;">${esc(it.topic || `Auto (${it.freshness})`)}</span>
        </div>
        <button class="btn btn-sm btn-danger" data-rm-q="${esc(it.id)}">Remove</button>
      </div>
    `).join('');
    list.querySelectorAll('[data-rm-q]').forEach((b) => b.addEventListener('click', async () => {
      const res = await api(`/api/queue/${b.dataset.rmQ}`, { method: 'DELETE' });
      state.queue = res.queue || [];
      renderQueue();
      loadOverview();
      toast('Removed from queue');
    }));
  }

  async function pollJobs() {
    try {
      const [data, qData] = await Promise.all([api('/api/jobs'), api('/api/queue')]);
      state.queue = qData.queue || [];
      renderQueue();

      const prevRunning = state.jobs.some((j) => j.status === 'running');
      state.jobs = data.jobs || [];
      const runningJob = state.jobs.find((j) => j.status === 'running');
      const dot = $('#pipe-status-dot');
      if (dot) {
        dot.classList.remove('running', 'ok', 'err');
        if (runningJob) dot.classList.add('running');
        else if (state.jobs[0] && state.jobs[0].status === 'succeeded') dot.classList.add('ok');
        else if (state.jobs[0] && state.jobs[0].status === 'failed') dot.classList.add('err');
      }
      if ((runningJob || state.queue.length > 0) && !pipelineManuallyToggled) {
        setPipelineExpanded(true);
      }
      document.title = runningJob
        ? `● [${runningJob.progress}%] 2moroBrief Command Hub`
        : '2moroBrief Command Hub — YouTube Automation & Review Studio';

      if (prevRunning && !runningJob) {
        state.cacheBust = Date.now();
        loadOverview();
        loadTodaySlots();
        loadVideos();
        if (state.selectedVideo) selectVideo(state.selectedVideo.bucket, state.selectedVideo.slug);
      }
      if (!state.selectedJobId && state.jobs.length) {
        state.selectedJobId = state.jobs[0].id;
      }
      renderJobs();
      if (state.selectedJobId) {
        const detail = await api(`/api/jobs/${state.selectedJobId}/logs`);
        renderActiveJobConsole(detail);
      }
    } catch (_) {}
  }

  function renderJobs() {
    const chips = $('#job-chips');
    chips.innerHTML = state.jobs.slice(0, 8).map((j) => `
      <button class="choice-pill ${j.id === state.selectedJobId ? 'active' : ''}" data-job="${j.id}">
        ${j.status === 'running' ? '● ' : j.status === 'succeeded' ? '✓ ' : '✕ '}${esc(j.label.slice(0, 46))}
      </button>
    `).join('');
    chips.querySelectorAll('[data-job]').forEach((b) => b.addEventListener('click', async () => {
      state.selectedJobId = b.dataset.job;
      renderJobs();
      const detail = await api(`/api/jobs/${state.selectedJobId}/logs`);
      renderActiveJobConsole(detail);
    }));
  }

  function updateStepper(progress, status) {
    const thresholds = [10, 32, 40, 50, 66, 80];
    $$('#pipeline-stepper .step-node').forEach((node, idx) => {
      node.classList.remove('done', 'active');
      if (status === 'succeeded' || progress >= 100) {
        node.classList.add('done');
      } else if (progress >= thresholds[idx]) {
        const nextThresh = thresholds[idx + 1] ?? 100;
        if (progress >= nextThresh) node.classList.add('done');
        else if (status === 'running') node.classList.add('active');
      }
    });
  }

  function renderActiveJobConsole(job) {
    $('#active-job-stage').innerHTML = `<strong>${esc(job.label)}</strong> &mdash; ${esc(job.stage)} (${job.progress}%)`;
    $('#job-progress-bar').style.width = `${job.progress}%`;
    updateStepper(job.progress || 0, job.status);

    const elBadge = $('#job-elapsed-badge');
    if (elBadge && job.started_at) {
      const startMs = Date.parse(job.started_at);
      const endMs = job.finished_at ? Date.parse(job.finished_at) : Date.now();
      const secs = Math.max(0, Math.floor((endMs - startMs) / 1000));
      elBadge.textContent = `${String(Math.floor(secs / 60)).padStart(2, '0')}:${String(secs % 60).padStart(2, '0')}`;
      elBadge.classList.remove('hidden');
    }

    const box = $('#job-console');
    const atBottom = box.scrollTop + box.clientHeight >= box.scrollHeight - 40;
    box.textContent = (job.logs && job.logs.length) ? job.logs.join('\n') : 'Waiting for output...';
    if (atBottom) box.scrollTop = box.scrollHeight;

    $('#btn-cancel-job').classList.toggle('hidden', job.status !== 'running');
    const openBtn = $('#btn-open-job-result');
    if (job.status === 'succeeded' && job.result_slug) {
      openBtn.classList.remove('hidden');
      openBtn.onclick = async () => {
        await loadVideos();
        const found = state.videos.find((v) => v.slug === job.result_slug);
        switchTab('review');
        if (found) selectVideo(found.bucket, found.slug);
      };
    } else {
      openBtn.classList.add('hidden');
    }
  }

  if ($('#btn-copy-logs')) {
    $('#btn-copy-logs').addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText($('#job-console').textContent || '');
        toast('Copied console logs to clipboard');
      } catch (_) { toast('Could not access clipboard'); }
    });
  }
  if ($('#btn-view-all-review')) {
    $('#btn-view-all-review').addEventListener('click', () => switchTab('review'));
  }

  function renderRecentShelf() {
    const shelf = $('#recent-shelf');
    if (!shelf) return;
    const recent = state.videos.filter((v) => v.has_mp4).slice(0, 4);
    if (!recent.length) {
      shelf.innerHTML = `<div style="grid-column:1/-1;color:var(--muted);padding:16px;">No rendered videos yet.</div>`;
      return;
    }
    shelf.innerHTML = recent.map((v) => `
      <div class="recent-card" data-recent-bucket="${esc(v.bucket)}" data-recent-slug="${esc(v.slug)}">
        <div class="recent-thumb-wrap">
          ${v.thumbnail_url ? `<img src="${esc(v.thumbnail_url)}?t=${state.cacheBust}" alt="" loading="lazy" />` : ''}
        </div>
        <div class="recent-body">
          <div style="display:flex;gap:5px;flex-wrap:wrap;">
            ${statusBadge(v.status)}
            <span class="badge badge-lane">${esc(v.lane)}</span>
          </div>
          <div class="recent-title">${esc(v.title)}</div>
          <div style="font-size:11px;color:var(--muted);">${esc(v.date)} &middot; ${esc(v.format === 'longform' ? '16:9' : '9:16')}${v.duration_sec ? ` &bull; ${v.duration_sec}s` : ''}</div>
        </div>
      </div>
    `).join('');
    shelf.querySelectorAll('.recent-card').forEach((c) => c.addEventListener('click', () => {
      switchTab('review');
      selectVideo(c.dataset.recentBucket, c.dataset.recentSlug);
    }));
  }

  $('#btn-cancel-job').addEventListener('click', async () => {
    if (!state.selectedJobId) return;
    await api(`/api/jobs/${state.selectedJobId}/cancel`, { method: 'POST', body: '{}' });
    toast('Cancelling job...');
    pollJobs();
  });

  // Video Review Deck
  let lastFilteredVideos = [];

  function stepSelectedVideo(delta) {
    if (!lastFilteredVideos.length) return;
    const curIdx = state.selectedVideo
      ? lastFilteredVideos.findIndex((v) => v.slug === state.selectedVideo.slug && v.bucket === state.selectedVideo.bucket)
      : -1;
    const nextIdx = Math.max(0, Math.min(lastFilteredVideos.length - 1, (curIdx < 0 ? 0 : curIdx) + delta));
    const target = lastFilteredVideos[nextIdx];
    if (target) {
      state.editingScript = false;
      selectVideo(target.bucket, target.slug);
    }
  }

  async function loadVideos() {
    try {
      const data = await api('/api/videos');
      state.videos = data.videos || [];
      renderVideoList();
      renderRecentShelf();
      if (!state.selectedVideo && state.videos.length) {
        selectVideo(state.videos[0].bucket, state.videos[0].slug);
      }
    } catch (err) {
      toast(`Failed to load videos: ${err.message}`);
    }
  }

  function renderVideoList() {
    const q = ($('#inp-video-search').value || '').toLowerCase();
    const filter = $('#sel-video-filter').value;
    const laneFilter = $('#sel-video-lane') ? $('#sel-video-lane').value : 'all';
    const sortBy = $('#sel-video-sort') ? $('#sel-video-sort').value : 'newest';

    const filtered = state.videos.filter((v) => {
      if (q && !(v.title.toLowerCase().includes(q) || v.slug.toLowerCase().includes(q) || v.lane.toLowerCase().includes(q))) return false;
      if (laneFilter !== 'all' && v.lane !== laneFilter) return false;
      if (filter === 'all') return true;
      if (filter === 'short' || filter === 'longform') return v.format === filter;
      if (filter === 'live_private') return v.status === 'live_private' || v.status === 'live_unlisted';
      return v.status === filter;
    });

    if (sortBy === 'ready') {
      const rank = { ready_to_publish: 0, draft_rendered: 1, live_private: 2, live_unlisted: 3, live_public: 4, failed: 5 };
      filtered.sort((a, b) => (rank[a.status] ?? 9) - (rank[b.status] ?? 9) || b.mtime - a.mtime);
    } else if (sortBy === 'longest') {
      filtered.sort((a, b) => (b.duration_sec || 0) - (a.duration_sec || 0));
    } else if (sortBy === 'beats') {
      filtered.sort((a, b) => (b.beat_count || 0) - (a.beat_count || 0));
    }

    lastFilteredVideos = filtered;
    const el = $('#video-list');
    if (!filtered.length) {
      el.innerHTML = `<div style="color:var(--muted);padding:24px;text-align:center;">No videos match this filter.</div>`;
      return;
    }
    el.innerHTML = filtered.map((v) => {
      const active = state.selectedVideo && state.selectedVideo.slug === v.slug && state.selectedVideo.bucket === v.bucket;
      return `
        <div class="video-row ${active ? 'active' : ''}" data-bucket="${esc(v.bucket)}" data-slug="${esc(v.slug)}">
          ${v.thumbnail_url ? `<img class="video-thumb" src="${esc(v.thumbnail_url)}?t=${state.cacheBust}" alt="" loading="lazy" />` : `<div class="video-thumb"></div>`}
          <div>
            <div class="video-row-title">${esc(v.title)}</div>
            <div class="video-row-meta">
              ${statusBadge(v.status)}
              <span class="badge badge-lane">${esc(v.lane)}</span>
              <span class="badge badge-draft">${esc(v.format === 'longform' ? '16:9' : '9:16')}${v.duration_sec ? ` • ${v.duration_sec}s` : ''}</span>
            </div>
            <div style="font-size:11px;color:var(--muted);margin-top:5px;">${esc(v.date)} &middot; ${esc(v.bucket)}</div>
          </div>
        </div>
      `;
    }).join('');

    el.querySelectorAll('.video-row').forEach((row) => row.addEventListener('click', () => {
      state.editingScript = false;
      selectVideo(row.dataset.bucket, row.dataset.slug);
    }));
  }

  $('#inp-video-search').addEventListener('input', renderVideoList);
  $('#sel-video-filter').addEventListener('change', renderVideoList);
  if ($('#sel-video-lane')) $('#sel-video-lane').addEventListener('change', renderVideoList);
  if ($('#sel-video-sort')) $('#sel-video-sort').addEventListener('change', renderVideoList);
  $('#btn-reload-videos').addEventListener('click', loadVideos);

  async function selectVideo(bucket, slug) {
    state.selectedVideo = { bucket, slug };
    renderVideoList();
    const box = $('#review-inspector');
    box.innerHTML = `<div style="color:var(--muted);padding:40px;text-align:center;">Loading dossier...</div>`;
    try {
      const d = await api(`/api/videos/${bucket}/${encodeURIComponent(slug)}`);
      state.selectedDetail = d;
      if (!state.cutouts.length) loadCutouts();
      renderInspector();
    } catch (err) {
      box.innerHTML = `<div style="color:var(--red);padding:24px;">Error: ${esc(err.message)}</div>`;
    }
  }

  function renderInspector() {
    const d = state.selectedDetail;
    if (!d) return;
    const isLong = d.format === 'longform';
    const box = $('#review-inspector');
    const cb = state.cacheBust;

    const publishControls = d.video_id
      ? `
        <a class="btn btn-primary btn-sm" href="${esc(d.youtube_url)}" target="_blank" rel="noopener">Open on YouTube</a>
        <button class="btn btn-sm ${d.privacy === 'public' ? 'btn-green' : ''}" id="btn-set-public">Public</button>
        <button class="btn btn-sm ${d.privacy === 'unlisted' ? 'btn-amber' : ''}" id="btn-set-unlisted">Unlisted</button>
        <button class="btn btn-sm ${d.privacy === 'private' ? 'btn-primary' : ''}" id="btn-set-private">Private</button>
      `
      : `
        <button class="btn btn-green btn-sm" id="btn-publish-public">Approve &amp; Publish Public</button>
        <button class="btn btn-primary btn-sm" id="btn-publish-private">Upload Private</button>
      `;

    let tabBody = '';
    if (state.inspectorTab === 'beats') {
      const issues = d.coherence_issues || [];
      const coherenceBanner = issues.length
        ? `<div class="coherence-warn"><strong>Story Coherence Warnings (${issues.length}):</strong><br/>${issues.map((x) => `• ${esc(x)}`).join('<br/>')}</div>`
        : `<div class="coherence-ok">✓ Story Coherence Check Passed — clean narrative flow, complete endings, grounded sources.</div>`;

      const editBar = `
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;gap:8px;flex-wrap:wrap;">
          <span style="font-size:12px;color:var(--muted);">Edit any spoken line and re-render the video without re-scraping sources.</span>
          <div style="display:flex;gap:8px;">
            ${state.editingScript
              ? `<button class="btn btn-sm btn-primary" id="btn-save-script">Save Script</button>
                 <button class="btn btn-sm btn-green" id="btn-save-rerender">Save &amp; Re-Render MP4</button>
                 <button class="btn btn-sm" id="btn-cancel-script">Cancel</button>`
              : `<button class="btn btn-sm" id="btn-edit-script">Edit Script Inline</button>`}
          </div>
        </div>
      `;

      tabBody = coherenceBanner + editBar + (d.beats.length
        ? d.beats.map((b, idx) => {
            const hasTime = b.start_sec !== null && b.start_sec !== undefined;
            const timeLabel = hasTime ? `${fmtTime(b.start_sec)} – ${fmtTime(b.end_sec)}` : '';
            const pi = pacingInfo(b.sentence, idx, isLong);
            return `
            <div class="beat-card ${hasTime && !state.editingScript ? 'seekable' : ''}" data-beat-card="${idx}" ${hasTime ? `data-seek="${b.start_sec}" data-end="${b.end_sec}"` : ''}>
              <div class="beat-head-row">
                <div class="beat-num">Beat ${b.index} &middot; ${esc(b.publisher || 'SOURCE')} ${b.date ? `(${esc(b.date)})` : ''}</div>
                <div style="display:flex;gap:6px;align-items:center;">
                  ${state.editingScript ? `<span class="pacing-meter ${pi.ok ? 'ok' : 'warn'}" data-pacing-badge="${idx}">${pi.label}</span>` : ''}
                  ${timeLabel ? `<span class="beat-time-pill" title="Click beat to seek video">▶ ${esc(timeLabel)}</span>` : ''}
                </div>
              </div>
              ${state.editingScript
                ? `<textarea class="textarea" data-beat-edit="${idx}" style="min-height:66px;margin:8px 0;">${esc(b.sentence)}</textarea>`
                : `<div class="beat-spoken">"${esc(b.sentence)}"</div>`}
              <div class="beat-excerpt">
                <strong>Verified Excerpt:</strong> ${esc(b.excerpt || 'N/A')}
                ${b.url ? `<div style="margin-top:4px;"><a href="${esc(b.url)}" target="_blank" rel="noopener">${esc(b.url)}</a></div>` : ''}
              </div>
            </div>
          `;
          }).join('')
        : `<div style="color:var(--muted);">No script beats recorded.</div>`);
    } else if (state.inspectorTab === 'thumbnail') {
      const titleWords = (d.title || '').replace(/#[^\s]+/g, '').trim().split(/\s+/).filter(Boolean);
      const mid = Math.max(1, Math.ceil(Math.min(titleWords.length, 4) / 2));
      const defL1 = titleWords.slice(0, mid).join(' ').toUpperCase();
      const defL2 = titleWords.slice(mid, 4).join(' ').toUpperCase();
      const pkgCutOpts = (d.cutouts || []).map((c) => `<option value="${esc(c.file)}">Video: ${esc(c.subject)} (${esc(c.file)})</option>`).join('');
      const vaultCutOpts = (state.cutouts || []).map((c) => `<option value="${esc(c.file)}">Vault: ${esc(c.subject)}</option>`).join('');

      tabBody = `
        <div class="thumb-studio-grid">
          <div>
            <div class="kpi-label" style="margin-bottom:8px;">Live Thumbnail Preview (click to zoom)</div>
            ${d.thumbnail_url ? `<img id="thumb-live-img" class="lb-trigger" data-lb-src="${esc(d.thumbnail_url)}?t=${cb}" data-lb-title="${esc(d.title)}" data-lb-sub="Broadcast Thumbnail (${isLong ? '1920x1080' : '1080x1920'})" src="${esc(d.thumbnail_url)}?t=${cb}" style="width:100%;border-radius:12px;border:1px solid var(--border);cursor:zoom-in;" />` : '<div style="color:var(--muted);">No thumbnail yet</div>'}
          </div>
          <div>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
              <div class="field">
                <label>Headline Line 1</label>
                <input class="input" id="thumb-line1" value="${esc(defL1)}" placeholder="e.g. SECRET FILES" />
              </div>
              <div class="field">
                <label>Headline Line 2</label>
                <input class="input" id="thumb-line2" value="${esc(defL2)}" placeholder="e.g. EXPOSED" />
              </div>
            </div>
            <div class="field">
              <label>Hero Cutout Prop</label>
              <select class="select" id="thumb-cutout-select">
                ${pkgCutOpts}
                ${vaultCutOpts}
              </select>
            </div>
            <div class="field" style="display:flex;align-items:center;gap:8px;">
              <input type="checkbox" id="thumb-use-evidence" checked />
              <label for="thumb-use-evidence" style="margin:0;cursor:pointer;">Include faint angled broadsheet evidence collage behind prop</label>
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:12px;">
              <button class="btn btn-primary" id="btn-regen-thumb">Regenerate Thumbnail</button>
              <label class="btn" style="margin:0;">
                Upload Custom JPG/PNG
                <input type="file" id="inp-thumb-upload" accept="image/*" class="hidden" />
              </label>
              ${d.video_id ? `<button class="btn btn-green" id="btn-push-thumb-yt">Push Thumbnail Live to YouTube</button>` : ''}
            </div>
          </div>
        </div>
      `;
    } else if (state.inspectorTab === 'metadata') {
      tabBody = `
        <div class="field">
          <label>YouTube Title (<span id="title-chars">${d.upload.title.length}</span>/100 chars)</label>
          <input class="input" id="edit-title" value="${esc(d.upload.title)}" />
        </div>
        <div class="field">
          <label>Description</label>
          <textarea class="textarea" id="edit-desc">${esc(d.upload.description)}</textarea>
        </div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;">
          <div class="field">
            <label>Tags (comma-separated)</label>
            <input class="input" id="edit-tags" value="${esc((d.upload.tags || []).join(', '))}" />
          </div>
          <div class="field">
            <label>Hashtags</label>
            <input class="input" id="edit-hashtags" value="${esc((d.upload.hashtags || []).join(' '))}" />
          </div>
        </div>
        <div class="field">
          <label>Auto-Posted Debate Pinned Comment</label>
          <input class="input" id="edit-pinned" value="${esc(d.upload.pinned_comment || '')}" />
        </div>
        <div style="display:flex;gap:10px;flex-wrap:wrap;">
          <button class="btn btn-primary" id="btn-save-meta">Save Metadata to upload.json</button>
          ${d.video_id ? `<button class="btn btn-green" id="btn-push-meta-yt">Save &amp; Push Live to YouTube</button>` : ''}
        </div>
      `;
    } else {
      const cutCards = (d.cutouts || []).map((c, idx) => {
        const imgUrl = `/media/${d.bucket}/${encodeURIComponent(d.slug)}/cutouts/${encodeURIComponent(c.file)}?t=${cb}`;
        return `
          <div class="cutout-card">
            <div class="cutout-stage lb-trigger" data-lb-src="${esc(imgUrl)}" data-lb-title="Beat ${(c.shot ?? idx) + 1}: ${esc(c.subject || c.file)}" data-lb-sub="${esc(c.provenance || c.file)}"><img src="${esc(imgUrl)}" loading="lazy" /></div>
            <div class="cutout-meta">
              <div class="cutout-name">Beat ${(c.shot ?? idx) + 1}: ${esc(c.subject || c.file)}</div>
              <div style="font-size:11px;color:var(--muted);">${esc(c.narrationPhrase ? 'Trigger: "' + c.narrationPhrase + '"' : '')}</div>
              <div class="inline-swap-row">
                <input class="input" data-swap-q="${idx}" placeholder="Swap object (e.g. Mars rover)" value="${esc(c.subject || '')}" />
              </div>
              <div style="display:flex;gap:6px;margin-top:6px;">
                <button class="btn btn-sm btn-primary" data-swap-fetch="${idx}" style="flex:1;">Fetch Fresh</button>
                <label class="btn btn-sm" style="margin:0;">
                  Upload
                  <input type="file" data-swap-file="${idx}" accept="image/*" class="hidden" />
                </label>
              </div>
            </div>
          </div>
        `;
      }).join('');

      tabBody = `
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;gap:8px;flex-wrap:wrap;">
          <div class="kpi-label">Per-Video Cutouts (${(d.cutouts || []).length}) — Swap any beat &amp; Re-Render</div>
          <button class="btn btn-sm btn-green" id="btn-rerender-qc">Re-Render Video with Current Cutouts</button>
        </div>
        <div class="cutout-grid" style="margin-bottom:18px;">${cutCards || '<div style="color:var(--muted);">No cutouts declared.</div>'}</div>
        <div style="margin-bottom:18px;">
          <div class="kpi-label" style="margin-bottom:6px;">Preview Contact Sheet (click to zoom)</div>
          ${d.contact_sheet_url ? `<img class="lb-trigger" data-lb-src="${esc(d.contact_sheet_url)}?t=${cb}" data-lb-title="Preview Contact Sheet" data-lb-sub="${esc(d.slug)}" src="${esc(d.contact_sheet_url)}?t=${cb}" style="width:100%;max-width:720px;border-radius:10px;border:1px solid var(--border);cursor:zoom-in;" />` : '<div style="color:var(--muted);">Not generated</div>'}
        </div>
        ${d.previews.length ? `<div class="kpi-label" style="margin-bottom:8px;">Rendered Shot Stills (${d.previews.length})</div><div class="qc-grid">${d.previews.map((u, pi) => `<img class="lb-trigger" data-lb-src="${esc(u)}?t=${cb}" data-lb-title="Shot Still #${pi + 1}" data-lb-sub="${esc(d.slug)}" src="${esc(u)}?t=${cb}" loading="lazy" style="cursor:zoom-in;" />`).join('')}</div>` : ''}
      `;
    }

    box.innerHTML = `
      <div class="player-stage">
        <div class="video-player-wrap ${isLong ? 'longform' : 'short'}">
          ${d.mp4_url
            ? `<video id="review-video-player" controls preload="metadata" poster="${esc(d.thumbnail_url || '')}?t=${cb}" src="${esc(d.mp4_url)}?t=${cb}"></video>`
            : `<div style="padding:40px;color:var(--muted);">No rendered final.mp4 found.</div>`}
        </div>
        <div>
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:10px;">
            <div style="display:flex;gap:6px;flex-wrap:wrap;">
              ${statusBadge(d.video_id ? (d.privacy === 'public' ? 'live_public' : d.privacy === 'unlisted' ? 'live_unlisted' : 'live_private') : (d.bucket === 'final' ? 'ready_to_publish' : 'draft_rendered'))}
              <span class="badge badge-lane">${esc(d.lane)}</span>
              <span class="badge badge-draft">${esc(isLong ? 'Long-Form 16:9' : 'Short 9:16')}</span>
              <span class="badge badge-draft">${esc(d.musicMood)}</span>
            </div>
            <div style="display:flex;gap:6px;">
              <button class="btn btn-sm" id="btn-prev-vid" title="Previous video (K)">&larr; Prev</button>
              <button class="btn btn-sm" id="btn-next-vid" title="Next video (J)">Next &rarr;</button>
            </div>
          </div>
          <h2 style="margin:0 0 8px;font-size:20px;line-height:1.3;">${esc(d.title)}</h2>
          <div style="font-size:12px;color:var(--muted);margin-bottom:12px;font-family:var(--mono);overflow-wrap:anywhere;">${esc(d.slug)}</div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px;">
            ${publishControls}
            ${d.youtube_url ? `<button class="btn btn-sm" id="btn-copy-yt">Copy Link</button>` : ''}
            <button class="btn btn-sm" id="btn-rerender-top">Re-Render MP4</button>
            <button class="btn btn-sm" id="btn-open-folder">Open Folder</button>
            <button class="btn btn-sm btn-danger" id="btn-delete-pkg">Delete</button>
          </div>
          <div style="font-size:12.5px;color:var(--muted);line-height:1.5;">
            <strong>Beats:</strong> ${d.beats.length} &nbsp;&middot;&nbsp;
            <strong>Cutouts:</strong> ${(d.cutouts || []).length}
            ${d.mp4_url ? ' &nbsp;&middot;&nbsp; <span>Click any beat timestamp below to jump video</span>' : ''}
          </div>
        </div>
      </div>

      <div class="subtabs">
        <button class="subtab-btn ${state.inspectorTab === 'beats' ? 'active' : ''}" data-sub="beats">Script &amp; Sources (${d.beats.length})</button>
        <button class="subtab-btn ${state.inspectorTab === 'thumbnail' ? 'active' : ''}" data-sub="thumbnail">Thumbnail Studio</button>
        <button class="subtab-btn ${state.inspectorTab === 'metadata' ? 'active' : ''}" data-sub="metadata">YouTube Metadata</button>
        <button class="subtab-btn ${state.inspectorTab === 'qc' ? 'active' : ''}" data-sub="qc">Cutouts &amp; Visual QC</button>
      </div>

      <div>${tabBody}</div>
    `;

    // Bind Lightbox triggers inside inspector
    box.querySelectorAll('.lb-trigger').forEach((el) => el.addEventListener('click', () => {
      openLightbox(el.dataset.lbSrc, el.dataset.lbTitle || 'Preview', el.dataset.lbSub || '');
    }));

    // Bind Beat-Synced Video Seek + Live Active Beat Highlight
    const videoEl = $('#review-video-player');
    if (videoEl) {
      box.querySelectorAll('[data-beat-card][data-seek]').forEach((card) => {
        card.addEventListener('click', (e) => {
          if (e.target.closest('a, textarea, button')) return;
          videoEl.currentTime = Number(card.dataset.seek) || 0;
          videoEl.play().catch(() => {});
        });
      });
      videoEl.addEventListener('timeupdate', () => {
        const t = videoEl.currentTime;
        box.querySelectorAll('[data-beat-card][data-seek]').forEach((card) => {
          const st = Number(card.dataset.seek);
          const en = Number(card.dataset.end);
          card.classList.toggle('beat-playing', t >= st && t < en);
        });
      });
    }

    // Bind live pacing counters during inline script edit
    box.querySelectorAll('[data-beat-edit]').forEach((ta) => {
      ta.addEventListener('input', () => {
        const idx = Number(ta.dataset.beatEdit);
        const badge = box.querySelector(`[data-pacing-badge="${idx}"]`);
        if (!badge) return;
        const pi = pacingInfo(ta.value, idx, isLong);
        badge.textContent = pi.label;
        badge.className = `pacing-meter ${pi.ok ? 'ok' : 'warn'}`;
      });
    });

    if ($('#btn-prev-vid')) $('#btn-prev-vid').addEventListener('click', () => stepSelectedVideo(-1));
    if ($('#btn-next-vid')) $('#btn-next-vid').addEventListener('click', () => stepSelectedVideo(1));
    if ($('#btn-copy-yt')) {
      $('#btn-copy-yt').addEventListener('click', async () => {
        try {
          await navigator.clipboard.writeText(d.youtube_url);
          toast('Copied YouTube link!');
        } catch (_) { toast('Could not copy link'); }
      });
    }

    // Bind subtabs
    box.querySelectorAll('.subtab-btn').forEach((b) => b.addEventListener('click', () => {
      state.inspectorTab = b.dataset.sub;
      renderInspector();
    }));

    // Top bar handlers
    const triggerRerender = async () => {
      try {
        const res = await api(`/api/videos/${d.bucket}/${encodeURIComponent(d.slug)}/rerender`, { method: 'POST', body: '{}' });
        state.selectedJobId = res.job.id;
        toast(`Re-rendering ${d.slug}...`);
        setPipelineExpanded(true);
        switchTab('studio');
        pollJobs();
      } catch (err) {
        toast(`Re-render error: ${err.message}`);
      }
    };
    $('#btn-rerender-top').addEventListener('click', triggerRerender);
    if ($('#btn-rerender-qc')) $('#btn-rerender-qc').addEventListener('click', triggerRerender);

    $('#btn-open-folder').addEventListener('click', async () => {
      try {
        await api(`/api/videos/${d.bucket}/${encodeURIComponent(d.slug)}/open-folder`, { method: 'POST', body: '{}' });
        toast('Opened package folder in Explorer');
      } catch (err) { toast(err.message); }
    });

    // Script editor handlers
    if ($('#btn-edit-script')) {
      $('#btn-edit-script').addEventListener('click', () => { state.editingScript = true; renderInspector(); });
    }
    if ($('#btn-cancel-script')) {
      $('#btn-cancel-script').addEventListener('click', () => { state.editingScript = false; renderInspector(); });
    }
    const saveScript = async (andRerender = false) => {
      const sents = Array.from(box.querySelectorAll('[data-beat-edit]')).map((el) => el.value.trim());
      try {
        const res = await api(`/api/videos/${d.bucket}/${encodeURIComponent(d.slug)}/script`, {
          method: 'POST',
          body: JSON.stringify({ sentences: sents }),
        });
        state.editingScript = false;
        toast(res.coherence_issues.length ? `Saved (${res.coherence_issues.length} warning(s))` : 'Script saved cleanly (0 coherence issues)');
        await selectVideo(d.bucket, d.slug);
        if (andRerender) await triggerRerender();
      } catch (err) {
        toast(`Script save failed: ${err.message}`);
      }
    };
    if ($('#btn-save-script')) $('#btn-save-script').addEventListener('click', () => saveScript(false));
    if ($('#btn-save-rerender')) $('#btn-save-rerender').addEventListener('click', () => saveScript(true));

    // Thumbnail studio handlers
    if ($('#btn-regen-thumb')) {
      $('#btn-regen-thumb').addEventListener('click', async () => {
        try {
          toast('Regenerating 2x supersampled thumbnail...');
          await api(`/api/videos/${d.bucket}/${encodeURIComponent(d.slug)}/thumbnail`, {
            method: 'POST',
            body: JSON.stringify({
              line1: $('#thumb-line1').value,
              line2: $('#thumb-line2').value,
              cutout_file: $('#thumb-cutout-select').value,
              use_evidence: $('#thumb-use-evidence').checked,
            }),
          });
          state.cacheBust = Date.now();
          toast('Thumbnail regenerated!');
          renderInspector();
          renderVideoList();
        } catch (err) {
          toast(`Thumbnail error: ${err.message}`);
        }
      });
    }
    if ($('#inp-thumb-upload')) {
      $('#inp-thumb-upload').addEventListener('change', async (e) => {
        const file = e.target.files && e.target.files[0];
        if (!file) return;
        try {
          const b64 = await fileToDataUrl(file);
          await api(`/api/videos/${d.bucket}/${encodeURIComponent(d.slug)}/thumbnail`, {
            method: 'POST',
            body: JSON.stringify({ image_b64: b64 }),
          });
          state.cacheBust = Date.now();
          toast('Custom thumbnail uploaded!');
          renderInspector();
          renderVideoList();
        } catch (err) { toast(`Upload error: ${err.message}`); }
      });
    }
    if ($('#btn-push-thumb-yt')) {
      $('#btn-push-thumb-yt').addEventListener('click', async () => {
        try {
          toast('Pushing thumbnail live to YouTube...');
          await api(`/api/videos/${d.bucket}/${encodeURIComponent(d.slug)}/push-youtube`, {
            method: 'POST',
            body: JSON.stringify({ metadata: false, thumbnail: true }),
          });
          toast('Live YouTube thumbnail updated!');
        } catch (err) { toast(`Push failed: ${err.message}`); }
      });
    }

    // Metadata handlers
    const titleInp = $('#edit-title');
    if (titleInp) {
      titleInp.addEventListener('input', () => { $('#title-chars').textContent = titleInp.value.length; });
    }
    const saveMetadata = async (andPushYt = false) => {
      try {
        await api(`/api/videos/${d.bucket}/${encodeURIComponent(d.slug)}/metadata`, {
          method: 'POST',
          body: JSON.stringify({
            title: $('#edit-title').value,
            description: $('#edit-desc').value,
            tags: $('#edit-tags').value,
            hashtags: $('#edit-hashtags').value,
            pinned_comment: $('#edit-pinned').value,
          }),
        });
        if (andPushYt) {
          toast('Pushing metadata live to YouTube...');
          await api(`/api/videos/${d.bucket}/${encodeURIComponent(d.slug)}/push-youtube`, {
            method: 'POST',
            body: JSON.stringify({ metadata: true, thumbnail: false }),
          });
          toast('Saved & pushed metadata LIVE to YouTube!');
        } else {
          toast('Metadata saved to upload.json');
        }
        await selectVideo(d.bucket, d.slug);
        await loadVideos();
      } catch (err) {
        toast(`Save failed: ${err.message}`);
      }
    };
    if ($('#btn-save-meta')) $('#btn-save-meta').addEventListener('click', () => saveMetadata(false));
    if ($('#btn-push-meta-yt')) $('#btn-push-meta-yt').addEventListener('click', () => saveMetadata(true));

    // Cutout swap handlers
    box.querySelectorAll('[data-swap-fetch]').forEach((b) => b.addEventListener('click', async () => {
      const idx = Number(b.dataset.swapFetch);
      const qInp = box.querySelector(`[data-swap-q="${idx}"]`);
      const q = (qInp ? qInp.value : '').trim();
      if (!q) return toast('Enter an object name to fetch.');
      b.disabled = true;
      b.textContent = 'Cutting...';
      try {
        await api(`/api/videos/${d.bucket}/${encodeURIComponent(d.slug)}/cutout`, {
          method: 'POST',
          body: JSON.stringify({ cutout_index: idx, query: q, subject: q }),
        });
        state.cacheBust = Date.now();
        toast(`Swapped cutout for Beat ${idx + 2}! Click Re-Render MP4 to bake it in.`);
        await selectVideo(d.bucket, d.slug);
      } catch (err) {
        toast(`Swap failed: ${err.message}`);
        b.disabled = false;
        b.textContent = 'Fetch Fresh';
      }
    }));

    box.querySelectorAll('[data-swap-file]').forEach((inp) => inp.addEventListener('change', async (e) => {
      const idx = Number(inp.dataset.swapFile);
      const file = e.target.files && e.target.files[0];
      if (!file) return;
      const qInp = box.querySelector(`[data-swap-q="${idx}"]`);
      const subj = (qInp ? qInp.value : file.name).trim();
      toast('Removing background with local rembg...');
      try {
        const b64 = await fileToDataUrl(file);
        await api(`/api/videos/${d.bucket}/${encodeURIComponent(d.slug)}/cutout`, {
          method: 'POST',
          body: JSON.stringify({ cutout_index: idx, subject: subj, image_b64: b64 }),
        });
        state.cacheBust = Date.now();
        toast('Custom cutout isolated! Click Re-Render MP4 to bake it in.');
        await selectVideo(d.bucket, d.slug);
      } catch (err) { toast(`Cutout upload failed: ${err.message}`); }
    }));

    // Publish / privacy / delete
    if ($('#btn-publish-public')) $('#btn-publish-public').addEventListener('click', () => triggerPublish(d.bucket, d.slug, 'public'));
    if ($('#btn-publish-private')) $('#btn-publish-private').addEventListener('click', () => triggerPublish(d.bucket, d.slug, 'private'));

    const setPriv = (p) => async () => {
      try {
        await api(`/api/videos/${d.bucket}/${encodeURIComponent(d.slug)}/privacy`, {
          method: 'POST',
          body: JSON.stringify({ privacy: p }),
        });
        toast(`YouTube video switched to ${p.toUpperCase()}`);
        await selectVideo(d.bucket, d.slug);
        await loadVideos();
        await loadOverview();
      } catch (err) { toast(`Privacy change failed: ${err.message}`); }
    };
    if ($('#btn-set-public')) $('#btn-set-public').addEventListener('click', setPriv('public'));
    if ($('#btn-set-unlisted')) $('#btn-set-unlisted').addEventListener('click', setPriv('unlisted'));
    if ($('#btn-set-private')) $('#btn-set-private').addEventListener('click', setPriv('private'));

    $('#btn-delete-pkg').addEventListener('click', async () => {
      if (!confirm(`Delete local folder ${d.bucket}/${d.slug}? (Does not delete YouTube videos)`)) return;
      try {
        await api(`/api/videos/${d.bucket}/${encodeURIComponent(d.slug)}`, { method: 'DELETE' });
        toast(`Deleted ${d.slug}`);
        state.selectedVideo = null;
        state.selectedDetail = null;
        await loadVideos();
        await loadOverview();
      } catch (err) { toast(`Delete failed: ${err.message}`); }
    });
  }

  async function triggerPublish(bucket, slug, privacy) {
    if (privacy === 'public' && !confirm(`Publish "${slug}" PUBLICLY on @The2moroBrief right now?`)) return;
    try {
      const res = await api(`/api/videos/${bucket}/${encodeURIComponent(slug)}/publish`, {
        method: 'POST',
        body: JSON.stringify({ privacy }),
      });
      state.selectedJobId = res.job.id;
      toast(`Uploading (${privacy.toUpperCase()})...`);
      setPipelineExpanded(true);
      switchTab('studio');
      await pollJobs();
    } catch (err) {
      toast(`Publish error: ${err.message}`);
    }
  }

  // Autopilot Schedule & Analytics
  const SLOT_MAP = {
    '2moroBrief_01_MorningShort': 'morning_short',
    '2moroBrief_02_MiddayLongform': 'midday_longform',
    '2moroBrief_03_AfternoonShort': 'afternoon_short',
    '2moroBrief_04_EveningShort': 'evening_short',
  };

  async function loadSchedule(force = false) {
    const grid = $('#schedule-card-grid');
    if (!grid) return;
    try {
      const data = await api(force ? '/api/schedule?refresh=1' : '/api/schedule');
      const tasks = data.tasks || [];
      const activeCount = tasks.filter((t) => t.state === 'Ready' || t.state === 'Running').length;
      $('#pill-sched-count').textContent = `${activeCount}/${tasks.length} on`;
      if ($('#an-active-slots')) $('#an-active-slots').textContent = `${activeCount} / ${tasks.length}`;

      grid.innerHTML = tasks.map((t) => {
        const isOn = t.state === 'Ready' || t.state === 'Running';
        const slot = SLOT_MAP[t.name] || 'morning_short';
        const cleanTitle = t.name.replace(/^2moroBrief_\d+_/, '').replace(/([A-Z])/g, ' $1').trim();
        const t24 = t.time_24 || '07:00';
        const [hh, mm] = t24.split(':').map(Number);
        const live12 = Number.isFinite(hh) ? `${hh % 12 || 12}:${String(mm || 0).padStart(2, '0')} ${hh < 12 ? 'AM' : 'PM'}` : t24;
        const cleanDesc = (t.description || t.name).replace(/\b\d{1,2}:\d{2}\s*(?:AM|PM)\b/gi, live12);
        return `
          <div class="sched-card ${isOn ? 'active-slot' : ''}">
            <div class="sched-card-top">
              <div>
                <div style="font-size:14px;font-weight:800;color:#fff;">${esc(cleanTitle)}</div>
                <div style="font-size:11.5px;color:var(--muted);margin-top:2px;">${esc(cleanDesc)}</div>
              </div>
              ${isOn ? '<span class="badge badge-public">' + esc(t.state) + '</span>' : '<span class="badge badge-draft">' + esc(t.state) + '</span>'}
            </div>
            <div class="sched-meta-row">
              <span>Next: <strong>${esc(t.next_run || '—')}</strong></span>
              <span>Last: ${esc(t.last_run || '—')}</span>
            </div>
            <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
              <div class="sched-time-editor">
                <label>Daily Time</label>
                <input type="time" class="time-input" value="${esc(t24)}" data-time-input="${esc(t.name)}" />
                <button class="btn btn-sm" data-save-time="${esc(t.name)}">Save</button>
              </div>
              <div style="display:flex;gap:6px;">
                <button class="btn btn-sm ${isOn ? 'btn-danger' : 'btn-green'}" data-toggle-task="${esc(t.name)}" data-enable="${!isOn}">${isOn ? 'Pause' : 'Enable'}</button>
                <button class="btn btn-sm btn-primary" data-run-slot="${esc(slot)}">⚡ Run Now</button>
              </div>
            </div>
          </div>
        `;
      }).join('') || '<div style="grid-column:1/-1;color:var(--muted);padding:18px;">No Windows scheduled tasks found.</div>';

      grid.querySelectorAll('[data-save-time]').forEach((b) => b.addEventListener('click', async () => {
        const name = b.dataset.saveTime;
        const inp = grid.querySelector(`[data-time-input="${name}"]`);
        const newTime = inp ? inp.value : '';
        if (!newTime) return toast('Pick a valid time first.');
        b.disabled = true;
        try {
          const res = await api('/api/schedule/time', {
            method: 'POST',
            body: JSON.stringify({ name, time: newTime }),
          });
          toast(`Updated schedule to ${res.time_12 || newTime} daily!`);
          await loadSchedule();
          await loadTodaySlots();
        } catch (err) {
          toast(`Schedule update failed: ${err.message}`);
        } finally {
          b.disabled = false;
        }
      }));

      grid.querySelectorAll('[data-toggle-task]').forEach((b) => b.addEventListener('click', async () => {
        await api('/api/schedule/toggle', {
          method: 'POST',
          body: JSON.stringify({ name: b.dataset.toggleTask, enable: b.dataset.enable === 'true' }),
        });
        toast(`Updated ${b.dataset.toggleTask}`);
        loadSchedule();
        loadTodaySlots();
      }));
      grid.querySelectorAll('[data-run-slot]').forEach((b) => b.addEventListener('click', async () => {
        try {
          const res = await api('/api/schedule/run', {
            method: 'POST',
            body: JSON.stringify({ slot: b.dataset.runSlot, privacy: 'public' }),
          });
          state.selectedJobId = res.job.id;
          toast(`Started scheduled slot: ${b.dataset.runSlot}`);
          setPipelineExpanded(true);
          switchTab('studio');
          pollJobs();
        } catch (err) { toast(`Run slot error: ${err.message}`); }
      }));
    } catch (err) {
      grid.innerHTML = `<div style="grid-column:1/-1;color:var(--red);">${esc(err.message)}</div>`;
    }
  }

  async function toggleAllSlots(enable) {
    try {
      await api('/api/schedule/toggle-all', { method: 'POST', body: JSON.stringify({ enable }) });
      toast(enable ? 'Resumed all daily Autopilot slots' : 'Paused all daily Autopilot slots');
      loadSchedule();
      loadTodaySlots();
    } catch (err) {
      toast(`Schedule error: ${err.message}`);
    }
  }
  if ($('#btn-resume-all-slots')) $('#btn-resume-all-slots').addEventListener('click', () => toggleAllSlots(true));
  if ($('#btn-pause-all-slots')) $('#btn-pause-all-slots').addEventListener('click', () => toggleAllSlots(false));

  async function loadAnalytics() {
    try {
      const data = await api('/api/analytics');
      const a = data.analytics || {};
      if (a.updated_at && $('#analytics-updated-label')) {
        $('#analytics-updated-label').textContent = `Synced ${a.updated_at.slice(0, 16).replace('T', ' ')}`;
      }
      const winners = a.top_winners || [];
      const maxViews = Math.max(1, ...winners.map((w) => Number(w.views || 0)));
      const winnersEl = $('#winners-list');
      if (winnersEl) {
        winnersEl.innerHTML = winners.map((w, i) => {
          const pct = Math.max(6, Math.round((Number(w.views || 0) / maxViews) * 100));
          const retColor = w.avg_view_pct >= 70 ? 'badge-public' : w.avg_view_pct >= 55 ? 'badge-lane' : 'badge-ready';
          return `
            <div class="leader-row">
              <div class="leader-top">
                <a class="leader-title" href="https://youtube.com/watch?v=${esc(w.video_id)}" target="_blank" rel="noopener">#${i + 1} ${esc(w.title)}</a>
                <div style="display:flex;gap:6px;align-items:center;flex-shrink:0;">
                  <span style="font-family:var(--mono);font-size:12px;font-weight:800;">${Number(w.views || 0).toLocaleString()}</span>
                  <span class="badge ${retColor}">${w.avg_view_pct}%</span>
                </div>
              </div>
              <div class="bar-track">
                <div class="bar-fill" style="width:${pct}%;background:linear-gradient(90deg,var(--accent),var(--accent-2));"></div>
              </div>
            </div>
          `;
        }).join('') || '<div class="empty-dashed">No analytics data yet. Click <strong>Refresh Analytics</strong> above.</div>';
      }

      const lanes = Object.entries(a.lane_summary || {}).sort((x, y) => (y[1].avg_retention_pct || 0) - (x[1].avg_retention_pct || 0));
      let totalViews = 0;
      let weightedRet = 0;
      let totalVids = 0;
      for (const [, s] of lanes) {
        const v = Number(s.videos || 0);
        totalVids += v;
        totalViews += Math.round(v * Number(s.avg_views || 0));
        weightedRet += v * Number(s.avg_retention_pct || 0);
      }
      if ($('#an-total-views')) $('#an-total-views').textContent = totalViews ? totalViews.toLocaleString() : '—';
      if ($('#an-avg-ret')) $('#an-avg-ret').textContent = totalVids ? `${(weightedRet / totalVids).toFixed(1)}%` : '—';
      if (lanes.length && $('#an-best-lane')) {
        $('#an-best-lane').textContent = lanes[0][0].toUpperCase();
        if ($('#an-best-lane-sub')) $('#an-best-lane-sub').textContent = `${lanes[0][1].avg_retention_pct}% avg retention (${lanes[0][1].avg_views} avg views)`;
      }

      const lanesEl = $('#lanes-bars-list');
      if (lanesEl) {
        lanesEl.innerHTML = lanes.map(([lane, s]) => {
          const ret = Math.min(100, Math.max(0, Number(s.avg_retention_pct || 0)));
          const barBg = ret >= 70 ? 'linear-gradient(90deg,#10b981,#34d399)' : ret >= 55 ? 'linear-gradient(90deg,#38ead4,#60a5fa)' : 'linear-gradient(90deg,#f59e0b,#fbbf24)';
          return `
            <div class="lane-bar-card">
              <div class="leader-top">
                <div style="display:flex;align-items:center;gap:8px;">
                  <span class="badge badge-lane">${esc(lane)}</span>
                  <span style="font-size:12px;color:var(--muted);">${s.videos} vids &middot; ${s.avg_views} avg views</span>
                </div>
                <strong style="font-family:var(--mono);font-size:13px;">${ret}%</strong>
              </div>
              <div class="bar-track"><div class="bar-fill" style="width:${ret}%;background:${barBg};"></div></div>
            </div>
          `;
        }).join('') || '<div class="empty-dashed">No lane metrics yet.</div>';
      }

      $('#prompt-guidance-list').innerHTML = (a.prompt_guidance || []).map((g, i) => `
        <div class="coaching-item">
          <span class="coaching-num">${i + 1}</span>
          <span>${esc(g)}</span>
        </div>
      `).join('') || '<div style="color:var(--muted);font-size:12px;">Refresh Analytics to generate AI coaching tips.</div>';
    } catch (_) {}
  }

  async function triggerAction(url, label, bodyObj = {}) {
    try {
      const res = await api(url, { method: 'POST', body: JSON.stringify(bodyObj) });
      state.selectedJobId = res.job.id;
      toast(label);
      setPipelineExpanded(true);
      switchTab('studio');
      pollJobs();
    } catch (err) {
      toast(`Error: ${err.message}`);
    }
  }
  if ($('#btn-yt-reauth')) {
    $('#btn-yt-reauth').addEventListener('click', () => triggerAction('/api/actions/youtube-reauth', 'Opening Google OAuth browser sign-in — complete sign-in in the browser tab!'));
  }
  $('#btn-refresh-analytics').addEventListener('click', () => triggerAction('/api/actions/refresh-analytics', 'Refreshing live YouTube Analytics...'));
  if ($('#btn-rescue-dry')) $('#btn-rescue-dry').addEventListener('click', () => triggerAction('/api/actions/rescue', 'Previewing 48h Rescue candidates (Dry Run)...', { dry_run: true }));
  $('#btn-run-rescue').addEventListener('click', () => triggerAction('/api/actions/rescue', 'Applying 48h Underperformer Rescue...', { dry_run: false }));
  $('#btn-run-hygiene').addEventListener('click', () => triggerAction('/api/actions/hygiene', 'Running 14-day disk hygiene...'));
  $('#btn-reload-schedule').addEventListener('click', () => loadSchedule(true));

  // Cutout Vault
  async function loadCutouts() {
    const data = await api('/api/cutouts');
    state.cutouts = data.cutouts || [];
    $('#pill-cutout-count').textContent = state.cutouts.length;
    renderCutouts();
  }
  function renderCutouts() {
    const q = ($('#inp-cutout-search').value || '').toLowerCase();
    const lane = $('#sel-cutout-lane').value;
    const filtered = state.cutouts.filter((c) => {
      if (lane !== 'all' && !(c.lanes || []).includes(lane)) return false;
      if (q && !(c.subject.toLowerCase().includes(q) || c.file.toLowerCase().includes(q) || (c.keywords || []).join(' ').toLowerCase().includes(q))) return false;
      return true;
    });
    const grid = $('#cutout-grid');
    grid.innerHTML = filtered.map((c) => `
      <div class="cutout-card">
        <div class="cutout-stage lb-trigger" data-lb-src="${esc(c.image_url)}" data-lb-title="${esc(c.subject)}" data-lb-sub="${esc((c.lanes || []).join(', ').toUpperCase())} · ${esc(c.file)}${c.provenance ? ' — ' + esc(c.provenance) : ''}">
          <img src="${esc(c.image_url)}" alt="${esc(c.subject)}" loading="lazy" />
        </div>
        <div class="cutout-meta">
          <div class="cutout-name">${esc(c.subject)}</div>
          <div style="display:flex;gap:4px;flex-wrap:wrap;margin-bottom:5px;">
            ${(c.lanes || []).map((l) => `<span class="badge badge-lane">${esc(l)}</span>`).join('')}
          </div>
          <div style="font-size:11px;color:var(--muted);font-family:var(--mono);">${esc(c.file)}</div>
        </div>
      </div>
    `).join('');
    grid.querySelectorAll('.lb-trigger').forEach((el) => el.addEventListener('click', () => {
      openLightbox(el.dataset.lbSrc, el.dataset.lbTitle, el.dataset.lbSub);
    }));
  }
  $('#inp-cutout-search').addEventListener('input', renderCutouts);
  $('#sel-cutout-lane').addEventListener('change', renderCutouts);

  async function uploadVaultImageFile(file) {
    if (!file) return;
    const subj = $('#inp-vault-subject').value.trim() || file.name.replace(/\.[^.]+$/, '');
    toast(`Isolating "${subj}" with local rembg...`);
    try {
      const b64 = await fileToDataUrl(file);
      await api('/api/cutouts/create', {
        method: 'POST',
        body: JSON.stringify({
          subject: subj,
          lanes: [$('#sel-vault-lane').value],
          keywords: $('#inp-vault-keywords').value,
          image_b64: b64,
        }),
      });
      $('#inp-vault-subject').value = '';
      $('#inp-vault-keywords').value = '';
      toast(`Added "${subj}" to Cutout Vault!`);
      await loadCutouts();
    } catch (err) { toast(`Upload failed: ${err.message}`); }
  }

  $('#btn-vault-fetch').addEventListener('click', async () => {
    const subj = $('#inp-vault-subject').value.trim();
    if (!subj) return toast('Enter an object name first.');
    const btn = $('#btn-vault-fetch');
    btn.disabled = true;
    btn.textContent = 'Fetching & Cutting...';
    try {
      await api('/api/cutouts/create', {
        method: 'POST',
        body: JSON.stringify({
          subject: subj,
          lanes: [$('#sel-vault-lane').value],
          keywords: $('#inp-vault-keywords').value,
        }),
      });
      $('#inp-vault-subject').value = '';
      $('#inp-vault-keywords').value = '';
      toast(`Added "${subj}" cutout to Vault!`);
      await loadCutouts();
    } catch (err) {
      toast(`Vault fetch failed: ${err.message}`);
    } finally {
      btn.disabled = false;
      btn.textContent = 'Auto-Fetch & Cut';
    }
  });

  $('#inp-vault-file').addEventListener('change', async (e) => {
    await uploadVaultImageFile(e.target.files && e.target.files[0]);
    e.target.value = '';
  });

  const dz = $('#vault-dropzone');
  if (dz) {
    ['dragenter', 'dragover'].forEach((ev) => dz.addEventListener(ev, (e) => {
      e.preventDefault();
      dz.classList.add('drag-over');
    }));
    ['dragleave', 'drop'].forEach((ev) => dz.addEventListener(ev, (e) => {
      e.preventDefault();
      dz.classList.remove('drag-over');
    }));
    dz.addEventListener('drop', async (e) => {
      const file = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
      if (file && file.type.startsWith('image/')) await uploadVaultImageFile(file);
    });
  }

  $('#btn-refresh-all').addEventListener('click', () => {
    state.cacheBust = Date.now();
    loadOverview(true);
    loadTodaySlots();
    loadVideos();
    pollJobs();
    toast('Refreshed hub data');
  });

  // Boot
  updateHeroClock();
  loadOverview();
  loadTodaySlots();
  loadVideos();
  loadSchedule();
  loadCutouts();
  pollJobs();
  scanRadar(false);
  setInterval(updateHeroClock, 1000);
  setInterval(pollJobs, 2500);
  setInterval(() => { loadOverview(); loadTodaySlots(); }, 20000);
})();
