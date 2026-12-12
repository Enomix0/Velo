const APP_VERSION = "2.4.2";
const GITHUB_REPO = "Enomix0/Velo";
const IS_NATIVE_OFFLINE = Boolean(
  window.VeloAndroid && typeof window.VeloAndroid.inspectUrl === "function"
);

const SOCIAL_ICONS = {
  instagram: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="2" width="20" height="20" rx="5" ry="5"></rect><path d="M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z"></path><line x1="17.5" y1="6.5" x2="17.51" y2="6.5"></line></svg>`,
  facebook: `<svg viewBox="0 0 24 24" fill="currentColor"><path d="M18 2h-3a5 5 0 0 0-5 5v3H7v4h3v8h4v-8h3l1-4h-4V7a1 1 0 0 1 1-1h3z"></path></svg>`,
  github: `<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 .5C5.65.5.5 5.65.5 12c0 5.08 3.29 9.39 7.86 10.91.58.11.79-.25.79-.56 0-.28-.01-1.02-.02-2-3.2.7-3.88-1.54-3.88-1.54-.52-1.33-1.28-1.69-1.28-1.69-1.05-.72.08-.7.08-.7 1.16.08 1.77 1.19 1.77 1.19 1.03 1.76 2.7 1.25 3.36.96.1-.75.4-1.25.73-1.54-2.55-.29-5.24-1.28-5.24-5.69 0-1.26.45-2.29 1.19-3.09-.12-.29-.52-1.46.11-3.05 0 0 .97-.31 3.18 1.18a11.1 11.1 0 0 1 5.79 0c2.21-1.49 3.18-1.18 3.18-1.18.63 1.59.23 2.76.11 3.05.74.8 1.19 1.83 1.19 3.09 0 4.42-2.69 5.39-5.26 5.68.41.36.78 1.06.78 2.14 0 1.55-.01 2.8-.01 3.18 0 .31.21.67.8.56A11.51 11.51 0 0 0 23.5 12C23.5 5.65 18.35.5 12 .5z"></path></svg>`,
};

// Edit your developer name & social links here anytime:
const DEVELOPER_INFO = {
  name: "Khalid Mohamed",
  socials: [
    { key: "instagram", label: "Instagram", url: "https://www.instagram.com/kh.l4398?gwpx=OWlnaTF0emdkZWt3" },
    { key: "facebook", label: "Facebook", url: "https://www.facebook.com/share/1CWMh9sMyG/" },
    { key: "github", label: "GitHub", url: "https://github.com/Enomix0" },
  ],
};

function getClientId() {
  let cid = localStorage.getItem("velo_client_id");
  if (!cid) {
    cid = (crypto.randomUUID ? crypto.randomUUID() : Math.random().toString(36).slice(2) + Date.now().toString(36));
    localStorage.setItem("velo_client_id", cid);
  }
  return cid;
}

const CLIENT_ID = getClientId();

