(() => {
  const state = {
    tab: 'studio',
    videos: [],
    selectedVideo: null, // { bucket, slug }
    selectedDetail: null,
    inspectorTab: 'beats',
    editingScript: false,
    jobs: [],
    selectedJobId: null,
    cutouts: [],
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

  // Pill groups
  function bindPills(groupId, key) {
    const group = $(`#${groupId}`);
    if (!group) return;
    group.addEventListener('click', (e) => {
      const btn = e.target.closest('.choice-pill');
      if (!btn) return;
      state.form[key] = btn.dataset.val;
      group.querySelectorAll('.choice-pill').forEach((b) => b.classList.toggle('active', b === btn));
      if (key === 'lane') {
        $('#sel-radar-lane').value = state.form.lane;
      }
    });
  }
  bindPills('grp-format', 'format');
  bindPills('grp-lane', 'lane');
  bindPills('grp-freshness', 'freshness');
  bindPills('grp-mode', 'mode');

  $('#btn-clear-url').addEventListener('click', () => {
    $('#inp-source-url').value = '';
    $('#wrap-source-url').classList.add('hidden');
  });

  // Today's 4-Slot Broadcast Strip
  async function loadTodaySlots() {
    const strip = $('#today-slot-strip');
    if (!strip) return;
    try {
      const data = await api('/api/today-slots');
      strip.innerHTML = (data.slots || []).map((s) => {
        const pill = s.status === 'published'
          ? '<span class="badge badge-public">✓ Published</span>'
          : s.status === 'running'
            ? '<span class="badge badge-ready pulsing">● Running</span>'
            : s.status === 'disabled'
              ? '<span class="badge badge-draft">Paused</span>'
              : '<span class="badge badge-draft">Scheduled</span>';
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
            ${body}
            <div style="display:flex;justify-content:space-between;align-items:center;margin-top:2px;">
              <span class="badge badge-lane">${esc(s.lane)}</span>
              ${action}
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
  async function loadOverview() {
    try {
      const d = await api('/api/overview');
      $('#kpi-public').textContent = d.counts.live_public;
      $('#kpi-ready').textContent = d.counts.ready_to_publish;
      $('#kpi-total').textContent = d.counts.total;
      $('#kpi-jobs').textContent = d.active_jobs;
      $('#pill-active-jobs').textContent = `${d.active_jobs} jobs`;
      $('#pill-ready-count').textContent = d.counts.ready_to_publish;
      if (d.analytics_updated) {
        $('#kpi-analytics-age').textContent = `Analytics: ${d.analytics_updated.slice(0, 10)}`;
      }
    } catch (err) {
      console.error(err);
    }
  }

  // Launch One-Click Production
  async function launchProduce(override = {}) {
    const payload = {
      format: override.format || state.form.format,
      lane: override.lane || state.form.lane,
      freshness: override.freshness || state.form.freshness,
      mode: override.mode || state.form.mode,
      topic: override.topic !== undefined ? override.topic : $('#inp-topic').value.trim(),
      source_url: override.source_url !== undefined ? override.source_url : $('#inp-source-url').value.trim(),
    };
    try {
      const res = await api('/api/produce', { method: 'POST', body: JSON.stringify(payload) });
      state.selectedJobId = res.job.id;
      toast(`Started: ${res.job.label}`);
      switchTab('studio');
      await pollJobs();
    } catch (err) {
      toast(`Error: ${err.message}`);
    }
  }
  $('#btn-launch-produce').addEventListener('click', () => launchProduce());

  // Breaking News Radar
  async function scanRadar(forceRefresh = false) {
    const lane = $('#sel-radar-lane').value;
    const days = $('#sel-radar-days').value;
    const q = $('#inp-radar-query').value.trim();
    const list = $('#radar-list');
    list.innerHTML = `<div style="color:var(--muted);padding:24px;text-align:center;">Scanning live breaking feeds for <strong>${esc(q || lane.toUpperCase())}</strong>...</div>`;
    try {
      const params = new URLSearchParams({ lane, days, q, refresh: forceRefresh ? '1' : '0' });
      const data = await api(`/api/trending?${params.toString()}`);
      if (!data.items.length) {
        list.innerHTML = `<div style="color:var(--muted);padding:24px;text-align:center;">No breaking stories found in that window. Try <strong>Last 7d</strong> or another query.</div>`;
        return;
      }
      list.innerHTML = data.items.map((it, idx) => `
        <div class="radar-item">
          <div class="radar-meta">
            <span><strong>${esc(it.publisher || it.domain)}</strong> &middot; ${esc(it.date)}</span>
            ${it.already_used ? '<span class="badge badge-draft">Already Covered</span>' : '<span class="badge badge-public">Fresh</span>'}
          </div>
          <div class="radar-title"><a href="${esc(it.url)}" target="_blank" rel="noopener">${esc(it.title)}</a></div>
          <div class="radar-actions">
            <button class="btn btn-sm btn-primary" data-radar-short="${idx}">Create Short (Draft)</button>
            <button class="btn btn-sm" data-radar-long="${idx}">Create Long-Form</button>
            <button class="btn btn-sm" data-radar-load="${idx}">Load into Form</button>
          </div>
        </div>
      `).join('');

      list.querySelectorAll('[data-radar-short]').forEach((b) => b.addEventListener('click', () => {
        const it = data.items[Number(b.dataset.radarShort)];
        launchProduce({ format: 'short', lane, freshness: 'breaking_48h', mode: 'draft', topic: it.title, source_url: it.url });
      }));
      list.querySelectorAll('[data-radar-long]').forEach((b) => b.addEventListener('click', () => {
        const it = data.items[Number(b.dataset.radarLong)];
        launchProduce({ format: 'longform', lane, freshness: 'breaking_7d', mode: 'draft', topic: it.title, source_url: it.url });
      }));
      list.querySelectorAll('[data-radar-load]').forEach((b) => b.addEventListener('click', () => {
        const it = data.items[Number(b.dataset.radarLoad)];
        $('#inp-topic').value = it.title;
        $('#inp-source-url').value = it.url;
        $('#wrap-source-url').classList.remove('hidden');
        toast('Loaded breaking story into Creator form');
      }));
    } catch (err) {
      list.innerHTML = `<div style="color:var(--red);padding:16px;">Radar error: ${esc(err.message)}</div>`;
    }
  }
  $('#btn-scan-radar').addEventListener('click', () => scanRadar(true));
  $('#inp-radar-query').addEventListener('keydown', (e) => { if (e.key === 'Enter') scanRadar(true); });
  $('#sel-radar-lane').addEventListener('change', () => scanRadar(false));
  $('#sel-radar-days').addEventListener('change', () => scanRadar(false));

  // Jobs polling
  async function pollJobs() {
    try {
      const data = await api('/api/jobs');
      const prevRunning = state.jobs.some((j) => j.status === 'running');
      state.jobs = data.jobs || [];
      const runningJob = state.jobs.find((j) => j.status === 'running');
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

  function renderActiveJobConsole(job) {
    $('#active-job-stage').innerHTML = `<strong>${esc(job.label)}</strong> &mdash; ${esc(job.stage)} (${job.progress}%)`;
    $('#job-progress-bar').style.width = `${job.progress}%`;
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

  $('#btn-cancel-job').addEventListener('click', async () => {
    if (!state.selectedJobId) return;
    await api(`/api/jobs/${state.selectedJobId}/cancel`, { method: 'POST', body: '{}' });
    toast('Cancelling job...');
    pollJobs();
  });

  // Video Review Deck
  async function loadVideos() {
    try {
      const data = await api('/api/videos');
      state.videos = data.videos || [];
      renderVideoList();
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
    const filtered = state.videos.filter((v) => {
      if (q && !(v.title.toLowerCase().includes(q) || v.slug.toLowerCase().includes(q) || v.lane.toLowerCase().includes(q))) return false;
      if (filter === 'all') return true;
      if (filter === 'short' || filter === 'longform') return v.format === filter;
      if (filter === 'live_private') return v.status === 'live_private' || v.status === 'live_unlisted';
      return v.status === filter;
    });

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
        ? d.beats.map((b, idx) => `
            <div class="beat-card">
              <div class="beat-num">Beat ${b.index} &middot; ${esc(b.publisher || 'SOURCE')} ${b.date ? `(${esc(b.date)})` : ''}</div>
              ${state.editingScript
                ? `<textarea class="textarea" data-beat-edit="${idx}" style="min-height:66px;margin:8px 0;">${esc(b.sentence)}</textarea>`
                : `<div class="beat-spoken">"${esc(b.sentence)}"</div>`}
              <div class="beat-excerpt">
                <strong>Verified Excerpt:</strong> ${esc(b.excerpt || 'N/A')}
                ${b.url ? `<div style="margin-top:4px;"><a href="${esc(b.url)}" target="_blank" rel="noopener">${esc(b.url)}</a></div>` : ''}
              </div>
            </div>
          `).join('')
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
            <div class="kpi-label" style="margin-bottom:8px;">Live Thumbnail Preview</div>
            ${d.thumbnail_url ? `<a href="${esc(d.thumbnail_url)}?t=${cb}" target="_blank"><img id="thumb-live-img" src="${esc(d.thumbnail_url)}?t=${cb}" style="width:100%;border-radius:12px;border:1px solid var(--border);" /></a>` : '<div style="color:var(--muted);">No thumbnail yet</div>'}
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
            <div class="cutout-stage"><a href="${esc(imgUrl)}" target="_blank"><img src="${esc(imgUrl)}" loading="lazy" /></a></div>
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
          <div class="kpi-label" style="margin-bottom:6px;">Preview Contact Sheet</div>
          ${d.contact_sheet_url ? `<a href="${esc(d.contact_sheet_url)}?t=${cb}" target="_blank"><img src="${esc(d.contact_sheet_url)}?t=${cb}" style="width:100%;max-width:720px;border-radius:10px;border:1px solid var(--border);" /></a>` : '<div style="color:var(--muted);">Not generated</div>'}
        </div>
        ${d.previews.length ? `<div class="kpi-label" style="margin-bottom:8px;">Rendered Shot Stills (${d.previews.length})</div><div class="qc-grid">${d.previews.map((u) => `<a href="${esc(u)}?t=${cb}" target="_blank"><img src="${esc(u)}?t=${cb}" loading="lazy" /></a>`).join('')}</div>` : ''}
      `;
    }

    box.innerHTML = `
      <div class="player-stage">
        <div class="video-player-wrap ${isLong ? 'longform' : 'short'}">
          ${d.mp4_url
            ? `<video controls preload="metadata" poster="${esc(d.thumbnail_url || '')}?t=${cb}" src="${esc(d.mp4_url)}?t=${cb}"></video>`
            : `<div style="padding:40px;color:var(--muted);">No rendered final.mp4 found.</div>`}
        </div>
        <div>
          <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px;">
            ${statusBadge(d.video_id ? (d.privacy === 'public' ? 'live_public' : d.privacy === 'unlisted' ? 'live_unlisted' : 'live_private') : (d.bucket === 'final' ? 'ready_to_publish' : 'draft_rendered'))}
            <span class="badge badge-lane">${esc(d.lane)}</span>
            <span class="badge badge-draft">${esc(isLong ? 'Long-Form 16:9' : 'Short 9:16')}</span>
            <span class="badge badge-draft">${esc(d.musicMood)}</span>
          </div>
          <h2 style="margin:0 0 8px;font-size:20px;line-height:1.3;">${esc(d.title)}</h2>
          <div style="font-size:12px;color:var(--muted);margin-bottom:12px;font-family:var(--mono);overflow-wrap:anywhere;">${esc(d.slug)}</div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px;">
            ${publishControls}
            <button class="btn btn-sm" id="btn-rerender-top">Re-Render MP4</button>
            <button class="btn btn-sm" id="btn-open-folder">Open Folder</button>
            <button class="btn btn-sm btn-danger" id="btn-delete-pkg">Delete</button>
          </div>
          <div style="font-size:12.5px;color:var(--muted);line-height:1.5;">
            <strong>Beats:</strong> ${d.beats.length} &nbsp;&middot;&nbsp;
            <strong>Cutouts:</strong> ${(d.cutouts || []).length}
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

  async function loadSchedule() {
    const tb = $('#schedule-tbody');
    try {
      const data = await api('/api/schedule');
      const tasks = data.tasks || [];
      $('#pill-sched-count').textContent = `${tasks.filter((t) => t.state === 'Ready' || t.state === 'Running').length}/${tasks.length} on`;
      tb.innerHTML = tasks.map((t) => {
        const isOn = t.state === 'Ready' || t.state === 'Running';
        const slot = SLOT_MAP[t.name] || 'morning_short';
        return `
          <tr>
            <td><strong>${esc(t.name)}</strong><div style="font-size:11px;color:var(--muted);">${esc(t.description || '')}</div></td>
            <td>${isOn ? '<span class="badge badge-public">' + esc(t.state) + '</span>' : '<span class="badge badge-draft">' + esc(t.state) + '</span>'}</td>
            <td style="font-family:var(--mono);font-size:12px;">${esc(t.next_run || '—')}</td>
            <td style="font-family:var(--mono);font-size:12px;">${esc(t.last_run || '—')}</td>
            <td style="display:flex;gap:8px;">
              <button class="btn btn-sm ${isOn ? 'btn-danger' : 'btn-green'}" data-toggle-task="${esc(t.name)}" data-enable="${!isOn}">${isOn ? 'Disable' : 'Enable'}</button>
              <button class="btn btn-sm btn-primary" data-run-slot="${esc(slot)}">Run Now</button>
            </td>
          </tr>
        `;
      }).join('') || '<tr><td colspan="5" style="color:var(--muted);">No Windows scheduled tasks found.</td></tr>';

      tb.querySelectorAll('[data-toggle-task]').forEach((b) => b.addEventListener('click', async () => {
        await api('/api/schedule/toggle', {
          method: 'POST',
          body: JSON.stringify({ name: b.dataset.toggleTask, enable: b.dataset.enable === 'true' }),
        });
        toast(`Updated ${b.dataset.toggleTask}`);
        loadSchedule();
        loadTodaySlots();
      }));
      tb.querySelectorAll('[data-run-slot]').forEach((b) => b.addEventListener('click', async () => {
        const res = await api('/api/schedule/run', {
          method: 'POST',
          body: JSON.stringify({ slot: b.dataset.runSlot, privacy: 'public' }),
        });
        state.selectedJobId = res.job.id;
        toast(`Started scheduled slot: ${b.dataset.runSlot}`);
        switchTab('studio');
        pollJobs();
      }));
    } catch (err) {
      tb.innerHTML = `<tr><td colspan="5" style="color:var(--red);">${esc(err.message)}</td></tr>`;
    }
  }

  async function loadAnalytics() {
    try {
      const data = await api('/api/analytics');
      const a = data.analytics || {};
      if (a.updated_at) $('#analytics-updated-label').textContent = `Last synced: ${a.updated_at}`;
      $('#winners-tbody').innerHTML = (a.top_winners || []).map((w) => `
        <tr>
          <td><a href="https://youtube.com/watch?v=${esc(w.video_id)}" target="_blank" rel="noopener">${esc(w.title)}</a></td>
          <td><strong>${w.views}</strong></td>
          <td><span class="badge ${w.avg_view_pct >= 70 ? 'badge-public' : 'badge-ready'}">${w.avg_view_pct}%</span></td>
        </tr>
      `).join('') || '<tr><td colspan="3" style="color:var(--muted);">No analytics data yet. Click Refresh YouTube Analytics.</td></tr>';

      const lanes = Object.entries(a.lane_summary || {});
      $('#lanes-tbody').innerHTML = lanes.map(([lane, s]) => `
        <tr>
          <td><span class="badge badge-lane">${esc(lane)}</span></td>
          <td>${s.videos}</td>
          <td>${s.avg_views}</td>
          <td><strong>${s.avg_retention_pct}%</strong></td>
        </tr>
      `).join('') || '<tr><td colspan="4" style="color:var(--muted);">No lane metrics yet.</td></tr>';

      $('#prompt-guidance-list').innerHTML = (a.prompt_guidance || []).map((g) => `<div style="margin-bottom:6px;">• ${esc(g)}</div>`).join('');
    } catch (_) {}
  }

  async function triggerAction(url, label) {
    try {
      const res = await api(url, { method: 'POST', body: '{}' });
      state.selectedJobId = res.job.id;
      toast(label);
      switchTab('studio');
      pollJobs();
    } catch (err) {
      toast(`Error: ${err.message}`);
    }
  }
  $('#btn-refresh-analytics').addEventListener('click', () => triggerAction('/api/actions/refresh-analytics', 'Refreshing live YouTube Analytics...'));
  $('#btn-run-rescue').addEventListener('click', () => triggerAction('/api/actions/rescue', 'Running 48h Underperformer Rescue...'));
  $('#btn-run-hygiene').addEventListener('click', () => triggerAction('/api/actions/hygiene', 'Running 14-day disk hygiene...'));
  $('#btn-reload-schedule').addEventListener('click', loadSchedule);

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
    $('#cutout-grid').innerHTML = filtered.map((c) => `
      <div class="cutout-card">
        <div class="cutout-stage"><img src="${esc(c.image_url)}" alt="${esc(c.subject)}" loading="lazy" /></div>
        <div class="cutout-meta">
          <div class="cutout-name">${esc(c.subject)}</div>
          <div style="display:flex;gap:4px;flex-wrap:wrap;margin-bottom:5px;">
            ${(c.lanes || []).map((l) => `<span class="badge badge-lane">${esc(l)}</span>`).join('')}
          </div>
          <div style="font-size:11px;color:var(--muted);font-family:var(--mono);">${esc(c.file)}</div>
        </div>
      </div>
    `).join('');
  }
  $('#inp-cutout-search').addEventListener('input', renderCutouts);
  $('#sel-cutout-lane').addEventListener('change', renderCutouts);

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
    const file = e.target.files && e.target.files[0];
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
  });

  $('#btn-refresh-all').addEventListener('click', () => {
    state.cacheBust = Date.now();
    loadOverview();
    loadTodaySlots();
    loadVideos();
    pollJobs();
    toast('Refreshed hub data');
  });

  // Boot
  loadOverview();
  loadTodaySlots();
  loadVideos();
  loadSchedule();
  loadCutouts();
  pollJobs();
  scanRadar(false);
  setInterval(pollJobs, 2500);
  setInterval(() => { loadOverview(); loadTodaySlots(); }, 20000);
})();
