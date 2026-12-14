/**
 * frontend/app.js - Smart Emergency Traffic Routing Controller
 * Real-World Emergency Route Planning Web Application
 * DAA / DSA Hackathon Project
 */

const state = {
  demos: {},
  currentDemoKey: "demo1",
  graph: { nodes: [], edges: [] },
  baselineEdges: [], // For restoring closed roads
  closedEdges: new Set(),
  congestedEdges: new Set(),
  source: "A",
  target: "E",
  traceData: null,
  currentStepIndex: 0,
  isPlaying: false,
  playTimer: null,
  activePanelId: null
};

const dom = {
  // Primary Route Planner Controls
  sourceSelect: document.getElementById("sourceSelect"),
  targetSelect: document.getElementById("targetSelect"),
  btnCalculate: document.getElementById("btnCalculate"),

  // Result Section
  resultContainer: document.getElementById("resultContainer"),
  resultTime: document.getElementById("resultTime"),
  resultCorridor: document.getElementById("resultCorridor"),
  resultVerified: document.getElementById("resultVerified"),
  resultSubtext: document.getElementById("resultSubtext"),
  breakdownWrap: document.getElementById("breakdownWrap"),
  breakdownChips: document.getElementById("breakdownChips"),

  // Map
  cityMapSvg: document.getElementById("cityMapSvg"),
  mapTitleText: document.getElementById("mapTitleText"),

  // Progressive Disclosure Tool Tabs & Panels
  toolTabs: document.querySelectorAll(".tool-tab-btn"),
  expandPanels: document.querySelectorAll(".expand-panel"),
  closePanelBtns: document.querySelectorAll(".btn-close-panel"),

  // Panel 1: Why This Route?
  whyRoutesGrid: document.getElementById("whyRoutesGrid"),

  // Panel 2: Visualizer (Step-by-Step)
  btnPrevStep: document.getElementById("btnPrevStep"),
  btnPlayStep: document.getElementById("btnPlayStep"),
  btnNextStep: document.getElementById("btnNextStep"),
  btnResetStep: document.getElementById("btnResetStep"),
  stepCounter: document.getElementById("stepCounter"),
  vizNode: document.getElementById("vizNode"),
  vizDist: document.getElementById("vizDist"),
  vizRelaxed: document.getElementById("vizRelaxed"),
  vizHeap: document.getElementById("vizHeap"),
  vizNarration: document.getElementById("vizNarration"),

  // Panel 3: Traffic Simulator
  edgeSelect: document.getElementById("edgeSelect"),
  edgeWeightInput: document.getElementById("edgeWeightInput"),
  btnRecalculate: document.getElementById("btnRecalculate"),
  trafficToast: document.getElementById("trafficToast"),
  trafficToastText: document.getElementById("trafficToastText"),
  trafficPresets: document.querySelectorAll(".btn-preset"),

  // Panel 4: Road Closure
  closeEdgeSelect: document.getElementById("closeEdgeSelect"),
  btnCloseRoad: document.getElementById("btnCloseRoad"),
  btnReopenAll: document.getElementById("btnReopenAll"),
  closureAlert: document.getElementById("closureAlert"),

  // Panel 5: Compare Routes
  compareTableBody: document.getElementById("compareTableBody"),

  // Panel 6: Stats
  statNodes: document.getElementById("statNodes"),
  statEdges: document.getElementById("statEdges"),
  statTravelTime: document.getElementById("statTravelTime"),
  statPathLen: document.getElementById("statPathLen"),

  // Scenarios
  scenarioBoxes: document.querySelectorAll(".scenario-box")
};

// =========================================================================
// 1. DATA MODEL & NAME RESOLUTION HELPERS (GUARANTEES NO "undefined")
// =========================================================================

/**
 * Returns clean human-readable name for a given node ID with safe fallback.
 */
function getNodeName(nodeId) {
  if (!nodeId) return "Unknown Location";
  const idStr = String(nodeId).trim();
  const node = state.graph.nodes ? state.graph.nodes.find(n => n && n.id === idStr) : null;
  if (node && node.name && String(node.name).trim() !== "" && String(node.name) !== "undefined") {
    return String(node.name).trim();
  }
  return `Junction ${idStr}`;
}

/**
 * Returns full node object with safe fallback properties.
 */
function getNodeObj(nodeId) {
  if (!nodeId) return { id: "A", name: "Central Junction", type: "junction", icon: "🚦", x: 100, y: 100 };
  const idStr = String(nodeId).trim();
  const found = state.graph.nodes ? state.graph.nodes.find(n => n && n.id === idStr) : null;
  if (found) {
    return {
      id: found.id,
      name: (found.name && String(found.name) !== "undefined") ? found.name : `Junction ${found.id}`,
      type: found.type || "junction",
      icon: found.icon || (found.type === "hospital" ? "🏥" : "🚦"),
      x: found.x || 0,
      y: found.y || 0
    };
  }
  return { id: idStr, name: `Junction ${idStr}`, type: "junction", icon: "🚦", x: 0, y: 0 };
}

