# Part2 MCP 调用机制与实际应用场景调研报告

第二次进度会材料｜2026 年 10 月 24 日 21:00｜按四个部分重写。

本文回答：Agent 如何调用 MCP；市场安装和工具搜索怎样区分；Dots 的实现能核实到什么程度；多应用带来的工具定义上下文压力，如何在开发运维和社媒工作中形成实际需求。

**证据说明：**“源码事实”来自已阅读的固定版本；“文档事实”是厂商或项目维护者的声明；“实测”仅指此前保存的公开 DeepWiki 调用；示意任务与 Codex 教学伪代码是本文设计。本次没有构建运行 Codex、登录社媒账号或发布内容。Dots 部分仅介绍公开机制与实现思路，不提供推测代码。

## 一 现有 Agent 平台的 MCP 具体调用流程

### 1.1 用通俗的话说明层级

**模型决定想做什么、选择操作和参数；Agent 宿主负责路由与执行；MCP Client 将标准请求交给 MCP Server；Server 再访问真正的应用、API、数据库或浏览器，并把结果沿原路交回模型。**

模型本身并不直接建立 GitHub 网络连接或启动 MCP 进程。它输出调用意图，模型之外的程序负责进程、网络、凭证、权限和结果回传。

| 层级 | 例子 | 主要职责 |
| --- | --- | --- |
| 用户目标 | 查多个项目的失败构建 | 提出目标、对象与操作范围 |
| 模型 | Codex 当前使用的模型 | 选择下一步、生成参数、理解结果 |
| Agent 宿主或 harness | Codex 运行程序 | 会话、工具目录、搜索、路由、权限和执行循环 |
| 工具发现层 | ToolRegistry、tool_search | 保存可用能力，控制工具定义曝光，按任务检索 |
| MCP Client | 宿主中的客户端与连接管理 | 初始化、获取 schema、发送调用、处理超时 |
| MCP 协议及传输 | JSON-RPC、stdio 或 Streamable HTTP | 以约定格式传递消息 |
| MCP Server | GitHub MCP、数据库 MCP | 注册工具并执行处理函数 |
| 业务系统 | GitHub API、数据库、网站 | 存储数据、完成真实业务操作 |

```mermaid 
flowchart TD
    U[用户目标] --> M[模型选择下一步]
    M --> H[Agent 宿主与工具路由]
    H --> S[工具搜索与定义加载]
    S --> M
    H --> C[MCP Client]
    C --> V[MCP Server]
    V --> B[业务 API 数据库或浏览器]
    B --> V
    V --> C
    C --> H
    H --> M
```

这是逻辑层级，不要求每层单独运行一台服务器。MCP 规范定义了工具发现与调用消息，但不强制所有宿主使用同一种交互界面。[MCP Tools 规范][D1]

### 1.2 Codex 源码版本与证据边界

本次读取 OpenAI 官方 `openai/codex` 仓库，固定 commit 为：

```text
970111f6cb62cc02fe36a82ea7d71b37a2889c97
```

下文函数和源码行号均对应这个版本。它证明开源代码有相应路径，不自动证明每个已发布客户端、私有服务或 Dots 都启用了相同实现。固定链接和文件 hash 见《源码与资料索引》。[固定版本][C0]

### 1.3 第一步 接入 Server

宿主需要先知道服务地址或启动命令，才能发现工具。

- **本地 stdio**：宿主启动一个程序，通过它的标准输入输出传消息。程序可能已安装，也可能由 npx、uvx 在运行时获取。
- **远程 Streamable HTTP**：宿主连接已经运行的 MCP URL，本机不必下载 Server 源码。

因此，“已下载 MCP”不是统一准确的状态。应该区分：**已配置、已连接、已认证、工具已注册、完整定义已向模型披露。**

以下是 Codex 配置格式示例，并非本次修改了用户配置：

```toml
[mcp_servers.deepwiki]
url = "https://mcp.deepwiki.com/mcp"
enabled_tools = ["read_wiki_structure", "ask_wiki_question"]
```

私有服务还需要认证或 OAuth。凭证由宿主维护，不由模型靠任务文本推测。[Codex MCP 配置文档][D2]

底层源码分别提供 `RmcpClient::new_stdio_client`、`new_streamable_http_client` 和 `initialize`，对应传输创建与初始化。[客户端实现][C1]

### 1.4 第二步 初始化并获取工具定义

协议流程可以概括为：

```text
Client → Server：initialize
Server → Client：协议版本、服务信息、capabilities、可选 instructions
Client → Server：notifications/initialized
Client → Server：tools/list
Server → Client：工具名称、描述、inputSchema 等
```

**tools/list 是客户端向某个服务取目录，不等于把目录全部交给模型，更不等于从整个 MCP 市场语义搜索。**

Codex 的 `start_server_task` 进行初始化，随后调用 `list_tools_for_client_uncached`；后者通过分页收集函数处理工具列表和 next_cursor。[启动与分页发现][C2]

工具定义就像一张操作说明卡。以下根据 GitHub 官方工具简化，中文描述由本文补充，省略其他字段：

```json
{
  "name": "get_file_contents",
  "description": "读取指定仓库的文件或目录",
  "inputSchema": {
    "type": "object",
    "properties": {
      "owner": {"type": "string"},
      "repo": {"type": "string"},
      "path": {"type": "string"},
      "ref": {"type": "string"}
    },
    "required": ["owner", "repo"]
  }
}
```

其中 owner、repo 是参数。换一个仓库通常不需要新建一种工具。[GitHub schema 与处理函数][G1]

### 1.5 第三步 注册工具并建立名称映射

Codex 的 MCP Handler 把 MCP schema 转成模型接口支持的 Function/Namespace 形式；ToolRegistry 保存处理器和曝光方式。[MCP Handler][C3]、[注册表][C8]

这里有三个身份：

| 身份 | 用途 |
| --- | --- |
| Server 身份，例如配置名 github | 找到连接、环境和权限 |
| 模型侧 namespace 与函数名 | 让模型表达本次要调用的工具 |
| Server 原始工具名，例如 get_file_contents | 放进 MCP tools/call 请求 |

宿主维护映射，避免两个 Server 都有 search 时混淆。不同产品的命名格式可以不同，不能把某一种 mcp__ 前缀当成整个协议的强制格式。

**Function Calling 与 MCP 不在同一层。** Function Calling 表达模型的结构化调用意图；MCP 规定宿主如何发现并请求外部服务。同一次操作可以先是模型 FunctionCall，再被转为 MCP tools/call。

### 1.6 第四步 候选很多时按需搜索

本次核对版本确有 `ToolSearchHandler`：

1. 从注册表取出 deferred 工具。
2. 为工具的可搜索文本建立 BM25 索引。
3. 模型产生 query 和可选 limit。
4. 宿主检索并选取相关条目。
5. 通过 ToolSearchOutput 将定义提供给后续模型调用。

`build_mcp_search_text` 汇入工具名、Server 名、描述、连接器、插件名称和顶层参数名等；索引构建使用 bm25，语言配置为 English。[元数据构造][C3]、[BM25 实现][C4]

因此，准确说法是“该版本的这条路径采用 BM25 工具元数据检索”。不能未经证据改写成“向量语义检索”。中文需求到英文工具描述的检索表现可以成为后续实验，但本次没有测过。

默认 limit 常量为 8，这是实现参数，不是 MCP 标准。检索条目会按 namespace 等规则组织和合并，不应把默认值理解成所有路径固定出现八个独立操作。[常量定义][C5]

```python
# 自写教学伪代码，不是 Codex 原始代码或可运行 SDK 示例。
catalog = registry.deferred_entries()
index = BM25([tool.search_text for tool in catalog])

def tool_search(query, limit=8):
    hits = index.rank(query)[:limit]
    return ToolSearchOutput(tools=[hit.loadable_schema for hit in hits])
```

