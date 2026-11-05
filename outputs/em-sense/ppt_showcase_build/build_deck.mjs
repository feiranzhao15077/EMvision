import fs from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const { SKILL_DIR, TMP_DIR, WORKSPACE_DIR, FINAL_PPTX, RUNTIME_PYTHON } = process.env;
if (!SKILL_DIR || !TMP_DIR || !WORKSPACE_DIR || !FINAL_PPTX || !RUNTIME_PYTHON) {
  throw new Error("Missing SKILL_DIR, TMP_DIR, WORKSPACE_DIR, FINAL_PPTX or RUNTIME_PYTHON");
}

const { finalizePresentation } = await import(pathToFileURL(
  path.join(SKILL_DIR, "container_tools/artifact_tool_utils.mjs"),
).href);

const W = 1280;
const H = 720;
const FONT = "Microsoft YaHei";
const C = {
  navy: "#0B1424",
  navy2: "#10223A",
  ink: "#102238",
  muted: "#5D6B7B",
  soft: "#F7F9FC",
  white: "#FFFFFF",
  line: "#DCE5EF",
  blue: "#1976B5",
  teal: "#138A87",
  amber: "#E6A700",
  purple: "#7050B5",
  red: "#C83E4D",
  green: "#3D9E73",
};

const ROOT = WORKSPACE_DIR;
const FIG = path.join(ROOT, "docs", "figures", "undergrad_sample");
const fig = {
  f1: path.join(FIG, "图1_研究问题与C-G-P全因子协议.png"),
  f2: path.join(FIG, "图2_信道回波特征识别链.png"),
  f3: path.join(FIG, "图3_训练协议与负对照_中文修正版.png"),
  f4: path.join(FIG, "图4_n20八角点结果_中文修正版.png"),
  f5: path.join(FIG, "图5_六路径与条件交互_合并_中文修正版.png"),
  f6: path.join(FIG, "图6_v011异常审计_中文修正版.png"),
  f7: path.join(FIG, "图7_稳健性诊断_中文修正版.png"),
};

const imgCache = new Map();
async function imageBytes(p) {
  if (!imgCache.has(p)) imgCache.set(p, await fs.readFile(p));
  return imgCache.get(p);
}

function addText(slide, text, x, y, w, h, opts = {}) {
  const shape = slide.shapes.add({
    geometry: "textbox",
    position: { left: x, top: y, width: w, height: h },
    fill: "none",
    line: { fill: "none", width: 0 },
  });
  shape.text = text;
  shape.text.style = {
    typeface: opts.typeface ?? FONT,
    fontSize: opts.fontSize ?? 18,
    bold: opts.bold ?? false,
    italic: opts.italic ?? false,
    color: opts.color ?? C.ink,
    alignment: opts.align ?? "left",
    verticalAlignment: opts.valign ?? "top",
    autoFit: opts.autoFit ?? "shrinkText",
    wrap: "square",
    lineSpacing: opts.lineSpacing ?? 1.1,
    insets: opts.insets ?? { top: 0, right: 0, bottom: 0, left: 0 },
  };
  if (opts.link) shape.text.get(text).link = { uri: opts.link, isExternal: true };
  return shape;
}

function addShape(slide, geometry, x, y, w, h, opts = {}) {
  return slide.shapes.add({
    geometry,
    position: { left: x, top: y, width: w, height: h, ...(opts.rotation ? { rotation: opts.rotation } : {}) },
    fill: opts.fill ?? "none",
    line: opts.line ?? { fill: "none", width: 0 },
    ...(opts.borderRadius ? { borderRadius: opts.borderRadius } : {}),
    ...(opts.shadow ? { shadow: opts.shadow } : {}),
  });
}

function addRule(slide, x, y, w, color = C.line, width = 1) {
  return addShape(slide, "rect", x, y, w, Math.max(1, width), { fill: color, line: { fill: "none", width: 0 } });
}

async function addImage(slide, p, x, y, w, h, opts = {}) {
  return slide.images.add({
    blob: await imageBytes(p),
    contentType: p.toLowerCase().endsWith(".jpg") || p.toLowerCase().endsWith(".jpeg") ? "image/jpeg" : "image/png",
    alt: opts.alt ?? path.basename(p),
    fit: opts.fit ?? "contain",
    position: { left: x, top: y, width: w, height: h },
    ...(opts.geometry ? { geometry: opts.geometry } : {}),
    ...(opts.borderRadius ? { borderRadius: opts.borderRadius } : {}),
  });
}

