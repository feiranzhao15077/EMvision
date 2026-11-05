import fs from "node:fs/promises";
import path from "node:path";
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";
import { FileBlob, PresentationFile } from "@oai/artifact-tool";

const { SKILL_DIR, TMP_DIR, WORKSPACE_DIR, FINAL_PPTX, RUNTIME_PYTHON } = process.env;
if (!SKILL_DIR || !TMP_DIR || !WORKSPACE_DIR || !FINAL_PPTX || !RUNTIME_PYTHON) {
  throw new Error("Missing SKILL_DIR, TMP_DIR, WORKSPACE_DIR, FINAL_PPTX or RUNTIME_PYTHON");
}

const { finalizePresentation } = await import(pathToFileURL(
  path.join(SKILL_DIR, "container_tools/artifact_tool_utils.mjs"),
).href);

const TEMPLATE = "D:\\ppt模板\\_template_extract\\毕业答辩.pptx";
const W = 1280;
const H = 720;
const FONT = "微软雅黑";
const T = {
  blue: "#0078C8",
  orange: "#FBB000",
  deep: "#14345A",
  ink: "#1B2A3A",
  muted: "#68798D",
  pale: "#F5F8FC",
  line: "#CFDCE9",
  teal: "#159D9A",
  purple: "#7652B7",
  red: "#D64B55",
  white: "#FFFFFF",
};

const FIG = path.join(WORKSPACE_DIR, "docs", "figures", "undergrad_sample");
const fig = {
  f1: path.join(FIG, "图1_研究问题与C-G-P全因子协议.png"),
  f2: path.join(FIG, "图2_信道回波特征识别链.png"),
  f3: path.join(FIG, "图3_训练协议与负对照_中文修正版.png"),
  f4: path.join(FIG, "图4_n20八角点结果_中文修正版.png"),
  f5: path.join(FIG, "图5_六路径与条件交互_合并_中文修正版.png"),
  f6: path.join(FIG, "图6_v011异常审计_中文修正版.png"),
  f7: path.join(FIG, "图7_稳健性诊断_中文修正版.png"),
};

const cache = new Map();
async function bytes(p) {
  if (!cache.has(p)) cache.set(p, await fs.readFile(p));
  return cache.get(p);
}

function addText(slide, text, x, y, w, h, opts = {}) {
  const sh = slide.shapes.add({
    geometry: "textbox",
    position: { left: x, top: y, width: w, height: h },
    fill: "none",
    line: { fill: "none", width: 0 },
  });
  sh.text = text;
  sh.text.style = {
    typeface: opts.typeface ?? FONT,
    fontSize: opts.fontSize ?? 18,
    bold: opts.bold ?? false,
    color: opts.color ?? T.ink,
    alignment: opts.align ?? "left",
    verticalAlignment: opts.valign ?? "top",
    autoFit: opts.autoFit ?? "shrinkText",
    wrap: "square",
    lineSpacing: opts.lineSpacing ?? 1.08,
    insets: opts.insets ?? { top: 0, right: 0, bottom: 0, left: 0 },
  };
  return sh;
}

function addShape(slide, geometry, x, y, w, h, opts = {}) {
  return slide.shapes.add({
    geometry,
    position: { left: x, top: y, width: w, height: h },
    fill: opts.fill ?? "none",
    line: opts.line ?? { fill: "none", width: 0 },
    ...(opts.borderRadius ? { borderRadius: opts.borderRadius } : {}),
    ...(opts.shadow ? { shadow: opts.shadow } : {}),
  });
}

function addRule(slide, x, y, w, color = T.line, h = 2) {
  return addShape(slide, "rect", x, y, w, h, { fill: color, line: { fill: "none", width: 0 } });
}

async function addImage(slide, p, x, y, w, h, opts = {}) {
  return slide.images.add({
    blob: await bytes(p),
    contentType: "image/png",
    alt: opts.alt ?? path.basename(p),
    fit: opts.fit ?? "contain",
    position: { left: x, top: y, width: w, height: h },
  });
}

function replaceText(slide, predicate, value) {
  for (const sh of slide.shapes.items) {
    const text = String(sh.text ?? "");
    if (predicate(text, sh)) sh.text = value;
  }
}

