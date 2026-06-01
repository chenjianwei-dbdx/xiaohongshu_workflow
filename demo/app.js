// 小红书爆款工作流 · 动画演示状态机
// 节点流程：step1 主题输入 → step2 文案生成 → step3 用户确认 → step4 AI 配图 → step5 一键发布 → step6 完成

let currentStep = 0;
let genStep = 0;
let pubStep = 0;
let retryCount = 0;
let tokensUsed = 0;

const totalSteps = 6;
const genInternalSteps = 5;
const pubInternalSteps = 5;

const STATUS = {
  0: "点击第 1 步开始演示",
  1: "主题已进入文案生成器",
  2: "文案生成器已完成，等待用户确认",
  3: "用户已确认，进入 AI 配图",
  4: "图片已生成，进入一键发布",
  5: "笔记已发布",
  6: "流程完成 ✓",
};

const NODE_STATE = {
  0: "空闲", 1: "主题解析中", 2: "LLM 推理中", 3: "等待用户",
  4: "图片生成中", 5: "发布中", 6: "完成",
};

const FLOW_STATE = {
  0: "待启动", 1: "已启动", 2: "生成中", 3: "用户确认中",
  4: "生成图片", 5: "发布中", 6: "已发布",
};

function showNode(id) {
  const node = document.getElementById(id);
  if (!node) return;
  node.classList.remove("hidden");
  node.classList.add("reveal");
}

function activateArrow(step) {
  const arrow = document.getElementById(`arrow${step}`);
  if (arrow) arrow.classList.add("active");
}

function createRipple(event, element) {
  if (!event) return;
  const ripple = document.createElement("span");
  const rect = element.getBoundingClientRect();
  const size = Math.max(rect.width, rect.height);
  ripple.className = "ripple";
  ripple.style.width = `${size}px`;
  ripple.style.height = `${size}px`;
  ripple.style.left = `${event.clientX - rect.left - size / 2}px`;
  ripple.style.top = `${event.clientY - rect.top - size / 2}px`;
  element.appendChild(ripple);
  setTimeout(() => ripple.remove(), 520);
}

function updateStatus() {
  const statusBar = document.getElementById("statusBar");
  statusBar.textContent = STATUS[currentStep] || "继续点击节点推进流程";
  statusBar.classList.toggle("complete", currentStep === totalSteps);
  document.getElementById("metricLatency").textContent = `${420 + currentStep * 280}ms`;
  document.getElementById("metricCost").textContent = String(tokensUsed);
  document.getElementById("metricRetry").textContent = String(retryCount);
  document.getElementById("metricTool").textContent = NODE_STATE[currentStep] || "空闲";
  document.getElementById("metricState").textContent = FLOW_STATE[currentStep] || "待启动";
}

function activateStep(step, event) {
  // 允许的转移：currentStep+1，或从 1→2 跳过
  if (
    step !== currentStep + 1 &&
    !(step === 2 && currentStep === 1) &&
    !(step === 6 && currentStep === 5)
  ) {
    return;
  }
  // 主题输入节点和文案生成/发布节点有内部流程，单独处理
  if (step === 3) return;
  if (step === 5) return;

  const node = document.getElementById(`step${step}`);
  if (!node) return;
  node.classList.add("active");
  createRipple(event, node);

  setTimeout(() => {
    node.classList.remove("active");
    node.classList.add("completed");
    activateArrow(step);
    currentStep = step;
    revealNextAfterStep(step);
    if (step === 2) tokensUsed += 580;
    if (step === 4) tokensUsed += 0; // 图片不消耗 token
    if (step === 5) tokensUsed += 0;
    updateStatus();
  }, 360);
}

function revealNextAfterStep(step) {
  if (step === 1) showNode("step2");
  if (step === 2) showNode("step3");
  if (step === 3) showNode("step4");
  if (step === 4) showNode("step5");
  if (step === 5) showNode("step6");
  if (step === 6) {
    document.getElementById("statusBar").classList.add("complete");
  }
}

function confirmAction(confirmed, event) {
  event.stopPropagation();
  const node = document.getElementById("step3");
  createRipple(event, node);

  if (!confirmed) {
    node.classList.add("active");
    setTimeout(() => node.classList.remove("active"), 360);
    document.getElementById("statusBar").textContent = "用户要求重写，回到文案生成器";
    document.getElementById("step2").classList.remove("completed");
    document.getElementById("step2").classList.add("active");
    setTimeout(() => {
      document.getElementById("step2").classList.remove("active");
      document.getElementById("step2").classList.add("completed");
      currentStep = 2;
      updateStatus();
    }, 600);
    return;
  }

  node.classList.add("completed");
  activateArrow(3);
  currentStep = 3;
  setTimeout(() => showNode("step4"), 200);
  updateStatus();
}

// ============ 文案生成器内部 ============
function openGeneratorWorkflow(event) {
  if (currentStep !== 1 && currentStep !== 2) return;
  const node = document.getElementById("step2");
  createRipple(event, node);
  resetGeneratorWorkflow();
  document.getElementById("generatorOverlay").classList.add("visible");
}

function resetGeneratorWorkflow() {
  genStep = 0;
  ["gn1", "gn2", "gn3", "gn4", "gn5"].forEach((id) => {
    const el = document.getElementById(id);
    if (el) el.classList.remove("active", "completed");
  });
  ["ga1", "ga2", "ga3", "ga4"].forEach((id) => {
    const el = document.getElementById(id);
    if (el) el.classList.remove("active");
  });
  document.querySelectorAll(".branch-result").forEach((node) => node.classList.remove("active"));
  const ret = document.getElementById("genReturnArrow");
  if (ret) {
    ret.className = "return-arrow";
    ret.querySelector("span").textContent = "";
  }
  const fb = document.getElementById("genFeedbackNode");
  if (fb) fb.classList.remove("visible", "active", "completed");
  document.getElementById("gn1").classList.add("active");
}

