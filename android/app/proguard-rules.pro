# Keep JavascriptInterface bridge methods for WebView
-keepattributes *Annotation*
-keepclassmembers class * {
    @android.webkit.JavascriptInterface <methods>;
}
-keep class com.khalid.velo.** { *; }

# Keep youtubedl-android & FFmpeg classes
-keep class com.yausername.** { *; }
-dontwarn com.yausername.**
