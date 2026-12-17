# `luogu-notes` 数据结构与编写规范

仅在执行「同步写入 `luogu-notes`」时读取本文件。项目保持纯静态零构建 `<script>` 模式（支持直接双击 `file://` 离线打开与 Gitee Pages 部署），严禁改为 ES Module 或引入打包器。

## 1. 专题文件模板 (`data/problems/<topic>.js`)

每个专题文件头部固定为：

```js
// 专题：<专题中文名>
window.LUOGU_PROBLEMS = window.LUOGU_PROBLEMS || [];
window.LUOGU_PROBLEMS.push(
  {
    id: "P1234",
    title: "洛谷原题完整标题（不含题号）",
    url: "https://www.luogu.com.cn/problem/P1234",
    list: "专题名（去掉前缀 #数字 后必须精确存在于 data/roadmap.js 的 LUOGU_CATEGORIES 中）",
    difficulty: "普及-", // 入门 / 普及- / 普及/提高- / 普及+/提高
    diffColor: "orange", // 现有 CSS 已定义 red(入门) / orange(普及-)；首次出现黄/绿题（普及/提高-、普及+/提高）时顺手在 styles.css 补充对应 .badge-* 样式
    status: "AC",
    resultNote: "第 N 题 AC · 简短一句话定性（如实写明独立 AC / 查资料后手写 / 引导梳理 + 核心收获）",
    date: "YYYY-MM-DD",
    tags: ["标签1", "标签2", "最多6个精炼标签"],
    summary: "1~2 句高度浓缩的本题定位、核心思想与最主要避坑收获。",
    approach: {
      overview: "1 段总览：为什么暴力不行，核心模型/数据结构/状态转移是什么，复杂度多少。",
      steps: [
        { label: "步骤1短标题", text: "具体做法与关键细节。" },
        { label: "步骤2短标题", text: "具体做法与关键细节。" }
      ],
      corePoints: [
        "【短标题】最值得背诵的口诀、反例、边界或模板要点。"
      ]
    },
    myCode: `#include <iostream>
// 原样保留用户手写初版；注意反引号内 C++ 的 '\\n' 必须写成 '\\\\n'！`,
    stdCode: `#include <bits/stdc++.h>
using namespace std;

int main() {
#ifndef ONLINE_JUDGE
    freopen("P1234.in", "r", stdin);
#endif
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    // 精简无坑 OI 标准版；'\\n' 同样写成 '\\\\n'
    return 0;
}`,
    issues: [
      {
        title: "高危 XX：问题一句话精准概括",
        severity: "高危 WA", // 见下方严重度枚举
        detail: "具体报错/超时/溢出/卡壳根因（结合用户真实踩坑或反例说明）。",
        fix: "明确改法（若终版已修复则注明「终版已修复 AC」）。"
      }
    ],
    interactions: [
      {
        q: "本轮对话中用户真实提出的核心疑问（或关键排错点）",
        a: "通俗直观 + 严谨准确的完整解答，方便日后复习秒回想。"
      }
    ],
    teachingNotes: [
      "面向中小学生/初学者的课堂类比、黑板反例或分步讲解技巧（2~4 条）。"
    ]
  }
);
```

## 2. `issues[].severity` 严重度枚举与排序规则

`app.js` 侧边栏「按重点↓」会按 `severity` 是否包含 **`高危`** 两个字来统计高危数量并倒序置顶：

| 严重度标签 | 是否计入高危 | 适用场景 |
| :--- | :---: | :--- |
| `高危 WA` / `高危 RE` / `高危 TLE` / `高危 UB` | 是 | 真实会导致错答、越界崩溃、死循环、未定义行为的 Bug |
| `高危卡壳` | 是 | 思路卡住、依赖复习/提示/查资料才做出的核心模板（需要隔天盲打巩固） |
| `高危习惯` | 是 | 本题侥幸未炸、换大范围必炸的隐患（如 `int*int`、隐式窄化、`*` 与 `%` 优先级） |
| `进阶技巧` | 否 | 常数优化、代码精简、容器 `reserve()` 等提升项 |
| `细节/风格` | 否 | 头文件规范、命名与换行格式等（不要将本地 `freopen` 未注释/未隔离记为问题） |

## 3. `data/cheatsheet.js` 追加规范

- `templates` 数组：按现有最大序号递增（如 `16. xxx模板（...，Pxxxx）`），每项含 `{ title, note, code }`，其中 `code` 内的 C++ `'\n'` 同样必须双重转义为 `'\\n'`。
- `app.js` 会自动按 `templates.length` 动态计算后续参考表章节编号（Java 对照表、冲突变量黑名单、复杂度倒推表、NOIP 内存速算表），**无需修改 `app.js`**。

## 4. 必填校验清单（`check.js` 自动拦截）

`node "D:\song\project\noi\xino-c\luogu-notes\check.js"` 会自动校验：
1. `index.html` 与 `data/problems/*.js` 文件双向一致、无语法错误；
2. 无重复题号、所有必填字段非空；
3. `list` 去前缀后已登记在 `data/roadmap.js` 的 `LUOGU_CATEGORIES` 中；
4. `myCode`、`stdCode` 及 `cheatsheet.templates[].code` 不含未转义的 `'\n'`；
5. 首页、最新题目详情页与速查表页面均能无报错渲染。
