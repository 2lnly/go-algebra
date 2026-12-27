"use strict";

const $ = id => document.getElementById(id);
const columns = "ABCDEFGHJKLMNOPQRSTUVWXYZ";
const color = { X: "Black", O: "White", ".": "Empty" };
const rules = {
  "miai-connect": "Two ways to connect",
  "miai-split": "Two ways to make eyes",
  "miai-separator": "Seal two smaller pockets",
  "three-gates": "Three gates protect two eyes",
  "four-gates": "Connect the pair and make two eyes",
  "strip-life": "Force an eye along the edge",
  "diagonal-life": "Connect across the diagonal",
  "flank-life": "Connect along the side",
  "bridge-life": "Bridge two adjacent centers",
  "rectangle-life": "Two eyes inside a rectangle",
  "rectangle-response": "Make two eyes after an invasion",
  "three-sides": "Build two eyes along three sides",
  "pair-life": "Match liberties to protect two eyes",
  "split-eyespace": "Split the eyespace",
  "connect-to-life": "Connect to a living chain",
  "extend-eye": "Extend the eye",
  "capture-to-live": "Capture to live",
  "join-chains": "Join two chains",
  "last-liberty": "Fill the last liberty",
  "star-nakade": "Take the center",
  "finish-nakade": "Finish the invasion",
  "bulky-nakade": "Occupy the hub",
  "cover-nakade": "Connect the invaders",
  "small-nakade": "Fill the small eye",
  "square-nakade": "Invade the square",
  "liberty-race": "Count the outside liberties",
  "shared-liberties": "Close the exits",
  "sweep-wall": "Advance the living wall",
  "sweep-race": "Win the outside liberty race",
  "anchor-wall": "Make eyes inside the enclosure",
  "pair-wall": "Secure one point per pair",
  "pair-pocket": "Pair the routes and close one small eye",
  "pair-race": "Secure the routes before the wall falls",
  "private-eye": "Keep a private eye",
  "pair-private": "Protect the invasion with paired routes",
};
let puzzle, examples, report, tool = "target", choice = 0, preview = false, revision = 0;
let dialogSession = 0;
let pocket = null;
let pairPoint = null;
let gate = null;
let neighbor = null;
let stripIndex = 0, stripStep = 1;
let linkIndex = 0;
let diagonalIndex = 0;
const undo = [];

async function request(path, data) {
  const options = data ? {
    method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(data)
  } : {};
  const res = await fetch("/api/" + path, options);
  if (!res.ok) throw new Error((await res.json()).error || "Request failed.");
  return path === "sgf" ? res.text() : res.json();
}

function position() {
  const {rows, target, turn, ko} = puzzle;
  return {rows, target, turn, ko};
}

function setText(id, text) {
  $(id).textContent = text;
  $(id).hidden = !text;
}

function node(tag, text, className) {
  const el = document.createElement(tag);
  if (text) el.textContent = text;
  if (className) el.className = className;
  return el;
}

function press(el, active) {
  el.setAttribute("aria-pressed", String(active));
}

function coord(r, c) {
  return columns[c] + (puzzle.rows.length - r);
}

function index(name) {
  return [puzzle.rows.length - Number(name.slice(1)), columns.indexOf(name[0])];
}

// Restrict a table by one point supplied by the reader. No stones are played.
function planRows(plan, attack) {
  const keep = (table, required) => Object.fromEntries(Object.entries(table)
    .map(([p, options]) => [p, options.filter(q => q !== attack)])
    .filter(([p, options]) => p !== attack && options.length >= required));
  if (plan.finishes) return {...plan, finishes:keep(plan.finishes, 3)};
  const anchors = Object.fromEntries(Object.entries(plan.anchors)
    .map(([p, table]) => [p, keep(table, 4)])
    .filter(([p, table]) => p !== attack && Object.keys(table).length >= 3));
  return {...plan, anchors};
}

function selectedPlan() {
  const plan = report?.defense_plans?.[choice];
  return plan ? planRows(plan, $("interference").value) : null;
}

function selectedSector() {
  const options = report?.rectangle_defense?.sectors;
  if (!options) return null;
  const sector = options[choice];
  const zone = new Set();
  if (sector) {
    const [r, c] = index(sector.from), [y, x] = index(sector.to);
    for (let i = Math.min(r, y); i <= Math.max(r, y); i++)
      for (let j = Math.min(c, x); j <= Math.max(c, x); j++)
        if (puzzle.rows[i][j] === ".") zone.add(coord(i, j));
  }
  return {zone, ...(sector || options[0])};
}

