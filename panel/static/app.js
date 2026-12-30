/* Atelier Persona — Application SPA vanilla ES module (100% français, sans build, sans CDN) */

const state = {
  manifest: null,
  status: null,
  loras: [],
  library: null,
  docs: [],
  activeDoc: null,
  galleryItems: [],
  galleryFilter: 'all',
  selectedGallery: new Set(),
  libraryTab: 'poses',
  libraryCategory: 'all',
  libraryQuery: '',
  pendingPrompt: null,
  activeJobIds: [],
  pollTimer: null,
  lastOutputs: [],
  lastTexts: [],
  lastSavedDataset: null,
  trainingPollTimer: null,
  compat: { platform: 'nvidia', vram: 16, ram: 32, unified: 24 },
};

const mainEl = document.getElementById('main-content');
const topbarTitleEl = document.getElementById('topbar-title');
const sidebarStatusEl = document.getElementById('sidebar-status');
const sidebarStatusTextEl = document.getElementById('sidebar-status-text');
const jobStripEl = document.getElementById('job-strip');
const jobStripLabelEl = document.getElementById('job-strip-label');
const jobStripDetailEl = document.getElementById('job-strip-detail');
const jobStripPercentEl = document.getElementById('job-strip-percent');
const jobProgressEl = document.getElementById('job-progress');
const jobProgressFillEl = document.getElementById('job-progress-fill');
const btnInterrupt = document.getElementById('btn-interrupt');
const btnRefreshStatus = document.getElementById('btn-refresh-status');
const toastRegion = document.getElementById('toast-region');
const formAnnouncer = document.getElementById('form-announcer');

const lightbox = document.getElementById('media-lightbox');
const lightboxTitle = document.getElementById('lightbox-title');
const lightboxBody = document.getElementById('lightbox-body');
const lightboxFoot = document.getElementById('lightbox-foot');
document.getElementById('lightbox-close').addEventListener('click', () => lightbox.close());
lightbox.addEventListener('click', (e) => {
  if (e.target === lightbox) lightbox.close();
});

/* Tiroir mobile natif (scroll-snap + IntersectionObserver) */
const drawer = document.getElementById('mobile-drawer');
const drawerOpenBtn = document.getElementById('drawer-open');
const drawerCloseBtn = document.getElementById('drawer-close');
const drawerScroller = drawer.querySelector('.drawer-scroller');
const drawerSheet = drawer.querySelector('.drawer-sheet');

async function openDrawer() {
  drawer.showModal();
  if (!CSS.supports('scroll-initial-target', 'nearest')) {
    drawerScroller.scrollTo({ left: drawerScroller.offsetWidth, behavior: 'instant' });
    await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  }
  drawerScroller.scrollTo({ left: 0, behavior: 'auto' });
}

function closeDrawer() {
  if (!drawer.open) return;
  drawerScroller.scrollTo({ left: drawerScroller.offsetWidth, behavior: 'auto' });
}

drawerOpenBtn.addEventListener('click', openDrawer);
drawerCloseBtn.addEventListener('click', closeDrawer);
drawer.addEventListener('click', (e) => {
  if (!drawerSheet.contains(e.target)) closeDrawer();
});
drawer.addEventListener('cancel', (e) => {
  if (e.cancelable) {
    e.preventDefault();
    closeDrawer();
  }
});

if (!CSS.supports('animation-timeline: scroll()')) {
  drawerScroller.addEventListener('scroll', () => {
    const ratio = Math.max(0, Math.min(1, 1 - drawerScroller.scrollLeft / Math.max(drawerSheet.offsetWidth, 1)));
    drawer.style.setProperty('--drawer-backdrop', String(ratio));
  });
}

const visibleThreshold = 1 / Math.max(window.innerWidth, 1);
const drawerObserver = new IntersectionObserver(
  (entries) => {
    const entry = entries.at(-1);
    if (!entry) return;
    if (entry.intersectionRatio < visibleThreshold && drawer.open) {
      drawer.close();
      drawerOpenBtn.setAttribute('aria-expanded', 'false');
    } else if (entry.intersectionRatio === 1) {
      drawerOpenBtn.setAttribute('aria-expanded', 'true');
    }
  },
  { root: drawer, threshold: [visibleThreshold, 1] },
);
drawerObserver.observe(drawerSheet);

/* Utilitaires DOM & API */
function esc(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

function mediaUrl(item) {
  const qs = new URLSearchParams({
    filename: item.filename,
    subfolder: item.subfolder || '',
    type: item.type || 'output',
  });
  return `/api/view?${qs.toString()}`;
}

function showToast(message, kind = 'info') {
  const el = document.createElement('div');
  el.className = `toast ${kind === 'err' ? 'is-err' : kind === 'ok' ? 'is-ok' : ''}`;
  el.textContent = message;
  toastRegion.append(el);
  setTimeout(() => el.remove(), 4200);
}

async function apiJson(url, options = {}) {
  const res = await fetch(url, options);
  if (!res.ok) {
    let detail = `Erreur HTTP ${res.status}`;
    const txt = await res.text().catch(() => '');
    if (txt) {
      try {
        const data = JSON.parse(txt);
        detail = data?.detail
          ? (typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail))
          : txt;
      } catch {
        detail = txt;
      }
    }
    throw new Error(detail);
  }
  return res.json();
}

async function copyText(text, label = 'Copié dans le presse-papiers.') {
  try {
    await navigator.clipboard.writeText(text);
    showToast(label, 'ok');
  } catch {
    const area = document.createElement('textarea');
    area.value = text;
    document.body.append(area);
    area.select();
    document.execCommand('copy');
    area.remove();
    showToast(label, 'ok');
  }
}

/* Synchronisation ARIA pour la validation :user-invalid */
const flaggedFields = new WeakSet();
function linkFieldError(el, shown) {
  const errorId = el.dataset.error;
  if (!errorId) return;
  const ids = (el.getAttribute('aria-describedby') || '').split(/\s+/).filter((id) => id && id !== errorId);
  if (shown) ids.push(errorId);
  if (ids.length) el.setAttribute('aria-describedby', ids.join(' '));
  else el.removeAttribute('aria-describedby');
}

function syncFieldAria(el, announce = false) {
  if (!el?.matches?.('input, select, textarea')) return;
  let invalid = false;
  try {
    invalid = el.matches(':user-invalid');
  } catch {
    invalid = el.classList.contains('user-invalid-fallback');
  }
  if (invalid) {
    el.setAttribute('aria-invalid', 'true');
    linkFieldError(el, true);
    flaggedFields.add(el);
    if (announce && el.dataset.error) {
      const errNode = document.getElementById(el.dataset.error);
      if (errNode) formAnnouncer.textContent = errNode.textContent;
    }
  } else if (flaggedFields.has(el) || el.getAttribute('aria-invalid') !== 'true') {
    el.setAttribute('aria-invalid', 'false');
    linkFieldError(el, false);
    flaggedFields.delete(el);
  }
}

document.addEventListener('blur', (e) => syncFieldAria(e.target, true), true);
document.addEventListener('input', (e) => {
  if (e.target.hasAttribute?.('aria-invalid')) syncFieldAria(e.target);
});

/* Lightbox */
function openLightbox(item) {
  lightboxTitle.textContent = item.filename;
  lightboxBody.innerHTML = '';
  const src = mediaUrl(item);
  if (item.media_type === 'video') {
    const vid = document.createElement('video');
    vid.src = src;
    vid.controls = true;
    vid.autoplay = true;
    lightboxBody.append(vid);
  } else {
    const img = document.createElement('img');
    img.src = src;
    img.alt = item.filename;
    lightboxBody.append(img);
  }
  lightboxFoot.innerHTML = `<span class="badge badge-neutral">${esc(item.module || 'média')}</span>
    <a class="btn btn-secondary btn-sm" href="${esc(src)}" download="${esc(item.filename)}">Télécharger</a>`;
  lightbox.showModal();
}

