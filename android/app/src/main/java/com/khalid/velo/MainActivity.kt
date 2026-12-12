package com.khalid.velo

import android.annotation.SuppressLint
import android.app.AlertDialog
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.media.MediaScannerConnection
import android.net.Uri
import android.os.Bundle
import android.os.Environment
import android.view.ViewGroup
import android.webkit.CookieManager
import android.webkit.JavascriptInterface
import android.webkit.MimeTypeMap
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Toast
import androidx.activity.OnBackPressedCallback
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.FileProvider
import com.yausername.ffmpeg.FFmpeg
import com.yausername.youtubedl_android.YoutubeDL
import com.yausername.youtubedl_android.YoutubeDLRequest
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.util.UUID
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import kotlin.concurrent.thread
import kotlin.math.abs
import kotlin.math.min
import kotlin.math.pow

class MainActivity : AppCompatActivity() {

    companion object {
        private const val LOCAL_APP_URL = "file:///android_asset/web/index.html"
        private const val GITHUB_RELEASES_API =
            "https://api.github.com/repos/Enomix0/Velo/releases/latest"
        private val COMMON_HEIGHTS = listOf(2160, 1440, 1080, 720, 480, 360, 240)
        private val AUDIO_BITRATES = listOf("320", "128")
        private val URL_REGEX = Regex("https?://[^\\s<>\"']+", RegexOption.IGNORE_CASE)
    }

    private lateinit var webView: WebView
    private val initLatch = CountDownLatch(1)
    private val inspectExecutor = Executors.newSingleThreadExecutor()
    private val downloadExecutor = Executors.newFixedThreadPool(2)
    private val jobs = ConcurrentHashMap<String, JSONObject>()
    private var pendingSharedUrl: String? = null
    private var pageLoaded = false

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        loadPersistedJobs()

        // Initialize embedded yt-dlp + FFmpeg in background immediately
        thread {
            try {
                YoutubeDL.getInstance().init(applicationContext)
                FFmpeg.getInstance().init(applicationContext)
            } catch (_: Exception) {
            } finally {
                initLatch.countDown()
            }
            // Silently update yt-dlp binary in background so Instagram/TikTok/YouTube stay working
            try {
                YoutubeDL.getInstance().updateYoutubeDL(
                    applicationContext,
                    YoutubeDL.UpdateChannel._STABLE
                )
            } catch (_: Exception) {
            }
        }

        webView = WebView(this).apply {
            setBackgroundColor(Color.parseColor("#070B14"))
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.databaseEnabled = true
            settings.allowFileAccess = true
            settings.allowContentAccess = true
            settings.mixedContentMode = WebSettings.MIXED_CONTENT_ALWAYS_ALLOW
            addJavascriptInterface(VeloBridge(), "VeloAndroid")

            webChromeClient = WebChromeClient()
            webViewClient = object : WebViewClient() {
                override fun shouldOverrideUrlLoading(
                    view: WebView?,
                    request: WebResourceRequest?
                ): Boolean {
                    val uri = request?.url ?: return false
                    val urlStr = uri.toString()
                    if (urlStr.startsWith("file:///android_asset/")) return false
                    try {
                        startActivity(Intent(Intent.ACTION_VIEW, uri))
                    } catch (_: Exception) {
                    }
                    return true
                }

                override fun onPageFinished(view: WebView?, url: String?) {
                    super.onPageFinished(view, url)
                    pageLoaded = true
                    pendingSharedUrl?.let { shared ->
                        pendingSharedUrl = null
                        dispatchSharedUrl(shared)
                    }
                }
            }
        }