function setNotes(slide, notes) {
  slide.speakerNotes.textFrame.setText(notes);
  slide.speakerNotes.setVisible(true);
}

function topBand(slide, kicker, title, subtitle, n, dark = false) {
  const fg = dark ? C.white : C.ink;
  const sub = dark ? "#B8C6D7" : C.muted;
  addText(slide, kicker.toUpperCase(), 60, 28, 300, 20, { fontSize: 12, bold: true, color: dark ? "#8FB7D9" : C.blue });
  addText(slide, title, 60, 54, 960, 52, { fontSize: 31, bold: true, color: fg, valign: "middle" });
  if (subtitle) addText(slide, subtitle, 60, 108, 1040, 28, { fontSize: 15, color: sub, valign: "middle" });
  addText(slide, `${String(n).padStart(2, "0")} / 10`, 1136, 40, 84, 26, { fontSize: 12, bold: true, color: dark ? "#8FB7D9" : C.muted, align: "right", valign: "middle" });
  addRule(slide, 60, 143, 1160, dark ? "#2C405B" : C.line, 1);
}

function footer(slide, n, dark = false) {
  addRule(slide, 60, 686, 1160, dark ? "#2C405B" : C.line, 1);
  addText(slide, "EMVision · 本科科研项目展示", 60, 694, 380, 14, { fontSize: 10, color: dark ? "#8EA2BB" : "#7B8B9C" });
  addText(slide, "域匹配 × 路径审计", 820, 694, 300, 14, { fontSize: 10, color: dark ? "#8EA2BB" : "#7B8B9C", align: "right" });
}

function pill(slide, label, x, y, w, color, dark = false) {
  addShape(slide, "roundRect", x, y, w, 28, {
    fill: dark ? `${color}/24` : `${color}/12`,
    line: { style: "solid", fill: dark ? `${color}/68` : `${color}/30`, width: 1 },
    borderRadius: "rounded-full",
  });
  addText(slide, label, x, y + 2, w, 22, { fontSize: 12, bold: true, color: dark ? "#EAF3FA" : color, align: "center", valign: "middle" });
}

function metricCard(slide, x, y, w, h, big, label, color, dark = false) {
  addShape(slide, "roundRect", x, y, w, h, {
    fill: dark ? "#132943" : C.white,
    line: { style: "solid", fill: dark ? "#2B4564" : C.line, width: 1 },
    borderRadius: "rounded-2xl",
    shadow: dark ? "shadow-none" : "shadow-sm",
  });
  addShape(slide, "rect", x, y, 6, h, { fill: color, line: { fill: "none", width: 0 } });
  const compact = h <= 92;
  const bigTop = compact ? 12 : 18;
  const bigHeight = compact ? 32 : 46;
  const labelTop = compact ? 49 : 70;
  const labelHeight = Math.max(10, h - (compact ? 57 : 82));
  addText(slide, big, x + 24, y + bigTop, w - 42, bigHeight, { fontSize: compact ? 27 : 34, bold: true, color: dark ? C.white : C.ink, valign: "middle" });
  addText(slide, label, x + 24, y + labelTop, w - 42, labelHeight, { fontSize: compact ? 12 : 13, color: dark ? "#B8C6D7" : C.muted, lineSpacing: 1.05 });
}

function bulletLine(slide, lead, rest, x, y, w, color = C.blue, dark = false, fs = 18) {
  addShape(slide, "ellipse", x, y + 8, 8, 8, { fill: color, line: { fill: "none", width: 0 } });
  addText(slide, [{ run: lead, textStyle: { bold: true, color: dark ? C.white : C.ink } }, { run: rest, textStyle: { color: dark ? "#C6D2DF" : C.muted } }], x + 20, y, w - 20, 52, { fontSize: fs, color: dark ? C.white : C.ink, lineSpacing: 1.08 });
}

