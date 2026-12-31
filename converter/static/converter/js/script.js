/**
 * HimigTube New Year 2027 — Main Frontend Controller
 * Handles tabs, search suggestions, FYP mood feed, preview modal,
 * accessible modals, toast notifications, and the date-gated New Year 2027 popup.
 */
(function () {
    'use strict';

    function qs(sel, root) {
        return (root || document).querySelector(sel);
    }

    function qsa(sel, root) {
        return Array.prototype.slice.call((root || document).querySelectorAll(sel));
    }

    function showToast(message, type) {
        const stack = qs('#toastStack');
        if (!stack || !message) return;

        const toast = document.createElement('div');
        toast.className = 'toast toast-' + (type || 'info');
        toast.setAttribute('role', 'status');
        toast.textContent = message;
        stack.appendChild(toast);

        window.setTimeout(function () {
            toast.classList.add('is-leaving');
            window.setTimeout(function () {
                if (toast.parentNode) toast.parentNode.removeChild(toast);
            }, 220);
        }, 3800);
    }

    /* ------------------------------------------------------------------
       Mobile Navigation Drawer
       ------------------------------------------------------------------ */
    function initMobileNav() {
        const toggleBtn = qs('#mobileMenuBtn');
        const mobileNav = qs('#mobileNav');
        if (!toggleBtn || !mobileNav) return;

        toggleBtn.addEventListener('click', function () {
            const expanded = toggleBtn.getAttribute('aria-expanded') === 'true';
            toggleBtn.setAttribute('aria-expanded', String(!expanded));
            mobileNav.hidden = expanded;
            mobileNav.classList.toggle('is-open', !expanded);
        });

        qsa('a, button', mobileNav).forEach(function (el) {
            el.addEventListener('click', function () {
                toggleBtn.setAttribute('aria-expanded', 'false');
                mobileNav.hidden = true;
                mobileNav.classList.remove('is-open');
            });
        });
    }

    /* ------------------------------------------------------------------
       Converter Tabs (4 tools)
       ------------------------------------------------------------------ */
    function initTabs() {
        const tabs = qsa('[data-tab-target]');
        const panels = qsa('[data-tab-panel]');
        if (!tabs.length || !panels.length) return;

        function activate(targetId) {
            tabs.forEach(function (btn) {
                const active = btn.getAttribute('data-tab-target') === targetId;
                btn.classList.toggle('is-active', active);
                btn.setAttribute('aria-selected', String(active));
            });
            panels.forEach(function (panel) {
                const active = panel.getAttribute('data-tab-panel') === targetId;
                panel.hidden = !active;
                panel.classList.toggle('is-active', active);
            });
        }

        tabs.forEach(function (btn) {
            btn.addEventListener('click', function () {
                activate(btn.getAttribute('data-tab-target'));
            });
        });
    }

    /* ------------------------------------------------------------------
       Search Suggestions & Form Feedback
       ------------------------------------------------------------------ */
    function initSearch() {
        const input = qs('#searchQueryInput');
        const box = qs('#searchSuggestions');
        const form = qs('#searchForm');
        if (!input || !box) return;

        let debounceTimer = null;
        let controller = null;

        function hideBox() {
            box.hidden = true;
            box.innerHTML = '';
        }

        function renderSuggestions(items) {
            if (!items || !items.length) {
                hideBox();
                return;
            }
            box.innerHTML = '';
            items.forEach(function (text) {
                const itemBtn = document.createElement('button');
                itemBtn.type = 'button';
                itemBtn.className = 'suggestion-item';
                itemBtn.textContent = text;
                itemBtn.addEventListener('click', function () {
                    input.value = text;
                    hideBox();
                    if (form) form.submit();
                });
                box.appendChild(itemBtn);
            });
            box.hidden = false;
        }

        input.addEventListener('input', function () {
            const val = input.value.trim();
            if (debounceTimer) window.clearTimeout(debounceTimer);
            if (val.length < 2 || /^https?:\/\//i.test(val)) {
                hideBox();
                return;
            }
            debounceTimer = window.setTimeout(function () {
                if (controller) controller.abort();
                controller = new AbortController();
                const endpoint = input.getAttribute('data-suggest-url') || '/api/suggestions/';
                fetch(endpoint + '?q=' + encodeURIComponent(val), { signal: controller.signal })
                    .then(function (r) { return r.json(); })
                    .then(function (data) {
                        renderSuggestions(data.suggestions || []);
                    })
                    .catch(function () {});
            }, 220);
        });

        document.addEventListener('click', function (e) {
            if (!box.contains(e.target) && e.target !== input) {
                hideBox();
            }
        });
    }

    /* ------------------------------------------------------------------
       Preview Modal (Embedded YouTube Player with Safe Fallback)
       ------------------------------------------------------------------ */
    function initPreviewModal() {
        const modal = qs('#previewModal');
        const frame = qs('#previewIframe');
        const titleEl = qs('#previewTitle');
        const ytLink = qs('#previewExternalLink');
        if (!modal || !frame) return;

        function openPreview(videoId, title) {
            if (!videoId) return;
            if (titleEl) titleEl.textContent = title || 'Track Preview';
            if (ytLink) ytLink.href = 'https://www.youtube.com/watch?v=' + encodeURIComponent(videoId);
            frame.src = 'https://www.youtube-nocookie.com/embed/' + encodeURIComponent(videoId) + '?autoplay=1&rel=0';
            modal.hidden = false;
            modal.classList.add('is-open');
            document.body.style.overflow = 'hidden';
        }

        function closePreview() {
            modal.classList.remove('is-open');
            modal.hidden = true;
            frame.src = '';
            document.body.style.overflow = '';
        }

        document.addEventListener('click', function (e) {
            const trigger = e.target.closest('[data-preview-id]');
            if (trigger) {
                openPreview(
                    trigger.getAttribute('data-preview-id'),
                    trigger.getAttribute('data-preview-title')
                );
                return;
            }
            if (e.target === modal || e.target.closest('[data-close-modal="previewModal"]')) {
                closePreview();
            }
        });

        document.addEventListener('keydown', function (e) {
            if (e.key === 'Escape' && !modal.hidden) {
                closePreview();
            }
        });
    }

    /* ------------------------------------------------------------------
       Generic Info Modals (About, Privacy, Terms)
       ------------------------------------------------------------------ */
    function initInfoModals() {
        document.addEventListener('click', function (e) {
            const opener = e.target.closest('[data-open-modal]');
            if (opener) {
                const targetId = opener.getAttribute('data-open-modal');
                const modal = qs('#' + targetId);
                if (modal) {
                    qsa('.ny-modal-backdrop.is-open').forEach(function (m) {
                        m.classList.remove('is-open');
                        m.hidden = true;
                    });
                    modal.hidden = false;
                    modal.classList.add('is-open');
                    document.body.style.overflow = 'hidden';
                }
                return;
            }

            const closer = e.target.closest('[data-close-modal]');
            if (closer) {
                const targetId = closer.getAttribute('data-close-modal');
                const modal = qs('#' + targetId);
                if (modal) {
                    modal.classList.remove('is-open');
                    modal.hidden = true;
                    document.body.style.overflow = '';
                }
                return;
            }

            if (e.target.classList && e.target.classList.contains('ny-modal-backdrop')) {
                e.target.classList.remove('is-open');
                e.target.hidden = true;
                document.body.style.overflow = '';
            }
        });

        document.addEventListener('keydown', function (e) {
            if (e.key === 'Escape') {
                qsa('.ny-modal-backdrop.is-open').forEach(function (m) {
                    m.classList.remove('is-open');
                    m.hidden = true;
                    document.body.style.overflow = '';
                });
            }
        });
    }

    /* ------------------------------------------------------------------
       For You (FYP) New Year 2027 Dynamic Shelf
       ------------------------------------------------------------------ */
    function initFypFeed() {
        const rail = qs('#fypVideoRail');
        const refreshBtn = qs('#fypRefreshBtn');
        const moodButtons = qsa('[data-fyp-mood]');
        if (!rail) return;

        const endpoint = rail.getAttribute('data-fyp-url') || '/api/fyp/';
        const processUrl = rail.getAttribute('data-process-url') || '/process/';
        let currentMood = 'party';

        function buildCard(track) {
            const card = document.createElement('article');
            card.className = 'media-card';

            const thumbWrap = document.createElement('div');
            thumbWrap.className = 'media-thumb-wrap';

            const img = document.createElement('img');
            img.className = 'media-thumb';
            img.loading = 'lazy';
            img.alt = track.title || 'Track thumbnail';
            img.src = track.thumbnail || ('https://i.ytimg.com/vi/' + encodeURIComponent(track.id) + '/hqdefault.jpg');
            thumbWrap.appendChild(img);

            if (track.duration) {
                const dur = document.createElement('span');
                dur.className = 'media-duration';
                dur.textContent = track.duration;
                thumbWrap.appendChild(dur);
            }

            const body = document.createElement('div');
            body.className = 'media-body';

            const title = document.createElement('h3');
            title.className = 'media-title';
            title.textContent = track.title || 'Untitled Track';

            const meta = document.createElement('p');
            meta.className = 'media-meta';
            meta.textContent = track.channel || 'HimigTube Pick';

            const actions = document.createElement('div');
            actions.className = 'media-actions';

            const convertForm = document.createElement('form');
            convertForm.method = 'POST';
            convertForm.action = processUrl;
            convertForm.className = 'inline-convert-form';

            const csrfTokenEl = qs('input[name="csrfmiddlewaretoken"]');
            if (csrfTokenEl) {
                const csrfInput = document.createElement('input');
                csrfInput.type = 'hidden';
                csrfInput.name = 'csrfmiddlewaretoken';
                csrfInput.value = csrfTokenEl.value;
                convertForm.appendChild(csrfInput);
            }

            [
                ['video_id', track.id || ''],
                ['title', track.title || 'Audio'],
                ['thumbnail', track.thumbnail || '']
            ].forEach(function (pair) {
                const hidden = document.createElement('input');
                hidden.type = 'hidden';
                hidden.name = pair[0];
                hidden.value = pair[1];
                convertForm.appendChild(hidden);
            });

            const convertBtn = document.createElement('button');
            convertBtn.type = 'submit';
            convertBtn.className = 'btn-convert';
            convertBtn.textContent = 'Convert MP3';
            convertForm.appendChild(convertBtn);

            const previewBtn = document.createElement('button');
            previewBtn.type = 'button';
            previewBtn.className = 'btn-preview';
            previewBtn.setAttribute('data-preview-id', track.id);
            previewBtn.setAttribute('data-preview-title', track.title || 'Track Preview');
            previewBtn.textContent = 'Preview';

            actions.appendChild(convertForm);
            actions.appendChild(previewBtn);

            body.appendChild(title);
            body.appendChild(meta);
            body.appendChild(actions);

            card.appendChild(thumbWrap);
            card.appendChild(body);
            return card;
        }

        function loadMood(mood) {
            currentMood = mood || 'party';
            moodButtons.forEach(function (b) {
                b.classList.toggle('is-active', b.getAttribute('data-fyp-mood') === currentMood);
            });
            rail.innerHTML = '<div class="fyp-skeleton">Loading New Year 2027 picks...</div>';

            fetch(endpoint + '?mood=' + encodeURIComponent(currentMood))
                .then(function (r) { return r.json(); })
                .then(function (data) {
                    const items = data.videos || [];
                    rail.innerHTML = '';
                    if (!items.length) {
                        rail.innerHTML = '<p class="empty-note">Walang nahanap na tugtugin ngayon. Pindutin ang Refresh.</p>';
                        return;
                    }
                    items.forEach(function (item) {
                        rail.appendChild(buildCard(item));
                    });
                })
                .catch(function () {
                    rail.innerHTML = '<p class="empty-note">Hindi ma-load ang FYP feed ngayon.</p>';
                });
        }

        moodButtons.forEach(function (btn) {
            btn.addEventListener('click', function () {
                loadMood(btn.getAttribute('data-fyp-mood'));
            });
        });

        if (refreshBtn) {
            refreshBtn.addEventListener('click', function () {
                loadMood(currentMood);
            });
        }

        loadMood(currentMood);
    }

    /* ------------------------------------------------------------------
       Date-Gated New Year 2027 Greeting Popup
       Never displays before Jan 1, 2027 00:00:00 Asia/Manila (data-start-ms).
       Displays once per browser using localStorage.
       ------------------------------------------------------------------ */
    function initNewYearPopup() {
        const popup = qs('#newYearPopup');
        if (!popup) return;

        const startMs = Number(popup.getAttribute('data-start-ms') || '0');
        const endMs = Number(popup.getAttribute('data-end-ms') || '0');
        const serverNowMs = Number(popup.getAttribute('data-server-now-ms') || '0');
        const storageKey = popup.getAttribute('data-storage-key') || 'himigtube_new_year_2027_greeting_seen';
        const effectiveNowMs = Math.max(Date.now(), serverNowMs);

        let fireworks = null;
        const canvas = qs('#popupFireworksCanvas', popup);

        function openPopup() {
            popup.hidden = false;
            popup.classList.add('is-open');
            const celebrateBtn = qs('#celebrate2027Btn', popup);
            if (celebrateBtn) {
                window.setTimeout(function () { celebrateBtn.focus(); }, 60);
            }
            if (canvas && window.HimigFireworks) {
                fireworks = window.HimigFireworks.create(canvas, {
                    durationMs: 12000,
                    maxParticles: 240,
                    burstIntervalMs: 620,
                });
                fireworks.start();
            }
        }

        function closePopup() {
            popup.classList.remove('is-open');
            popup.hidden = true;
            if (fireworks) {
                fireworks.stop(true);
            }
            if (startMs && effectiveNowMs >= startMs) {
                try {
                    window.localStorage.setItem(storageKey, '1');
                } catch (err) {
                    // Ignore storage errors
                }
            }
        }

        qsa('[data-close-new-year]', popup).forEach(function (btn) {
            btn.addEventListener('click', closePopup);
        });

        popup.addEventListener('click', function (e) {
            if (e.target === popup) {
                closePopup();
            }
        });

        document.addEventListener('keydown', function (e) {
            if (e.key === 'Escape' && !popup.hidden) {
                closePopup();
            }
        });

        if (!startMs || effectiveNowMs < startMs) {
            return;
        }
        if (endMs && effectiveNowMs > endMs) {
            return;
        }

        try {
            if (window.localStorage.getItem(storageKey) === '1') {
                return;
            }
        } catch (err) {
            // Storage blocked; fail gracefully without breaking app
        }

        window.setTimeout(openPopup, 550);
    }

    /* ------------------------------------------------------------------
       Upload Validation Feedback
       ------------------------------------------------------------------ */
    function initUploadForms() {
        qsa('form[data-upload-form]').forEach(function (form) {
            form.addEventListener('submit', function () {
                const submitBtn = qs('button[type="submit"]', form);
                if (submitBtn) {
                    submitBtn.disabled = true;
                    submitBtn.textContent = 'Processing...';
                }
                showToast('Nire-ready na ang iyong file...', 'info');
            });
        });
    }

    function initHomeFireworks() {
        const canvas = qs('#homeFireworksCanvas');
        if (!canvas || !window.HimigFireworks) return;
        const fw = window.HimigFireworks.create(canvas, {
            durationMs: 0,
            maxParticles: 240,
            burstIntervalMs: 560,
            sparkleDensity: 1.35,
        });
        fw.start();

        const heroPill = qs('.hero-pill');
        if (heroPill) {
            heroPill.style.cursor = 'pointer';
            heroPill.addEventListener('click', function () {
                fw.start();
            });
        }
    }

    document.addEventListener('DOMContentLoaded', function () {
        initHomeFireworks();
        initMobileNav();
        initTabs();
        initSearch();
        initPreviewModal();
        initInfoModals();
        initFypFeed();
        initNewYearPopup();
        initUploadForms();
    });
})();