/* Chargement des données initiales */
async function refreshStatus() {
  try {
    state.status = await apiJson('/api/status');
    state.loras = (await apiJson('/api/loras')).loras || [];
  } catch (err) {
    state.status = { reachable: false, error: err.message, modules: [], missing_models_count: 0 };
  }
  updateSidebarStatus();
}

function updateSidebarStatus() {
  const ok = Boolean(state.status?.reachable);
  sidebarStatusEl.classList.toggle('is-ok', ok);
  sidebarStatusEl.classList.toggle('is-err', !ok);
  sidebarStatusTextEl.textContent = ok
    ? `ComfyUI connecté (${state.status.missing_models_count} manquant${state.status.missing_models_count > 1 ? 's' : ''})`
    : 'ComfyUI hors ligne';
}

function currentRoute() {
  const hash = (location.hash || '#/').replace(/^#/, '');
  return hash.startsWith('/') ? hash : `/${hash}`;
}

function renderNavInto(container, closeOnClick = false) {
  const route = currentRoute();
  const modules = state.manifest?.modules || [];
  const groups = [
    {
      label: 'Général',
      items: [{ href: '#/', label: 'Accueil' }],
    },
    {
      label: 'Création',
      items: modules.map((m) => ({
        href: `#/module/${m.id}`,
        label: m.short_label || m.label,
        badge: m.badge || '',
      })),
    },
    {
      label: 'Atelier',
      items: [
        { href: '#/training', label: 'Entraînement LoRA' },
        { href: '#/gallery', label: 'Galerie' },
        { href: '#/library', label: 'Bibliothèque' },
        { href: '#/docs', label: 'Tutoriels' },
      ],
    },
  ];

  container.innerHTML = groups
    .map(
      (g) => `
      <div>
        <div class="nav-group-label">${esc(g.label)}</div>
        <ul class="nav-list">
          ${g.items
            .map((item) => {
              const target = item.href.replace(/^#/, '');
              const active = target === '/' ? route === '/' : route.startsWith(target);
              return `<li>
                <a class="nav-link" href="${esc(item.href)}" ${active ? 'aria-current="page"' : ''}>
                  <span>${esc(item.label)}</span>
                  ${item.badge ? `<span class="nav-badge">${esc(item.badge)}</span>` : ''}
                </a>
              </li>`;
            })
            .join('')}
        </ul>
      </div>`,
    )
    .join('');

  if (closeOnClick) {
    container.querySelectorAll('a').forEach((a) => a.addEventListener('click', closeDrawer));
  }
}

function renderAllNavs() {
  renderNavInto(document.getElementById('desktop-nav'), false);
  renderNavInto(document.getElementById('mobile-nav'), true);
}

/* Suivi de file d'attente / progression temps réel */
function setJobProgress(pct) {
  const clamped = Math.max(0, Math.min(100, Math.round(Number(pct) || 0)));
  if (jobProgressEl) jobProgressEl.setAttribute('aria-valuenow', String(clamped));
  if (jobProgressFillEl) jobProgressFillEl.style.width = `${clamped}%`;
  if (jobStripPercentEl) jobStripPercentEl.textContent = `${clamped} %`;
}

function formatElapsed(sec) {
  const s = Math.max(0, Math.floor(Number(sec) || 0));
  if (s < 60) return `${s} s`;
  const m = Math.floor(s / 60);
  const rem = s % 60;
  return `${m} min ${String(rem).padStart(2, '0')} s`;
}

function startJobPolling(promptIds, moduleLabel) {
  if (state.pollTimer) clearInterval(state.pollTimer);
  state.activeJobIds = [...promptIds];
  const startedAtMs = Date.now();
  let inFlight = false;

  jobStripEl.hidden = false;
  btnInterrupt.hidden = false;
  jobStripLabelEl.textContent = promptIds.length > 1 ? `${moduleLabel} — 0 / ${promptIds.length}` : moduleLabel;
  jobStripDetailEl.textContent = 'Envoi vers ComfyUI…';
  setJobProgress(0);

  const tick = async () => {
    if (inFlight) return;
    inFlight = true;
    try {
      let doneCount = 0;
      let errorCount = 0;
      let runningCount = 0;
      let progressSum = 0;
      let activeProgress = null;
      const collected = [];
      const collectedTexts = [];

      for (const pid of state.activeJobIds) {
        try {
          const res = await apiJson(`/api/jobs/${encodeURIComponent(pid)}`);
          const prog = res.progress || null;
          if (res.status === 'done') {
            doneCount += 1;
            progressSum += 1;
            collected.push(...(res.outputs || []));
            collectedTexts.push(...(res.texts || []));
          } else if (res.status === 'error') {
            errorCount += 1;
            progressSum += 1;
          } else if (res.status === 'running') {
            runningCount += 1;
            const jobPct = prog && typeof prog.percent === 'number' ? prog.percent : 5;
            progressSum += Math.max(0, Math.min(99, jobPct)) / 100;
            if (!activeProgress) {
              activeProgress = {
                percent: jobPct,
                step: prog?.step || 0,
                max_steps: prog?.max_steps || 0,
                node_label: prog?.node_label || 'Démarrage GPU',
                elapsed_sec: prog?.elapsed_sec || 0,
              };
            }
          }
        } catch {
          // Ignorer un échec temporaire de sondage
        }
      }

      const total = state.activeJobIds.length || 1;
      const finished = doneCount + errorCount >= total;
      const pct = finished ? 100 : Math.min(99, Math.max(0, Math.round((progressSum / total) * 100)));
      const localElapsed = Math.floor((Date.now() - startedAtMs) / 1000);
      const elapsedSec = activeProgress && activeProgress.elapsed_sec > 0 ? activeProgress.elapsed_sec : localElapsed;

      setJobProgress(pct);
      jobStripLabelEl.textContent =
        total > 1 ? `${moduleLabel} — ${doneCount} / ${total}` : moduleLabel;

      if (finished) {
        jobStripDetailEl.textContent =
          errorCount > 0
            ? `${errorCount} erreur(s) signalée(s) • ${formatElapsed(elapsedSec)}`
            : `Terminé en ${formatElapsed(elapsedSec)}`;
      } else if (errorCount > 0 && runningCount === 0) {
        jobStripDetailEl.textContent = `${errorCount} erreur(s) signalée(s)`;
      } else if (activeProgress) {
        const parts = [];
        if (total > 1) {
          parts.push(`En cours : ${activeProgress.node_label}`);
        } else {
          parts.push(activeProgress.node_label);
        }
        if (activeProgress.max_steps > 0) {
          parts.push(`Étape ${activeProgress.step} / ${activeProgress.max_steps}`);
        }
        if (total > 1) {
          parts[parts.length - 1] += ` (${Math.round(activeProgress.percent)} %)`;
        }
        parts.push(formatElapsed(elapsedSec));
        jobStripDetailEl.textContent = parts.join(' • ');
      } else if (runningCount > 0) {
        jobStripDetailEl.textContent = `Calcul GPU en cours… • ${formatElapsed(elapsedSec)}`;
      } else {
        jobStripDetailEl.textContent = `En file d’attente… • ${formatElapsed(elapsedSec)}`;
      }

      if (finished) {
        clearInterval(state.pollTimer);
        state.pollTimer = null;
        btnInterrupt.hidden = true;
        state.lastOutputs = collected;
        state.lastTexts = collectedTexts;
        setJobProgress(100);
        if (errorCount > 0) {
          showToast(`${errorCount} tâche(s) en erreur.`, 'err');
        } else if (collectedTexts.length && !collected.length) {
          showToast(`${collectedTexts.length} prompt(s) généré(s) !`, 'ok');
        } else {
          showToast(`${doneCount} média(s) généré(s) ! Consultez la Galerie.`, 'ok');
        }
        const previewBox = document.getElementById('module-live-results');
        if (previewBox) renderInlineOutputs(previewBox, collected, collectedTexts);
      }
    } finally {
      inFlight = false;
    }
  };

  tick();
  state.pollTimer = setInterval(tick, 500);
}

function renderInlineOutputs(container, outputs, texts = []) {
  if (!outputs.length && !texts.length) {
    container.innerHTML = `<p class="hint">Aucun résultat retourné pour ce lot.</p>`;
    return;
  }
  const textsHtml = texts
    .map(
      (txt, idx) => `<div class="text-result-card">
        <p class="text-result-body">${esc(txt)}</p>
        <div class="text-result-actions">
          <button type="button" class="btn btn-secondary btn-sm" data-copy-text="${idx}">Copier le prompt</button>
          <button type="button" class="btn btn-primary btn-sm" data-send-image="${idx}">Utiliser dans Images (Krea 2)</button>
          <button type="button" class="btn btn-ghost btn-sm" data-send-carousel="${idx}">Utiliser dans Carrousel</button>
        </div>
      </div>`,
    )
    .join('');

  const mediaHtml = outputs.length
    ? `<div class="result-grid">${outputs
        .map((o, idx) =>
          o.media_type === 'video'
            ? `<video class="result-thumb" src="${esc(mediaUrl(o))}" muted controls data-idx="${idx}"></video>`
            : `<img class="result-thumb" src="${esc(mediaUrl(o))}" alt="${esc(o.filename)}" data-idx="${idx}">`,
        )
        .join('')}</div>`
    : '';

  container.innerHTML = `${textsHtml}${mediaHtml}`;
  container.querySelectorAll('[data-idx]').forEach((el) => {
    el.addEventListener('click', () => openLightbox(outputs[Number(el.dataset.idx)]));
  });
  container.querySelectorAll('[data-copy-text]').forEach((btn) => {
    btn.addEventListener('click', () => copyText(texts[Number(btn.dataset.copyText)], 'Prompt copié.'));
  });
  container.querySelectorAll('[data-send-image]').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.pendingPrompt = { module: 'image', field: 'prompt', value: texts[Number(btn.dataset.sendImage)] };
      location.hash = '#/module/image';
      showToast('Prompt envoyé vers Krea 2 Turbo.', 'ok');
    });
  });
  container.querySelectorAll('[data-send-carousel]').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.pendingPrompt = { module: 'carousel', field: 'scene', value: texts[Number(btn.dataset.sendCarousel)] };
      location.hash = '#/module/carousel';
      showToast('Scène envoyée vers Carrousel.', 'ok');
    });
  });
}