const I18N = {
  ar: {
    tagline: "بدون إعلانات • أعلى جودة",
    androidAppBtn: "تطبيق الموبايل",
    apkModalTitle: "تطبيق Velo للموبايل",
    tabAndroid: "أندرويد (APK)",
    tabIos: "آيفون (iOS)",
    iosStep1Title: "1. تثبيت Velo على شاشة الآيفون (Safari)",
    iosStep1Desc: "افتح هذا الموقع في متصفح Safari ← اضغط زر المشاركة (⬆️) أسفل الشاشة ← اختر \"إضافة إلى الشاشة الرئيسية / Add to Home Screen\" ← \"إضافة\".",
    iosStep2Title: "2. تفعيل المشاركة السريعة (Share من أي تطبيق)",
    iosStep2Desc: "افتح تطبيق \"الاختصارات / Shortcuts\" ← اضغط (+) ← سمّه Velo ← فعّل \"إظهار في ورقة المشاركة\" ← أضف إجراء (URL) والصق الرابط التالي ثم متغير Shortcut Input ← ثم أضف إجراء (Open URLs):",
    apkSizeLabel: "الحجم",
    apkReqLabel: "النظام",
    apkPriceLabel: "السعر",
    apkFree: "مجاني 100%",
    apkFeat1: "يعمل بشكل مستقل بالكامل على موبايلك بدون الحاجة لسيرفر.",
    apkFeat2: "يدعم قائمة المشاركة (Share) من تيك توك، إنستجرام، فيسبوك ويوتيوب.",
    apkFeat3: "يحفظ الفيديوهات والصور مباشرة في الاستوديو (Download/Velo) بدون إعلانات.",
    apkFeat4: "تحديثات تلقائية داخل التطبيق عند صدور أي نسخة جديدة.",
    apkDownloadNow: "تنزيل Velo.apk الآن",
    settingsBtn: "الإعدادات",
    phoneBtn: "الموبايل",
    aboutBtn: "حول",
    developedBy: "تطوير وتصميم Velo",
    aboutTitle: "عن Velo والتحديثات",
    aboutDesc: "تطبيق مجاني 100% وبدون أي إعلانات لتحميل الفيديوهات والصوت والصور وقوائم التشغيل بأعلى جودة.",
    updateIdle: "اضغط للتحقق من وجود إصدار أحدث",
    checkingUpdates: "جاري البحث عن تحديثات...",
    upToDate: "أنت تستخدم أحدث إصدار بالفعل!",
    updateAvailable: (v) => `يتوفر إصدار جديد: ${v}`,
    updateCheckError: "تعذر التحقق من التحديثات حاليًا.",
    checkUpdates: "البحث عن تحديثات",
    downloadNewVersion: "تحميل التحديث",
    contactDev: "تواصل مع المطور",
    igLoginBtn: "تسجيل الدخول لإنستجرام (لفتح الريلز)",
    igLoginHint: "إنستجرام يطلب تسجيل الدخول لتحميل هذا الفيديو.",
    settingsTitle: "إعدادات Velo",
    saveFolderLabel: "مجلد حفظ الملفات (على الجهاز)",
    browse: "استعراض",
    autoCleanupTitle: "مسح النسخة المؤقتة تلقائيًا",
    autoCleanupDesc: "يمسح الملف من مجلد Velo بعد ما المتصفح أو IDM ينزله عشان ما ياخدش مساحة مرتين.",
    saveSettings: "حفظ الإعدادات",
    settingsSaved: "تم حفظ الإعدادات!",
    selectAll: "تحديد / إلغاء الكل",
    playlistCountLabel: (n) => `قائمة تشغيل (${n} فيديو) — اختر الفيديوهات:`,
    downloadSelected: (n) => `تحميل المحدد (${n})`,
    cleanedBadge: "تم الحفظ على جهازك",
    clipboardFound: "تم اكتشاف رابط في الحافظة:",
    clipboardUse: "فحص الرابط",
    heroTitle: "حمّل أي فيديو أو صوت أو صورة في ثوانٍ",
    heroSub:
      "الصق الرابط أو شاركه من يوتيوب، تيك توك، إنستجرام، فيسبوك، X وأكثر من 1000 منصة — بدون علامة مائية وبدون إعلانات.",
    urlPlaceholder: "الصق رابط الفيديو أو الصورة هنا...",
    paste: "لصق",
    inspect: "فحص الرابط",
    inspecting: "جاري الفحص...",
    moreSites: "+1000 موقع",
    modeVideo: "فيديو",
    modeAudio: "صوت فقط",
    modeImage: "صور",
    chooseQuality: "اختر الجودة",
    downloadNow: "تحميل الآن",
    tabDownloads: "التحميلات",
    engineReady: "المحرك جاهز",
    emptyDownloads: "لا توجد تحميلات حاليًا. الصق أي رابط للبدء!",
    preparingDownload: "جاري التجهيز... سيبدأ التحميل تلقائيًا!",
    downloadStarted: "بدأ التحميل على جهازك!",
    phoneModalTitle: "تشغيل Velo على الموبايل والـ Share",
    phoneModalIntro:
      "تقدر تفتح Velo من موبايلك (أندرويد أو آيفون) على نفس شبكة الواي فاي وتعمل Share لأي فيديو مباشرة:",
    copy: "نسخ",
    pasteHintMobile: "اضغط مطولًا داخل الخانة واختر لصق (المتصفح يمنع اللصق التلقائي على HTTP)",
    copied: "تم النسخ!",
    androidGuide:
      "افتح الرابط في Chrome ← اضغط القائمة (⋮) ← \"تثبيت التطبيق / Install App\". بعدها Velo هيظهر تلقائيًا في قائمة الـ Share!",
    iosGuide:
      "افتح الرابط في Safari ← اضغط مشاركة ← \"إضافة إلى الشاشة الرئيسية\". وللـ Share المباشر اعمل Shortcut بسيط يفتح الرابط مع إضافة ?url= متبوعًا بالرابط المشارك.",
    addedToQueue: "تمت الإضافة لقائمة التحميل!",
    status_queued: "في الانتظار",
    status_downloading: "جاري التحميل",
    status_processing: "معالجة ودمج...",
    status_completed: "مكتمل",
    status_failed: "فشل",
    status_cancelled: "تم الإلغاء",
    saveFile: "حفظ الملف",
    reDownload: "إعادة التحميل",
    deleteBtn: "مسح",
    selectAllDownloads: "تحديد الكل",
    deleteSelected: "مسح المحدد",
    deleteModalTitle: "تأكيد المسح",
    deleteModalDescSingle: "كيف تريد مسح هذا العنصر؟",
    deleteModalDescMulti: (n) => `كيف تريد مسح ${n} عناصر محددة؟`,
    deleteHistoryOnly: "مسح من السجل فقط (الإبقاء على الملف)",
    deleteWithFile: "مسح من السجل + مسح الملف من الجهاز",
    cancel: "إلغاء",
    remove: "حذف",
    originalQuality: "الدقة الأصلية الكاملة",
    imagesCount: (n) => (n > 1 ? `${n} صور (ملف مضغوط ZIP)` : "صورة بأعلى جودة"),
  },
  en: {
    tagline: "Ad-Free • Max Quality",
    androidAppBtn: "Mobile App",
    apkModalTitle: "Velo Mobile App",
    tabAndroid: "Android (APK)",
    tabIos: "iPhone (iOS)",
    iosStep1Title: "1. Add Velo to iPhone Home Screen (Safari)",
    iosStep1Desc: "Open this site in Safari → tap the Share button (⬆️) at the bottom → select \"Add to Home Screen\" → tap \"Add\".",
    iosStep2Title: "2. Enable Share Sheet from any app (Shortcuts)",
    iosStep2Desc: "Open Apple Shortcuts → tap (+) → name it Velo → enable \"Show in Share Sheet\" → add a (URL) action with the link below + Shortcut Input → add (Open URLs):",
    apkSizeLabel: "Size",
    apkReqLabel: "Requires",
    apkPriceLabel: "Price",
    apkFree: "100% Free",
    apkFeat1: "Runs 100% standalone on your phone — no server required.",
    apkFeat2: "Native Android Share sheet support for TikTok, Instagram, Facebook & YouTube.",
    apkFeat3: "Saves videos, audio & images directly to Gallery (Download/Velo) with zero ads.",
    apkFeat4: "Built-in automatic update checker for new releases.",
    apkDownloadNow: "Download Velo.apk Now",
    settingsBtn: "Settings",
    phoneBtn: "Phone",
    aboutBtn: "About",
    developedBy: "Creator of Velo",
    aboutTitle: "About Velo & Updates",
    aboutDesc: "100% free, ad-free downloader for videos, audio, images, and playlists in maximum quality.",
    updateIdle: "Click to check for a newer version",
    checkingUpdates: "Checking for updates...",
    upToDate: "You are on the latest version!",
    updateAvailable: (v) => `New version available: ${v}`,
    updateCheckError: "Could not check for updates right now.",
    checkUpdates: "Check for Updates",
    downloadNewVersion: "Download Update",
    contactDev: "Contact Developer",
    igLoginBtn: "Sign in to Instagram (unlock Reels)",
    igLoginHint: "Instagram requires login to download this video.",
    settingsTitle: "Velo Settings",
    saveFolderLabel: "Downloads Folder (on device)",
    browse: "Browse",
    autoCleanupTitle: "Auto-delete temporary copy",
    autoCleanupDesc: "Deletes Velo's temporary file after browser/IDM downloads it so it doesn't use double disk space.",
    saveSettings: "Save Settings",
    settingsSaved: "Settings saved!",
    selectAll: "Select / Deselect All",
    playlistCountLabel: (n) => `Playlist (${n} videos) — choose items:`,
    downloadSelected: (n) => `Download Selected (${n})`,
    cleanedBadge: "Saved to device",
    clipboardFound: "Link detected in clipboard:",
    clipboardUse: "Inspect",
    heroTitle: "Download any video, audio, or image in seconds",
    heroSub:
      "Paste or share a link from YouTube, TikTok, Instagram, Facebook, X, and 1000+ platforms — no watermarks, zero ads.",
    urlPlaceholder: "Paste video, audio, or image link here...",
    paste: "Paste",
    inspect: "Get Media",
    inspecting: "Loading...",
    moreSites: "+1000 sites",
    modeVideo: "Video",
    modeAudio: "Audio Only",
    modeImage: "Images",
    chooseQuality: "Choose Quality",
    downloadNow: "Download Now",
    tabDownloads: "Downloads",
    engineReady: "Engine Ready",
    emptyDownloads: "No downloads yet. Paste any link to start!",
    preparingDownload: "Preparing... download will start automatically!",
    downloadStarted: "Download started!",
    phoneModalTitle: "Use Velo on Phone & Share Sheet",
    phoneModalIntro:
      "Open Velo on your Android or iPhone over the same Wi-Fi network and share directly from any app:",
    copy: "Copy",
    pasteHintMobile: "Long-press the box and tap Paste (browser blocks auto-paste on HTTP)",
    copied: "Copied!",
    androidGuide:
      "Open the link in Chrome → menu (⋮) → \"Install App\". Velo will automatically appear in your Android Share sheet!",
    iosGuide:
      "Open in Safari → Share → \"Add to Home Screen\". For Share sheet integration, add a 2-step Apple Shortcut opening this URL with ?url=ShortcutInput.",
    addedToQueue: "Added to download queue!",
    status_queued: "Queued",
    status_downloading: "Downloading",
    status_processing: "Merging & Processing...",
    status_completed: "Completed",
    status_failed: "Failed",
    status_cancelled: "Cancelled",
    saveFile: "Save File",
    reDownload: "Re-download",
    deleteBtn: "Delete",
    selectAllDownloads: "Select All",
    deleteSelected: "Delete Selected",
    deleteModalTitle: "Confirm Delete",
    deleteModalDescSingle: "How would you like to delete this item?",
    deleteModalDescMulti: (n) => `How would you like to delete ${n} selected items?`,
    deleteHistoryOnly: "Remove from History only (keep file)",
    deleteWithFile: "Delete from History & Device storage",
    cancel: "Cancel",
    remove: "Remove",
    originalQuality: "Original Full Resolution",
    imagesCount: (n) => (n > 1 ? `${n} images (ZIP archive)` : "Highest quality image"),
  },
};