function closeGeneratorWorkflow() {
  document.getElementById("generatorOverlay").classList.remove("visible");
}

function activateGenStep(step) {
  if (step !== genStep + 1) return;

  const node = document.getElementById(`gn${step}`);
  node.classList.remove("active");
  node.classList.add("completed");
  if (step < genInternalSteps) {
    document.getElementById(`ga${step}`).classList.add("active");
  }
  document.getElementById("metricTool").textContent = step >= 3 ? "推理中" : "解析中";
  if (step === 4) tokensUsed += 120;

  setTimeout(() => {
    if (step < genInternalSteps) {
      document.getElementById(`gn${step + 1}`).classList.add("active");
      genStep = step;
    } else {
      genStep = step;
      showGenChoices();
    }
  }, 420);
}

function showGenChoices() {
  const ret = document.getElementById("genReturnArrow");
  ret.style.color = "#fbbf24";
  ret.querySelector("span").textContent = "生成完成：请选择字数达标、字数不足或 API 报错";
  ret.classList.add("visible");
}

function showGenBranch(type) {
  if (genStep < 3) {
    const ret = document.getElementById("genReturnArrow");
    ret.classList.add("visible");
    ret.style.color = "#fbbf24";
    ret.querySelector("span").textContent = "请先点击完成：主题解析 → 爆款模板 → Prompt 组装";
    return;
  }

  document.querySelectorAll(".branch-result").forEach((node) => node.classList.remove("active"));
  const branch = document.querySelector(`.branch-result.${type}`);
  const ret = document.getElementById("genReturnArrow");
  const fb = document.getElementById("genFeedbackNode");
  branch.classList.add("active");
  ret.classList.add("visible");
  fb.classList.remove("visible", "active");

  if (type === "success") {
    document.getElementById("metricTool").textContent = "就绪";
    ret.style.color = "#50c878";
    ret.querySelector("span").textContent = "字数达标：进入用户确认节点";
    setTimeout(() => {
      closeGeneratorWorkflow();
      document.getElementById("step2").classList.add("completed");
      activateArrow(2);
      showNode("step3");
      currentStep = 2;
      updateStatus();
    }, 1300);
  }

  if (type === "missing") {
    document.getElementById("metricTool").textContent = "待补写";
    ret.style.color = "#ff2442";
    ret.querySelector("span").textContent = "字数不足：分支到前端用户改写";
    fb.classList.add("visible", "active");
  }

  if (type === "retry") {
    retryCount += 1;
    document.getElementById("metricRetry").textContent = String(retryCount);
    document.getElementById("metricTool").textContent = "重试中";
    ret.style.color = "#00d4ff";
    ret.querySelector("span").textContent = `API 报错：第 ${retryCount} 次重试，回到 Prompt 组装`;
    document.getElementById("gn3").classList.remove("completed");
    document.getElementById("gn3").classList.add("active");
    genStep = 2;
  }
}

function supplementRewrite() {
  const ret = document.getElementById("genReturnArrow");
  const fb = document.getElementById("genFeedbackNode");
  fb.classList.remove("active");
  fb.classList.add("completed");
  ret.style.color = "#fbbf24";
  ret.querySelector("span").textContent = "用户已补充要点：回到 Prompt 组装继续生成";
  document.getElementById("gn3").classList.remove("completed");
  document.getElementById("gn3").classList.add("active");
  ["gn4", "gn5"].forEach((id) => document.getElementById(id).classList.remove("completed", "active"));
  ["ga3", "ga4"].forEach((id) => document.getElementById(id).classList.remove("active"));
  document.querySelectorAll(".branch-result").forEach((node) => node.classList.remove("active"));
  genStep = 2;
}

// ============ 一键发布内部 ============
function openPublisherWorkflow(event) {
  if (currentStep !== 4 && currentStep !== 5) return;
  const node = document.getElementById("step5");
  createRipple(event, node);
  resetPublisherWorkflow();
  document.getElementById("publisherOverlay").classList.add("visible");
}

function resetPublisherWorkflow() {
  pubStep = 0;
  ["pn1", "pn2", "pn3", "pn4", "pn5"].forEach((id) => {
    const el = document.getElementById(id);
    if (el) el.classList.remove("active", "completed");
  });
  ["pa1", "pa2", "pa3", "pa4"].forEach((id) => {
    const el = document.getElementById(id);
    if (el) el.classList.remove("active");
  });
  document.getElementById("pn1").classList.add("active");
}

function closePublisherWorkflow() {
  document.getElementById("publisherOverlay").classList.remove("visible");
}

function activatePubStep(step) {
  if (step !== pubStep + 1) return;

  const node = document.getElementById(`pn${step}`);
  node.classList.remove("active");
  node.classList.add("completed");

  if (step < pubInternalSteps) {
    document.getElementById(`pa${step}`).classList.add("active");
    document.getElementById(`pn${step + 1}`).classList.add("active");
    pubStep = step;
    document.getElementById("metricTool").textContent = step >= 3 ? "上传中" : "上传准备";
    return;
  }

  pubStep = step;
  setTimeout(() => {
    closePublisherWorkflow();
    document.getElementById("step5").classList.add("completed");
    activateArrow(5);
    showNode("step6");
    currentStep = 5;
    updateStatus();
  }, 520);
}

// 启动入口
setTimeout(() => {
  showNode("step1");
  updateStatus();
}, 360);
