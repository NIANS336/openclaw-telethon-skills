# OpenClaw Telethon Skills

> **重要 / Important**  
> **仅用于你有权访问、导出、转发的 Telegram 内容。请遵守 Telegram 平台规则、频道/群组规则以及你所在地法律。**  
> **Use only for Telegram content you are authorized to access, export, and forward. Follow Telegram rules, channel/group rules, and local laws.**

一组基于 **Telethon** 的 OpenClaw 技能，专门用于**复用已经登录的小号/备用 Telegram 账号**，避免反复登录。  
A small set of **Telethon-powered OpenClaw skills** for **reusing an already-authorized Telegram alt account** without logging in again and again.

## 包含什么 / What’s Included

### 1) `telethon-account`
用于检查一个已登录 Telegram 账号的状态，并读取该账号可访问的内容。  
Use this skill to inspect an already-authorized Telegram account and read content accessible to that account.

支持：
- 检查账号是否在线 / authorized
- 列出私聊、群组、频道
- 导出最近消息
- 读取指定频道/群组/用户的近几条内容

Supports:
- Checking whether the account is online / authorized
- Listing dialogs, groups, and channels
- Exporting recent messages
- Reading recent posts from a target channel, group, or user

### 2) `telethon-manual-send`
用于通过已登录的小号**手动发送一次消息**。  
Use this skill to send **one manual one-off message** from an already-authorized Telegram alt account.

适合：
- “用我的小号把这段话发给某个人”
- “用备用号发到这个频道/用户”

Good for:
- “Use my alt account to send this exact message to someone”
- “Send this exact text to a target via the alternate account”

## 适用场景 / Use Cases

- 用小号查看某个频道最新内容  
  Read the latest posts from a Telegram channel using an alt account.
- 把频道内容导出成文字后转发给自己  
  Export channel posts as text and forward them to yourself.
- 读取某个群/频道的最近几条消息做整理  
  Read recent messages from a group/channel for summarization or extraction.
- 在**明确指定目标和文案**的前提下，用小号发送一次消息  
  Send one message with an explicitly provided recipient and exact text.

## 仓库结构 / Repository Layout

```text
telethon-account/
  SKILL.md
telethon-manual-send/
  SKILL.md
telethon-common/
  scripts/
    telethon_ctl.py
    telethon_daemon.py
  secrets/
    config.json.example
```

## 工作方式 / How It Works

这套技能使用一个共享的 Telethon runtime：  
These skills share a small Telethon runtime:

- `telethon_daemon.py`：常驻进程，维护 Telethon client 连接  
  Daemon process that keeps a Telethon client alive
- `telethon_ctl.py`：控制入口，负责 start / ping / dialogs / messages / send  
  Control CLI for start / ping / dialogs / messages / send

这样做的好处：  
Why this design is useful:

- 不用每次都重新登录  
  No repeated login flow
- 一个 session 可以复用  
  Reuse one existing session
- 比临时脚本更稳定  
  More stable than ad-hoc scripts
- 更适合封装成 OpenClaw skill  
  Better suited for OpenClaw skill packaging

## 安装 / Setup

### 1. 准备 Python 环境 / Prepare Python

建议 Python 3.10+。  
Python 3.10+ is recommended.

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install telethon
```

### 2. 填写配置 / Fill in config

把示例文件复制成真实配置：  
Copy the example config into a real config file:

```bash
cp telethon-common/secrets/config.json.example telethon-common/secrets/config.json
```

然后填写：  
Then fill in:

- `api_id`
- `api_hash`
- `session_name` 或 `session_str`

你可以使用：  
You can use either:

- 本地 `.session` 文件  
  A local `.session` file
- 或者 Telethon `StringSession`  
  Or a Telethon `StringSession`

> 本仓库**不包含**任何真实 session、API 密钥、日志或运行时状态文件。  
> This repo **does not include** any real session, API credentials, logs, or runtime state.

## 基本用法 / Basic Usage

### 启动 / Start

```bash
.venv/bin/python telethon-common/scripts/telethon_ctl.py start
```

### 检查登录状态 / Ping

```bash
.venv/bin/python telethon-common/scripts/telethon_ctl.py ping
```

### 列出群组和频道 / List groups and channels

```bash
.venv/bin/python telethon-common/scripts/telethon_ctl.py groups 100
```

### 读取最近消息 / Read recent messages

```bash
.venv/bin/python telethon-common/scripts/telethon_ctl.py messages https://t.me/example_channel 3
```

### 手动发送一条消息 / Send one message manually

```bash
.venv/bin/python telethon-common/scripts/telethon_ctl.py send @username "hello from my alt account"
```

## OpenClaw 里的用途 / How These Skills Are Used in OpenClaw

### `telethon-account`
当用户说这些意思时适合触发：  
Good triggers include requests like:

- “用我的小号看看这个 Telegram 频道最近发了什么”  
- “检查一下小号现在在线没”  
- “导出这个群最近 10 条消息”  
- “看看这个账号加入了哪些频道”  

### `telethon-manual-send`
当用户明确给出**目标 + 完整文案**时适合触发：  
Good triggers include requests where the user provides **target + exact message**:

- “用我的小号把这句话发给 @someone”  
- “用备用号发给这个人：xxx”  
- “把这段固定文字发送到这个 Telegram 用户/频道”  

## 设计原则 / Design Principles

- 复用现有登录态，不强迫重复登录  
  Reuse existing login state instead of forcing repeated login
- 默认走共享 daemon，减少上下文和脚本重复  
  Prefer a shared daemon to reduce repeated setup
- 读取和发送分开，降低误操作概率  
  Separate read and send flows to reduce mistakes
- `manual-send` 明确限制为**一次性、手动、精确文案**  
  `manual-send` is intentionally limited to **manual, one-off, exact-text sending**

## 安全提示 / Safety Notes

- 不要把真实 `config.json`、`.session`、`session_str` 提交到 GitHub  
  Never commit real `config.json`, `.session`, or `session_str` to GitHub
- 不要把这个工具用于垃圾消息、批量营销、自动拉人、自动加群  
  Do not use this for spam, mass outreach, auto-invites, or auto-joining
- 如果会话失效，重新授权应在你自己的受控环境下进行  
  If the session expires, re-authorize only in your own controlled environment

## 说明 / Notes

这个仓库更像是一个**OpenClaw skill bundle + minimal Telethon runtime**，方便你把“读取 Telegram 内容”和“用小号手动发送一次消息”这两件事稳定复用。  
This repository is best viewed as an **OpenClaw skill bundle + minimal Telethon runtime** for reliably reusing two Telegram workflows: reading content and sending one manual message from an alt account.

## X / Twitter

https://x.com/jomagonmar