const state = {
  lang: localStorage.getItem("velo_lang") || "ar",
  theme: localStorage.getItem("velo_theme") || "dark",
  media: null,
  mode: "video",
  quality: "best",
  audioFormat: "m4a",
  jobs: [],
  pendingAutoDownload: new Set(),
  selectedPlaylistIndices: new Set(),
  selectedJobIds: new Set(),
  pendingDeleteIds: [],
  lastClipboardUrl: "",
  dismissedClipboardUrl: "",
  localIp: "127.0.0.1",
};

const $ = (id) => document.getElementById(id);

function t(key) {
  return I18N[state.lang][key] ?? key;
}

function showToast(msg) {
  const el = $("toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => el.classList.add("hidden"), 2600);
}

function applyTheme() {
  document.documentElement.setAttribute("data-theme", state.theme);
  $("iconSun").classList.toggle("hidden", state.theme !== "dark");
  $("iconMoon").classList.toggle("hidden", state.theme === "dark");
  localStorage.setItem("velo_theme", state.theme);
}

function applyLanguage() {
  const isAr = state.lang === "ar";
  document.documentElement.lang = state.lang;
  document.documentElement.dir = isAr ? "rtl" : "ltr";
  $("langLabel").textContent = isAr ? "EN" : "عربي";
  localStorage.setItem("velo_lang", state.lang);

  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const k = el.getAttribute("data-i18n");
    if (typeof t(k) === "string") el.textContent = t(k);
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
    el.placeholder = t(el.getAttribute("data-i18n-placeholder"));
  });

  if (state.media) renderQualities();
  renderDownloads();
}

function formatDuration(sec) {
  if (!sec || isNaN(sec)) return "";
  const s = Math.floor(sec);
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const r = s % 60;
  if (h > 0) return `${h}:${String(m).padStart(2, "0")}:${String(r).padStart(2, "0")}`;
  return `${m}:${String(r).padStart(2, "0")}`;
}

function proxyThumb(url) {
  if (!url) return IS_NATIVE_OFFLINE ? "icons/icon-192.png" : "/static/icons/icon-192.png";
  if (IS_NATIVE_OFFLINE) return url;
  return `/api/proxy-image?url=${encodeURIComponent(url)}`;
}

function setError(msg) {
  const box = $("errorBox");
  if (!msg) {
    box.classList.add("hidden");
    box.innerHTML = "";
  } else {
    const isIgAuth = /instagram/i.test(msg) && /(login|cookies|rate-limit|not available)/i.test(msg);
    if (isIgAuth && window.VeloAndroid && typeof window.VeloAndroid.openInstagramLogin === "function") {
      box.innerHTML = `
        <div style="display:flex;flex-direction:column;gap:10px;align-items:flex-start">
          <span>${escapeHtml(t("igLoginHint"))}</span>
          <button type="button" class="btn-sm-primary" onclick="window.VeloAndroid.openInstagramLogin()">📸 ${escapeHtml(t("igLoginBtn"))}</button>
        </div>
      `;
    } else {
      box.textContent = msg;
    }
    box.classList.remove("hidden");
  }
}

const _inspectCache = new Map();

async function inspectLink(rawUrl) {
  const url = (rawUrl || $("urlInput").value || "").trim();
  if (!url) return;

  $("urlInput").value = url;
  updateClearBtn();
  setError("");

  // Client-side 3-min cache for instant repeat inspection
  const cached = _inspectCache.get(url);
  if (cached && Date.now() - cached.ts < 180000) {
    state.media = cached.data;
    state.mode =
      cached.data.media_type === "image"
        ? "image"
        : cached.data.supports_video
        ? "video"
        : "audio";
    renderPreview();
    return;
  }

  $("inspectBtn").disabled = true;
  $("inspectBtnText").textContent = t("inspecting");
  $("inspectSpinner").classList.remove("hidden");
  $("previewCard").classList.add("hidden");
  $("previewSkeleton").classList.remove("hidden");

  try {
    let data;
    if (IS_NATIVE_OFFLINE) {
      data = await nativeInspect(url);
    } else {
      const res = await fetch("/api/inspect", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url }),
      });
      data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Failed to inspect link");
      }
    }
    if (_inspectCache.size >= 15) {
      _inspectCache.delete(_inspectCache.keys().next().value);
    }
    _inspectCache.set(url, { ts: Date.now(), data });
    state.media = data;
    if (data.media_type === "image") {
      state.mode = "image";
    } else if (data.supports_video) {
      state.mode = "video";
    } else {
      state.mode = "audio";
    }
    renderPreview();
  } catch (err) {
    setError(err.message);
    $("previewCard").classList.add("hidden");
  } finally {
    $("previewSkeleton").classList.add("hidden");
    $("inspectBtn").disabled = false;
    $("inspectBtnText").textContent = t("inspect");
    $("inspectSpinner").classList.add("hidden");
  }
}

