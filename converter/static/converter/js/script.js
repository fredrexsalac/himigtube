// 🎄 HimigTube JavaScript Functions
// Stabilized core functionality for HimigTube v2.0.3 — Christmas Edition 2026

// ── Ambient Winter Snowfall (Lightweight, visibility-aware) ──
function initHomeSnowfall() {
  const canvas = document.getElementById('homeSnowCanvas');
  if (!canvas) return;
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  let width = 0;
  let height = 0;
  let rafId = null;
  const flakeCount = Math.min(44, Math.max(22, Math.floor(window.innerWidth / 34)));

  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    width = window.innerWidth;
    height = window.innerHeight;
    canvas.width = Math.floor(width * dpr);
    canvas.height = Math.floor(height * dpr);
    canvas.style.width = width + 'px';
    canvas.style.height = height + 'px';
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function makeFlake(randomY) {
    const depth = Math.random();
    return {
      x: Math.random() * width,
      y: randomY ? Math.random() * height : -8,
      r: 1.0 + depth * 2.3,
      vy: 0.35 + depth * 0.75,
      vx: (Math.random() - 0.5) * 0.3,
      phase: Math.random() * Math.PI * 2,
      speed: 0.007 + Math.random() * 0.012,
      amp: 0.28 + depth * 0.5,
      alpha: 0.22 + depth * 0.42
    };
  }

  resize();
  const flakes = Array.from({ length: flakeCount }, () => makeFlake(true));
  window.addEventListener('resize', resize);

  function frame() {
    if (document.hidden) {
      rafId = null;
      return;
    }
    ctx.clearRect(0, 0, width, height);
    for (let i = 0; i < flakes.length; i++) {
      const f = flakes[i];
      f.phase += f.speed;
      f.x += f.vx + Math.sin(f.phase) * f.amp;
      f.y += f.vy;

      if (f.y > height + 8) {
        flakes[i] = makeFlake(false);
        continue;
      }
      if (f.x > width + 8) f.x = -8;
      if (f.x < -8) f.x = width + 8;

      ctx.beginPath();
      ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(224, 242, 254, ${f.alpha.toFixed(2)})`;
      ctx.fill();
    }
    rafId = requestAnimationFrame(frame);
  }

  document.addEventListener('visibilitychange', () => {
    if (!document.hidden && !rafId) {
      rafId = requestAnimationFrame(frame);
    }
  });

  rafId = requestAnimationFrame(frame);
}

// ── Modal Management ───────────────────────────────────
const modalRegistry = {};

function openModalById(id) {
  const modal = modalRegistry[id];
  if (!modal) return;
  Object.entries(modalRegistry).forEach(([key, entry]) => {
    if (key !== id) closeModal(entry);
  });
  modal.classList.remove('hidden');
  modal.setAttribute('aria-hidden', 'false');
  document.body.classList.add('modal-open');
}

function closeModal(modal) {
  if (!modal || modal.classList.contains('hidden')) return;
  modal.classList.add('hidden');
  modal.setAttribute('aria-hidden', 'true');
  if (!Object.values(modalRegistry).some((m) => !m.classList.contains('hidden'))) {
    document.body.classList.remove('modal-open');
  }
}

// ── 3-Second Hover/Touch Thumbnail Previews ────────────
function initThumbnailPreviews() {
  const previewCards = document.querySelectorAll('.thumbnail.previewable');

  previewCards.forEach((card) => {
    const img = card.querySelector('.result-thumb');
    const previewUrl = card.dataset.previewUrl;
    if (!img || !previewUrl) return;

    const staticSrc = img.dataset.staticSrc || img.getAttribute('src');
    let previewTimer = null;

    const stopPreview = () => {
      card.classList.remove('is-previewing');
      if (img.getAttribute('src') !== staticSrc) {
        img.setAttribute('src', staticSrc);
      }
      if (previewTimer) {
        clearTimeout(previewTimer);
        previewTimer = null;
      }
    };

    const startPreview = () => {
      if (card.classList.contains('is-previewing') || card.classList.contains('preview-disabled')) return;
      card.classList.add('is-previewing');
      img.setAttribute('src', previewUrl);

      if (previewTimer) clearTimeout(previewTimer);
      previewTimer = setTimeout(() => {
        stopPreview();
        if (card.matches(':hover')) {
          setTimeout(startPreview, 350);
        }
      }, 3000);
    };

    card.addEventListener('mouseenter', startPreview);
    card.addEventListener('focus', startPreview);
    card.addEventListener('mouseleave', stopPreview);
    card.addEventListener('blur', stopPreview);
    card.addEventListener('touchstart', () => {
      startPreview();
      setTimeout(stopPreview, 3000);
    }, { passive: true });
    card.addEventListener('touchend', stopPreview);

    img.addEventListener('error', () => {
      stopPreview();
      card.classList.add('preview-disabled');
    }, { once: true });
  });
}

// ── Tab Switching (Accessible + Stabilized) ────────────
function switchTab(tabType) {
  const tabInfo = {
    youtube:    { tab: 'youtubeTab',    section: 'youtubeSection' },
    video:      { tab: 'videoTab',      section: 'videoSection' },
    musicvideo: { tab: 'musicvideoTab', section: 'musicvideoSection' },
    bitrate:    { tab: 'bitrateTab',    section: 'bitrateSection' }
  };

  if (!tabInfo[tabType]) return;

  Object.entries(tabInfo).forEach(([key, { tab, section }]) => {
    const tabEl = document.getElementById(tab);
    const sectionEl = document.getElementById(section);
    const isActive = key === tabType;
    if (tabEl) {
      tabEl.classList.toggle('active', isActive);
      tabEl.setAttribute('aria-selected', String(isActive));
    }
    if (sectionEl) {
      sectionEl.classList.toggle('active', isActive);
    }
  });
}

// ── Loading Overlay Helpers ────────────────────────────
function showLoading(message = 'Preparing your Christmas MP3…') {
  const overlay = document.getElementById('loading');
  const comment = document.getElementById('loadingOverlayComment') || document.querySelector('#loading .loading-comment');
  if (overlay) overlay.classList.remove('hidden');
  if (comment) comment.textContent = `🎄 ${message}`;
}

function hideLoading() {
  const overlay = document.getElementById('loading');
  if (overlay) overlay.classList.add('hidden');
}

// Recover cleanly if user presses browser Back button (bfcache)
window.addEventListener('pageshow', hideLoading);

// ── File Size Formatter ────────────────────────────────
function formatFileSize(bytes) {
  if (!bytes || bytes === 0) return '0 Bytes';
  const k = 1024;
  const sizes = ['Bytes', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// ── Unified Drop-Zone & File Validation Setup ──────────
function bindDropZone({ dropAreaId, inputId, infoId, nameId, sizeId, statusId, maxMB, regex, errorFormatMsg, readyMsg }) {
  const dropArea = document.getElementById(dropAreaId);
  const fileInput = document.getElementById(inputId);
  const fileInfo = document.getElementById(infoId);
  const fileNameEl = document.getElementById(nameId);
  const fileSizeEl = document.getElementById(sizeId);
  const statusEl = statusId ? document.getElementById(statusId) : null;

  if (!fileInput) return;

  function applyFile(file, syncInput) {
    if (!file) return;
    const maxBytes = maxMB * 1024 * 1024;
    if (file.size > maxBytes) {
      alert(`File size too large! Maximum size is ${maxMB}MB.`);
      fileInput.value = '';
      if (fileInfo) fileInfo.classList.add('hidden');
      return;
    }

    if (!regex.test(file.name)) {
      alert(errorFormatMsg);
      fileInput.value = '';
      if (fileInfo) fileInfo.classList.add('hidden');
      return;
    }

    if (fileNameEl) fileNameEl.textContent = file.name;
    if (fileSizeEl) fileSizeEl.textContent = formatFileSize(file.size);
    if (fileInfo) fileInfo.classList.remove('hidden');
    if (statusEl && readyMsg) statusEl.textContent = readyMsg;

    if (syncInput && typeof DataTransfer !== 'undefined') {
      const dt = new DataTransfer();
      dt.items.add(file);
      fileInput.files = dt.files;
    }
  }

  fileInput.addEventListener('change', (e) => {
    if (e.target.files && e.target.files.length > 0) {
      applyFile(e.target.files[0], false);
    }
  });

  if (dropArea) {
    dropArea.addEventListener('click', () => fileInput.click());

    dropArea.addEventListener('dragover', (e) => {
      e.preventDefault();
      dropArea.classList.add('drag-over');
    });

    dropArea.addEventListener('dragleave', () => {
      dropArea.classList.remove('drag-over');
    });

    dropArea.addEventListener('drop', (e) => {
      e.preventDefault();
      dropArea.classList.remove('drag-over');
      if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length > 0) {
        applyFile(e.dataTransfer.files[0], true);
      }
    });
  }
}

// ── Cookie Consent Banner ──────────────────────────────
let cookieBannerInitialized = false;
function initCookieConsent() {
  if (cookieBannerInitialized) return;
  const cookieBanner = document.getElementById('cookieBanner');
  const acceptBtn = document.getElementById('acceptCookies');
  const declineBtn = document.getElementById('declineCookies');
  if (!cookieBanner) return;
  cookieBannerInitialized = true;

  const consent = localStorage.getItem('himigtube_cookie_consent');
  if (!consent) {
    setTimeout(() => {
      cookieBanner.classList.remove('hidden');
      cookieBanner.classList.add('animate-slide-up');
    }, 1200);
  }

  function dismissBanner(choice) {
    localStorage.setItem('himigtube_cookie_consent', choice);
    cookieBanner.classList.add('animate-fade-out');
    setTimeout(() => cookieBanner.classList.add('hidden'), 280);
  }

  if (acceptBtn) acceptBtn.addEventListener('click', () => dismissBanner('accepted'));
  if (declineBtn) declineBtn.addEventListener('click', () => dismissBanner('declined'));
}

// ── 🎂 First Anniversary Christmas Cake & Letter Popup ──
function initAnniversaryPopup() {
  const overlay = document.getElementById('anniversaryModal');
  if (!overlay) {
    initCookieConsent();
    return;
  }

  const card = overlay.querySelector('.anniv-card');
  const envelopeStage = document.getElementById('annivEnvelopeStage');
  const confettiLayer = document.getElementById('annivConfetti');
  const openBtn = document.getElementById('openAnniversaryBtn');
  const closeBtn = document.getElementById('closeAnniversaryBtn');
  const enterBtn = document.getElementById('enterAppAnnivBtn');
  const replayBtn = document.getElementById('replayAnnivBtn');

  let openTimer = null;

  function launchConfetti() {
    if (!confettiLayer) return;
    if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    confettiLayer.innerHTML = '';
    const symbols = ['❄', '✦', '🎄', '⭐', '✨', '🎉', '❤️'];
    const colors = ['#fde047', '#ffffff', '#fca5a5', '#86efac', '#bae6fd'];
    const count = 26;

    for (let i = 0; i < count; i++) {
      const piece = document.createElement('span');
      piece.className = 'confetti-piece';
      piece.textContent = symbols[i % symbols.length];
      piece.style.left = (Math.random() * 96 + 2).toFixed(1) + '%';
      piece.style.color = colors[i % colors.length];
      piece.style.fontSize = (0.72 + Math.random() * 0.65).toFixed(2) + 'rem';
      piece.style.animationDuration = (3.6 + Math.random() * 3.4).toFixed(2) + 's';
      piece.style.animationDelay = (Math.random() * 1.6).toFixed(2) + 's';
      confettiLayer.appendChild(piece);
    }
  }

  function runEnvelopeSequence() {
    if (openTimer) clearTimeout(openTimer);
    if (envelopeStage) {
      envelopeStage.classList.remove('is-opened');
      // Force reflow so replay restarts CSS transition smoothly
      void envelopeStage.offsetWidth;
    }
    if (card) {
      card.classList.add('is-replaying');
      void card.offsetWidth;
      card.classList.remove('is-replaying');
    }
    launchConfetti();
    openTimer = setTimeout(() => {
      if (envelopeStage) envelopeStage.classList.add('is-opened');
    }, 340);
  }

  function openAnniversary() {
    overlay.classList.remove('hidden');
    overlay.setAttribute('aria-hidden', 'false');
    document.body.classList.add('modal-open');
    runEnvelopeSequence();
  }

  function closeAnniversary() {
    if (overlay.classList.contains('hidden')) return;
    overlay.classList.add('hidden');
    overlay.setAttribute('aria-hidden', 'true');
    if (openTimer) clearTimeout(openTimer);
    sessionStorage.setItem('himigtube_1st_anniv_seen', '1');

    const anyOtherModalOpen = Object.values(modalRegistry).some((m) => !m.classList.contains('hidden'));
    if (!anyOtherModalOpen) {
      document.body.classList.remove('modal-open');
    }

    // Show cookie consent only after user finishes viewing the anniversary popup
    initCookieConsent();
  }

  if (openBtn) openBtn.addEventListener('click', openAnniversary);
  if (closeBtn) closeBtn.addEventListener('click', closeAnniversary);
  if (enterBtn) enterBtn.addEventListener('click', closeAnniversary);
  if (replayBtn) replayBtn.addEventListener('click', runEnvelopeSequence);

  overlay.addEventListener('click', (e) => {
    if (e.target === overlay) closeAnniversary();
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && !overlay.classList.contains('hidden')) {
      closeAnniversary();
    }
  });

  // Automatically pop up BEFORE using the homepage on fresh visits (skip during active search results)
  const hasSearchQuery = overlay.getAttribute('data-has-query') === 'true';
  const alreadySeen = sessionStorage.getItem('himigtube_1st_anniv_seen') === '1';
  if (!hasSearchQuery && !alreadySeen) {
    openAnniversary();
  } else {
    initCookieConsent();
  }
}

// ── Search Suggestions & Clear Button ──────────────────
function initSearchUX() {
  const searchForm = document.getElementById('searchForm');
  const searchInput = document.getElementById('searchInput');
  const searchClearBtn = document.getElementById('searchClearBtn');
  const searchSuggestions = document.getElementById('searchSuggestions');
  const suggestionsList = document.getElementById('suggestionsList');

  if (!searchInput || !searchSuggestions || !suggestionsList) return;

  let searchTimeout = null;
  let activeController = null;

  function syncClearBtn() {
    if (!searchClearBtn) return;
    searchClearBtn.classList.toggle('hidden', searchInput.value.trim().length === 0);
  }

  async function fetchSuggestions(query) {
    try {
      if (activeController) activeController.abort();
      activeController = new AbortController();
      const response = await fetch(`/api/search-suggestions/?q=${encodeURIComponent(query)}`, {
        signal: activeController.signal
      });
      if (!response.ok) return [];
      const data = await response.json();
      return Array.isArray(data.suggestions) ? data.suggestions : [];
    } catch (err) {
      if (err.name !== 'AbortError') {
        console.error('Error fetching suggestions:', err);
      }
      return [];
    }
  }

  function renderSuggestions(suggestions) {
    suggestionsList.innerHTML = '';
    if (!suggestions.length) {
      searchSuggestions.classList.add('hidden');
      return;
    }

    suggestions.forEach((suggestion) => {
      const item = document.createElement('div');
      item.className = 'suggestion-item';
      item.setAttribute('role', 'option');

      if (suggestion.thumbnail) {
        const img = document.createElement('img');
        img.src = suggestion.thumbnail;
        img.alt = '';
        img.className = 'suggestion-thumbnail';
        img.addEventListener('error', () => { img.style.display = 'none'; });
        item.appendChild(img);
      }

      const label = document.createElement('span');
      label.className = 'suggestion-text';
      label.textContent = suggestion.title || '';
      item.appendChild(label);

      item.addEventListener('click', () => {
        searchInput.value = suggestion.title || '';
        searchSuggestions.classList.add('hidden');
        if (searchForm) searchForm.submit();
      });

      suggestionsList.appendChild(item);
    });

    searchSuggestions.classList.remove('hidden');
  }

  searchInput.addEventListener('input', () => {
    syncClearBtn();
    const query = searchInput.value.trim();
    clearTimeout(searchTimeout);

    if (query.length < 2) {
      searchSuggestions.classList.add('hidden');
      return;
    }

    searchTimeout = setTimeout(async () => {
      const suggestions = await fetchSuggestions(query);
      renderSuggestions(suggestions);
    }, 300);
  });

  searchInput.addEventListener('focus', () => {
    const query = searchInput.value.trim();
    if (query.length >= 2) {
      clearTimeout(searchTimeout);
      searchTimeout = setTimeout(async () => {
        const suggestions = await fetchSuggestions(query);
        renderSuggestions(suggestions);
      }, 120);
    }
  });

  searchInput.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      searchSuggestions.classList.add('hidden');
    }
  });

  if (searchClearBtn) {
    searchClearBtn.addEventListener('click', () => {
      searchInput.value = '';
      syncClearBtn();
      searchSuggestions.classList.add('hidden');
      searchInput.focus();
    });
  }

  document.addEventListener('click', (e) => {
    if (!e.target.closest('.search-container')) {
      searchSuggestions.classList.add('hidden');
    }
  });

  syncClearBtn();
}

// ── 🎬 Unified In-Page Video Theater Player (FYP + Search Results) ──
const videoPlayerController = (() => {
  let queue = [];
  let activeIndex = -1;
  let bound = false;

  function getEls() {
    return {
      modal: document.getElementById('fypPlayerModal'),
      iframe: document.getElementById('fypPlayerIframe'),
      title: document.getElementById('fypPlayerTitle'),
      subtitle: document.getElementById('fypPlayerSubtitle'),
      badge: document.getElementById('fypPlayerBadge'),
      closeBtn: document.getElementById('fypPlayerCloseBtn'),
      prevBtn: document.getElementById('fypPlayerPrevBtn'),
      nextBtn: document.getElementById('fypPlayerNextBtn'),
      convertBtn: document.getElementById('fypPlayerConvertBtn'),
      youtubeLink: document.getElementById('fypPlayerYoutubeLink'),
      upNextStrip: document.getElementById('fypUpNextStrip'),
      convertForm: document.getElementById('fypGlobalConvertForm'),
      convertVideoId: document.getElementById('fypGlobalVideoId')
    };
  }

  function convertTrack(video) {
    const { convertForm, convertVideoId } = getEls();
    if (!video || !video.video_id || !convertForm || !convertVideoId) return;
    convertVideoId.value = video.video_id;
    const shortTitle = (video.title || 'Christmas Track').slice(0, 26);
    showLoading(`Converting ${shortTitle}…`);
    convertForm.submit();
  }

  function renderQueue() {
    const { upNextStrip } = getEls();
    if (!upNextStrip) return;
    upNextStrip.innerHTML = '';
    queue.forEach((video, idx) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'fyp-upnext-item' + (idx === activeIndex ? ' is-playing' : '');

      const img = document.createElement('img');
      img.src = video.thumbnail;
      img.alt = '';
      img.loading = 'lazy';

      const textWrap = document.createElement('span');
      textWrap.className = 'fyp-upnext-text';

      const t = document.createElement('span');
      t.className = 'fyp-upnext-title';
      t.textContent = (idx === activeIndex ? '▶ ' : '') + video.title;

      const a = document.createElement('span');
      a.className = 'fyp-upnext-artist';
      a.textContent = `${video.artist || 'YouTube'} · ${video.duration || ''}`.replace(/ · $/, '');

      textWrap.appendChild(t);
      textWrap.appendChild(a);
      btn.appendChild(img);
      btn.appendChild(textWrap);
      btn.addEventListener('click', () => openAt(idx));
      upNextStrip.appendChild(btn);
    });
  }

  function openAt(index) {
    const els = getEls();
    if (!els.modal || !els.iframe || !queue[index]) return;
    bindOnce();
    activeIndex = index;
    const video = queue[index];

    const originParam = window.location.origin && window.location.origin.startsWith('http')
      ? `&origin=${encodeURIComponent(window.location.origin)}`
      : '';
    els.iframe.src = `https://www.youtube.com/embed/${encodeURIComponent(video.video_id)}?autoplay=1&rel=0&playsinline=1${originParam}`;
    if (els.youtubeLink) {
      els.youtubeLink.href = `https://www.youtube.com/watch?v=${encodeURIComponent(video.video_id)}`;
    }
    if (els.title) els.title.textContent = video.title;
    if (els.subtitle) {
      els.subtitle.textContent = [video.artist, video.mix_tag, video.duration].filter(Boolean).join(' · ');
    }
    if (els.badge) {
      els.badge.textContent = video.badge || `${video.mood_label || '🎄 Video Preview'}${video.match_score ? ` · ${video.match_score}% Match` : ''}`;
    }

    els.modal.classList.remove('hidden');
    els.modal.setAttribute('aria-hidden', 'false');
    document.body.classList.add('modal-open');
    renderQueue();
  }

  function close() {
    const els = getEls();
    if (!els.modal || els.modal.classList.contains('hidden')) return;
    els.modal.classList.add('hidden');
    els.modal.setAttribute('aria-hidden', 'true');
    if (els.iframe) els.iframe.src = '';

    const anyOtherModal = Object.values(modalRegistry).some((m) => !m.classList.contains('hidden'));
    const annivModal = document.getElementById('anniversaryModal');
    const annivOpen = annivModal && !annivModal.classList.contains('hidden');
    if (!anyOtherModal && !annivOpen) {
      document.body.classList.remove('modal-open');
    }
  }

  function bindOnce() {
    if (bound) return;
    const els = getEls();
    if (!els.modal) return;
    bound = true;

    if (els.closeBtn) els.closeBtn.addEventListener('click', close);
    els.modal.addEventListener('click', (e) => {
      if (e.target === els.modal) close();
    });
    if (els.prevBtn) {
      els.prevBtn.addEventListener('click', () => {
        if (!queue.length) return;
        openAt((activeIndex - 1 + queue.length) % queue.length);
      });
    }
    if (els.nextBtn) {
      els.nextBtn.addEventListener('click', () => {
        if (!queue.length) return;
        openAt((activeIndex + 1) % queue.length);
      });
    }
    if (els.convertBtn) {
      els.convertBtn.addEventListener('click', () => {
        if (queue[activeIndex]) convertTrack(queue[activeIndex]);
      });
    }
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !els.modal.classList.contains('hidden')) close();
    });
  }

  return {
    openList(list, startIndex = 0) {
      queue = list.slice();
      openAt(startIndex);
    },
    convertTrack
  };
})();

