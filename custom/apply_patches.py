#!/usr/bin/env python3
"""
Apply custom RustDesk modifications cleanly and idempotently.

Included patches (keeping all security/anti-brute-force D1/D2 & B3 protections intact,
and preserving official update check):
  1. [B1] Remove Android 12s ScamWarningDialog when starting screen sharing service.
  2. [B2] Simplify Android service startup dialogs (skip forced log-folder / file-transfer
          wizard & redundant pre-start confirmation dialog; keep OS permission prompts).
  3. [E2] Unlock `hide_cm` (Hide connection management window) for self-hosted OSS servers
          on Desktop (both Rust IPC backend and Flutter Settings UI).
  4. [P1] Windows auto-privacy mode on interactive remote sessions (once desktop is unlocked:
          blacks out physical monitors via WDA_EXCLUDEFROMCAPTURE and blocks local keyboard/mouse;
          manual toolbar toggle overrides cleanly; respects host `Enable privacy mode` permission).
  5. [P2] Default-enable `lock_after_session_end` on both host & controller UI, and enforce
          zero-flash disconnect order (lock Windows workstation BEFORE lifting privacy curtain).
  6. [P3] Android auto-lock on session end via AccessibilityService `GLOBAL_ACTION_LOCK_SCREEN`
          (Android 9+ / API 28+) and expose the toolbar toggle for Android peers.
"""

import argparse
import os
import sys