function setRibbon(slide, section) {
  replaceText(slide, (t) => t.includes("PART"), `EMVision  ·  ${section}`);
  replaceText(slide, (t) => t.includes("OFFICE"), "");
}

function clearBody(slide) {
  // The template's blue ribbon ends at about y=125. Keep it visible and mask the placeholder body.
  addShape(slide, "rect", 0, 126, W, H - 126, { fill: T.white, line: { fill: "none", width: 0 } });
}

function bodyHeader(slide, title, subtitle) {
  addText(slide, title, 74, 150, 900, 42, { fontSize: 29, bold: true, color: T.deep, valign: "middle" });
  if (subtitle) addText(slide, subtitle, 76, 194, 1080, 24, { fontSize: 15, color: T.muted, valign: "middle" });
  addRule(slide, 76, 225, 1128, T.orange, 3);
}

function panel(slide, x, y, w, h, fill = T.white, line = T.line, radius = "rounded-xl") {
  return addShape(slide, "roundRect", x, y, w, h, {
    fill,
    line: { style: "solid", fill: line, width: 1 },
    borderRadius: radius,
  });
}

function metric(slide, x, y, w, h, value, label, color = T.blue) {
  panel(slide, x, y, w, h, T.white, T.line);
  addShape(slide, "rect", x, y, 7, h, { fill: color, line: { fill: "none", width: 0 } });
  addText(slide, value, x + 24, y + 15, w - 42, 34, { fontSize: 28, bold: true, color: T.deep, valign: "middle" });
  addText(slide, label, x + 24, y + 54, w - 42, Math.max(18, h - 60), { fontSize: 13, color: T.muted, lineSpacing: 1.02 });
}

function setNotes(slide, notes) {
  slide.speakerNotes.textFrame.setText(notes);
  slide.speakerNotes.setVisible(true);
}

const source = await PresentationFile.importPptx(await FileBlob.load(TEMPLATE));
const keepOriginal = [0, 1, 2, 9, 10, 12, 18, 21, 22, 23];
const keepIds = keepOriginal.map((i) => {
  const s = source.slides.getItem(i);
  return s.aid ?? `sl/${s.id}`;
});
for (let i = source.slides.count - 1; i >= 0; i -= 1) {
  const s = source.slides.getItem(i);
  const aid = s.aid ?? `sl/${s.id}`;
  if (!keepIds.includes(aid)) s.delete();
}
const slides = keepIds.map((id) => source.resolve(id));

// 1. Cover: retain the template background and edit its native text.
// Keep the template's two large cover boxes short enough to avoid overlap.
// The full scientific title is carried by the manuscript; the cover uses a
// compact title/subtitle pair so the native template typography remains clear.
replaceText(slides[0], (t) => t === "开题报告毕业答辩", "等离子体旋翼微多普勒识别");
replaceText(slides[0], (t) => t === "GRADUATION REPLY", "域匹配与路径敏感性");
replaceText(slides[0], (t) => t.includes("答辩人："), "研究者：赵飞然");
replaceText(slides[0], (t) => t.includes("指导教师："), "单位：西安邮电大学");
replaceText(slides[0], (t) => t.includes("开题报告|"), "固定测试域 · C/G/P 全因子 · 路径审计");
replaceText(slides[0], (t) => t === "LOGO", "EMVision");
replaceText(slides[0], (t) => t.includes("OFFICE"), "");
// The imported cover uses a 66 pt display style for both native title boxes.
// The project subtitle is shorter than the template text but still needs a
// smaller size to stay inside its fixed-height box and clear the divider rule.
for (const sh of slides[0].shapes.items) {
  const t = String(sh.text ?? "");
  if (t === "等离子体旋翼微多普勒识别") {
    sh.position = { left: 206, top: 198, width: 854, height: 100 };
    sh.text.style = {
      typeface: "思源宋体 CN Heavy",
      fontSize: 46,
      bold: true,
      color: "#111111",
      alignment: "center",
      verticalAlignment: "middle",
      autoFit: "shrinkText",
      wrap: "square",
      lineSpacing: 1.0,
    };
  } else if (t === "域匹配与路径敏感性") {
    sh.text.style = {
      typeface: "思源宋体 CN Heavy",
      fontSize: 38,
      bold: true,
      color: "#111111",
      alignment: "center",
      verticalAlignment: "middle",
      autoFit: "shrinkText",
      wrap: "square",
      lineSpacing: 1.0,
    };
  }
}
setNotes(slides[0], `封面沿用 D:\\ppt模板\\_template_extract\\毕业答辩.pptx 的原生背景与排版结构。`);