function arrow(slide, x, y, w, h, color) {
  return addShape(slide, "rightArrow", x, y, w, h, { fill: color, line: { fill: "none", width: 0 } });
}

const presentation = Presentation.create({ slideSize: { width: W, height: H } });

// 1. Cover
{
  const s = presentation.slides.add();
  s.background.fill = C.navy;
  addShape(s, "ellipse", 860, 0, 540, 380, { fill: "#143052/72", line: { fill: "none", width: 0 } });
  addShape(s, "ellipse", 990, 300, 290, 290, { fill: "#123E5C/52", line: { fill: "none", width: 0 } });
  addRule(s, 82, 98, 120, C.teal, 4);
  addText(s, "EMVision", 82, 122, 280, 28, { fontSize: 17, bold: true, color: "#9AD9D0", valign: "middle" });
  addText(s, "等离子体衰减场景下\n旋翼微多普勒识别的\n域匹配与路径敏感性", 82, 188, 780, 218, { fontSize: 43, bold: true, color: C.white, lineSpacing: 1.02 });
  addText(s, "本科科研项目展示", 84, 440, 360, 28, { fontSize: 19, color: "#C9D7E6" });
  addText(s, "电磁波传播 · 微多普勒识别 · 全因子协议审计", 84, 477, 610, 24, { fontSize: 15, color: "#8EA2BB" });
  pill(s, "固定测试域", 84, 548, 124, C.blue, true);
  pill(s, "严格配对", 222, 548, 112, C.teal, true);
  pill(s, "路径审计", 348, 548, 112, C.amber, true);
  addText(s, "Zhao Feiran  ·  Xi’an University of Posts and Telecommunications", 84, 622, 680, 18, { fontSize: 12, color: "#8EA2BB" });
  addText(s, "2026", 1115, 622, 104, 24, { fontSize: 16, bold: true, color: "#9AB0C8", align: "right" });
  setNotes(s, "封面。项目题目与展示定位来自冻结论文样稿。\n来源：D:\\电磁慧眼\\outputs\\em-sense\\docs\\undergrad_sample。");
}

// 2. Problem framing
{
  const s = presentation.slides.add(); s.background.fill = C.soft;
  topBand(s, "01 · 问题", "为什么要做这项研究？", "在固定测试域上，训练端的“匹配方式”可能改变模型看到的任务。", 2);
  addText(s, "同一个识别任务，训练端有三类可控失配", 60, 176, 680, 30, { fontSize: 22, bold: true, color: C.ink });
  const cards = [
    ["C", "信道匹配", "源域信道 → fp=9.5 GHz 等离子体工况", C.blue],
    ["G", "生成器家族匹配", "连续叶片生成器 → 稀疏点散射生成器", C.teal],
    ["P", "参数分布匹配", "源参数范围 → 联合外推参数域", C.purple],
  ];
  cards.forEach((d, i) => {
    const y = 230 + i * 112;
    addShape(s, "roundRect", 60, y, 610, 88, { fill: C.white, line: { style: "solid", fill: C.line, width: 1 }, borderRadius: "rounded-xl", shadow: "shadow-sm" });
    addShape(s, "roundRect", 78, y + 18, 48, 48, { fill: d[3], line: { fill: "none", width: 0 }, borderRadius: "rounded-xl" });
    addText(s, d[0], 78, y + 20, 48, 42, { fontSize: 24, bold: true, color: C.white, align: "center", valign: "middle" });
    addText(s, d[1], 150, y + 16, 220, 27, { fontSize: 19, bold: true, color: C.ink });
    addText(s, d[2], 150, y + 47, 488, 22, { fontSize: 14, color: C.muted });
  });
  addShape(s, "roundRect", 735, 188, 485, 380, { fill: C.navy, line: { fill: "none", width: 0 }, borderRadius: "rounded-2xl" });
  addText(s, "核心研究问题", 775, 226, 340, 30, { fontSize: 24, bold: true, color: C.white });
  bulletLine(s, "01  ", "不同 C/G/P 组合如何改变固定测试域性能？", 775, 286, 395, C.blue, true, 17);
  bulletLine(s, "02  ", "单因素边际是否依赖加入顺序？", 775, 354, 395, C.teal, true, 17);
  bulletLine(s, "03  ", "三因素是否存在条件交互与非加性？", 775, 422, 395, C.amber, true, 17);
  bulletLine(s, "04  ", "异常是否可能由种子波动或实现问题解释？", 775, 490, 395, C.purple, true, 17);
  footer(s, 2);
  setNotes(s, "研究动机与四个核心问题。\n主线：固定测试域 + C/G/P 三因素干预 + 路径与交互审计。");
}