function renderPreview() {
  const m = state.media;
  if (!m) return;

  $("previewCard").classList.remove("hidden");
  $("previewThumb").src = proxyThumb(m.thumbnail);
  $("previewThumb").onerror = () => {
    $("previewThumb").src = "/static/icons/icon-192.png";
  };
  $("previewPlatform").textContent = m.platform || "Web";

  const dur = formatDuration(m.duration);
  $("previewDuration").textContent = dur;
  $("previewDuration").classList.toggle("hidden", !dur);

  $("previewTitle").textContent = m.title || m.url;
  $("previewUploader").textContent = m.uploader || "";

  // Mode buttons availability
  document.querySelectorAll(".mode-btn").forEach((btn) => {
    const mode = btn.dataset.mode;
    const enabled =
      (mode === "video" && m.supports_video) ||
      (mode === "audio" && m.supports_audio) ||
      (mode === "image" && m.supports_image);
    btn.disabled = !enabled;
    btn.classList.toggle("active", mode === state.mode);
  });

  renderQualities();
  renderPlaylist();
}

function renderPlaylist() {
  const m = state.media;
  const sec = $("playlistSection");
  if (!m || !m.is_playlist || !Array.isArray(m.playlist_items)) {
    sec.classList.add("hidden");
    $("downloadBtnLabel").textContent = t("downloadNow");
    return;
  }

  sec.classList.remove("hidden");
  $("playlistHeaderTitle").textContent = t("playlistCountLabel")(m.playlist_items.length);
  state.selectedPlaylistIndices = new Set(m.playlist_items.map((it) => it.index));

  const listEl = $("playlistItems");
  listEl.innerHTML = "";
  m.playlist_items.forEach((it) => {
    const row = document.createElement("label");
    row.className = "playlist-row";
    row.innerHTML = `
      <input type="checkbox" checked data-idx="${it.index}" />
      <span class="playlist-row-title">${it.index}. ${escapeHtml(it.title)}</span>
      <span class="playlist-row-dur">${escapeHtml(formatDuration(it.duration))}</span>
    `;
    const cb = row.querySelector("input");
    cb.addEventListener("change", () => {
      if (cb.checked) state.selectedPlaylistIndices.add(it.index);
      else state.selectedPlaylistIndices.delete(it.index);
      updatePlaylistCta();
    });
    listEl.appendChild(row);
  });
  updatePlaylistCta();
}

function updatePlaylistCta() {
  if (state.media && state.media.is_playlist) {
    $("downloadBtnLabel").textContent = t("downloadSelected")(state.selectedPlaylistIndices.size);
  } else {
    $("downloadBtnLabel").textContent = t("downloadNow");
  }
}

function renderQualities() {
  const m = state.media;
  const grid = $("qualityGrid");
  grid.innerHTML = "";

  $("audioFormatToggle").classList.toggle("hidden", state.mode !== "audio");

  let options = [];
  if (state.mode === "video") {
    options = (m.video_qualities || []).map((q) => ({
      id: q.id,
      main: state.lang === "ar" ? q.label_ar : q.label,
      sub: q.size ? `${q.size} • MP4` : "MP4",
    }));
  } else if (state.mode === "audio") {
    options = (m.audio_qualities || []).map((q) => ({
      id: q.id,
      main: state.lang === "ar" ? q.label_ar : q.label,
      sub: q.size ? `${q.size} • ${state.audioFormat.toUpperCase()}` : state.audioFormat.toUpperCase(),
    }));
  } else {
    const imgCountText = t("imagesCount")(m.image_count || 1);
    options = [
      {
        id: "best",
        main: t("originalQuality"),
        sub: m.image_size ? `${m.image_size} • ${imgCountText}` : imgCountText,
      },
    ];
  }

  if (!options.some((o) => o.id === state.quality)) {
    state.quality = options[0]?.id || "best";
  }

  options.forEach((opt) => {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = `quality-chip ${opt.id === state.quality ? "active" : ""}`;
    chip.innerHTML = `<span class="q-main">${escapeHtml(opt.main)}</span><span class="q-sub">${escapeHtml(opt.sub)}</span>`;
    chip.addEventListener("click", () => {
      state.quality = opt.id;
      renderQualities();
    });
    grid.appendChild(chip);
  });
}

function triggerBrowserDownload(jobId) {
  const url = `/api/downloads/${jobId}/file`;
  const a = document.createElement("a");
  a.href = url;
  a.download = "";
  a.rel = "noopener";
  document.body.appendChild(a);
  a.click();
  a.remove();
  showToast(t("downloadStarted"));
}

