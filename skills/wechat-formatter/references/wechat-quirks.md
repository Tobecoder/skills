# 微信公众号编辑器兼容踩坑手册

修改模板、扩展区块组件或排查粘贴异常时查阅此文件。

## 1. 严禁内联 `font-family`（最高频致命坑）
- **现象**：粘贴进微信公众平台编辑器后，`<section style="... font-family: ..." pingfang="" sc",="" ...>` 直接变成可见源码文字。
- **根因**：哪怕 HTML 里没写引号（如 `PingFang SC, Microsoft YaHei`），Chromium CSSOM 序列化 `style.cssText` 时也会自动给带空格的字体名补双引号（`&quot;PingFang SC&quot;`），微信编辑器反转义后直接截断 `style="..."` 属性。
- **解法**：
  - 复制区内的 `<section>` / `<p>` / `<span>` / `<strong>` **完全不写 `font-family`**，交给公众号原生字体栈渲染。
  - 本地预览容器 `#wechat-article` 仅用无空格通用字体 `font-family: -apple-system, BlinkMacSystemFont, sans-serif;`。

## 2. 复制机制顺序（针对本地 `file://` 打开）
- 本地 `file://` 打开时，`navigator.clipboard.write([new ClipboardItem(...)])` 默认会被 Chrome/Edge 以 `NotAllowedError: Write permission denied` 拒绝；若先 `await` 再降级，会丢失同步用户点击手势。
- **正确顺序**：
  1. 优先在 `click` 事件内**同步**使用 `document.addEventListener('copy', handleCopy)` + `e.clipboardData.setData('text/html', html)` + `document.execCommand('copy')`。
  2. 失败时再降级 `ClipboardItem`（HTTPS 环境）与纯原生选区 `execCommand('copy')`。

## 3. 顶层扁平结构与广告位兼容
- **不要用单个外层 `<section>` 包住全文**：微信编辑器在嵌套 `<section>` 内插入官方「文中广告」常受限，且删除占位易留空框。
- 所有正文段落与广告位占位均作为**独立顶层 `<p>`** 输出；广告位不加边框和底色，仅用浅灰居中纯文本，后台选中一行点击顶部「广告」直接替换，零样式残留。

## 4. 微信流量主「文中广告」硬性规则
- **数量**：手动插入最多 **2 个** 文中广告（另可在发布页开启 1 个底部广告，无需正文占位）。
- **间距**：每个文中广告的**前、中、后每一段有效纯字均须 ≥ 300 字**（不含标点、空格，建议安全线 ≥ 320 纯字）。
- **选位**：避开标题正下方和连续列表卡片中间，优先放在故事反转悬念处、章节切换处（`heading` 之前）或痛点转干货处。

## 5. 样式与深色模式安全边界
- 仅使用内联 `style="..."`；不使用 CSS 变量、`position: absolute`、`display: flex/grid`、`url(...)` 或 `<svg>`。
- 正文文字用 `#333333`（不用纯黑 `#000000`），卡片底色用低饱和浅暖/浅灰/浅绿，适配微信深色模式自动反色。
