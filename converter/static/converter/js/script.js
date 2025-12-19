// 🎵 HimigTube JavaScript Functions
// Main functionality for HimigTube v1.53 - Christmas Edition with 4 Features

// 📜 Modal Script
const modalRegistry = {};

function openModalById(id) {
  const modal = modalRegistry[id];
  if (!modal) return;
  Object.entries(modalRegistry).forEach(([key, entry]) => {
    if (key !== id) closeModal(entry);
  });
  modal.classList.remove("hidden");
  modal.setAttribute("aria-hidden", "false");
  document.body.classList.add("modal-open");
}

function closeModal(modal) {
  if (!modal || modal.classList.contains("hidden")) return;
  modal.classList.add("hidden");
  modal.setAttribute("aria-hidden", "true");
  if (!Object.values(modalRegistry).some(m => !m.classList.contains("hidden"))) {
    document.body.classList.remove("modal-open");
  }
}

function initThumbnailPreviews() {
  const previewCards = document.querySelectorAll('.thumbnail.previewable');

  previewCards.forEach(card => {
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
      if (card.classList.contains('is-previewing')) return;
      card.classList.add('is-previewing');
      img.setAttribute('src', previewUrl);

      if (previewTimer) clearTimeout(previewTimer);
      previewTimer = setTimeout(() => {
        stopPreview();
        if (card.matches(':hover')) {
          setTimeout(startPreview, 300);
        }
      }, 3000);
    };

    card.addEventListener('mouseenter', startPreview);
    card.addEventListener('focus', startPreview);
    card.addEventListener('mousemove', () => {
      if (!card.classList.contains('is-previewing')) startPreview();
    });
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

document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".modal[id]").forEach(modal => {
    modalRegistry[modal.id] = modal;
  });

  // Button triggers
  document.querySelectorAll("[data-modal-target]").forEach(btn => {
    btn.addEventListener("click", (e) => {
      const targetId = e.currentTarget.getAttribute("data-modal-target");
      openModalById(targetId);
    });
  });

  // Close buttons
  document.querySelectorAll("[data-close-modal]").forEach(btn => {
    btn.addEventListener("click", () => {
      const parentModal = btn.closest(".modal");
      closeModal(parentModal);
    });
  });

  // Click outside closes
  Object.values(modalRegistry).forEach(modal => {
    modal.addEventListener("click", (event) => {
      if (event.target === modal) {
        closeModal(modal);
      }
    });
  });

  // ESC closes top modal
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      const openModal = Object.values(modalRegistry).find(m => !m.classList.contains("hidden"));
      if (openModal) closeModal(openModal);
    }
  });

  initThumbnailPreviews();
});

// 🍪 Cookie Banner Logic
const cookieBanner = document.getElementById("cookieBanner");
const acceptBtn = document.getElementById("acceptCookies");
const declineBtn = document.getElementById("declineCookies");

function checkCookieConsent() {
  const consent = localStorage.getItem('himigtube_cookie_consent');
  if (!consent) {
    setTimeout(() => {
      cookieBanner.classList.remove("hidden");
      cookieBanner.classList.add("animate-slide-up");
    }, 2000);
  }
}

if (acceptBtn) {
  acceptBtn.onclick = () => {
    localStorage.setItem('himigtube_cookie_consent', 'accepted');
    cookieBanner.classList.add("animate-fade-out");
    setTimeout(() => cookieBanner.classList.add("hidden"), 300);
  };
}

if (declineBtn) {
  declineBtn.onclick = () => {
    localStorage.setItem('himigtube_cookie_consent', 'declined');
    cookieBanner.classList.add("animate-fade-out");
    setTimeout(() => cookieBanner.classList.add("hidden"), 300);
  };
}

document.addEventListener('DOMContentLoaded', checkCookieConsent);