btnInterrupt.addEventListener('click', async () => {
  try {
    await apiJson('/api/interrupt', { method: 'POST' });
    showToast('Signal d’arrêt envoyé à ComfyUI.', 'info');
  } catch (err) {
    showToast(err.message, 'err');
  }
});

btnRefreshStatus.addEventListener('click', async () => {
  await refreshStatus();
  showToast('Statut actualisé.', 'ok');
  renderRoute();
});

function computeCompatVerdicts() {
  const c = state.compat;
  const isMac = c.platform === 'mac';
  const mem = isMac ? Number(c.unified) : Number(c.vram);
  const ram = Number(c.ram);

  const verdict = (minOk, minTight, macCloudOnly = false) => {
    if (isMac && macCloudOnly) return { cls: 'badge-warn', label: 'RunPod recommandé', note: 'Très lent ou non supporté sur Apple Silicon.' };
    if (mem >= minOk) return { cls: 'badge-ok', label: 'Local fluide', note: isMac ? 'Exécution correcte via mémoire unifiée.' : 'Exécution rapide en VRAM dédiée.' };
    if (mem >= minTight && (isMac || ram >= 32)) return { cls: 'badge-warn', label: 'Local possible', note: 'Déchargement RAM requis (plus lent).' };
    return { cls: 'badge-err', label: 'RunPod recommandé', note: `Prévoir ≥ ${minTight} Go VRAM ou un pod Cloud.` };
  };

  return [
    { name: 'Images & Carrousel (Krea 2 Turbo)', ...verdict(16, 12, false) },
    { name: 'img2prompt (Qwen3-VL-4B)', ...verdict(8, 6, false) },
    { name: 'Édition & Dataset (Qwen-Edit 2511)', ...verdict(24, 16, false) },
    { name: 'Vidéo & Motion (Wan 2.2 14B)', ...verdict(24, 16, true) },
    { name: 'Entraînement LoRA (Krea 2)', ...verdict(24, 16, true) },
  ];
}

