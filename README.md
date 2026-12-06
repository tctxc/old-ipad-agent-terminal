# Old iPad as AI Agent Terminal · 老 iPad 变身 AI Agent 终端

> 用一台 **iPad Air (iOS 12.5.8)** 做 AI Agent 的轻量 Web 终端 —— 输入丝滑，体验比现成的开源项目还顺手。
> 顺手挖出一个 **iOS 9 WebKit 的坑**：iPad 3 用蓝牙键盘打中文必卡死，**无解**。

[![Platform](https://img.shields.io/badge/platform-iOS%2012.5.8-blue)]()
[![Frontend](https://img.shields.io/badge/frontend-ES3%20%2B%20server--rendered-green)]()
[![Backend](https://img.shields.io/badge/backend-Python%20stdlib-yellow)]()

![iPad Air 运行效果](docs/screenshot-landscape.png)

<details>
<summary>竖屏效果</summary>

![竖屏](docs/screenshot-portrait.png)

</details>

---

## 为什么做这个

手里有闲置老 iPad，想拿来当"随时跟 AI Agent 聊两句"的终端：

| 设备 | 系统 | 结局 |
|---|---|---|
| **iPad Air**（2013） | iOS 12.5.8 | ✅ 可用，主力终端 |
| **iPad 3**（2012） | iOS 9.3.5 | ❌ 蓝牙键盘打中文卡死，改作媒体播放器 |

现代 AI Agent 的 Web 控制台（React/Vue SPA，动辄 1MB JS）在老 iPad 上**根本打不开**。GitHub 上虽有 LegacyChat、vanilla-chatgpt、RetroChat 等老设备前端，但要么改造量大、要么不够顺手。于是自写了一个**服务端渲染的极简页面** —— 结果用起来比它们都舒服。

---

## 亮点

- 🚀 **服务端直接吐 HTML**，前端零框架、极轻
- 📜 **纯 ES3 + `-webkit-` 前缀**，老 Safari 直接跑（无 const / 箭头函数 / 模板串 / fetch / Promise）
- 📱 **左右分栏**：左侧会话列表，右侧对话 + 底部固定输入框
- 🔌 后端仅用 **Python 标准库**（`http.server`），零依赖
- 🔑 **Token 留在后端**，前端不接触凭据；可选 Basic Auth
- 💬 兼容任意 **OpenAI 风格 `/v1/chat/completions`** 后端（自建 Agent、本地 Ollama、OpenClaw、Hermes 等）

---

## 架构

```
[老 iPad / 任何老浏览器]
        │  HTTP (轻量 HTML)
        ▼
[ Python stdlib 服务端 ]  ← 服务端渲染，ES3 前端
        │  POST /v1/chat/completions（token 后端持有）
        ▼
[ AI Agent 后端 ]（OpenClaw / Hermes / Ollama / 任意 OpenAI 兼容）
```

---

## 快速开始

```bash
git clone https://github.com/tctxc/old-ipad-agent-terminal.git
cd old-ipad-agent-terminal

# 设置后端（示例）
export AGENT_URL="http://127.0.0.1:18789"   # OpenAI 兼容端点
export AGENT_TOKEN="***"       # 后端 token（可空）
export AGENT_MODEL="openclaw"
export LISTEN_PORT="8788"
export AUTH_USER="user"                      # 可选 Basic Auth
export AUTH_PASS="pass"

python3 server.py
```

浏览器（任意老 Safari）打开 `http://<你的主机IP>:8788` 即可。

---

## 五个坑（以及怎么绕）

### 坑 1：现代 Web UI 在老 iPad 上一片白屏
2026 年的 SPA 用了 ES Module、`BigInt`、可选链 `?.`、空值合并 `??` —— 全是 iOS 13+ 特性，iOS 9 完全不认。
**换任何浏览器都没用**：iOS 上 360/QQ/UC 都是系统 WebKit 套壳，换壳不换芯。

### 坑 2：系统版本天花板
iPad 3 永久封顶 iOS 9.3.5，拿不到后续修复。所有现代前端方案直接判死。

### 坑 3：自动刷新 + 输入撞车
页面用 `meta refresh` 定时整页重载，打字时正好触发 → 主线程锁死。
→ 改成仅在**输入框为空且无焦点**时才刷新。

### 坑 4：无限 CSS 动画吃满 CPU
老 Safari 对无限 `transform` 动画用**软件渲染**，一个转圈齿轮就能卡死。
→ 动画改成静态图标。

### 坑 5（最坑，无解）：iOS 9 + 蓝牙键盘 + 中文 = 卡死
这是整件事的核心，详见下文。

---

## ⚠️ 那个 iOS 9 的坑（重点）

**现象**：iPad 3 上，蓝牙键盘打中文几个字 → 浏览器崩溃。

**排查对照**（同一页面、同一设备）：

| 输入方式 | 结果 |
|---|---|
| 蓝牙键盘 + 纯英文（200+ 键） | ✅ 不卡 |
| 屏幕键盘 + 中文 | ✅ 不卡 |
| 蓝牙键盘 + 中文拼音组词 | ❌ 几个字必卡 |
| **自带「备忘录」App + 中文** | ✅ 随便打 |

**根因**：卡的不是"打字"，也不是"输入法"，而是这条组合：

> **物理键盘（蓝牙）+ 中文输入法组词**
>
> 物理键盘把每次按键当真实 DOM 键盘事件推给 WebKit；中文输入法要在这上面跑 composition 组词；WebKit 还要不停重排（reflow）。**三重叠加，iOS 9 的老 WebKit 几个字就把主线程堵死了。**

备忘录不卡，因为它是**原生 UIKit**，不走 WebKit —— 证明锅在 WebKit，不在硬件，不在输入法。

**这是 iOS 9 WebKit 的固有 bug**，苹果在后续版本修复了，iPad 3 拿不到 → **无解**。页面怎么写都救不了。

**能用的绕法**：蓝牙键盘打英文/拼音短指令；中文切**屏幕键盘**或**语音听写**。

---

## 为什么不用 LegacyChat 等现成项目

它们很有参考价值，但：

- 多为「浏览器 ↔ OpenAI 直连」的通用客户端，改造接入自建 Agent 工作量不小
- 多数仍是浏览器本地渲染，不带服务端渲染的"减负"
- **都绕不开"输入框"**，而 iOS 9 的坑恰好在输入法和 WebKit 的交互里

本项目走**服务端渲染 + 极简 ES3**，在 iPad Air 上实测输入丝滑 —— 个人体感比上述项目更顺手。

---

## 适用场景

- 老 iPad / 老 iPhone / 老 Android / 任何"现代前端跑不动"的浏览器
- 想要一个**够用、够稳、零依赖**的 AI Agent 聊天入口
- 自建 Agent（OpenClaw / Hermes / Ollama 等）的轻量 Web 壳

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

*基于真实设备实测：iPad Air (iOS 12.5.8) / iPad 3 (iOS 9.3.5)，含备忘录对照、200+ 键英文测试、屏幕键盘对照、浏览器对照。*
