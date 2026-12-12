package com.khalid.velo

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.media.MediaScannerConnection
import android.os.Build
import android.os.Environment
import android.os.IBinder
import androidx.core.app.NotificationCompat
import com.yausername.ffmpeg.FFmpeg
import com.yausername.youtubedl_android.YoutubeDL
import com.yausername.youtubedl_android.YoutubeDLRequest
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.net.URL
import java.util.UUID
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger
import kotlin.concurrent.thread

object VeloDownloadStore {
    val jobs = ConcurrentHashMap<String, JSONObject>()
    val initLatch = CountDownLatch(1)
    @Volatile private var initStarted = false
    @Volatile var onJobsChanged: ((String) -> Unit)? = null

    fun ensureInit(context: Context) {
        if (initStarted) return
        synchronized(this) {
            if (initStarted) return
            initStarted = true
            val appCtx = context.applicationContext
            loadPersistedJobs(appCtx)
            thread {
                try {
                    YoutubeDL.getInstance().init(appCtx)
                    FFmpeg.getInstance().init(appCtx)
                } catch (_: Exception) {
                } finally {
                    initLatch.countDown()
                }
                // Only check yt-dlp self-update once every 3 days, delayed 15s so it never slows down inspect
                try {
                    val prefs = appCtx.getSharedPreferences("velo_prefs", Context.MODE_PRIVATE)
                    val last = prefs.getLong("last_ytdlp_update", 0L)
                    val now = System.currentTimeMillis()
                    if (now - last > 3L * 24 * 60 * 60 * 1000) {
                        Thread.sleep(15000L)
                        YoutubeDL.getInstance().updateYoutubeDL(appCtx, YoutubeDL.UpdateChannel._STABLE)
                        prefs.edit().putLong("last_ytdlp_update", System.currentTimeMillis()).apply()
                    }
                } catch (_: Exception) {
                }
            }
        }
    }

    fun loadPersistedJobs(context: Context) {
        if (jobs.isNotEmpty()) return
        try {
            val prefs = context.getSharedPreferences("velo_prefs", Context.MODE_PRIVATE)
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

    fun savePersistedJobs(context: Context) {
        try {
            val sorted = jobs.values.sortedByDescending { it.optDouble("created_at", 0.0) }.take(50)
            val arr = JSONArray()
            for (j in sorted) arr.put(j)
            context.getSharedPreferences("velo_prefs", Context.MODE_PRIVATE)
                .edit()
                .putString("jobs_history", arr.toString())
                .apply()
        } catch (_: Exception) {
        }
    }

    fun buildJobsPayload(): String {
        val sorted = jobs.values.sortedByDescending { it.optDouble("created_at", 0.0) }.take(50)
        val arr = JSONArray()
        for (j in sorted) arr.put(j)
        return JSONObject().put("jobs", arr).toString()
    }

    fun notifyChanged(context: Context) {
        savePersistedJobs(context)
        onJobsChanged?.invoke(buildJobsPayload())
    }

    fun formatSize(bytes: Long): String? {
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
}

class DownloadForegroundService : Service() {

    companion object {
        private const val CHANNEL_ID = "velo_downloads_channel"
        private const val NOTIF_ID = 2040
        private const val EXTRA_PAYLOAD = "payload_json"
        private val URL_REGEX = Regex("https?://[^\\s<>\"']+", RegexOption.IGNORE_CASE)

        fun enqueue(context: Context, payloadJson: String) {
            val intent = Intent(context, DownloadForegroundService::class.java).apply {
                putExtra(EXTRA_PAYLOAD, payloadJson)
            }
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                context.startForegroundService(intent)
            } else {
                context.startService(intent)
            }
        }
    }

    private val executor = Executors.newFixedThreadPool(2)
    private val activeCount = AtomicInteger(0)

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        VeloDownloadStore.ensureInit(this)
        createChannel()
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        val payloadJson = intent?.getStringExtra(EXTRA_PAYLOAD)
        if (payloadJson.isNullOrEmpty()) {
            if (activeCount.get() <= 0) stopSelf()
            return START_NOT_STICKY
        }

        val notif = buildNotification("Velo", "جاري بدء التحميل...", 0, true)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            startForeground(NOTIF_ID, notif, ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC)
        } else {
            startForeground(NOTIF_ID, notif)
        }

        runDownload(payloadJson)
        return START_NOT_STICKY
    }

