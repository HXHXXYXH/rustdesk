import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher_string.dart';

/// Windows-only integrated USB Android privacy control panel powered by official scrcpy + adb.
/// Provides 1-click true physical screen-off control (`scrcpy --turn-screen-off --stay-awake
/// --power-off-on-close`), automatic official scrcpy-win64 download, 1-click RustDesk permanent
/// MediaProjection grant (`PROJECT_MEDIA allow`), and 1-click Shizuku activation over USB.
Future<void> showScrcpyUsbControlDialog(BuildContext context) async {
  if (!Platform.isWindows) return;
  await showDialog<void>(
    context: context,
    builder: (ctx) => const _ScrcpyUsbControlDialog(),
  );
}

class _ScrcpyUsbControlDialog extends StatefulWidget {
  const _ScrcpyUsbControlDialog({Key? key}) : super(key: key);

  @override
  State<_ScrcpyUsbControlDialog> createState() =>
      _ScrcpyUsbControlDialogState();
}

class _ScrcpyUsbControlDialogState extends State<_ScrcpyUsbControlDialog> {
  final TextEditingController _pathCtrl = TextEditingController();
  bool _turnScreenOff = true;
  bool _stayAwake = true;
  bool _powerOffOnClose = true;
  bool _noAudio = false;

  bool _busy = false;
  String _status = '正在检测本地 scrcpy 与 USB 安卓设备...';
  List<String> _devices = const [];

  static String get _defaultInstallDir {
    final localAppData = Platform.environment['LOCALAPPDATA'] ??
        Platform.environment['USERPROFILE'] ??
        'C:\\';
    return '$localAppData\\RustDesk\\scrcpy';
  }

  @override
  void initState() {
    super.initState();
    _detectEnvironment();
  }

  @override
  void dispose() {
    _pathCtrl.dispose();
    super.dispose();
  }

  Future<String?> _findScrcpyExe() async {
    final candidates = <String>[];
    final manual = _pathCtrl.text.trim();
    if (manual.isNotEmpty) {
      candidates.add(manual);
    }

    final exeDir = File(Platform.resolvedExecutable).parent.path;
    candidates.addAll([
      '$_defaultInstallDir\\scrcpy.exe',
      '$exeDir\\scrcpy\\scrcpy.exe',
      '$exeDir\\scrcpy.exe',
      'C:\\scrcpy\\scrcpy.exe',
    ]);

    final userProfile = Platform.environment['USERPROFILE'];
    if (userProfile != null && userProfile.isNotEmpty) {
      candidates.add('$userProfile\\Desktop\\scrcpy\\scrcpy.exe');
      for (final base in [
        '$userProfile\\Desktop',
        '$userProfile\\Downloads',
        _defaultInstallDir,
      ]) {
        try {
          final dir = Directory(base);
          if (dir.existsSync()) {
            for (final entity in dir.listSync(followLinks: false)) {
              if (entity is Directory &&
                  entity.path.toLowerCase().contains('scrcpy')) {
                candidates.add('${entity.path}\\scrcpy.exe');
              }
            }
          }
        } catch (_) {}
      }
    }

    for (final c in candidates) {
      if (File(c).existsSync()) {
        return c;
      }
    }

    try {
      final res = await Process.run('where', ['scrcpy.exe'], runInShell: true);
      if (res.exitCode == 0) {
        final first = res.stdout
            .toString()
            .split(RegExp(r'\r?\n'))
            .map((e) => e.trim())
            .firstWhere((e) => e.isNotEmpty && File(e).existsSync(),
                orElse: () => '');
        if (first.isNotEmpty) return first;
      }
    } catch (_) {}

    return null;
  }

  String? _findAdbExe(String? scrcpyExe) {
    final candidates = <String>[];
    if (scrcpyExe != null && scrcpyExe.isNotEmpty) {
      final dir = File(scrcpyExe).parent.path;
      candidates.add('$dir\\adb.exe');
    }
    candidates.addAll([
      '$_defaultInstallDir\\adb.exe',
      'C:\\platform-tools\\adb.exe',
      'C:\\scrcpy\\adb.exe',
    ]);
    for (final c in candidates) {
      if (File(c).existsSync()) return c;
    }
    return null;
  }

  Future<void> _detectEnvironment() async {
    setState(() {
      _busy = true;
      _status = '正在检测本地 scrcpy 与 USB 设备...';
    });
    final found = await _findScrcpyExe();
    if (found != null && _pathCtrl.text.trim() != found) {
      _pathCtrl.text = found;
    }
    await _refreshDevices(found);
  }

