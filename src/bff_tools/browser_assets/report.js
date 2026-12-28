const $ = (id) => document.getElementById(id);
const number = (n) => Number(n).toLocaleString("en-US");
const nice = (v) =>
  String(v ?? "")
    .replaceAll("_", " ")
    .trim();
const text = (tag, value, cls = "") => {
  const el = document.createElement(tag);
  el.className = cls;
  el.textContent = value;
  return el;
};
const bytes = (n) =>
  n >= 1e9
    ? (n / 1e9).toFixed(2) + " GB"
    : n >= 1e6
      ? (n / 1e6).toFixed(1) + " MB"
      : Math.ceil(n / 1024) + " KB";
const pending = new Map(),
  metrics = [];
let worker,
  seq = 0,
  generation = 0,
  request = 0;
let meta = preview,
  table,
  current,
  pageRows = [],
  ready = false,
  pageNum = 1,
  total = 0,
  order = "n",
  descending = false;
function status(value, error = false) {
  $("status").textContent = value;
  $("status").classList.toggle("error", error);
  $("status").hidden = !value;
}
function connect() {
  worker?.terminate();
  for (const p of pending.values()) p.reject(new Error("Database changed"));
  pending.clear();
  generation++;
  const url = URL.createObjectURL(new Blob([workerSource], { type: "text/javascript" }));
  worker = new Worker(url);
  URL.revokeObjectURL(url);
  worker.onmessage = ({ data }) => {
    const handler = pending.get(data.id);
    if (!handler) return;
    pending.delete(data.id);
    if (data.error) handler.reject(new Error(data.error));
    else {
      metrics.push(data.stats);
      if (metrics.length > 100) metrics.shift();
      handler.resolve(data.result);
    }
  };
  worker.onerror = (e) => {
    const error = new Error(e.message || "Cannot load SQLite in this browser.");
    for (const handler of pending.values()) handler.reject(error);
    pending.clear();
    status(error.message, true);
  };
}
function ask(action, args) {
  return new Promise((resolve, reject) => {
    const id = ++seq;
    pending.set(id, { resolve, reject });
    worker.postMessage({ id, action, args });
  });
}

const impacts = ["Unknown", "Modifier", "Low", "Moderate", "High"];
const gtNames = ["", "Het", "Hom. ALT", "Other"];
const fieldIDs = [
  "q",
  "panel",
  "impact",
  "clinical",
  "sample",
  "gt",
  "type",
  "qual",
  "af",
  "missing",
  "clinvar",
  "pass",
];
const isAdvanced = ["sample", "gt", "type", "qual", "af", "missing", "clinvar", "pass"];
const colors = ["teal", "violet", "orange", "blue"];
const columns = [
  ["vid", "Variant", 194],
  ["gene", "Gene", 132],
  ["impact", "Impact", 117],
  ["consequence", "Molecular effect", 196],
  ["carriers", "Carriers", 105],
  ["sig", "Classification", 230],
  ["cv", "ClinVar", 109],
  ["rs", "dbSNP", 137],
  ["kind", "Type", 91],
  ["qual", "QUAL", 92],
  ["filter", "Filter", 90],
  ["af", "Max. gnomAD AF", 163],
  ["hom", "Hom. ALT", 117],
  ["het", "Het.", 90],
];
const defaultVisible = new Set(columns.slice(0, 9).map((x) => x[0]));
const state = { hidden: new Set(columns.map((x) => x[0]).filter((k) => !defaultVisible.has(k))) };
const percent = (n) =>
  n == null ? "" : (n * 100).toLocaleString("en-US", { maximumSignificantDigits: 4 }) + "%";