    private fun createChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val nm = getSystemService(NotificationManager::class.java)
            val ch = NotificationChannel(
                CHANNEL_ID,
                "Velo Downloads",
                NotificationManager.IMPORTANCE_LOW
            ).apply {
                description = "Background media downloads"
            }
            nm.createNotificationChannel(ch)
        }
    }

    private fun buildNotification(title: String, text: String, progress: Int, indeterminate: Boolean): Notification {
        val openIntent = Intent(this, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
        }
        val pi = PendingIntent.getActivity(
            this, 0, openIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        return NotificationCompat.Builder(this, CHANNEL_ID)
            .setSmallIcon(R.mipmap.ic_launcher)
            .setContentTitle(title.take(48))
            .setContentText(text)
            .setContentIntent(pi)
            .setOngoing(true)
            .setOnlyAlertOnce(true)
            .setProgress(100, progress, indeterminate)
            .build()
    }

    private fun updateNotification(title: String, text: String, progress: Int) {
        val nm = getSystemService(NotificationManager::class.java)
        nm.notify(NOTIF_ID, buildNotification(title, text, progress, progress <= 0))
    }

    private fun notifyCompleted(title: String, size: String) {
        val openIntent = Intent(this, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
        }
        val pi = PendingIntent.getActivity(
            this, 1, openIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        val doneNotif = NotificationCompat.Builder(this, CHANNEL_ID)
            .setSmallIcon(R.mipmap.ic_launcher)
            .setContentTitle("اكتمل التحميل ✓")
            .setContentText(if (size.isNotEmpty()) "${title.take(40)} ($size)" else title.take(48))
            .setContentIntent(pi)
            .setAutoCancel(true)
            .build()
        val nm = getSystemService(NotificationManager::class.java)
        nm.notify((System.currentTimeMillis() % 100000).toInt() + 3000, doneNotif)
    }

    private fun cleanUrl(raw: String): String {
        val u = URL_REGEX.find(raw)?.value ?: raw.trim()
        return if ("instagram.com/" in u.lowercase() && "?" in u) u.substringBefore("?") else u
    }

    private fun getVeloDownloadDir(): File {
        val base = Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS)
        val dir = File(base, "Velo")
        if (!dir.exists()) dir.mkdirs()
        return dir
    }

    private fun runDownload(payloadJson: String) {
        val reqObj = JSONObject(payloadJson)
        val jobId = UUID.randomUUID().toString().replace("-", "").take(10)
        val url = reqObj.optString("url")
        val mode = reqObj.optString("mode", "video")
        val quality = reqObj.optString("quality", "best")
        val audioFormat = reqObj.optString("audio_format", "m4a")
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
        VeloDownloadStore.jobs[jobId] = job
        VeloDownloadStore.notifyChanged(this)
        activeCount.incrementAndGet()

        executor.execute {
            try {
                VeloDownloadStore.initLatch.await(30, TimeUnit.SECONDS)
                job.put("status", "downloading")
                VeloDownloadStore.notifyChanged(this)
                updateNotification(title, "جاري التحميل...", 0)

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
                    job.put("filesize", VeloDownloadStore.formatSize(outFile.length()) ?: "")
                    VeloDownloadStore.notifyChanged(this)
                    return@execute
                }

                val beforeFiles = outDir.listFiles()?.map { it.name }?.toSet() ?: emptySet()
                val req = YoutubeDLRequest(cleanUrl(url)).apply {
                    addOption("-o", "${outDir.absolutePath}/%(title).70s [%(id)s].%(ext)s")
                    addOption("--no-playlist")
                    addOption("--no-mtime")
                    addOption("--no-check-certificates")
                    val cf = File(filesDir, "cookies.txt")
                    if (cf.exists() && cf.length() > 20) {
                        addOption("--cookies", cf.absolutePath)
                    }
                    if (mode == "audio") {
                        // Compact studio-grade audio: M4A (direct AAC ~7.5MB/8m) or VBR MP3 (~11MB/8m)
                        if (audioFormat == "m4a") {
                            addOption("-f", "bestaudio[ext=m4a]/bestaudio/best")
                            addOption("-x")
                            addOption("--audio-format", "m4a")
                            // VBR quality: 2 (~160k AAC = transparent to 320k MP3) or 6 (~96k AAC compact)
                            addOption("--audio-quality", if (quality == "320") "2" else "6")
                        } else {
                            addOption("-f", "bestaudio/best")
                            addOption("-x")
                            addOption("--audio-format", "mp3")
                            // VBR quality: 2 (~190k VBR MP3 = indistinguishable from 320k CBR at ~40% smaller size) or 6 (~115k VBR)
                            addOption("--audio-quality", if (quality == "320") "2" else "6")
                        }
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
                    if (now - lastEmit >= 400L) {
                        lastEmit = now
                        val pct = if (progress >= 0f) progress.toInt().coerceIn(0, 100) else 0
                        if (progress >= 0f) job.put("percent", progress.toDouble())
                        if (etaInSeconds >= 0L) job.put("eta", "${etaInSeconds}s")
                        VeloDownloadStore.notifyChanged(this)
                        updateNotification(title, "جاري التحميل... $pct%", pct)
                    }
                }

                val newest = outDir.listFiles()
                    ?.filter { it.isFile && it.name !in beforeFiles }
                    ?.maxByOrNull { it.lastModified() }
                    ?: outDir.listFiles()?.filter { it.isFile }?.maxByOrNull { it.lastModified() }

                if (newest != null) {
                    MediaScannerConnection.scanFile(this, arrayOf(newest.absolutePath), null, null)
                    job.put("filepath", newest.absolutePath)
                    job.put("filesize", VeloDownloadStore.formatSize(newest.length()) ?: "")
                }

                job.put("status", "completed")
                job.put("percent", 100.0)
                job.put("eta", "")
                VeloDownloadStore.notifyChanged(this)
                notifyCompleted(title, job.optString("filesize", ""))
            } catch (e: Exception) {
                if (job.optString("status") != "cancelled") {
                    job.put("status", "failed")
                    job.put("error", (e.message ?: "فشل التحميل").take(180))
                    job.put("eta", "")
                    VeloDownloadStore.notifyChanged(this)
                }
            } finally {
                if (activeCount.decrementAndGet() <= 0) {
                    stopForeground(STOP_FOREGROUND_REMOVE)
                    stopSelf()
                }
            }
        }
    }
}