async function startDownload() {
  if (!state.media) return;

  // Playlist batch download
  if (state.media.is_playlist && Array.isArray(state.media.playlist_items)) {
    const chosen = state.media.playlist_items.filter((it) =>
      state.selectedPlaylistIndices.has(it.index)
    );
    if (!chosen.length) return;
    const items = chosen.map((it) => ({
      url: it.url,
      mode: state.mode,
      quality: state.quality,
      audio_format: state.audioFormat,
      format_spec: "",
      title: it.title,
      platform: state.media.platform || "",
      thumbnail: it.thumbnail || state.media.thumbnail || null,
    }));
    try {
      if (IS_NATIVE_OFFLINE) {
        items.forEach((it) => window.VeloAndroid.startDownload(JSON.stringify(it)));
        showToast(t("downloadStarted"));
        return;
      }
      const res = await fetch("/api/downloads/batch", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-Velo-Client": CLIENT_ID },
        body: JSON.stringify({ items }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Batch download failed");
      (data.jobs || []).forEach((j) => state.pendingAutoDownload.add(j.id));
      showToast(t("preparingDownload"));
    } catch (err) {
      setError(err.message);
    }
    return;
  }

  let formatSpec = "";
  let directUrl = "";
  if (state.mode === "video" && Array.isArray(state.media.video_qualities)) {
    const selected = state.media.video_qualities.find((q) => q.id === state.quality);
    if (selected) {
      if (selected.format_spec) formatSpec = selected.format_spec;
      if (selected.direct_url) directUrl = selected.direct_url;
    }
  } else if (state.mode === "audio" && Array.isArray(state.media.audio_qualities)) {
    const selected = state.media.audio_qualities.find((q) => q.id === state.quality);
    if (selected && selected.direct_url) directUrl = selected.direct_url;
  } else if (state.mode === "image" && state.media.thumbnail) {
    directUrl = state.media.thumbnail;
  }

  const payload = {
    url: state.media.url,
    mode: state.mode,
    quality: state.quality,
    audio_format: state.audioFormat,
    format_spec: formatSpec,
    direct_url: directUrl,
    title: state.media.title || "",
    platform: state.media.platform || "",
    thumbnail: state.media.thumbnail || null,
  };

  try {
    if (IS_NATIVE_OFFLINE) {
      window.VeloAndroid.startDownload(JSON.stringify(payload));
      showToast(t("downloadStarted"));
      return;
    }
    const res = await fetch("/api/downloads", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Velo-Client": CLIENT_ID },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.detail || "Download failed");
    }
    if (data.direct_download_url) {
      const a = document.createElement("a");
      a.href = data.direct_download_url;
      a.target = "_blank";
      a.rel = "noopener";
      a.download = "";
      document.body.appendChild(a);
      a.click();
      a.remove();
      if (data.job) {
        state.jobs = [data.job, ...state.jobs.filter((j) => j.id !== data.job.id)].slice(0, 50);
        try {
          localStorage.setItem("velo_cloud_jobs", JSON.stringify(state.jobs));
        } catch {}
        renderDownloads();
      }
      showToast(t("downloadStarted"));
      return;
    }
    if (data.job && data.job.id) {
      state.pendingAutoDownload.add(data.job.id);
    }
    showToast(t("preparingDownload"));
  } catch (err) {
    setError(err.message);
  }
}

function renderDownloads() {
  const activeStatuses = new Set(["queued", "downloading", "processing"]);
  $("downloadsCount").textContent = state.jobs.length;

  // Auto-trigger browser / IDM download as soon as any requested job finishes
  for (const job of state.jobs) {
    if (state.pendingAutoDownload.has(job.id)) {
      if (job.status === "completed") {
        state.pendingAutoDownload.delete(job.id);
        triggerBrowserDownload(job.id);
      } else if (job.status === "failed" || job.status === "cancelled") {
        state.pendingAutoDownload.delete(job.id);
      }
    }
  }

  const list = state.jobs;
  const container = $("downloadsList");

  // Keep only still-existing selected IDs
  const existingIds = new Set(list.map((j) => j.id));
  for (const sid of Array.from(state.selectedJobIds)) {
    if (!existingIds.has(sid)) state.selectedJobIds.delete(sid);
  }
  updateBulkBar();

  if (!list.length) {
    container.innerHTML = `<div class="empty-state">${escapeHtml(t("emptyDownloads"))}</div>`;
    return;
  }

  container.innerHTML = list
    .map((job) => {
      const isActive = activeStatuses.has(job.status);
      const isDone = job.status === "completed";
      const isFailed = job.status === "failed";
      const isSelected = state.selectedJobIds.has(job.id);
      const statusLabel = t(`status_${job.status}`);
      const modeBadge =
        job.mode === "audio"
          ? `${job.audio_format.toUpperCase()} ${job.quality}k`
          : job.mode === "image"
          ? t("modeImage")
          : job.quality === "best"
          ? "MAX MP4"
          : `${job.quality}p MP4`;

      const progressHtml = isActive
        ? `<div class="progress-track"><div class="progress-fill" style="width:${job.percent || 0}%"></div></div>`
        : "";

      const metaDetails = isActive
        ? `${job.percent || 0}% ${job.speed ? "• " + job.speed : ""} ${job.eta ? "• " + job.eta : ""}`
        : job.filesize || (isFailed ? job.error : "");

      const playOverlayHtml = isDone
        ? `<div class="play-overlay" title="Play"><svg viewBox="0 0 24 24" fill="currentColor"><polygon points="6 4 20 12 6 20 6 4"></polygon></svg></div>`
        : "";

      const actionsHtml = isActive
        ? `<button class="btn-sm-danger" onclick="cancelActiveJob('${job.id}')">${escapeHtml(t("cancel"))}</button>`
        : `
          <button class="btn-sm-primary" onclick="redownloadJob('${job.id}')">↻ ${escapeHtml(t("reDownload"))}</button>
          <button class="btn-sm-danger" onclick="openDeleteConfirm(['${job.id}'])">🗑️ ${escapeHtml(t("deleteBtn"))}</button>
        `;

      return `
        <div class="job-card ${isSelected ? "selected" : ""}">
          <input type="checkbox" class="job-check" ${isSelected ? "checked" : ""} onchange="toggleJobSelect('${job.id}', this.checked)" />
          <div class="job-thumb-box ${isDone ? "playable" : ""}" ${isDone ? `onclick="playJob('${job.id}')"` : ""}>
            <img class="job-thumb" loading="lazy" decoding="async" width="78" height="54" src="${proxyThumb(job.thumbnail)}" onerror="this.src='${IS_NATIVE_OFFLINE ? "icons/icon-192.png" : "/static/icons/icon-192.png"}'" alt="" />
            ${playOverlayHtml}
          </div>
          <div class="job-body">
            <div class="job-head">
              <span class="job-title" title="${escapeHtml(job.title)}">${escapeHtml(job.title)}</span>
            </div>
            <div class="job-tags">
              <span class="tag">${escapeHtml(job.platform)}</span>
              <span class="tag">${escapeHtml(modeBadge)}</span>
              <span class="tag ${isDone ? "tag-done" : isFailed ? "tag-err" : ""}">${escapeHtml(statusLabel)}</span>
              ${metaDetails ? `<span>${escapeHtml(metaDetails)}</span>` : ""}
            </div>
            ${progressHtml}
          </div>
          <div class="job-actions">${actionsHtml}</div>
        </div>
      `;
    })
    .join("");
}

function updateBulkBar() {
  const bar = $("bulkBar");
  const total = state.jobs.length;
  bar.classList.toggle("hidden", total === 0);
  const count = state.selectedJobIds.size;
  $("selectAllDownloadsCb").checked = total > 0 && count === total;
  $("selectedCountBadge").textContent = count;
  $("selectedCountBadge").classList.toggle("hidden", count === 0);
  $("deleteSelectedBtn").classList.toggle("hidden", count === 0);
}

window.toggleJobSelect = function (jobId, checked) {
  if (checked) state.selectedJobIds.add(jobId);
  else state.selectedJobIds.delete(jobId);
  renderDownloads();
};

window.playJob = function (jobId) {
  if (IS_NATIVE_OFFLINE && window.VeloAndroid && typeof window.VeloAndroid.openFile === "function") {
    window.VeloAndroid.openFile(jobId);
    return;
  }
  const job = state.jobs.find((j) => j.id === jobId);
  if (job && job.direct_url) {
    window.open(job.direct_url, "_blank", "noopener");
    return;
  }
  window.open(`/api/downloads/${jobId}/file`, "_blank");
};

window.cancelActiveJob = async function (jobId) {
  await executeDeleteJobs([jobId], false);
};

window.openDeleteConfirm = function (ids) {
  if (!ids || !ids.length) return;
  state.pendingDeleteIds = ids;
  $("deleteModalDesc").textContent =
    ids.length === 1 ? t("deleteModalDescSingle") : t("deleteModalDescMulti")(ids.length);
  $("deleteModal").classList.remove("hidden");
};

async function executeDeleteJobs(ids, deleteFile) {
  const idSet = new Set(ids);
  const isCloudDirect = state.jobs.some((j) => idSet.has(j.id) && j.direct_url);
  if (isCloudDirect) {
    state.jobs = state.jobs.filter((j) => !idSet.has(j.id));
    ids.forEach((id) => state.selectedJobIds.delete(id));
    try {
      localStorage.setItem("velo_cloud_jobs", JSON.stringify(state.jobs));
    } catch {}
    renderDownloads();
    return;
  }
  for (const jobId of ids) {
    state.selectedJobIds.delete(jobId);
    if (IS_NATIVE_OFFLINE) {
      window.VeloAndroid.deleteJob(jobId, Boolean(deleteFile));
    } else {
      await fetch(`/api/downloads/${jobId}?delete_file=${deleteFile ? "true" : "false"}`, {
        method: "DELETE",
        headers: { "X-Velo-Client": CLIENT_ID },
      });
    }
  }
}

window.redownloadJob = async function (jobId) {
  const job = state.jobs.find((j) => j.id === jobId);
  if (!job) return;
  if (IS_NATIVE_OFFLINE) {
    window.VeloAndroid.startDownload(
      JSON.stringify({
        url: job.url,
        mode: job.mode,
        quality: job.quality,
        audio_format: job.audio_format || "mp3",
        format_spec: job.format_spec || "",
        title: job.title || "",
        platform: job.platform || "",
        thumbnail: job.thumbnail || null,
      })
    );
    showToast(t("downloadStarted"));
    return;
  }
  if (job.status === "completed" && !job.file_cleaned) {
    triggerBrowserDownload(job.id);
    return;
  }
  try {
    const res = await fetch("/api/downloads", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Velo-Client": CLIENT_ID },
      body: JSON.stringify({
        url: job.url,
        mode: job.mode,
        quality: job.quality,
        audio_format: job.audio_format || "mp3",
        format_spec: job.format_spec || "",
        title: job.title || "",
        platform: job.platform || "",
        thumbnail: job.thumbnail || null,
      }),
    });
    const data = await res.json();
    if (res.ok && data.job && data.job.id) {
      state.pendingAutoDownload.add(data.job.id);
      showToast(t("preparingDownload"));
    }
  } catch {}
};

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function updateClearBtn() {
  const hasVal = $("urlInput").value.trim().length > 0;
  $("clearBtn").classList.toggle("hidden", !hasVal);
  $("pasteBtn").classList.toggle("hidden", hasVal);
}

// Clipboard auto-detection
async function checkClipboard() {
  if (!navigator.clipboard || !navigator.clipboard.readText) return;
  try {
    const text = (await navigator.clipboard.readText()).trim();
    const match = text.match(/https?:\/\/[^\s<>"]+/i);
    if (!match) return;
    const foundUrl = match[0];
    if (
      foundUrl === state.dismissedClipboardUrl ||
      foundUrl === $("urlInput").value.trim() ||
      foundUrl.includes(location.host)
    ) {
      return;
    }
    state.lastClipboardUrl = foundUrl;
    $("clipboardPreview").textContent = foundUrl;
    $("clipboardBanner").classList.remove("hidden");
  } catch {
    // Clipboard permission not granted yet; silent ignore
  }
}

// Native Android offline bridge helpers
let _nativeInspectResolve = null;
let _nativeInspectReject = null;

function nativeInspect(url) {
  return new Promise((resolve, reject) => {
    _nativeInspectResolve = resolve;
    _nativeInspectReject = reject;
    window.VeloAndroid.inspectUrl(url);
  });
}

window.onVeloInspectResult = function (jsonStr) {
  try {
    const data = JSON.parse(jsonStr);
    if (_nativeInspectResolve) _nativeInspectResolve(data);
  } catch (e) {
    if (_nativeInspectReject) _nativeInspectReject(e);
  }
  _nativeInspectResolve = null;
  _nativeInspectReject = null;
};

window.onVeloInspectError = function (errMsg) {
  if (_nativeInspectReject) _nativeInspectReject(new Error(errMsg || "تعذر قراءة الرابط"));
  _nativeInspectResolve = null;
  _nativeInspectReject = null;
};

window.onVeloLocalJobs = function (jsonStr) {
  try {
    const data = JSON.parse(jsonStr);
    if (Array.isArray(data.jobs)) {
      state.jobs = data.jobs;
      renderDownloads();
    }
  } catch {}
};

window.onVeloSharedUrl = function (sharedUrl) {
  if (sharedUrl) inspectLink(sharedUrl);
};

// SSE connection for real-time updates (isolated per client)
function connectStream() {
  if (IS_NATIVE_OFFLINE) {
    try {
      const initial = window.VeloAndroid.getJobs();
      if (initial) window.onVeloLocalJobs(initial);
    } catch {}
    return;
  }
  if (location.hostname.endsWith(".vercel.app")) {
    return;
  }
  const es = new EventSource(`/api/downloads/stream?client_id=${encodeURIComponent(CLIENT_ID)}`);
  es.onmessage = (evt) => {
    try {
      const data = JSON.parse(evt.data);
      if (Array.isArray(data.jobs)) {
        state.jobs = data.jobs;
        renderDownloads();
      }
    } catch {}
  };
  es.onerror = () => {
    es.close();
    setTimeout(connectStream, 3000);
  };
}

// Handle PWA Web Share Target / iOS Shortcut query parameters (?url=... or ?text=...)
function handleIncomingShare() {
  const params = new URLSearchParams(location.search);
  const shared = params.get("url") || params.get("text") || "";
  if (shared) {
    const match = shared.match(/https?:\/\/[^\s<>"]+/i);
    const clean = match ? match[0] : shared;
    history.replaceState({}, "", "/");
    if (clean) {
      inspectLink(clean);
    }
  }
}

async function fetchHealth() {
  try {
    const res = await fetch("/api/health");
    const data = await res.json();
    if (data.runtime === "vercel") {
      try {
        const saved = JSON.parse(localStorage.getItem("velo_cloud_jobs") || "[]");
        if (Array.isArray(saved) && saved.length) {
          state.jobs = saved;
          renderDownloads();
        }
      } catch {}
    }
    if (data.local_ip) {
      state.localIp = data.local_ip;
      const port = location.port || "8765";
      $("lanUrl").textContent = `http://${data.local_ip}:${port}`;
    }
  } catch {}
}

// Event Listeners
$("inspectForm").addEventListener("submit", (e) => {
  e.preventDefault();
  inspectLink();
});

$("urlInput").addEventListener("input", updateClearBtn);

// Auto-inspect immediately when user pastes via mobile keyboard
$("urlInput").addEventListener("paste", () => {
  setTimeout(() => {
    const val = $("urlInput").value.trim();
    updateClearBtn();
    if (val && /^https?:\/\//i.test(val)) {
      inspectLink(val);
    }
  }, 50);
});

$("pasteBtn").addEventListener("click", async () => {
  if (window.VeloAndroid && typeof window.VeloAndroid.getClipboardText === "function") {
    const nativeTxt = window.VeloAndroid.getClipboardText();
    if (nativeTxt && nativeTxt.trim()) {
      $("urlInput").value = nativeTxt.trim();
      updateClearBtn();
      inspectLink(nativeTxt.trim());
      return;
    }
  }
  if (navigator.clipboard && navigator.clipboard.readText) {
    try {
      const txt = await navigator.clipboard.readText();
      if (txt) {
        $("urlInput").value = txt.trim();
        updateClearBtn();
        inspectLink(txt.trim());
        return;
      }
    } catch {}
  }
  $("urlInput").focus();
  $("urlInput").select();
  showToast(t("pasteHintMobile"));
});

$("clearBtn").addEventListener("click", () => {
  $("urlInput").value = "";
  updateClearBtn();
  setError("");
  $("previewCard").classList.add("hidden");
  $("urlInput").focus();
});

$("clipboardUseBtn").addEventListener("click", () => {
  $("clipboardBanner").classList.add("hidden");
  state.dismissedClipboardUrl = state.lastClipboardUrl;
  inspectLink(state.lastClipboardUrl);
});

$("clipboardDismissBtn").addEventListener("click", () => {
  $("clipboardBanner").classList.add("hidden");
  state.dismissedClipboardUrl = state.lastClipboardUrl;
});

document.querySelectorAll(".mode-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    if (btn.disabled) return;
    state.mode = btn.dataset.mode;
    document.querySelectorAll(".mode-btn").forEach((b) => b.classList.toggle("active", b === btn));
    renderQualities();
  });
});

document.querySelectorAll(".fmt-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    state.audioFormat = btn.dataset.fmt;
    document.querySelectorAll(".fmt-btn").forEach((b) => b.classList.toggle("active", b === btn));
    renderQualities();
  });
});

