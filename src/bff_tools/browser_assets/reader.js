const { SQLiteFactory, SQLite, VFS, wasm } = waSqlite;

// Use the picked file directly. Neither the HTML nor the worker imports the database into memory.
class PickedFile extends VFS.Base {
  name = "picked-file";
  reader = new FileReaderSync();
  bytes = 0;
  reads = 0;
  constructor(file) {
    super();
    this.file = file;
  }
  xOpen(name, id, flags, out) {
    if (!(flags & VFS.SQLITE_OPEN_MAIN_DB) || !(flags & VFS.SQLITE_OPEN_READONLY)) return VFS.SQLITE_CANTOPEN;
    out.setInt32(0, VFS.SQLITE_OPEN_READONLY, true);
    return VFS.SQLITE_OK;
  }
  xDeviceCharacteristics() {
    return VFS.SQLITE_IOCAP_IMMUTABLE;
  }
  xAccess(name, flags, out) {
    out.setInt32(0, 0, true);
    return VFS.SQLITE_OK;
  }
  xFileSize(id, out) {
    out.setBigInt64(0, BigInt(this.file.size), true);
    return VFS.SQLITE_OK;
  }
  xRead(id, data, offset) {
    try {
      const bytes = this.reader.readAsArrayBuffer(this.file.slice(offset, offset + data.length));
      this.bytes += bytes.byteLength;
      this.reads++;
      data.set(new Uint8Array(bytes));
      if (bytes.byteLength < data.length) {
        data.fill(0, bytes.byteLength);
        return VFS.SQLITE_IOERR_SHORT_READ;
      }
      return VFS.SQLITE_OK;
    } catch {
      return VFS.SQLITE_IOERR;
    }
  }
  xClose() {
    return VFS.SQLITE_OK;
  }
}

let sql, db, vfs, meta, engine;
let mask,
  sampleName,
  sampleRows,
  cacheKey = "",
  total = 0;
let payloadIndex, payload;
let annotationKeys, panelMask, activePanel;
const panels = new Map();
async function query(sqlText, params = []) {
  const { rows, columns } = await sql.execWithParams(db, sqlText, params);
  return rows.map((row) => Object.fromEntries(columns.map((name, i) => [name, row[i]])));
}
async function scalar(q, params = []) {
  const { rows } = await sql.execWithParams(db, q, params);
  return rows[0]?.[0];
}
async function unzip(bytes, limit) {
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
  const reader = stream.getReader(),
    chunks = [];
  let size = 0;
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    size += value.length;
    if (size > limit) {
      reader.cancel();
      throw Error("Oversized data block");
    }
    chunks.push(value);
  }
  const output = new Uint8Array(size);
  let i = 0;
  for (const chunk of chunks) {
    output.set(chunk, i);
    i += chunk.length;
  }
  return output;
}
async function openFile(file) {
  const header = new DataView(new FileReaderSync().readAsArrayBuffer(file.slice(0, 100)));
  if (header.byteLength !== 100 || header.getUint32(68) !== 1111901745 || header.getUint32(60) !== 1)
    throw Error("This is not a BFFtools browser database (v1). Choose variants.sqlite.");
  engine = await SQLiteFactory({ wasmBinary: wasm, locateFile: (name) => name });
  sql = SQLite.Factory(engine);
  vfs = new PickedFile(file);
  sql.vfs_register(vfs, false);
  db = await sql.open_v2("variants.sqlite", SQLite.SQLITE_OPEN_READONLY, vfs.name);
  await sql.exec(
    db,
    "PRAGMA trusted_schema=OFF; PRAGMA temp_store=MEMORY; PRAGMA cache_size=-16384; PRAGMA query_only=ON;",
  );
  sql.create_function(db, "sample_match", 2, SQLite.SQLITE_UTF8, 0, (ctx, args) => {
    const gt = mask[sql.value_int(args[0]) - 1],
      wanted = sql.value_int(args[1]);
    sql.result_int(ctx, Number(!!gt && (!wanted || gt === wanted)));
  });
  sql.create_function(db, "panel_match", 1, SQLite.SQLITE_UTF8, 0, (ctx, args) => {
    sql.result_int(ctx, panelMask[sql.value_int(args[0]) - 1] || 0);
  });
  meta = JSON.parse(await scalar("SELECT info FROM meta LIMIT 1"));
  if (
    !Number.isSafeInteger(meta.total) ||
    meta.total < 0 ||
    meta.total > file.size ||
    !meta.contigs ||
    !meta.panels
  )
    throw Error("Missing browser metadata");
  return { meta, size: file.size, engineVersion: await scalar("SELECT sqlite_version()") };
}