function draw() {
  const board = $("board");
  const move = report?.moves[choice]?.move;
  const view = preview ? report.previews[choice] : null;
  const rows = view?.rows || puzzle.rows;
  const n = rows.length;
  const pocketMap = view?.pockets;
  const strip = view && report.moves[choice].strips?.[stripIndex];
  const diagonal = view?.diagonal;
  const flank = view?.flank?.routes[diagonalIndex];
  const connection = diagonal && Object.keys(diagonal.anchors)[diagonalIndex];
  const rectangle = view?.rectangle;
  const length = Number($("length").value);
  const ring = rectangle && $("show-ring").checked ? new Set(view.required) : null;
  const prefix = rectangle?.slice(0, length);
  const sector = selectedSector();
  const links = report?.eye_pairs || (view && report.moves[choice].eye_pairs);
  const endpoints = new Set(links ? links.flat() : []);
  const edge = new Set(prefix?.map(row => row[0]));
  const backing = new Set(prefix?.map(row => row[1]));
  const plan = selectedPlan();
  const anchors = plan?.anchors || (view && report.moves[choice].anchors);
  if (!anchors?.[neighbor]) neighbor = null;
  const defense = report?.reply_certificate;
  const finishMap = defense || (neighbor ? anchors[neighbor] : plan?.finishes || (view && report.moves[choice].finishes));
  if (!finishMap?.[gate]) gate = null;
  const finishes = new Set(gate ? finishMap[gate] : []);
  const pairs = report?.moves[choice]?.pairs || report?.capture_certificate?.pairs;
  if (!pairs?.[pairPoint]) pairPoint = null;
  if (!pocketMap || !pocketMap[pocket]) pocket = null;
  const eyes = new Set((pocket ? pocketMap[pocket] : view?.eyes)?.flat());
  const sweep = new Set(view && ["sweep-wall", "anchor-wall", "sweep-race"].includes(report.moves[choice].rule)
    ? report.moves[choice].eyespace : []);
  const responses = new Set(defense ? Object.keys(defense) : anchors ? Object.keys(neighbor ? finishMap : anchors)
    : plan ? Object.keys(plan.finishes) :
    view && (report.status === "PROVEN_MIAI_MOVE" || finishMap) ? report.moves[choice].eyespace : []);
  const active = document.activeElement;
  const focus = active?.classList.contains("point") ? active.dataset.coord : null;
  board.style.setProperty("--n", n);
  board.replaceChildren();
  for (let i = 0; i < n; i++) {
    const offset = (4.8 + 90.4 * (i + .5) / n) + "%";
    for (const edge of ["2%", "98%"]) {
      for (const [text, left, top] of [[columns[i], offset, edge], [n-i, edge, offset]]) {
        const label = node("span", text, "coord");
        label.setAttribute("aria-hidden", "true");
        Object.assign(label.style, {left, top});
        board.append(label);
      }
    }
  }
  const points = [];
  for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) {
    const name = coord(r, c);
    const cell = rows[r][c];
    const button = node("button", "", "point");
    if (plan?.blocked_by.includes(name)) button.classList.add("blocker");
    button.dataset.coord = name;
    if (cell !== ".") button.append(node("span", "", "stone " + cell));
    let mark = "";
    if (flank?.anchor === name) mark = "potential";
    else if (flank?.first.includes(name)) mark = "finish";
    else if (flank?.second.includes(name)) mark = "response";
    else if (diagonal?.reserve.includes(name)) mark = "response";
    else if (name === diagonal?.opposite) mark = "enclosure";
    else if (name === connection) mark = "potential";
    else if (diagonal?.anchors[connection].includes(name)) mark = "finish";
    else if (links?.[linkIndex]?.includes(name)) mark = "selected-response";
    else if (endpoints.has(name)) mark = "ring-point";
    else if (name === plan?.response || name === sector?.response) mark = "potential";
    else if (sector?.zone.has(name)) mark = "zone";
    else if (name === neighbor) mark = "neighbor";
    else if (name === pocket || name === gate) mark = "selected-response";
    else if (finishes.has(name)) mark = "finish";
    else if (name === pairPoint) mark = "enclosure";
    else if (pairPoint && pairs[pairPoint].includes(name)) mark = "response";
    else if (pocket && eyes.has(name)) mark = "potential";
    else if (!gate && responses.has(name)) mark = "response";
    else if (view?.captured.includes(name)) mark = "removed";
    else if (name === puzzle.target) mark = "target";
    else if (name === move) mark = preview ? "played" : "move";
    else if (view?.private?.includes(name)) mark = "potential";
    else if (view?.shared?.includes(name)) mark = "enclosure";
    else if (ring?.has(name)) mark = "ring-point";
    else if (edge.has(name)) mark = "potential";
    else if (backing.has(name)) mark = "backing";
    else if (rectangle?.[length]?.[0] === name) mark = "finish";
    else if (rectangle?.[length]?.[1] === name) mark = "selected-response";
    else if (strip && name === strip.edge[stripStep]) mark = "potential";
    else if (strip && name === strip.backing[stripStep]) mark = "selected-response";
    else if (strip?.edge.includes(name)) mark = cell === "." ? "edge" : "invader";
    else if (strip?.backing.includes(name)) mark = "backing";
    else if (eyes.has(name)) mark = "eye";
    else if (sweep.has(name)) mark = "enclosure";
    else if (!preview && name === puzzle.ko) mark = "ko";
    if (mark) button.append(node("span", "", "mark " + mark));
    button.title = [name, color[cell], mark].filter(Boolean).join(" · ");
    button.setAttribute("aria-label", button.title);
    button.tabIndex = name === (focus || puzzle.target || "A" + n) ? 0 : -1;
    button.onclick = () => edit(r, c);
    button.onkeydown = event => {
      const [dr, dc] = {ArrowUp:[-1,0],ArrowDown:[1,0],ArrowLeft:[0,-1],ArrowRight:[0,1]}[event.key] || [];
      if (dr == null) return;
      event.preventDefault();
      if (r + dr < 0 || c + dc < 0 || r + dr >= n || c + dc >= n) return;
      const next = points[(r+dr)*n + c+dc];
      button.tabIndex = -1;
      next.tabIndex = 0;
      next.focus();
    };
    board.append(button);
    points.push(button);
    if (name === focus) button.focus({preventScroll:true});
  }
  document.querySelectorAll("[data-turn]").forEach(b => press(b, puzzle.turn === b.dataset.turn));
  document.querySelectorAll("[data-tool]").forEach(b => press(b, tool === b.dataset.tool));
  $("undo").disabled = !undo.length;
  $("examples").value = puzzle.id || "";
  const hints = {
    target: "Click a stone to mark its chain. The triangle marks your target.",
    X: "Click an intersection to place a black stone.",
    O: "Click an intersection to place a white stone.",
    erase: "Click a stone or a ko mark to remove it.",
    ko: "Click an empty point to mark or clear a forbidden ko move."
  };
  const changes = [];
  if (pocket) {
    changes.push("Green rings show the pockets sealed by " + pocket + ". The response is still empty.");
    const occupied = [...eyes].filter(name => {
      const [r, c] = index(name);
      return rows[r][c] !== ".";
    });
    if (occupied.length) changes.push("The proof covers " + occupied.join(", ") + " even if captured stones leave these points empty.");
  }
  else if (eyes.size) changes.push("Green dots show vital regions.");
  if (sweep.size) changes.push("Rings mark the area to close.");
  if (view?.private) changes.push("Green marks the private space. The other rings mark escape points.");
  if (strip) changes.push("The green ring closes the eye. If blocked, extend at the blue square.");
  if (diagonal) changes.push("Green marks the connection. The diamonds show ways to close the eye. The blue squares are the reserve pair.");
  if (flank) changes.push("Green marks the connection. Aim for one diamond and one blue square. If blocked, follow the alternative in the guide.");
  if (ring) changes.push("Green marks the required vacancies other than the opening." +
    (view.far_strip ? " The ends of the two side strips may be at different heights." : " The center can contain stones of either color."));
  else if (rectangle) changes.push("Green rings show the first eye. Blue dots show its backing." +
    (length < rectangle.length ? " Close at the diamond or extend at the square." : ""));
  if (pairPoint) changes.push("Blue squares show two routes to the ring at " + pairPoint + ".");
  if (plan) changes.push("Green marks the defense. Rust rings mark attacks that block this plan.");
  if (links) changes.push("Blue squares mark the selected pair. Green dots mark other pairs.");
  if (sector) changes.push((sector.zone.size ? "Red dots mark possible attacks. " : "") +
    "The green ring marks the defense at " + sector.response + ".");
  if (neighbor) changes.push("The blue ring marks neighbor " + neighbor + ".");
  if (gate) changes.push("The blue square marks " + gate + (finishes.size
    ? ". Diamonds show its finishing points." : ". This response alone secures two eyes."));
  if (responses.size && !pocket && !gate) changes.push("Blue squares show safe replies.");
  if (view?.captured.some(name => !responses.has(name))) changes.push("Crosses show captures.");
  setText("hint", preview ? "One-move preview. " + changes.join(" ") + " Click to return." :
    pairPoint || defense || plan || sector || links ? changes.join(" ") : hints[tool]);
}