const badge = (label, kind) => text("span", label, "tag " + kind);
function clinical(label) {
  const value = nice(label).toLowerCase();
  const conflict = value.startsWith("conflicting ");
  const tone = conflict
    ? "orange"
    : /^(pathogenic|likely pathogenic)(\/(likely )?pathogenic)?$/.test(value)
      ? "red"
      : value === "uncertain significance"
        ? "gold"
        : /^(benign|likely benign)(\/(likely )?benign)?$/.test(value)
          ? "green"
          : "slate";
  const el = badge(
    conflict ? "Conflicting" : value === "uncertain significance" ? "Uncertain" : nice(label),
    tone,
  );
  el.title = nice(label);
  return el;
}
function alleles(row) {
  return row.ref && row.alt ? [row.ref, row.alt] : row.vid.split("_").slice(-2);
}
function effectName(s) {
  return nice(s).replaceAll("&", " / ");
}
function chipEffect(s) {
  const tone = /missense|inframe/.test(s)
    ? "gold"
    : /frameshift|splice_acceptor|stop_gained/.test(s)
      ? "red"
      : /upstream|downstream|intron|intergenic/.test(s)
        ? "blue"
        : "violet";
  return badge(effectName(s), tone);
}
function rowCell(field, row) {
  const v = row[field];
  if (v === "" || v == null) return text("span", "\u2014", "empty");
  if (field === "vid") {
    const el = text("div", "", "variant");
    const a = alleles(row)
      .map((s) => (s.length > 13 ? s.slice(0, 10) + "..." : s))
      .join(" \u2192 ");
    el.append(text("b", row.chr + ":" + number(row.pos)), text("span", a));
    el.title = v;
    return el;
  }
  if (field === "gene") return text("b", v, "gene");
  if (field === "sig") return clinical(v);
  if (field === "impact") return badge(impacts[v], "i" + v);
  if (field === "consequence") return chipEffect(v);
  if (field === "sampleGT") return badge(gtNames[v], "violet");
  if (field === "cv" || field === "rs") {
    const ids = v.split(", ");
    const a = text("a", ids[0] + (ids.length > 1 ? " +" + (ids.length - 1) : ""));
    a.href = linkID(field, ids[0]);
    a.target = "_blank";
    a.rel = "noreferrer";
    return a;
  }
  return text("span", field === "af" ? percent(v) : typeof v === "number" ? number(v) : v);
}
function sortable(field) {
  return ["impact", "qual", "gene", "carriers", "af", "vid"].includes(field);
}
function changeSort(field) {
  const col = field === "vid" ? "n" : field;
  if (order !== col) {
    order = col;
    descending = col !== "gene";
  } else if (descending) {
    descending = false;
  } else if (col === "n") {
    descending = true;
  } else {
    order = "n";
    descending = false;
  }
  showPage(1);
}
function createGrid() {
  const defs = [...columns.slice(0, 1), ["sampleGT", "Genotype", 115], ...columns.slice(1)];
  table = new Tabulator("#grid", {
    data: [],
    index: "n",
    layout: "fitDataStretch",
    height: "clamp(380px,55vh,800px)",
    movableColumns: true,
    placeholder: "No matching variants",
    rowHeight: 56,
    columns: defs.map(([field, label, w]) => ({
      field,
      title: label,
      minWidth: Math.min(w, 85),
      width: w,
      headerSort: false,
      visible: field !== "sampleGT" && !state.hidden.has(field),
      frozen: field === "vid" && window.innerWidth > 720,
      formatter: (c) => rowCell(field, c.getRow().getData()),
      tooltip: (c) => text("span", String(c.getValue() ?? "")),
      titleFormatter: () => {
        const el = text("span", label);
        if (sortable(field)) {
          el.className = "sort";
          el.id = "sort-" + field;
          el.role = "button";
          el.tabIndex = 0;
          el.addEventListener("keydown", (ev) => {
            if (ev.key === "Enter" || ev.key === " ") {
              ev.preventDefault();
              changeSort(field);
            }
          });
        }
        return el;
      },
      headerClick: () => {
        if (sortable(field)) changeSort(field);
      },
    })),
  });
  table.on("rowClick", (event, r) => {
    if (!event.target.closest("a")) openDetail(pageRows.findIndex((x) => x.n === r.getData().n));
  });
  table.on("renderComplete", () => {
    for (const r of table.getRows("visible")) {
      const el = r.getElement();
      el.tabIndex = 0;
      el.onkeydown = (e) => {
        if (e.key === "Enter" && e.target === el)
          openDetail(pageRows.findIndex((x) => x.n === r.getData().n));
      };
    }
    updateSorts();
  });
  return new Promise((resolve) => table.on("tableBuilt", resolve));
}
function updateSorts() {
  for (const [key] of columns) {
    const el = $("sort-" + key);
    if (el) el.dataset.dir = order === (key === "vid" ? "n" : key) ? (descending ? "down" : "up") : "both";
  }
}
function filterValues() {
  return Object.fromEntries(
    fieldIDs.map((id) => [id, $(id).type === "checkbox" ? $(id).checked : $(id).value.trim()]),
  );
}
function setFilters(values = {}) {
  for (const id of fieldIDs) {
    if ($(id).type === "checkbox") $(id).checked = !!values[id];
    else $(id).value = values[id] || "";
  }
  $("missing").disabled = !$("af").value;
  order = "n";
  descending = false;
}
function toggleFilters(open) {
  $("advanced").hidden = !open;
  $("filter").classList.toggle("on", open);
  $("filter").setAttribute("aria-expanded", String(open));
}
function pageSize() {
  return Number($("size").value);
}
function paintPager() {
  const size = pageSize(),
    max = Math.max(1, Math.ceil(total / size));
  $("range").textContent = total
    ? number((pageNum - 1) * size + 1) +
      "\u2013" +
      number(Math.min(pageNum * size, total)) +
      " of " +
      number(total)
    : "0 variants";
  $("prev").disabled = pageNum <= 1;
  $("next").disabled = pageNum >= max;
  $("page").max = max;
  $("page").value = pageNum;
  $("pages").textContent = "of " + number(max);
}
let active, waiting, numericTimer;
async function showPage(page) {
  clearTimeout(numericTimer);
  if (!ready) return;
  for (const id of ["af", "qual"]) if (!$(id).reportValidity()) return;
  const filters = filterValues();
  const limit = pageSize(),
    token = ++request;
  page = Math.max(1, Math.min(Math.floor(page) || 1, Math.max(1, Math.ceil(total / limit))));
  const offset = (page - 1) * limit;
  clearTimeout(waiting);
  $("workspace").setAttribute("aria-busy", "true");
  waiting = setTimeout(() => {
    $("timing").textContent = "Reading\u2026";
  }, 120);
  status("");
  try {
    const result = await ask("page", { filters, offset, limit, order, desc: descending });
    if (token !== request) return;
    if (offset && offset >= result.total) return showPage(1);
    const stats = metrics.at(-1);
    active = { filters, order, desc: descending };
    pageRows = result.rows;
    total = result.total;
    pageNum = page;
    const gtCol = table.getColumn("sampleGT");
    if (filters.sample && !gtCol.isVisible()) gtCol.show();
    if (!filters.sample && gtCol.isVisible()) gtCol.hide();
    await table.setData(pageRows);
    if (token !== request) return;
    const n = isAdvanced.filter((id) => filters[id]).length;
    $("f-count").textContent = n;
    $("f-count").hidden = !n;
    $("scope-name").textContent = filters.sample || (filters.panel === "*" ? "Panel report" : "");
    $("timing").textContent = Math.round(stats.ms) + " ms";
    $("timing").title = bytes(stats.bytes) + " read from SQLite";
    $("export").disabled = !total;
    paintPager();
    updateSorts();
    for (const b of document.querySelectorAll(".metric"))
      b.classList.toggle(
        "selected",
        b.dataset.key === "all"
          ? !Object.values(filters).some(Boolean)
          : b.dataset.key === "panel"
            ? filters.panel === "*"
            : b.dataset.key === "clinical"
              ? filters.clinvar
              : filters.impact === "4",
      );
  } catch (e) {
    if (token === request) {
      status(e.message, true);
      $("timing").textContent = "";
      $("export").disabled = true;
      pageRows = [];
      pageNum = 1;
      total = 0;
      paintPager();
      await table.setData([]);
    }
  } finally {
    if (token === request) {
      clearTimeout(waiting);
      $("workspace").setAttribute("aria-busy", "false");
    }
  }
}
function region(chrom, from, to) {
  $("q").value = chrom + ":" + from + "-" + to;
  showPage(1);
}
function drawDensity() {
  const chr = $("contig").value;
  $("summary").querySelector(".density").hidden = !chr;
  if (!chr) {
    $("chr").textContent = "No variants";
    return;
  }
  const [lo, hi] = meta.contigs[chr],
    data = meta.density?.[chr];
  $("chr").textContent = "Chromosome " + chr;
  $("window").textContent = "chr" + chr + ":" + number(lo) + "\u2013" + number(hi);
  $("bars").replaceChildren();
  $("axis").replaceChildren();
  $("hover").textContent = "";
  if (!data) return;
  const width = (hi - lo + 1) / data.length;
  const unit =
    width >= 1e6
      ? number(Math.round(width / 1e5) / 10) + " Mb"
      : width >= 1000
        ? number(Math.round(width / 1000)) + " kb"
        : number(Math.round(width)) + " bp";
  $("density-label").textContent = "Variants per " + unit;
  $("density-label").title = "Variant density across the chromosome, before filtering";
  const peak = Math.max(1, ...data);
  for (const [i, count] of data.entries()) {
    const bar = document.createElement("button");
    const from = lo + Math.ceil(((hi - lo + 1) * i) / data.length);
    const to = lo + Math.ceil(((hi - lo + 1) * (i + 1)) / data.length) - 1;
    const title = number(from) + "\u2013" + number(to) + "  \u00b7  " + number(count) + " variants";
    bar.setAttribute("aria-label", title);
    bar.tabIndex = -1;
    bar.style.setProperty("--h", Math.max(2, (100 * count) / peak) + "%");
    bar.disabled = !ready;
    bar.onmouseenter = () => {
      $("hover").textContent = title;
    };
    bar.onmouseleave = () => {
      $("hover").textContent = "";
    };
    bar.onclick = () => region(chr, from, to);
    $("bars").append(bar);
  }
  const ticks = Math.min(6, hi - lo + 1);
  for (let i = 0; i < ticks; i++) {
    const locus = lo + ((hi - lo) * i) / Math.max(1, ticks - 1);
    $("axis").append(
      text("span", hi - lo >= 1e6 ? (locus / 1e6).toFixed(1) + " Mb" : number(Math.round(locus))),
    );
  }
}
function paintSummary(meta, size, name) {
  $("dataset").textContent = nice(meta.dataset) || name;
  $("q").placeholder = meta.exampleGene
    ? "Gene (e.g. " + meta.exampleGene + "), region or ID"
    : "Gene symbol, region, rsID or ClinVar ID";
  $("assembly").textContent = meta.assembly;
  $("format").textContent = meta.format;
  $("scope").textContent = number(meta.samples) + " biosample IDs";
  $("filelabel").textContent = name + "  \u00b7  " + bytes(size);
  const c = meta.counts;
  $("metrics").replaceChildren();
  const specs = [
    ["all", "All variants", meta.total, "[[layers]]"],
    ["panel", "Panel report", c.panelReport || 0, "[[list-filter]]"],
    ["impact", "High impact", c.high || 0, "[[activity]]"],
    ["clinical", "ClinVar ID", c.clinvar || 0, "[[book-open]]"],
  ];
  for (const [i, [key, label, count, svg]] of specs.entries()) {
    const b = text("button", "", "metric " + colors[i]);
    b.dataset.key = key;
    b.innerHTML = svg;
    b.append(text("span", label), text("b", number(count)));
    b.title = key === "panel" ? "HIGH and MODERATE variants matching one or more gene panels" : label;
    b.disabled = !ready;
    b.onclick = () => {
      if (key === "all") {
        setFilters();
        toggleFilters(false);
      } else {
        const filters = filterValues();
        if (key === "panel") filters.panel = filters.panel === "*" ? "" : "*";
        if (key === "impact") filters.impact = filters.impact === "4" ? "" : "4";
        if (key === "clinical") filters.clinvar = !filters.clinvar;
        setFilters(filters);
      }
      showPage(1);
    };
    $("metrics").append(b);
  }
  $("contig").replaceChildren();
  for (const chr of Object.keys(meta.contigs)) $("contig").add(new Option("chr" + chr, chr));
  $("contig").hidden = Object.keys(meta.contigs).length === 1;
  drawDensity();
  $("panel").replaceChildren();
  $("panel").add(new Option("All genes", ""));
  $("panel").add(new Option("Panel report (HIGH + MODERATE)", "*"));
  for (const [k, v] of Object.entries(meta.panels))
    $("panel").add(new Option(nice(k) + " (" + number(v) + ")", "p:" + k));
  $("foot").textContent =
    number(c.calls || 0) +
    " calls  \u00b7  Display positions are 1-based  \u00b7  Highest impact per variant";
}
async function load(file) {
  if (!file) return;
  $("workspace").hidden = true;
  $("options").hidden = true;
  $("samples").replaceChildren();
  $("genes").replaceChildren();
  $("import").disabled = false;
  active = null;
  $("detail").close();
  connect();
  const token = generation;
  clearTimeout(waiting);
  clearTimeout(numericTimer);
  request++;
  ready = false;
  for (const el of document.querySelectorAll(".metric,.histogram button")) el.disabled = true;
  status("Opening " + file.name + "\u2026");
  try {
    const r = await ask("open", file);
    if (token !== generation) return;
    meta = r.meta;
    ready = true;
    paintSummary(meta, r.size, file.name);
    setFilters();
    toggleFilters(false);
    $("workspace").hidden = false;
    $("open").querySelector("span").textContent = "Change file";
    $("open").setAttribute("aria-label", "Change file");
    if (!table) await createGrid();
    await showPage(1);
  } catch (e) {
    if (token === generation) {
      status(e.message, true);
    }
  }
}
async function importPanels(files) {
  const token = generation;
  $("import").disabled = true;
  try {
    for (const file of files) {
      status("Reading " + file.name + "\u2026");
      const result = await ask("importPanel", file);
      if (token !== generation) return;
      const panel = $("panel");
      const option =
        Array.from(panel.options).find((o) => o.value === result.id) || new Option("", result.id);
      option.text = "Local: " + result.name + " (" + number(result.genes) + " genes)";
      if (!option.parentNode) panel.add(option);
      panel.value = result.id;
    }
    await showPage(1);
  } catch (e) {
    if (token === generation) status(e.message, true);
  } finally {
    if (token === generation) $("import").disabled = false;
  }
}
function suggest(key, kind) {
  let timer;
  $(key).oninput = () => {
    clearTimeout(timer);
    const val = $(key).value.trim();
    const selected = Array.from($(kind).options).some((o) => o.value === val);
    $(kind).replaceChildren();
    if (!val || selected) {
      showPage(1);
      return;
    }
    if (key === "q" && (!/^[a-zA-Z]/.test(val) || /^rs\d|^chr\d/i.test(val))) return;
    timer = setTimeout(async () => {
      let results;
      try {
        results = await ask(kind, val);
      } catch {
        return;
      }
      if (
        key === "sample" &&
        results.includes(val) &&
        $(key).value.trim() === val &&
        active?.filters.sample !== val &&
        $("workspace").getAttribute("aria-busy") !== "true"
      )
        showPage(1);
      if (val === $(key).value.trim()) $(kind).replaceChildren(...results.map((x) => new Option(x, x)));
    }, 180);
  };
  $(key).onkeydown = (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      showPage(1);
    }
  };
  $(key).onchange = () => {
    const options = Array.from($(kind).options);
    if (options.some((o) => o.value === $(key).value)) showPage(1);
  };
}
function init() {
  paintSummary(preview, preview.size, preview.filename);
  $("import").onclick = () => $("lists").click();
  $("lists").onchange = () => {
    const files = Array.from($("lists").files);
    $("lists").value = "";
    if (files.length) importPanels(files);
  };
  $("file").onchange = () => {
    load($("file").files[0]);
    $("file").value = "";
  };
  $("open").onclick = () => $("file").click();
  document.ondragover = (e) => {
    e.preventDefault();
    document.body.classList.add("drop");
  };
  document.ondragleave = () => document.body.classList.remove("drop");
  document.ondrop = (e) => {
    e.preventDefault();
    document.body.classList.remove("drop");
    const files = Array.from(e.dataTransfer.files);
    if (ready && files.length && files.every((f) => /\.lst$/i.test(f.name))) importPanels(files);
    else load(files[0]);
  };
  $("contig").onchange = drawDensity;
  $("run").onclick = () => showPage(1);
  $("reset").onclick = () => {
    setFilters();
    toggleFilters(false);
    showPage(1);
  };
  $("prev").onclick = () => showPage(pageNum - 1);
  $("next").onclick = () => showPage(pageNum + 1);
  $("page").onchange = () => showPage(Number($("page").value));
  $("page").onkeydown = (e) => {
    if (e.key === "Enter") $("page").blur();
  };
  $("size").onchange = () => showPage(1);
  $("filter").onclick = () => toggleFilters($("advanced").hidden);
  $("right").onclick = () =>
    $("grid").querySelector(".tabulator-tableholder").scrollBy({ left: 460, behavior: "smooth" });
  $("left").onclick = () =>
    $("grid").querySelector(".tabulator-tableholder").scrollBy({ left: -460, behavior: "smooth" });
  for (const id of ["panel", "impact", "clinical", "type", "gt", "pass", "missing", "clinvar"])
    $(id).onchange = () => showPage(1);
  for (const id of ["qual", "af"]) {
    $(id).onkeydown = (e) => {
      if (e.key === "Enter") showPage(1);
    };
    $(id).oninput = () => {
      clearTimeout(numericTimer);
      $("missing").disabled = !$("af").value;
      if ($("missing").disabled) $("missing").checked = false;
      if ($(id).validity.valid) numericTimer = setTimeout(() => showPage(1), 400);
    };
  }
  suggest("q", "genes");
  suggest("sample", "samples");
  $("columns").onclick = () => {
    const box = $("options");
    box.hidden = !box.hidden;
    box.replaceChildren();
    for (const [key, label] of columns) {
      const option = text("label", "");
      const control = document.createElement("input");
      control.type = "checkbox";
      control.checked = table.getColumn(key).isVisible();
      control.disabled = key === "vid";
      control.onchange = () => table.getColumn(key).toggle();
      option.append(control, label);
      box.append(option);
    }
  };
  document.addEventListener("click", (e) => {
    if (!e.target.closest("#options,#columns")) $("options").hidden = true;
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") $("options").hidden = true;
  });
}