  Future<void> _refreshDevices([String? knownScrcpy]) async {
    final scrcpy = knownScrcpy ?? await _findScrcpyExe();
    final adb = _findAdbExe(scrcpy);
    final devices = <String>[];
    String msg;

    if (scrcpy == null) {
      msg = '未检测到 scrcpy.exe，可点击下方「自动下载官方 scrcpy」一键安装，或手动填写路径。';
    } else if (adb == null) {
      msg = '已找到 scrcpy，但同目录未发现 adb.exe。';
    } else {
      try {
        final res = await Process.run(
          adb,
          ['devices'],
          workingDirectory: File(adb).parent.path,
        );
        final lines = res.stdout.toString().split(RegExp(r'\r?\n'));
        for (final line in lines.skip(1)) {
          final trimmed = line.trim();
          if (trimmed.isNotEmpty && trimmed.contains('\t')) {
            devices.add(trimmed);
          }
        }
        if (devices.isEmpty) {
          msg = 'scrcpy 已就绪，但未检测到 USB 安卓设备（请确认数据线已插稳并开启 USB 调试）。';
        } else {
          msg = '已就绪，检测到 ${devices.length} 台 USB 设备。';
        }
      } catch (e) {
        msg = 'ADB 检测异常：$e';
      }
    }

    if (!mounted) return;
    setState(() {
      _busy = false;
      _devices = devices;
      _status = msg;
    });
  }

  Future<void> _downloadOfficialScrcpy() async {
    setState(() {
      _busy = true;
      _status = '正在从 GitHub (Genymobile/scrcpy) 下载最新官方 Win64 包，请稍候...';
    });

    final installDir = _defaultInstallDir;
    final script = '''
\$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
\$dest = '${installDir.replaceAll("'", "''")}'
\$tmpZip = Join-Path \$env:TEMP 'rustdesk_scrcpy_win64.zip'
\$tmpExtract = Join-Path \$env:TEMP 'rustdesk_scrcpy_extract'
\$rel = Invoke-RestMethod -Uri 'https://api.github.com/repos/Genymobile/scrcpy/releases/latest' -Headers @{'User-Agent'='RustDesk-Custom'}
\$asset = \$rel.assets | Where-Object { \$_.name -like 'scrcpy-win64-*.zip' } | Select-Object -First 1
if (-not \$asset) { throw 'No scrcpy-win64 zip found in latest release.' }
Invoke-WebRequest -Uri \$asset.browser_download_url -OutFile \$tmpZip -UseBasicParsing
if (Test-Path \$tmpExtract) { Remove-Item \$tmpExtract -Recurse -Force }
Expand-Archive -Path \$tmpZip -DestinationPath \$tmpExtract -Force
\$inner = Get-ChildItem -Path \$tmpExtract -Directory | Select-Object -First 1
New-Item -ItemType Directory -Path \$dest -Force | Out-Null
\$srcDir = if (\$inner) { \$inner.FullName } else { \$tmpExtract }
Copy-Item -Path (Join-Path \$srcDir '*') -Destination \$dest -Recurse -Force
Remove-Item \$tmpZip -Force -ErrorAction SilentlyContinue
Remove-Item \$tmpExtract -Recurse -Force -ErrorAction SilentlyContinue
Write-Output (Join-Path \$dest 'scrcpy.exe')
''';

    try {
      final res = await Process.run(
        'powershell.exe',
        ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', script],
      );
      if (res.exitCode == 0) {
        final exePath = '$installDir\\scrcpy.exe';
        if (File(exePath).existsSync()) {
          _pathCtrl.text = exePath;
          await _refreshDevices(exePath);
          if (mounted) {
            setState(() {
              _status = '官方 scrcpy 下载安装成功：$exePath';
            });
          }
          return;
        }
      }
      final err = (res.stderr.toString().trim().isNotEmpty
              ? res.stderr.toString().trim()
              : res.stdout.toString().trim());
      if (mounted) {
        setState(() {
          _busy = false;
          _status = '自动下载失败（可点击下方手动打开 Releases 下载后放入 $installDir）：\n$err';
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _busy = false;
          _status = '自动下载异常：$e';
        });
      }
    }
  }

  Future<void> _launchScrcpy() async {
    final scrcpy = await _findScrcpyExe();
    if (scrcpy == null) {
      setState(() {
        _status = '请先下载或指定 scrcpy.exe 路径。';
      });
      return;
    }

    final args = <String>[
      if (_turnScreenOff) '--turn-screen-off',
      if (_stayAwake) '--stay-awake',
      if (_powerOffOnClose) '--power-off-on-close',
      if (_noAudio) '--no-audio',
      '--window-title=USB Android 物理熄屏控制台 (scrcpy)',
    ];

    setState(() {
      _busy = true;
      _status = '正在启动 scrcpy (${args.join(' ')})...';
    });

    try {
      await Process.start(
        scrcpy,
        args,
        workingDirectory: File(scrcpy).parent.path,
        mode: ProcessStartMode.detached,
      );
      if (mounted) {
        setState(() {
          _busy = false;
          _status = '已拉起 scrcpy！若手机未弹出画面，请确认手机端已点「始终允许 USB 调试」。';
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _busy = false;
          _status = '启动 scrcpy 失败：$e';
        });
      }
    }
  }