function render(message = "") {
  draw();
  const move = report?.moves[choice];
  const view = report?.previews[choice];
  const alive = report?.status === "TARGET_ALREADY_ALIVE";
  const plan = selectedPlan();
  const defense = report?.status === "FORCED_LIFE";
  const lost = report?.status === "FORCED_CAPTURE";
  const miai = report?.status === "PROVEN_MIAI_MOVE";
  const triple = report?.status === "PROVEN_THREE_GATE_MOVE";
  const four = report?.status === "PROVEN_FOUR_GATE_MOVE" || Boolean(plan?.anchors);
  const strips = move?.strips;
  const rectangle = view?.rectangle;
  const verified = Boolean(move || alive || lost || defense);
  const turn = color[puzzle.turn];
  const verb = report?.goal === "live" ? "live" : "kill";
  const count = report?.target.length;
  const target = count ? color[puzzle.rows[index(puzzle.target)[0]][index(puzzle.target)[1]]] +
      " chain at " + puzzle.target + " · " + count + (count === 1 ? " stone" : " stones") : "";
  const hasTarget = Boolean(puzzle.target);
  $("status").classList.toggle("pending", !verified);
  setText("status", defense ? turn + " attacks · Defense guaranteed" :
    view?.far_strip ? turn + " to live · Three sides" :
    rectangle ? turn + " to live · Rectangle strategy" :
    strips ? turn + " to live · Follow the strip" :
    four ? turn + " to live · Three replies needed" :
    triple ? turn + " to live · Two replies needed" : lost ? "Forced capture" : miai ? turn + " to live · Reply needed" : move ? turn + " to " + verb : alive ? "Life certified" :
    report ? "Unresolved" : message ? "Check position" : "Board setup");
  setText("headline", defense ? "No forced kill" :
    move ? "Play " + move.move : alive ? "Already alive" : lost ? "No saving move" :
    report ? "No proof yet" : message ? "Invalid setup" : hasTarget ? "Checking…" : "Select a target");
  setText("context", message || target || (!hasTarget ? "Choose Target and click a stone to analyze its chain." : ""));
  $("choices").replaceChildren();
  if (report?.moves.length > 1) report.moves.forEach((m, i) => {
    const b = node("button", m.move);
    press(b, choice === i);
    b.onclick = () => {
      pocket = null;
      pairPoint = null;
      gate = null;
      neighbor = null;
      stripIndex = 0;
      stripStep = 1;
      $("length").value = 1;
      $("show-ring").checked = false;
      choice = i;
      linkIndex = 0;
      diagonalIndex = 0;
      render();
      $("choices").children[i].focus({preventScroll:true});
    };
    $("choices").append(b);
  });
  $("preview").hidden = !move;
  $("preview").textContent = preview ? "Show original position" : "Preview " + move?.move + " on board";
  $("reason").hidden = !report;
  $("pocket-map").hidden = !view?.pockets;
  $("strip-map").hidden = !strips;
  $("diagonal-map").hidden = !view?.diagonal;
  if (view?.diagonal) renderDiagonal(view.diagonal);
  $("flank-map").hidden = !view?.flank;
  if (view?.flank) renderFlank(view.flank);
  $("rectangle-map").hidden = !rectangle;
  if (rectangle) {
    $("ring-toggle").hidden = !!view.intruder || (!view.far_strip && view.required.length === rectangle.length * rectangle[0].length);
    $("rectangle-proof").href = "https://github.com/2lnly/go-algebra/blob/main/" +
      (view.far_strip ? "THREE_SIDES.md" : view.intruder ? "FIRST_ATTACK.md" : "RECTANGLES.md");
    renderRectangle(rectangle, view.board_edge, view.intruder, view.far_strip);
  }
  if (strips) renderStrip(strips);
  $("plan-map").hidden = !plan;
  if (plan) renderPlans(plan);
  const sectors = report?.rectangle_defense?.sectors;
  $("sector-map").hidden = !sectors;
  if (sectors) renderSectors(sectors);
  const links = report?.eye_pairs || move?.eye_pairs;
  $("link-map").hidden = !links;
  if (links) renderLinks(links);
  $("gate-map").hidden = !move?.finishes && !four && (!defense || !!sectors || !!links);
  setText("gate-title", plan ? "After " + plan.response : defense ? "Defensive responses" : four ? "Neighbor, anchor and finish" : "Response and finish");
  setText("gate-instructions", plan ? (four ? "Choose a free neighbor, then a free anchor, then a free finish in that row." :
    "Choose an empty point on the left, then a free finish from its row.") :
    defense ? "Select a response to see whether another play is needed. These are the defender’s options after the attack." : four
    ? "Select a neighbor to see its anchors. Select an anchor to highlight its finishes."
    : "Choose an empty response on your next turn. On the turn after that, use an empty finish from the same row.");
  $("neighbors").hidden = !four;
  $("neighbors").replaceChildren();
  if (four) for (const y of (plan ? Object.keys(plan.anchors) : move.eyespace)) {
    const b = node("button", y);
    b.dataset.neighbor = y;
    press(b, neighbor === y);
    b.onclick = () => {
      preview = !defense;
      neighbor = y === neighbor ? null : y;
      gate = null;
      render();
      $("neighbors").querySelector('[data-neighbor="' + y + '"]').focus({preventScroll:true});
    };
    $("neighbors").append(b);
  }
  const finishMap = report?.reply_certificate || (neighbor ? (plan || move).anchors[neighbor] : (plan || move)?.finishes);
  $("gate-rows").replaceChildren();
  if (finishMap) for (const [point, options] of Object.entries(finishMap)) {
    const b = node("button");
    b.append(node("strong", point), node("span", options.length ? options.join(", ") : "Two eyes immediately"));
    b.dataset.gate = point;
    press(b, gate === point);
    b.onclick = () => {
      preview = !defense;
      gate = point === gate ? null : point;
      render();
      $("gate-rows").querySelector('[data-gate="' + point + '"]').focus({preventScroll:true});
    };
    $("gate-rows").append(b);
  }
  const pairs = move?.pairs || report?.capture_certificate?.pairs;
  $("pair-map").hidden = !pairs;
  $("private-proof").hidden = move?.rule !== "pair-private" && report?.capture_certificate?.rule !== "paired-private";
  $("pairs").replaceChildren();
  if (pairs) for (const [point, options] of Object.entries(pairs)) {
    const b = node("button");
    b.append(node("strong", point), node("span", options.join(" or ")));
    b.dataset.pair = point;
    press(b, pairPoint === point);
    b.onclick = () => {
      pairPoint = pairPoint === point ? null : point;
      preview = Boolean(move);
      render();
      $("pairs").querySelector('[data-pair="' + point + '"]').focus({preventScroll:true});
    };
    $("pairs").append(b);
  }
  $("math").hidden = !report;
  $("proof").disabled = !report;
  $("sgf").disabled = !report || !!puzzle.ko;
  $("sgf").title = puzzle.ko ? "Use JSON to preserve a ko restriction." : "";
  if (!report) return;
  setText("version", "Go Algebra · v" + report.engine_version);
  setText("rule", defense ? "Why the chain survives" :
    move ? rules[move.rule] : alive ? "Two protected regions" : lost ? "Why the chain falls" : "What this means");
  let why = move?.reason;
  if (view?.flank) why = view.flank.start;
  if (move?.rule === "split-eyespace") why = move.move + " divides one space into separate regions. The marked chain now has two protected regions and can survive even if " + turn + " keeps passing.";
  if (move?.rule === "star-nakade") why = "Every other point in the chamber touches " + move.move + ". Playing there prevents two eyes. The surrounding wall holds until capture.";
  if (alive) why = "This chain already has enough protected regions to survive even if its owner always passes.";
  if (lost) why = report.capture_reason;
  if (defense) why = "The attack can occupy at most one response point. The defender takes a free one. If its row lists finishes, take a free finish on the following turn.";
  if (plan) why = "No first attack blocks every plan. Select the attack to remove unavailable rows, then choose a remaining defense.";
  if (report.eye_pairs) why = "Each pair protects the space inside the chain. Taking one point from each pair guarantees a separate one-point eye and a second protected region.";
  if (sectors) why = sectors[0].diagonal ?
    "Four rotations cover every attack. Select a pair containing the attack to see the safe diagonal opening. Occupied corners can be ignored." :
    "Select the zone containing the first attack. Each zone has a safe opening on the other side of the chamber.";
  if (!verified) why = "None of the current rules proves a winning move here. The puzzle may still have a solution.";
  setText("why", why);
  const evidence = [];
  if (lost) {
    const area = report.capture_certificate.area;
    evidence.push("Capture area · " + (area.length > 10 ? area.length + " points" : area.join(", ")));
  }
  if (miai) evidence.push("Miai · " + move.eyespace.join(" or "));
  if (triple) evidence.push("Each row leaves at least three ways to finish.");
  if (four) evidence.push("At least two neighbors, three anchors per neighbor and four finishes per anchor.");
  if (strips) evidence.push(strips.length === 1 ? "One eye is already secure." :
    strips.length === 3 ? "Two reserves and the unused end of the first strip." : "One starting strip and three disjoint reserves.");
  if (view?.far_strip) evidence.push("Strip lengths · " + rectangle.length + ", " + rectangle[0].length + " and " + view.far_strip.length);
  else if (rectangle) evidence.push(rectangle.length + " × " + rectangle[0].length + " chamber · " +
    (view.board_edge ? "The board edge closes the far end" : "All four sides belong to the target"));
  if (view?.private) evidence.push("Private space · " + view.private.join(", ") + " · " + view.shared.length +
    (move.rule === "pair-private" ? " reachable points" : " shared points"));
  if (view?.eyes.length) evidence.push("Vital regions · " + view.eyes.map(group => group.join(", ")).join(" / "));
  if (view?.captured.length) evidence.push("Captured · " + view.captured.join(", "));
  if (!evidence.length && move?.eyespace.length) evidence.push(move.eyespace.length > 10 ?
    "Enclosure · " + move.eyespace.length + " points" : "Key points · " + move.eyespace.join(", "));
  setText("evidence", evidence.join("   "));
  if (view?.pockets) {
    $("responses").replaceChildren();
    for (const point of Object.keys(view.pockets)) {
      const b = node("button", point);
      b.dataset.response = point;
      press(b, pocket === point);
      b.onclick = () => {
        preview = true;
        pocket = pocket === point ? null : point;
        render();
        $("responses").querySelector('[data-response="' + point + '"]').focus({preventScroll:true});
      };
      $("responses").append(b);
    }
    setText("pocket-label", pocket ?
      "Protected pockets · " + view.pockets[pocket].map(group => group.join(", ")).join(" / ") :
      "Select a response to highlight the two regions it would protect.");
  }
  const stats = $("stats");
  stats.replaceChildren();
  const {distinct_orientations: n, stabilizer_size: k, stabilizer} = report.symmetry;
  setText("orbit", "D₄ has eight symmetries. This puzzle has " + n + (n === 1 ? " orientation" : " orientations") +
    " and " + k + (k === 1 ? " symmetry preserves" : " symmetries preserve") +
    " the board and marked chain. " + n + " × " + k + " = 8.");
  setText("fixing", "Stabilizer · " + stabilizer.join(", ") + ". Including color swaps gives " +
    (2*n) + " equivalent positions.");
  const details = [
    ["Board", puzzle.rows.length + " × " + puzzle.rows.length],
    ["Candidate checks", report.candidates_checked],
    ["Moves reused by symmetry", report.symmetry_moves_reused],
    ["Opponent replies explored", 0],
  ];
  if (move) details.unshift(["Rule", move.rule]);
  if (lost) details.unshift(["Rule", report.capture_certificate.rule]);
  if (sectors) details.unshift(["Rule", "Rectangle defense"]);
  if (report.eye_pairs) details.unshift(["Rule", "Pairing and 2-SAT"]);
  if (puzzle.ko) details.push(["Forbidden point", puzzle.ko]);
  for (const [key, value] of details) stats.append(node("dt", key), node("dd", String(value)));
  setText("notes", [...report.notes, ...report.rejected_candidates].join(" ") || "Full-board edges and no suicide. This result applies only to the marked chain.");
}

