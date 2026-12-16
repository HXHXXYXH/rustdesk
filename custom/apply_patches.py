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