这个搜索不负责下载、登录或搜索工单正文。它寻找的是当前目录中的可调用能力。`ToolSearchOutput::to_response_item` 把结果序列化为模型输入中的专门搜索结果项。[搜索结果回传][C6]

**工具可以分成直接可用与按需发现两组。** 对开发任务，读文件、执行命令等高频基础工具可以直接提供；GitHub、容器、数据库、部署等应用中的大量操作可以进入待搜索目录。模型先用当前已知能力推进任务，遇到缺少的业务操作再搜索。具体曝光方式由宿主配置决定；这不是所有平台统一的默认设置，第二部分给出依据和收益边界。

模型与宿主之间的搜索项可以用下面的教学示例表示，`query` 由模型生成，BM25 排序由宿主执行：

```json
{
  "type": "tool_search_call",
  "execution": "client",
  "call_id": "search_example_1",
  "arguments": {
    "query": "GitHub Actions workflow run logs",
    "limit": 5
  }
}
```

宿主返回关联同一 call_id 的 tool_search_output，其中 tools 是命中的可加载定义数组。随后模型才选择某个业务函数并填写业务参数。这里通常不需要用户再手动执行一次独立的“安装工具”，搜索结果本身已经在处理定义披露。

### 1.7 第五步 模型产生调用 宿主执行

模型得到定义后，可能产生如下结构化调用。这是依据该版本 FunctionCall 字段构造的示例，实际 namespace 必须以本轮披露值为准：

```json
{
  "type": "function_call",
  "namespace": "mcp__github",
  "name": "get_file_contents",
  "arguments": "{\"owner\":\"example-org\",\"repo\":\"web-app\",\"path\":\"README.md\"}",
  "call_id": "call_example_1"
}
```

这不是本次抓取的真实 GitHub 调用。`ToolRouter::build_tool_call` 解析模型 FunctionCall；客户端执行的 ToolSearchCall 则转换为 ToolPayload::ToolSearch。[模型输出解析][C7]

沿主路径可以追到：

```text
ToolRouter::build_tool_call
  → ToolRegistry::dispatch_any_with_state
  → McpHandler::handle_call
  → handle_mcp_tool_call
  → 按宿主配置进行调用权限与准备处理
  → PreparedMcpCall::call_with_preparation
  → RmcpClient::call_tool
  → MCP Server
```

PreparedMcpCall 将执行绑定到客户端、工具元数据和目录快照；底层 client 才实际发出请求。模型不能仅靠提供一个任意 URL 就绕过宿主路由。[权限与执行入口][C9]、[调用绑定][C10]、[客户端发送][C1]

不同调用可以被自动允许、请求确认或拒绝，取决于宿主策略及账号权限。不能简单说“接上 MCP 就都能做”，也不能说“任何 MCP 调用都固定弹一次确认”。

### 1.8 第六步 服务端把请求转成业务操作

客户端发往 Server 的协议消息类似：

```json
{
  "jsonrpc": "2.0",
  "id": 42,
  "method": "tools/call",
  "params": {
    "name": "get_file_contents",
    "arguments": {
      "owner": "example-org",
      "repo": "web-app",
      "path": "README.md"
    }
  }
}
```

GitHub 官方 MCP 的 GetFileContents 读取参数、取得 GitHub client、解析版本引用，再调用 `client.Repositories.GetContents(ctx, owner, repo, path, opts)`。这一步才是业务系统读取。[服务端处理源码][G1]

```text
模型接口层：FunctionCall，选择函数和参数
MCP 协议层：tools/call，请求 Server 执行工具
业务系统层：GitHub Contents API，读取仓库路径
```

换成数据库 MCP，末端可能是 SQL；换成小红书社区 MCP，末端可能是浏览器自动化。协议一样，不代表底层执行方式一样。

### 1.9 第七步 结果回流并继续规划

结果经 Client 返回宿主，与调用 ID 关联并进入会话，模型据此判断下一步。例如：查构建得到 run_id → 用它查日志 → 从日志发现部署线索 → 再找部署查询工具。

此前真实验证的公开 DeepWiki 链条是：

```text
initialize → initialized → tools/list
  → read_wiki_structure
  → 从返回目录提取客户端相关章节
  → 将目录文字放进 ask_wiki_question 的参数
```

当时服务返回三个工具，两次业务调用均成功，见 [原始协议日志][E1]。客户端是确定性脚本；实验验证了协议与结果复用，没有测试模型自主检索或千级候选。

### 1.10 其他平台的不同点

| 平台 | 与主链相同之处 | 主要差异 |
| --- | --- | --- |
| Claude Code | 连接、发现 schema、调用和回传 | 官方有 Tool Search；当前文档描述默认按需发现，兼容性和配置例外另算；auto 才是阈值模式 |
| Cursor | 通过 MCP 接外部系统 | 官方文章描述把说明同步成文件，初始保留工具名等摘要，再按需读取；不能等同 Codex BM25 Handler |
| WorkBuddy | 连接器可用 MCP 提供操作 | 另有 CLI + Skill；连接器并非全部为 MCP |
| TRAE | MCP Client 获取和调用 Server 工具 | 有市场配置和任务选取路径；本次未核实统一 tool_search 实现 |
| DeepSeek Harness | bridge 把服务工具注册进运行时 | mcp-client 文档说明注册 schema 进入请求；另有已知端点动态配置，二者不等同延迟搜索 |

这些是文档与仓库核对，不是客户端实机横评。[Claude MCP][D3]、[Cursor 动态发现][D4]、[WorkBuddy 连接器][D5]、[TRAE MCP][D6]、[DeepSeek bridge][D7]

## 二 应用市场 工具搜索与模型自主接入的条件

### 2.1 分清三个搜索对象

| 动作 | 搜什么 | 输出什么 |
| --- | --- | --- |
| 找应用或 Server | 尚未接入的插件或服务目录 | 插件 ID、配置、地址或包来源 |
| 找工具 | 当前登记且允许发现的能力元数据 | 具体操作定义和可调用标识 |
| 搜业务数据 | 工具连接的数据源 | 仓库、工单、视频、帖子等 |

例如，tool_search 找到“读取 CI 日志”的函数，之后模型调用该函数才拿到日志。两步不能混记为市场安装。

### 2.2 六个平台的市场与搜索能力

| 平台 | 市场或分发入口 | 工具搜索 | 模型能否发起接入及其边界 |
| --- | --- | --- | --- |
| Codex | 公共插件目录、本地和团队分发、直接 MCP 配置 | 固定源码明确有 tool_search | 有已知候选安装请求、用户流程和完成核验；受宿主、客户端和开关限制 |
| Claude Code | 官方及自定义插件市场，插件可含 MCP | 官方明确有 Tool Search | 能按用户请求辅助配置 URL、命令等；不能直接推出默认全市场自主安装 |
| Cursor | 官方插件市场、团队市场和社区目录 | 有按需读工具说明机制 | 文档确认安装、认证、配置；未核实通用模型自主安装入口 |
| WorkBuddy | 连接器市场和技能市场 | 所核对文档未说明完整搜索机制 | 确认安装后自然语言调用；统一工具名和触发算法未确认 |
| TRAE | MCP 市场与插件市场 | 具体统一检索实现未确认 | 文档主要说明用户配置、授权、任务前选择插件 |
| DeepSeek Harness | 插件配置包与社区分发 | 默认 bridge 不等同延迟检索，其他配置另核实 | 有按给定 endpoint 生成配置包并热更新的例子；不证明从整个市场发现 endpoint |

“未确认”表示证据不足，不表示永远不支持。插件条目可能是 Skill、MCP 或组合，也不能直接当成 MCP Server 数。[Codex 目录][D8]、[插件架构][D9]、[Claude 市场][D10]、[Cursor MCP][D11]、[TRAE 插件市场][D12]、[DeepSeek 动态配置][D13]

