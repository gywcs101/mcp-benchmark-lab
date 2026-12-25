# 第三方创作类 MCP 仓库工具清单与安全性核查报告（归档调研）

> **归档说明（2026-12-07 组会共识）**：本报告为前期探索性技术调研与源码级安全审计归档。鉴于 `TheMCPCompany` 定位为企业级办公基准且第三方创作类 MCP 存在安全加固与部署成本，**本学期暂不将个人/创作类任务纳入核心评测集**，聚焦免 Azure 本地 4 大企业服务（`owncloud` / `plane` / `gitlab` / `RocketChat`）。  
> **核查目的**：评估「无头运行可行性 + 真实工具粒度 + 安全性」，记录后续若扩展创作类子集时的前置加固清单。  
> **核查方法**：浅克隆各仓库至临时审计目录，直接读取源码（非仅看 README），逐一核查工具注册列表及 5 项安全维度（命令注入、路径穿越、外网外传/凭据、无头 GUI 依赖、供应链与动态代码执行）。

---

## 一、综合结论与选型建议

| 仓库 | 固定 Commit | 技术栈 / 许可 | 真实工具数 | 无头集群支持 | 安全风险评级 | 接入建议 |
| --- | --- | --- | :---: | --- | :---: | --- |
| **`TOBYCAI/image-mcp`** | `c87a3c6` | Python (`Pillow>=9.0`) / 无外部二进制 | **12** | ✅ 原生无头 stdio | 🟡 **中**（无路径沙盒） | **首选接入**：单文件 511 行，补 10 行路径白名单与像素上限即可安全入库 |
| **`jgraph/drawio-mcp`**（`mcp-tool-server` `@drawio/mcp`） | `e04d66a` | Node.js / Apache-2.0 | **9**（+1 可选） | ⚠️ 需配 `DRAWIO_BROWSER=off` | 🟡 **中**（CDN `eval` + 无目录限制） | **推荐接入（加离线配置）**：强制关闭浏览器与外网图标查询，使用本地内置索引，并限制工作目录 |
| **`Mnehmos/mnehmos.ffmpeg-llm.mcp`** | `bcc63c3` | Node.js TS + SQLite + FFmpeg / MIT | **47** | ✅ 原生无头 stdio | 🟠 **中高**（`eval(r_frame_rate)` + `extraArgs` + 绝对路径放行） | **裁剪加固后接入**：删去 `autopilot_*`（OpenRouter 外连）与 `chess_*` 领域工具，修复 `asset.ts:96` 的 `eval()`，容器内做目录隔离 |

---

## 二、逐仓库真实工具与安全审计明细

### 1. `TOBYCAI/image-mcp`（图片编辑 / 调色修图）

- **仓库与版本**：`https://github.com/TOBYCAI/image-mcp`（`HEAD`: `c87a3c6754a92b85e1878c1f0d2e06aa0ea3210a`）
- **文件结构**：单文件 `image_mcp.py`（511 行）、`requirements.txt`（仅 `Pillow>=9.0`）、`Dockerfile`。

#### 1.1 提取到的 12 个真实工具（`image_mcp.py:319-454`）
- **信息检查（只读）**：`info`
- **几何与格式**：`resize`、`crop`、`convert`、`compress`、`rotate`、`flip`、`thumbnail`
- **调色/滤镜/合成**：`effects`（支持 `greyscale`、`sepia`、`invert`、`blur`、`sharpen`、`contrast`、`brightness`）、`watermark`、`placeholder`、`overlay`

#### 1.2 5 维安全核查
1. **命令注入**：✅ **无风险**。全程调用 Pillow Python API，未使用 `subprocess`、`os.system` 或外部二进制。
2. **路径穿越 / 任意文件覆盖**：⚠️ **存在风险**。`open_image(path)`（`image_mcp.py:52-56`）与 `ensure_out(out)`（`image_mcp.py:59-64`）仅调用 `os.path.abspath()`，未做工作目录白名单校验；`ensure_out` 还会自动 `os.makedirs(d, exist_ok=True)`，模型传绝对路径或 `../` 可探测图片存在性或覆盖容器用户可写文件。
3. **外网通信与凭据**：✅ **无风险**。完全离线，无 HTTP 请求、无 API Key。
4. **无头运行**：✅ **原生支持**。标准 JSON-RPC 2.0 over stdio，无任何 GUI 依赖。
5. **供应链与资源耗尽**：✅ **轻量可控**。无 `eval` 或安装脚本；但 `h_placeholder`（`image_mcp.py:287-290`）未限制最大 `width`/`height`，恶意大参数可能申请超大内存。

