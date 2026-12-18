<p align="center">
  <img src="res/logo-header.svg" alt="RustDesk Unattended - Privacy-First Remote Desktop" width="320"><br>
  <strong>RustDesk Unattended · 无人值守隐私远控定制版</strong><br>
  <sub>Privacy-First Unattended Self-Hosted RustDesk (Auto Privacy Screen · Auto-Lock · Shizuku &amp; scrcpy · One-Click &amp; AI Deploy)</sub><br><br>
  <a href="../../releases/latest"><strong>📦 直接下载最新版 (Releases)</strong></a> •
  <a href="#-快速开始3-种上手方案"><strong>⚡ 一键部署 / AI 部署</strong></a> •
  <a href="#1-原理解析与本-fork-源码改动清单">🔧 定制补丁 (B1–P5)</a> •
  <a href="#2-整套系统从-0-到-1-完整部署教程">📖 全流程教程</a> •
  <a href="docs/README-ZH.md">原版中文 README</a>
</p>

> 本仓库 Fork 自开源项目 [rustdesk/rustdesk](https://github.com/rustdesk/rustdesk)（遵循 AGPL-3.0 协议），面向 **外出移动办公、异地远程公司/家中电脑、高校校园网长期异地使用、寄宿制高中/竞赛生校内远程接收家中手机验证码，以及家庭私有云（NAS）运维** 等多种长期无人值守场景，提供**轻量化源码定制（含自动隐私黑屏锁物理键鼠 & 断开自动锁屏）、一键服务端部署脚本、AI Agent 辅助部署方案、GitHub Actions 自动云编译、Split Tunnel 安全回连，以及 NAS 单卷零额外存储多用户共享**的完整落地方案。
>
> **快捷入口**：[Releases 成品下载](../../releases) · [Actions 唯一构建流水线](../../actions/workflows/custom-build.yml) · [一键服务端部署脚本 `custom/deploy-server.sh`](custom/deploy-server.sh) · [幂等补丁脚本 `custom/apply_patches.py`](custom/apply_patches.py) · [上游官方原版文档](https://rustdesk.com/docs/zh-cn/)

> [!CAUTION]
> **合规与免责声明（Misuse Disclaimer）**：本定制版仅用于个人合法设备及**经企业 IT 明确授权的办公设备**的自建远控与学习研究，严格保留 RustDesk 原版全部防暴力破解、未认证连接上限与防远程篡改配置等核心安全机制。远程公司电脑前请务必遵守所在单位的信息安全制度；严禁将本软件用于任何未经授权的远程访问或违法用途。

---

## 🚀 快速开始（3 种上手方案）

按你的使用需求直接对号入座——**普通使用者不需要 Fork，也不需要自己编译**：

| 适用人群 | 推荐方式 | 预计耗时 |
|---|---|---|
| **普通使用者**（直接用成品安装包） | **方案 1**：去 [Releases](../../releases/latest) 直接下载 `.exe` / `.apk` 安装 | **2 分钟** |
| **有 Linux VPS / 威联通 / 群晖 NAS**（快速搭自建中继） | **方案 2**：运行本仓库自带一键脚本 `custom/deploy-server.sh`（支持国内镜像源自动回退） | **3 分钟** |
| **使用 AI 编程助手**（Antigravity / Cursor / Claude Code / Codex） | **方案 3**：复制下方 **AI 部署 Prompt**，让 AI 全自动完成服务端部署、安全加固或二次定制云编译 | **5 分钟** |
| **开源复刻 / 只信任自编二进制** | 跳转至 [Step 1（进阶/可选）：Fork 后触发 GitHub Actions 云编译](#step-1进阶--可选fork-仓库并启用-github-actions-云编译与每周自动同步) | 25–40 分钟 |

---

### 方案 1：普通使用者 · 直接下载安装包（零编译）

1. 打开 **[Releases 最新版页面](../../releases/latest)**（版本号遵循 `v<上游版本>-r<修订号>`，如 `v1.5.5-r1`，内附中英双语说明与 SHA-256 校验码）：
   - **Windows 64 位**：下载 `rustdesk-*-x86_64.exe`（被控主力机请点击 **Install** 安装为 **Windows Service**，并确认 `Settings → Security → Permissions → Enable privacy mode` 为开启状态）；
   - **Android 64 位**：下载 `rustdesk-*-arm64-v8a.apk`（支持 Android 7.0+ / `arm64-v8a`，如手机已装 Shizuku 可在 `Share screen → Permissions` 底部一键授权真物理熄屏）。
2. 在**控制端与被控端两侧**打开 `Settings → Network → ID/Relay Server`，填入你的自建服务器 IP/域名 与 `Key`（公钥），回到首页底部亮起绿点 **Ready** 即可使用。

---

### 方案 2：一键部署自建中继服务器（参考原版 Server 方案，支持 NAS & Linux VPS）

#### 2A. 本仓库自带一键 Docker 部署脚本（推荐 · 支持威联通 / 群晖 / Ubuntu / Debian）
内置自动检测 QNAP `docker` 路径、自动尝试官方源与国内 Docker Mirror 加速回退、强制 `-k _` Ed25519 密钥校验、自动 `chmod 600` 收紧私钥权限，并在结束时直接打印公钥 `Key`：

```sh
# 方式一：已克隆本仓库后直接运行
sh custom/deploy-server.sh

# 方式二：Linux VPS / NAS 终端单行远程一键部署（可先下载审阅再执行）
curl -fsSL https://raw.githubusercontent.com/HXHXXYXH/rustdesk-unattended/master/custom/deploy-server.sh -o deploy-server.sh
# 可选：自定义数据目录（威联通第 2 卷默认自动识别为 /share/CACHEDEV2_DATA/rustdesk，普通 Linux 默认 /opt/rustdesk-server）
RUSTDESK_DIR=/opt/rustdesk-server sh deploy-server.sh
```

#### 2B. 参考原版官方非 Docker 一键安装（纯 Linux VPS，无 Docker 环境）
如需在标准 Debian / Ubuntu / CentOS 云服务器上以原生 `systemd` 服务部署开源 `rustdesk-server`（非容器），可参考 [RustDesk 官方自建文档](https://rustdesk.com/docs/zh-cn/self-host/rustdesk-server-oss/install/) 执行官方社区一键脚本：

```sh
wget https://raw.githubusercontent.com/techahold/rustdeskinstall/master/install.sh
chmod +x install.sh
./install.sh
```

---

### 方案 3：🤖 AI Agent 辅助一键部署（Antigravity / Cursor / Claude Code / Codex）

如果你正在使用带终端与文件能力的 AI Agent，只需先克隆或把本仓库链接喂给 AI，**直接复制以下对应 Prompt 即可让 AI 全程代劳**：

#### 场景 3A：让 AI 帮你从零部署整套自建远控（NAS / VPS + WireGuard + 客户端加固）
```text
请先阅读仓库 https://github.com/HXHXXYXH/rustdesk-unattended 的 README.md 与 custom/deploy-server.sh。
我的环境与需求如下：
- 服务端设备：【填写：如 QNAP NAS / 群晖 / Ubuntu VPS，架构 x86_64 或 arm64】
- 是否有公网 IP：【填写：有家宽公网 IP / 无公网 IP / 有云服务器公网 IP】
- 使用场景：【填写：外出出差 / 远程公司电脑 / 校园网异地 / 家庭 NAS】
- 被控设备：【填写：Windows 台式机 + Android 手机】

请帮我完成：
1. 生成或执行 custom/deploy-server.sh 部署强制 -k _ 加密的 hbbs + hbbr 服务端，校验 21115-21119 端口连通并收紧 id_ed25519 为 600 权限；
2. 设计最小暴露面回连方案（优先 WireGuard Split Tunnel 仅开放 1 个高位 UDP 端口，不耽误校内网/公司内网）；
3. 给出我个人实机专属的本地操作手册（客户端填写参数、零短信强认证、P1-P5 防偷窥黑屏与自动锁屏验收清单）。
注意：严禁把我的任何真实域名、IP、密码、私钥或 Token 写入公开 Git 仓库。
```

#### 场景 3B：让 AI 帮你二次定制 RustDesk 源码并触发云端编译出包
```text
请先阅读本仓库的 custom/apply_patches.py、custom/resolve_upstream.py 和 .github/workflows/custom-build.yml。
我想在我自己 Fork 的仓库里做以下定制修改：【填写你想新增/调整的功能，例如是否开启 E4 或调整默认设置】。
请帮我：
1. 以幂等补丁形式更新 custom/apply_patches.py（不直接修改子模块 libs/hbb_common，确保每周日 Auto Sync 兼容）；
2. 本地执行两遍 custom/apply_patches.py 验证幂等性，并做敏感词脱敏审计；
3. 指导我或协助我通过单仓库最小权限 Fine-grained Token 推送并触发 custom-build.yml 云端构建，产出 v<上游版本>-r<N> 的双端 Releases 安装包。
```

> [!TIP]
> **AI 辅助部署 3 条安全红线**：① 临时给 AI 的 SSH 账号或 GitHub Fine-grained Token 仅开最小范围，任务结束立即关 SSH / 撤销 Token；② 严禁把真实 DDNS 域名、服务器私钥 `id_ed25519` 或密码提交进公开 Fork；③ 尽量把远控端口藏在 WireGuard 隧道内，若需开放公网中继则必须同时启用 20 位固定强密码 + ID 白名单 + 离线 2FA。

---

## 0. 适用场景矩阵、核心痛点与系统全景架构

### 五大典型适用场景

| 使用场景 | 典型环境 | 本方案解决的核心诉求 |
|---|---|---|
| **💼 外出出差 / 移动办公** | 酒店 Wi-Fi、高铁/机场、咖啡厅公共网络、4G/5G 热点 | 公共网络下零裸露端口、WireGuard 端到端隐身加密回连；合盖/断网瞬间自动锁屏，防止公网或现场信息泄露。 |
| **🖥️ 居家 / 异地远程公司电脑（Hybrid Work）** | 周末加班、异地协同、开放式办公室工位 | 被控工位电脑处于开放环境时，**远控自动全黑防偷窥 + 屏蔽工位物理键鼠（`P1`）**，路过同事看不到屏幕也动不了键鼠；操控结束零闪屏自动锁屏（`P2`）+ 可选隐藏连接弹窗（`E2`）。 |
| **🎓 高校师生 / 校园网长期异地** | 大学宿舍、图书馆、实验室、教学楼 | WireGuard **Split Tunnel 分流**（连回家中 PC/NAS 的同时，教务系统、知网、校园内网照常直连不绕路）；教学楼封 UDP 时有 3 级降级预案；跨学期无人值守不失联。 |
| **🏫 寄宿制高中生 / 竞赛生校内远程收手机验证码** | 信息学竞赛机房、允许使用电脑但不便携带手机进校的寄宿校园场景 | 手机留在家中常连 PC 供电并配好 `PROJECT_MEDIA` 永久录屏授权：在校内合规使用电脑登录学习平台/账号需**接收短信验证码（SMS OTP）或查收重要通知**时，直接远控家中安卓手机秒收验证码；全程防偷窥黑屏/极暗（`P4`/`P5`），用完断开瞬间自动锁屏熄屏（`P3`），防止家中旁人看到验证码与隐私消息。 |
| **📱 多端运维 & 家庭 NAS 私有云** | 远程控制备用安卓机、异地直连 NAS SMB、家人/客厅电视共享 | 解除官方「国家不支持手机远控」与 12s 防诈弹窗；Android 断开自动锁屏熄屏（`P3`）+ `scrcpy` 物理熄屏操控；NAS 单卷 0 额外空间实现只读共享与隐私目录强隔离。 |

### 共性现实难题（为什么需要这套组合方案）

1. **官方公共服务器地区限制**：使用默认客户端输入 9 位 ID 连安卓手机（哪怕在同一局域网 Wi-Fi 下），客户端仍会先向默认官方服务器 `rs-ny.rustdesk.com` 发起查询，进而触发「你的国家不支持手机远控」，跨网直连也极易超时丢包。
2. **被控端物理环境防偷窥与防误触**：无论被控电脑放在**开放式公司工位**还是**家里客厅/书房**，远控期间一旦亮屏或未锁本地键鼠，旁人经过就能直接看到业务资料甚至误操作；操控完若忘记锁屏或中途断网，风险更大。
3. **复杂外部网络与防火墙限制**：酒店、咖啡厅、公司访客网、高校教学楼经常存在 Portal 认证、内网资源（知网/公司内网）需直连、以及 Firewall 封锁或限速 UDP 等问题；直接开全局 VPN 会导致本地内网与常规访问全部卡顿或失效。
4. **无额外收验证码设备 + 公共 Wi-Fi 安全风险**：出差在外或在校园往往没有备用手机收短信 OTP，又不敢把家里/公司的 RDP、NAS 后台或远控端口直接裸露在公网。
5. **长期无人值守 & 多人共用 NAS**：长时间出差或整个学期不回家，电脑或备用手机一旦休眠/断电/杀后台就彻底失联；同时 NAS 既有个人/工作核心机密，又需要零额外磁盘占用共享给家人、同事或客厅电视。

### 整套系统拓扑架构图

```mermaid
flowchart TD
    subgraph Remote["异地控制端（出差酒店 / 咖啡厅 / 居家办公 / 校园网 / 5G 热点）"]
        C1["随身轻薄本 / 平板 / 手机\nWireGuard Split Tunnel + RustDesk 定制客户端"]
        C2["本地直连流量\n日常上网 / 校园内网与知网 / 本地局域网（不绕回内网）"]
        C1 -->|"本地路由直出"| C2
    end

    subgraph Cloud["GitHub Cloud（自动化运维）"]
        GHA["GitHub Actions: custom-build.yml\n每周日自动同步上游 + Patch + 云编译 APK & EXE"]
        REL["GitHub Releases\narm64-v8a APK + x86_64 EXE"]
        GHA --> REL
    end

    subgraph TargetNet["目标内网（家庭网络 / 授权办公网络 + 公网 IP + DDNS + 免费 SSL）"]
        R["主路由器\n仅开放 1 个高位 UDP 端口（Silent Drop 隐身）"]
        subgraph NAS["QNAP NAS（独立 Docker 卷 + 主业务卷）"]
            WG["QVPN Service: WireGuard Server\nPrivate Key + Preshared Key 双密钥认证"]
            RD["Docker: rustdesk-hbbs + rustdesk-hbbr\n强制 -k _ Ed25519 公私钥校验"]
            VOL1["单卷零额外占用共享架构\n个人完全体 -> 只读 Bind Mount -> 普通共用 / 客厅 TV"]
        end
        PC["被控 Windows 主力机 / 授权公司工位电脑\nP1 自动黑屏锁物理键鼠 + P2 零闪屏锁屏 + BIOS/WoL + 内网 RDP"]
        AND["被控 Android 备用机\nP3 断开自动锁屏 + USB 常连 PC + scrcpy 物理熄屏与救回"]
        TV["局域网只读终端（客厅电视 / 共享成员）\nSMB ABE 隐藏隔离，内核级只读防误删"]
    end

    C1 ==>|"仅目标内网网段走 ChaCha20 加密隧道\nDDNS:51888/UDP"| R
    R ==>|"Port Forwarding 1 条 UDP 规则"| WG
    WG -->|"进入目标 LAN 192.168.x.0/24"| RD
    WG -->|"内网直连 SMB / 工作资料读写"| VOL1
    RD -->|"Ed25519 + NaCl 端到端加密远控（P1+P2 防偷窥锁屏）"| PC
    RD -->|"无地区限制 + P3 断开自动锁屏"| AND
    PC <-->|"USB 有线供电 + ADB / scrcpy 熄屏操控与应急救回"| AND
    VOL1 -->|"局域网 SMB 只读访问（0 额外空间）"| TV
    REL -.->|"下载更新定制客户端"| C1
    REL -.->|"下载更新定制客户端"| PC
    REL -.->|"下载更新定制客户端"| AND
```

---

## 1. 原理解析与本 Fork 源码改动清单

### 为什么原版提示「你的国家不支持手机远控」？
审计全仓库源码及子模块 `libs/hbb_common` 可确认：**客户端本地源码中不存在任何国家/地区检测代码**。真正的触发链路在 `libs/hbb_common/src/config.rs` 中写死了默认官方公共服务器 `rs-ny.rustdesk.com`；只要使用 9 位数字 ID 连接，即使双方在同一局域网，客户端仍会向官方服务器发握手请求，由官方服务端按出口 IP 下发 `PunchHoleResponse.other_failure` 拒绝连接。**部署自建 `hbbs` + `hbbr`（或在局域网/VPN 内使用 Direct IP Access）即可从根本上解除该限制，同时解锁高码率（最高 2000%）与高帧率（最高 120 FPS）。**

### 本仓库源码定制明细（由 `custom/apply_patches.py` 幂等维护）

| 编号 | 修改目标 | 涉及源码文件 | 生效效果 |
|---|---|---|---|
| **B1** | 移除 Android 12s 防诈骗倒计时弹窗 | `flutter/lib/mobile/pages/server_page.dart` | 点击 `Start service` 或切换 `Screen Capture` 时直接启动，不再弹出 12 秒锁定的 Scam Warning Dialog。 |
| **B2** | 精简 Android 服务启动多步引导弹窗 | `flutter/lib/models/server_model.dart` | 跳过冗余日志目录提示与文件传输引导向导，直接申请必要权限并启动服务（仍可在 Permissions 页按需修改共享路径）。 |
| **E2** | 解锁 Desktop `hide_cm`（隐藏连接管理窗口） | `src/ipc.rs`、`flutter/lib/desktop/pages/desktop_setting_page.dart`、`flutter/lib/models/server_model.dart` | 解除开源自建 Server 下 `hide_cm` 仅限 Pro/Custom Client 的判断，并在桌面端 `Settings → Security` 重新显示勾选框（配合固定密码生效）。 |
| **P1** | Windows 远控自动启用防偷窥隐私黑屏 + 锁本地键鼠 | `src/server/connection.rs` | 远控接入并解锁 Windows 桌面后（1 秒内自动触发，支持从锁屏解码切换至桌面时最多 3 次自动重试），自动拉起原生 Privacy Mode 1（`WDA_EXCLUDEFROMCAPTURE` 全黑置顶遮罩 + `WH_KEYBOARD_LL`/`WH_MOUSE_LL` 底层拦截本地物理鼠标键盘）：**物理显示器全黑且本地键鼠失效，远端控制画面 100% 清晰流畅**。控制端工具栏可随时手动临时关闭，被控端关闭 `Enable privacy mode` 权限则自动尊重不启用。 |
| **P2** | 全平台默认开启断开自动锁屏 + Windows 零闪屏锁屏时序 | `src/server/connection.rs`、`src/common.rs` | 被控端与控制端默认开启 `Lock after session end`（工具栏仍可单次取消勾选）；仅对交互式远控会话生效（文件传输/端口转发/纯观看模式不误锁）；不仅涵盖正常断开与超时，**连校园 Wi-Fi 突然中断或直接合盖导致的视频/消息发送异常也会自动锁屏**；Windows 端强制采用 **先锁屏 + 保持黑屏遮罩 350ms → 再撤掉遮罩** 顺序，实现 **黑屏 → Windows 锁屏界面 零桌面闪屏切换**。 |
| **P3** | Android 远控结束自动锁屏熄屏（API 28+） | `src/server/connection.rs`、`MainService.kt`、`flutter/lib/common/widgets/toolbar.dart` | 补齐原版 RustDesk 在 Android 端跳过 `lock_screen()` 的短板：断开远控时自动通过已开启的无障碍服务调用系统 `GLOBAL_ACTION_LOCK_SCREEN` 立即锁屏并熄屏，同时在控制端工具栏放开 Android 设备的 `Lock after session end` 开关（无需额外权限）。 |
| **P4** | Android 端 Shizuku 真物理熄屏 + 极暗背光防偷窥兜底 | `AndroidPrivacyHelper.kt`、`DisplayPowerUserService.kt`、`IDisplayPowerService.aidl`、`MainService.kt`、`MainActivity.kt`、`server_page.dart`、`src/server/connection.rs` | 远控接入 Android 时自动启用防偷窥：<br>• 若手机已运行并授权 **Shizuku**（可在 Android 共享页面一键授权/开关），自动通过 `UID 2000` UserService 调用与 `scrcpy` 同款的 `DisplayControl`/`SurfaceControl.setDisplayPowerMode(0)`（兼容 Android 9–15+）直接关闭物理屏幕面板供电；<br>• 若未启用 Shizuku 或遇到特定 ROM 限制，自动无缝降级为 1×1 透明悬浮窗将物理背光压低至 `0.4%` 极暗（不影响远端录屏清晰度与无障碍操控），断开时清理并配合 `P3` 自动锁屏。 |
| **P5** | Windows 端原生集成 USB 安卓真熄屏控制台（`scrcpy` + ADB 助手） | `flutter/lib/desktop/widgets/scrcpy_usb_dialog.dart`、`flutter/lib/desktop/pages/desktop_home_page.dart` | 在 RustDesk Windows 首页左侧栏直接内置 **「USB 手机熄屏」** 入口：一键拉起官方 `scrcpy --turn-screen-off --stay-awake --power-off-on-close`（手机物理真黑屏 + 物理触摸断电，关窗自动锁屏），内置 **自动下载官方 `scrcpy-win64`**、**一键 ADB 授予 RustDesk 永久录屏（`PROJECT_MEDIA allow`）** 以及 **一键 USB 激活手机 Shizuku**。 |
| **E4（可选）** | 允许 HTTPS API 保留 `:21114` 端口 | `custom/apply_patches.py --allow-https-21114` | **默认关闭**；仅当你自建 HTTPS API 且必须使用 `21114` 端口时，在手动触发 Workflow 时勾选开启即可。 |
| **安全保留** | 防暴力破解 Rate Limit、未认证连接上限、防远程篡改 Settings、官方更新检查 | 保持原版未修改 | 确保个人自建客户端不降低任何原版抗攻击能力。 |

> [!NOTE]
> **关于「远控期间被控端保持锁屏/防偷窥」的操作系统原理说明**：
> - **Windows 端（P1 + P2）**：Windows 内核不允许在 `Winlogon` 锁屏界面里直接运行交互式桌面应用，因此行业唯一完美解即 **Privacy Mode（隐私黑屏 + 屏蔽本地物理键鼠）**。本定制版在检测到你解锁 Windows 锁屏进入桌面后自动无感开启黑屏遮罩并封锁本地键鼠，操控结束后先锁屏再撤黑幕，家里旁边有人经过时既看不到画面也动不了鼠标键盘。
> - **Android 端（P3 + P4 + P5）**：普通 Android App 沙箱无法直接给物理屏幕断电，因此本定制版提供**三层渐进方案**：① 默认断开瞬间自动锁屏熄屏（`P3`）+ 远控期间自动将物理背光压至 `0.4%` 极暗兜底（`P4`，零额外权限）；② 若手机开启并授权 **Shizuku**，可直接在 Android `Permissions` 页一键启用 **Shizuku 物理真熄屏（`P4`）**；③ 对 USB 常连 Windows PC 的备用安卓机，直接点 RustDesk Windows 首页左侧的 **「USB 手机熄屏」（`P5`）** 即可一键调用官方 `scrcpy -Sw --power-off-on-close` 实现零折腾物理真熄屏 + 物理触控断电，并支持一键 ADB 永久录屏授权与激活 Shizuku！

---

## 2. 整套系统从 0 到 1 完整部署教程

### Step 1（进阶 / 可选）：Fork 仓库并启用 GitHub Actions 云编译与每周自动同步

> **普通使用者可直接跳过本步**，直接从 [Releases](../../releases/latest) 下载现成安装包。如果你希望完全自己从源码编译，或想在自己的账号下按周自动追踪上游新版，按以下流程操作即可。

官方 `.github/workflows/flutter-build.yml` 每次会编译 15+ 个平台并强依赖官方私有签名 Secrets，在个人 Fork 上直接运行会失败。本仓库已**彻底清理 `.github/workflows/` 下全部 11 条上游冗余工作流**（仅将版本参考文件归档至 `.github/upstream-workflow-refs/`），只保留唯一的专属流水线 [`.github/workflows/custom-build.yml`](.github/workflows/custom-build.yml)：

- **零本地编译环境**：100% 跑在 GitHub 云端 Runner（Ubuntu + Windows Server），**只打包你需要的 2 个产物**（内置 Google Maven Central Mirror 防 Android Gradle `HTTP 429` 限流与依赖缓存）：
  - **Android `arm64-v8a` APK**：`rustdesk-<上游版本>-r<N>-arm64-v8a.apk`
  - **Windows `x86_64` EXE**：`rustdesk-<上游版本>-r<N>-x86_64.exe`
- **规范版本号与双语 Release Notes**：采用 **`v<上游版本>-r<N>`** 修订号自动递增规范（如 `v1.5.5-r1`、`v1.5.5-r2`），保留历史版本随时可回滚，自动生成「中文在前 + English Notes + SHA-256 校验码」发布说明。
- **每周日自动同步上游新版（Auto Sync）**：每周日 UTC `02:00`（北京时间 `10:00`）自动检测 `rustdesk/rustdesk` 最新正式 Release → 动态解析上游依赖版本（[custom/resolve_upstream.py](custom/resolve_upstream.py)）→ 执行幂等补丁校验 → 自动编译并发布新版本至你的 **Releases**；若未来上游改版导致 Patch 冲突，15 秒内快速报错并自动创建一条 **Issue** 提醒更新补丁。

#### 操作步骤
1. **Fork 本仓库**到你自己的 GitHub 账号下；
2. 打开你 Fork 仓库的 **Actions** 标签页，若提示 *"Workflows aren't being run on this forked repository"*，点击绿色按钮 **I understand my workflows, go ahead and enable them**；
3. 手动触发首次构建：左侧点唯一的 **Custom Build (Android arm64-v8a & Windows x64 + Auto Sync)** → 右侧点 **Run workflow**：
   - `source`：选 `fork_master`（编译当前仓库源码）或 `upstream_release`（实时拉取上游最新 Release 并打补丁）
   - `build_android`：`true` / `build_windows`：`true`
   - `allow_https_21114`：默认 `false`
   - `revision`：留空自动递增（`r1`、`r2`…）；若只需定向更新某个已有修订号（如 `v1.5.5-r1`），填数字 `1` 即可
4. 等待约 **25–45 分钟** 编译完成后，前往仓库 **Releases** 页面下载 `.apk` 和 `.exe`。
   *(如需在本地或自建构建机加速编译，可参考原版 [docs/README-ZH.md](docs/README-ZH.md) 的本地/Docker 构建说明，或为个人私有/仅手动触发的工作流挂载 GitHub Self-hosted Runner。)*

> [!TIP]
> **如需通过本地 Git Push 推送你的自定义修改（最小权限原则）**：前往 GitHub `Settings → Developer settings → Personal access tokens → Fine-grained tokens` 生成限时（如 7 天）Token，**Repository access 务必只勾选当前单仓库**，仅授予 `Actions` / `Contents` / `Workflows` 三项 `Read and write`。Push 完成后即可**立即 Revoke（撤销）**——后续每周定时自动构建仅使用仓库内置的 `GITHUB_TOKEN`，不需要常驻任何 PAT。

---

### Step 2：在 QNAP NAS 部署自建 RustDesk Server（`hbbs` + `hbbr`）

推荐将服务端部署在独立的 Docker 数据卷（例如威联通第 2 卷 `/share/CACHEDEV2_DATA/rustdesk`），避免占满主业务盘。

#### 1. 解决国内 NAS 拉取 Docker Hub 超时问题
- **方法 A（推荐，原版镜像国内 Mirror 加速）**：拉取时使用国内反向代理加速前缀（内容与 Docker Hub 官方原版 SHA256 完全一致），例如：
  - `docker.m.daocloud.io/rustdesk/rustdesk-server:latest`
  - `docker.1ms.run/rustdesk/rustdesk-server:latest`
  - `docker.xuanyuan.me/rustdesk/rustdesk-server:latest`
  拉取成功后可 `docker tag <加速源镜像> rustdesk/rustdesk-server:latest` 固定为本地镜像。
- **方法 B（零第三方加速站，离线 `.tar` 导入）**：在可直连 Docker Hub 的电脑执行 `docker pull --platform linux/amd64 rustdesk/rustdesk-server:latest`（ARM 架构 NAS 改用 `linux/arm64`）和 `docker save -o rustdesk-server.tar rustdesk/rustdesk-server:latest`，再通过 QNAP **Container Station → Images → Import** 导入。

#### 2. Docker Compose 部署配置（强制 `-k _` 密钥校验）

```yaml
services:
  hbbs:
    container_name: rustdesk-hbbs
    image: rustdesk/rustdesk-server:latest
    # -k _ 强制启用 Ed25519 公私钥校验，未持公钥的公网扫描器无法接入
    command: hbbs -k _
    environment:
      - TZ=Asia/Shanghai
    volumes:
      - /share/CACHEDEV2_DATA/rustdesk/data:/root
    network_mode: host
    depends_on:
      - hbbr
    restart: unless-stopped

  hbbr:
    container_name: rustdesk-hbbr
    image: rustdesk/rustdesk-server:latest
    command: hbbr -k _
    environment:
      - TZ=Asia/Shanghai
    volumes:
      - /share/CACHEDEV2_DATA/rustdesk/data:/root
    network_mode: host
    restart: unless-stopped
```

#### 3. 获取公钥并收紧私钥权限
1. 启动容器 5 秒后，会在挂载目录 `data/` 下自动生成 `id_ed25519`（私钥，**绝不可泄露**）与 `id_ed25519.pub`（公钥，填入所有客户端的 **Key** 栏）；
2. 建议将私钥文件权限收紧为 `chmod 600 data/id_ed25519`；
3. **局域网 30 秒验证**：在同一 Wi-Fi 下的 Windows 和 Android 客户端打开 `Settings → Network → ID/Relay Server`，填入 **ID Server = `<NAS 内网 IP>`**、**Key = `<id_ed25519.pub 内容>`**，回到首页亮起绿点 **Ready** 即部署成功。

---

### Step 3：多场景安全加密通道（DDNS + 免费 SSL + WireGuard Split Tunnel）

**核心安全理念：最小暴露面（Minimal Attack Surface）**——路由器**不暴露** RustDesk `21115–21119`、**不暴露** Windows RDP `3389`、**不暴露** NAS 网页后台 `8081` 与 SMB `445`，**全网只暴露 1 个 WireGuard 高位 UDP 端口**。WireGuard 具备 **Silent Drop（静默丢包）**机制，无私钥的探测包连一个回包都收不到，公网视角近乎隐身。

#### 1. 确认动态域名（DDNS）与免费 SSL Certificate
- 在 QNAP **myQNAPcloud → DDNS** 开启二级域名（如 `<your-nas>.mycloudnas.com`），实时追踪公网 IP；
- 在 **myQNAPcloud → SSL Certificate** 选用免费的 **Let's Encrypt** 证书并开启自动续签（每 90 天自动续期）。

#### 2. 开启 QVPN Service 内置的免费 WireGuard Server
> **注意区分**：QNAP **QVPN Service 3** 中的 **QuWAN Express** 是商业云 SD-WAN（带“试用版本”与流量订阅，且 Super Node 在中国大陆不可用），直接忽略即可；左侧 **`VPN 服务器 → WireGuard`** 是**永久免费、无 License 限制**的原生功能。

1. 打开 **QVPN Service → VPN 服务器 → WireGuard**，勾选启用；
2. 点击生成服务器密钥对，**Listen Port** 建议改为随机高位端口（如 **`51888`**，避免默认 `51820`）；VPN 子网保持默认（如 `198.18.7.0/24`）；
3. 为每台随身设备（如 `Work-Laptop`、`Travel-Phone`）分别点击 **添加对等（Add Peer）**——**切忌多设备共用同一 Peer**，且务必为每个 Peer 生成 **Preshared Key（预共享密钥）**；
4. **移动办公 & 校园网最关键配置：Split Tunnel（分流路由）**！在导出的 `.conf` 客户端配置文件中，将 `[Peer]` 下的 `AllowedIPs` 设为：
   ```ini
   [Peer]
   PublicKey = <NAS_WireGuard_PublicKey>
   PresharedKey = <Peer_PresharedKey>
   Endpoint = <your-nas>.mycloudnas.com:51888
   # 分流核心：仅目标内网网段与 VPN 子网走加密隧道！
   # 酒店/咖啡厅日常上网、校园内网（教务/知网/图书馆）、视频会议全部走本地直出，不绕路不卡顿
   AllowedIPs = 192.168.x.0/24, 198.18.7.0/24
   PersistentKeepalive = 25
   ```
   > **注（远程公司内网电脑场景）**：若被控电脑位于**无公网 IP / 严禁开端口的公司内网**，可将该授权办公电脑的 RustDesk 客户端也指向你自建的 `hbbs`/`hbbr` 中继服务器（出差或在家通过自建中继端到端加密连接公司电脑，全程不经过官方公共服务器；此时请务必严格开启 Step 4 的全套防偷窥黑屏、自动锁屏、ID 白名单与离线 2FA！）。
5. **路由器唯一需要添加的 1 条 Port Forwarding**：
   - 先给 NAS 绑定静态 DHCP 内网 IP（如 `192.168.x.144`）；
   - 新增 1 条端口转发：外部端口 **`51888`** → 内部 IP **`192.168.x.144`** → 内部端口 **`51888`** → 协议选 **仅 `UDP`**。

#### 3. 酒店 / 咖啡厅 / 公司访客网 / 教学楼封锁 UDP 时的 3 级应急降级方案
部分酒店 Wi-Fi、企业访客网络或高校教学楼 Firewall 会对 UDP 限速或封死，按优先级准备降级路径：
- **L1（最简，0 改动）**：随身手机开 **4G/5G 热点**连笔记本，通过蜂窝网络直连 WireGuard；
- **L2（TCP 备选直连 / 跨网连公司电脑常用）**：若长期所在网络封死 UDP，或需要让公司内网授权电脑直接注册到你的自建中继，可在路由器映射 RustDesk 的 **`21115 (TCP)`、`21116 (TCP+UDP)`、`21117 (TCP)`**，并将客户端 ID Server 改为 `<your-nas>.mycloudnas.com`（此模式下**必须**严格落实 Step 4 的全套零验证码强认证与白名单！）；
- **L3（可选冷备通道）**：在 NAS 部署 Tailscale 并开启子网路由（`tailscale up --advertise-routes=192.168.x.0/24`），利用 TCP 443 DERP 中继穿透极严防火墙（平时关闭，仅应急启用）。

---

### Step 4：零短信验证码强认证 & 工位/家用防偷窥加固（Windows & Android）

在出差、移动办公或校园环境中往往没有备用手机收短信验证码，且受控电脑可能摆放在**开放式公司工位**或**家人常经过的桌面**，按以下清单加固所有被控设备：

1. **网络参数**（走 WireGuard 主力方案时）：
   - `ID Server`：`<NAS 内网 IP>`（如 `192.168.x.144`；若跨公网中继连公司电脑则填 `<your-nas>.mycloudnas.com`）
   - `Relay Server`：留空（自动回退到同地址 `21117`）
   - `Key`：`<id_ed25519.pub 公钥>`
2. **仅固定强密码访问**：`Settings → Security → Password` 中选择 **Accept sessions via password** + **Use permanent password**，用开源离线密码管理器 **KeePassXC** 生成 **20 位以上高强度随机密码**（关闭一次性随机密码）。
3. **ID Whitelisting（控制端白名单）**：在 `Settings → Security → Use ID whitelisting` 中只填入你随身笔记本、平板与手机的 RustDesk ID，直接拦截一切未知 ID 探测。
4. **（公网映射 / 远程公司电脑必选）离线 2FA + Trusted Devices 永不过期**：
   - 在被控端开启 **Enable 2FA**，把 TOTP Secret 存进随身设备的离线 **KeePassXC**（无需短信、无需第二部手机）；
   - 开启 **Enable trusted devices** 并将 **Trust duration (days)** 设为 **`0`（Never expire）**；
   - **出发前 / 在工位时**用随身设备连一次被控电脑并勾选 **Trust this device**——外出后随身设备凭加密 Device Token + 强密码直连，任何陌生设备即使拿到密码也无法登入。
5. **工位/家用隐私防偷窥与自动锁屏（本 Fork P1/P2/P3 已内置）**：
   - Windows 被控端确保已安装为 **Windows Service**，且 `Settings → Security → Permissions` 中的 **Enable privacy mode** 保持开启；连接并解锁桌面后将自动黑屏并屏蔽本地物理键鼠（公司同事或家人经过看不到画面也动不了鼠标键盘），断开 / 酒店 Wi-Fi 掉线 / 突然合盖后自动零闪屏锁屏；
   - 按需勾选 **Hide connection management window（E2 已解锁）**，减少工位屏幕提示干扰；
   - Android 被控端开启无障碍服务后，断开远控将自动触发 `GLOBAL_ACTION_LOCK_SCREEN` 锁屏熄屏。
6. **保持关闭不安全开关**：确保 `Allow insecure TLS fallback` 关闭、桌面端禁止远程修改 Settings。

---

### Step 5：长期外出 / 跨学期无人值守防失联（双三保险）

#### Windows 主力机 / 办公电脑（三保险）
1. **防断电停机（BIOS + WoL）**：主板 BIOS 开启 **`Restore on AC Power Loss = Power On`**（停电复电自动开机）；同时开启网卡 **Wake-on-LAN (WoL)**，万一误点关机，连上 WireGuard 后打开 NAS 或路由器后台向电脑 MAC 发送魔术包一键远程开机。
2. **防锁屏/重启掉线（Service 模式）**：安装 RustDesk Windows 版时务必点击 **Install** 安装为**系统服务（Windows Service）**，锁屏界面/刚开机未登录前即可直接远控输密码解锁，解锁后 `P1` 自动接管隐私黑屏；电源计划设为 **永不休眠（Never Sleep）**。
3. **应急第二通道（内网 RDP）**：在 Windows 专业版开启远程桌面（RDP，仅限局域网，**绝不映射公网 3389**）——连上 WireGuard 后，即使 RustDesk 进程意外崩溃也能通过 `mstsc` 连内网 IP 救回。

#### Android 备用机（三保险）
1. **供电与电池保护**：用数据线常连 Windows PC 的 USB 口持续供电，系统开启电池保护/充电上限（如 80%）防止长期满电鼓包。
2. **彻底免重启重新点“允许录屏”弹窗**：离家/出发前在 Windows 上执行一次 ADB 授权：
   ```powershell
   adb shell appops set com.carriez.flutter_hbb PROJECT_MEDIA allow
   ```
   并在手机系统设置里：关闭电池优化（设为**不受限制**）、允许自启动与后台弹出界面、多任务界面加锁、开启无障碍辅助服务。
3. **终极有线救命兜底 & 物理熄屏操作（`scrcpy`）**：因手机已通过 USB 连在 Windows 上并开启了 USB 调试（勾选始终信任本机），哪怕长期外出期间安卓系统升级或杀后台导致 RustDesk 掉线，随时远控 Windows → 打开 `scrcpy` 即可直接在电脑屏幕上操控手机并重新拉起 RustDesk；若希望操作手机时**手机物理屏幕完全熄灭且物理触控失效**，只需运行 `scrcpy --turn-screen-off --stay-awake --power-off-on-close`！

---

### Step 6：QNAP NAS 单卷多用户与零额外物理存储共享架构

典型家庭/个人 NAS 往往在主数据卷（`DataVol1`）上有 3 类角色：
- **个人完全体账号（如 `user_main`）**：持有全部学习/工作/软件/影视/敏感凭证文件，拥有读写权限；
- **普通共用账号（如 `user_shared`）**：需要直接用个人库里的常用资料，但**不能增加双倍物理磁盘占用**、**绝对不能删改原文件**、且**必须隔离敏感凭证与个人照片**；
- **局域网电视账号（如 `tv`）**：只需要只读播放影视目录，且连上 SMB 时界面不能杂乱。

#### 为什么选用「内核级只读 Bind Mount + SMB ABE + 一键硬链接」？
- **0 字节额外存储 + 实时同步**：同一卷下执行 `mount --bind SRC DST && mount -o remount,ro,bind DST`，新增文件秒同步，物理磁盘占用增量为 `0 MB`；
- **内核级防误删**：相比普通 Symlink（易因源目录 `777` 权限导致普通用户越权删除原文件，且 File Station 往往拦截跨共享软链），只读 Bind Mount 在 Linux VFS 内核层强制返回 `Read-only file system`，同时 100% 兼容 SMB、File Station 与电视播放器；
- **SMB 隐身隔离（ABE）**：对全局与所有共享开启 `access based share enum = yes`，并将 `tv` 加入 `Public` / `home` 的 `invalid users`，电视连入 SMB 时只看到唯一的影视共享文件夹，普通用户根本看不到个人私密共享与 Docker 共享；
- **重启自愈 & 关机安全卸载（不唤醒休眠硬盘、不触发安全中心告警）**：
  - 将挂载清单 `mounts.conf`（格式 `源目录|目标目录`）与管理脚本存放于独立卷；
  - 通过 `/etc/config/crontab` 每 2 分钟仅比对内存中的 `/proc/mounts`（纯内存操作，**不唤醒休眠硬盘**，NAS 重启后 1–2 分钟内自动恢复全部只读挂载）；
  - 脚本自动维护 `/etc/rcK.d/K01vol1_bind_umount` 关机卸载钩子，在 QTS 关机/升级固件卸载磁盘卷前先干净卸载所有子挂载点，避免 `target is busy` 报错；
- **按需零散单文件硬链接（`zlink.sh`）**：针对未整目录挂载的隐私目录里的个别文件，使用同卷 `ln`（文件）/ `cp -al`（目录）一键零占用硬链接至目标共享目录，删除链接绝不影响原文件。

---

## 3. 多场景高频故障排查速查表（Troubleshooting）

| 现象 | 常见原因 | 解决方案 |
|---|---|---|
| 连上 WireGuard 后，**打不开校园内网/知网，或公司/酒店网络异常变慢** | 客户端 `AllowedIPs` 填成了 `0.0.0.0/0`（全局代理把所有流量都绕回目标路由器了） | 改为 **Split Tunnel**：`AllowedIPs = <目标内网网段>/24, <VPN子网>/24`。 |
| 酒店/咖啡厅/公司访客网/教学楼连 WireGuard **握手无响应（无 Latest handshake）** | ① 当前网络封锁或限速 UDP；② 路由器未转发对应 UDP 端口；③ DDNS 刚换公网 IP 未刷新 | 先切手机 5G 热点秒测：5G 通而当前 Wi-Fi 不通即被防火墙封 UDP，切 5G 热点或启用 L2/L3 应急通道；若 5G 也不通，检查路由器 UDP 转发与 DDNS 解析 IP。 |
| 远控公司或家里 Windows 电脑时 **没有自动黑屏防偷窥** | ① 被控端未以 **Windows Service（Install）** 运行或权限不足；② 被控端关闭了 `Enable privacy mode`；③ 电脑尚停留在 Windows 锁屏页 | 先输入 Windows PIN/密码解锁进桌面（`P1` 会在解锁后 1 秒内自动黑屏）；确认已安装为 Windows Service 且 `Settings → Security → Permissions → Enable privacy mode` 为开启状态。 |
| 客户端底部不显示绿点 **Ready** 或报 **Key mismatch** | ① 未先开 WireGuard 却填了 NAS 内网 IP；② `Key` 复制漏掉末尾 `=` 号或多了空格；③ 未重启服务端容器 | 先确认 WireGuard 握手成功，再核对 `id_ed25519.pub` 整行 Base64（通常以 `=` 结尾，共 44 字符）。 |
| 连安卓手机提示「你的国家不支持手机远控」 | 客户端仍连着默认官方服务器 `rs-ny.rustdesk.com`（手机或电脑有一端没填自建 ID Server） | **两端**（控制端 + 被控手机）都必须填入同一个自建 ID Server 与 Key。 |
| 备用手机在异地突然连不上或黑屏 | 手机系统重启/清理后台导致 RustDesk 停止或录屏权限重置 | 远控有线连接该手机的 Windows PC → 打开 `scrcpy`（加 `-Sw` 可熄屏操作）重新拉起 RustDesk，必要时补跑一次 `adb appops PROJECT_MEDIA allow`。 |
| NAS 频繁弹出 NTP 同步失败或存储空间/安全中心告警 | ① 国内连 `pool.ntp.org` 超时；② 系统卷剩余空间不足 5% 会同时触发空间告警与安全中心扫描异常 | ① 将 QNAP NTP 改为 `ntp.aliyun.com`；② 在「存储与快照总管」为过满的卷在线扩容或清理大文件，再运行一次安全中心扫描。 |

---

## 4. 安全维护基线清单

- [ ] **GitHub Token 即用即撤**：Push 完代码并确认 Actions 启动后，立刻撤销临时 Fine-grained Token；
- [ ] **NAS SSH 即用即关**：日常维护完毕后关闭 QNAP SSH，并删除临时维护账号；
- [ ] **关闭多余公网暴露**：待 WireGuard 稳定运行后，关闭 myQNAPcloud 的 UPnP 自动路由器端口映射，把 NAS 管理后台也收进 WireGuard 内网；
- [ ] **离线备份关键密钥**：将 `id_ed25519` 私钥与 KeePassXC 密码库离线备份至本地加密盘，切勿提交到任何 Git 仓库。

---

## 原版 RustDesk 说明

本项目基于开源 [RustDesk](https://github.com/rustdesk/rustdesk) 构建，如需查看上游原版完整构建指南、目录结构与多语言文档，请参阅 [docs/README-ZH.md](docs/README-ZH.md) 与 [上游官方仓库](https://github.com/rustdesk/rustdesk)。