function linkID(key, id) {
  const base =
    key === "rs" ? "https://www.ncbi.nlm.nih.gov/snp/" : "https://www.ncbi.nlm.nih.gov/clinvar/variation/";
  return base + encodeURIComponent(id);
}
function external(label, url) {
  const a = text("a", label, "external");
  a.href = url;
  a.target = "_blank";
  a.rel = "noreferrer";
  a.insertAdjacentHTML("beforeend", "[[external-link]]");
  return a;
}
function download(name, data, type) {
  const a = document.createElement("a");
  a.download = name;
  a.href = URL.createObjectURL(new Blob([data], { type }));
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
}
function exportPage() {
  const cols = table.getColumns().filter((c) => c.isVisible());
  const csv = (values) =>
    values
      .map((value) => {
        let s = String(value ?? "");
        if (/^\s*[=+@-]/.test(s)) s = "'" + s;
        return '"' + s.replaceAll('"', '""') + '"';
      })
      .join(",");
  const lines = [csv(cols.map((c) => c.getDefinition().title))];
  for (const row of pageRows)
    lines.push(
      csv(
        cols.map((c) => {
          const f = c.getField();
          return f === "impact" ? impacts[row.impact] : f === "sampleGT" ? gtNames[row.sampleGT] : row[f];
        }),
      ),
    );
  download("variants-page-" + pageNum + ".csv", lines.join("\r\n") + "\r\n", "text/csv;charset=utf-8");
}
function addSection(label, target = $("details")) {
  const s = text("section", "", "group");
  s.append(text("h3", label));
  target.append(s);
  return s;
}
function values(group, items) {
  const dl = text("dl", "");
  for (const [k, v] of items) {
    const dd = text("dd", "");
    dd.append(v == null || v === "" ? "\u2013" : v);
    dl.append(text("dt", k), dd);
  }
  group.append(dl);
}
function overview({ row, record: r }) {
  const links = text("div", "", "links");
  for (const [k, name] of [
    ["cv", "ClinVar"],
    ["rs", "dbSNP"],
  ]) {
    if (row[k]) for (const id of row[k].split(", ")) links.append(external(name + " " + id, linkID(k, id)));
  }
  const pos = r.variation.type === "Allele" ? r._position : r.variation;
  const loc = r.variation.type === "Allele" ? r.variation.location : null;
  const gnomad = /^(hs37|hg19|GRCh37)$/i.test(meta.assembly)
    ? "gnomad_r2_1"
    : /^(hs38|hg38|GRCh38)$/i.test(meta.assembly)
      ? "gnomad_r4"
      : "";
  if (gnomad && pos.referenceBases && pos.alternateBases) {
    const id = [row.chr, row.pos, pos.referenceBases, pos.alternateBases].join("-");
    links.append(
      external(
        "gnomAD",
        "https://gnomad.broadinstitute.org/variant/" + encodeURIComponent(id) + "?dataset=" + gnomad,
      ),
    );
  }
  if (links.childElementCount) $("details").append(links);
  const rec = r.variantLevelData?.clinicalInterpretations || [];
  const uniq = (a) => [...new Set((a || []).filter((v) => v && v !== "."))].join(", ");
  const src = [r.variantLevelData || {}, ...rec];
  const fields = [
    ["ClinVar classification", nice(uniq(src.map((c) => c._CLINVAR_CLNSIG)))],
    ["Beacon clinical relevance", uniq(rec.map((c) => c.clinicalRelevance))],
    ["Review status", nice(uniq(src.map((c) => c._CLINVAR_CLNREVSTAT)))],
    ["Conflicting submissions", nice(uniq(src.map((c) => c._CLINVAR_CLNSIGCONF)))],
  ].filter(([, v]) => v);
  if (fields.length) values(addSection("Classification"), fields);
  if (rec.length) {
    const section = addSection("Conditions");
    const seen = new Set();
    for (const c of rec) {
      const label = nice(c.effect?.label || c.conditionId),
        key = label + " " + c.clinicalRelevance;
      if (seen.has(key)) continue;
      seen.add(key);
      const line = text("div", "", "interpretation");
      line.append(clinical(c.clinicalRelevance || "Unspecified"), text("span", label));
      const match = c.effect?.id?.match(/MedGen:(C\d+)/);
      if (match) line.append(external("MedGen", "https://www.ncbi.nlm.nih.gov/medgen/?term=" + match[1]));
      section.append(line);
    }
  }
  const attrs = r.molecularAttributes || {};
  const stats = text("div", "", "twocol");
  $("details").append(stats);
  values(addSection("Molecular annotation", stats), [
    ["Genes", uniq(attrs.geneIds)],
    ["Protein changes", uniq(attrs.aminoacidChanges)],
    ["Effects", uniq(attrs.molecularEffects?.map((e) => effectName(e.label)))],
    ["HGVS (source)", r.identifiers?.genomicHGVSId],
    ["Variant type", row.kind],
  ]);
  values(addSection("Calls and quality", stats), [
    ["Carriers", number(row.carriers)],
    ["Het. / Hom. ALT", number(row.het) + " / " + number(row.hom)],
    ["QUAL", row.qual],
    ["Filter", row.filter],
  ]);
  if (loc)
    values(addSection("VRS allele"), [
      ["Interval (0-based)", "[" + number(loc.start) + ", " + number(loc.end) + ")"],
      [
        "State",
        r.variation.state?.sequence === ""
          ? "Empty sequence"
          : (r.variation.state?.sequence ??
            (r.variation.state?.length != null ? number(r.variation.state.length) + " bases" : null)),
      ],
      ["Refget", loc.sequenceReference?.refgetAccession],
    ]);
  if (r.frequencyInPopulations?.length) {
    const group = addSection("Allele frequencies");
    for (const f of r.frequencyInPopulations) {
      group.append(text("h4", f.source));
      const row = text("div", "", "flex");
      for (const item of f.frequencies || [])
        row.append(badge(item.population + "  " + percent(item.alleleFrequency), "slate"));
      group.append(row);
    }
  }
}