#### 1.3 加固建议
- 在 `open_image` 与 `ensure_out` 增加 `os.path.realpath` + `os.path.commonpath([SAFE_WORK_DIR, target]) == SAFE_WORK_DIR` 校验；限制 `placeholder` 单边不超过 `4096px`；Docker 中原始素材以只读卷挂载。

---

### 2. `jgraph/drawio-mcp`（draw.io 官方 MCP）

- **仓库与版本**：`https://github.com/jgraph/drawio-mcp`（`HEAD`: `e04d66a98d3c7ff78b39dc71a7f6f9f8e89016d3`，Apache-2.0）
- **组件说明**：仓库含两个 MCP Server：
  - `mcp-tool-server`（`@drawio/mcp` v1.14.0，本地 stdio，支持写入 `.drawio` 文件，**适合 Benchmark**）；
  - `mcp-app-server`（`@drawio/mcp-app` v1.12.0，HTTP/MCP Apps 内联 UI 渲染，4 工具：`create_diagram`、`create_semantic_diagram`、`search_shapes`、`get_drawio_reference`，偏向富前端聊天界面）。

#### 2.1 `mcp-tool-server` 真实工具清单（`mcp-tool-server/src/index.js:631-1025`）
- **浏览器/链接模式（3 个）**：`open_drawio_xml`、`open_drawio_csv`、`open_drawio_mermaid`
- **本地 `.drawio` 文件读写（4 个，最适合确定性验收）**：`create_drawio_file`、`list_pages`、`get_page`、`set_page`
- **辅助检索与文档（2 个）**：`get_drawio_reference`、`search_shapes`
- **可选实时编辑工具（1 个）**：`get_editor_selection`（仅当 `DRAWIO_LIVE_EDITOR=on` 时暴露）

#### 2.2 5 维安全核查
1. **命令注入**：✅ **基本安全**。`openBrowser()`（`index.js:353-401`）使用 `spawn(..., { shell: false })`；在 Windows 超长 URL 时会写临时 `.html` 重定向文件并做字符转义。在评测环境中直接关闭浏览器弹窗即可完全规避。
2. **路径穿越 / 任意文件覆盖**：⚠️ **部分受限但无目录白名单**。`pages.js:15-22,259-289` 强制要求扩展名为 `.drawio`/`.xml`（新建仅 `.drawio` 且用 `wx` 独占写禁止覆盖已存在文件），但**不限制父目录**，`set_page`/`get_page` 可操作任意路径下符合后缀的文件。
3. **外网通信与远程代码 `eval()`（重要发现）**：⚠️ **中风险**。
   - `postinstall.js:11-26` 与 `cdn-cache.js:41-69,188` 会向 `viewer.diagrams.net` 与 `cdn.jsdelivr.net` 发起网络请求拉取 `libavoid-routing.js`、`drawio-elk.min.js` 及 `search-index.json`；
   - `libavoid-pass.js:47-58` 与 `elk-pass.js:32-53` 对加载到的 JS 源码直接执行 **`(0, eval)(src)`**；
   - `search_shapes`（`index.js:178,197`）默认调用 `icons.diagrams.net` 补充图标结果。
4. **无头运行**：⚠️ **需环境变量显式关闭浏览器**。默认 `OPEN_BROWSER=true`，在 Linux 集群会尝试调 `xdg-open`；必须设置 `DRAWIO_BROWSER=off`（`index.js:25`）使其只返回 URL 或写本地 `.drawio` 文件。
5. **供应链**：含 `postinstall` 脚本（`package.json:16`），但失败时静默降级不阻塞安装（`postinstall.js:23-26`）。

#### 2.3 加固建议（离线无头运行配置）
- 安装时使用 `npm ci --ignore-scripts`，运行时从本地仓库检出直接启动（仓库自带 `shape-search/search-index.json` 与 `vendor/libavoid/libavoid-routing.js` 兜底，不触发外网）；
- 必配环境变量：`DRAWIO_BROWSER=off`、`DRAWIO_ICON_SERVICE_URL=off`、`DRAWIO_BASE_URL=http://127.0.0.1:8080/`（或禁用链接类工具，仅暴露 `create_drawio_file` / `list_pages` / `get_page` / `set_page` / `get_drawio_reference`）；
- 容器中挂载独立只读/可写工作目录，并用外层代理或 `cwd` 校验限制 `.drawio` 路径不越界。

---

### 3. `Mnehmos/mnehmos.ffmpeg-llm.mcp`（FFmpeg 视频剪辑引擎）

- **仓库与版本**：`https://github.com/Mnehmos/mnehmos.ffmpeg-llm.mcp`（`HEAD`: `bcc63c38260b743738d030d5f62bfef180b6ecf8`，MIT）
- **技术栈**：Node.js (`>=18`) + TypeScript + `better-sqlite3` + 系统 `ffmpeg` / `ffprobe`。

