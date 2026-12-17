package com.carriez.flutter_hbb

import android.content.ComponentName
import android.content.Context
import android.content.ServiceConnection
import android.content.pm.PackageManager
import android.graphics.PixelFormat
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.provider.Settings
import android.util.Log
import android.view.Gravity
import android.view.View
import android.view.WindowManager
import rikka.shizuku.Shizuku

/**
 * Coordinates Android remote-session privacy protection (P4):
 *  1. When Shizuku is running, authorized, and enabled by user: uses DisplayPowerUserService
 *     (UID 2000/0) to invoke SurfaceControl.setDisplayPowerMode(POWER_MODE_OFF = 0) for true
 *     physical screen-off + touch panel power-down.
 *  2. Automatic graceful fallback (when Shizuku is inactive/unauthorized/unsupported by ROM):
 *     attaches a 1x1 non-touchable transparent overlay with `screenBrightness = 0.004f` to dim
 *     the physical backlight without affecting MediaProjection capture or Accessibility input.
 */
object AndroidPrivacyHelper {
    private const val TAG = "AndroidPrivacyHelper"
    private const val PREFS_NAME = "rustdesk_custom_privacy"
    private const val KEY_SHIZUKU_ENABLED = "shizuku_screen_off_enabled"
    const val SHIZUKU_PERMISSION_REQUEST_CODE = 42071

    private const val POWER_MODE_OFF = 0
    private const val POWER_MODE_NORMAL = 2

    private val mainHandler = Handler(Looper.getMainLooper())
    private var dimOverlayView: View? = null

    @Volatile
    private var powerService: IDisplayPowerService? = null

    @Volatile
    private var isBinding: Boolean = false

    @Volatile
    private var pendingPowerMode: Int? = null

    @Volatile
    private var boundArgs: Shizuku.UserServiceArgs? = null

    @Volatile
    private var appContextRef: Context? = null

    private val serviceConnection = object : ServiceConnection {
        override fun onServiceConnected(name: ComponentName?, binder: IBinder?) {
            isBinding = false
            val svc = if (binder != null && binder.pingBinder()) {
                IDisplayPowerService.Stub.asInterface(binder)
            } else {
                null
            }
            powerService = svc
            val mode = pendingPowerMode
            pendingPowerMode = null
            if (svc != null && mode != null) {
                try {
                    val ok = svc.setDisplayPowerMode(mode)
                    Log.i(TAG, "Shizuku setDisplayPowerMode($mode) => $ok (uid=${svc.uid})")
                    if (ok && mode == POWER_MODE_OFF) {
                        appContextRef?.let { removeDimOverlay(it) }
                    }
                } catch (t: Throwable) {
                    Log.w(TAG, "Shizuku setDisplayPowerMode($mode) failed: ${t.message}")
                }
            }
        }

        override fun onServiceDisconnected(name: ComponentName?) {
            isBinding = false
            powerService = null
        }
    }

    fun isShizukuRunning(): Boolean {
        return try {
            Shizuku.pingBinder()
        } catch (_: Throwable) {
            false
        }
    }

    fun isShizukuGranted(): Boolean {
        return try {
            if (!Shizuku.pingBinder()) return false
            if (Shizuku.isPreV11()) return false
            Shizuku.checkSelfPermission() == PackageManager.PERMISSION_GRANTED
        } catch (_: Throwable) {
            false
        }
    }

    fun isShizukuScreenOffEnabled(context: Context): Boolean {
        val prefs = context.applicationContext.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
        return prefs.getBoolean(KEY_SHIZUKU_ENABLED, true)
    }

    fun setShizukuScreenOffEnabled(context: Context, enabled: Boolean) {
        val prefs = context.applicationContext.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
        prefs.edit().putBoolean(KEY_SHIZUKU_ENABLED, enabled).apply()
    }

    fun requestShizukuPermission(): Boolean {
        return try {
            if (!Shizuku.pingBinder() || Shizuku.isPreV11()) return false
            if (Shizuku.checkSelfPermission() == PackageManager.PERMISSION_GRANTED) return true
            if (Shizuku.shouldShowRequestPermissionRationale()) {
                Log.i(TAG, "User previously denied Shizuku permission")
            }
            Shizuku.requestPermission(SHIZUKU_PERMISSION_REQUEST_CODE)
            true
        } catch (t: Throwable) {
            Log.w(TAG, "requestShizukuPermission error: ${t.message}")
            false
        }
    }