// 3. Pipeline
{
  const s = presentation.slides.add(); s.background.fill = C.white;
  topBand(s, "02 · 方法链", "从传播模型到可复核结论", "把复杂电磁场景收束为一条可重复、可审计的识别协议。", 3);
  addShape(s, "roundRect", 60, 170, 1160, 310, { fill: "#F4F7FB", line: { style: "solid", fill: C.line, width: 1 }, borderRadius: "rounded-2xl" });
  await addImage(s, fig.f2, 92, 210, 1096, 276, { alt: "等离子体信道—旋翼回波—特征—分类—审计链" });
  const labels = [
    ["传播层", "等离子体层\n受控衰减", C.blue],
    ["回波层", "旋翼微多普勒\n叶片积分模型", C.teal],
    ["表示层", "七维手工特征\n统一标准化", C.amber],
    ["分类层", "单隐层 MLP\n固定协议", C.purple],
    ["审计层", "八角点 · 六路径\n交互与异常", C.red],
  ];
  labels.forEach((d, i) => {
    const x = 94 + i * 223;
    addShape(s, "roundRect", x, 518, 194, 82, { fill: C.white, line: { style: "solid", fill: `${d[2]}/45`, width: 1.5 }, borderRadius: "rounded-xl" });
    addText(s, d[0], x + 16, 530, 160, 22, { fontSize: 14, bold: true, color: d[2], align: "center" });
    addText(s, d[1], x + 14, 555, 166, 36, { fontSize: 13, color: C.ink, align: "center", lineSpacing: 1.02 });
  });
  addText(s, "关键控制：测试样本、类别、样本顺序、随机分位数、接收噪声和稀疏散射随机量严格配对共享。", 60, 628, 1160, 26, { fontSize: 15, color: C.muted, align: "center" });
  footer(s, 3);
  setNotes(s, `方法链图。\n图件来源：${fig.f2}`);
}

// 4. Protocol map
{
  const s = presentation.slides.add(); s.background.fill = C.soft;
  topBand(s, "03 · 设计", "一张图读懂 C/G/P 全因子协议", "固定测试域不变，只改变训练库；2×2×2 角点与六条加入路径共同构成审计骨架。", 4);
  await addImage(s, fig.f1, 58, 168, 830, 500, { alt: "研究问题与 C/G/P 全因子协议" });
  addShape(s, "roundRect", 930, 185, 290, 453, { fill: C.navy, line: { fill: "none", width: 0 }, borderRadius: "rounded-2xl" });
  addText(s, "协议读法", 958, 218, 230, 28, { fontSize: 22, bold: true, color: C.white });
  metricCard(s, 956, 272, 238, 90, "8", "训练域角点\nv000 → v111", C.blue, true);
  metricCard(s, 956, 378, 238, 90, "6", "加入顺序\n边际随路径变化", C.teal, true);
  metricCard(s, 956, 484, 238, 90, "3", "交互层级\nCG｜CP｜GP｜CGP", C.amber, true);
  addText(s, "这里的“审计”不是物理因果归因，而是对训练域干预结果的结构化分解。", 958, 596, 230, 44, { fontSize: 13, color: "#B8C6D7", lineSpacing: 1.04 });
  footer(s, 4);
  setNotes(s, `图1直接采用项目现有中文图件。\n图件来源：${fig.f1}`);
}