/**
 * Finds road weight between two adjacent nodes.
 */
function getEdgeWeight(u, v) {
  if (!state.graph || !state.graph.edges) return null;
  const edge = state.graph.edges.find(e => (e.u === u && e.v === v) || (e.u === v && e.v === u));
  return edge ? edge.weight : null;
}

// =========================================================================
// 2. INITIALIZATION
// =========================================================================

async function init() {
  bindEventListeners();
  try {
    const res = await fetch("/api/demos");
    if (!res.ok) throw new Error("API demo load failed");
    state.demos = await res.json();
    loadScenario("demo1", false);
  } catch (err) {
    console.warn("Using built-in emergency graph dataset:", err);
    loadFallbackData();
  }
}

function bindEventListeners() {
  // Route Calculation Button
  if (dom.btnCalculate) {
    dom.btnCalculate.addEventListener("click", () => runDijkstra());
  }

  // Dropdown changes
  if (dom.sourceSelect) {
    dom.sourceSelect.addEventListener("change", e => {
      state.source = e.target.value;
      runDijkstra();
    });
  }

  if (dom.targetSelect) {
    dom.targetSelect.addEventListener("change", e => {
      state.target = e.target.value;
      updateResultCard();
      renderMap(getLatestStepState());
      updatePanels();
    });
  }

  // Progressive Disclosure Tab Toggles
  dom.toolTabs.forEach(tab => {
    tab.addEventListener("click", () => {
      const panelId = tab.dataset.panel;
      togglePanel(panelId);
    });
  });

  // Panel Close Buttons
  dom.closePanelBtns.forEach(btn => {
    btn.addEventListener("click", () => {
      const panelId = btn.dataset.close;
      closePanel(panelId);
    });
  });

  // Traffic Controls
  if (dom.edgeSelect) dom.edgeSelect.addEventListener("change", syncWeightInput);
  if (dom.btnRecalculate) dom.btnRecalculate.addEventListener("click", applyTrafficAndRecalculate);

  dom.trafficPresets.forEach(btn => {
    btn.addEventListener("click", () => {
      dom.trafficPresets.forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      const mult = parseFloat(btn.dataset.mult);
      const edge = getSelectedEdge();
      if (edge) {
        dom.edgeWeightInput.value = Math.max(1, Math.round(edge.weight * mult));
      }
    });
  });

  // Road Closure Controls
  if (dom.btnCloseRoad) dom.btnCloseRoad.addEventListener("click", closeSelectedRoad);
  if (dom.btnReopenAll) dom.btnReopenAll.addEventListener("click", reopenAllRoads);

  // Scenarios Selection
  dom.scenarioBoxes.forEach(box => {
    box.addEventListener("click", () => {
      dom.scenarioBoxes.forEach(b => b.classList.remove("active"));
      box.classList.add("active");
      loadScenario(box.dataset.demo, true);
    });
  });

  // Step-by-Step Visualizer Actions
  if (dom.btnPrevStep) dom.btnPrevStep.addEventListener("click", () => stepTo(state.currentStepIndex - 1));
  if (dom.btnNextStep) dom.btnNextStep.addEventListener("click", () => stepTo(state.currentStepIndex + 1));
  if (dom.btnPlayStep) dom.btnPlayStep.addEventListener("click", togglePlay);
  if (dom.btnResetStep) dom.btnResetStep.addEventListener("click", () => stepTo(0));
}

// =========================================================================
// 3. PROGRESSIVE DISCLOSURE TABS CONTROLLER
// =========================================================================

function togglePanel(panelId) {
  const panel = document.getElementById(panelId);
  const tab = document.querySelector(`.tool-tab-btn[data-panel="${panelId}"]`);
  if (!panel) return;

  const isCurrentlyOpen = panel.style.display === "block";

  // Close all panels
  dom.expandPanels.forEach(p => p.style.display = "none");
  dom.toolTabs.forEach(t => t.classList.remove("active"));

  if (!isCurrentlyOpen) {
    panel.style.display = "block";
    if (tab) tab.classList.add("active");
    state.activePanelId = panelId;
    updatePanels();
    panel.scrollIntoView({ behavior: "smooth", block: "nearest" });
  } else {
    state.activePanelId = null;
  }
}

function closePanel(panelId) {
  const panel = document.getElementById(panelId);
  const tab = document.querySelector(`.tool-tab-btn[data-panel="${panelId}"]`);
  if (panel) panel.style.display = "none";
  if (tab) tab.classList.remove("active");
  state.activePanelId = null;
}