/* Page Accueil */
function renderHome() {
  topbarTitleEl.textContent = 'Accueil';
  const status = state.status || { reachable: false, modules: [], missing_models_count: 0 };
  const stats = status.system_stats;
  const device = stats?.devices?.[0];
  const vramGb = device?.vram_total ? Math.round(device.vram_total / 1024 ** 3) : null;
  if (vramGb && !state.compat._userEdited) {
    state.compat.vram = vramGb;
  }
  const downloadCmd = `./scripts/download_models.sh --profile all --comfy-dir ./ComfyUI`;

  const moduleCards = (state.manifest?.modules || [])
    .map((mod) => {
      const mStatus = (status.modules || []).find((x) => x.id === mod.id);
      const ready = Boolean(mStatus?.ready);
      const badgeCls = !status.reachable ? 'badge-neutral' : ready ? 'badge-ok' : 'badge-warn';
      const badgeTxt = !status.reachable ? 'Hors ligne' : ready ? 'Prêt' : 'Modèles manquants';
      const modelsHtml = (mStatus?.models || [])
        .map(
          (m) => `<li>
            <span title="${esc(m.file)}">${esc(m.file)}</span>
            <span class="${m.present ? 'badge badge-ok' : 'badge badge-err'}">${m.present ? 'OK' : 'Absent'}</span>
          </li>`,
        )
        .join('');
      return `<article class="module-card">
        <div class="module-card-head">
          <h2>${esc(mod.label)}</h2>
          <span class="badge ${badgeCls}">${esc(badgeTxt)}</span>
        </div>
        <p>${esc(mod.description)}</p>
        <ul class="model-list">${modelsHtml}</ul>
        <div>
          <a class="btn btn-primary btn-sm" href="#/module/${esc(mod.id)}">Ouvrir le module</a>
        </div>
      </article>`;
    })
    .join('');

  const compatItemsHtml = computeCompatVerdicts()
    .map(
      (item) => `<div class="compat-item">
        <div class="compat-item-head">
          <span>${esc(item.name)}</span>
          <span class="badge ${item.cls}">${esc(item.label)}</span>
        </div>
        <span class="compat-item-note">${esc(item.note)}</span>
      </div>`,
    )
    .join('');

  mainEl.innerHTML = `
    <div class="page-head">
      <h1>Atelier Persona <span class="badge badge-ok">v2 Krea 2</span></h1>
      <p>Votre studio open source nouvelle génération : <strong>Krea 2 Turbo</strong> (8 étapes, 1K–2K), <strong>Qwen-Image-Edit 2511</strong> (multi-référence, 4 étapes), <strong>Wan 2.2 14B MoE</strong> (vidéo &amp; motion en 4 étapes) et <strong>img2prompt</strong> natif.</p>
    </div>

    <div class="kpi-row">
      <div class="kpi-card">
        <div class="kpi-label">État de ComfyUI</div>
        <div class="kpi-value">${status.reachable ? 'Connecté' : 'Hors ligne'}</div>
        <div class="kpi-sub">${esc(status.comfy_url || 'http://127.0.0.1:8188')}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Matériel détecté</div>
        <div class="kpi-value">${vramGb ? `${vramGb} Go VRAM` : '—'}</div>
        <div class="kpi-sub">${esc(device?.name || (status.error || 'Démarrez ComfyUI'))}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Modèles manquants</div>
        <div class="kpi-value">${status.reachable ? status.missing_models_count : '—'}</div>
        <div class="kpi-sub">${status.missing_models_count > 0 ? 'Utilisez le script ci-dessous' : 'Tous les modèles sont prêts'}</div>
      </div>
    </div>

    ${
      !status.reachable
        ? `<div class="ethics-banner" role="alert">
            <strong>ComfyUI n’est pas joignable.</strong>
            <span>Vérifiez qu’il tourne bien sur ${esc(status.comfy_url || '127.0.0.1:8188')}, ou consultez les tutoriels d’installation.</span>
          </div>`
        : ''
    }

    ${
      status.reachable && status.missing_models_count > 0
        ? `<section class="surface-card" style="margin-bottom:24px;">
            <h2 style="margin-top:0;font-size:1.05rem;">Télécharger les modèles manquants</h2>
            <p style="color:var(--text-secondary);font-size:14px;">Exécutez cette commande sur votre machine ou votre pod RunPod (remplacez <code>all</code> par <code>image</code>, <code>edit</code>, <code>video</code> ou <code>motion</code> si besoin) :</p>
            <div class="code-box">
              <code>${esc(downloadCmd)}</code>
              <button type="button" class="btn btn-secondary btn-sm" id="btn-copy-dl">Copier</button>
            </div>
          </section>`
        : ''
    }

    <h2 style="font-size:1.15rem;margin:0 0 14px;">Modules disponibles</h2>
    <div class="module-grid">${moduleCards}</div>

    <section class="surface-card" style="margin-top:28px;">
      <h2 style="margin-top:0;font-size:1.05rem;">Vérificateur de compatibilité PC / GPU</h2>
      <p style="color:var(--text-secondary);font-size:13.5px;margin-top:0;">Estimez instantanément quels modules tournent confortablement en local et quand basculer sur un pod RunPod.</p>
      <div class="compat-controls">
        <div class="field">
          <label for="compat-platform">Plateforme</label>
          <select id="compat-platform">
            <option value="nvidia" ${state.compat.platform === 'nvidia' ? 'selected' : ''}>Windows / Linux (NVIDIA CUDA)</option>
            <option value="mac" ${state.compat.platform === 'mac' ? 'selected' : ''}>Mac (Apple Silicon)</option>
          </select>
        </div>
        ${
          state.compat.platform === 'mac'
            ? `<div class="field">
                <label for="compat-unified">Mémoire unifiée (Go)</label>
                <select id="compat-unified">
                  ${[16, 24, 32, 48, 64, 128]
                    .map((g) => `<option value="${g}" ${Number(state.compat.unified) === g ? 'selected' : ''}>${g} Go</option>`)
                    .join('')}
                </select>
              </div>`
            : `<div class="field">
                <label for="compat-vram">VRAM GPU (Go)</label>
                <select id="compat-vram">
                  ${[8, 12, 16, 24, 32, 48, 80]
                    .map((g) => `<option value="${g}" ${Number(state.compat.vram) === g ? 'selected' : ''}>${g} Go</option>`)
                    .join('')}
                </select>
              </div>
              <div class="field">
                <label for="compat-ram">RAM système (Go)</label>
                <select id="compat-ram">
                  ${[16, 32, 64, 128]
                    .map((g) => `<option value="${g}" ${Number(state.compat.ram) === g ? 'selected' : ''}>${g} Go</option>`)
                    .join('')}
                </select>
              </div>`
        }
      </div>
      <div class="compat-grid">${compatItemsHtml}</div>
    </section>
  `;

  const copyBtn = document.getElementById('btn-copy-dl');
  if (copyBtn) {
    copyBtn.addEventListener('click', () => copyText(downloadCmd, 'Commande copiée.'));
  }

  document.getElementById('compat-platform')?.addEventListener('change', (e) => {
    state.compat.platform = e.target.value;
    state.compat._userEdited = true;
    renderHome();
  });
  document.getElementById('compat-vram')?.addEventListener('change', (e) => {
    state.compat.vram = Number(e.target.value);
    state.compat._userEdited = true;
    renderHome();
  });
  document.getElementById('compat-ram')?.addEventListener('change', (e) => {
    state.compat.ram = Number(e.target.value);
    state.compat._userEdited = true;
    renderHome();
  });
  document.getElementById('compat-unified')?.addEventListener('change', (e) => {
    state.compat.unified = Number(e.target.value);
    state.compat._userEdited = true;
    renderHome();
  });
}

