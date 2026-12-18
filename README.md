# 轻律 QingLv Player

<p align="center">
  <img src="docs/app_icon_preview.png" width="140" alt="轻律 App Icon" />
</p>

<p align="center">
  <b>一款约 1.1 MB 的极简 Android 音乐播放器</b><br/>
  Material 3 Expressive 设计 · 本地曲库与内嵌封面 · LRC 歌词与在线刮削 · 手势与弹性动效 · 纯自研构建工具链
</p>

<p align="center">
  <img alt="License" src="https://img.shields.io/badge/license-MIT-blue.svg" />
  <img alt="Android" src="https://img.shields.io/badge/Android-8.0%2B%20(API%2026%2B)-3ddc84.svg" />
  <img alt="Target" src="https://img.shields.io/badge/targetSdk-36-3ddc84.svg" />
  <img alt="Size" src="https://img.shields.io/badge/APK-~1.1%20MB-6a4cff.svg" />
  <img alt="No AndroidX" src="https://img.shields.io/badge/AndroidX%20%2F%20WebView%20%2F%20JNI-none-important.svg" />
</p>

> **English**: QingLv Player is a lightweight Android music player (~1.1 MB) written in a small Java subset ("J-Lang") and compiled to DEX by a fully custom, pure-Python toolchain — no AndroidX, no WebView, no native libraries. It features Material 3 Expressive light/dark themes, local library with embedded album art, synced LRC lyrics and online metadata scraping, swipe-to-delete, spring gestures, media session/lock-screen controls and more.

---

## 功能特性

### 界面与主题
- **Material 3 Expressive 视觉**：大圆角、胶囊按钮、清晰的层次与高对比配色。
- **浅色 / 深色双主题**（正常版自动跟随系统深色模式，无需手动按钮）：
  - **浅色**：浅薰衣草底、亮紫主色、封面沾色流光、半透明歌词卡片；
  - **深色**：深靛紫高明度/高饱和背景 + 封面取色柔光、M3 分层 tonal 卡片、深色磨砂玻璃标签栏与歌词卡片、深色高饱和沾色流光（封面图不压暗、不染色）。
- **全屏播放页**：封面取色流动背景、`GlassCard` 深色毛玻璃、弹簧开合动画；支持**下滑关闭**全屏页。
- **主页面**：顶部「歌曲」标题、筛选胶囊（全部 / 收藏 / 最近）、下拉阻尼回弹（无回弹复位）、底部迷你播放器。
- 提供两个安装变体：**正常浅/深色自动切换版** 与 **仅深色版**（启动即深色，适合无法切换系统深色的环境）。

### 曲库与封面
- 扫描本机音频（MediaStore），与 2 首内置 AAC 试听曲目（《欢乐颂》《卡农》，含内置封面与 LRC）合并展示。
- **本地音乐封面**：后台单线程 `MediaMetadataRetriever` 提取内嵌封面（FLAC / MP3 / M4A 等），Android 10+ 无内嵌时尝试 `loadThumbnail`；内存 LRU 缓存（最多 24 张），列表滚动不阻塞；列表封面、迷你播放器、全屏大图、通知大图与取色均可使用。
- 收藏、最近播放、按标题/歌手/专辑滚动展示；无封面曲目使用渐变 + 首字占位图。

### 播放与系统集成
- 本地/资产音频播放、进度拖动、上一首 / 下一首、顺序 / 列表循环 / 单曲循环、随机播放、播放完成自动切歌。
- **系统媒体控制**：`MediaSession` + 前台服务 `PlaybackService` + `MediaStyle` 通知；支持通知栏、锁屏与控制中心的播放/暂停/切歌/进度，锁屏公开显示封面与曲目信息。
- 播放期间持有 `PARTIAL_WAKE_LOCK`；音频焦点丢失时暂停并记录进度，再次播放时重建 `MediaPlayer` 并从原位置恢复（用于规避部分设备/容器上复用旧实例导致的恢复加速问题）。
  - *已知问题*：在部分设备/容器（如 ALink 模拟环境）上，被视频或其他音频中断后恢复仍可能出现变速，原因与具体音频栈相关，仍在持续排查。

### 歌词与在线刮削
- LRC 解析与逐行高亮、自动滚动；支持内置歌词、本地/内嵌歌词与在线歌词。
- 通过网易云音乐公开检索接口自动刮削**歌词、专辑简介、歌手资料**，本地缓存刮削结果，失败可重试。
- **自定义搜索词刮削**：简介/歌手未匹配成功时，可在重试按钮下方输入搜索词手动刮削；匹配逻辑对自定义歌手词优先精确/首条结果。
- 歌词、简介、歌手三标签胶囊，支持下滑手势与状态提示。