// 🎛️ Tab Switching Logic - Updated for 4 features!
function switchTab(tabType) {
  const tabInfo = {
    youtube: { tab: 'youtubeTab', section: 'youtubeSection' },
    video: { tab: 'videoTab', section: 'videoSection' },
    musicvideo: { tab: 'musicvideoTab', section: 'musicvideoSection' },
    bitrate: { tab: 'bitrateTab', section: 'bitrateSection' }
  };

  // Remove active from all tabs and sections
  Object.values(tabInfo).forEach(({ tab, section }) => {
    const tabEl = document.getElementById(tab);
    const sectionEl = document.getElementById(section);
    if (tabEl) tabEl.classList.remove('active');
    if (sectionEl) sectionEl.classList.remove('active');
  });

  // Activate selected tab
  const selected = tabInfo[tabType];
  if (selected) {
    const tabEl = document.getElementById(selected.tab);
    const sectionEl = document.getElementById(selected.section);
    if (tabEl) tabEl.classList.add('active');
    if (sectionEl) sectionEl.classList.add('active');
  }
}

// 📁 Video File Upload Logic
const fileDropArea = document.getElementById('fileDropArea');
const videoFileInput = document.getElementById('videoFile');
const fileInfo = document.getElementById('fileInfo');
const fileName = document.getElementById('fileName');
const fileSize = document.getElementById('fileSize');
const featureProgressControllers = {};

if (fileDropArea) {
  fileDropArea.addEventListener('dragover', (e) => {
    e.preventDefault();
    fileDropArea.classList.add('drag-over');
  });

  fileDropArea.addEventListener('dragleave', () => {
    fileDropArea.classList.remove('drag-over');
  });

  fileDropArea.addEventListener('drop', (e) => {
    e.preventDefault();
    fileDropArea.classList.remove('drag-over');
    const files = e.dataTransfer.files;
    if (files.length > 0) handleFileSelect(files[0]);
  });
}

if (videoFileInput) {
  videoFileInput.addEventListener('change', (e) => {
    if (e.target.files.length > 0) handleFileSelect(e.target.files[0]);
  });
}

function handleFileSelect(file) {
  const maxSize = 100 * 1024 * 1024; // 100MB
  if (file.size > maxSize) {
    alert('File size too large! Maximum size is 100MB.');
    return;
  }

  const allowedTypes = ['video/mp4', 'video/avi', 'video/mov', 'video/mkv', 'video/wmv', 'video/flv', 'video/3gp', 'video/webm'];
  if (!allowedTypes.includes(file.type) && !file.name.match(/\.(mp4|avi|mov|mkv|wmv|flv|3gp|webm)$/i)) {
    alert('Unsupported file format! Please use MP4, AVI, MOV, MKV, WMV, FLV, 3GP, or WEBM.');
    return;
  }

  fileName.textContent = file.name;
  fileSize.textContent = formatFileSize(file.size);
  fileInfo.style.display = 'block';

  const dt = new DataTransfer();
  dt.items.add(file);
  videoFileInput.files = dt.files;
}

// 🎵 Audio File Upload for Music to Video
const audioFile = document.getElementById('audioFile');
const audioFileInfo = document.getElementById('audioFileInfo');
const audioFileName = document.getElementById('audioFileName');
const audioFileSize = document.getElementById('audioFileSize');

if (audioFile) {
  audioFile.addEventListener('change', (e) => {
    if (e.target.files.length > 0) handleAudioFileSelect(e.target.files[0], 'audio');
  });
}

// 🎚️ Audio File Upload for Bitrate Changer
const bitrateAudioFile = document.getElementById('bitrateAudioFile');
const bitrateFileInfo = document.getElementById('bitrateFileInfo');
const bitrateFileName = document.getElementById('bitrateFileName');
const bitrateFileSize = document.getElementById('bitrateFileSize');

if (bitrateAudioFile) {
  bitrateAudioFile.addEventListener('change', (e) => {
    if (e.target.files.length > 0) handleAudioFileSelect(e.target.files[0], 'bitrate');
  });
}