function sampleCalls({ record: r }) {
  const calls = r.caseLevelData || [];
  const controls = text("div", "", "row calls");
  const input = text("input", "");
  input.type = "search";
  input.placeholder = "Biosample ID";
  input.setAttribute("aria-label", "Find biosample ID");
  input.value = active.filters.sample;
  const count = text("small", "");
  const prev = text("button", ""),
    next = text("button", "");
  prev.innerHTML = "[[chevron-left]]";
  next.innerHTML = "[[chevron-right]]";
  prev.title = "Previous calls";
  next.title = "Next calls";
  controls.append(input, text("div", "", "spacer"), count, prev, next);
  const t = text("table", "", "samples"),
    hr = t.createTHead().insertRow();
  const depth = (c) => c.depth ?? c.DP;
  const fields = ["Biosample ID", "Genotype"];
  if (calls.some((c) => depth(c) != null)) fields.push("Depth (DP)");
  for (const name of fields) hr.append(text("th", name));
  const body = t.createTBody();
  $("details").append(controls, t);
  let page = 0;
  function paint() {
    const match = (c) =>
      input.value === active.filters.sample && !!input.value
        ? c.biosampleId === input.value
        : (c.biosampleId || "").toLowerCase().includes(input.value.trim().toLowerCase());
    const rows = calls.filter(match);
    const start = page * 25,
      end = Math.min(start + 25, rows.length);
    count.textContent = rows.length
      ? start + 1 + "\u2013" + number(end) + " of " + number(rows.length)
      : "No matches";
    prev.disabled = !page;
    next.disabled = end >= rows.length;
    body.replaceChildren();
    for (const c of rows.slice(start, end)) {
      const tr = body.insertRow(),
        id = c.biosampleId;
      if (id) {
        const filter = text("button", id, "sample-link");
        filter.title = "Filter variants by " + id;
        filter.onclick = () => {
          $("detail").close();
          setFilters({ ...active.filters, sample: id });
          toggleFilters(true);
          showPage(1);
        };
        tr.insertCell().append(filter);
      } else tr.insertCell().textContent = "\u2013";
      tr.insertCell().textContent = c.zygosity?.label || "\u2013";
      if (fields.length > 2) tr.insertCell().textContent = depth(c) ?? "\u2013";
    }
  }
  prev.onclick = () => {
    page--;
    paint();
  };
  next.onclick = () => {
    page++;
    paint();
  };
  input.oninput = () => {
    page = 0;
    paint();
  };
  paint();
}
let details,
  detailSeq = 0;
