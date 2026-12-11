#!/usr/bin/env node
// 快速盘点 luogu-notes 当前现状与阶梯下一题（省 token：无需逐个读取专题数据文件）
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ROOT = process.env.LUOGU_NOTES_DIR || "D:\\song\\project\\noi\\xino-c\\luogu-notes";
if (!fs.existsSync(path.join(ROOT, "index.html"))) {
  console.error(`[ERROR] 未找到 luogu-notes 目录: ${ROOT}（换机后可通过环境变量 LUOGU_NOTES_DIR 指定路径）`);
  process.exit(1);
}
const html = fs.readFileSync(path.join(ROOT, "index.html"), "utf8");

const scripts = [...html.matchAll(/<script\s+src="([^"?]+)(?:\?v=([^"]+))?"/g)].map((m) => ({
  src: m[1],
  ver: m[2] || ""
}));

const versions = scripts.map((s) => s.ver).filter(Boolean).sort();
const latestVer = versions[versions.length - 1] || "none";

const ctx = { window: {} };
vm.runInNewContext(fs.readFileSync(path.join(ROOT, "data/roadmap.js"), "utf8"), ctx);
vm.runInNewContext(fs.readFileSync(path.join(ROOT, "data/cheatsheet.js"), "utf8"), ctx);

const categories = ctx.window.LUOGU_CATEGORIES || [];
const templates = (ctx.window.OI_CHEATSHEET && ctx.window.OI_CHEATSHEET.templates) || [];

const fileSummaries = [];
const solvedSet = new Set();
let totalProblems = 0;

for (const s of scripts) {
  if (!s.src.startsWith("data/problems/")) continue;
  const subCtx = { window: { LUOGU_PROBLEMS: [] } };
  vm.runInNewContext(fs.readFileSync(path.join(ROOT, s.src), "utf8"), subCtx);
  const items = subCtx.window.LUOGU_PROBLEMS || [];
  totalProblems += items.length;
  for (const p of items) solvedSet.add(String(p.id).toUpperCase());
  const cat = items[0] ? String(items[0].list || "").replace(/^#\d+\s*/, "").trim() : "(空)";
  const ids = items.map((p) => p.id).join(", ");
  fileSummaries.push(`  ${path.basename(s.src).padEnd(18)} | ${cat} (${items.length}): ${ids}`);
}

console.log(`ROOT: ${ROOT}`);
console.log(`TOTAL_PROBLEMS: ${totalProblems} | CATEGORIES: ${categories.length} | TEMPLATES: ${templates.length} | LATEST_VER: ${latestVer}`);
console.log(`LUOGU_CATEGORIES: ${categories.join(" | ")}`);
console.log("TOPIC_FILES:");
for (const line of fileSummaries) console.log(line);
if (templates.length > 0) {
  console.log(`LAST_TEMPLATE: ${templates[templates.length - 1].title}`);
}

const curPath = path.join(__dirname, "..", "references", "curriculum.json");
if (fs.existsSync(curPath)) {
  const queue = JSON.parse(fs.readFileSync(curPath, "utf8"));
  const remaining = queue.filter((item) => !solvedSet.has(String(item.id).toUpperCase()));
  console.log(`NEXT_UP (${remaining.length} left in curriculum):`);
  for (const item of remaining.slice(0, 3)) {
    console.log(`  ${item.id} ${item.title} [${item.diff}] (${item.stage} · ${item.focus})`);
  }
}