/* Pages modules (formulaire généré dynamiquement depuis manifest.json) */
function renderModulePage(moduleId) {
  const mod = (state.manifest?.modules || []).find((m) => m.id === moduleId);
  if (!mod) {
    renderHome();
    return;
  }
  topbarTitleEl.textContent = mod.label;

  const fieldsHtml = mod.params
    .map((spec) => {
      const id = `field-${mod.id}-${spec.name}`;
      const isFull = ['textarea', 'image', 'video'].includes(spec.type);
      const cls = `field${isFull ? ' field-full' : ''}`;
      let defaultVal = spec.default ?? '';

      if (state.pendingPrompt && state.pendingPrompt.module === mod.id && spec.name === state.pendingPrompt.field) {
        defaultVal = state.pendingPrompt.value;
      }

      if (spec.type === 'textarea') {
        return `<div class="${cls}">
          <label for="${id}">${esc(spec.label)}</label>
          <textarea id="${id}" name="${esc(spec.name)}" data-type="textarea">${esc(defaultVal)}</textarea>
        </div>`;
      }

      if (spec.type === 'select') {
        return `<div class="${cls}">
          <label for="${id}">${esc(spec.label)}</label>
          <select id="${id}" name="${esc(spec.name)}" data-type="select">
            ${(spec.options || [])
              .map(
                (opt) =>
                  `<option value="${esc(opt)}" ${String(opt) === String(defaultVal) ? 'selected' : ''}>${esc(opt)}</option>`,
              )
              .join('')}
          </select>
        </div>`;
      }

      if (spec.type === 'lora') {
        return `<div class="${cls}">
          <label for="${id}">${esc(spec.label)}</label>
          <select id="${id}" name="${esc(spec.name)}" data-type="lora">
            <option value="">Aucun (désactivé)</option>
            ${state.loras
              .map(
                (l) => `<option value="${esc(l)}" ${l === defaultVal ? 'selected' : ''}>${esc(l)}</option>`,
              )
              .join('')}
          </select>
        </div>`;
      }

      if (spec.type === 'image' || spec.type === 'video') {
        const accept = spec.type === 'video' ? 'video/*' : 'image/*';
        return `<div class="${cls}">
          <label for="${id}">${esc(spec.label)}</label>
          <div class="upload-zone">
            <input type="file" id="${id}-file" accept="${accept}" data-target-input="${id}">
            <input type="text" id="${id}" name="${esc(spec.name)}" value="${esc(defaultVal)}" placeholder="${spec.optional ? 'Optionnel' : 'Nom du fichier dans ComfyUI/input'}" ${spec.optional ? '' : 'required'} data-type="${spec.type}" data-error="${id}-err">
            <div class="error-msg" id="${id}-err">Veuillez importer ou indiquer un fichier valide.</div>
            <span class="upload-status" id="${id}-status">${spec.optional ? 'Laissez vide pour le mode texte → vidéo.' : 'Importez un fichier depuis votre appareil.'}</span>
          </div>
        </div>`;
      }

      if (spec.type === 'bool') {
        const checked = Boolean(defaultVal);
        return `<div class="field field-full">
          <label class="toggle-field" for="${id}">
            <input type="checkbox" id="${id}" name="${esc(spec.name)}" data-type="bool" ${checked ? 'checked' : ''}>
            <span>${esc(spec.label)}</span>
          </label>
        </div>`;
      }

      if (spec.type === 'int' || spec.type === 'float' || spec.type === 'seed') {
        const step = spec.step ?? (spec.type === 'float' ? 0.1 : 1);
        return `<div class="${cls}">
          <label for="${id}">${esc(spec.label)}</label>
          <input type="number" id="${id}" name="${esc(spec.name)}" value="${esc(defaultVal)}" min="${spec.min ?? ''}" max="${spec.max ?? ''}" step="${step}" data-type="${spec.type}">
        </div>`;
      }

      return `<div class="${cls}">
        <label for="${id}">${esc(spec.label)}</label>
        <input type="text" id="${id}" name="${esc(spec.name)}" value="${esc(defaultVal)}" data-type="text">
      </div>`;
    })
    .join('');

  state.pendingPrompt = null;

  const carouselTemplatesHtml =
    mod.id === 'carousel' && state.library?.carousel_templates?.length
      ? `<div style="margin-bottom:16px;">
          <label for="carousel-preset" style="font-size:13px;font-weight:600;display:block;margin-bottom:6px;">Modèle de carrousel rapide</label>
          <select id="carousel-preset" style="width:100%;background:var(--bg-input);border:1px solid var(--border-strong);border-radius:var(--radius-sm);padding:9px 12px;color:var(--text-primary);">
            <option value="">— Choisir un modèle —</option>
            ${state.library.carousel_templates
              .map((t) => `<option value="${esc(t.id)}">${esc(t.titre)} (${t.actions.length} slides)</option>`)
              .join('')}
          </select>
        </div>`
      : '';

  mainEl.innerHTML = `
    <div class="page-head">
      <h1>${esc(mod.label)} ${mod.badge ? `<span class="badge badge-warn">${esc(mod.badge)}</span>` : ''}</h1>
      <p>${esc(mod.description)}</p>
    </div>

    ${
      mod.ethics_banner
        ? `<div class="ethics-banner" role="note">
            <span aria-hidden="true">⚠</span>
            <span>${esc(mod.ethics_banner)}</span>
          </div>`
        : ''
    }

    <div class="form-layout">
      <form class="surface-card" id="module-form" novalidate>
        ${carouselTemplatesHtml}
        <div class="form-grid">${fieldsHtml}</div>
        <div class="form-actions">
          <button type="submit" class="btn btn-primary" id="btn-submit-module">Lancer la génération</button>
          <a class="btn btn-ghost" href="#/docs?slug=${esc(mod.doc_slug || '01-presentation')}">Lire le guide</a>
          <a class="btn btn-ghost" href="#/library">Bibliothèque de prompts</a>
        </div>
      </form>

      <aside class="surface-card side-panel">
        <h2>Derniers résultats</h2>
        <div id="module-live-results">
          ${state.lastOutputs.length || state.lastTexts.length ? '' : '<p class="hint" style="color:var(--text-muted);font-size:13.5px;">Les médias ou prompts générés dans cette session apparaîtront ici dès la fin du calcul.</p>'}
        </div>
      </aside>
    </div>
  `;

  if (state.lastOutputs.length || state.lastTexts.length) {
    renderInlineOutputs(document.getElementById('module-live-results'), state.lastOutputs, state.lastTexts);
  }

  // Préréglages de carrousel
  const presetSel = document.getElementById('carousel-preset');
  if (presetSel) {
    presetSel.addEventListener('change', () => {
      const tpl = (state.library?.carousel_templates || []).find((t) => t.id === presetSel.value);
      if (!tpl) return;
      document.getElementById(`field-carousel-scene`).value = tpl.scene;
      document.getElementById(`field-carousel-actions`).value = tpl.actions.join('\n');
      showToast(`Modèle « ${tpl.titre} » chargé.`, 'ok');
    });
  }

  // Uploads vers /api/upload
  mainEl.querySelectorAll('input[type="file"][data-target-input]').forEach((fileInput) => {
    fileInput.addEventListener('change', async () => {
      const file = fileInput.files?.[0];
      if (!file) return;
      const targetId = fileInput.dataset.targetInput;
      const statusSpan = document.getElementById(`${targetId}-status`);
      const textInput = document.getElementById(targetId);
      statusSpan.textContent = 'Envoi vers ComfyUI…';
      statusSpan.classList.remove('is-ok');

      try {
        const fd = new FormData();
        fd.append('file', file);
        const res = await apiJson('/api/upload', { method: 'POST', body: fd });
        textInput.value = res.name;
        syncFieldAria(textInput);
        statusSpan.textContent = `Fichier envoyé : ${res.name}`;
        statusSpan.classList.add('is-ok');
        showToast('Fichier importé avec succès.', 'ok');
      } catch (err) {
        statusSpan.textContent = `Échec : ${err.message}`;
        showToast(err.message, 'err');
      }
    });
  });

  // Soumission
  const form = document.getElementById('module-form');
  form.querySelectorAll('input, select, textarea').forEach((el) => syncFieldAria(el));
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (!form.checkValidity()) {
      form.querySelectorAll(':invalid').forEach((el) => {
        el.classList.add('user-invalid-fallback');
        syncFieldAria(el);
      });
      form.querySelector(':invalid')?.focus();
      return;
    }

    const payload = {};
    for (const spec of mod.params) {
      const el = form.elements[spec.name];
      if (!el) continue;
      if (spec.type === 'bool') payload[spec.name] = Boolean(el.checked);
      else if (spec.type === 'int' || spec.type === 'seed') payload[spec.name] = Number.parseInt(el.value, 10);
      else if (spec.type === 'float') payload[spec.name] = Number.parseFloat(el.value);
      else payload[spec.name] = el.value;
    }

    const submitBtn = document.getElementById('btn-submit-module');
    submitBtn.disabled = true;
    try {
      const res = await apiJson(`/api/run/${encodeURIComponent(mod.id)}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      showToast(`${res.count} tâche(s) envoyée(s) à ComfyUI.`, 'ok');
      startJobPolling(res.prompt_ids || [], mod.label);
    } catch (err) {
      showToast(err.message, 'err');
    } finally {
      submitBtn.disabled = false;
    }
  });
}

/* Page Entraînement LoRA */
async function renderTraining() {
  topbarTitleEl.textContent = 'Entraînement LoRA';
  if (state.trainingPollTimer) {
    clearInterval(state.trainingPollTimer);
    state.trainingPollTimer = null;
  }

  const saved = state.lastSavedDataset;
  const initName = saved?.name || 'persona_v1';
  const initTrigger = saved?.trigger || 'ohwx_persona';
  const initDataset = saved?.path || '/workspace/datasets/persona_v1';

  mainEl.innerHTML = `
    <div class="page-head">
      <h1>Entraînement LoRA Krea 2 (1-clic)</h1>
      <p>Entraînez votre personnage fictif directement sur le pod avec <code>ostris/ai-toolkit</code> ou téléchargez la configuration YAML pour l’exécuter ailleurs.</p>
    </div>

    <div class="status-row" id="tr-status-badges">
      <span class="badge badge-neutral">Vérification d’ai-toolkit…</span>
    </div>

    <div class="ethics-banner">
      <span aria-hidden="true">⚠</span>
      <span>Les modèles <code>krea/Krea-2-Turbo</code> et <code>krea/Krea-2-Raw</code> nécessitent un compte Hugging Face, l’acceptation de la <strong>Krea 2 Community License</strong> et la variable <code>HF_TOKEN</code> sur le pod. 16 à 24 Go de VRAM sont recommandés.</span>
    </div>

    <div class="form-layout">
      <form class="surface-card" id="training-form">
        <div class="form-grid">
          <div class="field field-full">
            <label for="tr-variant">Variante du modèle d’entraînement</label>
            <select id="tr-variant">
              <option value="krea2_turbo" selected>Krea 2 Turbo + Training Adapter (recommandé — 1500 steps)</option>
              <option value="krea2_raw">Krea 2 Raw (modèle de base non distillé — 2000 steps)</option>
            </select>
          </div>
          <div class="field">
            <label for="tr-name">Nom du projet LoRA</label>
            <input type="text" id="tr-name" value="${esc(initName)}" required>
          </div>
          <div class="field">
            <label for="tr-trigger">Mot déclencheur (trigger word)</label>
            <input type="text" id="tr-trigger" value="${esc(initTrigger)}" required>
          </div>
          <div class="field field-full">
            <label for="tr-dataset">Chemin du dossier dataset</label>
            <input type="text" id="tr-dataset" value="${esc(initDataset)}" required>
          </div>
          <div class="field field-full">
            <label for="tr-output">Dossier de sortie</label>
            <input type="text" id="tr-output" value="/workspace/lora_output" required>
          </div>
          <div class="field">
            <label for="tr-steps">Étapes d’entraînement (steps)</label>
            <input type="number" id="tr-steps" value="1500" min="250" max="10000" step="250">
          </div>
        </div>
        <div class="form-actions">
          <button type="button" class="btn btn-primary" id="btn-tr-start">Lancer l’entraînement LoRA</button>
          <button type="button" class="btn btn-ghost" id="btn-tr-stop" hidden>Arrêter</button>
          <button type="submit" class="btn btn-secondary">Télécharger le YAML</button>
          <a class="btn btn-ghost" href="#/docs?slug=06-entrainer-son-lora">Guide complet</a>
        </div>
      </form>

      <aside class="surface-card side-panel">
        <h2>Suivi en direct</h2>
        <div id="tr-summary" style="font-size:13.5px;color:var(--text-secondary);">Chargement de l’état…</div>
        <pre class="log-box" id="tr-logs">Aucun journal pour l’instant.</pre>
        <h2 style="margin-top:18px;">Étapes clés</h2>
        <ol style="margin:0;padding-left:18px;color:var(--text-secondary);font-size:13px;display:flex;flex-direction:column;gap:6px;">
          <li>Générez jusqu’à <strong>24 variations</strong> dans <strong>Dataset</strong>.</li>
          <li>Dans la <strong>Galerie</strong>, cochez les meilleures et cliquez sur <strong>Enregistrer sur le pod (LoRA)</strong>.</li>
          <li>Cliquez sur <strong>Lancer l’entraînement LoRA</strong> ci-contre.</li>
          <li>À la fin, le fichier <code>.safetensors</code> est copié automatiquement dans <code>models/loras/</code>.</li>
        </ol>
      </aside>
    </div>
  `;

  const variantSel = document.getElementById('tr-variant');
  const stepsInput = document.getElementById('tr-steps');
  const startBtn = document.getElementById('btn-tr-start');
  const stopBtn = document.getElementById('btn-tr-stop');
  const badgesEl = document.getElementById('tr-status-badges');
  const summaryEl = document.getElementById('tr-summary');
  const logsEl = document.getElementById('tr-logs');

  variantSel.addEventListener('change', () => {
    stepsInput.value = variantSel.value === 'krea2_raw' ? '2000' : '1500';
  });

  const getPayload = () => {
    const variant = variantSel.value;
    return {
      name: document.getElementById('tr-name').value.trim(),
      trigger: document.getElementById('tr-trigger').value.trim(),
      dataset_path: document.getElementById('tr-dataset').value.trim(),
      output_dir: document.getElementById('tr-output').value.trim(),
      steps: Number.parseInt(stepsInput.value, 10) || (variant === 'krea2_raw' ? 2000 : 1500),
      variant,
    };
  };

  const refreshTrainingStatus = async () => {
    if (!document.getElementById('tr-status-badges')) return;
    try {
      const st = await apiJson('/api/training/status');
      const aiBadge = st.ai_toolkit_ready
        ? '<span class="badge badge-ok">ai-toolkit prêt</span>'
        : '<span class="badge badge-warn">ai-toolkit manquant</span>';
      const hfBadge = st.hf_token_set
        ? '<span class="badge badge-ok">HF_TOKEN détecté</span>'
        : '<span class="badge badge-err">HF_TOKEN absent</span>';
      const runBadge =
        st.status === 'running'
          ? '<span class="badge badge-warn">Entraînement en cours…</span>'
          : st.status === 'done'
            ? '<span class="badge badge-ok">Terminé</span>'
            : st.status === 'error'
              ? '<span class="badge badge-err">Erreur</span>'
              : st.status === 'stopped'
                ? '<span class="badge badge-neutral">Arrêté</span>'
                : '<span class="badge badge-neutral">En attente</span>';
      badgesEl.innerHTML = `${aiBadge}${hfBadge}${runBadge}`;

      startBtn.disabled = Boolean(st.running);
      stopBtn.hidden = !st.running;

      if (st.status === 'running') {
        summaryEl.innerHTML = `Entraînement de <strong>${esc(st.name)}</strong> (${esc(st.variant)}) en cours…`;
      } else if (st.status === 'done' && st.copied_lora) {
        summaryEl.innerHTML = `<span class="badge badge-ok">LoRA prêt !</span> <code>${esc(st.copied_lora)}</code> copié dans <code>models/loras/</code>. Cliquez sur <strong>Actualiser</strong> puis utilisez-le dans <strong>Images (Krea 2)</strong>.`;
      } else if (st.status === 'done') {
        summaryEl.textContent = `Entraînement terminé. Vérifiez ${st.output_dir}.`;
      } else if (st.error) {
        summaryEl.innerHTML = `<span style="color:#ffc2c2;">${esc(st.error)}</span>`;
      } else if (!st.ai_toolkit_ready) {
        summaryEl.innerHTML = `<code>ai-toolkit</code> est encore en cours d’installation ou absent. Suivez <code>/tmp/atelier-logs/ai-toolkit-install.log</code>.`;
      } else if (!st.hf_token_set) {
        summaryEl.innerHTML = `Ajoutez <code>HF_TOKEN</code> dans les variables du template RunPod pour lancer l’entraînement.`;
      } else {
        summaryEl.textContent = 'Prêt à lancer un entraînement LoRA Krea 2.';
      }

      logsEl.textContent = st.logs || 'Aucun journal pour l’instant.';
      logsEl.scrollTop = logsEl.scrollHeight;

      if (st.running && !state.trainingPollTimer) {
        state.trainingPollTimer = setInterval(refreshTrainingStatus, 3000);
      } else if (!st.running && state.trainingPollTimer) {
        clearInterval(state.trainingPollTimer);
        state.trainingPollTimer = null;
      }
    } catch (err) {
      summaryEl.textContent = `Impossible de lire le statut : ${err.message}`;
    }
  };

  startBtn.addEventListener('click', async () => {
    startBtn.disabled = true;
    try {
      const res = await apiJson('/api/training/start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(getPayload()),
      });
      showToast(`Entraînement « ${res.name} » lancé !`, 'ok');
      await refreshTrainingStatus();
    } catch (err) {
      showToast(err.message, 'err');
      startBtn.disabled = false;
    }
  });

  stopBtn.addEventListener('click', async () => {
    try {
      await apiJson('/api/training/stop', { method: 'POST' });
      showToast('Signal d’arrêt envoyé.', 'info');
      await refreshTrainingStatus();
    } catch (err) {
      showToast(err.message, 'err');
    }
  });

  document.getElementById('training-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = getPayload();
    try {
      const res = await fetch('/api/training/config', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      if (!res.ok) throw new Error('Impossible de générer la configuration YAML.');
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${payload.name || 'krea2_lora'}_${payload.variant === 'krea2_raw' ? 'raw_' : ''}config.yaml`;
      a.click();
      URL.revokeObjectURL(url);
      showToast('Configuration YAML Krea 2 téléchargée.', 'ok');
    } catch (err) {
      showToast(err.message, 'err');
    }
  });

  await refreshTrainingStatus();
}