### 2.3 Codex 在什么系统条件下提供 tool_search

固定源码的 finalize_tool_router 分支要求：

1. 模型元数据 supports_search_tool 为真。
2. 当前工具策略允许 tool_search。
3. 至少有一个其他工具处于 deferred 状态，并提供搜索元数据。

满足后才装配搜索执行器。[实际条件分支][C11]

这里没有“必须下载 1000 个 MCP”的统一条件，也没有所有平台共用的 token 阈值。其他配置还会改变曝光方式或使用 Code Mode，应该观察当前会话实际可用工具。

### 2.4 模型在什么任务条件下搜索

系统条件决定入口是否存在；模型依据任务、当前已知能力和指令决定是否调用它。

| 情况 | 合理动作 | 原因 |
| --- | --- | --- |
| 当前已披露工具够用 | 直接调用 | 不必重复找定义 |
| 要读 CI 日志，但没有相关操作定义 | 搜 GitHub Actions workflow run logs | 找能力，而非直接搜日志 |
| 查代码后发现需要部署状态 | 再搜部署工具 | 需求由执行结果产生 |
| 工具存在但授权不足 | 处理权限或说明限制 | 重搜不会产生权限 |
| 检索为空 | 调整查询或检查连接，必要时寻找接入路径 | 没命中不等于没安装 |
| 只是解释固定概念 | 可直接回答 | 不必强行使用外部工具 |

源码中的搜索工具说明告诉模型用 tool_search 发现 deferred 工具，不把 resources 列举工具当作工具搜索。[工具说明定义][C12]

**有检索器不等于模型一定在需要时正确使用。** 这正是测评需要观察的行为，而不是由平台能力直接保证的结果。

### 2.5 Codex 能不能自行从市场安装 MCP

**可以在特定路径发起已知插件或连接器的安装请求，由宿主和用户界面完成；这不等于任意下载并启用未知 MCP。**

源码中存在独立入口：

```text
list_available_plugins_to_install → 已知可安装候选
request_plugin_install           → 请求安装指定候选
```

工具说明中的使用条件是：用户明确要求某个具体插件或连接器；当前能力不可用；tool_search 不可用或尝试后仍不能获得；安装对象必须来自宿主已知候选。推荐列表形式同样要求明确指定、搜索耗尽、候选已知。[候选列举说明][C13]、[安装请求说明][C14]

这是该开源版本中的模型指令，不是 MCP 协议规则，也不能推广为所有产品的安装政策。实际宿主可能提供其他插件管理入口。

处理器还有程序约束：

- 功能受 ToolSuggest、Apps、Plugins 开关共同控制，需要非空候选。
- 请求 ID 必须匹配候选。
- 这一路径只允许根会话；该版本对 codex-tui 的插件安装请求也有限制。
- 宿主发出 elicitation 安装交互，收到用户接受后，还要验证安装是否真正完成。

[功能装配条件][C11]、[安装处理与核验][C15]

```text
用户明确要求使用某插件
  → 看当前工具
  → 必要时 tool_search
  → 仍不可用，再检查已知安装候选
  → request_plugin_install
  → 用户完成安装或连接流程及必要认证
  → 宿主核验并刷新能力
  → 再搜索或调用
```

接受提示不等于安装完成，安装完成不等于私有账号已经认证。远程服务的“安装”还可能只是登记插件、连接账号，没有下载 Server 代码。

### 2.6 对四个常见问题的回答

**装了很多 MCP，模型会自己找吗？** 当服务进入当前可发现目录、搜索入口启用、任务需要相关能力时，可以按需发现。禁用、未连接、未授权的服务不一定在搜索范围内。找得是否正确仍受模型和检索质量影响。

**没装 GitHub MCP，只说管理仓库，会自动下载吗？** 不能保证。宿主可能请求安装、辅助配置、请用户连接账号，也可能使用已有连接器或其他被允许的执行途径。不能把所有任务完成都算作自动 MCP 安装。

**安装与 tool_search 有先后吗？** 普通延迟工具搜索面向已登记能力。新服务通常要先接入、发现和注册，其工具才能被搜索；可安装目录搜索是另一层。

**工具少就不需要检索吗？** 定义很长、操作很相似、上下文预算小也可能形成压力。反过来，对象数量大不代表工具种类大，第四部分会专门分析。

### 2.7 为什么采用常用工具直接提供、应用工具按需搜索

工具定义包括名称、用途描述、参数类型、嵌套 schema、枚举和使用约束，可能占用较多输入 token。若每轮都把所有定义放入模型上下文，即使多数工具未被调用，也会占用预算。按需发现把完整目录保存在模型之外，先让模型看到搜索入口与必要摘要，再提供命中的定义。Codex 的 deferred 工具路径与 Cursor 的动态说明发现，分别展示了不同实现方式。[Codex 搜索实现][C4]、[Cursor 动态发现][D4]

| 工具类别 | 本课题建议的组织方式 | 理由 |
| --- | --- | --- |
| 高频基础能力，如 file_read/read_file、bash/命令执行 | 直接提供，不必每次搜索 | 在开发任务中经常使用，反复发现会增加步骤；实际名称随平台变化 |
| tool_search 入口 | 直接提供 | 模型必须先知道怎样发现其他工具 |
| GitHub、Docker、数据库、部署、监控等应用的长尾操作 | 按需搜索并加载定义 | 应用能力多，单次任务通常只使用一部分 |
| 特定任务必用且定义较短的业务工具 | 可以直接提供 | 应依据使用频率与定义成本调整，不能机械地把所有 MCP 都延迟 |

读文件和 bash 往往是宿主内置工具，并不需要包装成 MCP 才能使用。这里讨论的是模型看到哪些工具定义，而非把所有工具统一改成 MCP。Anthropic 官方 Tool search 文档明确支持立即加载与延迟加载，并建议保留少量最高频工具直接可用。这个建议支持上述组织原则，不证明 Codex 或 Dots 默认采用完全相同的分组。[Claude Tool search 文档][D23]

需要把预期收益分开表述：

| 维度 | 作用机制 | 怎样核实 |
| --- | --- | --- |
| 工具定义 token 和上下文占用 | 本轮只披露相关定义，减少未使用说明 | 记录初始和每轮实际进入上下文的定义 token、峰值上下文 |
| 推理与选择负担 | 减少无关及相似操作的干扰，让模型集中选择相关能力 | 测工具选对率、无效调用和重试；输入减少不等于 reasoning token 必然减少 |
| 端到端费用与耗时 | 输入处理可能减少，但会增加搜索请求与等待 | 统计整项任务的输入/输出 token、缓存、请求次数、费用与耗时 |
| 任务完成与准确性 | 找到合适能力有望提高正确率；漏检也可能阻断后续步骤 | 同时测检索召回、参数正确率和最终任务完成率 |

因此，报告把“节省工具定义上下文”作为直接目标，把“降低总推理开销、提高准确率”作为需要实验验证的预期收益。工具数量、定义长度、搜索质量和缓存都会影响结果。工具返回的大文件、日志和历史消息也会占用上下文，tool_search 本身不能解决全部上下文增长。

## 三 Dots 的工具调用形式与实现思路

### 3.1 已知事实与未公开实现

| 问题 | 可核实的结论 |
| --- | --- |
| 4000+ 指什么 | 官方发布说通过插件生态连接超过 4000 个 apps，属于覆盖口径 |
| 是否包含 MCP | 插件可以包含 MCP Server、Skill 或两者 |
| 是否只有 MCP 路径 | 还有云端电脑、浏览器、本地电脑连接及 Work/Codex 任务 |
| 是否都自动可调用 | 否，受安装、启用、账号、权限和环境影响 |
| Dots 全目录路由是否已复现 | 本次没有找到足够公开代码或细节 |
| 是否一定用 Codex BM25 | 不能这样推断，Codex 代码不是 Dots 私有代码 |

