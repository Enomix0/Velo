package com.khalid.velo

import android.annotation.SuppressLint
import android.app.AlertDialog
import android.app.DownloadManager
import android.content.Intent
import android.graphics.Color
import android.net.Uri
import android.os.Bundle
import android.os.Environment
import android.webkit.CookieManager
import android.webkit.JavascriptInterface
import android.webkit.URLUtil
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Toast
import androidx.activity.OnBackPressedCallback
import androidx.appcompat.app.AppCompatActivity
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder
import kotlin.concurrent.thread

class MainActivity : AppCompatActivity() {

    companion object {
        private const val BASE_URL = "https://velo-ca0ab.containers.snapdeploy.app"
        private const val GITHUB_RELEASES_API =
            "https://api.github.com/repos/Khalid055397/Velo/releases/latest"
    }

    private lateinit var webView: WebView

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        webView = WebView(this).apply {
            setBackgroundColor(Color.parseColor("#070B14"))
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.databaseEnabled = true
            settings.cacheMode = WebSettings.LOAD_DEFAULT
            settings.mediaPlaybackRequiresUserGesture = false
            addJavascriptInterface(VeloBridge(), "VeloAndroid")

            webChromeClient = WebChromeClient()
            webViewClient = object : WebViewClient() {
                override fun shouldOverrideUrlLoading(
                    view: WebView?,
                    request: WebResourceRequest?
                ): Boolean {
                    val uri = request?.url ?: return false
                    val urlStr = uri.toString()
                    if (urlStr.startsWith(BASE_URL)) {
                        return false
                    }
                    // Open external links (social profiles, GitHub releases) in system browser/app
                    try {
                        startActivity(Intent(Intent.ACTION_VIEW, uri))
                    } catch (_: Exception) {
                    }
                    return true
                }
            }

            setDownloadListener { url, userAgent, contentDisposition, mimeType, _ ->
                startNativeDownload(url, userAgent, contentDisposition, mimeType)
            }
        }

        setContentView(webView)

        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (webView.canGoBack()) webView.goBack() else finish()
            }
        })

        val sharedUrl = extractSharedUrl(intent)
        if (sharedUrl != null) {
            loadWithSharedUrl(sharedUrl)
        } else {
            webView.loadUrl(BASE_URL)
        }

        // Silent auto-update check on startup
        checkForUpdates(silentIfUpToDate = true)
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        val sharedUrl = extractSharedUrl(intent)
        if (sharedUrl != null) {
            loadWithSharedUrl(sharedUrl)
        }
    }

    private fun extractSharedUrl(intent: Intent?): String? {
        if (intent?.action == Intent.ACTION_SEND && intent.type == "text/plain") {
            val sharedText = intent.getStringExtra(Intent.EXTRA_TEXT)?.trim()
            if (!sharedText.isNullOrEmpty()) return sharedText
        }
        return null
    }

    private fun loadWithSharedUrl(sharedText: String) {
        val encoded = URLEncoder.encode(sharedText, "UTF-8")
        webView.loadUrl("$BASE_URL/?url=$encoded")
    }

    private fun startNativeDownload(
        url: String,
        userAgent: String?,
        contentDisposition: String?,
        mimeType: String?
    ) {
        try {
            val fileName = URLUtil.guessFileName(url, contentDisposition, mimeType)
            val request = DownloadManager.Request(Uri.parse(url)).apply {
                setMimeType(mimeType ?: "application/octet-stream")
                val cookies = CookieManager.getInstance().getCookie(url)
                if (!cookies.isNullOrEmpty()) addRequestHeader("Cookie", cookies)
                if (!userAgent.isNullOrEmpty()) addRequestHeader("User-Agent", userAgent)
                setTitle(fileName)
                setDescription("Velo Download")
                setNotificationVisibility(
                    DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED
                )
                setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, fileName)
            }
            val dm = getSystemService(DOWNLOAD_SERVICE) as DownloadManager
            dm.enqueue(request)
            Toast.makeText(this, "جاري التحميل: $fileName", Toast.LENGTH_SHORT).show()
        } catch (e: Exception) {
            Toast.makeText(this, "تعذر بدء التحميل: ${e.message}", Toast.LENGTH_LONG).show()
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
                if (conn.responseCode != 200) {
                    if (!silentIfUpToDate) {
                        runOnUiThread {
                            Toast.makeText(this, "أنت تستخدم أحدث إصدار (v${BuildConfig.VERSION_NAME})", Toast.LENGTH_SHORT).show()
                        }
                    }
                    return@thread
                }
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
                        Toast.makeText(this, "أنت تستخدم أحدث إصدار بالفعل (v${BuildConfig.VERSION_NAME})", Toast.LENGTH_SHORT).show()
                    }
                }
            } catch (_: Exception) {
                if (!silentIfUpToDate) {
                    runOnUiThread {
                        Toast.makeText(this, "تعذر التحقق من التحديثات حاليًا", Toast.LENGTH_SHORT).show()
                    }
                }
            }
        }
    }

    inner class VeloBridge {
        @JavascriptInterface
        fun getAppVersion(): String = BuildConfig.VERSION_NAME

        @JavascriptInterface
        fun checkForUpdates() {
            this@MainActivity.checkForUpdates(silentIfUpToDate = false)
        }
    }
}