        setContentView(webView)

        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (webView.canGoBack()) webView.goBack() else finish()
            }
        })

        pendingSharedUrl = extractSharedUrl(intent)
        webView.loadUrl(LOCAL_APP_URL)

        // Silent GitHub release update check
        checkForUpdates(silentIfUpToDate = true)
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        val shared = extractSharedUrl(intent)
        if (shared != null) {
            if (pageLoaded) dispatchSharedUrl(shared) else pendingSharedUrl = shared
        }
    }

    private fun extractSharedUrl(intent: Intent?): String? {
        if (intent?.action == Intent.ACTION_SEND && intent.type == "text/plain") {
            val txt = intent.getStringExtra(Intent.EXTRA_TEXT)?.trim() ?: return null
            return URL_REGEX.find(txt)?.value ?: txt
        }
        return null
    }

    private fun dispatchSharedUrl(url: String) {
        val quoted = JSONObject.quote(url)
        runOnUiThread {
            webView.evaluateJavascript("window.onVeloSharedUrl && window.onVeloSharedUrl($quoted);", null)
        }
    }

    private fun getVeloDownloadDir(): File {
        val base = Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS)
        val dir = File(base, "Velo")
        if (!dir.exists()) dir.mkdirs()
        return dir
    }

    private fun formatSize(bytes: Long): String? {
        if (bytes <= 0) return null
        val units = arrayOf("B", "KB", "MB", "GB")
        var size = bytes.toDouble()
        for (unit in units) {
            if (size < 1024.0 || unit == units.last()) {
                return if (unit == "B") "${size.toInt()} B" else String.format("%.1f %s", size, unit)
            }
            size /= 1024.0
        }
        return null
    }

    private fun labelForHeight(h: Int): String = when (h) {
        2160 -> "4K"
        1440 -> "2K"
        else -> "${h}p"
    }

    private fun detectPlatform(url: String, extractor: String): String {
        val low = (extractor.ifEmpty { url }).lowercase()
        return when {
            "youtube" in low || "youtu.be" in low -> "YouTube"
            "tiktok" in low -> "TikTok"
            "instagram" in low -> "Instagram"
            "facebook" in low || "fb." in low -> "Facebook"
            "twitter" in low || "x.com" in low -> "X (Twitter)"
            "pinterest" in low || "pin.it" in low -> "Pinterest"
            "reddit" in low -> "Reddit"
            "snapchat" in low -> "Snapchat"
            "soundcloud" in low -> "SoundCloud"
            else -> extractor.ifEmpty { "Web" }
        }
    }

    private fun loadPersistedJobs() {
        try {
            val prefs = getSharedPreferences("velo_prefs", Context.MODE_PRIVATE)
            val raw = prefs.getString("jobs_history", null) ?: return
            val arr = JSONArray(raw)
            for (i in 0 until arr.length()) {
                val obj = arr.optJSONObject(i) ?: continue
                val id = obj.optString("id")
                if (id.isNotEmpty()) {
                    if (obj.optString("status") in listOf("queued", "downloading")) {
                        obj.put("status", "failed")
                        obj.put("error", "Interrupted")
                    }
                    jobs[id] = obj
                }
            }
        } catch (_: Exception) {
        }
    }

    private fun savePersistedJobs() {
        try {
            val sorted = jobs.values.sortedByDescending { it.optDouble("created_at", 0.0) }.take(50)
            val arr = JSONArray()
            for (j in sorted) arr.put(j)
            getSharedPreferences("velo_prefs", Context.MODE_PRIVATE)
                .edit()
                .putString("jobs_history", arr.toString())
                .apply()
        } catch (_: Exception) {
        }
    }

    private fun buildJobsPayload(): String {
        val sorted = jobs.values.sortedByDescending { it.optDouble("created_at", 0.0) }.take(50)
        val arr = JSONArray()
        for (j in sorted) arr.put(j)
        return JSONObject().put("jobs", arr).toString()
    }

    private fun broadcastJobs() {
        savePersistedJobs()
        val quoted = JSONObject.quote(buildJobsPayload())
        runOnUiThread {
            webView.evaluateJavascript("window.onVeloLocalJobs && window.onVeloLocalJobs($quoted);", null)
        }
    }

    private fun getCookiesFile(): File = File(filesDir, "cookies.txt")

    private fun cleanMediaUrl(raw: String): String {
        val u = URL_REGEX.find(raw)?.value ?: raw.trim()
        // Strip Instagram tracking query params (?igsh=..., ?vp=...) that trigger rate limits
        if ("instagram.com/" in u.lowercase() && "?" in u) {
            return u.substringBefore("?")
        }
        return u
    }

    private fun applyCookiesIfPresent(req: YoutubeDLRequest) {
        val cf = getCookiesFile()
        if (cf.exists() && cf.length() > 20) {
            req.addOption("--cookies", cf.absolutePath)
        }
    }

    private fun saveCookiesFromWebView(domain: String, rawCookieHeader: String) {
        val lines = mutableListOf("# Netscape HTTP Cookie File")
        val pairs = rawCookieHeader.split(";")
        val expiry = (System.currentTimeMillis() / 1000L) + 31536000L
        for (pair in pairs) {
            val idx = pair.indexOf('=')
            if (idx <= 0) continue
            val name = pair.substring(0, idx).trim()
            val value = pair.substring(idx + 1).trim()
            if (name.isNotEmpty() && value.isNotEmpty()) {
                lines.add(".$domain\tTRUE\t/\tTRUE\t$expiry\t$name\t$value")
            }
        }
        if (lines.size > 1) {
            getCookiesFile().writeText(lines.joinToString("\n") + "\n")
        }
    }

    @SuppressLint("SetJavaScriptEnabled")
    private fun openInstagramLoginDialog() {
        runOnUiThread {
            var dialog: AlertDialog? = null
            val loginWeb = WebView(this).apply {
                layoutParams = ViewGroup.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    (resources.displayMetrics.heightPixels * 0.72).toInt()
                )
                settings.javaScriptEnabled = true
                settings.domStorageEnabled = true
                CookieManager.getInstance().setAcceptCookie(true)
                CookieManager.getInstance().setAcceptThirdPartyCookies(this, true)
                webViewClient = object : WebViewClient() {
                    override fun onPageFinished(view: WebView?, url: String?) {
                        super.onPageFinished(view, url)
                        val cookies = CookieManager.getInstance().getCookie("https://www.instagram.com") ?: ""
                        if ("sessionid=" in cookies) {
                            CookieManager.getInstance().flush()
                            saveCookiesFromWebView("instagram.com", cookies)
                            Toast.makeText(
                                this@MainActivity,
                                "تم ربط حساب إنستجرام بنجاح! جرب فحص الرابط الآن.",
                                Toast.LENGTH_LONG
                            ).show()
                            dialog?.dismiss()
                        }
                    }
                }
                loadUrl("https://www.instagram.com/accounts/login/")
            }
            dialog = AlertDialog.Builder(this)
                .setTitle("تسجيل الدخول لإنستجرام")
                .setView(loginWeb)
                .setNegativeButton("إغلاق", null)
                .create()
            dialog.show()
        }
    }

    private fun runInspect(rawUrl: String) {
        inspectExecutor.execute {
            try {
                initLatch.await(30, TimeUnit.SECONDS)
                val url = cleanMediaUrl(rawUrl)
                if (!url.startsWith("http://", true) && !url.startsWith("https://", true)) {
                    throw IllegalArgumentException("الرابط غير صالح")
                }

                val isPlaylistUrl = ("list=" in url && ("/playlist" in url || "watch?v=" !in url)) || "/sets/" in url
                val req = YoutubeDLRequest(url).apply {
                    addOption("--dump-single-json")
                    addOption("--no-warnings")
                    applyCookiesIfPresent(this)
                    if (isPlaylistUrl) {
                        addOption("--flat-playlist")
                    } else {
                        addOption("--no-playlist")
                    }
                }
                val resp = YoutubeDL.getInstance().execute(req)
                val rawJson = resp.out.trim().lines().lastOrNull { it.startsWith("{") }
                    ?: throw RuntimeException("لم يتم العثور على وسائط في هذا الرابط")
                val info = JSONObject(rawJson)

                val result = if (isPlaylistUrl && info.optString("_type") == "playlist" && info.has("entries")) {
                    parsePlaylistInfo(url, info)
                } else {
                    parseSingleInfo(url, info)
                }

                val quoted = JSONObject.quote(result.toString())
                runOnUiThread {
                    webView.evaluateJavascript("window.onVeloInspectResult && window.onVeloInspectResult($quoted);", null)
                }
            } catch (e: Exception) {
                val msg = (e.message ?: "تعذر قراءة الرابط").take(220)
                val quoted = JSONObject.quote(msg)
                runOnUiThread {
                    webView.evaluateJavascript("window.onVeloInspectError && window.onVeloInspectError($quoted);", null)
                }
            }
        }
    }

    private fun parsePlaylistInfo(url: String, info: JSONObject): JSONObject {
        val platform = detectPlatform(url, info.optString("extractor_key"))
        val entries = info.optJSONArray("entries") ?: JSONArray()
        val items = JSONArray()
        val limit = min(entries.length(), 100)
        var firstThumb = ""
        for (i in 0 until limit) {
            val e = entries.optJSONObject(i) ?: continue
            var itemUrl = e.optString("url").ifEmpty { e.optString("webpage_url") }
            if (itemUrl.isNotEmpty() && !itemUrl.startsWith("http") && "youtube" in platform.lowercase()) {
                itemUrl = "https://www.youtube.com/watch?v=$itemUrl"
            }
            var thumb = e.optString("thumbnail")
            if (thumb.isEmpty()) {
                val thumbs = e.optJSONArray("thumbnails")
                if (thumbs != null && thumbs.length() > 0) {
                    thumb = thumbs.optJSONObject(thumbs.length() - 1)?.optString("url") ?: ""
                }
            }
            if (firstThumb.isEmpty() && thumb.isNotEmpty()) firstThumb = thumb
            items.put(JSONObject().apply {
                put("index", i + 1)
                put("url", itemUrl)
                put("title", e.optString("title", "Item ${i + 1}"))
                put("duration", e.optDouble("duration", 0.0))
                put("thumbnail", thumb)
            })
        }

        val vq = JSONArray()
        for (h in listOf(1080, 720, 480, 360)) {
            vq.put(JSONObject().apply {
                put("id", h.toString())
                put("label", labelForHeight(h))
                put("label_ar", labelForHeight(h))
                put("height", h)
                put("size", JSONObject.NULL)
                put("format_spec", "")
            })
        }
        val aq = JSONArray()
        for (br in AUDIO_BITRATES) {
            aq.put(JSONObject().apply {
                put("id", br)
                put("label", "$br kbps")
                put("label_ar", "$br kbps")
                put("size", JSONObject.NULL)
            })
        }

        return JSONObject().apply {
            put("url", url)
            put("title", info.optString("title", "$platform Playlist"))
            put("uploader", info.optString("uploader").ifEmpty { info.optString("channel") })
            put("duration", JSONObject.NULL)
            put("thumbnail", firstThumb)
            put("platform", platform)
            put("media_type", "playlist")
            put("is_playlist", true)
            put("playlist_count", items.length())
            put("playlist_items", items)
            put("video_qualities", vq)
            put("audio_qualities", aq)
            put("supports_video", true)
            put("supports_audio", true)
            put("supports_image", false)
        }
    }

    private fun safeDouble(obj: JSONObject, key: String): Double {
        if (obj.isNull(key)) return 0.0
        val v = obj.optDouble(key, 0.0)
        return if (v.isNaN() || v.isInfinite() || v < 0.0) 0.0 else v
    }

    private fun safeLong(obj: JSONObject, key: String): Long {
        if (obj.isNull(key)) return 0L
        val v = obj.optLong(key, 0L)
        return if (v < 0L) 0L else v
    }

    private fun parseSingleInfo(url: String, rawInfo: JSONObject): JSONObject {
        val info = if (rawInfo.optString("_type") == "playlist" && rawInfo.has("entries")) {
            rawInfo.optJSONArray("entries")?.optJSONObject(0) ?: rawInfo
        } else rawInfo

        val platform = detectPlatform(url, info.optString("extractor_key").ifEmpty { info.optString("extractor") })
        val duration = safeDouble(info, "duration")
        val formats = info.optJSONArray("formats") ?: JSONArray()

        var bestAudioId: String? = null
        var bestAudioSize = 0L
        var bestAudioExact = false
        var bestAudioScore = -1.0

        for (i in 0 until formats.length()) {
            val f = formats.optJSONObject(i) ?: continue
            if (f.optString("vcodec") == "none" && f.optString("acodec") !in listOf("", "none")) {
                val isM4a = if (f.optString("ext") == "m4a") 10000.0 else 0.0
                val notDrc = if ("-drc" in f.optString("format_id")) 0.0 else 1000.0
                val abr = safeDouble(f, "abr").let { if (it > 0) it else safeDouble(f, "tbr") }
                val sc = isM4a + notDrc + abr
                if (sc > bestAudioScore) {
                    bestAudioScore = sc
                    bestAudioId = f.optString("format_id")
                    val fs = safeLong(f, "filesize")
                    bestAudioExact = fs > 0L
                    bestAudioSize = if (fs > 0L) fs else safeLong(f, "filesize_approx")
                    if (bestAudioSize <= 0L && duration > 0 && abr > 0) {
                        bestAudioSize = ((abr * 1000.0 / 8.0) * duration).toLong()
                    }
                }
            }
        }
        if (bestAudioSize <= 0L && duration > 0) {
            bestAudioSize = ((128.0 * 1000.0 / 8.0) * duration).toLong()
        }

        val defaultBitrates = mapOf(
            2160 to 15000.0, 1440 to 8000.0, 1080 to 3500.0,
            720 to 1800.0, 480 to 900.0, 360 to 550.0, 240 to 300.0
        )

        data class Choice(val score: Double, val size: Long, val exact: Boolean, val fmtSpec: String)
        val heightChoice = mutableMapOf<Int, Choice>()
        var hasVideo = false

        for (i in 0 until formats.length()) {
            val f = formats.optJSONObject(i) ?: continue
            val vcodec = f.optString("vcodec")
            val h = f.optInt("height", 0)
            val w = f.optInt("width", 0)
            if (vcodec.isNotEmpty() && vcodec != "none" && h > 0) {
                hasVideo = true
                val effH = if (w > 0) min(w, h) else h
                val snapped = COMMON_HEIGHTS.firstOrNull { abs(effH - it) <= 45 } ?: continue
                val isMp4 = if (f.optString("ext") == "mp4") 100000.0 else 0.0
                val hasAudio = f.optString("acodec") !in listOf("", "none")
                val tbr = safeDouble(f, "vbr").let { if (it > 0) it else safeDouble(f, "tbr") }
                val fs = safeLong(f, "filesize")
                var sz = if (fs > 0L) fs else safeLong(f, "filesize_approx")
                if (sz <= 0L && duration > 0) {
                    val br = if (tbr > 0) tbr else (defaultBitrates[snapped] ?: 1200.0)
                    sz = ((br * 1000.0 / 8.0) * duration).toLong()
                }
                if (!hasAudio && sz > 0L && bestAudioSize > 0L) sz += bestAudioSize
                val sc = isMp4 + (if (fs > 0L) 10000.0 else 0.0) + tbr
                val prev = heightChoice[snapped]
                if (prev == null || sc > prev.score) {
                    val fid = f.optString("format_id")
                    val spec = if (fid.isNotEmpty() && !hasAudio && !bestAudioId.isNullOrEmpty()) "$fid+$bestAudioId" else fid
                    heightChoice[snapped] = Choice(sc, sz, fs > 0L && (hasAudio || bestAudioExact), spec)
                }
            }
        }

        if (!hasVideo && info.optString("ext") in listOf("mp4", "webm", "mkv", "mov")) {
            hasVideo = true
        }

        val vq = JSONArray()
        if (hasVideo) {
            if (heightChoice.isNotEmpty()) {
                val maxH = heightChoice.keys.max()
                val fallbackBr = mapOf(480 to 900.0, 360 to 550.0)
                for (extraH in listOf(480, 360)) {
                    if (extraH < maxH && extraH !in heightChoice) {
                        val est = when {
                            duration > 0 -> (((fallbackBr[extraH] ?: 600.0) * 1000.0 / 8.0) * duration).toLong()
                            (heightChoice[maxH]?.size ?: 0L) > 0L ->
                                ((heightChoice[maxH]!!.size) * (extraH.toDouble() / maxH).pow(1.6)).toLong()
                            else -> 0L
                        }
                        heightChoice[extraH] = Choice(0.0, est, false, "")
                    }
                }
                for (h in heightChoice.keys.sortedDescending()) {
                    val ch = heightChoice[h]!!
                    val szStr = formatSize(ch.size)?.let { if (ch.exact) it else "~$it" }
                    vq.put(JSONObject().apply {
                        put("id", h.toString())
                        put("label", labelForHeight(h))
                        put("label_ar", labelForHeight(h))
                        put("height", h)
                        put("size", szStr ?: JSONObject.NULL)
                        put("format_spec", ch.fmtSpec)
                    })
                }
            } else {
                val fallbackSz = formatSize(info.optLong("filesize", info.optLong("filesize_approx", 0L)))
                vq.put(JSONObject().apply {
                    put("id", "best")
                    put("label", "Best Available")
                    put("label_ar", "أعلى جودة متاحة")
                    put("height", JSONObject.NULL)
                    put("size", fallbackSz ?: JSONObject.NULL)
                    put("format_spec", "")
                })
            }
        }

        val aq = JSONArray()
        for (br in AUDIO_BITRATES) {
            val est = if (duration > 0) ((br.toDouble() * 1000.0 / 8.0) * duration).toLong() else bestAudioSize
            aq.put(JSONObject().apply {
                put("id", br)
                put("label", "$br kbps")
                put("label_ar", "$br kbps")
                put("size", formatSize(est)?.let { "~$it" } ?: JSONObject.NULL)
            })
        }

        var thumb = info.optString("thumbnail")
        if (thumb.isEmpty()) {
            val thumbs = info.optJSONArray("thumbnails")
            if (thumbs != null && thumbs.length() > 0) {
                thumb = thumbs.optJSONObject(thumbs.length() - 1)?.optString("url") ?: ""
            }
        }

        return JSONObject().apply {
            put("url", url)
            put("title", info.optString("title", "$platform Media"))
            put("uploader", info.optString("uploader").ifEmpty { info.optString("channel") })
            put("duration", if (duration > 0) duration else JSONObject.NULL)
            put("thumbnail", thumb)
            put("platform", platform)
            put("media_type", if (hasVideo) "video" else "audio")
            put("image_count", 0)
            put("image_size", JSONObject.NULL)
            put("video_qualities", vq)
            put("audio_qualities", aq)
            put("supports_video", hasVideo)
            put("supports_audio", true)
            put("supports_image", thumb.isNotEmpty())
        }
    }

    private fun runDownload(payloadJson: String) {
        val reqObj = JSONObject(payloadJson)
        val jobId = UUID.randomUUID().toString().replace("-", "").take(10)
        val url = reqObj.optString("url")
        val mode = reqObj.optString("mode", "video")
        val quality = reqObj.optString("quality", "best")
        val audioFormat = reqObj.optString("audio_format", "mp3")
        val formatSpec = reqObj.optString("format_spec", "")
        val title = reqObj.optString("title", url)
        val platform = reqObj.optString("platform", "Web")
        val thumbnail = reqObj.optString("thumbnail", "")

        val job = JSONObject().apply {
            put("id", jobId)
            put("url", url)
            put("title", title)
            put("platform", platform)
            put("thumbnail", thumbnail)
            put("mode", mode)
            put("quality", quality)
            put("audio_format", audioFormat)
            put("format_spec", formatSpec)
            put("status", "queued")
            put("percent", 0.0)
            put("speed", "")
            put("eta", "")
            put("filesize", "")
            put("error", "")
            put("file_cleaned", true)
            put("created_at", System.currentTimeMillis() / 1000.0)
        }
        jobs[jobId] = job
        broadcastJobs()

        downloadExecutor.execute {
            try {
                initLatch.await(30, TimeUnit.SECONDS)
                job.put("status", "downloading")
                broadcastJobs()

                val outDir = getVeloDownloadDir()

                if (mode == "image" && thumbnail.isNotEmpty()) {
                    val safe = title.replace(Regex("[^\\w\\s\\-\\u0600-\\u06FF]"), "").trim().take(60).ifEmpty { "velo_$jobId" }
                    val outFile = File(outDir, "$safe.jpg")
                    URL(thumbnail).openStream().use { input ->
                        outFile.outputStream().use { output -> input.copyTo(output) }
                    }
                    MediaScannerConnection.scanFile(this, arrayOf(outFile.absolutePath), null, null)
                    job.put("status", "completed")
                    job.put("percent", 100.0)
                    job.put("filepath", outFile.absolutePath)
                    job.put("filesize", formatSize(outFile.length()) ?: "")
                    broadcastJobs()
                    return@execute
                }

                val beforeFiles = outDir.listFiles()?.map { it.name }?.toSet() ?: emptySet()
                val req = YoutubeDLRequest(cleanMediaUrl(url)).apply {
                    addOption("-o", "${outDir.absolutePath}/%(title).70s [%(id)s].%(ext)s")
                    addOption("--no-playlist")
                    addOption("--no-mtime")
                    applyCookiesIfPresent(this)
                    if (mode == "audio") {
                        addOption("-x")
                        addOption("--audio-format", audioFormat)
                        addOption("--audio-quality", "${quality}K")
                    } else {
                        val fmt = when {
                            formatSpec.isNotEmpty() && quality.toIntOrNull() != null ->
                                "$formatSpec/bestvideo[height<=$quality][ext=mp4]+bestaudio[ext=m4a]/best[height<=$quality]/best"
                            quality.toIntOrNull() != null ->
                                "bestvideo[height<=$quality][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<=$quality]+bestaudio/best[height<=$quality]/best"
                            else ->
                                "bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best"
                        }
                        addOption("-f", fmt)
                        addOption("--merge-output-format", "mp4")
                    }
                }

                var lastEmit = 0L
                YoutubeDL.getInstance().execute(req, jobId) { progress, etaInSeconds, _ ->
                    val now = System.currentTimeMillis()
                    if (now - lastEmit >= 350L) {
                        lastEmit = now
                        if (progress >= 0f) job.put("percent", progress.toDouble())
                        if (etaInSeconds >= 0L) job.put("eta", "${etaInSeconds}s")
                        broadcastJobs()
                    }
                }

                val newest = outDir.listFiles()
                    ?.filter { it.isFile && it.name !in beforeFiles }
                    ?.maxByOrNull { it.lastModified() }
                    ?: outDir.listFiles()?.filter { it.isFile }?.maxByOrNull { it.lastModified() }

                if (newest != null) {
                    MediaScannerConnection.scanFile(this, arrayOf(newest.absolutePath), null, null)
                    job.put("filepath", newest.absolutePath)
                    job.put("filesize", formatSize(newest.length()) ?: "")
                }

                job.put("status", "completed")
                job.put("percent", 100.0)
                job.put("eta", "")
                broadcastJobs()
                runOnUiThread {
                    Toast.makeText(this, "تم الحفظ في Download/Velo", Toast.LENGTH_SHORT).show()
                }
            } catch (e: Exception) {
                if (job.optString("status") != "cancelled") {
                    job.put("status", "failed")
                    job.put("error", (e.message ?: "فشل التحميل").take(180))
                    job.put("eta", "")
                    broadcastJobs()
                }
            }
        }
    }

    private fun compareSemver(remote: String, local: String): Int {
        val r = remote.removePrefix("v").removePrefix("V").split(".").map { it.toIntOrNull() ?: 0 }
        val l = local.removePrefix("v").removePrefix("V").split(".").map { it.toIntOrNull() ?: 0 }
        for (i in 0..2) {
            val rv = r.getOrElse(i) { 0 }
            val lv = l.getOrElse(i) { 0 }
            if (rv != lv) return rv.compareTo(lv)
        }
        return 0
    }

    fun checkForUpdates(silentIfUpToDate: Boolean) {
        thread {
            try {
                val conn = (URL(GITHUB_RELEASES_API).openConnection() as HttpURLConnection).apply {
                    requestMethod = "GET"
                    setRequestProperty("Accept", "application/vnd.github+json")
                    setRequestProperty("User-Agent", "Velo-Android")
                    connectTimeout = 8000
                    readTimeout = 8000
                }
                if (conn.responseCode != 200) return@thread
                val body = conn.inputStream.bufferedReader().use { it.readText() }
                val json = JSONObject(body)
                val latestTag = json.optString("tag_name", "")
                val htmlUrl = json.optString("html_url", "")
                val assets = json.optJSONArray("assets")
                var apkUrl = htmlUrl
                if (assets != null) {
                    for (i in 0 until assets.length()) {
                        val a = assets.getJSONObject(i)
                        if (a.optString("name", "").endsWith(".apk")) {
                            apkUrl = a.optString("browser_download_url", htmlUrl)
                            break
                        }
                    }
                }
                if (latestTag.isNotEmpty() && compareSemver(latestTag, BuildConfig.VERSION_NAME) > 0) {
                    runOnUiThread {
                        AlertDialog.Builder(this)
                            .setTitle("تحديث جديد لـ Velo ($latestTag)")
                            .setMessage("يتوفر إصدار أحدث من تطبيق Velo. هل تريد تحميل التحديث الآن؟")
                            .setPositiveButton("تحديث الآن") { _, _ ->
                                startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(apkUrl)))
                            }
                            .setNegativeButton("لاحقًا", null)
                            .show()
                    }
                } else if (!silentIfUpToDate) {
                    runOnUiThread {
                        Toast.makeText(this, "أنت تستخدم أحدث إصدار (v${BuildConfig.VERSION_NAME})", Toast.LENGTH_SHORT).show()
                    }
                }
            } catch (_: Exception) {
            }
        }
    }

    inner class VeloBridge {
        @JavascriptInterface
        fun getAppVersion(): String = BuildConfig.VERSION_NAME

        @JavascriptInterface
        fun getClipboardText(): String {
            return try {
                val cm = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                cm.primaryClip?.getItemAt(0)?.coerceToText(this@MainActivity)?.toString() ?: ""
            } catch (_: Exception) {
                ""
            }
        }

        @JavascriptInterface
        fun inspectUrl(url: String) = runInspect(url)

        @JavascriptInterface
        fun startDownload(payloadJson: String) = runDownload(payloadJson)

        @JavascriptInterface
        fun getJobs(): String = buildJobsPayload()

        @JavascriptInterface
        fun deleteJob(jobId: String, deleteFile: Boolean) {
            val job = jobs[jobId]
            if (job != null && job.optString("status") in listOf("queued", "downloading")) {
                YoutubeDL.getInstance().destroyProcessById(jobId)
                job.put("status", "cancelled")
            } else {
                if (deleteFile && job != null) {
                    val fp = job.optString("filepath", "")
                    if (fp.isNotEmpty()) {
                        try {
                            val f = File(fp)
                            if (f.exists()) f.delete()
                        } catch (_: Exception) {
                        }
                    }
                }
                jobs.remove(jobId)
            }
            broadcastJobs()
        }

        @JavascriptInterface
        fun openFile(jobId: String) {
            val job = jobs[jobId] ?: return
            val fp = job.optString("filepath", "")
            if (fp.isEmpty()) {
                runOnUiThread {
                    Toast.makeText(this@MainActivity, "الملف غير موجود على الجهاز", Toast.LENGTH_SHORT).show()
                }
                return
            }
            val file = File(fp)
            if (!file.exists()) {
                runOnUiThread {
                    Toast.makeText(this@MainActivity, "تم حذف الملف من الجهاز", Toast.LENGTH_SHORT).show()
                }
                return
            }
            runOnUiThread {
                try {
                    val uri = FileProvider.getUriForFile(
                        this@MainActivity,
                        "${BuildConfig.APPLICATION_ID}.fileprovider",
                        file
                    )
                    val ext = file.extension.lowercase()
                    val mime = MimeTypeMap.getSingleton().getMimeTypeFromExtension(ext) ?: "*/*"
                    val intent = Intent(Intent.ACTION_VIEW).apply {
                        setDataAndType(uri, mime)
                        addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                    }
                    startActivity(Intent.createChooser(intent, "تشغيل بواسطة"))
                } catch (_: Exception) {
                    Toast.makeText(this@MainActivity, "لا يوجد تطبيق لتشغيل هذا الملف", Toast.LENGTH_SHORT).show()
                }
            }
        }

        @JavascriptInterface
        fun checkForUpdates() = this@MainActivity.checkForUpdates(silentIfUpToDate = false)

        @JavascriptInterface
        fun openInstagramLogin() = openInstagramLoginDialog()
    }
}