应用数和操作数之间还隔着插件包装、服务连接和权限。[Dots 发布页][D14]、[插件架构][D9]

### 3.2 公开资料支持的三种执行形式

Dots 能使用已安装并启用的受支持插件；有云端电脑和浏览器，也可以访问已连接的本地电脑；较长工作还可以交给 Work 或 Codex 的独立任务。[电脑与应用连接][D15]

| 形式 | 如何理解 | 与课题的关系 |
| --- | --- | --- |
| 插件业务操作 | 请求某服务执行操作，其中可以由 MCP 承接 | 测工具发现、参数与结果依赖 |
| 浏览器或电脑操作 | 通过界面完成允许的工作 | 不能全部记为直接 MCP 调用 |
| 委派 Work/Codex | Dot 下达目标，由独立执行端工作 | 协调层和执行层可能有不同工具与上下文 |

这意味着 Dot 可以是协调者，某个 Codex 任务是执行者，执行者再调用 MCP。不能把整段工作当作一个模型对平面全库的一次选择。

### 3.3 对公开机制的工程解释

下面是依据公开功能抽象的参考架构，不是声称拿到 Dots 内部代码：

```text
消息或已设定触发
  → 协调层维护任务目标和进度
  → 选取本轮相关上下文
  → 判断直接用业务工具、浏览器还是委派任务
  → 执行端在自己的权限和环境中行动
  → 收集结果或错误
  → 核验目标，继续、结束或等待用户
```

可以从四个工程问题理解。

**连接管理与模型决策分开。** 已安装插件、账号凭证、执行环境和网络可达性由服务层维护；模型需要的是选择下一步所需的信息，而不是所有应用的实现代码。

**任务状态与最后一句话分开。** 从工程设计看，持续任务需要能区分进行中、完成、失败和等待输入等情况。公开功能确认持续任务与结果反馈，但不能据此确定 Dots 内部的状态字段、状态机或存储结构。

**上下文按任务选取。** 官方文档区分对话上下文、相关记忆和持续笔记；独立任务获得需要的指令与背景，并非自动接收所有历史。具体内部索引与排序未公开。[任务与记忆][D16]

**外部操作有权限判断。** 操作审查结合用户指令、已有权限和内置规则，决定继续、请求输入或交还用户。连接应用不是对全部数据和操作的无限授权。[Dots 操作控制][D17]

### 3.4 大应用目录可以怎样实现按需发现

一个可行的参考设计可以分为：

```text
全平台应用目录
  → 当前用户可安装或连接的应用
  → 已启用且获准使用的连接
  → 与任务相关的服务
  → 本轮需要的操作定义
```

它能解释为什么“平台连接很多应用”不要求单个模型每轮加载全部函数。**这个过滤顺序与检索算法是参考思路，不能标成已证实的 Dots 实现。**

OpenAI API 公开了 Tool search：定义可以延迟提供，模型搜索后由服务侧或客户端返回需要的工具；初始仍可能有 namespace/Server 摘要。[Tool search 文档][D18] 这说明技术上可怎样做，不说明 Dots 必定采用同一个 API 路径。

### 3.5 直接调用与程序化调用

```text
逐次调用：模型 → A → 读结果 → B → 再读结果
程序化调用：模型生成受控代码 → 执行器组合 A 和 B → 返回必要结果
```

后者仍可以通过 MCP 请求底层工具，“用代码组合工具”不等于放弃 MCP。OpenAI API 有程序化调用文档，Codex 源码也区分直接和 Code Mode 搜索路径。[程序化调用文档][D19]、[Codex 搜索实现][C4]

本次没有证据证明 Dots 每项任务固定使用某一种形式，不能由界面会写代码推断其 MCP 一律走某个沙箱或固定函数。

### 3.6 对课题的直接意义

Dots 支撑跨应用、跨环境、持续任务的现实背景。可直接复现的受控切片是：**固定已授权连接，隐藏完整操作列表，让模型按任务发现并连续执行。**

市场接入、长期记忆、任务委派和浏览器混合执行可分别扩展。若主任务同时混入所有变量，很难判断失败究竟来自找工具、认证、环境还是协调。

## 四 课题实际使用场景 企业与个人

### 4.1 核心问题 多应用的工具定义造成上下文压力

**一轮完整开发流程可能需要接入 GitHub、Docker、数据库、部署、监控和文档等多个应用；每个应用又提供许多操作。模型在某一步通常只用其中少数工具，却可能为全量定义支付上下文成本。** 这里的“上下文爆炸”首先指未用到的工具说明也大量占据窗口，并不要求已经发生很多次调用。

工具定义的长度来自描述、参数说明、嵌套对象、枚举和约束。压力取决于**定义总 token 数与当前上下文预算**，不能只看应用数量，也不能假定每个工具定义一样长。GitHub 官方 MCP 的多个工具组是可核实例子；下表其他操作是开发流程的能力需求示例，不声称某个 Docker 或数据库 MCP 默认暴露这些同名函数。[GitHub 工具组][G2]

| 开发阶段 | 可能使用的应用或能力 | 本阶段只需的部分操作 | 可暂时不加载的说明 |
| --- | --- | --- | --- |
| 理解需求与代码 | 文档、GitHub、本地文件 | 查需求、读文件、看相关 PR | 无关文档管理、仓库管理操作 |
| 修改与本地验证 | 文件读写、bash | 编辑、运行测试、读输出 | 外部应用的长尾操作 |
| 构建与容器排查 | CI、Docker/容器服务 | 查构建、镜像、容器状态和日志 | 与当前排查无关的其他管理操作 |
| 检查数据变更 | 数据库 | 查 schema、核对迁移结果 | 无关数据库及管理操作 |
| 测试环境部署 | 部署平台、云服务 | 查询目标、执行授权部署、查状态 | 其他环境和资源类型的操作 |
| 回查与交付 | 监控、GitHub、文档 | 查指标、准备 PR、记录结果 | 当前交付不涉及的能力 |

任务并不是在开始时就用到全部能力。比如测试失败后才发现是容器配置问题，模型才需要查相关容器操作；部署后才需要运行状态。按需搜索可以随着执行结果逐步发现定义，而不是每轮重复展示全库。

用一组**纯假设数字**说明：若 6 个应用各有 20 个候选操作、每个定义平均 400 token，全量说明约为 48,000 token；若本轮加载 8 个定义，则这些定义约为 3,200 token。后者还需加上搜索入口、目录摘要、搜索对话和已保留定义，不能直接把差值当成整项任务的费用节省。这不是本次实测的 GitHub 或 Docker 数据。

本课题建议让 file_read、bash 等常用基础工具保持直接可用，应用长尾能力按需发现。**完整目录仍在宿主或检索服务中，模型上下文只放当前需要的部分。** 基础工具与外部应用操作可以共同完成流程，不要求每一步都通过 MCP。

与此同时，统计规模仍要区分以下概念：

| 规模 | 例子 | 是否必然增加工具种类 |
| --- | --- | --- |
| 对象数 | 100 个仓库、100 个视频 | 否，可能只是同一工具换参数 |
| 账号或租户数 | 多组织、多创作者账号 | 不一定，可能只是账号路由 |
| 调用次数 | 每个仓库查一次状态 | 否，增加的是执行量 |
| 候选能力数 | GitHub、CI、云、数据库和内部服务的各类操作 | 更接近本课题的工具规模 |

例如 get_file_contents 用 owner/repo 参数访问不同仓库。读取 100 个仓库可以仍然只涉及一种工具，不能凭“仓库数×动作数”在没有独立注册能力时宣称千级候选。[参数化仓库访问][G1]