    fun getStatusMap(context: Context): Map<String, Any> {
        val running = isShizukuRunning()
        val granted = running && isShizukuGranted()
        val enabled = isShizukuScreenOffEnabled(context)
        return mapOf(
            "running" to running,
            "granted" to granted,
            "enabled" to enabled
        )
    }

    fun enterPrivacyMode(context: Context) {
        val appCtx = context.applicationContext
        appContextRef = appCtx

        // Always apply zero-latency ultra-dim backlight fallback first; if Shizuku succeeds in
        // powering off the physical panel, the dim overlay is removed automatically.
        attachDimOverlay(appCtx)

        if (isShizukuScreenOffEnabled(appCtx) && isShizukuGranted()) {
            applyShizukuPowerMode(appCtx, POWER_MODE_OFF)
        }
    }

    fun exitPrivacyMode(context: Context, keepScreenOff: Boolean) {
        val appCtx = context.applicationContext
        removeDimOverlay(appCtx)
        pendingPowerMode = null

        val svc = powerService
        if (!keepScreenOff && svc != null) {
            try {
                svc.setDisplayPowerMode(POWER_MODE_NORMAL)
            } catch (t: Throwable) {
                Log.w(TAG, "Restore POWER_MODE_NORMAL failed: ${t.message}")
            }
        }
        unbindShizukuService()
    }

    private fun applyShizukuPowerMode(context: Context, mode: Int) {
        val svc = powerService
        if (svc != null && svc.asBinder().pingBinder()) {
            try {
                val ok = svc.setDisplayPowerMode(mode)
                Log.i(TAG, "Shizuku setDisplayPowerMode($mode) => $ok")
                if (ok && mode == POWER_MODE_OFF) {
                    removeDimOverlay(context)
                }
                return
            } catch (t: Throwable) {
                Log.w(TAG, "Cached Shizuku service call failed, rebinding: ${t.message}")
                powerService = null
            }
        }

        pendingPowerMode = mode
        if (isBinding) return

        try {
            val args = Shizuku.UserServiceArgs(
                ComponentName(context.packageName, DisplayPowerUserService::class.java.name)
            )
                .tag("rustdesk_display_power")
                .daemon(false)
                .processNameSuffix("display_power")
                .debuggable(false)
                .version(1)
            boundArgs = args
            isBinding = true
            Shizuku.bindUserService(args, serviceConnection)
        } catch (t: Throwable) {
            isBinding = false
            pendingPowerMode = null
            Log.w(TAG, "Shizuku.bindUserService failed, keeping dim fallback: ${t.message}")
        }
    }

    private fun unbindShizukuService() {
        val args = boundArgs ?: return
        boundArgs = null
        powerService = null
        isBinding = false
        try {
            if (isShizukuRunning()) {
                Shizuku.unbindUserService(args, serviceConnection, true)
            }
        } catch (_: Throwable) {
        }
    }

    private fun attachDimOverlay(context: Context) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M && !Settings.canDrawOverlays(context)) {
            return
        }
        mainHandler.post {
            if (dimOverlayView != null) return@post
            try {
                val wm = context.getSystemService(Context.WINDOW_SERVICE) as WindowManager
                val type = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                    WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
                } else {
                    @Suppress("DEPRECATION")
                    WindowManager.LayoutParams.TYPE_PHONE
                }
                val lp = WindowManager.LayoutParams(
                    1,
                    1,
                    type,
                    WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or
                        WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE or
                        WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
                    PixelFormat.TRANSLUCENT
                ).apply {
                    gravity = Gravity.TOP or Gravity.START
                    screenBrightness = 0.004f
                }
                val view = View(context)
                wm.addView(view, lp)
                dimOverlayView = view
                Log.d(TAG, "Ultra-dim anti-peeking overlay attached")
            } catch (t: Throwable) {
                Log.w(TAG, "Failed to attach ultra-dim overlay: ${t.message}")
            }
        }
    }

    private fun removeDimOverlay(context: Context) {
        mainHandler.post {
            val view = dimOverlayView ?: return@post
            dimOverlayView = null
            try {
                val wm = context.getSystemService(Context.WINDOW_SERVICE) as WindowManager
                wm.removeViewImmediate(view)
                Log.d(TAG, "Ultra-dim anti-peeking overlay removed")
            } catch (t: Throwable) {
                Log.w(TAG, "Failed to remove ultra-dim overlay: ${t.message}")
            }
        }
    }
}