$("downloadBtn").addEventListener("click", startDownload);

$("toggleAllPlaylistBtn").addEventListener("click", () => {
  if (!state.media || !state.media.playlist_items) return;
  const allSelected = state.selectedPlaylistIndices.size === state.media.playlist_items.length;
  const cbs = $("playlistItems").querySelectorAll("input[type='checkbox']");
  state.selectedPlaylistIndices.clear();
  cbs.forEach((cb) => {
    cb.checked = !allSelected;
    if (!allSelected) state.selectedPlaylistIndices.add(Number(cb.dataset.idx));
  });
  updatePlaylistCta();
});

async function loadSettingsUI() {
  try {
    const res = await fetch("/api/settings");
    const s = await res.json();
    $("downloadsDirInput").value = s.downloads_dir || "";
    $("autoCleanupCheck").checked = s.auto_cleanup !== false;
  } catch {}
}

$("settingsBtn").addEventListener("click", async () => {
  await loadSettingsUI();
  $("settingsModal").classList.remove("hidden");
});

$("closeSettingsModal").addEventListener("click", () => {
  $("settingsModal").classList.add("hidden");
});

$("settingsModal").addEventListener("click", (e) => {
  if (e.target === $("settingsModal")) $("settingsModal").classList.add("hidden");
});