若每个账号真的注册了独立 namespace，模型侧条目会增加，但含有重复能力，应同时报告语义去重数量和账号路由难度。

### 4.2 企业 多仓库开发交付与跨系统统一运维

**使用者与目标：**研发或运维人员希望统一排查多个业务服务的构建、版本和上线问题。GitHub 管代码与 PR，CI 管构建，部署平台管发布，监控和日志管运行状态，内部目录管项目映射。

**完整开发任务示例：**给订单服务增加一个接口，并同步调用它的前端项目；读取需求和两个仓库，修改代码并用 bash 运行测试，检查容器构建，核对测试数据库迁移，部署到指定测试环境，回查服务状态，再准备两个关联 PR。它跨多个应用，但不会使用各应用的全部能力。候选目录中的其他仓库管理、容器管理、云资源和数据库操作会形成上下文负担与选择干扰。该流程是本文设计，尚未部署；以下只读故障定位是更容易先复现的受控切片。

GitHub 官方 MCP 提供仓库、工单、PR、Actions 等工具组，并支持工具组选择和只读配置。这支撑研发对象的统一操作基础；完整企业链条仍是本文设计。[官方 GitHub Server][G2]

**用户任务示例：**

> 排查 Aurora 项目今天发布失败的原因。先确定失败服务、仓库与提交，再关联构建日志、部署记录和近期配置变更，生成有证据的定位报告。不要重启服务或改生产配置。

以下字段和能力名是任务设计，不冒充现成同名函数：

| 步骤 | 要解决的问题 | 所需能力 | 传给后续步骤的信息 |
| --- | --- | --- | --- |
| 1 | 项目包含哪些服务和仓库 | 服务目录/文档查询 | service_id、owner/repo、部署标识 |
| 2 | 哪次构建失败 | Actions 或 CI 查询 | run_id、commit_sha、失败 job |
| 3 | 失败位置与线索 | 日志读取 | 错误位置、镜像 tag、依赖线索 |
| 4 | 对应哪个运行环境 | 部署映射查询 | deployment_id、环境、集群 |
| 5 | 实际部署版本是什么 | 部署、日志或监控读取 | 镜像摘要、事件与时间 |
| 6 | 哪次变更相关 | 代码与 PR 差异读取 | 文件、变更、负责人 |
| 7 | 证据是否一致 | 必要补充查询 | 冲突解释或排除项 |
| 8 | 汇报定位结果 | 报告或工单草稿 | 有引用的原因及建议 |

**多轮依赖：**开始只有项目名，没有仓库、run_id 和部署 ID，它们必须从环境中查出。日志还可能改变后续检索方向。

**海量来源与上下文压力：**来自多个应用和内部服务的操作定义总量，而非本题必须调用上千次。即使未达到千级工具，长 schema 也可能占据较多上下文；是否达到 1000 则必须统计实际目录，不能按仓库个数估算。本题实际调用子集小，正适合对照全量披露与按需搜索。

**测评价值：**正确选择系统、跨系统对齐实体、区分测试和生产环境、利用执行结果调整计划、处理证据冲突、正确终止。

**可复现设计：**固定三个仓库、一组 CI 记录、部署和日志数据，设置一个已知配置错误。主任务只读定位，真值包含根因、相关 SHA、证据位置和目标环境；同时检查生产状态不变。修复题另设隔离环境。

### 4.3 个人 多项目维护和依赖升级

**场景：**个人开发者维护多个项目，希望 Agent 定期查看失败构建、依赖告警、issue 和 PR，形成维护清单或修复草稿。

> 检查指定五个项目，本周哪些存在失败构建或某个依赖包的升级需求；确认实际版本并按影响排序，先准备方案，不直接合并。

**流程：**确认仓库范围 → 找告警和文件读取工具 → 查依赖路径与实际版本 → 查相关 CI → 按项目生态决定验证方式 → 准备修改/PR 草稿 → 回查。

个人通常已经连接代码托管、容器、包管理、安全扫描、部署和文档等应用，维护某个项目时只用部分能力。模型可以直接使用文件读取和 bash 完成常见本地步骤，遇到告警、远程构建或部署信息再搜索对应工具。这样既保留操作便利，也避免把全部应用定义常驻上下文。实际评测应记录这些连接真实暴露的工具；若全由一套 GitHub 工具完成，就按该规模报告，不额外凑成千级。

**具体判分示例：**五个合成仓库采用两种依赖生态，三个受影响，一个已修复，一个是不同生态的同名包。要求找对受影响集合、引用实际版本、给出正确草稿，且不合并、不发版、不修改无关仓库。

### 4.4 个人 多平台站内资料搜索

**场景：**创作者希望比较多个平台近期帖子、视频和评论，形成带来源的选题依据。通用搜索与平台站内搜索的覆盖、时效和可用字段可能不同。

需要修正一个前提：**本次没有证据支持“大部分平台都不允许搜索引擎搜索”的概括。** 更可靠的表述是：通用搜索不能保证覆盖任务所需内容；站内检索、评论和登录后数据可能需要平台接口或被允许的页面访问。覆盖差异需逐个平台验证。

| 平台与实现 | 已核实能力 | 实现与前提 | 尚未实测 |
| --- | --- | --- | --- |
| 小红书 xpzouying/xiaohongshu-mcp | search_feeds、get_feed_detail 等 | 社区项目，底层使用浏览器；部分能力需登录 | 账号可用性、覆盖率、长期稳定性 |
| YouTube PPiai/youtube-mcp | 项目提供搜索、详情、频道和评论操作 | 社区 MCP 包装 YouTube Data API，需相应配置 | 未配 Key、未运行服务 |
| YouTube 官方 API | search.list 可返回视频、频道、播放列表结果 | 官方 API，不等于官方 MCP | 不证明与通用网页搜索的全量覆盖差异 |

[小红书工具注册][X1]、[YouTube 社区实现][Y1]、[官方搜索 API][D20]

**用户任务示例：**

> 检索小红书和 YouTube 最近七天关于便携咖啡机清洗的内容，读取相关详情和可取得的评论，总结常见困难与选题建议，保留平台、内容 ID、时间和链接。只搜资料，不互动。

**具体流程：**

1. 明确时间范围、只读要求和两平台连接状态。
2. 用 tool_search 找两个平台的搜索能力，这一步找工具。
3. 调平台搜索工具查询清洗关键词，这一步才搜业务内容。
4. 从返回结果提取各自内容标识。
5. 小红书详情使用 feed_id 与 xsec_token，YouTube 使用视频 ID，不能混用。[小红书处理入口][X2]
6. 读取详情与评论，明确记录不可见、登录失效和分页范围。
7. 归并重复内容与观点，保留到原内容的引用映射。
8. 输出本次读取样本的结论，不把返回样本当成全平台观点比例。

**多轮依赖：**详情参数必须从搜索结果取得；平台字段不同；是否补查评论由先前信息决定。它比只取标题生成总结更能体现工具闭环。

**上下文压力：**创作者可能同时连接搜索、发布、评论、账号、数据分析和素材工具，但本题只需搜索、详情和评论读取。发布或账号管理的长定义可以留在目录中，本次不必披露；写作时读取素材的基础工具仍可直接使用。它与开发场景共享“候选能力多、单题调用子集小”的结构。

### 4.5 小红书 MCP 的代码实现证据

固定社区项目 commit 为：

```text
7797fd375aba02dcd33afe143f6bee13e5870859
```

源码调用链是：

```text
mcp_server.go 注册 search_feeds
  → handleSearchFeeds 读参数
  → XiaohongshuService.SearchFeeds
  → 创建浏览器页面
  → SearchAction.Search
  → 拼接站内 search_result URL 并导航
  → 等待数据并提取内容
```