function renderPlans(plan) {
  const menu = $("interference");
  if (menu.options.length === 0) {
    const points = new Set();
    for (const p of report.defense_plans) {
      points.add(p.response);
      for (const [key, table] of Object.entries(p.anchors || {first:p.finishes})) {
        if (p.anchors) points.add(key);
        for (const [a, options] of Object.entries(table)) {
          points.add(a);
          options.forEach(z => points.add(z));
        }
      }
    }
    menu.add(new Option("Elsewhere or pass", ""));
    [...points].sort().forEach(point => menu.add(new Option(point, point)));
  }
  const buttons = $("plans");
  buttons.replaceChildren();
  report.defense_plans.forEach((option, i) => {
    const b = node("button", option.response);
    b.dataset.plan = option.response;
    b.disabled = option.blocked_by.includes(menu.value);
    press(b, i === choice);
    b.onclick = () => {
      choice = i;
      neighbor = gate = null;
      render();
      buttons.children[i].focus({preventScroll:true});
    };
    buttons.append(b);
  });
  setText("blocking-set", "Play " + plan.response + " unless the attack is at " + plan.blocked_by.join(" or ") + ".");
}

$("interference").onchange = () => {
  const point = $("interference").value;
  if (report.defense_plans[choice].blocked_by.includes(point)) {
    choice = report.defense_plans.findIndex(p => !p.blocked_by.includes(point));
  }
  neighbor = gate = null;
  render();
};