// 5. Experimental design
{
  const s = presentation.slides.add(); s.background.fill = C.white;
  topBand(s, "04 · 协议", "用严格配对把“效果”与“路径”分开", "主分析固定随机性与测试端，只让训练端 C/G/P 发生变化。", 5);
  await addImage(s, fig.f3, 60, 175, 760, 454, { alt: "训练协议与负对照" });
  addShape(s, "roundRect", 860, 180, 360, 430, { fill: C.soft, line: { style: "solid", fill: C.line, width: 1 }, borderRadius: "rounded-2xl" });
  addText(s, "正式统计协议", 894, 214, 270, 28, { fontSize: 22, bold: true, color: C.ink });
  metricCard(s, 892, 270, 296, 80, "n = 20", "外层仿真种子\n每个角点使用同一配对块", C.blue);
  metricCard(s, 892, 366, 296, 80, "50,000", "配对种子块 bootstrap\npercentile 95% CI", C.teal);
  metricCard(s, 892, 462, 296, 80, "同一套", "类别、样本顺序、噪声\n和随机分位数", C.amber);
  addText(s, "负对照用于检验：若不匹配训练端协议，模型是否仍能保持高性能？", 894, 563, 270, 40, { fontSize: 14, color: C.muted, lineSpacing: 1.05 });
  footer(s, 5);
  setNotes(s, `训练协议与负对照图。\n图件来源：${fig.f3}\n统计数字来自冻结 n=20 主分析。`);
}

// 6. Eight corners
{
  const s = presentation.slides.add(); s.background.fill = C.soft;
  topBand(s, "05 · 结果", "八角点不是单调阶梯，而是明显的协议地形", "同样的三个因素，组合方式决定了模型最终看到的“任务”。", 6);
  addShape(s, "roundRect", 60, 173, 820, 472, { fill: C.white, line: { style: "solid", fill: C.line, width: 1 }, borderRadius: "rounded-2xl", shadow: "shadow-sm" });
  await addImage(s, fig.f4, 80, 196, 780, 430, { alt: "n=20 八角点 Macro-F1 结果" });
  metricCard(s, 918, 192, 270, 116, "0.8033", "v000 → v111 端点增益\n95% CI [0.7729, 0.8299]", C.blue);
  metricCard(s, 918, 330, 270, 116, "非单调", "v100 / v110 / v011\n不能由单因素直觉解释", C.amber);
  addText(s, "阅读重点", 918, 487, 180, 24, { fontSize: 18, bold: true, color: C.ink });
  bulletLine(s, "端点有效 ≠ 路径唯一", "局部角点仍可能失配。", 918, 526, 270, C.teal, false, 15);
  bulletLine(s, "需要继续追问", "边际是否依赖加入顺序？", 918, 582, 270, C.purple, false, 15);
  footer(s, 6);
  setNotes(s, `图4：n=20 八角点结果。\n图件来源：${fig.f4}\n端点增益及 CI：0.8033 [0.7729, 0.8299]。`);
}

// 7. Paths & interactions
{
  const s = presentation.slides.add(); s.background.fill = C.white;
  topBand(s, "06 · 结果", "路径依赖与非加性是主结论", "六条加入路径给出不同边际；交互项说明因素效果取决于“已经匹配了什么”。", 7);
  addShape(s, "roundRect", 60, 165, 780, 492, { fill: "#F4F7FB", line: { style: "solid", fill: C.line, width: 1 }, borderRadius: "rounded-2xl" });
  await addImage(s, fig.f5, 78, 184, 744, 456, { alt: "六路径边际、Shapley 与交互审计" });
  addShape(s, "roundRect", 880, 180, 340, 438, { fill: C.navy, line: { fill: "none", width: 0 }, borderRadius: "rounded-2xl" });
  addText(s, "三层读法", 914, 214, 260, 28, { fontSize: 22, bold: true, color: C.white });
  metricCard(s, 912, 266, 278, 88, "路径极差", "同一因素边际随加入顺序变化\n因此不能当作固有贡献", C.blue, true);
  metricCard(s, 912, 370, 278, 88, "CGP", "0.5925\n95% CI [0.5260, 0.6620]", C.amber, true);
  metricCard(s, 912, 474, 278, 88, "Shapley", "只压缩六条路径信息\n不建立 C>G>P 机制排序", C.purple, true);
  addText(s, "核心含义：单一路径增量不能解释为因素的固有贡献。", 914, 580, 260, 34, { fontSize: 14, color: "#C6D2DF", lineSpacing: 1.05 });
  footer(s, 7);
  setNotes(s, `图5：六路径、Shapley 与条件交互。\n图件来源：${fig.f5}\nCGP = 0.5925 [0.5260, 0.6620]；Shapley 仅为六路径摘要。`);
}