// 2. Contents: use the template's four-circle agenda.
replaceText(slides[1], (t) => t === "LOGO", "EMVision");
replaceText(slides[1], (t) => t.includes("OFFICE"), "");
replaceText(slides[1], (t) => t === "研究背景\n与意义", "问题与\n动机");
replaceText(slides[1], (t) => t === "研究过程\n与方法", "方法链\n与协议");
replaceText(slides[1], (t) => t === "文献综述\n与反思", "结果\n与审计");
replaceText(slides[1], (t) => t === "论文结论\n与思考", "边界\n与下一步");
setNotes(slides[1], "目录页沿用模板四段式导航，映射为本项目的展示主线。");

// 3. Section opener.
replaceText(slides[2], (t) => t === "LOGO", "EMVision");
replaceText(slides[2], (t) => t.includes("OFFICE"), "");
replaceText(slides[2], (t) => t === "研究背景与意义", "研究问题与协议");
replaceText(slides[2], (t) => t.startsWith("你可以在这里"), "固定测试域上的 C/G/P 三因素全因子干预");
setNotes(slides[2], "章节页沿用模板的 PART ONE 视觉结构，用于引出研究问题与协议。");

// 4. Research questions on the template's four-item layout.
setRibbon(slides[3], "研究问题"); clearBody(slides[3]); bodyHeader(slides[3], "四个问题，决定审计怎么读", "研究对象始终是固定测试域上的训练协议敏感性。");
const questions = [
  ["01", "组合效应", "不同 C/G/P 角点如何改变固定测试域性能？", T.blue],
  ["02", "路径顺序", "同一因素的边际是否依赖加入顺序？", T.orange],
  ["03", "条件交互", "三因素之间是否存在条件交互和非加性？", T.teal],
  ["04", "异常解释", "v011 的异常能否由种子波动或实现问题解释？", T.purple],
];
questions.forEach((q, i) => {
  const y = 260 + i * 88;
  panel(slides[3], 112, y, 1028, 68, T.white, T.line);
  addShape(slides[3], "ellipse", 136, y + 12, 44, 44, { fill: q[3], line: { fill: "none", width: 0 } });
  addText(slides[3], q[0], 136, y + 17, 44, 30, { fontSize: 16, bold: true, color: T.white, align: "center", valign: "middle" });
  addText(slides[3], q[1], 210, y + 12, 180, 24, { fontSize: 18, bold: true, color: T.deep, valign: "middle" });
  addText(slides[3], q[2], 405, y + 14, 680, 24, { fontSize: 15, color: T.muted, valign: "middle" });
});
setNotes(slides[3], "四个研究问题与冻结论文主线一致，不增加新的科学主张。");

// 5. Pipeline.
setRibbon(slides[4], "方法链"); clearBody(slides[4]); bodyHeader(slides[4], "从传播模型到可复核结论", "传播、回波、表示、分类与审计被组织成一条可重复的流程。");
panel(slides[4], 70, 248, 1140, 270, T.pale, T.line);
await addImage(slides[4], fig.f2, 92, 270, 1096, 246, { alt: "等离子体信道—旋翼回波—特征识别链" });
const pipeline = [["传播", "等离子体层\n受控衰减", T.blue], ["回波", "旋翼微多普勒\n叶片积分模型", T.teal], ["表示", "七维手工特征\n统一标准化", T.orange], ["审计", "八角点 · 六路径\n交互与异常", T.purple]];
pipeline.forEach((d, i) => {
  const x = 100 + i * 275;
  panel(slides[4], x, 548, 220, 70, T.white, `${d[2]}/60`);
  addText(slides[4], d[0], x + 10, 558, 200, 20, { fontSize: 15, bold: true, color: d[2], align: "center" });
  addText(slides[4], d[1], x + 10, 580, 200, 31, { fontSize: 12, color: T.ink, align: "center", lineSpacing: 1.02 });
});
addText(slides[4], "控制条件：测试样本、类别、样本顺序、随机分位数、接收噪声和稀疏散射随机量严格配对共享。", 80, 640, 1120, 22, { fontSize: 14, color: T.muted, align: "center" });
setNotes(slides[4], `图2来源：${fig.f2}`);