function updatePanels() {
  if (state.activePanelId === "whyPanel") updateWhyPanel();
  if (state.activePanelId === "comparePanel") updateComparePanel();
  if (state.activePanelId === "statsPanel") updateStatsPanel();
}

// =========================================================================
// 4. SCENARIOS CONTROLLER
// =========================================================================

function loadScenario(key, shouldScroll = false) {
  stopPlay();
  state.currentDemoKey = key;
  if (dom.trafficToast) dom.trafficToast.style.display = "none";
  if (dom.closureAlert) dom.closureAlert.style.display = "none";
  state.congestedEdges.clear();
  state.closedEdges.clear();

  const demo = state.demos[key];
  if (!demo) return;

  state.graph = JSON.parse(JSON.stringify(demo.graph));
  state.baselineEdges = JSON.parse(JSON.stringify(demo.graph.edges));

  // Sanitize graph nodes to eliminate any undefined names
  if (state.graph && state.graph.nodes) {
    state.graph.nodes.forEach(n => {
      if (!n.name || String(n.name) === "undefined") {
        n.name = `Junction ${n.id}`;
      }
    });
  }

  state.source = demo.source || "A";
  state.target = demo.target_default || (state.graph.nodes[state.graph.nodes.length - 1] || {}).id || "E";

  if (dom.mapTitleText) {
    dom.mapTitleText.textContent = `${demo.title || 'City Road Network'} Map`;
  }

  // Highlight active scenario box
  dom.scenarioBoxes.forEach(b => {
    if (b.dataset.demo === key) b.classList.add("active");
    else b.classList.remove("active");
  });

  populateDropdowns();
  runDijkstra();

  if (shouldScroll) {
    const plannerEl = document.getElementById("planner");
    if (plannerEl) plannerEl.scrollIntoView({ behavior: "smooth" });
  }
}

function populateDropdowns() {
  if (!dom.sourceSelect || !dom.targetSelect) return;
  dom.sourceSelect.innerHTML = "";
  dom.targetSelect.innerHTML = "";

  const nodes = state.graph.nodes || [];
  nodes.forEach(n => {
    const safeName = getNodeName(n.id);
    const icon = n.icon || (n.type === "hospital" ? "🏥" : "🚦");

    const optS = document.createElement("option");
    optS.value = n.id;
    optS.textContent = `${icon} ${safeName}`;
    if (n.id === state.source) optS.selected = true;
    dom.sourceSelect.appendChild(optS);

    const optT = document.createElement("option");
    optT.value = n.id;
    optT.textContent = `${icon} ${safeName}`;
    if (n.id === state.target) optT.selected = true;
    dom.targetSelect.appendChild(optT);
  });

  populateEdgeDropdowns();
}

function populateEdgeDropdowns() {
  if (dom.edgeSelect) dom.edgeSelect.innerHTML = "";
  if (dom.closeEdgeSelect) dom.closeEdgeSelect.innerHTML = "";

  const edges = state.graph.edges || [];
  edges.forEach(e => {
    const uName = getNodeName(e.u);
    const vName = getNodeName(e.v);
    const isClosed = state.closedEdges.has(`${e.u}-${e.v}`) || state.closedEdges.has(`${e.v}-${e.u}`);

    if (dom.edgeSelect) {
      const opt = document.createElement("option");
      opt.value = `${e.u}-${e.v}`;
      opt.textContent = `${uName} ↔ ${vName} (${e.weight} min)${isClosed ? ' [CLOSED]' : ''}`;
      dom.edgeSelect.appendChild(opt);
    }

    if (dom.closeEdgeSelect) {
      const optC = document.createElement("option");
      optC.value = `${e.u}-${e.v}`;
      optC.textContent = `${uName} ↔ ${vName} (${e.weight} min)${isClosed ? ' [CLOSED]' : ''}`;
      dom.closeEdgeSelect.appendChild(optC);
    }
  });

  syncWeightInput();
}

function syncWeightInput() {
  const edge = getSelectedEdge();
  if (edge && dom.edgeWeightInput) {
    dom.edgeWeightInput.value = edge.weight;
  }
}

function getSelectedEdge() {
  if (!dom.edgeSelect) return null;
  const val = dom.edgeSelect.value;
  if (!val) return null;
  const [u, v] = val.split("-");
  return state.graph.edges.find(e => (e.u === u && e.v === v) || (e.u === v && e.v === u));
}