// 8. Anomaly audit
{
  const s = presentation.slides.add(); s.background.fill = C.soft;
  topBand(s, "07 · 审计", "v011：高概率、种子依赖的塌缩候选", "异常角点不直接等于新机制，必须把种子级表现、预测比例与混淆矩阵放在一起看。", 8);
  addShape(s, "roundRect", 60, 174, 760, 463, { fill: C.white, line: { style: "solid", fill: C.line, width: 1 }, borderRadius: "rounded-2xl", shadow: "shadow-sm" });
  await addImage(s, fig.f6, 78, 198, 724, 416, { alt: "v011 种子依赖的塌缩审计" });
  metricCard(s, 876, 192, 310, 124, "17 / 20", "种子出现单类塌缩\nMacro-F1 = 0.1667", C.red);
  metricCard(s, 876, 340, 310, 124, "3 / 20", "出现部分恢复\nMacro-F1 = 0.3063–0.3513", C.teal);
  addText(s, "证据边界", 876, 492, 230, 24, { fontSize: 18, bold: true, color: C.ink });
  bulletLine(s, "支持", "高概率且种子依赖的塌缩候选。", 876, 530, 310, C.red, false, 15);
  bulletLine(s, "不支持", "普遍确定性机制或任务外推。", 876, 585, 310, C.purple, false, 15);
  footer(s, 8);
  setNotes(s, `图6：v011 异常审计。\n图件来源：${fig.f6}\n结论限定为“高概率且种子依赖的塌缩候选”。`);
}

// 9. Robustness and scope
{
  const s = presentation.slides.add(); s.background.fill = C.white;
  topBand(s, "08 · 边界", "稳健性诊断：结论依赖于协议条件", "跨分类器、特征族与受控信道算子用于界定适用范围，不替代真实物理验证。", 9);
  addShape(s, "roundRect", 60, 178, 790, 320, { fill: "#F4F7FB", line: { style: "solid", fill: C.line, width: 1 }, borderRadius: "rounded-2xl" });
  await addImage(s, fig.f7, 76, 198, 758, 298, { alt: "模型与表示条件下的稳健性诊断" });
  addShape(s, "roundRect", 894, 180, 326, 320, { fill: C.navy, line: { fill: "none", width: 0 }, borderRadius: "rounded-2xl" });
  addText(s, "当前结论的适用范围", 926, 214, 270, 28, { fontSize: 21, bold: true, color: C.white });
  bulletLine(s, "生成器", "固定解析旋翼回波生成器。", 926, 274, 260, C.blue, true, 15);
  bulletLine(s, "表示", "七维手工特征 + MLP。", 926, 324, 260, C.teal, true, 15);
  bulletLine(s, "工况", "fp=9.5 GHz、联合外推域。", 926, 374, 260, C.amber, true, 15);
  bulletLine(s, "验证", "暂无实测回波与合格 CST 单站数据。", 926, 424, 260, C.red, true, 15);
  addShape(s, "roundRect", 60, 530, 1160, 92, { fill: "#FFF7E1", line: { style: "solid", fill: "#F2D58B", width: 1 }, borderRadius: "rounded-xl" });
  addText(s, "一句话边界", 88, 548, 130, 24, { fontSize: 16, bold: true, color: C.amber });
  addText(s, "本文结论属于“生成器—表示—分类器”条件下的协议敏感性，而非任务本身的模型无关属性。", 236, 547, 930, 34, { fontSize: 17, bold: true, color: C.ink, valign: "middle" });
  footer(s, 9);
  setNotes(s, `图7：模型与表示条件下的稳健性诊断。\n图件来源：${fig.f7}\n边界：不宣称真实雷达性能上限或模型无关属性。`);
}