function selectTab(name) {
  if (!details) return;
  for (const tab of $("tabs").children) tab.setAttribute("aria-pressed", String(tab.dataset.tab === name));
  const area = $("details");
  area.replaceChildren();
  area.scrollTop = 0;
  if (name === "Overview") overview(details);
  else if (name === "Calls") sampleCalls(details);
  else {
    const body = JSON.stringify(details.record, null, 2);
    const b = text("button", "Download variant JSON");
    b.insertAdjacentHTML("afterbegin", "[[download]]");
    b.onclick = () => download("variant-" + details.row.n + ".json", details.raw + "\n", "application/json");
    area.append(
      b,
      text("p", "Complete variant record including all sample calls, regardless of filters.", "full-record"),
      text("pre", body),
    );
  }
}
async function openDetail(index) {
  if (!pageRows[index]) return;
  current = index;
  const token = ++detailSeq,
    row = pageRows[index];
  details = null;
  $("detail-title").textContent = row.gene || row.kind || "Variant";
  $("detail-sub").textContent =
    meta.assembly +
    "  \u00b7  " +
    row.chr +
    ":" +
    number(row.pos) +
    "  \u00b7  " +
    alleles(row).join(" \u2192 ");
  $("detail-position").textContent =
    "Variant " + number((pageNum - 1) * pageSize() + index + 1) + " of " + number(total);
  const tags = $("detail-tags");
  tags.replaceChildren(badge(impacts[row.impact] + " impact", "i" + row.impact));
  if (row.consequence) tags.append(chipEffect(row.consequence));
  if (row.sig) tags.append(clinical(row.sig));
  if (row.kind) tags.append(badge(row.kind, "violet"));
  if (row.filter) tags.append(badge(row.filter, row.filter === "PASS" ? "green" : "slate"));
  $("back").disabled = index === 0 && pageNum <= 1;
  $("forward").disabled = (pageNum - 1) * pageSize() + index + 1 >= total;
  $("details").textContent = "Reading record\u2026";
  if (!$("detail").open) $("detail").showModal();
  try {
    const result = await ask("detail", row.n);
    if (token !== detailSeq) return;
    details = result;
    selectTab("Overview");
  } catch (e) {
    if (token === detailSeq) $("details").textContent = e.message;
  }
}
async function moveDetail(dir) {
  if (pageRows[current + dir]) return openDetail(current + dir);
  $("back").disabled = $("forward").disabled = true;
  await showPage(pageNum + dir);
  if ($("detail").open && pageRows.length) openDetail(dir === 1 ? 0 : pageRows.length - 1);
}
for (const tab of $("tabs").children) tab.onclick = () => selectTab(tab.dataset.tab);
$("back").onclick = () => moveDetail(-1);
$("forward").onclick = () => moveDetail(1);
$("close").onclick = () => $("detail").close();
$("detail").onclose = () => {
  details = null;
  detailSeq++;
  $("details").replaceChildren();
};
$("detail").onclick = (e) => {
  if (e.target === $("detail")) $("detail").close();
};
$("export").onclick = exportPage;
init();