$("browseFolderBtn").addEventListener("click", async () => {
  try {
    const res = await fetch("/api/settings/browse-folder", { method: "POST" });
    const data = await res.json();
    if (data.path) {
      $("downloadsDirInput").value = data.path;
      showToast(t("settingsSaved"));
    }
  } catch {}
});

$("saveSettingsBtn").addEventListener("click", async () => {
  try {
    const res = await fetch("/api/settings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        downloads_dir: $("downloadsDirInput").value.trim(),
        auto_cleanup: $("autoCleanupCheck").checked,
      }),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Error");
    }
    $("settingsModal").classList.add("hidden");
    showToast(t("settingsSaved"));
  } catch (err) {
    showToast(err.message);
  }
});

$("themeBtn").addEventListener("click", () => {
  state.theme = state.theme === "dark" ? "light" : "dark";
  applyTheme();
});

$("langBtn").addEventListener("click", () => {
  state.lang = state.lang === "ar" ? "en" : "ar";
  applyLanguage();
});

$("phoneBtn").addEventListener("click", () => {
  $("phoneModal").classList.remove("hidden");
});

$("closePhoneModal").addEventListener("click", () => {
  $("phoneModal").classList.add("hidden");
});

$("phoneModal").addEventListener("click", (e) => {
  if (e.target === $("phoneModal")) $("phoneModal").classList.add("hidden");
});

$("copyLanBtn").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText($("lanUrl").textContent);
    showToast(t("copied"));
  } catch {}
});

window.addEventListener("focus", checkClipboard);

// Register PWA service worker (only over http/https)
if ("serviceWorker" in navigator && !IS_NATIVE_OFFLINE) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}

// About, Developer Info & Update Checker
function renderDeveloperInfo() {
  const currentVer =
    window.VeloAndroid && typeof window.VeloAndroid.getAppVersion === "function"
      ? window.VeloAndroid.getAppVersion()
      : APP_VERSION;
  $("footerDevName").textContent = DEVELOPER_INFO.name;
  $("aboutDevName").textContent = DEVELOPER_INFO.name;
  $("aboutVersionText").textContent = `v${currentVer}`;

  const footerIconsHtml = (DEVELOPER_INFO.socials || [])
    .filter((s) => s.url)
    .map(
      (s) =>
        `<a class="footer-icon-link social-${escapeHtml(s.key || "")}" href="${escapeHtml(s.url)}" target="_blank" rel="noopener" title="${escapeHtml(s.label)}" aria-label="${escapeHtml(s.label)}">${SOCIAL_ICONS[s.key] || ""}</a>`
    )
    .join("");

  const aboutLinksHtml = (DEVELOPER_INFO.socials || [])
    .filter((s) => s.url)
    .map(
      (s) =>
        `<a class="social-pill social-${escapeHtml(s.key || "")}" href="${escapeHtml(s.url)}" target="_blank" rel="noopener">${SOCIAL_ICONS[s.key] || ""}<span>${escapeHtml(s.label)}</span></a>`
    )
    .join("");
  $("footerSocials").innerHTML = footerIconsHtml;
  $("aboutSocials").innerHTML = aboutLinksHtml;
}