/* Page Galerie + export dataset */
async function renderGallery() {
  topbarTitleEl.textContent = 'Galerie';
  mainEl.innerHTML = `<div class="page-head"><h1>Galerie</h1><p>Retrouvez vos images et vidéos générées, filtrez par module et sélectionnez des images pour exporter votre dataset LoRA.</p></div><p style="color:var(--text-muted);">Chargement…</p>`;

  try {
    const res = await apiJson(`/api/gallery?module=${encodeURIComponent(state.galleryFilter)}`);
    state.galleryItems = res.items || [];
  } catch (err) {
    mainEl.innerHTML = `
      <div class="page-head"><h1>Galerie</h1></div>
      <div class="empty-state">
        <h2>Galerie indisponible</h2>
        <p>${esc(err.message)}</p>
      </div>`;
    return;
  }

  const filters = [
    ['all', 'Tout'],
    ['image', 'Images'],
    ['carousel', 'Carrousel'],
    ['edit', 'Édition'],
    ['dataset', 'Dataset'],
    ['video', 'Vidéo'],
    ['motion', 'Motion'],
  ];

  const selectedCount = state.selectedGallery.size;
  const gridHtml = state.galleryItems.length
    ? `<div class="gallery-grid">${state.galleryItems
        .map((item, idx) => {
          const key = `${item.subfolder}|${item.filename}|${item.type}`;
          const checked = state.selectedGallery.has(key);
          const url = mediaUrl(item);
          return `<article class="media-card${checked ? ' is-selected' : ''}" data-key="${esc(key)}">
            <div class="media-frame">
              ${
                item.media_type === 'video'
                  ? `<video src="${esc(url)}" muted controls preload="metadata"></video>`
                  : `<img src="${esc(url)}" alt="${esc(item.filename)}" loading="lazy" data-open-idx="${idx}" style="cursor:pointer;">`
              }
              ${
                item.media_type === 'image'
                  ? `<input type="checkbox" class="media-select" aria-label="Sélectionner ${esc(item.filename)}" data-select-key="${esc(key)}" ${checked ? 'checked' : ''}>`
                  : ''
              }
            </div>
            <div class="media-meta">
              <span class="media-name" title="${esc(item.filename)}">${esc(item.filename)}</span>
              <span class="badge badge-neutral">${esc(item.module)}</span>
            </div>
          </article>`;
        })
        .join('')}</div>`
    : `<div class="empty-state">
        <h2>Aucun média pour l’instant</h2>
        <p>Lancez une première génération dans le module Images, Carrousel ou Vidéo.</p>
        <a class="btn btn-primary btn-sm" href="#/module/image">Générer une image</a>
      </div>`;

  mainEl.innerHTML = `
    <div class="page-head">
      <h1>Galerie</h1>
      <p>Retrouvez vos images et vidéos générées, filtrez par module et sélectionnez des images pour préparer votre entraînement LoRA Krea 2.</p>
    </div>

    <div class="chip-row" role="group" aria-label="Filtrer par module">
      ${filters
        .map(
          ([val, lbl]) =>
            `<button type="button" class="chip" data-filter="${val}" aria-pressed="${state.galleryFilter === val}">${esc(lbl)}</button>`,
        )
        .join('')}
    </div>

    <div class="toolbar">
      <button type="button" class="btn btn-secondary btn-sm" id="btn-gallery-refresh">Rafraîchir</button>
      <input type="text" id="export-trigger" value="ohwx_persona" aria-label="Mot déclencheur pour l'export" placeholder="Mot déclencheur (ex. ohwx_maya)" style="max-width:220px;background:var(--bg-surface);border:1px solid var(--border-strong);border-radius:var(--radius-sm);padding:8px 10px;color:var(--text-primary);">
      <button type="button" class="btn btn-primary btn-sm" id="btn-save-dataset" ${selectedCount === 0 ? 'disabled' : ''}>Enregistrer sur le pod (LoRA) (${selectedCount})</button>
      <button type="button" class="btn btn-secondary btn-sm" id="btn-export-dataset" ${selectedCount === 0 ? 'disabled' : ''}>Exporter en zip (${selectedCount})</button>
    </div>

    ${gridHtml}
  `;

  mainEl.querySelectorAll('[data-filter]').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.galleryFilter = btn.dataset.filter;
      renderGallery();
    });
  });

  mainEl.querySelectorAll('[data-open-idx]').forEach((img) => {
    img.addEventListener('click', () => openLightbox(state.galleryItems[Number(img.dataset.openIdx)]));
  });

  mainEl.querySelectorAll('[data-select-key]').forEach((cb) => {
    cb.addEventListener('change', () => {
      const key = cb.dataset.selectKey;
      if (cb.checked) state.selectedGallery.add(key);
      else state.selectedGallery.delete(key);
      cb.closest('.media-card')?.classList.toggle('is-selected', cb.checked);
      const count = state.selectedGallery.size;
      const exportBtn = document.getElementById('btn-export-dataset');
      const saveBtn = document.getElementById('btn-save-dataset');
      exportBtn.disabled = count === 0;
      exportBtn.textContent = `Exporter en zip (${count})`;
      saveBtn.disabled = count === 0;
      saveBtn.textContent = `Enregistrer sur le pod (LoRA) (${count})`;
    });
  });

  document.getElementById('btn-gallery-refresh').addEventListener('click', renderGallery);

  const collectSelected = () => {
    const items = [];
    for (const key of state.selectedGallery) {
      const [subfolder, filename, type] = key.split('|');
      items.push({ subfolder, filename, type });
    }
    return items;
  };

  document.getElementById('btn-save-dataset').addEventListener('click', async () => {
    const trigger = document.getElementById('export-trigger').value.trim() || 'ohwx_persona';
    const items = collectSelected();
    if (!items.length) return;
    try {
      const res = await apiJson('/api/dataset/save', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ trigger, items, folder_name: trigger }),
      });
      state.lastSavedDataset = { path: res.path, trigger: res.trigger, name: res.name };
      showToast(`${res.count} image(s) enregistrée(s) dans ${res.path}`, 'ok');
      location.hash = '#/training';
    } catch (err) {
      showToast(err.message, 'err');
    }
  });

  document.getElementById('btn-export-dataset').addEventListener('click', async () => {
    const trigger = document.getElementById('export-trigger').value.trim() || 'ohwx_persona';
    const items = collectSelected();
    if (!items.length) return;
    try {
      const res = await fetch('/api/dataset/export', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ trigger, items }),
      });
      if (!res.ok) throw new Error(`Export impossible (HTTP ${res.status})`);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `atelier_dataset_${trigger}.zip`;
      a.click();
      URL.revokeObjectURL(url);
      showToast('Dataset exporté (.zip).', 'ok');
    } catch (err) {
      showToast(err.message, 'err');
    }
  });
}