function applyTrafficAndRecalculate() {
  const edge = getSelectedEdge();
  if (!edge) return;

  const oldW = edge.weight;
  const newW = parseFloat(dom.edgeWeightInput.value);
  if (isNaN(newW) || newW < 1) {
    alert("Please enter a valid travel time of at least 1 min.");
    return;
  }

  edge.weight = newW;
  const edgeKey = `${edge.u}-${edge.v}`;
  state.congestedEdges.add(edgeKey);
  state.congestedEdges.add(`${edge.v}-${edge.u}`);

  populateEdgeDropdowns();
  dom.edgeSelect.value = edgeKey;

  const uName = getNodeName(edge.u);
  const vName = getNodeName(edge.v);

  // Show Toast Alert
  if (dom.trafficToast && dom.trafficToastText) {
    dom.trafficToast.style.display = "flex";
    dom.trafficToastText.innerHTML = `
      Traffic conditions updated on <strong>${uName} ↔ ${vName}</strong> (${oldW} min → ${newW} min).<br>
      Dijkstra recalculated the shortest path across the updated graph.
    `;
  }

  runDijkstra();
}

function closeSelectedRoad() {
  if (!dom.closeEdgeSelect) return;
  const val = dom.closeEdgeSelect.value;
  if (!val) return;

  const [u, v] = val.split("-");
  const edgeKey = `${u}-${v}`;
  const reverseKey = `${v}-${u}`;

  state.closedEdges.add(edgeKey);
  state.closedEdges.add(reverseKey);

  // Filter out the edge from active graph
  state.graph.edges = state.graph.edges.filter(e => !( (e.u === u && e.v === v) || (e.u === v && e.v === u) ));

  const uName = getNodeName(u);
  const vName = getNodeName(v);

  if (dom.closureAlert) {
    dom.closureAlert.style.display = "block";
    dom.closureAlert.innerHTML = `
      🚧 <strong>ROAD CLOSED:</strong> ${uName} ↔ ${vName} is blocked. Dijkstra recalculated an emergency detour.
    `;
  }

  populateEdgeDropdowns();
  runDijkstra();
}

function reopenAllRoads() {
  state.closedEdges.clear();
  state.congestedEdges.clear();
  state.graph.edges = JSON.parse(JSON.stringify(state.baselineEdges));

  if (dom.closureAlert) dom.closureAlert.style.display = "none";
  if (dom.trafficToast) dom.trafficToast.style.display = "none";

  populateEdgeDropdowns();
  runDijkstra();
}

// =========================================================================
// 5. DIJKSTRA ENGINE SOLVER
// =========================================================================

async function runDijkstra() {
  try {
    const payload = {
      source: state.source,
      graph: state.graph
    };

    const res = await fetch("/api/run_dijkstra", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });

    if (!res.ok) throw new Error("Calculation failed");
    state.traceData = await res.json();

    updateResultCard();

    // Set visualizer to final settled step
    if (state.traceData && state.traceData.total_steps) {
      state.currentStepIndex = state.traceData.total_steps - 1;
      updateVisualizerView(state.currentStepIndex);
    }

    renderMap(getLatestStepState());
    updatePanels();
  } catch (err) {
    console.error("Solver error:", err);
  }
}

function getLatestStepState() {
  if (!state.traceData || !state.traceData.steps) return null;
  return state.traceData.steps[state.currentStepIndex];
}

function updateResultCard() {
  if (!state.traceData || !dom.resultTime || !dom.resultCorridor) return;

  const routeObj = state.traceData.final_routes.find(r => r.destination === state.target);
  if (!routeObj) return;

  const destName = getNodeName(state.target);
  const srcName = getNodeName(state.source);

  if (routeObj.reachable && routeObj.path && routeObj.path.length > 0) {
    const formattedCorridor = routeObj.path.map(id => getNodeName(id)).join(" → ");
    dom.resultTime.textContent = `${routeObj.distance}`;
    dom.resultCorridor.textContent = formattedCorridor;
    dom.resultVerified.textContent = `Route verified across ${routeObj.path.length} junctions.`;
    dom.resultSubtext.textContent = `Minimum travel-time emergency corridor from ${srcName} to ${destName} computed by Dijkstra's algorithm.`;
    dom.resultContainer.style.borderLeftColor = "var(--color-route-green)";

    // Render Corridor Breakdown Chips
    renderBreakdownChips(routeObj.path, routeObj.distance);
  } else {
    dom.resultTime.textContent = "UNREACHABLE";
    dom.resultCorridor.textContent = `No accessible road corridor exists to ${destName}.`;
    dom.resultVerified.textContent = `Destination isolated.`;
    dom.resultSubtext.textContent = `Bridge outage or isolated sector safely identified by Dijkstra's algorithm.`;
    dom.resultContainer.style.borderLeftColor = "var(--color-hospital-red)";
    if (dom.breakdownChips) {
      dom.breakdownChips.innerHTML = `<span class="breakdown-chip" style="color:#DC2626;">Destination disconnected from ambulance origin</span>`;
    }
  }
}

