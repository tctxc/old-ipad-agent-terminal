# Old iPad as AI Agent Terminal · 老 iPad 变身 AI Agent 终端

> 手上有两台闲置 iPad：**iPad 3（2012，iOS 9.3.5）** 和 **iPad Air（2013，iOS 12.5.8）**。
> 目标是做一个轻量终端——床头或桌上随手一台，输入指令就能和自建的 AI Agent 交互，不必每次开电脑。
>
> 预期只是搭个 Web 页面。实际过程中需求被拆成四层，每层都有各自的限制：现代 Web UI 打不开、现成前端不适配、自建页面仍需优化、最后一层是 iPad 3 中文输入的硬限制（iOS 9 WebKit 的固有 bug，苹果已在后续版本修复，但 iPad 3 永久停更拿不到）。
>
> 最终结果：**iPad Air 作为主力终端可用；iPad 3 无法作为文字终端，改作媒体播放器。**

[![Platform](https://img.shields.io/badge/platform-iOS%2012.5.8-blue)]()
[![Frontend](https://img.shields.io/badge/frontend-ES3%20%2B%20server--rendered-green)]()
[![Backend](https://img.shields.io/badge/backend-Python%20stdlib-yellow)]()

![iPad Air 运行效果](docs/screenshot-landscape.png)

<details>
<summary>竖屏效果</summary>

![竖屏](docs/screenshot-portrait.png)

</details>

---

## 一、初始目标与设备约束

| 设备 | 系统 | 硬件 | 系统上限 |
|---|---|---|---|
| iPad 3（the new iPad，2012） | iOS 9.3.5 | Apple A5X 双核 / 1GB RAM | 9.3.5，已停止更新 |
| iPad Air（2013） | iOS 12.5.8 | Apple A7 / 1GB RAM | 已停止更新 |

先明确两点系统层面的约束，它们决定了后面所有方案的边界：

1. **系统版本不可升级**。两台设备都停在各自最后可用的 iOS 版本，拿不到后续的系统修复和 WebKit 更新。
2. **iOS 第三方浏览器内核不可更换**。360、QQ、UC 等浏览器在 iOS 上均为系统 WebKit 套壳，"换浏览器"只是换外壳，WebKit 版本随系统走，**不可改变**。

这两条约束贯穿全过程，也是最后判定 iPad 3 无解的直接依据。

---

## 二、第一层：现代 Web UI 打不开

**目标**：先试现成的 Web 控制台（OpenClaw Control UI 等）。

**现象**：桌面端（Mac / Windows）访问同一地址正常；iPad Safari / iPad Air Safari / 360 浏览器均白屏，无可见报错。

**分析**：现代单页应用产物包含大量 iOS 9 / iOS 12 不支持的特性：

| 特性 | 用途 | iOS 9 | iOS 12 |
|---|---|---|---|
| `<script type="module">` | 入口加载 | ❌ | ❌ |
| `BigInt` 字面量（`...n`） | 加密运算 | ❌ 语法错误 | ❌ |
| 可选链 `?.` / 空值合并 `??` | 现代语法 | ❌ 需 iOS 13+ | ❌ 需 iOS 13+ |
| 主 bundle 约 1MB + CSS 数百 KB | 整个 UI | 无法承载 | 无法承载 |

**结论**：这是语法层面的不可解析，不是配置问题。结合第一节两条约束，此路在两台设备上均不可行，排除。

---

## 三、第二层：现成老设备前端不完全适配

**目标**：查找已为老 iOS 设备编写的开源前端。

**调研**：LegacyChat（gininaba/legacychat，针对 iPad Mini 1 / iOS 9.3.6，ES5 + XHR 模拟流式）、vanilla-chatgpt（casualwriter，单文件 vanilla）、RetroChat（以 iPhone 5s / iOS 12 为基准）、mzau/broke-nchat（要求 ES6+，不适用 iOS 9）。

**分析**：这些项目可运行，但有两个不适配点：

1. **接口形态**：统一面向「浏览器 ↔ OpenAI 兼容 API」通用场景，接入自建 Agent（OpenClaw / Hermes）需额外改造；
2. **渲染位置**：均为浏览器本地渲染，在 A5X 这类老硬件上没有减轻前端负担。

**结论**：能跑，但既不直接对接自建 Agent，也没有服务端渲染的优势。作思路参考，不作最终方案。

---

## 四、第三层：自建服务端渲染页面

**设计目标**：前两层暴露出两个可优化点——接口直接对接自建 Agent、渲染放到服务端。据此确定两条设计原则：

1. **服务端用 Python 标准库直接生成 HTML**，零依赖、零构建；
2. **前端只用 ES3 语法**——`var` / `function` / 字符串拼接 / `-webkit-` 前缀，不使用 `const`、箭头函数、模板字符串、`fetch`、`Promise`。

页面结构：左侧会话列表，右侧对话区，底部固定输入框；凭据（token）保留在服务端，前端不接触。

**架构**

```
[老 iPad / 任何老浏览器]
        │  HTTP (轻量 HTML)
        ▼
[ Python stdlib 服务端 ]  ← 服务端渲染，ES3 前端
        │  POST /v1/chat/completions（token 后端持有）
        ▼
[ AI Agent 后端 ]（OpenClaw / Hermes / Ollama / 任意 OpenAI 兼容）
```

**能力清单**

- 服务端直接生成 HTML，前端零框架
- 纯 ES3 + `-webkit-` 前缀，老 Safari 直接跑
- 左右分栏：左侧会话列表，右侧对话 + 底部固定输入框
- 后端仅用 Python 标准库（`http.server`），零依赖
- Token 留在后端，前端不接触凭据；可选 Basic Auth
- 兼容任意 OpenAI 风格 `/v1/chat/completions` 后端（自建 Agent、本地 Ollama、OpenClaw、Hermes 等）

**验证**：iPad Air（iOS 12.5.8）打开页面可正常加载，中文输入流畅，功能满足终端用途；iPad 3 上页面同样可以加载。

---

## 五、第四层：iPad 3 中文输入卡死

**现象演进**

| 阶段 | 现象 |
|---|---|
| 初测 | 中文输入第一轮话未打完，浏览器直接崩溃 |
| 优化刷新/动画后 | 英文可输入，中文约 30 字后卡死 |
| 替换为极简页（输入框零监听） | 仍卡 |
| 改用 contenteditable | 仍卡 |
| 替换为 360 浏览器 | 仍卡 |
| **改用屏幕键盘** | **不卡** ✅ |
| **蓝牙键盘 + 纯英文 / 字母（200+ 键）** | **不卡** ✅ |
| **蓝牙键盘 + 中文拼音组词** | **几个字即卡死** ❌ |

**逐项优化（均为放大器，非根因）**

1. **`meta http-equiv="refresh"` 每 5 秒整页重载** —— 与打字重叠时阻塞主线程。改为输入框有内容或有焦点时绝不刷新。
2. **无限 CSS 旋转动画** —— 老 Safari 走软件渲染，持续占用 CPU。改为静态图标。
3. **每次按键写 localStorage / 全文档扫描 meta** —— 改为仅在失焦时保存，移除 keydown 扫描。
4. **输入框事件监听** —— textarea 上移除所有 keydown / keyup / input 监听。

以上处理把现象从"一打字即崩"改善到"英文不卡、中文约 30 字崩溃"，属缓解而非修复。

**根因定位**

关键在于：**同一台 iPad 3 上，系统自带「备忘录」App 输入中文不卡**。这一现象排除了两个假设——硬件性能不足（A5X 处理中文无压力）、输入法本身有问题（备忘录使用同一输入法）。差异只在渲染引擎：

| | 备忘录 App | 浏览器 |
|---|---|---|
| 渲染引擎 | 原生 UIKit（UITextView / Core Text） | **WebKit** |
| 输入回填路径 | 系统 IME → 原生文本框 | IME → **WebKit composition 事件 → DOM 重排** |
| iOS 9 状态 | 打磨成熟 | **老 WebKit 存在历史缺陷** |

精确的卡死条件是一个组合：

> **物理键盘（蓝牙）+ 中文输入法组词**
>
> 蓝牙键盘把每一次按键作为真实 DOM 键盘事件推给 WebKit；中文输入法在其上运行 composition 组词；WebKit 同时执行 reflow 重排。三个过程叠加，A5X + iOS 9 的 WebKit 几个字内即主线程阻塞。
>
> - 屏幕键盘：输入法直接输出最终文本，不产生物理键盘事件流 → 不卡
> - 纯英文 / 字母：不触发中文 composition → 不卡
> - 蓝牙键盘 + 中文：三过程叠加 → 必卡

**结论：无解**。这是 iOS 9 WebKit 的固有 bug，苹果已在后续 iOS 版本修复；iPad 3 系统封顶 9.3.5，永久无法获得该修复。页面、bridge、浏览器、输入法全部更换均无效，问题位于 WebKit 内部。

---

## 六、快速开始

```bash
git clone https://github.com/tctxc/old-ipad-agent-terminal.git
cd old-ipad-agent-terminal

# 设置后端（示例）
export AGENT_URL="http://127.0.0.1:18789"   # OpenAI 兼容端点
export AGENT_TOKEN="***"                    # 后端 token（可空）
export AGENT_MODEL="openclaw"
export LISTEN_PORT="8788"
export AUTH_USER="user"                     # 可选 Basic Auth
export AUTH_PASS="pass"

python3 server.py
```

浏览器（任意老 Safari）打开 `http://<你的主机IP>:8788` 即可。

---

## 七、最终结论

### iPad 3（iOS 9.3.5）：中文输入无解

| 输入方式 | 结果 |
|---|---|
| 蓝牙键盘 + 英文 / 字母 | ✅ 流畅（实测 200+ 键） |
| 蓝牙键盘 + 中文组词 | ❌ 几个字卡死（iOS 9 WebKit bug，无解） |
| 屏幕键盘 + 中文 | ✅ 不卡 |
| 语音听写中文 | ✅ 可用（绕开物理键盘事件链） |

定位调整为：不适合作为 Agent 文字终端，改作媒体播放器。

### iPad Air（iOS 12.5.8）：可用

中文输入流畅，作为主力 Agent 终端。

### 推荐配置

```
iPad Air (iOS 12.5.8)
   └─ Safari 打开自建页面
        └─ Basic Auth 登录（见部署配置）
             └─ 左栏会话列表 / 右栏对话 + 底部输入
```

---

## 八、适用场景

- 老 iPad / 老 iPhone / 老 Android / 任何"现代前端跑不动"的浏览器
- 想要一个够用、够稳、零依赖的 AI Agent 聊天入口
- 自建 Agent（OpenClaw / Hermes / Ollama 等）的轻量 Web 壳

---

## 九、可复用结论

1. **老 iOS 设备访问现代 Web UI：先确认 WebKit 版本，不取决于浏览器壳**
   - iOS 全平台浏览器内核为系统 WebKit 套壳，更换浏览器不改变内核；
   - iOS 9 无 ES Module、无 BigInt、无 `?.` / `??`，iOS 12 亦不支持 ES Module → 现代 SPA 一律无法加载。

2. **判断"卡在页面还是卡在引擎"的方法：用原生 App 对照**
   - 备忘录可输入、浏览器不可输入 → 问题在 WebKit，与硬件、输入法无关。

3. **老 WebKit 的 CPU 热点**（可逐项降低负载）：
   - `meta refresh` 整页重载
   - 无限 CSS animation（软件渲染）
   - 每次按键的全文档 DOM 扫描 / localStorage 同步写
   - 物理键盘 + IME composition 组合（**无法通过优化消除，只能更换输入方式**）

4. **老 Safari 兼容写法**：ES3（`var` / `function` / 字符串拼接）、`-webkit-` 前缀、DOM0 事件、不使用 `fetch` / `Promise`。
5. **服务端渲染优于客户端渲染**：老设备上 Python 直出 HTML 的页面负载远低于 SPA。

---

## Roadmap

- [x] 服务端渲染极简聊天页（iOS 12 可用）
- [x] 两种后端对接方式：bridge 转发 / 服务端渲染
- [ ] 同思路扩展到 Hermes Agent 轻 Web
- [ ] 会话列表 / 历史切换
- [ ] 可选流式输出（XHR readyState 模拟，兼容老 Safari）

---

## 致谢

思路参考 LegacyChat、vanilla-chatgpt、RetroChat 等老设备前端项目。

---

## License

MIT

---

*基于实测：iPad Air (iOS 12.5.8) / iPad 3 (iOS 9.3.5)，含备忘录对照、200+ 键英文测试、屏幕键盘对照、浏览器对照。*