// 6. Full factorial protocol.
setRibbon(slides[5], "全因子协议"); clearBody(slides[5]); bodyHeader(slides[5], "一张图读懂 C/G/P 全因子协议", "固定测试域不变，只改变训练库；角点、路径与交互共同构成审计骨架。");
panel(slides[5], 58, 242, 790, 410, T.pale, T.line);
await addImage(slides[5], fig.f1, 72, 255, 760, 383, { alt: "研究问题与 C/G/P 全因子协议" });
panel(slides[5], 885, 244, 325, 406, T.deep, T.deep);
addText(slides[5], "协议读法", 920, 274, 240, 28, { fontSize: 23, bold: true, color: T.white });
metric(slides[5], 920, 328, 255, 78, "8", "训练域角点\nv000 → v111", T.blue);
metric(slides[5], 920, 425, 255, 78, "6", "加入顺序\n边际随路径变化", T.teal);
metric(slides[5], 920, 522, 255, 78, "3", "交互层级\nCG / CP / GP / CGP", T.orange);
addText(slides[5], "“审计”表示结构化分解训练域干预结果，不把数值解释为物理因果归因。", 920, 615, 254, 30, { fontSize: 12, color: "#D0DCE8", lineSpacing: 1.02 });
setNotes(slides[5], `图1来源：${fig.f1}`);

// 7. Statistical protocol and controls.
setRibbon(slides[6], "统计协议"); clearBody(slides[6]); bodyHeader(slides[6], "用严格配对把“效果”与“路径”分开", "主分析固定随机性与测试端，只让训练端 C/G/P 发生变化。");
panel(slides[6], 58, 242, 780, 410, T.pale, T.line);
await addImage(slides[6], fig.f3, 72, 258, 752, 382, { alt: "训练协议与负对照" });
panel(slides[6], 882, 242, 328, 410, T.white, T.line);
addText(slides[6], "正式统计协议", 914, 275, 250, 28, { fontSize: 22, bold: true, color: T.deep });
metric(slides[6], 914, 328, 262, 80, "n = 20", "外层仿真种子\n每个角点使用同一配对块", T.blue);
metric(slides[6], 914, 427, 262, 80, "50,000", "配对种子块 bootstrap\npercentile 95% CI", T.teal);
metric(slides[6], 914, 526, 262, 80, "同一套", "类别、样本顺序、噪声\n和随机分位数", T.orange);
setNotes(slides[6], `图3来源：${fig.f3}`);

// 8. Eight-corner result.
setRibbon(slides[7], "八角点结果"); clearBody(slides[7]); bodyHeader(slides[7], "八角点不是单调阶梯，而是明显的协议地形", "端点增益清楚，但局部角点不能由单因素直觉解释。");
panel(slides[7], 58, 242, 790, 410, T.pale, T.line);
await addImage(slides[7], fig.f4, 72, 257, 760, 382, { alt: "n=20 八角点 Macro-F1 结果" });
metric(slides[7], 882, 255, 328, 105, "0.8033", "v000 → v111 端点增益\n95% CI [0.7729, 0.8299]", T.blue);
metric(slides[7], 882, 385, 328, 105, "非单调", "v100 / v110 / v011\n不能由单因素直觉解释", T.orange);
addText(slides[7], "阅读重点", 914, 525, 200, 24, { fontSize: 18, bold: true, color: T.deep });
addText(slides[7], "端点有效，不等于路径唯一。\n需要继续追问边际是否依赖加入顺序。", 914, 562, 260, 50, { fontSize: 15, color: T.muted, lineSpacing: 1.08 });
setNotes(slides[7], `图4来源：${fig.f4}\n端点增益：0.8033 [0.7729, 0.8299]。`);