function initSearchResultPreviews() {
  const cards = Array.from(document.querySelectorAll('.result-item[data-video-id]'));
  if (!cards.length) return;

  const searchQueue = cards.map((card, i) => ({
    video_id: card.getAttribute('data-video-id') || '',
    title: card.getAttribute('data-title') || 'YouTube Track',
    duration: card.getAttribute('data-duration') || '',
    thumbnail: card.getAttribute('data-thumbnail') || '',
    artist: 'Search Result',
    mix_tag: `Result #${i + 1}`,
    badge: '❄️ Search Result Preview'
  }));

  cards.forEach((card, idx) => {
    const thumb = card.querySelector('.thumbnail.previewable');
    const previewBtn = card.querySelector('.result-preview-btn');

    const triggerPreview = () => videoPlayerController.openList(searchQueue, idx);

    if (thumb) {
      thumb.addEventListener('click', triggerPreview);
      thumb.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          triggerPreview();
        }
      });
    }
    if (previewBtn) {
      previewBtn.addEventListener('click', triggerPreview);
    }
  });
}

// ── 🎧 Spotify-Style Christmas FYP Videos 2026 ─────────
function initChristmasFyp() {
  const rail = document.getElementById('fypVideoRail');
  if (!rail) return;

  const apiUrl = rail.getAttribute('data-api-url') || '/api/christmas-fyp/';
  const moodChips = document.querySelectorAll('.fyp-mood-chip[data-fyp-mood]');
  const shuffleBtn = document.getElementById('fypShuffleBtn');
  const prevRailBtn = document.getElementById('fypPrevRail');
  const nextRailBtn = document.getElementById('fypNextRail');

  let allVideos = [];
  let visibleVideos = [];
  let currentMood = 'all';

  function openFypPlayer(index) {
    videoPlayerController.openList(visibleVideos, index);
  }

  function convertFypTrack(video) {
    videoPlayerController.convertTrack(video);
  }

  function attachFypHoverPreview(thumbWrap, img, video) {
    if (!video.preview_url) return;
    let timer = null;
    let disabled = false;

    const stop = () => {
      if (timer) {
        clearTimeout(timer);
        timer = null;
      }
      if (img.src !== video.thumbnail) img.src = video.thumbnail;
    };

    const start = () => {
      if (disabled) return;
      img.src = video.preview_url;
      if (timer) clearTimeout(timer);
      timer = setTimeout(stop, 3200);
    };

    thumbWrap.addEventListener('mouseenter', start);
    thumbWrap.addEventListener('mouseleave', stop);
    img.addEventListener('error', () => {
      disabled = true;
      stop();
    }, { once: true });
  }

  function renderFypRail() {
    visibleVideos = currentMood === 'all'
      ? allVideos.slice()
      : allVideos.filter((v) => v.mood === currentMood);

    rail.innerHTML = '';

    if (!visibleVideos.length) {
      const empty = document.createElement('p');
      empty.className = 'fyp-empty-msg';
      empty.textContent = '❄️ Loading fresh Christmas 2026 picks for this mood… try All For You or Shuffle Mix!';
      rail.appendChild(empty);
      return;
    }

    visibleVideos.forEach((video, idx) => {
      const card = document.createElement('article');
      card.className = 'fyp-card';

      // Thumbnail + Spotify circular Play FAB
      const thumbWrap = document.createElement('div');
      thumbWrap.className = 'fyp-thumb-wrap';
      thumbWrap.addEventListener('click', () => openFypPlayer(idx));

      const img = document.createElement('img');
      img.className = 'fyp-thumb';
      img.src = video.thumbnail;
      img.alt = video.title;
      img.loading = 'lazy';
      attachFypHoverPreview(thumbWrap, img, video);

      const moodTag = document.createElement('span');
      moodTag.className = 'fyp-mood-tag';
      moodTag.textContent = video.mood_label || '🎄 Holiday';

      const durPill = document.createElement('span');
      durPill.className = 'fyp-duration-pill';
      durPill.textContent = video.duration || '3:30';

      const playFab = document.createElement('button');
      playFab.type = 'button';
      playFab.className = 'fyp-play-fab';
      playFab.setAttribute('aria-label', `Play ${video.title}`);
      playFab.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><polygon points="6,4 20,12 6,20"></polygon></svg>';
      playFab.addEventListener('click', (e) => {
        e.stopPropagation();
        openFypPlayer(idx);
      });

      thumbWrap.appendChild(img);
      thumbWrap.appendChild(moodTag);
      thumbWrap.appendChild(durPill);
      thumbWrap.appendChild(playFab);

      // Card body
      const body = document.createElement('div');
      body.className = 'fyp-body';

      const matchLine = document.createElement('div');
      matchLine.className = 'fyp-match-line';
      const matchScore = document.createElement('span');
      matchScore.textContent = `${video.match_score || 96}% Match`;
      const mixLabel = document.createElement('span');
      mixLabel.className = 'fyp-mix-label';
      mixLabel.textContent = video.mix_tag || 'Christmas 2026';
      matchLine.appendChild(matchScore);
      matchLine.appendChild(mixLabel);

      const titleEl = document.createElement('h3');
      titleEl.className = 'fyp-video-title';
      titleEl.title = video.title;
      titleEl.textContent = video.title;

      const artistEl = document.createElement('p');
      artistEl.className = 'fyp-video-artist';
      artistEl.textContent = video.artist || video.channel || 'Holiday Artist';

      const actions = document.createElement('div');
      actions.className = 'fyp-card-actions';

      const watchBtn = document.createElement('button');
      watchBtn.type = 'button';
      watchBtn.className = 'fyp-watch-btn';
      watchBtn.textContent = '▶ Preview';
      watchBtn.addEventListener('click', () => openFypPlayer(idx));

      const mp3Btn = document.createElement('button');
      mp3Btn.type = 'button';
      mp3Btn.className = 'fyp-mp3-btn';
      mp3Btn.textContent = '🎵 Convert MP3';
      mp3Btn.addEventListener('click', () => convertFypTrack(video));

      actions.appendChild(watchBtn);
      actions.appendChild(mp3Btn);

      body.appendChild(matchLine);
      body.appendChild(titleEl);
      body.appendChild(artistEl);
      body.appendChild(actions);

      card.appendChild(thumbWrap);
      card.appendChild(body);
      rail.appendChild(card);
    });
  }

  async function loadFypVideos(shuffle = false) {
    try {
      const url = shuffle ? `${apiUrl}?mood=all&shuffle=1` : `${apiUrl}?mood=all`;
      const resp = await fetch(url);
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();
      allVideos = Array.isArray(data.videos) ? data.videos : [];
      renderFypRail();
    } catch (err) {
      console.error('Failed to load Christmas FYP videos:', err);
      rail.innerHTML = '<p class="fyp-empty-msg">❄️ Could not reach Christmas FYP right now. Try refreshing in a moment!</p>';
    }
  }

  // Mood filter pills
  moodChips.forEach((chip) => {
    chip.addEventListener('click', () => {
      currentMood = chip.getAttribute('data-fyp-mood') || 'all';
      moodChips.forEach((c) => {
        const active = c === chip;
        c.classList.toggle('active', active);
        c.setAttribute('aria-selected', String(active));
      });
      renderFypRail();
      rail.scrollTo({ left: 0, behavior: 'smooth' });
    });
  });

  // Shuffle button
  if (shuffleBtn) {
    shuffleBtn.addEventListener('click', () => {
      if (allVideos.length > 1) {
        for (let i = allVideos.length - 1; i > 0; i--) {
          const j = Math.floor(Math.random() * (i + 1));
          [allVideos[i], allVideos[j]] = [allVideos[j], allVideos[i]];
        }
        renderFypRail();
        rail.scrollTo({ left: 0, behavior: 'smooth' });
      } else {
        loadFypVideos(true);
      }
    });
  }

  // Horizontal carousel arrows
  if (prevRailBtn) {
    prevRailBtn.addEventListener('click', () => {
      rail.scrollBy({ left: -Math.min(560, rail.clientWidth * 0.8), behavior: 'smooth' });
    });
  }
  if (nextRailBtn) {
    nextRailBtn.addEventListener('click', () => {
      rail.scrollBy({ left: Math.min(560, rail.clientWidth * 0.8), behavior: 'smooth' });
    });
  }

  // Fetch Christmas FYP videos asynchronously so homepage renders immediately
  loadFypVideos(false);
}

