package com.carriez.flutter_hbb

import android.annotation.SuppressLint
import android.content.Context
import android.os.Build
import android.os.IBinder
import android.os.Process
import android.util.Log
import androidx.annotation.Keep
import dalvik.system.PathClassLoader
import kotlin.system.exitProcess

/**
 * Shizuku UserService running with elevated shell (UID 2000) or root (UID 0) privilege.
 * Mirrors scrcpy's DisplayControl / SurfaceControl reflection across Android 9-15+
 * so RustDesk can cut power to the physical screen panel (`POWER_MODE_OFF = 0`) while
 * keeping the OS awake and virtual display streaming cleanly.
 */
@Keep
@SuppressLint("PrivateApi", "BlockedPrivateApi", "SoonBlockedPrivateApi", "DiscouragedPrivateApi")
class DisplayPowerUserService : IDisplayPowerService.Stub {

    @Keep
    constructor() : super()

    @Keep
    constructor(@Suppress("UNUSED_PARAMETER") context: Context) : super()

    override fun destroy() {
        exitProcess(0)
    }

    override fun getUid(): Int {
        return Process.myUid()
    }

    override fun setDisplayPowerMode(mode: Int): Boolean {
        return try {
            val surfaceControl = Class.forName("android.view.SurfaceControl")
            val setPowerMethod = surfaceControl.getMethod(
                "setDisplayPowerMode",
                IBinder::class.java,
                java.lang.Integer.TYPE
            )
            val tokens = getPhysicalDisplayTokens(surfaceControl)
            if (tokens.isEmpty()) {
                Log.w(TAG, "No physical display token found on SDK ${Build.VERSION.SDK_INT}")
                return false
            }
            var ok = false
            for (token in tokens) {
                try {
                    setPowerMethod.invoke(null, token, mode)
                    ok = true
                } catch (t: Throwable) {
                    Log.w(TAG, "setDisplayPowerMode($mode) failed for token: ${t.message}")
                }
            }
            ok
        } catch (t: Throwable) {
            Log.e(TAG, "setDisplayPowerMode($mode) error: ${t.message}", t)
            false
        }
    }

    private fun getPhysicalDisplayTokens(surfaceControl: Class<*>): List<IBinder> {
        val tokens = mutableListOf<IBinder>()

        // 1. Android 14+ (API 34+): com.android.server.display.DisplayControl in services.jar
        if (Build.VERSION.SDK_INT >= 34) {
            try {
                val displayControl = loadDisplayControlClass()
                if (displayControl != null) {
                    val getIds = displayControl.getMethod("getPhysicalDisplayIds")
                    val getToken = displayControl.getMethod(
                        "getPhysicalDisplayToken",
                        java.lang.Long.TYPE
                    )
                    val ids = getIds.invoke(null) as? LongArray
                    if (ids != null && ids.isNotEmpty()) {
                        for (id in ids) {
                            (getToken.invoke(null, id) as? IBinder)?.let { tokens.add(it) }
                        }
                    }
                }
            } catch (t: Throwable) {
                Log.w(TAG, "Android 14+ DisplayControl reflection failed: ${t.message}")
            }
            if (tokens.isNotEmpty()) return tokens
        }

        // 2. Android 10-13 (API 29-33): SurfaceControl.getPhysicalDisplayIds / getInternalDisplayToken
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            try {
                val getIds = surfaceControl.getMethod("getPhysicalDisplayIds")
                val getToken = surfaceControl.getMethod(
                    "getPhysicalDisplayToken",
                    java.lang.Long.TYPE
                )
                val ids = getIds.invoke(null) as? LongArray
                if (ids != null && ids.isNotEmpty()) {
                    for (id in ids) {
                        (getToken.invoke(null, id) as? IBinder)?.let { tokens.add(it) }
                    }
                }
            } catch (_: Throwable) {
            }
            if (tokens.isNotEmpty()) return tokens

            try {
                val getInternal = surfaceControl.getMethod("getInternalDisplayToken")
                (getInternal.invoke(null) as? IBinder)?.let { tokens.add(it) }
            } catch (_: Throwable) {
            }
            if (tokens.isNotEmpty()) return tokens
        }

        // 3. Android 9 (API 28) fallback: SurfaceControl.getBuiltInDisplay(0)
        try {
            val getBuiltIn = surfaceControl.getMethod("getBuiltInDisplay", java.lang.Integer.TYPE)
            (getBuiltIn.invoke(null, 0) as? IBinder)?.let { tokens.add(it) }
        } catch (_: Throwable) {
        }

        return tokens
    }

    private fun loadDisplayControlClass(): Class<*>? {
        // Preferred scrcpy trick: com.android.internal.os.ClassLoaderFactory
        try {
            val factory = Class.forName("com.android.internal.os.ClassLoaderFactory")
            val create = factory.getDeclaredMethod(
                "createClassLoader",
                String::class.java,
                String::class.java,
                String::class.java,
                ClassLoader::class.java,
                java.lang.Integer.TYPE,
                java.lang.Boolean.TYPE,
                String::class.java
            )
            val cl = create.invoke(
                null,
                "/system/framework/services.jar",
                null,
                null,
                ClassLoader.getSystemClassLoader(),
                0,
                true,
                null
            ) as? ClassLoader
            if (cl != null) {
                return cl.loadClass("com.android.server.display.DisplayControl")
            }
        } catch (_: Throwable) {
        }

        // Fallback 1: PathClassLoader
        try {
            val cl = PathClassLoader(
                "/system/framework/services.jar",
                ClassLoader.getSystemClassLoader()
            )
            return cl.loadClass("com.android.server.display.DisplayControl")
        } catch (_: Throwable) {
        }

        // Fallback 2: direct Class.forName
        return try {
            Class.forName("com.android.server.display.DisplayControl")
        } catch (_: Throwable) {
            null
        }
    }

    companion object {
        private const val TAG = "DisplayPowerUserSvc"
    }
}