function renderLinks(links) {
  const buttons = $("links");
  buttons.replaceChildren();
  links.forEach(([a, b], i) => {
    const button = node("button", a + " ↔ " + b);
    button.dataset.link = i;
    press(button, i === linkIndex);
    button.onclick = () => {
      linkIndex = i;
      preview = !report.eye_pairs;
      render();
      buttons.children[i].focus({preventScroll:true});
    };
    buttons.append(button);
  });
  const [a, b] = links[linkIndex];
  setText("mate-guide", "If attacked at " + a + ", take " + b + ". If attacked at " + b + ", take " + a + ".");
}

function renderSectors(sectors) {
  const buttons = $("sectors");
  buttons.replaceChildren();
  [...sectors, null].forEach((sector, i) => {
    const b = node("button", sector ? sector.from + "–" + sector.to : "Elsewhere or pass");
    b.append(node("strong", "→ " + (sector || sectors[0]).response));
    b.dataset.sector = i;
    press(b, i === choice);
    b.onclick = () => {
      choice = i;
      render();
      buttons.children[i].focus({preventScroll:true});
    };
    buttons.append(b);
  });
  const {zone, frame, response, diagonal} = selectedSector();
  $("sector-proof").href = "https://github.com/2lnly/go-algebra/blob/main/" +
    (diagonal ? "DIAGONAL.md#when-the-attacker-moves-first" : "FIRST_ATTACK.md");
  if (diagonal) {
    const when = zone.size ? "After " + [...zone].join(" or ") : "After a pass or a play elsewhere";
    setText("sector-guide", when + ", defend at " + response + ". Keep " +
      diagonal.reserve.join(" and ") + " in reserve. Connect at " +
      Object.keys(diagonal.anchors).join(" or ") + ".");
    return;
  }
  const when = zone.size ? "For any of the " + zone.size + " marked attacks" : "If the outer layers stay clear";
  setText("sector-guide", when + ", defend at " + response + ". Build the first eye from " +
    frame[0] + " toward " + frame[1] + ".");
}