### 手势与动效
- **左划删除**：前 1/2 露出删除键带 0.78 倍阻尼，过半后跟手；松手过 1/2 或快速左滑用弹簧曲线弹开，未过则弹回；删除键与音乐卡片为遮挡关系；删除时卡片压缩加速滑出、删除键弹一下淡出；删除当前曲目自动切到下一首，支持长按右上角刷新恢复已移除曲目。
- **按键弹性**：播放、切歌、循环/随机、收藏、关闭、刷新、删除、重试/刮削等按钮按压缩小、松手 Overshoot 回弹。
- **全屏歌词页下滑关闭**：跟手阻尼、遮罩渐隐，超过阈值或快速下滑即关闭并自然露出底层小窗。
- 全屏开合采用 `IosSpringInterpolator` 弹簧曲线；下拉复位使用 `postOnAnimation` 对齐 VSync。

### 轻量
- 单个 `classes.dex`（约 200 KB），APK 约 1.1 MB；无 AndroidX、无 WebView、无原生 `.so` 库、无第三方 SDK。
- 仅声明必要权限：网络、读取音频、前台服务（媒体播放）、通知、WakeLock。

---

## 下载与安装

APK 发布在 [GitHub Releases](https://github.com/yyk114514/qinglv-player/releases)（`dist/` 目录不提交到仓库）：

```bash
git clone https://github.com/yyk114514/qinglv-player.git
cd qinglv-player
```


| 变体 | 包名 | 桌面名称 | 行为 | 版本 |
| --- | --- | --- | --- | --- |
| 正常切换版 | `com.qinglv.player` | 轻律 | 浅色 = v1.0.8 样式；深色 = M3 深色 + 毛玻璃 + 高饱和流光；自动跟随系统深色模式 | `1.0.14 (17)` |
| 仅深色版 | `com.qinglv.player.dark` | 轻律·深色 | 启动即深色、始终深色；独立包名，可与正常版同时安装 | `1.0.14-dark (17)` |

- 两个 APK 使用同一签名证书，可直接覆盖安装同包名的旧版本；不同变体包名不同，可并存。
- 官方发布签名证书 SHA-256 指纹：`b0a1b20fb725a4e03666ffcf2a6ed15ae61faa61158fd16069da65fbb27a96c3`（自签名 RSA-2048）。
- 若自行构建（未配置官方密钥）会使用临时签名，与官方 APK 签名不同，覆盖安装前需先卸载旧版。
- 在 iPhone 上可通过 ALink Apps 等 Android 兼容容器安装 APK；本项目仅提供 Android APK，**不提供 iOS `.ipa`**（APK 无法直接转为 IPA，原生 iOS 版需要独立的 Swift/SwiftUI 工程与 Xcode/Apple 签名环境）。

当前版本（v1.0.14）发布包校验：

| 文件 | 大小 | SHA-256 |
| --- | --- | --- |
| `QingLv-1.0.14.apk` | 1,179,965 字节（约 1.13 MB） | `0af0271b19c101cc52636e33939201c0e859f326dd773668b4e1d0f6ab643481` |
| `QingLv-1.0.14-dark.apk` | 1,179,960 字节（约 1.13 MB） | `d40de7035390173795e0748ad4b86e7bd3a33e3d390e814dc20174b226e5574f` |

完整版本历史见 [CHANGELOG.md](CHANGELOG.md)。

### 发布新版本（维护者）

```bash
# 修改 tools/build_apk.py 中的版本号与 tools/ 素材后：
python3 tools/build_apk.py auto
python3 tools/build_apk.py dark
git commit -am "release: vX.Y.Z"
git tag vX.Y.Z && git push origin main --tags
# 在 GitHub Releases 中新建对应 tag 的 Release，上传 dist/QingLv-X.Y.Z*.apk 即可
```

---

## 从源码构建

### 环境要求
- Python 3.10+（标准库即可完成 APK 构建，无需 Gradle / Android SDK / JDK）
- 仓库已预置 Android API 36 框架类缓存（`tools/data/android_ref/`），可离线构建；若缺失所需的类，编译器会自动从 Maven Central 按需拉取（Robolectric `android-all`，需联网）
- 可选：`node`（运行 `tools/verify_signature.js` 检查 APK 签名）
- 可选：`Pillow`（仅重新生成图片/图标素材时需要）；`ffmpeg`（仅重新生成内置 AAC 试听音频时需要）

### 构建步骤

```bash
# 可选：生成自己的发布签名密钥（生成 build/qinglv-release-key.json，请妥善保管，切勿提交）
# 不执行时，构建会自动使用内置调试密钥签名（仅适合本地/CI 测试，不能覆盖官方发布版）
python3 tools/gen_signing_key.py

# 构建正常浅/深色切换版 -> dist/QingLv-1.0.14.apk
python3 tools/build_apk.py auto

# 构建仅深色版 -> dist/QingLv-1.0.14-dark.apk
python3 tools/build_apk.py dark

# 校验 DEX（ART DexFileVerifier 规则）
python3 tools/verify_dex_strict.py dist/QingLv-1.0.14.apk
```

- `build_apk.py auto|dark` 会根据变体自动重写 `src/Variant.j`（包名、应用名、`DARK_ONLY`）并输出对应 APK，同时写入 `build/build_meta_*.json`。
- 如需重新生成素材：

```bash
DSH_PYTHON_SHARED=1 python3 tools/gen_assets.py icon    # 生成启动图标（读取 assets/_icon_source.png）
python3 tools/gen_assets.py icons                       # 重新栅格化 Material Symbols 图标
python3 tools/gen_audio.py                              # 重新合成内置 AAC 试听（需要 ffmpeg）
```

> `gen_assets.py` 中封面/音频合成使用 macOS 系统字体，属于可选素材流程；仓库已包含生成好的全部素材，正常构建无需运行。

### GitHub Actions（可选）
仓库提供构建工作流模板 [`tools/ci/build.yml`](tools/ci/build.yml)：每次推送 / PR 自动构建两个变体、校验 DEX 并上传 APK 工件。
- 启用方式：在 GitHub 网页端进入 **Actions → New workflow**，或将该文件复制到 `.github/workflows/build.yml` 后提交（需要具备 `workflow` 权限的 PAT / SSH / 网页登录；部分 OAuth 连接器无此权限）。
- 如需在 CI 中产出与官方发布一致的签名，请在仓库 **Settings → Secrets and variables → Actions** 添加 `QINGLV_KEY_JSON`（内容为 `build/qinglv-release-key.json` 的完整 JSON）；
- 未配置时 CI 会使用内置调试密钥签名，仅用于测试。

---

## 项目结构

```text
QingLvPlayer/
├─ src/                 # J-Lang 源码（Android 应用逻辑，44+ 个类）
│  ├─ MainActivity.j    # 主界面、全屏播放页、曲库/播放/刮削/主题与手势
│  ├─ PlaybackService.j / MediaCenter.j / MediaSessionCb.j   # 前台服务与系统媒体控制
│  ├─ AuroraPanel.j / GlassCard.j / MainBackdropView.j       # 深色流光、毛玻璃、主界面背景
│  ├─ PullDownPage.j / SwipeRow.j / SheetSwipeListener.j / PressScaleListener.j / IosSpringInterpolator.j
│  ├─ ArtCache.j / ArtLoader.j / CoverView.j / ArtworkView.j # 本地封面异步加载与绘制
│  ├─ Scraper.j / BgTask.j / Lyrics.j / Id3Lyrics.j / LyricsView.j
│  ├─ Squircle.j / SquircleCard.j / SquircleDrawable.j       # 超椭圆圆角
│  ├─ Theme.j / Ui.j / Variant.j / Track.j / TrackAdapter.j  # 主题、组件与数据模型
│  └─ BootActivity.j / CrashLog.j / CrashSaver.j             # 启动与崩溃诊断
├─ tools/               # 纯 Python 构建工具链
│  └─ ci/build.yml      # GitHub Actions 工作流模板（复制到 .github/workflows/ 启用）
│  ├─ jlang.py / jlc.py           # J-Lang 词法/语法/类型检查与 Dalvik 字节码生成
│  ├─ dexlib.py                   # DEX 文件写入（含 try/catch 规范化）
│  ├─ apkbuild.py / build_apk.py  # ARSC、AXML 清单、自适应图标、打包与签名
│  ├─ verify_dex.py / verify_dex_strict.py / verify_types.py  # 结构 / ART / 类型数据流校验
│  ├─ vendor/pureapk/             # 纯 Python APK v1+v2 签名与打包
│  ├─ svgicons.py / gen_assets.py / gen_audio.py / gen_signing_key.py
│  └─ data/robo_entries.pkl       # Android 框架类索引（构建期参考）
├─ assets/              # 图标、封面、内置音频与 LRC、`_icon_source.png` 图标原图
├─ res/mipmap/          # 自适应启动图标图层（背景 / 前景）
├─ docs/                # 图标预览等文档图片
├─ dist/                # 本地构建输出（gitignore；发布时上传 Releases）
└─ CHANGELOG.md / README.md / LICENSE / THIRD_PARTY_NOTICES.md
```

---

## 技术亮点

本项目没有使用 Android Studio、Gradle、AndroidX 或任何原生依赖，全部构建链路均为自研纯 Python 工具：

1. **J-Lang → DEX 编译器**
   - 一个小型 Java 子集语言（类、接口、继承、泛型擦除前的静态类型、数组、long/float/double、try/catch、嵌套类型导入等），由 `jlang.py` 解析、`jlc.py` 做类型解析/方法分派/寄存器分配/字节码生成；
   - `dexlib.py` 负责 DEX 结构、字符串/类型/原型/字段/方法 ID 排序、代码项、异常表、调试信息与 MUTF-8；`normalize_tries()` 会把嵌套 try/catch 的重叠区间拆分为符合 ART 要求的非重叠 `try_item`。
2. **APK 资源与清单**
   - `apkbuild.py` 直接生成二进制 `resources.arsc`（string/mipmap 资源表）、AXML 二进制 `AndroidManifest.xml`、自适应图标 XML 与 ZIP 对齐；
   - 通知图标与操作图标复用现有 mipmap 资源类型，清单使用标准 flags 整数编码（`foregroundServiceType=2`）。
3. **纯 Python 签名**
   - `vendor/pureapk` 实现 RSA-2048 密钥生成、自签名证书、PKCS#1 v1.5 / v2 分块 SHA-256 签名，不依赖 `apksigner`/`jarsigner`。
4. **自研校验**
   - `verify_dex_strict.py` 按 ART `DexFileVerifier` 规则检查 DEX 头、Map、ID 排序、类数据、访问标志、代码项、异常表、分支目标、寄存器、宽寄存器对、MUTF-8 与对齐；
   - 编译期类型/数据流校验器检查寄存器类型，确保生成字节码通过 ART 校验。
5. **零运行时依赖**
   - 仅单个 `classes.dex` + 自研视图组件（`CoverView`、`ArtworkView`、`LyricsView`、`SeekBarView`、`SquircleCard`、`GlassCard`、`AuroraPanel` 等全部直接基于 Android View/Canvas 绘制）。

---

## 设计说明

- **浅色模式**：浅薰衣草背景、亮紫主色、浅色列表/当前行卡片、迷你播放器；全屏播放页使用封面取色的柔和径向光斑与半透明歌词卡片。
- **深色模式**：深靛紫背景（非纯黑）+ 封面取色高饱和柔光；列表为 M3 分层 tonal 卡片（当前行 `primaryContainer`）；全屏播放页为深色高饱和沾色流光 + 深色毛玻璃标签栏/歌词卡片；封面图本身不做压暗或染色。
- 所有圆角均为 Path + 三次贝塞尔超椭圆（`Squircle`），包括封面、小窗、卡片、Tab 与删除按钮。

---

## 已知限制与说明

- **音频中断恢复**：部分设备/容器在视频或其他音频抢占焦点后恢复播放仍可能变速；应用已采用“重新创建 `MediaPlayer` + 恢复位置”的方案，仍待更多真机验证。
- **在线刮削**：依赖网易云音乐公开检索接口，接口可用性与地区网络环境相关；仅用于个人学习与曲目资料补全。
- **未提供 IPA**：仅 Android APK；如需原生 iOS 版本需另建 Swift/SwiftUI 工程并在 macOS/Xcode 环境签名构建。
- **ALink / 模拟器**：系统深色模式切换依赖容器向 Android 传递 `uiMode`；若容器无法切换，请使用「仅深色版」。

---

## 贡献者

- **yyk114514** — 项目作者 / 维护者
- **爱吃白饭的大肥鱼** — 贡献者

---

## 贡献

欢迎提交 Issue / PR 反馈问题或改进：
- 提交 Issue 时请附上设备/系统版本、复现步骤与现象描述；
- 修改构建工具链或生成逻辑后，请运行 `tools/verify_dex_strict.py` 确认 DEX 校验通过；
- 请勿提交 `build/`、签名密钥或 `.gitignore` 中的缓存文件。

---

## 许可证

- 代码以 [MIT License](LICENSE) 开源。
- 图标、音频与第三方组件说明见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