  Future<void> _runAdbHelper(String label, List<String> adbArgs) async {
    final scrcpy = await _findScrcpyExe();
    final adb = _findAdbExe(scrcpy);
    if (adb == null) {
      setState(() {
        _status = '未找到 adb.exe，请先点击「自动下载官方 scrcpy」（内置最新 adb.exe）。';
      });
      return;
    }
    setState(() {
      _busy = true;
      _status = '正在执行：$label ...';
    });
    try {
      final res = await Process.run(
        adb,
        adbArgs,
        workingDirectory: File(adb).parent.path,
        stdoutEncoding: utf8,
        stderrEncoding: utf8,
      );
      final out =
          '${res.stdout ?? ''}\n${res.stderr ?? ''}'.trim();
      if (mounted) {
        setState(() {
          _busy = false;
          _status = res.exitCode == 0
              ? '✅ $label 成功${out.isNotEmpty ? '：\n$out' : '！'}'
              : '⚠️ $label 返回码 ${res.exitCode}：\n$out';
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _busy = false;
          _status = '$label 执行失败：$e';
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return AlertDialog(
      title: Row(
        children: const [
          Icon(Icons.smartphone, size: 22),
          SizedBox(width: 8),
          Text('USB 安卓真熄屏控制台 (scrcpy)'),
        ],
      ),
      content: SizedBox(
        width: 520,
        child: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                '针对 USB 常连本机的备用 Android 手机：直接调用官方 scrcpy 关闭物理屏幕与触摸屏供电（远端画面 60fps 正常操控），关闭窗口自动锁屏。',
                style: theme.textTheme.bodySmall,
              ),
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _pathCtrl,
                      decoration: const InputDecoration(
                        labelText: 'scrcpy.exe 路径（留空自动查找）',
                        isDense: true,
                        border: OutlineInputBorder(),
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  IconButton(
                    tooltip: '刷新检测',
                    onPressed: _busy ? null : _detectEnvironment,
                    icon: const Icon(Icons.refresh),
                  ),
                ],
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 6,
                children: [
                  OutlinedButton.icon(
                    onPressed: _busy ? null : _downloadOfficialScrcpy,
                    icon: const Icon(Icons.download, size: 16),
                    label: const Text('自动下载官方 scrcpy'),
                  ),
                  TextButton.icon(
                    onPressed: () => launchUrlString(
                        'https://github.com/Genymobile/scrcpy/releases'),
                    icon: const Icon(Icons.open_in_new, size: 16),
                    label: const Text('手动打开 Releases'),
                  ),
                ],
              ),
              const Divider(height: 20),
              Wrap(
                spacing: 12,
                runSpacing: 0,
                children: [
                  Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Checkbox(
                        value: _turnScreenOff,
                        onChanged: (v) =>
                            setState(() => _turnScreenOff = v ?? true),
                      ),
                      const Text('物理真熄屏 (-S)'),
                    ],
                  ),
                  Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Checkbox(
                        value: _stayAwake,
                        onChanged: (v) =>
                            setState(() => _stayAwake = v ?? true),
                      ),
                      const Text('保持唤醒 (-w)'),
                    ],
                  ),
                  Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Checkbox(
                        value: _powerOffOnClose,
                        onChanged: (v) =>
                            setState(() => _powerOffOnClose = v ?? true),
                      ),
                      const Text('关窗自动锁屏'),
                    ],
                  ),
                  Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Checkbox(
                        value: _noAudio,
                        onChanged: (v) =>
                            setState(() => _noAudio = v ?? false),
                      ),
                      const Text('静音 (--no-audio)'),
                    ],
                  ),
                ],
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  OutlinedButton.icon(
                    onPressed: _busy
                        ? null
                        : () => _runAdbHelper(
                              '授予 RustDesk 永久录屏权限',
                              [
                                'shell',
                                'appops',
                                'set',
                                'com.carriez.flutter_hbb',
                                'PROJECT_MEDIA',
                                'allow',
                              ],
                            ),
                    icon: const Icon(Icons.verified_user_outlined, size: 16),
                    label: const Text('一键授权 RustDesk 永久录屏'),
                  ),
                  OutlinedButton.icon(
                    onPressed: _busy
                        ? null
                        : () => _runAdbHelper(
                              'USB 激活手机 Shizuku 服务',
                              [
                                'shell',
                                'sh',
                                '/storage/emulated/0/Android/data/moe.shizuku.privileged.api/start.sh',
                              ],
                            ),
                    icon: const Icon(Icons.bolt, size: 16),
                    label: const Text('一键激活手机 Shizuku'),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(10),
                decoration: BoxDecoration(
                  color: theme.dividerColor.withOpacity(0.15),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    if (_busy)
                      const Padding(
                        padding: EdgeInsets.only(bottom: 6),
                        child: LinearProgressIndicator(minHeight: 2),
                      ),
                    Text(_status, style: theme.textTheme.bodySmall),
                    if (_devices.isNotEmpty) ...[
                      const SizedBox(height: 4),
                      Text(
                        '在线 USB 设备：${_devices.join('  |  ')}',
                        style: theme.textTheme.bodySmall?.copyWith(
                          color: Colors.green,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ],
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.of(context).pop(),
          child: const Text('关闭'),
        ),
        ElevatedButton.icon(
          onPressed: _busy ? null : _launchScrcpy,
          icon: const Icon(Icons.play_arrow, size: 18),
          label: const Text('启动真熄屏操控'),
        ),
      ],
    );
  }
}
