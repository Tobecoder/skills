# AI Skills

个人自建与维护的 AI Agent Skills 仓库，按 `skills/<skill-name>/` 分目录存放，支持换机一键同步迁移（兼容 Antigravity 全局 `~/.gemini/config/skills/` 与标准 Agent Skills 目录结构）。

## 目录结构

```text
skills/
├── chinese-comic-story-cards/  # 长篇中文叙事/听书/播客文案提炼为 3:4 独立手绘故事卡片及配套章节文案
│   ├── SKILL.md
│   └── agents/
│       └── openai.yaml
├── chinese-story-text-cards/   # 已分段中文故事原文制作手绘图文卡片（支持分格对话漫画、声明水印与交付校验）
│   ├── SKILL.md
│   ├── agents/
│   │   └── openai.yaml
│   ├── assets/
│   ├── references/
│   │   └── prompt-patterns.md
│   └── scripts/
│       └── validate_delivery.py
├── luogu-notes/                # 洛谷 CSP-J 刷题出题（零剧透）、C++ Review 与 luogu-notes 复盘同步流水线
│   ├── SKILL.md
│   ├── references/
│   │   ├── curriculum.json
│   │   └── schema.md
│   └── scripts/
│       └── inventory.js
├── wechat-formatter/           # 微信公众号图文排版、流量主广告位自动测算与一键复制流水线
│   ├── SKILL.md
│   ├── references/
│   │   └── wechat-quirks.md
│   └── scripts/
│       └── render_wechat_html.py
├── wechat-hot-comment/         # 微信公众号热搜评论原创写作助手（筛热点、核事实、真人访谈、去 AI 味并交接排版）
│   ├── SKILL.md
│   └── references/
│       ├── author-voice.md
│       └── originality-checklist.md
└── wechat-viral-washer/        # 微信公众号多图情感爆文洗稿与高仿真配图流水线
    ├── SKILL.md
    ├── assets/xhs_emojis/
    └── scripts/
```

## 已收录 Skills

| Skill | 目录 | 说明 |
| :--- | :--- | :--- |
| `chinese-comic-story-cards` | [`skills/chinese-comic-story-cards/`](./skills/chinese-comic-story-cards/SKILL.md) | 将听书、播客或长篇叙事文案提炼为 3:4 手绘叙事封面与连续故事卡片，并输出配套图文顺序与章节文案 |
| `chinese-story-text-cards` | [`skills/chinese-story-text-cards/`](./skills/chinese-story-text-cards/SKILL.md) | 将已分段的中文故事原文制作成手绘图文卡片，支持分格对话漫画、声明水印、单卡修改与成品结构校验 |
| `luogu-notes` | [`skills/luogu-notes/`](./skills/luogu-notes/SKILL.md) | 洛谷 CSP-J 零剧透出题、C++ 代码 Review、`luogu-notes` 模块化同步、一键自检与 Gitee 推送流水线 |
| `wechat-formatter` | [`skills/wechat-formatter/`](./skills/wechat-formatter/SKILL.md) | 微信公众号图文排版与一键复制生成，支持 3 套配色、移动端短段与深色模式适配、自动按每段 ≥300 纯字放置流量主广告位及防源码乱码校验 |
| `wechat-hot-comment` | [`skills/wechat-hot-comment/`](./skills/wechat-hot-comment/SKILL.md) | 微信公众号热搜评论原创写作助手，支持高冲突热搜筛选、事实时间线核查、真人观点访谈、推荐流成稿、去 AI 味校准并交接 `wechat-formatter` 排版 |
| `wechat-viral-washer` | [`skills/wechat-viral-washer/`](./skills/wechat-viral-washer/SKILL.md) | 微信公众号多图情感/家庭伦理爆文全自动洗稿、黑底转纯净白底与高仿真微信/小红书评论配图流水线 |

## 换机一键迁移

### Windows (PowerShell)

```powershell
git clone https://github.com/Tobecoder/skills.git
$target = "$HOME\.gemini\config\skills"
New-Item -ItemType Directory -Force -Path $target | Out-Null
Copy-Item -Path ".\skills\skills\*" -Destination $target -Recurse -Force
```

> 若新机器上 `luogu-notes` 仓库目录不是默认的 `D:\song\project\noi\xino-c\luogu-notes`，设置环境变量 `LUOGU_NOTES_DIR` 指向实际路径即可。

### macOS / Linux

```bash
git clone https://github.com/Tobecoder/skills.git
mkdir -p ~/.gemini/config/skills
cp -R ./skills/skills/* ~/.gemini/config/skills/
```