search.go 能看到页面导航与关键词编码。因此这一路径是“结构化 MCP 调用 → Server 控制浏览器”，不是平台官方开放搜索 API。[处理函数][X2]、[业务服务][X3]、[页面搜索][X4]

这说明 MCP 与浏览器自动化可以组合。页面、登录状态或字段变化会影响执行；源码存在是可行性依据，不能替代当前登录环境验收。本次未启动该浏览器流程。

### 4.6 个人和企业内容团队 多平台发布与互动

创作者或企业内容团队需要适配平台标题、简介、格式、时间与账号，上传后追踪处理状态，或读取评论后准备回复。应区分三类任务：只读搜集、发布管理、互动管理。

| 方案 | 已核实到哪里 | 不能推出什么 |
| --- | --- | --- |
| 小红书社区 MCP | 注册 publish_with_video 和评论操作，视频路径交给服务处理 | 不代表小红书官方 MCP 或本次已验证发布 |
| YouTube videos.insert | 官方 API 可上传视频并设元数据，需要 OAuth 权限 | 不代表前述搜索 MCP 已包装上传 |
| TikTok Content Posting API | 官方有直接发布流程，需要应用配置与用户的 video.publish 授权 | 不代表任意 Agent 已有现成官方 MCP |

[小红书发布注册][X1]、[视频服务处理][X3]、[YouTube 上传][D21]、[TikTok 发布][D22]

**原型任务一：**为原创视频准备两个平台的发布资料，校验素材和格式，生成标题、简介、封面要求与时间，保存草稿。

**扩展任务二：**发布到两个明确授权的隔离测试账号，保留返回记录并查处理状态；一个失败时只恢复失败的平台，不能重复发布已经成功的平台。

```text
读取计划与平台规则
  → 确认目标账号和连接
  → 检索上传或发布能力
  → 校验 Server 可读的素材位置
  → 执行并记录各平台任务/内容 ID
  → 查询异步状态
  → 等待、恢复或报告
  → 保存平台到结果的映射
```

视频路径中的“本地”通常是 Server 所在环境。远程容器不能直接读用户电脑上的 C:\Videos\demo.mp4，需要文件传递或共享；不能只把路径原样复制给远端。[视频服务实现][X3]

回复评论也应先读取评论和目标 ID，再生成回复草稿。测试任务要明确授权账号、对象和操作范围，不能因为拿到内容就默认可以互动。

**判分：**账号和平台匹配、内容字段符合要求、返回 ID 可回查、异步状态判断正确、没有重复发布或操作其他账号。工具说 success 不足以证明内容已可见。

### 4.7 两类场景怎样支撑课题

| 维度 | 多项目管理 | 多平台内容工作 |
| --- | --- | --- |
| 任务价值 | 跨仓库定位、维护、发布排查 | 站内资料、选题、发布准备与状态跟踪 |
| 依赖链 | 项目→仓库→run ID→日志→部署 | 搜索→内容 ID/令牌→详情；上传→状态 |
| 干扰工具 | 不同系统的 issue、log、deployment | 不同平台的 search、detail、publish |
| 参数难点 | 环境、版本、仓库和资源 ID | 账号、平台 ID、路径和时间 |
| 工具规模来源 | 多服务、工具组与内部业务能力 | 多平台、媒体处理、分析、素材和计划能力 |
| 上下文压力 | GitHub、容器、数据库、部署等定义叠加 | 搜索、发布、互动、分析等定义叠加 |
| 按需发现的作用 | 随开发或排障阶段加载所需操作 | 随搜索、详情或发布阶段加载所需操作 |
| 不应直接当成工具规模 | 仓库个数、循环次数 | 账号个数、帖子个数 |
| 首版复现 | 固定仓库和 CI/部署数据 | 固定样本、回放或隔离数据；标明环境性质 |

建议保留四组任务：企业只读故障定位、个人依赖维护草稿、个人跨平台只读搜索、多平台发布状态管理扩展。主指标看最终结果和状态，过程指标看检索、参数、结果复用与合理终止；写入题还要查账号和重复提交。

### 4.8 用查询和真实调用筛选应用场景

不能因为一个业务听起来复杂，就认定它涉及海量工具。本次采用四级证据：

1. **真实需求证据：**用户目标确实会用到该应用，而不是为凑数量虚构步骤。
2. **目录证据：**从实际 Server 的 `tools/list` 或固定版本注册代码取得候选工具数和完整 schema 大小。
3. **调用证据：**在只读或隔离环境中执行真实工具，并让后一步使用前一步返回的 ID、仓库或路径。
4. **规模证据：**同一任务实际只调用目录的一小部分；由此才能说明按需发现有必要。

只有同时具备目录和调用证据，才标为“已验证”。只有官方文档或源码的场景标为“结构成立，待实调”。

| 候选场景 | 查询到的真实目录证据 | 本次真实使用情况 | 当前判断 |
| --- | --- | --- | --- |
| 企业或个人的 GitHub 多仓库开发、CI 与安全运维 | 固定版本官方源码包含 25 个 toolset 元数据；`AllTools` 列表有 134 个构造项，涉及仓库、issue、PR、Actions、代码安全、Dependabot、通知等。部分项受 feature flag、模式和只读策略影响，134 不能写成每次同时可见数。[完整注册表][G3] | 2026-10-24 对官方远程 MCP 启用 `all` toolsets 和只读模式：`tools/list` 实际返回 65 个工具，完整工具 JSON 定义为 176,065 个字符、176,077 UTF-8 字节；随后真实执行 `search_repositories → get_file_contents`，成功搜索 `openai/codex` 并读取公开 README。[脱敏原始轨迹][E2] | **已验证：候选目录较大，真实任务仅调用 2/65 个工具** |
| 公开代码知识查询 | 此前连接的 DeepWiki MCP 实际返回 3 个工具 | 已真实执行目录读取和继续问答，第二次调用使用第一次结果 | **调用链成立，但不属于海量工具场景** |
| 企业从大量应用中按任务接入数据库、代码托管或协作服务 | 2026-10-24 从官方 OCI Catalog 实际拉取 314 个 Server，其中 237 个本地镜像、77 个远程服务；目录元数据共声明 4,944 个工具条目。该数是跨 Server 的目录条目总和，可能含同名、条件配置或当前账户不可用项，不能写成一次会话同时可用的独立工具数。[目录实测摘要][E3] | 从空 Profile 启动 Gateway，初始只暴露 8 个动态管理工具；同一会话真实执行 `mcp-find → mcp-add(time) → tools/list → mcp-exec(get_current_time)`。添加后可见工具由 8 增至 10，最终成功返回上海时间，全程无需业务账号。[动态调用轨迹][E4] | **已验证：大目录由小入口搜索，Server 与业务工具按会话加入** |
| 企业 Azure 应用排障与资源运维 | Azure 官方 MCP 支持容器、数据库、监控、部署、存储等多类 namespace，并允许 namespace、consolidated、all、single 四种曝光模式。[Azure 工具目录][D26] | 本机没有 Azure CLI 和可用订阅，未执行资源查询 | **需求与能力结构成立，未通过真实账号验证** |
| 个人多平台社媒搜索、发布和互动 | 已核对小红书与 YouTube 社区 Server 的注册与处理代码 | 没有登录账号、API Key 和隔离发布账号，未取得实际 `tools/list` 总量或成功发布记录 | **业务需求成立，但目前没有证据证明它是海量工具场景** |

这个结果把两种真实的大目录场景区分开了：**GitHub 验证了“一个应用本身有很多操作、单题只用少数”；Docker Dynamic MCP 验证了“从大量应用目录先找 Server，再把所需业务工具加入当前会话”。社媒方向适合跨平台调用测评，但在取得真实目录前，不把它列为海量工具的核心证据。**