function handleAudioFileSelect(file, type) {
  const maxSize = 50 * 1024 * 1024; // 50MB for audio
  if (file.size > maxSize) {
    alert('File size too large! Maximum size is 50MB for audio files.');
    return;
  }

  const allowedFormats = /\.(mp3|wav|m4a|flac|ogg|aac)$/i;
  if (!file.name.match(allowedFormats)) {
    alert('Unsupported audio format! Use MP3, WAV, M4A, FLAC, OGG, or AAC.');
    return;
  }

  // Update correct file info display based on type
  if (type === 'audio') {
    audioFileName.textContent = file.name;
    audioFileSize.textContent = formatFileSize(file.size);
    audioFileInfo.style.display = 'block';
    featureProgressControllers.musicvideo?.reset({
      hide: true,
      message: 'Audio ready! Click Find Video to start '
    });
  } else if (type === 'bitrate') {
    bitrateFileName.textContent = file.name;
    bitrateFileSize.textContent = formatFileSize(file.size);
    bitrateFileInfo.style.display = 'block';
    featureProgressControllers.bitrate?.reset({
      hide: true,
      message: 'Audio loaded. Ready when you are '
    });
  }
}

// 📏 File Size Formatter
function formatFileSize(bytes) {
  if (bytes === 0) return '0 Bytes';
  const k = 1024;
  const sizes = ['Bytes', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// ⏳ Loading Spinner
function showLoading(message = "Converting audio format…") {
  document.getElementById("loading").classList.remove("hidden");
  document.querySelector(".loading-comment").innerText = ` ${message}`;
}

// 🔍 Search Suggestions
let searchTimeout;
const searchInput = document.getElementById('searchInput');
const searchSuggestions = document.getElementById('searchSuggestions');
const suggestionsList = document.getElementById('suggestionsList');

async function fetchSuggestions(query) {
  try {
    const response = await fetch(`/api/search-suggestions/?q=${encodeURIComponent(query)}`);
    const data = await response.json();
    return data.suggestions || [];
  } catch (error) {
    console.error('Error fetching suggestions:', error);
    return [];
  }
}

function displaySuggestions(suggestions) {
  suggestionsList.innerHTML = '';

  if (suggestions.length === 0) {
    searchSuggestions.classList.add('hidden');
    return;
  }

  suggestions.forEach(suggestion => {
    const item = document.createElement('div');
    item.className = 'suggestion-item';
    item.innerHTML = `
      <img src="${suggestion.thumbnail}" alt="Thumbnail" class="suggestion-thumbnail" onerror="this.style.display='none'">
      <span class="suggestion-text">${suggestion.title}</span>
    `;

    item.addEventListener('click', () => {
      searchInput.value = suggestion.title;
      searchSuggestions.classList.add('hidden');
      document.getElementById('searchForm').submit();
    });

    suggestionsList.appendChild(item);
  });

  searchSuggestions.classList.remove('hidden');
}

if (searchInput) {
  searchInput.addEventListener('input', function () {
    const query = this.value.trim();
    clearTimeout(searchTimeout);

    if (query.length < 2) {
      searchSuggestions.classList.add('hidden');
      return;
    }

    searchTimeout = setTimeout(async () => {
      const suggestions = await fetchSuggestions(query);
      displaySuggestions(suggestions);
    }, 300);
  });

  searchInput.addEventListener('focus', function () {
    if (this.value.trim().length >= 2) {
      const query = this.value.trim();
      setTimeout(async () => {
        const suggestions = await fetchSuggestions(query);
        displaySuggestions(suggestions);
      }, 100);
    }
  });
}

document.addEventListener('click', function (e) {
  if (!e.target.closest('.search-container')) {
    searchSuggestions.classList.add('hidden');
  }
});

// Make functions globally available
window.switchTab = switchTab;
window.showLoading = showLoading;