// 10. Takeaways / next steps
{
  const s = presentation.slides.add(); s.background.fill = C.navy;
  topBand(s, "09 · 总结", "把“做了仿真”变成“能解释协议”", "这项工作的价值，在于把域匹配效应变成可复核的证据链。", 10, true);
  const take = [
    ["01", "先固定测试域", "所有角点共享同一测试端，比较对象只在训练端。", C.blue],
    ["02", "再审计路径", "八角点、六路径与交互共同揭示非单调和非加性。", C.teal],
    ["03", "最后承认边界", "结论适用于当前生成器—表示—分类器协议。", C.amber],
  ];
  take.forEach((d, i) => {
    const x = 72 + i * 382;
    addShape(s, "roundRect", x, 186, 342, 204, { fill: "#12263E", line: { style: "solid", fill: "#2B4564", width: 1 }, borderRadius: "rounded-2xl" });
    addText(s, d[0], x + 26, 210, 55, 36, { fontSize: 22, bold: true, color: d[3] });
    addText(s, d[1], x + 26, 256, 270, 30, { fontSize: 22, bold: true, color: C.white });
    addText(s, d[2], x + 26, 306, 286, 54, { fontSize: 15, color: "#C6D2DF", lineSpacing: 1.08 });
  });
  addText(s, "下一步：让协议敏感性走向物理验证", 72, 446, 620, 30, { fontSize: 22, bold: true, color: C.white });
  addRule(s, 72, 486, 1136, "#2C405B", 1);
  const next = [
    ["01", "合格全波模型", "补齐入射—接收几何对应关系"],
    ["02", "动态频率选择性信道", "从单工况走向可验证的变化场景"],
    ["03", "实测回波", "对解析合成结论做独立物理验证"],
  ];
  next.forEach((d, i) => {
    const x = 88 + i * 362;
    addText(s, d[0], x, 520, 42, 24, { fontSize: 14, bold: true, color: "#8FB7D9" });
    addText(s, d[1], x + 52, 516, 245, 24, { fontSize: 17, bold: true, color: C.white });
    addText(s, d[2], x + 52, 546, 255, 38, { fontSize: 13, color: "#B8C6D7", lineSpacing: 1.04 });
  });
  addText(s, "项目资料：EMVision / em-sense", 72, 628, 360, 20, { fontSize: 12, color: "#8EA2BB" });
  addText(s, "感谢聆听", 1008, 622, 208, 30, { fontSize: 20, bold: true, color: "#9AD9D0", align: "right" });
  setNotes(s, "总结与下一步。展示版本不新增实验；下一阶段重点是全波模型、动态信道和实测回波验证。\n项目资料目录：D:\\电磁慧眼\\outputs\\em-sense；展示材料：E:\\不如自成宇宙\\EMvision\\导师展示材料。");
}

const stagingDir = path.join(WORKSPACE_DIR, ".codex-finalizer");
await fs.mkdir(stagingDir, { recursive: true });
await fs.mkdir(path.dirname(FINAL_PPTX), { recursive: true });
const debugSnapshot = await presentation.inspect({ kind: "shape,image,textbox", maxChars: 200000 });
await fs.writeFile(path.join(TMP_DIR, "debug_snapshot.ndjson"), debugSnapshot.ndjson ?? String(debugSnapshot), "utf8");
const candidatePath = path.join(stagingDir, "EMVision导师项目展示_candidate.pptx");
await (await PresentationFile.exportPptx(presentation)).save(candidatePath);

const requirements = {
  explicitTotalSlideCount: 10,
  requiredNativeTableOwnerSlides: [],
  requiredNativeChartOwnerSlides: [],
};
const result = await finalizePresentation({
  ...requirements,
  workspaceDir: WORKSPACE_DIR,
  candidatePath,
  finalPath: FINAL_PPTX,
  pythonExecutable: RUNTIME_PYTHON,
  integrityValidatorPath: path.join(SKILL_DIR, "container_tools/inspect_presentation_package_integrity.py"),
  layoutValidatorPath: path.join(SKILL_DIR, "container_tools/inspect_presentation_layout_geometry.py"),
  layoutArgs: ["--expected-slide-size-emu", "12192000,6858000", "--validate-bullet-geometry", "--validate-heading-fit"],
  requiredNativeTableOwnerSlides: [],
  fontPolicy: { basis: "design", families: [FONT] },
  verifyArtifactToolImport: true,
  receiptPath: path.join(stagingDir, `${path.basename(FINAL_PPTX)}.validation.json`),
});
console.log(JSON.stringify({ finalPath: FINAL_PPTX, candidatePath, result }, null, 2));