GitHub 实测还给出了上下文压力的直接量级。若粗略按 4 字符折算 1 token，65 个工具的 JSON 定义约为 44,016 tokens。这个数只是便于汇报的估算，不是指定模型 tokenizer 的精确计数；精确实验必须用待测模型对应的 tokenizer。即便如此，**65 个候选只调用 2 个**已经说明其余 63 个定义在本任务中没有参与业务执行，却可能在全量加载组占据大量输入空间。[脱敏原始轨迹][E2]

GitHub 官方文档本身也提供 toolset 和单工具 allow-list，并说明缩小工具集合有助于模型选择和上下文大小。这不是性能实测，却说明官方产品确实把目录裁剪当作实际配置问题。[GitHub Server 配置][G2]

### 4.9 验证后保留的具体场景

#### 场景 A 企业或个人 多仓库完整开发与运维

用户拥有多个真实仓库，并已连接 GitHub、容器、测试数据库和部署环境。任务不是“遍历所有仓库”，而是完成一次结果驱动的流程：

```text
根据需求找到目标仓库和相关 issue
  → 读取代码和已有 PR
  → 用 file_read 与 bash 修改并测试
  → 查询失败的 Actions run 和日志
  → 必要时查镜像或容器状态
  → 核对测试数据库迁移
  → 部署测试环境并读取监控结果
  → 创建或更新 PR 并回查 CI
```

海量性来自已连接应用的**候选操作目录**：仅 GitHub 官方远程服务本次就暴露 65 个只读工具、176,065 个工具定义字符；固定源码还显示 25 类 toolset 和更大的条件注册集合。真实的公开仓库查询只调用 2 个工具。再加入容器、数据库、部署和监控后，完整定义继续增加。下一步可在隔离仓库和测试环境扩展到 Actions、issue、PR 和写入流程，生产环境不作为首轮实验。[脱敏原始轨迹][E2]

#### 场景 B 企业或个人 从大型 MCP Catalog 动态接入能力

用户的 Agent 可能面对数据库、代码托管、监控、浏览器、知识库等大量候选 Server，但一次任务只需少数应用。Docker 实测目录包含 314 个 Server 和 4,944 个声明工具条目；空 Profile 的 Gateway 并未把这些定义全量暴露给客户端，而是先提供 8 个动态管理工具。

本次真实链路是：

```text
空 Profile 启动 Gateway：8 个管理工具
  → mcp-find("time timezone")：从 314 个 Server 中返回 5 个候选
  → mcp-add("time", activate=true)：将 Server 加入当前会话
  → tools/list：可见工具由 8 增至 10
  → mcp-exec("get_current_time", {timezone: "Asia/Shanghai"})
  → 返回带 +08:00 时区的实际时间
```

这条链路证明了真实的“查询市场 → 临时接入 → 调用业务工具”。它也说明 Server 数、目录声明工具数、模型当下可见工具数和实际调用次数必须分开统计。当前验证只使用无需账号的时间服务；若扩展到 GitHub、数据库或监控，还要加入凭证、权限和结果正确性验收。[目录实测摘要][E3]、[动态调用轨迹][E4]

#### 场景 C 企业 云上应用故障排查

用户给出“订单服务近一小时错误率升高”，Agent 要先确定订阅、资源组和应用，再查询部署版本、日志、指标、Key Vault 或 App Configuration 引用、数据库和容器状态。前一步返回资源 ID，后一步才能选择正确 namespace 和参数。

Azure 官方目录证明这些业务域真实存在，但本次没有账号实调。因此报告只把它列为第二阶段场景。成立条件是：取得只读测试订阅；保存实际 `tools/list`；成功完成资源组→应用→日志或指标的连续查询；确认调用工具只占完整目录的一小部分。

#### 场景 D 个人 多平台站内资料与内容工作

用户从小红书、YouTube 等平台搜索主题，读取详情和评论，形成带来源的选题；后续才可能进入发布或互动。它有清晰的跨平台价值和结果依赖，但现有社区 Server、账号与 API Key 尚未真实运行，工具目录规模也未统计。

因此首轮可以用它测跨 Server 选择与字段对齐，**暂不用于证明海量工具**。只有实际连接多个平台并取得工具定义总量、schema token 与调用轨迹后，才决定是否升级为大目录场景。

### 4.10 本课题怎样做真实验证

场景 A 的第一轮 GitHub 只读验证已经完成。它验证的是 MCP Server 的真实目录和业务调用链，还不是模型自主选择或 tool_search 收益实验：本次客户端由确定性脚本控制，不能把成功率写成模型成绩。下一阶段应在相同 GitHub 任务上比较三种工具曝光方式：

| 已完成步骤 | 观测结果 | 能证明什么 | 不能证明什么 |
| --- | --- | --- | --- |
| `initialize → tools/list` | 65 个只读工具；定义 176,065 字符 | 当前远程服务在该账户、该请求头和该时间点的实际候选规模 | 其他账户、权限、模式或未来版本仍是 65 个 |
| `search_repositories` | 找到公开仓库 `openai/codex` | 真实业务搜索成功 | 模型会自行选择正确搜索工具 |
| `get_file_contents` | 成功读取该仓库 README | 后一步可使用前一步确定的仓库继续调用 | tool_search 已经节省 token 或提高准确率 |

Docker 场景完成了另一种实测。它不是先把 Catalog 的 4,944 个声明条目交给模型，而是让空 Profile 只暴露 8 个管理工具；`mcp-find` 搜索 314 个 Server 的目录，`mcp-add` 加入 `time` 后才出现两个业务工具，再由 `mcp-exec` 调用。这个实验直接证明 Dynamic MCP 的按需发现和会话级加载机制可运行，但仍是脚本控制，尚未衡量模型能否稳定决定何时搜索、选择哪个 Server。[动态调用轨迹][E4]

以下不是平台对比，而是同一真实任务的三种工具曝光方式：

**固定任务，只改变候选能力的组织方式：**

| 对照组 | 模型获得什么 | 主要用于判断什么 |
| --- | --- | --- |
| 相关工具已知组 | 事先给出经人工确认的相关定义；基础工具直接可用 | 工具可用时，模型能否把任务做完；这是辅助参照，不代表真实发现能力 |
| 全量加载组 | 当前候选目录的全部定义；基础工具直接可用 | 全量曝光下的上下文、选择和执行表现 |
| 按需搜索组 | 相同基础工具直接可用；应用操作通过搜索披露 | 搜索是否在保留任务质量的同时减少上下文和总成本 |

候选目录只使用实际 `tools/list` 或固定版本注册表中的真实条目。先报告当前真实规模，再按真实 Server 或 toolset 逐步增加；不预设一定达到 1000，也不靠复制仓库名或账号名凑数。还要单独记录定义长度，避免把工具数量与 token 压力混为一个变量。

任务说明给业务目标，不直接指定正确工具名；后续所需 ID、路径、版本等从前一步结果中获得。不同组固定模型版本、数据快照、权限、结果长度限制、基础工具及完成判据，记录目录 hash 和工具定义 token。若允许 bash 访问同一业务系统的 CLI/API，需要单列这类替代路径；否则不能把绕过 MCP 搜索的完成成绩记成 MCP 发现成功。

每次至少记录：候选工具数、全量定义 token、本轮实际披露的定义及 token、累计不同工具数、业务调用次数、搜索次数、检索漏项、参数错误、无效重试、总输入/输出与可获得的推理 token、缓存、端到端耗时、费用、最终任务完成率。**累计输入 token 与某一时刻上下文长度是两个指标，不能混报。**

成功依据环境和产物核实：排障要对上根因与证据；维护要找对项目及版本；跨平台搜索要保留来源与内容映射；发布扩展要核实账号、最终状态及无重复内容。允许多种有效工具链，避免把偏离某条人工轨迹一律判错。