// ── DOM Ready Bootstrapping ────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  initHomeSnowfall();
  initThumbnailPreviews();
  initSearchUX();
  initSearchResultPreviews();
  initChristmasFyp();

  // Register Modals
  document.querySelectorAll('.modal[id]').forEach((modal) => {
    modalRegistry[modal.id] = modal;
  });

  // Initialize 1st Anniversary Cake & Letter Popup (defers cookie banner until closed)
  initAnniversaryPopup();

  document.querySelectorAll('[data-modal-target]').forEach((btn) => {
    btn.addEventListener('click', (e) => {
      const targetId = e.currentTarget.getAttribute('data-modal-target');
      openModalById(targetId);
    });
  });

  document.querySelectorAll('[data-close-modal]').forEach((btn) => {
    btn.addEventListener('click', () => closeModal(btn.closest('.modal')));
  });

  Object.values(modalRegistry).forEach((modal) => {
    modal.addEventListener('click', (event) => {
      if (event.target === modal) closeModal(modal);
    });
  });

  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') {
      const openModal = Object.values(modalRegistry).find((m) => !m.classList.contains('hidden'));
      if (openModal) closeModal(openModal);
    }
  });

  // Safe Form Loading Overlay Binding (fires ONLY on valid submit!)
  document.querySelectorAll('form[data-loading-msg]').forEach((form) => {
    form.addEventListener('submit', () => {
      const msg = form.getAttribute('data-loading-msg') || 'Preparing your Christmas audio…';
      showLoading(msg);
    });
  });

  // Bind all 3 Upload Drop Zones
  bindDropZone({
    dropAreaId: 'fileDropArea',
    inputId: 'videoFile',
    infoId: 'fileInfo',
    nameId: 'fileName',
    sizeId: 'fileSize',
    maxMB: 100,
    regex: /\.(mp4|avi|mov|mkv|wmv|flv|3gp|webm)$/i,
    errorFormatMsg: 'Unsupported video format! Please use MP4, AVI, MOV, MKV, WMV, FLV, 3GP, or WEBM.'
  });

  bindDropZone({
    dropAreaId: 'audioDropArea',
    inputId: 'audioFile',
    infoId: 'audioFileInfo',
    nameId: 'audioFileName',
    sizeId: 'audioFileSize',
    statusId: 'musicVideoStatus',
    maxMB: 50,
    regex: /\.(mp3|wav|m4a|flac|ogg|aac)$/i,
    errorFormatMsg: 'Unsupported audio format! Use MP3, WAV, M4A, FLAC, OGG, or AAC.',
    readyMsg: '🎄 Audio ready! Click Find Official Video to start.'
  });

  bindDropZone({
    dropAreaId: 'bitrateDropArea',
    inputId: 'bitrateAudioFile',
    infoId: 'bitrateFileInfo',
    nameId: 'bitrateFileName',
    sizeId: 'bitrateFileSize',
    statusId: 'bitrateStatus',
    maxMB: 50,
    regex: /\.(mp3|wav|m4a|flac|ogg|aac)$/i,
    errorFormatMsg: 'Unsupported audio format! Use MP3, WAV, M4A, FLAC, OGG, or AAC.',
    readyMsg: '🎄 Audio loaded! Choose your target quality and click Convert.'
  });
});

// Expose globally for inline tab handlers
window.switchTab = switchTab;
window.showLoading = showLoading;
window.hideLoading = hideLoading;