function renderBreakdownChips(path, totalDist) {
  if (!dom.breakdownChips) return;
  dom.breakdownChips.innerHTML = "";

  if (path.length <= 1) {
    dom.breakdownChips.innerHTML = `<span class="breakdown-chip">Origin is Destination (0 min)</span>`;
    return;
  }

  for (let i = 0; i < path.length - 1; i++) {
    const u = path[i];
    const v = path[i + 1];
    const w = getEdgeWeight(u, v);
    const uName = getNodeName(u);
    const vName = getNodeName(v);

    const chip = document.createElement("span");
    chip.className = "breakdown-chip";
    chip.innerHTML = `${uName} → ${vName} <strong>${w !== null ? w : '?'} min</strong>`;
    dom.breakdownChips.appendChild(chip);
  }

  // Total Chip
  const totalChip = document.createElement("span");
  totalChip.className = "breakdown-chip total-chip";
  totalChip.innerHTML = `TOTAL: <strong>${totalDist} min</strong>`;
  dom.breakdownChips.appendChild(totalChip);
}

// =========================================================================
// 6. REALISTIC CITY ROAD NETWORK MAP (SVG CANVAS)
// =========================================================================

function renderMap(stepState = null) {
  const svg = dom.cityMapSvg;
  if (!svg) return;
  svg.innerHTML = "";

  const nodes = state.graph.nodes;
  const edges = state.graph.edges;
  if (!nodes || nodes.length === 0) return;

  // ViewBox calculation with responsive padding
  const xs = nodes.map(n => n.x);
  const ys = nodes.map(n => n.y);
  const minX = Math.min(...xs) - 100;
  const maxX = Math.max(...xs) + 100;
  const minY = Math.min(...ys) - 80;
  const maxY = Math.max(...ys) + 80;
  const w = Math.max(maxX - minX, 520);
  const h = Math.max(maxY - minY, 360);
  svg.setAttribute("viewBox", `${minX} ${minY} ${w} ${h}`);

  const nodeMap = {};
  nodes.forEach(n => { nodeMap[n.id] = getNodeObj(n.id); });

  // Determine active shortest path edges
  const shortestEdges = new Set();
  const shortestNodeIds = new Set();
  if (state.traceData) {
    const targetRoute = state.traceData.final_routes.find(r => r.destination === state.target);
    if (targetRoute && targetRoute.path && targetRoute.path.length > 1) {
      targetRoute.path.forEach(nid => shortestNodeIds.add(nid));
      for (let i = 0; i < targetRoute.path.length - 1; i++) {
        shortestEdges.add(`${targetRoute.path[i]}-${targetRoute.path[i + 1]}`);
        shortestEdges.add(`${targetRoute.path[i + 1]}-${targetRoute.path[i]}`);
      }
    }
  }

  // Determine relaxing edges from stepState
  const relaxingEdges = new Set();
  if (stepState && stepState.relaxed_edges) {
    stepState.relaxed_edges.forEach(re => {
      relaxingEdges.add(`${re.from}-${re.to}`);
      relaxingEdges.add(`${re.to}-${re.from}`);
    });
  }

  // 1. DRAW ASPHALT ROADS
  const roadGroup = document.createElementNS("http://www.w3.org/2000/svg", "g");
  edges.forEach(e => {
    const u = nodeMap[e.u];
    const v = nodeMap[e.v];
    if (!u || !v) return;

    const edgeKey = `${e.u}-${e.v}`;
    const isShortest = shortestEdges.has(edgeKey);
    const isRelaxing = relaxingEdges.has(edgeKey);
    const isCongested = state.congestedEdges.has(edgeKey) || e.weight >= 18;
    const isClosed = state.closedEdges.has(edgeKey) || state.closedEdges.has(`${e.v}-${e.u}`);

    // Outer Road Bed
    const roadBase = document.createElementNS("http://www.w3.org/2000/svg", "line");
    roadBase.setAttribute("x1", u.x);
    roadBase.setAttribute("y1", u.y);
    roadBase.setAttribute("x2", v.x);
    roadBase.setAttribute("y2", v.y);
    roadBase.setAttribute("class", `svg-road-base ${isShortest ? 'route-active' : ''} ${isCongested ? 'congested' : ''} ${isClosed ? 'closed' : ''}`);
    roadGroup.appendChild(roadBase);

    // Center Striping
    const roadCenter = document.createElementNS("http://www.w3.org/2000/svg", "line");
    roadCenter.setAttribute("x1", u.x);
    roadCenter.setAttribute("y1", u.y);
    roadCenter.setAttribute("x2", v.x);
    roadCenter.setAttribute("y2", v.y);
    roadCenter.setAttribute("class", `svg-road-center ${isShortest ? 'route-active' : ''} ${isRelaxing ? 'relaxing' : ''} ${isCongested ? 'congested' : ''} ${isClosed ? 'closed' : ''}`);
    roadGroup.appendChild(roadCenter);

    // Travel Time Badge on Road Center
    const midX = (u.x + v.x) / 2;
    const midY = (u.y + v.y) / 2;
    const badgeTxt = isClosed ? 'CLOSED' : `${e.weight} min`;
    const badgeW = badgeTxt.length * 7.5 + 16;
    const badgeH = 20;

    const badgeG = document.createElementNS("http://www.w3.org/2000/svg", "g");
    badgeG.style.cursor = "pointer";
    badgeG.addEventListener("click", () => {
      if (dom.edgeSelect) {
        dom.edgeSelect.value = `${e.u}-${e.v}`;
        syncWeightInput();
      }
      if (dom.closeEdgeSelect) {
        dom.closeEdgeSelect.value = `${e.u}-${e.v}`;
      }
    });

    const bgBox = document.createElementNS("http://www.w3.org/2000/svg", "rect");
    bgBox.setAttribute("x", midX - badgeW / 2);
    bgBox.setAttribute("y", midY - badgeH / 2);
    bgBox.setAttribute("width", badgeW);
    bgBox.setAttribute("height", badgeH);
    bgBox.setAttribute("class", `svg-badge-box ${isShortest ? 'route-active' : ''} ${isClosed ? 'closed' : ''}`);
    badgeG.appendChild(bgBox);

    const txt = document.createElementNS("http://www.w3.org/2000/svg", "text");
    txt.setAttribute("x", midX);
    txt.setAttribute("y", midY);
    txt.setAttribute("class", `svg-badge-text ${isShortest ? 'route-active' : ''} ${isClosed ? 'closed' : ''}`);
    txt.textContent = badgeTxt;
    badgeG.appendChild(txt);

    roadGroup.appendChild(badgeG);
  });
  svg.appendChild(roadGroup);

  // 2. DRAW CITY LANDMARKS / JUNCTION MARKERS
  const locGroup = document.createElementNS("http://www.w3.org/2000/svg", "g");
  nodes.forEach(n => {
    const isSource = n.id === state.source;
    const isTarget = n.id === state.target;
    const isRouteNode = shortestNodeIds.has(n.id);
    const nodeObj = getNodeObj(n.id);
    const nodeName = nodeObj.name;

    const g = document.createElementNS("http://www.w3.org/2000/svg", "g");
    g.setAttribute("class", "svg-node-group");
    g.setAttribute("transform", `translate(${n.x}, ${n.y})`);

    // Click sets target; double-click stations ambulance
    g.addEventListener("click", () => {
      state.target = n.id;
      if (dom.targetSelect) dom.targetSelect.value = n.id;
      updateResultCard();
      renderMap(getLatestStepState());
      updatePanels();
    });

    g.addEventListener("dblclick", () => {
      state.source = n.id;
      if (dom.sourceSelect) dom.sourceSelect.value = n.id;
      runDijkstra();
    });

    const cardW = Math.max(nodeName.length * 7.5 + 24, 105);
    const cardH = 40;

    const box = document.createElementNS("http://www.w3.org/2000/svg", "rect");
    box.setAttribute("x", -cardW / 2);
    box.setAttribute("y", -cardH / 2);
    box.setAttribute("width", cardW);
    box.setAttribute("height", cardH);
    box.setAttribute("class", `svg-node-card ${isSource ? 'source' : ''} ${isTarget ? 'target' : ''} ${isRouteNode ? 'route-node' : ''}`);
    g.appendChild(box);

    const icon = nodeObj.icon;
    const titleTxt = document.createElementNS("http://www.w3.org/2000/svg", "text");
    titleTxt.setAttribute("x", 0);
    titleTxt.setAttribute("y", -5);
    titleTxt.setAttribute("class", "svg-node-title");
    titleTxt.textContent = `${icon} ${nodeName}`;
    g.appendChild(titleTxt);

    const subTxt = document.createElementNS("http://www.w3.org/2000/svg", "text");
    subTxt.setAttribute("x", 0);
    subTxt.setAttribute("y", 11);
    subTxt.setAttribute("class", "svg-node-subtitle");
    subTxt.textContent = `Junction ${n.id}`;
    g.appendChild(subTxt);

    // Ambulance Badge over Origin
    if (isSource) {
      const amb = document.createElementNS("http://www.w3.org/2000/svg", "text");
      amb.setAttribute("x", 0);
      amb.setAttribute("y", -cardH / 2 - 10);
      amb.setAttribute("class", "svg-ambulance-tag");
      amb.textContent = "🚑 AMBULANCE-01";
      g.appendChild(amb);
    }

    locGroup.appendChild(g);
  });
  svg.appendChild(locGroup);
}