function renderRectangle(grid, boardEdge, intruder, far) {
  const h = grid.length, w = grid[0].length;
  $("length").max = h;
  const t = Number($("length").value);
  setText("eye-count", t + (t === 1 ? " point" : " points"));
  setText("closing-point", t === h ? "The final backing point closes the whole side." :
    "For this length, close at " + grid[t][0] + ". If blocked, extend at " + grid[t][1] + ".");
  let plan;
  if (boardEdge) {
    plan = t >= h-1 ? "The other column forms a vital region. Every point that remains touches the target." :
      "Seal the opposite side at " + grid[t][2] + " if free. If blocked, secure one point from each pair of side liberties down to " +
      grid[h-1][0] + " and " + grid[h-1][2] + ". Answer a play in a fresh pair by taking its mate.";
  } else if (t >= 5) {
    plan = "If invading stones remain, capture them at " + grid[0][0] +
      ". At least four empty points remain in a line. Take a free internal point to split it into two eyes.";
  } else if (far) {
    plan = "Try a clear strip from " + grid[1][w-1] + " or " + grid[h-1][1] +
      ". If both are disturbed, start at " + far.start + " and head toward " + grid[0][w-1] + ".";
  } else if (intruder && h === 5 && t === 4) {
    plan = w === 4 ? "Every remaining vacancy touches the extended target. The remaining region gives a second eye." :
      "Try a clear strip from " + grid[1][w-1] + " or " + grid[h-2][w-1] +
      ". If both are disturbed, protect the middle using the coverage argument for five rows.";
  } else if (intruder) {
    plan = "The intruder at " + intruder + " leaves two strips available. Look for a clear one starting at " +
      grid[1][w-1] + " or " + grid[h-1][1] + ". If both are disturbed, use the corner proof.";
  } else if (w === 3) {
    plan = t >= h-2 ? "Every remaining point already touches the enlarged target, giving a separate eye." :
      "Seal the opposite side at " + grid[t][2] + " if free. Otherwise secure one end of each remaining pair of side points beside an uncovered center.";
  } else if (h === 5 && t === 4) {
    plan = w === 4 ? "Every point in the remaining two columns already touches the target." :
      "Use a clear strip along either short end. If both are disturbed, take " + grid[2][3] +
      " and connect through " + grid[2][2] + " or " + grid[2][4] + ".";
  } else {
    plan = "Start another clear strip at " + [grid[1][w-1], grid[h-1][w-2], grid[h-2][w-1], grid[h-1][1]].join(", ") +
      ". Only interference in two opposite corners can block all four. Then work from " +
      grid[h-1][w-2] + " toward " + grid[0][w-1] + " as in the corner proof.";
  }
  setText("eye-plan", plan);
}