/* Page Bibliothèque de poses et prompts */
function renderLibrary() {
  topbarTitleEl.textContent = 'Bibliothèque';
  const lib = state.library || { poses: [], scenes: [], tenues: [], eclairages: [], cadrages: [], expressions: [], video_motions: [] };
  const tabs = [
    ['poses', 'Poses'],
    ['scenes', 'Scènes'],
    ['tenues', 'Tenues'],
    ['eclairages', 'Éclairages'],
    ['cadrages', 'Cadrages'],
    ['expressions', 'Expressions'],
    ['video_motions', 'Mouvements vidéo'],
  ];

  const q = state.libraryQuery.trim().toLowerCase();
  let cardsHtml = '';
  let categoryBarHtml = '';

  if (state.libraryTab === 'poses') {
    const cats = ['all', ...new Set((lib.poses || []).map((p) => p.categorie))];
    categoryBarHtml = `<div class="chip-row" role="group" aria-label="Catégories de poses">
      ${cats
        .map(
          (c) =>
            `<button type="button" class="chip" data-lib-cat="${esc(c)}" aria-pressed="${state.libraryCategory === c}">${esc(c === 'all' ? 'Toutes' : c)}</button>`,
        )
        .join('')}
    </div>`;

    const filtered = (lib.poses || []).filter((p) => {
      if (state.libraryCategory !== 'all' && p.categorie !== state.libraryCategory) return false;
      if (!q) return true;
      return `${p.titre} ${p.description} ${p.fragment_prompt} ${(p.tags || []).join(' ')}`.toLowerCase().includes(q);
    });

    cardsHtml = filtered.length
      ? `<div class="library-grid">${filtered
          .map(
            (p) => `<article class="lib-card">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
                <h3>${esc(p.titre)}</h3>
                <span class="badge badge-neutral">${esc(p.categorie)}</span>
              </div>
              <p class="lib-desc">${esc(p.description)}</p>
              <p class="lib-prompt">${esc(p.fragment_prompt)}</p>
              <div class="lib-actions">
                <button type="button" class="btn btn-secondary btn-sm" data-copy="${esc(p.fragment_prompt)}">Copier</button>
                <button type="button" class="btn btn-primary btn-sm" data-use-module="image" data-use-field="prompt" data-use-value="Natural photorealistic portrait of an adult, ${esc(p.fragment_prompt)}, soft daylight, 35mm photography">Utiliser dans le générateur</button>
              </div>
            </article>`,
          )
          .join('')}</div>`
      : `<div class="empty-state"><h2>Aucun résultat</h2><p>Essayez un autre mot-clé ou réinitialisez la catégorie.</p></div>`;
  } else if (state.libraryTab === 'video_motions') {
    const filtered = (lib.video_motions || []).filter((m) =>
      !q ? true : `${m.titre} ${m.prompt}`.toLowerCase().includes(q),
    );
    cardsHtml = `<div class="library-grid">${filtered
      .map(
        (m) => `<article class="lib-card">
          <h3>${esc(m.titre)}</h3>
          <p class="lib-prompt">${esc(m.prompt)}</p>
          <div class="lib-actions">
            <button type="button" class="btn btn-secondary btn-sm" data-copy="${esc(m.prompt)}">Copier</button>
            <button type="button" class="btn btn-primary btn-sm" data-use-module="video" data-use-field="prompt" data-use-value="${esc(m.prompt)}">Utiliser dans Vidéo</button>
          </div>
        </article>`,
      )
      .join('')}</div>`;
  } else {
    const list = (lib[state.libraryTab] || []).filter((txt) => (!q ? true : txt.toLowerCase().includes(q)));
    cardsHtml = list.length
      ? `<div class="library-grid">${list
          .map(
            (txt) => `<article class="lib-card">
              <p class="lib-prompt">${esc(txt)}</p>
              <div class="lib-actions">
                <button type="button" class="btn btn-secondary btn-sm" data-copy="${esc(txt)}">Copier</button>
                <button type="button" class="btn btn-primary btn-sm" data-use-module="image" data-use-field="prompt" data-use-value="Natural photorealistic portrait of an adult, ${esc(txt)}, realistic skin texture, 35mm photography">Utiliser dans le générateur</button>
              </div>
            </article>`,
          )
          .join('')}</div>`
      : `<div class="empty-state"><h2>Aucun élément trouvé</h2></div>`;
  }

  mainEl.innerHTML = `
    <div class="page-head">
      <h1>Bibliothèque de poses et de prompts</h1>
      <p>Fragments originaux en anglais prêts à copier ou à envoyer directement dans vos modules Images et Vidéo.</p>
    </div>

    <div class="chip-row" role="tablist" aria-label="Sections de la bibliothèque">
      ${tabs
        .map(
          ([k, lbl]) =>
            `<button type="button" class="chip" data-lib-tab="${k}" aria-pressed="${state.libraryTab === k}">${esc(lbl)}</button>`,
        )
        .join('')}
    </div>

    <div class="toolbar">
      <input type="search" id="library-search" value="${esc(state.libraryQuery)}" placeholder="Rechercher une pose, une tenue, un éclairage…" aria-label="Rechercher dans la bibliothèque">
    </div>

    ${categoryBarHtml}
    ${cardsHtml}
  `;

  mainEl.querySelectorAll('[data-lib-tab]').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.libraryTab = btn.dataset.libTab;
      state.libraryCategory = 'all';
      renderLibrary();
    });
  });

  mainEl.querySelectorAll('[data-lib-cat]').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.libraryCategory = btn.dataset.libCat;
      renderLibrary();
    });
  });

  const searchInput = document.getElementById('library-search');
  searchInput.addEventListener('input', () => {
    state.libraryQuery = searchInput.value;
    const pos = searchInput.selectionStart;
    renderLibrary();
    const nextInput = document.getElementById('library-search');
    nextInput.focus();
    nextInput.setSelectionRange(pos, pos);
  });

  mainEl.querySelectorAll('[data-copy]').forEach((btn) => {
    btn.addEventListener('click', () => copyText(btn.dataset.copy, 'Fragment copié.'));
  });

  mainEl.querySelectorAll('[data-use-module]').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.pendingPrompt = {
        module: btn.dataset.useModule,
        field: btn.dataset.useField,
        value: btn.dataset.useValue,
      };
      location.hash = `#/module/${btn.dataset.useModule}`;
      showToast('Prompt chargé dans le générateur.', 'ok');
    });
  });
}