// 9. Paths and interactions.
setRibbon(slides[8], "路径与交互"); clearBody(slides[8]); bodyHeader(slides[8], "路径依赖与非加性是主结论", "六条加入路径给出不同边际，交互项说明因素效果取决于已经匹配了什么。");
panel(slides[8], 48, 242, 795, 410, T.pale, T.line);
await addImage(slides[8], fig.f5, 62, 252, 765, 390, { alt: "六路径边际、Shapley 与交互审计" });
panel(slides[8], 882, 242, 328, 410, T.deep, T.deep);
addText(slides[8], "三层读法", 914, 275, 220, 28, { fontSize: 22, bold: true, color: T.white });
metric(slides[8], 914, 328, 262, 82, "路径极差", "同一因素边际随加入顺序变化", T.blue);
metric(slides[8], 914, 430, 262, 82, "CGP", "0.5925\n95% CI [0.5260, 0.6620]", T.orange);
metric(slides[8], 914, 532, 262, 82, "Shapley", "压缩六条路径信息，不建立 C>G>P 排名", T.purple);
setNotes(slides[8], `图5来源：${fig.f5}\nCGP = 0.5925 [0.5260, 0.6620]；Shapley 仅为六路径摘要。`);

// 10. Anomaly + robustness + next step.
setRibbon(slides[9], "异常与边界"); clearBody(slides[9]); bodyHeader(slides[9], "v011 异常审计与结论边界", "异常角点先看种子级证据，再决定下一步物理验证。 ");
panel(slides[9], 56, 242, 580, 250, T.pale, T.line);
await addImage(slides[9], fig.f6, 68, 255, 556, 226, { alt: "v011 种子依赖的塌缩审计" });
panel(slides[9], 658, 242, 552, 250, T.pale, T.line);
await addImage(slides[9], fig.f7, 670, 255, 528, 226, { alt: "模型与表示条件下的稳健性诊断" });
metric(slides[9], 56, 520, 300, 90, "17 / 20", "v011 单类塌缩\nMacro-F1 = 0.1667", T.red);
metric(slides[9], 382, 520, 300, 90, "3 / 20", "出现部分恢复\nMacro-F1 = 0.3063–0.3513", T.teal);
panel(slides[9], 708, 520, 502, 90, "#FFF8E6", "#F3D38A");
addText(slides[9], "边界", 730, 539, 70, 22, { fontSize: 16, bold: true, color: T.orange });
addText(slides[9], "结论限定于固定解析生成器、七维特征、MLP、fp=9.5 GHz 及联合外推域；后续引入全波模型和实测回波。", 810, 536, 370, 40, { fontSize: 13, bold: true, color: T.ink, lineSpacing: 1.04 });
setNotes(slides[9], `图6来源：${fig.f6}\n图7来源：${fig.f7}\n当前证据支持高概率且种子依赖的塌缩候选，不支持普遍确定性机制。`);

const stagingDir = path.join(WORKSPACE_DIR, ".codex-finalizer-template");
await fs.mkdir(stagingDir, { recursive: true });
await fs.mkdir(path.dirname(FINAL_PPTX), { recursive: true });
const candidatePath = path.join(stagingDir, "EMVision导师项目展示_模板版_candidate.pptx");
await (await PresentationFile.exportPptx(source)).save(candidatePath);
const templateSha256 = createHash("sha256").update(await fs.readFile(TEMPLATE)).digest("hex");
const result = await finalizePresentation({
  explicitTotalSlideCount: 10,
  requiredNativeTableOwnerSlides: [],
  requiredNativeChartOwnerSlides: [],
  workspaceDir: WORKSPACE_DIR,
  candidatePath,
  finalPath: FINAL_PPTX,
  pythonExecutable: RUNTIME_PYTHON,
  integrityValidatorPath: path.join(SKILL_DIR, "container_tools/inspect_presentation_package_integrity.py"),
  layoutValidatorPath: path.join(SKILL_DIR, "container_tools/inspect_presentation_layout_geometry.py"),
  layoutArgs: ["--expected-slide-size-emu", "12192000,6858000", "--expected-slide-count", "10", "--validate-heading-fit"],
  requiredNativeTableOwnerSlides: [],
  fontPolicy: { basis: "reference", families: ["微软雅黑", "思源宋体 CN Heavy"], referencePath: TEMPLATE, referenceSha256: templateSha256 },
  verifyArtifactToolImport: true,
  receiptPath: path.join(stagingDir, `${path.basename(FINAL_PPTX)}.validation.json`),
});
console.log(JSON.stringify({ finalPath: FINAL_PPTX, candidatePath, templateSha256, result }, null, 2));