$("length").oninput = () => {
  $("show-ring").checked = false;
  preview = true;
  render();
};

$("show-ring").onchange = () => {
  preview = true;
  render();
};

function renderFlank(flank) {
  const options = $("flank-options");
  $("flank-proof").href = "https://github.com/2lnly/go-algebra/blob/main/" +
    (flank.bridge ? "BRIDGE.md" : "FLANK.md");
  options.replaceChildren();
  flank.routes.forEach((route, i) => {
    const b = node("button", (flank.bridge ? "" : i ? "If blocked · " : "First · ") + route.anchor);
    b.dataset.flank = route.anchor;
    press(b, i === diagonalIndex);
    b.onclick = () => {
      diagonalIndex = i;
      preview = true;
      render();
      options.children[i].focus({preventScroll:true});
    };
    options.append(b);
  });
  setText("flank-guide", flank.routes[diagonalIndex].note);
}

function renderDiagonal(diagonal) {
  const options = $("diagonal-options");
  const anchors = Object.keys(diagonal.anchors);
  options.replaceChildren();
  anchors.forEach((point, i) => {
    const b = node("button", point);
    b.dataset.connection = point;
    press(b, i === diagonalIndex);
    b.onclick = () => {
      diagonalIndex = i;
      preview = true;
      render();
      options.children[i].focus({preventScroll:true});
    };
    options.append(b);
  });
  const connection = anchors[diagonalIndex];
  setText("diagonal-guide", "After connecting at " + connection + ", close at " +
    diagonal.anchors[connection].join(" or ") + ". If both are blocked, the red ring at " +
    diagonal.opposite + " is free. Secure one of " + diagonal.reserve.join(" and ") + " in every case.");
}

function renderStrip(strips) {
  const strip = strips[stripIndex];
  const options = $("strip-options");
  options.hidden = strips.length === 1;
  options.replaceChildren();
  strips.forEach(({ backing }, i) => {
    const b = node("button", (i === 0 ? "Start " : "") + backing[0]);
    b.dataset.strip = i;
    press(b, stripIndex === i);
    b.onclick = () => {
      preview = true;
      stripIndex = i;
      stripStep = 1;
      render();
      options.children[i].focus({preventScroll:true});
    };
    options.append(b);
  });
  setText("strip-guide", "From " + strip.backing[0] + ", read left to right. Close at the green point if free. If blocked, take the blue point and continue.");
  const useTail = strips.length === 3 && stripIndex === 0;
  $("strip-tail").hidden = !useTail;
  if (useTail) {
    const [r, c] = index(strip.edge[0]);
    const limit = puzzle.rows[r][c] === "." ? 5 : 4;
    const end = strip.backing.at(-1);
    const cap = strip.edge[stripStep];
    const count = strip.edge.length - stripStep - 1;
    setText("strip-tail", "Closing at " + cap + " gives " + stripStep +
      (stripStep === 1 ? " point. " : " points. ") +
      (stripStep >= limit ? "Capture any remaining edge stones and split the path at an open internal point." :
      "The tail has " + count + (count === 1 ? " point." : " points.") +
      " If untouched, start at " + end + (count > 1 ? " and work back toward " + cap + "." : " to close it.")));
  }
  const steps = $("strip-steps");
  steps.replaceChildren();
  for (let i = 1; i < strip.edge.length; ++i) {
    const b = node("button");
    b.dataset.stripStep = i;
    b.setAttribute("aria-label", "Close at " + strip.edge[i] + " or extend at " + strip.backing[i]);
    b.append(node("strong", strip.edge[i]), node("span", strip.backing[i]));
    press(b, preview && stripStep === i);
    b.onclick = () => {
      preview = true;
      stripStep = i;
      render();
      steps.children[i-1].focus({preventScroll:true});
    };
    steps.append(b);
  }
}

async function change(next, mode = tool) {
  if (puzzle) {
    undo.push(puzzle);
    if (undo.length > 100) undo.shift();
  }
  puzzle = next;
  tool = mode;
  const current = ++revision;
  $("interference").replaceChildren();
  choice = 0;
  linkIndex = 0;
  diagonalIndex = 0;
  stripIndex = 0;
  stripStep = 1;
  $("length").value = 1;
  $("show-ring").checked = false;
  preview = false;
  pairPoint = null;
  report = null;
  setText("warning", puzzle.warnings?.join(" "));
  render();
  if (!puzzle.target) return;
  try {
    const result = await request("solve", position());
    if (current !== revision) return;
    report = result;
    render();
  } catch (error) {
    if (current === revision) render(error.message);
  }
}

