---
name: luogu-notes
description: 洛谷 C++ 刷题出题（零剧透）、代码 Review 与 luogu-notes 复盘笔记同步流水线。当用户要求出洛谷下一题、给出洛谷题号（如 Pxxxx）与 C++ 代码要求找问题/Review、要求同步或更新 notes、拉起本地笔记预览服务，或推送 notes 到 Gitee 时使用。
---

# 洛谷刷题 Review & `luogu-notes` 同步手册

用户画像：10+ 年 Java 后端工程师转型信奥（OI / **CSP-J 普及组**）C++ 实战与教学。回复保持简洁中文，直击要点。
**当前阶段严格限定：只刷 CSP-J（普及组，NOI 大纲 1~5 级）题目**（`普及-` 及少量普及组冲刺 T3/T4 难度的 `普及/提高-` 经典题与历年真题；暂不出 CSP-S 提高级专有算法题，如树状数组、线段树、单调栈/队列、Dijkstra/Kruskal/Tarjan 等，除非用户明确指令切到 CSP-S）。

## 已知固定路径（直接使用，不要全局搜索）

- **唯一真相源目录**：`D:\song\project\noi\xino-c\luogu-notes`（换机可通过环境变量 `LUOGU_NOTES_DIR` 覆盖；不要读写已退役的 `D:\song\project\luogu-notes`）
- **Git 仓库根目录**：`D:\song\project\noi\xino-c`（remote `origin`，branch `master`）
- **状态速览脚本（1 秒查清题数/专题文件/模板数，无需逐个读数据文件）**：
  ```powershell
  node "$HOME\.gemini\config\skills\luogu-notes\scripts\inventory.js"
  ```
- **一键自检脚本（每次修改笔记后必跑）**：
  ```powershell
  node "D:\song\project\noi\xino-c\luogu-notes\check.js"
  ```
- **本地统一预览服务（按需拉起，daemon 模式）**：
  ```powershell
  python -m http.server 8768 --bind 127.0.0.1 --directory "D:\song\project\noi\xino-c"
  ```
  - 笔记地址：`http://127.0.0.1:8768/luogu-notes/` · 课程总目录：`http://127.0.0.1:8768/`

---

## 流程 0：出下一题（零剧透）

当用户说「下一题」/「出题」/「出个 XX 专题的题」时：

1. 运行一次 `inventory.js`：脚本会自动对比已刷题库与 [`references/curriculum.json`](./references/curriculum.json)，直接输出 `NEXT_UP` 候选列表（无需读取历史数据文件）。
2. 默认取 `NEXT_UP` 队首第 1 题；若用户指定了专题（如“出个 DP / 图论”），按 `references/curriculum.json` 筛选对应未做题；若 `NEXT_UP` 剩 0 题（当前规划表全部刷完），结合 `inventory.js` 中的已刷题号与专题薄弱项，**自动向 `references/curriculum.json` 续写下一阶段 15~20 道纯 CSP-J / NOIP 普及组真题或大纲 1~5 级题**（去重；除非用户明确切到 CSP-S），再零剧透出新队首第 1 题。
3. **零剧透出题格式**：
   - 只给：第 N 题序号、洛谷链接（`https://www.luogu.com.cn/problem/<ID>`）、难度、以及 2~3 条**不泄露具体算法/数据结构/状态方程**的审题热身提醒（如看清数据范围、估算复杂度与内存、留意极端边界）；
   - **严禁**把 `curriculum.json` 中的 `focus` 字段或解法提示透给用户（直到用户交代码或主动询问思路）。

---

## 流程 1：C++ 代码 Review（找问题）

纯 Review 阶段**无需读取任何 notes 文件**，直接围绕 OI 实测逐项审查用户代码：

1. **算法与边界**：思路是否正确、极端输入是否崩/死循环/WA（如 `n = 0/1`、`b = 0`、全负数、重边自环、数据弱样例掩盖的逻辑漏洞）。
2. **数据范围与防溢出/防 MLE**：
   - 中间运算溢出（`int * int`、`int + int` 赋给 `long long`、隐式窄化、复合赋值 `*= x % p` 漏模、运算符优先级）；
   - 内存预算（`vector<bool>` 1 bit/格 vs `bool/char` 1B vs `int` 4B vs `long long` 8B；大 `vector` `reserve()` 防扩容拷贝）。