async function setSample(name) {
  if (sampleName === name) return;
  if (!name) {
    mask = sampleRows = null;
  } else {
    const packed = await scalar("SELECT mask FROM samples WHERE name=?", [name]);
    if (!packed) throw Error("Unknown biosample ID. Select a matching ID or clear this filter.");
    const bytes = await unzip(packed, meta.total);
    if (bytes.length !== meta.total) throw Error("Invalid sample index");
    mask = bytes;
    sampleRows = null;
  }
  sampleName = name;
}

// An imported list is local to this worker. Keep just the matching gene keys
// per list and one byte per variant for the currently active panel.
async function importPanel(file) {
  if (!file.name.toLowerCase().endsWith(".lst") || file.size > 5 * 1024 * 1024)
    throw Error("Choose a .lst file of at most 5 MB with one gene symbol per line.");
  const name = file.name.slice(0, -4);
  const genes = new Set();
  for (const raw of (await file.text()).split(/\r?\n/)) {
    const symbol = raw.trim();
    if (!symbol || symbol.startsWith("#")) continue;
    if (/[,;/|\s]/.test(symbol)) throw Error("Expected one gene symbol per line in " + file.name);
    genes.add(symbol.toUpperCase());
  }
  if (!genes.size) throw Error("No gene symbols in " + file.name);
  annotationKeys ??= (await query("SELECT DISTINCT key FROM hits WHERE key >= 'g:' AND key < 'g;'")).map(
    (row) => row.key,
  );
  const keys = annotationKeys.filter((k) =>
    k
      .slice(2)
      .split(/[,;/|\s]+/)
      .some((token) => genes.has(token) || token.split("-").some((part) => genes.has(part))),
  );
  const id = "local:" + name;
  panels.set(id, keys);
  activePanel = null;
  cacheKey = "";
  return { id, name, genes: genes.size };
}

async function setPanel(id) {
  if (activePanel === id) return;
  const keys = panels.get(id);
  const matches = keys ? new Uint8Array(meta.total) : null;
  if (keys) {
    for await (const st of sql.statements(db, "SELECT n FROM hits WHERE key=?")) {
      for (const key of keys) {
        sql.bind_collection(st, [key]);
        while ((await sql.step(st)) === SQLite.SQLITE_ROW) {
          matches[sql.column_int(st, 0) - 1] = 1;
        }
        await sql.reset(st);
      }
    }
  }
  panelMask = matches;
  activePanel = id;
  sampleRows = null;
}

function parseSearch(value, hit, clause) {
  const input = value.trim();
  if (!input) return;
  const region = input.replace(/,/g, "").match(/^(?:chr)?([^: ]+):(\d+)(?:[-.]+(\d+))?$/i);
  if (region && !/^clinvar:/i.test(input)) {
    const chr = Object.keys(meta.contigs).find((s) => s.toUpperCase() === region[1].toUpperCase());
    const from = Number(region[2]),
      to = Number(region[3] || region[2]);
    if (!chr || from < 1 || from > to)
      throw Error("Check the assembly, chromosome and 1-based position range.");
    clause("v.chr=? AND v.pos BETWEEN ? AND ?", chr, from, to);
  } else if (/^rs\d+$/i.test(input)) hit("r:" + input.toLowerCase());
  else if (/^(?:clinvar:)?\d+$/i.test(input)) hit("c:" + input.replace(/^clinvar:/i, ""));
  else if (/^(?:chr)?[^_]+_\d+_/i.test(input)) {
    const id = input.replace(/^chr/i, "").toUpperCase();
    const [chrom, pos] = id.split("_");
    clause("v.chr=? AND v.pos=? AND v.vid=?", chrom, Number(pos), "chr" + id);
  } else hit("g:" + input.toUpperCase());
}