def patch_file(root: str, rel_path: str, name: str, old: str, new: str) -> None:
    full_path = os.path.join(root, rel_path)
    if not os.path.isfile(full_path):
        raise RuntimeError(f"[{name}] Missing target file: {rel_path}")

    with open(full_path, "rb") as f:
        raw = f.read()

    eol = "\r\n" if b"\r\n" in raw else "\n"
    text = raw.decode("utf-8").replace("\r\n", "\n")

    if new in text:
        print(f"[OK] {name} ({rel_path}): already applied")
        return

    count = text.count(old)
    if count != 1:
        raise RuntimeError(
            f"[FAIL] {name} ({rel_path}): expected 1 match for target snippet, found {count}"
        )

    updated = text.replace(old, new, 1)
    if eol == "\r\n":
        updated = updated.replace("\n", "\r\n")

    with open(full_path, "wb") as f:
        f.write(updated.encode("utf-8"))

    print(f"[APPLIED] {name} ({rel_path})")


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply custom RustDesk patches.")
    parser.add_argument(
        "--root",
        default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        help="Path to RustDesk repository root",
    )
    parser.add_argument(
        "--allow-https-21114",
        action="store_true",
        help="Optional [E4]: keep :21114 port on https:// API Server URLs",
    )
    args = parser.parse_args()
    root = os.path.abspath(args.root)
    print(f"Applying custom patches to: {root}")

    # 1a. [B1] Android Start service button: bypass 12s ScamWarningDialog
    patch_file(
        root,
        "flutter/lib/mobile/pages/server_page.dart",
        "B1-start-button",
        """            ElevatedButton.icon(
                icon: const Icon(Icons.play_arrow),
                onPressed: () {
                  if (gFFI.userModel.userName.value.isEmpty &&
                      bind.mainGetLocalOption(key: "show-scam-warning") !=
                          "N") {
                    showScamWarning(context, serverModel);
                  } else {
                    serverModel.toggleService();
                  }
                },
                label: Text(translate("Start service")))""",
        """            ElevatedButton.icon(
                icon: const Icon(Icons.play_arrow),
                onPressed: () {
                  serverModel.toggleService();
                },
                label: Text(translate("Start service")))""",
    )

    # 1b. [B1] Android Screen Capture switch: bypass 12s ScamWarningDialog
    patch_file(
        root,
        "flutter/lib/mobile/pages/server_page.dart",
        "B1-screen-capture-switch",
        """          if (!hideStopService || !serverModel.mediaOk)
            PermissionRow(
                translate("Screen Capture"),
                serverModel.mediaOk,
                !serverModel.mediaOk &&
                        gFFI.userModel.userName.value.isEmpty &&
                        bind.mainGetLocalOption(key: "show-scam-warning") != "N"
                    ? () => showScamWarning(context, serverModel)
                    : serverModel.toggleService),""",
        """          if (!hideStopService || !serverModel.mediaOk)
            PermissionRow(
                translate("Screen Capture"),
                serverModel.mediaOk,
                serverModel.toggleService),""",
    )

    # 2. [B2] Simplify Android toggleService startup dialogs
    patch_file(
        root,
        "flutter/lib/models/server_model.dart",
        "B2-simplify-android-start",
        """    } else {
      if (isAndroid) {
        try {
          await AndroidDocuments.requireLogFolder();
          await showAndroidFileTransferSetup(gFFI);
        } catch (_) {
          debugPrint('Folder setup failed; continuing service startup');
        }
      }
      await checkRequestNotificationPermission();
      if (bind.mainGetLocalOption(key: kOptionDisableFloatingWindow) != 'Y') {
        await checkFloatingWindowPermission();
      }
      final res = await parent.target?.dialogManager
          .show<bool>((setState, close, context) {
        submit() => close(true);
        return CustomAlertDialog(
          title: Row(children: [
            const Icon(Icons.warning_amber_sharp,
                color: Colors.redAccent, size: 28),
            const SizedBox(width: 10),
            Text(translate("Warning")),
          ]),
          content: Text(translate("android_service_will_start_tip")),
          actions: [
            dialogButton("Cancel", onPressed: close, isOutline: true),
            dialogButton("OK", onPressed: submit),
          ],
          onSubmit: submit,
          onCancel: close,
        );
      });
      if (res == true) {
        startService();
      }
    }""",
        """    } else {
      await checkRequestNotificationPermission();
      if (bind.mainGetLocalOption(key: kOptionDisableFloatingWindow) != 'Y') {
        await checkFloatingWindowPermission();
      }
      startService();
    }""",
    )

    # 3a. [E2] Unlock hide_cm in Rust IPC (no Pro/custom-client gate)
    patch_file(
        root,
        "src/ipc.rs",
        "E2-unlock-hide-cm-ipc",
        """                } else if name == "hide_cm" {
                    value = if crate::hbbs_http::sync::is_pro() || crate::common::is_custom_client()
                    {
                        Some(hbb_common::password_security::hide_cm().to_string())
                    } else {
                        None
                    };""",
        """                } else if name == "hide_cm" {
                    value = Some(hbb_common::password_security::hide_cm().to_string());""",
    )

    # 3b. [E2] Expose hide_cm checkbox in Desktop Settings -> Security
    patch_file(
        root,
        "flutter/lib/desktop/pages/desktop_setting_page.dart",
        "E2-enable-hide-cm-ui",
        """            // if (usePassword)
            //   hide_cm(!locked).marginOnly(left: _kContentHSubMargin - 6),""",
        """            if (usePassword)
              hide_cm(!locked).marginOnly(left: _kContentHSubMargin - 6),""",
    )

    # 3c. [E2] Keep ServerModel.hideCm synced with allow-hide-cm option on Desktop
    patch_file(
        root,
        "flutter/lib/models/server_model.dart",
        "E2-sync-hide-cm-read",
        """    /*
    var hideCm = option2bool(
        'allow-hide-cm', await bind.mainGetOption(key: 'allow-hide-cm'));
    if (!(approveMode == 'password' &&
        verificationMethod == kUsePermanentPassword)) {
      hideCm = false;
    }
    */""",
        """    var nextHideCm = isDesktop
        ? option2bool(
            'allow-hide-cm', await bind.mainGetOption(key: 'allow-hide-cm'))
        : false;
    if (!(approveMode == 'password' &&
        verificationMethod == kUsePermanentPassword)) {
      nextHideCm = false;
    }""",
    )

    patch_file(
        root,
        "flutter/lib/models/server_model.dart",
        "E2-sync-hide-cm-apply",
        """    /*
    if (_hideCm != hideCm) {
      _hideCm = hideCm;
      if (desktopType == DesktopType.cm) {
        if (hideCm) {
          await hideCmWindow();
        } else {
          await showCmWindow();
        }
      }
      update = true;
    }
    */""",
        """    if (isDesktop && hideCm != nextHideCm) {
      hideCm = nextHideCm;
      if (desktopType == DesktopType.cm) {
        if (hideCm) {
          await hideCmWindow();
        } else {
          await showCmWindow();
        }
      }
      update = true;
    }""",
    )

    # 4a. [P1+P2] Connection struct: add Windows auto_privacy_pending & retry counter
    patch_file(
        root,
        "src/server/connection.rs",
        "P1-connection-field",
        """    #[cfg(windows)]
    privacy_preparation: Option<(
        String,
        hbb_common::tokio::sync::oneshot::Receiver<ResultType<Option<u32>>>,
    )>,
    control_permissions: Option<ControlPermissions>,""",
        """    #[cfg(windows)]
    privacy_preparation: Option<(
        String,
        hbb_common::tokio::sync::oneshot::Receiver<ResultType<Option<u32>>>,
    )>,
    #[cfg(windows)]
    auto_privacy_pending: bool,
    #[cfg(windows)]
    auto_privacy_attempts: u8,
    control_permissions: Option<ControlPermissions>,""",
    )

    # 4b. [P1+P2] Connection::start init: enable auto_privacy_pending & default lock_after_session_end=true
    patch_file(
        root,
        "src/server/connection.rs",
        "P1P2-connection-init",
        """            #[cfg(windows)]
            privacy_preparation: None,
            control_permissions,
            last_test_delay: None,
            network_delay: 0,
            lock_after_session_end: false,""",
        """            #[cfg(windows)]
            privacy_preparation: None,
            #[cfg(windows)]
            auto_privacy_pending: true,
            #[cfg(windows)]
            auto_privacy_attempts: 0,
            control_permissions,
            last_test_delay: None,
            network_delay: 0,
            lock_after_session_end: true,""",
    )

    # 4c. [P1] Auto-activate Windows Privacy Mode once interactive desktop is unlocked (with up to 3 attempts across Winlogon->Desktop switch)
    patch_file(
        root,
        "src/server/connection.rs",
        "P1-auto-privacy-tick",
        """                    #[cfg(windows)]
                    if let Some((impl_key, _)) = conn.privacy_preparation.as_ref() {
                        let impl_key = impl_key.clone();
                        conn.turn_on_privacy(impl_key).await;
                    }""",
        """                    #[cfg(windows)]
                    if let Some((impl_key, _)) = conn.privacy_preparation.as_ref() {
                        let impl_key = impl_key.clone();
                        conn.turn_on_privacy(impl_key).await;
                    }
                    #[cfg(windows)]
                    if conn.auto_privacy_pending
                        && conn.privacy_preparation.is_none()
                        && conn.is_authed_remote_conn()
                        && conn.keyboard
                        && !conn.disable_keyboard
                        && conn.privacy_mode
                        && privacy_mode::is_privacy_mode_supported()
                        && !crate::platform::windows::is_logon_screen()
                    {
                        if privacy_mode::is_in_privacy_mode() {
                            conn.auto_privacy_pending = false;
                        } else if conn.auto_privacy_attempts < 3 {
                            conn.auto_privacy_attempts += 1;
                            let impl_key = privacy_mode::get_cur_impl_key()
                                .unwrap_or_else(|| privacy_mode::DEFAULT_PRIVACY_MODE_IMPL.clone());
                            conn.turn_on_privacy(impl_key).await;
                            if privacy_mode::is_in_privacy_mode() || conn.auto_privacy_attempts >= 3 {
                                conn.auto_privacy_pending = false;
                            }
                        } else {
                            conn.auto_privacy_pending = false;
                        }
                    }""",
    )

    # 4d. [P1] Manual toolbar privacy toggle overrides auto_privacy_pending
    patch_file(
        root,
        "src/server/connection.rs",
        "P1-manual-toggle-override",
        """    async fn toggle_privacy_mode(&mut self, t: TogglePrivacyMode) {
        if t.on {
            self.turn_on_privacy(t.impl_key).await;
        } else {
            self.turn_off_privacy(t.impl_key).await;
        }
    }""",
        """    async fn toggle_privacy_mode(&mut self, t: TogglePrivacyMode) {
        #[cfg(windows)]
        {
            self.auto_privacy_pending = false;
        }
        if t.on {
            self.turn_on_privacy(t.impl_key).await;
        } else {
            self.turn_off_privacy(t.impl_key).await;
        }
    }""",
    )

    # 4e. [P2] Lock on abrupt video/message send errors (e.g. Wi-Fi drop / laptop lid closed) before lifting privacy curtain
    patch_file(
        root,
        "src/server/connection.rs",
        "P2-lock-on-video-send-err",
        """                    if let Err(err) = conn.stream.send(&value as &Message).await {
                        conn.on_close(&err.to_string(), false).await;
                        break;
                    }""",
        """                    if let Err(err) = conn.stream.send(&value as &Message).await {
                        conn.on_close(&err.to_string(), true).await;
                        break;
                    }""",
    )

    patch_file(
        root,
        "src/server/connection.rs",
        "P2-lock-on-msg-send-err",
        """                    let msg: &Message = &msg;
                    if let Err(err) = conn.stream.send(msg).await {
                        conn.on_close(&err.to_string(), false).await;
                        break;
                    }""",
        """                    let msg: &Message = &msg;
                    if let Err(err) = conn.stream.send(msg).await {
                        conn.on_close(&err.to_string(), true).await;
                        break;
                    }""",
    )

    # 4f. [P2] Zero-flash disconnect order: lock screen BEFORE lifting privacy black overlay on abrupt loop exit
    patch_file(
        root,
        "src/server/connection.rs",
        "P2-zero-flash-disconnect-order",
        """        if let Some(video_privacy_conn_id) = privacy_mode::get_privacy_mode_conn_id() {
            if video_privacy_conn_id == id {
                let _ = Self::turn_off_privacy_to_msg(id, String::new());
            }
        }""",
        """        if !conn.closed && conn.is_authed_remote_conn() {
            conn.on_close("End", true).await;
        }
        if let Some(video_privacy_conn_id) = privacy_mode::get_privacy_mode_conn_id() {
            if video_privacy_conn_id == id {
                let _ = Self::turn_off_privacy_to_msg(id, String::new());
            }
        }""",
    )

    # 4f. [P2+P3] on_close: guard auto-lock to interactive remote sessions, wait 350ms before dropping Windows privacy screen, and lock Android via AccessibilityService
    patch_file(
        root,
        "src/server/connection.rs",
        "P2P3-on-close-lock",
        """        if lock
            && self.lock_after_session_end
            && self.keyboard
            && !raii::AuthedConnID::session_reconnected(self.inner.id(), &self.session_key())
        {
            #[cfg(target_os = "macos")]
            privacy_mode::macos::turn_off_before_lock(self.inner.id());
            #[cfg(not(any(target_os = "android", target_os = "ios")))]
            lock_screen().await;
        }""",
        """        if lock
            && self.lock_after_session_end
            && self.is_authed_remote_conn()
            && self.keyboard
            && !self.disable_keyboard
            && !raii::AuthedConnID::session_reconnected(self.inner.id(), &self.session_key())
        {
            #[cfg(target_os = "macos")]
            privacy_mode::macos::turn_off_before_lock(self.inner.id());
            #[cfg(not(any(target_os = "android", target_os = "ios")))]
            {
                lock_screen().await;
                #[cfg(windows)]
                if privacy_mode::is_in_privacy_mode() {
                    sleep(0.35).await;
                }
            }
            #[cfg(target_os = "android")]
            {
                let _ = scrap::android::call_main_service_set_by_name("lock_screen", None, None);
            }
        }""",
    )

    # 5. [P2] Seed controller default display setting: lock_after_session_end = Y (user can still toggle off)
    patch_file(
        root,
        "src/common.rs",
        "P2-default-lock-after-session-end",
        """pub fn load_custom_client() {
    #[cfg(debug_assertions)]""",
        """pub fn load_custom_client() {
    {
        let mut defaults = config::DEFAULT_DISPLAY_SETTINGS.write().unwrap();
        defaults
            .entry("lock_after_session_end".to_owned())
            .or_insert_with(|| "Y".to_owned());
        defaults
            .entry("lock-after-session-end".to_owned())
            .or_insert_with(|| "Y".to_owned());
    }
    #[cfg(debug_assertions)]""",
    )

    # 6a. [P3] Android MainService.kt: handle rustSetByName("lock_screen") via GLOBAL_ACTION_LOCK_SCREEN (API 28+)
    patch_file(
        root,
        "flutter/android/app/src/main/kotlin/com/carriez/flutter_hbb/MainService.kt",
        "P3-android-lock-screen-handler",
        """            "stop_capture" -> {
                Log.d(logTag, "from rust:stop_capture")
                stopCapture()
            }""",
        """            "stop_capture" -> {
                Log.d(logTag, "from rust:stop_capture")
                stopCapture()
            }
            "lock_screen" -> {
                Log.d(logTag, "from rust:lock_screen")
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
                    Handler(Looper.getMainLooper()).post {
                        InputService.ctx?.performGlobalAction(
                            android.accessibilityservice.AccessibilityService.GLOBAL_ACTION_LOCK_SCREEN
                        )
                    }
                }
            }""",
    )

    # 6b. [P3] Expose "Lock after session end" toggle in controller toolbar for Android peers too
    patch_file(
        root,
        "flutter/lib/common/widgets/toolbar.dart",
        "P3-toolbar-allow-android-lock-toggle",
        """  // lock after session end
  if (isDefaultConn && ffiModel.keyboard && !ffiModel.isPeerAndroid) {""",
        """  // lock after session end
  if (isDefaultConn && ffiModel.keyboard) {""",
    )

    # Optional [E4]: Keep :21114 port on https:// API URLs
    if args.allow_https_21114:
        patch_file(
            root,
            "src/common.rs",
            "E4-allow-https-21114",
            """    if res.starts_with("https")
        && res.ends_with(":21114")
        && get_builtin_option(keys::OPTION_ALLOW_HTTPS_21114) != "Y"
    {
        return res.replace(":21114", "");
    }""",
            """    // Custom patch [E4]: keep explicit :21114 port for self-hosted HTTPS API servers.""",
        )

    print("All selected patches verified successfully.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