function edit(r, c) {
  if (preview) {
    preview = false;
    render();
    return;
  }
  const name = coord(r,c);
  const next = position();
  const row = next.rows[r];
  if (tool === "target") {
    if (row[c] === ".") return setText("hint", "Choose a stone to select its chain.");
    next.target = name;
  } else if (tool === "ko") {
    if (row[c] !== ".") return setText("hint", "Ko must mark an empty point.");
    next.ko = next.ko === name ? null : name;
  } else {
    const cell = tool === "erase" ? "." : tool;
    next.rows = [...next.rows];
    next.rows[r] = row.slice(0,c) + cell + row.slice(c+1);
    if (next.target === name && cell === ".") next.target = null;
    if (next.ko === name) next.ko = null;
  }
  change(next);
}

function transform(rotate) {
  const n = puzzle.rows.length;
  const map = (r,c) => rotate ? [c,n-1-r] : [r,n-1-c];
  const rows = Array.from({length:n}, () => []);
  puzzle.rows.forEach((row,r) => [...row].forEach((cell,c) => {
    const [y,x] = map(r,c);
    rows[y][x] = cell;
  }));
  const mark = name => name ? coord(...map(...index(name))) : null;
  change({rows:rows.map(row => row.join("")), target:mark(puzzle.target), turn:puzzle.turn, ko:mark(puzzle.ko)});
}

function openPanel(id, title) {
  dialogSession++;
  for (const panel of ["guide", "file-panel", "size-panel"]) $(panel).hidden = panel !== id;
  setText("dialog-title", title);
  setText("error", "");
  $("dialog").showModal();
}

function save(name, contents, type) {
  const url = URL.createObjectURL(new Blob([contents], {type}));
  const link = node("a");
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
}

$("rotate").onclick = () => transform(true);
$("flip").onclick = () => transform(false);
$("swap").onclick = () => {
  const invert = c => c === "X" ? "O" : "X";
  const rows = puzzle.rows.map(row => row.replace(/[XO]/g, invert));
  change({...position(), rows, turn:invert(puzzle.turn)});
};
$("undo").onclick = () => {
  if (!undo.length) return;
  const previous = undo.pop();
  puzzle = null;
  change(previous);
};
$("help").onclick = () => openPanel("guide", "Using Go Algebra");
$("new").onclick = () => openPanel("size-panel", "New board");
$("import").onclick = () => openPanel("file-panel", "Import a puzzle");
$("close").onclick = () => $("dialog").close();
$("create").onclick = () => {
  const n = Number($("size").value);
  if (!Number.isInteger(n) || n < 2 || n > 25) return setText("error", "Choose a board size from 2 to 25.");
  $("dialog").close();
  change({rows:Array(n).fill(".".repeat(n)), target:null, turn:"X"}, "X");
};
$("file").onchange = async () => {
  const file = $("file").files[0];
  if (!file) return;
  $("source").value = "";
  if (file.size > 1048576) return setText("error", "Choose a file smaller than 1 MiB.");
  try {
    const contents = await file.text();
    if ($("file").files[0] !== file) return;
    $("source").value = contents;
    setText("error", "");
  } catch {
    setText("error", "Unable to open the file.");
  }
};
$("load").onclick = async () => {
  const session = dialogSession;
  $("load").disabled = true;
  try {
    const next = await request("import", {source:$("source").value});
    if (!$("dialog").open || session !== dialogSession) return;
    $("dialog").close();
    change(next, "target");
  } catch (error) {
    if (session === dialogSession) setText("error", error.message);
  } finally {
    $("load").disabled = false;
  }
};
$("proof").onclick = () => {
  const {previews, symmetry, ...bundle} = report;
  save("proof.json", JSON.stringify(bundle, null, 2) + "\n", "application/json");
};
$("sgf").onclick = async () => {
  try {
    save("puzzle.sgf", await request("sgf", position()), "application/x-go-sgf");
  } catch (error) {
    setText("warning", error.message);
  }
};
$("preview").onclick = () => {
  $("show-ring").checked = false;
  pairPoint = null;
  preview = !preview;
  render();
};
document.querySelectorAll("[data-turn]").forEach(b => b.onclick = () => {
  if (b.dataset.turn !== puzzle.turn) change({...puzzle, turn:b.dataset.turn, ko:null});
});
document.querySelectorAll("[data-tool]").forEach(b => b.onclick = () => {
  preview = false;
  tool = b.dataset.tool;
  render();
});
$("examples").onchange = () => change(examples.find(p => p.id === $("examples").value), "target");

async function init() {
  $("examples").replaceChildren(new Option("Custom position", ""));
  $("examples").firstChild.disabled = true;
  change({rows:Array(9).fill(".".repeat(9)), target:null, turn:"X"}, "X");
  try {
    ({examples} = await request("examples"));
    for (const p of examples) $("examples").add(new Option(p.title, p.id));
    if (revision === 1 && examples.length) {
      puzzle = null;
      change(examples[0], "target");
    }
  } catch (error) {
    setText("warning", "Could not load examples. " + error.message);
  }
}

init();