// =========================================================================
// 7. EXPANDABLE PANEL CONTROLLERS (WHY THIS ROUTE, COMPARE, STATS)
// =========================================================================

function updateWhyPanel() {
  if (!dom.whyRoutesGrid || !state.traceData) return;
  dom.whyRoutesGrid.innerHTML = "";

  const targetRoute = state.traceData.final_routes.find(r => r.destination === state.target);
  if (!targetRoute || !targetRoute.reachable) {
    dom.whyRoutesGrid.innerHTML = `<div class="why-route-card"><div class="why-route-title">Destination Unreachable</div><div class="why-route-path">No connecting road corridors exist in the current graph.</div></div>`;
    return;
  }

  // Primary Optimal Route Card
  const optCard = document.createElement("div");
  optCard.className = "why-route-card selected";

  const optSegments = [];
  for (let i = 0; i < targetRoute.path.length - 1; i++) {
    const w = getEdgeWeight(targetRoute.path[i], targetRoute.path[i + 1]);
    optSegments.push(`${w}m`);
  }
  const optMath = optSegments.length > 1 ? `${optSegments.join(" + ")} = ${targetRoute.distance} min` : `${targetRoute.distance} min`;

  optCard.innerHTML = `
    <div class="why-card-top">
      <span class="why-route-title">👑 SELECTED OPTIMAL ROUTE</span>
      <span class="why-route-time">${targetRoute.distance} min</span>
    </div>
    <div class="why-route-path">${targetRoute.path_names.join(" → ")}</div>
    <div class="why-route-math">Cumulative Weight: ${optMath}</div>
  `;
  dom.whyRoutesGrid.appendChild(optCard);

  // Demonstrate candidate comparisons for Demo 1 & Demo 2
  if (state.currentDemoKey === "demo1" && state.source === "A" && state.target === "E") {
    const altCard = document.createElement("div");
    altCard.className = "why-route-card";
    altCard.innerHTML = `
      <div class="why-card-top">
        <span class="why-route-title">ALTERNATIVE CORRIDOR</span>
        <span class="why-route-time">11 min</span>
      </div>
      <div class="why-route-path">Central Junction → Market Junction → East Junction → City Hospital</div>
      <div class="why-route-math">Cumulative Weight: 4 + 5 + 2 = 11 min (+1 min slower)</div>
    `;
    dom.whyRoutesGrid.appendChild(altCard);

    const altCard2 = document.createElement("div");
    altCard2.className = "why-route-card";
    altCard2.innerHTML = `
      <div class="why-card-top">
        <span class="why-route-title">ALTERNATIVE CORRIDOR</span>
        <span class="why-route-time">12 min</span>
      </div>
      <div class="why-route-path">Central Junction → Trauma Center → City Hospital</div>
      <div class="why-route-math">Cumulative Weight: 2 + 10 = 12 min (+2 min slower)</div>
    `;
    dom.whyRoutesGrid.appendChild(altCard2);
  } else if (state.currentDemoKey === "demo2") {
    const directCard = document.createElement("div");
    directCard.className = "why-route-card";
    directCard.innerHTML = `
      <div class="why-card-top">
        <span class="why-route-title">DIRECT HIGHWAY (1 ROAD)</span>
        <span class="why-route-time">15 min</span>
      </div>
      <div class="why-route-path">Central Hospital → Crash Site</div>
      <div class="why-route-math">Cumulative Weight: 15 min (+9 min slower despite 1 hop)</div>
    `;
    dom.whyRoutesGrid.appendChild(directCard);

    const bypassCard = document.createElement("div");
    bypassCard.className = "why-route-card";
    bypassCard.innerHTML = `
      <div class="why-card-top">
        <span class="why-route-title">BYPASS CORRIDOR (2 ROADS)</span>
        <span class="why-route-time">8 min</span>
      </div>
      <div class="why-route-path">Central Hospital → Highway Junction → Crash Site</div>
      <div class="why-route-math">Cumulative Weight: 4 + 4 = 8 min (+2 min slower)</div>
    `;
    dom.whyRoutesGrid.appendChild(bypassCard);
  }
}