async function page({ filters: f, offset, limit, order, desc }) {
  await setSample(f.sample);
  await setPanel(f.panel);
  const hits = [],
    clauses = [],
    params = [];
  const hit = (key) => hits.push(key);
  function clause(code, ...values) {
    clauses.push(code);
    params.push(...values);
  }
  parseSearch(f.q, hit, clause);
  if (f.panel && !panelMask) hit(f.panel === "*" ? "panel-report" : "p:" + f.panel.slice(2));
  if (f.impact) clause("v.impact=?", Number(f.impact));
  if (f.clinvar) clause("v.cv<>''");
  if (f.clinical) hit("s:" + f.clinical);
  if (f.qual) clause("v.qual>=?", Number(f.qual));
  if (f.pass) clause("v.filter='PASS'");
  if (f.type) clause("v.kind=?", f.type);
  if (f.af) clause(f.missing ? "(v.af IS NULL OR v.af<=?)" : "v.af<=?", Number(f.af) / 100);
  if (f.gt && !mask) clause(f.gt === "2" ? "v.hom>0" : "v.het>0");
  const defaultSort = order === "n" && !desc;
  const free = !hits.length && !clauses.length;
  const gt = Number(f.gt || 0);
  const key = JSON.stringify(f);
  const countChanged = cacheKey !== key;
  const select = "SELECT v.* FROM sites v ";
  let rows;
  if (free && defaultSort) {
    if (mask || panelMask) {
      if (countChanged || !sampleRows || sampleRows.wanted !== gt) {
        sampleRows = new Uint32Array(meta.total);
        sampleRows.wanted = gt;
        total = 0;
        for (let i = 0; i < meta.total; i++) {
          if (panelMask && !panelMask[i]) continue;
          if (!mask || (mask[i] && (!gt || mask[i] === gt))) sampleRows[total++] = i + 1;
        }
      }
      const ids = Array.from(sampleRows.subarray(offset, Math.min(total, offset + limit)));
      rows = ids.length
        ? await query(select + "WHERE n IN (" + ids.map(() => "?").join(",") + ") ORDER BY n", ids)
        : [];
    } else {
      total = meta.total;
      rows = await query(select + "WHERE n>? ORDER BY n LIMIT ?", [offset, limit]);
    }
  } else {
    if (mask) clause("sample_match(v.n,?)", gt);
    if (panelMask) clause("panel_match(v.n)");
    let from = " FROM sites v ";
    if (hits.length) {
      from = " FROM hits h CROSS JOIN sites v ON v.n=h.n ";
      clauses.unshift("h.key=?");
      params.unshift(hits.shift());
      for (const k of hits) clause("EXISTS(SELECT 1 FROM hits h2 WHERE h2.key=? AND h2.n=v.n)", k);
    }
    const where = clauses.length ? " WHERE " + clauses.join(" AND ") : "";
    const field = ["n", "pos", "impact", "carriers", "qual", "af", "gene"].includes(order) ? order : "n";
    const sort =
      (field === "n" && from.includes("hits") ? "h.n" : "v." + field) +
      (desc ? " DESC" : " ASC") +
      (field === "n" ? "" : " NULLS LAST, v.n");
    if (countChanged)
      total =
        free && !mask && !panelMask
          ? meta.total
          : from.includes("hits") && clauses.length === 1
            ? await scalar("SELECT count(*) FROM hits WHERE key=?", params)
            : await scalar("SELECT count(*)" + from + where, params);
    rows = await query("SELECT v.*" + from + where + " ORDER BY " + sort + " LIMIT ? OFFSET ?", [
      ...params,
      limit,
      offset,
    ]);
  }
  cacheKey = key;
  for (const row of rows) row.sampleGT = mask?.[row.n - 1] || 0;
  return { total, rows };
}

async function detail(n) {
  const row = (await query("SELECT * FROM sites WHERE n=?", [n]))[0];
  if (!row) throw Error("Variant not found");
  if (payloadIndex !== row.block) {
    const blob = await scalar("SELECT body FROM payload WHERE block=?", [row.block]);
    payload = new TextDecoder()
      .decode(await unzip(blob, 64 * 1024 * 1024))
      .trimEnd()
      .split("\n");
    payloadIndex = row.block;
  }
  const record = JSON.parse(payload[row.slot]);
  if (record.variantInternalId !== row.vid) throw Error("Variant index mismatch");
  return { row, record, raw: payload[row.slot] };
}

async function handle({ id, action, args }) {
  const t = performance.now(),
    before = vfs?.bytes || 0,
    calls = vfs?.reads || 0;
  try {
    let result;
    switch (action) {
      case "open":
        result = await openFile(args);
        break;
      case "page":
        result = await page(args);
        break;
      case "detail":
        result = await detail(args);
        break;
      case "importPanel":
        result = await importPanel(args);
        break;
      case "samples":
        result = (
          await query("SELECT name FROM samples WHERE name>=? AND name<? ORDER BY name LIMIT 40", [
            args,
            args + "\uffff",
          ])
        ).map((s) => s.name);
        break;
      case "genes":
        const k = "g:" + args.toUpperCase();
        result = (
          await query("SELECT DISTINCT key FROM hits WHERE key>=? AND key<? ORDER BY key LIMIT 12", [
            k,
            k + "\uffff",
          ])
        ).map((x) => x.key.slice(2));
        break;
      default:
        throw Error("Unknown request");
    }
    postMessage({
      id,
      result,
      stats: {
        action,
        ms: performance.now() - t,
        bytes: vfs.bytes - before,
        reads: vfs.reads - calls,
        heap: engine.HEAPU8.length,
      },
    });
  } catch (e) {
    postMessage({ id, error: e.message || String(e) });
  }
}

let queue = Promise.resolve();
onmessage = (event) => {
  queue = queue.then(() => handle(event.data));
};