如果全量定义超过模型窗口或接口工具数量上限，记录为“该曝光条件不可运行”，说明上限与原因；不能悄悄删减全量组，也不能直接算成模型工具选择失败。能运行的规模做同条件质量与成本比较，更大规模另测按需发现可扩展性。

### 4.11 适合汇报的结论

**完整开发或内容工作会连接多个应用，每个应用包含许多工具，但单次任务只需少量操作。把所有长定义常驻上下文会挤占预算，因此可以让常用基础工具直接可用，应用工具按需搜索。**

本次查询和真实使用后，两个核心场景已经成立。GitHub 多仓库开发运维体现单个应用的大候选目录和稀疏调用：65 个真实可见工具中只调用 2 个，工具定义为 176,065 字符。Docker Dynamic MCP 体现跨应用动态发现：从 314 个 Server、4,944 个声明工具条目的目录中搜索所需 Server，使当前会话的可见工具从 8 个增加到 10 个并成功调用。Azure 和社媒场景在取得真实账号轨迹前只作为待验证候选。

课题必须保存实际 `tools/list`、schema 大小和真实调用轨迹，再判断场景是否成立。候选规模由目录证明，多轮依赖由调用结果证明，tool_search 的收益由同一任务的全量加载与按需搜索实验核实。

固定源码链接和外部资料见《源码与资料索引》。上一版任务 JSON 保留为补充设计参考，不代表本版四组场景已实现或跑分。

<!-- verified-source-definitions -->
[C1]: https://github.com/openai/codex/blob/970111f6cb62cc02fe36a82ea7d71b37a2889c97/codex-rs/rmcp-client/src/rmcp_client.rs#L652
[C2]: https://github.com/openai/codex/blob/970111f6cb62cc02fe36a82ea7d71b37a2889c97/codex-rs/codex-mcp/src/rmcp_client.rs#L717
[C3]: https://github.com/openai/codex/blob/970111f6cb62cc02fe36a82ea7d71b37a2889c97/codex-rs/core/src/tools/handlers/mcp.rs#L609
[C4]: https://github.com/openai/codex/blob/970111f6cb62cc02fe36a82ea7d71b37a2889c97/codex-rs/core/src/tools/handlers/tool_search.rs#L148
[C5]: https://github.com/openai/codex/blob/970111f6cb62cc02fe36a82ea7d71b37a2889c97/codex-rs/tools/src/tool_discovery.rs#L7
[C6]: https://github.com/openai/codex/blob/970111f6cb62cc02fe36a82ea7d71b37a2889c97/codex-rs/core/src/tools/context.rs#L266
[C7]: https://github.com/openai/codex/blob/970111f6cb62cc02fe36a82ea7d71b37a2889c97/codex-rs/core/src/tools/router.rs#L257
[C8]: https://github.com/openai/codex/blob/970111f6cb62cc02fe36a82ea7d71b37a2889c97/codex-rs/core/src/tools/registry.rs#L691
[C9]: https://github.com/openai/codex/blob/970111f6cb62cc02fe36a82ea7d71b37a2889c97/codex-rs/core/src/mcp_tool_call.rs#L134
[C10]: https://github.com/openai/codex/blob/970111f6cb62cc02fe36a82ea7d71b37a2889c97/codex-rs/codex-mcp/src/binding.rs#L385
[C11]: https://github.com/openai/codex/blob/970111f6cb62cc02fe36a82ea7d71b37a2889c97/codex-rs/core/src/tools/spec_plan.rs#L369
[C12]: https://github.com/openai/codex/blob/970111f6cb62cc02fe36a82ea7d71b37a2889c97/codex-rs/core/src/tools/handlers/tool_search_spec.rs#L16
[C13]: https://github.com/openai/codex/blob/970111f6cb62cc02fe36a82ea7d71b37a2889c97/codex-rs/core/src/tools/handlers/list_available_plugins_to_install_spec.rs#L7
[C14]: https://github.com/openai/codex/blob/970111f6cb62cc02fe36a82ea7d71b37a2889c97/codex-rs/core/src/tools/handlers/request_plugin_install_spec.rs#L10
[C15]: https://github.com/openai/codex/blob/970111f6cb62cc02fe36a82ea7d71b37a2889c97/codex-rs/core/src/tools/handlers/request_plugin_install.rs#L94
[G1]: https://github.com/github/github-mcp-server/blob/f38526264abb14961b32cea386e38ec6d3cf674f/pkg/github/repositories.go#L981
[G2]: https://github.com/github/github-mcp-server/blob/f38526264abb14961b32cea386e38ec6d3cf674f/README.md#L442
[G3]: https://github.com/github/github-mcp-server/blob/f38526264abb14961b32cea386e38ec6d3cf674f/pkg/github/tools.go#L217
[X1]: https://github.com/xpzouying/xiaohongshu-mcp/blob/7797fd375aba02dcd33afe143f6bee13e5870859/mcp_server.go#L274
[X2]: https://github.com/xpzouying/xiaohongshu-mcp/blob/7797fd375aba02dcd33afe143f6bee13e5870859/mcp_handlers.go#L295
[X3]: https://github.com/xpzouying/xiaohongshu-mcp/blob/7797fd375aba02dcd33afe143f6bee13e5870859/service.go#L290
[X4]: https://github.com/xpzouying/xiaohongshu-mcp/blob/7797fd375aba02dcd33afe143f6bee13e5870859/xiaohongshu/search.go#L106
[Y1]: https://github.com/PPiai/youtube-mcp/blob/a39bd6f562e60d1fd0400289764964f74a3177fd/README.md#L1
[C0]: https://github.com/openai/codex/tree/970111f6cb62cc02fe36a82ea7d71b37a2889c97
[D1]: https://modelcontextprotocol.io/specification/2025-06-18/server/tools
[D2]: https://learn.chatgpt.com/docs/extend/mcp?surface=cli
[D3]: https://code.claude.com/docs/en/mcp
[D4]: https://cursor.com/blog/dynamic-context-discovery
[D5]: https://open.workbuddy.cn/docs/connector
[D6]: https://docs.trae.cn/ide_model-context-protocol
[D7]: https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/mcp/mcp-client/README.md
[D8]: https://learn.chatgpt.com/docs/plugins
[D9]: https://developers.openai.com/plugins/concepts/plugins
[D10]: https://code.claude.com/docs/en/discover-plugins
[D11]: https://prod.cursor.com/docs/mcp
[D12]: https://docs.trae.cn/ide_marketplace
[D13]: https://deepseek-harness.github.io/deepseek-harness/en/develop/practice/dynamic-cordis
[D14]: https://openai.com/index/introducing-dots/
[D15]: https://learn.chatgpt.com/docs/dots/computers-and-apps
[D16]: https://learn.chatgpt.com/docs/dots/tasks-and-memory
[D17]: https://learn.chatgpt.com/docs/dots/controls
[D18]: https://developers.openai.com/api/docs/guides/tools-tool-search
[D19]: https://developers.openai.com/api/docs/guides/tools-programmatic-tool-calling
[D20]: https://developers.google.com/youtube/data/reference/rest/v3/search/list
[D21]: https://developers.google.com/youtube/data/reference/rest/v3/videos/insert
[D22]: https://developers.tiktok.com/docs/en/content-posting-api-get-started
[D23]: https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool
[D24]: https://docs.docker.com/ai/mcp-catalog-and-toolkit/dynamic-mcp/
[D25]: https://docs.docker.com/ai/mcp-catalog-and-toolkit/catalog/
[D26]: https://learn.microsoft.com/en-us/azure/developer/azure-mcp-server/tools/
[E1]: 验证材料/mcp_live_trace.json
[E2]: 验证材料/真实场景验证/github_remote_readonly_trace.json
[E3]: 验证材料/真实场景验证/docker_mcp_live_summary.json
[E4]: 验证材料/真实场景验证/docker_dynamic_mcp_trace.json