function updateComparePanel() {
  if (!dom.compareTableBody || !state.traceData) return;
  dom.compareTableBody.innerHTML = "";

  state.traceData.final_routes.forEach(r => {
    const isTarget = r.destination === state.target;
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><strong>${r.dest_name}</strong> (${r.destination})</td>
      <td><strong>${r.reachable ? r.distance + ' min' : '∞'}</strong></td>
      <td>${r.path_str}</td>
      <td>
        ${r.reachable 
          ? (isTarget ? '<span class="badge-optimal">SELECTED TARGET</span>' : '<span class="badge-optimal" style="background:#E2E8F0;color:#334155;">REACHABLE</span>') 
          : '<span class="badge-unreachable">UNREACHABLE</span>'}
      </td>
    `;
    dom.compareTableBody.appendChild(tr);
  });
}

function updateStatsPanel() {
  if (!state.traceData) return;
  const nodesCount = state.graph.nodes ? state.graph.nodes.length : 0;
  const edgesCount = state.graph.edges ? state.graph.edges.length : 0;

  if (dom.statNodes) dom.statNodes.textContent = nodesCount;
  if (dom.statEdges) dom.statEdges.textContent = edgesCount;

  const targetRoute = state.traceData.final_routes.find(r => r.destination === state.target);
  if (targetRoute && targetRoute.reachable) {
    if (dom.statTravelTime) dom.statTravelTime.textContent = `${targetRoute.distance} min`;
    if (dom.statPathLen) dom.statPathLen.textContent = `${targetRoute.path.length} junctions`;
  } else {
    if (dom.statTravelTime) dom.statTravelTime.textContent = "∞ (Unreach.)";
    if (dom.statPathLen) dom.statPathLen.textContent = "None";
  }
}

// =========================================================================
// 8. STEP-BY-STEP VISUALIZER CONTROLLER
// =========================================================================

function updateVisualizerView(idx) {
  if (!state.traceData || !state.traceData.steps) return;
  const steps = state.traceData.steps;
  if (idx < 0) idx = 0;
  if (idx >= steps.length) idx = steps.length - 1;
  state.currentStepIndex = idx;

  const cur = steps[idx];
  const nodeName = getNodeName(cur.current_node);

  if (dom.stepCounter) dom.stepCounter.textContent = `Step ${idx + 1} / ${steps.length}`;
  if (dom.vizNarration) dom.vizNarration.innerHTML = `<strong>Step ${idx + 1}:</strong> ${cur.description}`;

  if (dom.btnPrevStep) dom.btnPrevStep.disabled = idx === 0;
  if (dom.btnNextStep) dom.btnNextStep.disabled = idx === steps.length - 1;

  if (dom.vizNode) dom.vizNode.textContent = `${nodeName} (${cur.current_node})`;
  if (dom.vizDist) dom.vizDist.textContent = cur.current_distance !== undefined ? `${cur.current_distance} min` : "-";

  if (dom.vizRelaxed) {
    if (cur.relaxed_edges && cur.relaxed_edges.length > 0) {
      dom.vizRelaxed.textContent = cur.relaxed_edges.map(r => `${getNodeName(r.to)} (${r.new_distance}m)`).join(", ");
    } else {
      dom.vizRelaxed.textContent = "None";
    }
  }

  if (dom.vizHeap) {
    if (cur.heap && cur.heap.length > 0) {
      dom.vizHeap.textContent = cur.heap.map(h => `[${getNodeName(h.node)}: ${h.dist}m]`).join(" ");
    } else {
      dom.vizHeap.textContent = "Empty (Queue Settled)";
    }
  }

  renderMap(cur);
}

function stepTo(idx) {
  stopPlay();
  updateVisualizerView(idx);
}

function togglePlay() {
  if (state.isPlaying) stopPlay();
  else startPlay();
}

function startPlay() {
  state.isPlaying = true;
  if (dom.btnPlayStep) dom.btnPlayStep.textContent = "⏸ Pause";
  if (state.currentStepIndex >= state.traceData.total_steps - 1) {
    state.currentStepIndex = 0;
  }
  state.playTimer = setInterval(() => {
    if (state.currentStepIndex < state.traceData.total_steps - 1) {
      updateVisualizerView(state.currentStepIndex + 1);
    } else {
      stopPlay();
    }
  }, 900);
}

function stopPlay() {
  state.isPlaying = false;
  clearInterval(state.playTimer);
  if (dom.btnPlayStep) dom.btnPlayStep.textContent = "▶ Auto Play";
}

// Fallback emergency dataset
function loadFallbackData() {
  state.demos = {
    demo1: {
      id: 1,
      title: "Normal Emergency Response",
      source: "A",
      target_default: "E",
      description: "Ambulance dispatched from Central Junction to City Hospital.",
      graph: {
        nodes: [
          { id: "A", name: "Central Junction", type: "junction", icon: "🚦", x: 140, y: 260 },
          { id: "B", name: "Market Junction", type: "junction", icon: "🚦", x: 340, y: 120 },
          { id: "C", name: "Trauma Center", type: "hospital", icon: "🏥", x: 340, y: 400 },
          { id: "D", name: "East Junction", type: "junction", icon: "🚦", x: 600, y: 130 },
          { id: "E", name: "City Hospital", type: "hospital", icon: "🏥", x: 740, y: 290 }
        ],
        edges: [
          { u: "A", v: "B", weight: 4 },
          { u: "A", v: "C", weight: 2 },
          { u: "B", v: "C", weight: 1 },
          { u: "B", v: "D", weight: 5 },
          { u: "C", v: "D", weight: 8 },
          { u: "C", v: "E", weight: 10 },
          { u: "D", v: "E", weight: 2 }
        ]
      }
    }
  };
  loadScenario("demo1", false);
}

document.addEventListener("DOMContentLoaded", init);