/* Page Tutoriels */
async function renderDocs(requestedSlug = null) {
  topbarTitleEl.textContent = 'Tutoriels';
  const docs = state.docs || [];
  const slug = requestedSlug || state.activeDoc || docs[0]?.slug || '01-presentation';
  state.activeDoc = slug;

  let articleHtml = '<p>Chargement du tutoriel…</p>';
  try {
    const data = await apiJson(`/api/docs/${encodeURIComponent(slug)}`);
    articleHtml = data.html;
  } catch (err) {
    articleHtml = `<div class="empty-state"><h2>Tutoriel introuvable</h2><p>${esc(err.message)}</p></div>`;
  }

  mainEl.innerHTML = `
    <div class="page-head">
      <h1>Tutoriels et guides</h1>
      <p>13 guides progressifs en français pour installer, entraîner et créer avec Atelier Persona.</p>
    </div>

    <div class="docs-layout">
      <nav class="docs-nav" aria-label="Liste des tutoriels">
        ${docs
          .map(
            (d) =>
              `<button type="button" class="doc-item" data-doc-slug="${esc(d.slug)}" ${d.slug === slug ? 'aria-current="true"' : ''}>${esc(d.title)}</button>`,
          )
          .join('')}
      </nav>
      <article class="surface-card prose">${articleHtml}</article>
    </div>
  `;

  mainEl.querySelectorAll('[data-doc-slug]').forEach((btn) => {
    btn.addEventListener('click', () => {
      location.hash = `#/docs?slug=${encodeURIComponent(btn.dataset.docSlug)}`;
    });
  });
}

/* Routage par hash */
function renderRoute() {
  renderAllNavs();
  window.scrollTo({ top: 0, behavior: 'instant' });
  const full = currentRoute();
  const [path, queryStr] = full.split('?');
  const params = new URLSearchParams(queryStr || '');

  if (path !== '/training' && state.trainingPollTimer) {
    clearInterval(state.trainingPollTimer);
    state.trainingPollTimer = null;
  }

  if (path === '/') renderHome();
  else if (path.startsWith('/module/')) renderModulePage(path.replace('/module/', ''));
  else if (path === '/training') renderTraining();
  else if (path === '/gallery') renderGallery();
  else if (path === '/library') renderLibrary();
  else if (path === '/docs') renderDocs(params.get('slug'));
  else renderHome();
}

window.addEventListener('hashchange', renderRoute);

async function bootstrap() {
  try {
    const [manifest, library, docsRes] = await Promise.all([
      apiJson('/api/modules'),
      apiJson('/api/library'),
      apiJson('/api/docs'),
    ]);
    state.manifest = manifest;
    state.library = library;
    state.docs = docsRes.docs || [];
  } catch (err) {
    showToast(`Erreur de chargement : ${err.message}`, 'err');
  }
  await refreshStatus();
  renderRoute();
}

bootstrap();