function compareSemver(a, b) {
  const pa = String(a).replace(/^v/i, "").split(".").map(Number);
  const pb = String(b).replace(/^v/i, "").split(".").map(Number);
  for (let i = 0; i < 3; i++) {
    const da = pa[i] || 0;
    const db = pb[i] || 0;
    if (da > db) return 1;
    if (da < db) return -1;
  }
  return 0;
}

async function checkForUpdates() {
  // If running inside Velo Android APK, trigger native update dialog too
  if (window.VeloAndroid && typeof window.VeloAndroid.checkForUpdates === "function") {
    window.VeloAndroid.checkForUpdates();
  }
  const statusEl = $("updateStatusText");
  const dlLink = $("downloadUpdateLink");
  statusEl.textContent = t("checkingUpdates");
  dlLink.classList.add("hidden");

  try {
    const res = await fetch(`https://api.github.com/repos/${GITHUB_REPO}/releases/latest`);
    if (res.status === 404) {
      statusEl.textContent = t("upToDate");
      return;
    }
    if (!res.ok) throw new Error("GitHub API error");
    const rel = await res.json();
    const latestTag = rel.tag_name || "";
    const currentVer =
      window.VeloAndroid && typeof window.VeloAndroid.getAppVersion === "function"
        ? window.VeloAndroid.getAppVersion()
        : APP_VERSION;

    if (latestTag && compareSemver(latestTag, currentVer) > 0) {
      statusEl.textContent = t("updateAvailable")(latestTag);
      const apkAsset = (rel.assets || []).find((a) => a.name.endsWith(".apk"));
      dlLink.href = apkAsset ? apkAsset.browser_download_url : rel.html_url;
      dlLink.classList.remove("hidden");
    } else {
      statusEl.textContent = t("upToDate");
    }
  } catch {
    statusEl.textContent = t("updateCheckError");
  }
}

$("aboutBtn").addEventListener("click", () => {
  $("aboutModal").classList.remove("hidden");
});

// Android App Info Modal (fetches latest release size & version live from GitHub)
let _apkMetaLoaded = false;
async function openAndroidModal() {
  $("androidModal").classList.remove("hidden");
  if (_apkMetaLoaded) return;
  try {
    const res = await fetch(`https://api.github.com/repos/${GITHUB_REPO}/releases/latest`);
    if (!res.ok) return;
    const rel = await res.json();
    if (rel.tag_name) $("apkModalVersion").textContent = rel.tag_name;
    const apk = (rel.assets || []).find((a) => a.name.endsWith(".apk"));
    if (apk) {
      if (apk.size) $("apkModalSize").textContent = `${(apk.size / 1048576).toFixed(1)} MB`;
      if (apk.browser_download_url) $("apkDownloadCta").href = apk.browser_download_url;
    }
    _apkMetaLoaded = true;
  } catch {}
}

$("androidApkBtn").addEventListener("click", openAndroidModal);
$("closeAndroidModal").addEventListener("click", () => {
  $("androidModal").classList.add("hidden");
});
$("androidModal").addEventListener("click", (e) => {
  if (e.target === $("androidModal")) $("androidModal").classList.add("hidden");
});

document.querySelectorAll(".os-tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    const os = btn.dataset.os;
    document.querySelectorAll(".os-tab-btn").forEach((b) => b.classList.toggle("active", b === btn));
    $("osPaneAndroid").classList.toggle("hidden", os !== "android");
    $("osPaneIos").classList.toggle("hidden", os !== "ios");
  });
});

$("copyIosUrlBtn").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText($("iosShortcutUrl").textContent);
    showToast(t("copied"));
  } catch {}
});
$("closeAboutModal").addEventListener("click", () => {
  $("aboutModal").classList.add("hidden");
});
$("aboutModal").addEventListener("click", (e) => {
  if (e.target === $("aboutModal")) $("aboutModal").classList.add("hidden");
});
$("checkUpdateBtn").addEventListener("click", checkForUpdates);

// Bulk select & Delete Confirmation Modal listeners
$("selectAllDownloadsCb").addEventListener("change", (e) => {
  state.selectedJobIds.clear();
  if (e.target.checked) {
    state.jobs.forEach((j) => state.selectedJobIds.add(j.id));
  }
  renderDownloads();
});

$("deleteSelectedBtn").addEventListener("click", () => {
  openDeleteConfirm(Array.from(state.selectedJobIds));
});

function closeDeleteModal() {
  $("deleteModal").classList.add("hidden");
  state.pendingDeleteIds = [];
}

$("closeDeleteModal").addEventListener("click", closeDeleteModal);
$("cancelDeleteBtn").addEventListener("click", closeDeleteModal);
$("deleteModal").addEventListener("click", (e) => {
  if (e.target === $("deleteModal")) closeDeleteModal();
});

$("confirmDeleteHistoryBtn").addEventListener("click", async () => {
  const ids = [...state.pendingDeleteIds];
  closeDeleteModal();
  await executeDeleteJobs(ids, false);
});

$("confirmDeleteFileBtn").addEventListener("click", async () => {
  const ids = [...state.pendingDeleteIds];
  closeDeleteModal();
  await executeDeleteJobs(ids, true);
});

// Hide local-only Settings & Phone LAN buttons when accessed via public HTTPS domain or inside Android APK
if (IS_NATIVE_OFFLINE || (location.hostname !== "127.0.0.1" && location.hostname !== "localhost")) {
  $("settingsBtn").classList.add("hidden");
  if (IS_NATIVE_OFFLINE || location.protocol === "https:") {
    $("phoneBtn").classList.add("hidden");
  }
}
if (window.VeloAndroid) {
  const apkBtn = $("androidApkBtn");
  if (apkBtn) apkBtn.classList.add("hidden");
} else {
  const updateBox = $("updateBox");
  if (updateBox) updateBox.classList.add("hidden");
}

// Init
renderDeveloperInfo();
applyTheme();
applyLanguage();
updateClearBtn();
fetchHealth();
connectStream();
handleIncomingShare();