#### 3.1 提取到的 47 个真实工具（`src/tools/actionEnum.ts:26-91`）
- **项目管理 (5)**：`project_create`、`project_open`、`project_list`、`project_info`、`project_delete`
- **素材管理 (6)**：`asset_import`、`asset_batch_import`、`asset_list`、`asset_info`、`asset_remove`、`asset_generate_thumbnail`
- **时间轴与滤镜 (12)**：`track_add`、`track_remove`、`track_reorder`、`clip_add`、`clip_trim`、`clip_move`、`clip_split`、`clip_remove`、`clip_set_speed`、`clip_set_volume`、`filter_add`、`filter_remove`
- **章节 (3)**：`chapter_add`、`chapter_remove`、`chapter_list`
- **预览与渲染 (5)**：`preview_segment`、`preview_frame`、`render_full`、`render_status`、`render_cancel`
- **音视频分析 (4)**：`analyze_audio_levels`、`analyze_scene_changes`、`analyze_silence`、`analyze_duration`
- **批处理与撤销 (3)**：`batch_tools`、`timeline_undo`、`timeline_redo`
- **非通用领域/外连工具 (9，建议在 Benchmark 中屏蔽)**：
  - 象棋专用 (5)：`chess_detect_games`、`chess_split_games`、`chess_add_overlay`、`chess_add_intro_outro`、`chess_youtube_export`
  - OpenRouter 外连 (4)：`autopilot_analyze`、`autopilot_suggest_edits`、`autopilot_apply_suggestions`、`autopilot_configure`

#### 3.2 5 维安全核查
1. **危险 `eval()`（高风险漏洞）**：🔴 **`src/tools/asset.ts:96`** 直接执行 `eval(videoStream.r_frame_rate)` 解析帧率字符串（如 `"30000/1001"`）。若媒体文件元数据被恶意构造，将导致任意 JS 代码执行。
2. **命令执行与参数注入**：⚠️ **中等风险**。`RealFFmpegRunner`（`src/engine/ffmpeg.ts:88`）与 `RealFFprobeRunner`（`src/engine/ffprobe.ts:114`）使用 `spawn(binaryPath, args)` 参数数组，默认无 `shell: true`；但 `ExportPreset.extraArgs`（`src/schemas/export.ts:38`、`src/engine/command-builder.ts:90,200`）允许向 `ffmpeg` 透传任意 CLI 参数（存在写任意文件或触发特殊 muxer/protocol 风险）。
3. **路径穿越**：⚠️ **存在风险**。`resolveAssetPath()`（`src/utils/paths.ts:38-43`）遇到 `isAbsolute(path)` 时直接原样返回，无任何根目录限制；模型可传任意绝对路径作为输入或导出目标。
4. **外网通信与凭据**：⚠️ **`autopilot_*` 依赖外网**。`src/llm/openrouter-client.ts:52,148` 向 `https://openrouter.ai/api/v1/chat/completions` 发送帧截图（需 `OPENROUTER_API_KEY`）；其余 38 个核心剪辑/分析工具完全离线本地运行。
5. **无头运行**：✅ **原生支持**。纯 stdio MCP Server，无 GUI 依赖（仅需容器内有 `ffmpeg`/`ffprobe`）。

#### 3.3 加固建议（接入前必改 4 点）
1. **修复 `src/tools/asset.ts:96`**：将 `eval(videoStream.r_frame_rate)` 替换为安全的 `"num/den"` 拆分计算函数；
2. **工具裁剪**：在网关层屏蔽 `chess_*`（5 个）与 `autopilot_*`（4 个），仅暴露 **38 个**通用剪辑/分析/时间轴工具；
3. **参数与路径收紧**：清空或校验 `extraArgs` 白名单；给 `resolveAssetPath` 与输出路径增加 `FFMPEG_LLM_WORK_DIR` 沙盒校验；
4. **容器隔离**：单独容器运行，关闭外网访问，原始素材目录只读挂载。

---

## 三、接入优先级建议

1. **最优先试点（1 周内可跑通）**：`TOBYCAI/image-mcp`（12 工具）+ `jgraph/drawio-mcp`（`mcp-tool-server` 文件操作子集，离线配置）—— 依赖极轻（纯 Python Pillow + Node.js），容器化几乎零坑点；
2. **第二批引入**：`Mnehmos/mnehmos.ffmpeg-llm.mcp`（裁剪加固后的 38 个工具）—— 其“工程创建 → 导入素材 → 静音/时长分析 → 轨道时间轴剪辑 → 渲染输出 → `ffprobe` 终态验收”的多步依赖深度极高，非常适合充实高复杂度 P1 评测集。