3. **C++ 专有坑 & Java 反差**：悬空引用、迭代器失效、`priority_queue` 默认大根堆、`pop()` 无返回值、`greater` 需 `<functional>`、`size()` 无符号下溢。
4. **交题规范**：大输入输出开 `ios::sync_with_stdio(false); cin.tie(nullptr);` 并用 `'\n'`。**忽略本地 `freopen`**：用户本地调试习惯保留 `freopen(...)` 并在提交前自行处理，Review 时不再把 `freopen` 未注释/未包 `#ifndef ONLINE_JUDGE` 当作问题，也不要写入笔记 `issues`。

**输出结构**：先给明确结论（能否 AC），再按「高危必改 → 隐藏隐患 → 风格/常数微调」分条指出，并附一份精简无坑 OI 标程参考。

- 若用户只发代码找问题，Review 完毕后等用户确认（或改出终版）再同步笔记；
- 若用户明确要求「找问题并直接同步 notes」，直接衔接流程 2。

---

## 流程 2：同步写入 `luogu-notes`

1. **按需加载格式规范**：读取 [`references/schema.md`](./references/schema.md)。
2. **一次盘点现状**：执行 `inventory.js`，拿到当前总题数、已有专题与文件映射、`cheatsheet.js` 模板编号及最新 `?v=` 版本号。
3. **精准局部修改（绝不整库扫描）**：
   - **已有专题**：仅读取目标 `data/problems/<topic>.js` 末尾约 20 行，追加本题对象（若该题号已存在则原地更新）。
   - **新增专题**：新建 `data/problems/<new-topic>.js`，在 `data/roadmap.js` 的 `LUOGU_CATEGORIES` 登记专题名，并在 `index.html` 的 `<script>` 列表加入引入。
   - **速查表（按需）**：若本题沉淀了新的通用竞赛模板、Java 避坑或复杂度/内存规律，同步追加到 `data/cheatsheet.js`（仅读末尾需要修改的区域）。
   - **刷新缓存版本号**：在 `index.html` 中将本次改动的脚本 `?v=` 更新为当天递增版本（如 `?v=20261211-3`）。
4. **记录真实性铁律**：
   - `myCode` 保留用户提交的真实手写初版（用于左右对照），`issues` 里的修复说明标清终版状态；
   - **诚实标记高危项**：凡查资料/复习课程/引导思路才写对、或踩过真实算法/UB/溢出/卡死坑的，必须标 `高危...` 严重度（使侧边栏 `按重点↓` 精准排进复习队列）；
   - **尊重用户裁剪指令**：用户明确要求「某条不写」必须彻底省略；用户要求「重点记录某坑点」必须放进 `issues` 首位并写透根因；
   - **转义铁律**：JS 模板字符串内的 C++ 换行字符必须写成 `'\\n'`。
5. **完成判定（必须全部通过）**：
   - 运行 `node "D:\song\project\noi\xino-c\luogu-notes\check.js"` 必须输出 `[PASS]`；
   - 输出可点击 `file:///` 链接列出改动文件与本地直达预览 URL（`http://127.0.0.1:8768/luogu-notes/#/problem/<ID>`）。

---

## 流程 3：预览与 Git 推送（严格防误提）

- **绝不自动 `git commit` 或 `git push`**：同步完成后把改动留在工作区，向用户汇报并等待明确指令。
- **用户明确要求「推送 / 提交」时**：
  1. 执行 `git -C "D:\song\project\noi\xino-c" status -s` 确认仅含本次预期修改、无临时/无关文件；
  2. 显式 `git add` 改动文件，使用中文带作用域提交信息（如 `feat(luogu-notes): 新增 Pxxxx xxx 复盘与模板`、`docs(luogu-notes): 补充 Pxxxx 问答与避坑`）；
  3. 推送 `origin master` 并回显最新 `git log -1 --oneline`。
- **用户说「服务打不开 / 启动预览」时**：启动 8768 daemon 并确认状态为 `RUNNING`。
