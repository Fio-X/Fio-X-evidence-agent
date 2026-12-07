// The fetch cache (new route, Rust agent; no switch of its own): newsroom_data_prepare keeps each whole download for its UTC day in a folder
// outside the run folder and answers the same request later that day from it. fetch is a stub serving the saved World Bank answers under
// scripts/fixtures/data_prepare/worldbank; the folder is injected per call (globalThis[Symbol.for("newsroom.fetchCacheTestDir")]: a folder, or
// null for off). The rules held: a hit sends nothing and leaves the data file, meta and origin record a download leaves, the origin also saying
// served_from "cache" and the first fetch time (a network download's origin carries its own fetch time); a miss is fetched and kept with its
// URL, time and sha256; an entry whose bytes do not match its sha256 stops the request (nothing written, nothing sent); an earlier day's entry is
// never read; a failed or timed-out download is never kept and fails as without the cache; with no folder injected the default is refused under
// a temp HOME or for a run under a temp folder; a folder in the run, another agent or NEWSROOM_DOWNLOAD_FROZEN=1 leave the cache unused. Each
// mutant patches the copy's source text and must turn the check that guards that rule red.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { stripTypeScriptTypes } from "node:module";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = fileURLToPath(new URL("..", import.meta.url));
const FX = join(ROOT, "scripts/fixtures/data_prepare/worldbank");
const fixture = (name) => readFileSync(join(FX, name));
const SOURCE_FILES = JSON.parse(readFileSync(join(FX, "SOURCE.json"), "utf8")).files;
let n = 0;
const ok = (cond, msg) => { assert.ok(cond, msg); n++; };

const tmp = mkdtempSync(join(tmpdir(), "fetch-cache-"));
process.on("exit", () => rmSync(tmp, { recursive: true, force: true }));
cpSync(join(ROOT, "runtime"), join(tmp, "runtime"), { recursive: true });
cpSync(join(ROOT, "config"), join(tmp, "config"), { recursive: true });
const stub = (name, source) => {
  mkdirSync(join(tmp, "node_modules", name), { recursive: true });
  writeFileSync(join(tmp, "node_modules", name, "package.json"), JSON.stringify({ name, type: "module", main: "index.js" }));
  writeFileSync(join(tmp, "node_modules", name, "index.js"), source);
};
stub("typebox", "const builder = () => ({});\nexport const Type = new Proxy({}, { get: () => builder });\n");
stub("@earendil-works/pi-ai", "export const StringEnum = () => ({});\n");
const piDir = join(tmp, "runtime", "pi");
const SOURCE = readFileSync(join(piDir, "newsroom.ts"), "utf8");
const HOST = "https://api.worldbank.org";
const IP = "http://8.8.8.8";
const swap = (from, to) => (text) => { assert.ok(text.includes(from), `mutant anchor missing: ${from}`); return text.split(from).join(to); };
let variant = 0;
// Every load is a fresh module: the host circuit and the repeat refusal are module state, so no scenario sees another's failures.
const load = async (patch = (text) => text) => {
  const file = join(piDir, `newsroom.fetch-cache-test-copy-${variant++}.mjs`);
  writeFileSync(file, stripTypeScriptTypes(patch(SOURCE).split(HOST).join(IP), { mode: "strip" }));
  return import(file);
};

// ---- stubbed network: the saved answers by their recorded URL; `fail` makes one URL fail (an HTTP status, a thrown error, or a hang) ----------
const routes = new Map(Object.entries(SOURCE_FILES).map(([name, entry]) => [entry.url.split(HOST).join(IP), () => fixture(name)]));
let fetchCalls = [];
let fail = null; // { match, kind: "http" | "throw" | "hang" }
globalThis.fetch = async (url, init) => {
  fetchCalls.push(String(url));
  if (fail && String(url).includes(fail.match)) {
    if (fail.kind === "http") return new Response("busy", { status: 503 });
    if (fail.kind === "throw") throw Object.assign(new TypeError("fetch failed"), { cause: Object.assign(new Error("connect ECONNREFUSED"), { code: "ECONNREFUSED" }) });
    return new Promise((_, reject) => init?.signal?.addEventListener("abort", () => reject(Object.assign(new Error("This operation was aborted"), { name: "AbortError" })), { once: true }));
  }
  const bytes = routes.get(String(url))?.();
  if (!bytes) return new Response("nope", { status: 404 });
  const res = new Response(bytes, { status: 200, headers: { "content-type": "application/json", "content-length": String(bytes.length) } });
  Object.defineProperty(res, "url", { value: String(url) });
  return res;
};
let runNumber = 0;
const newRun = () => {
  const dir = join(tmp, `run-${runNumber++}`);
  for (const d of ["data", "sources", "computations", "runtime/query-rows", "session"]) mkdirSync(join(dir, d), { recursive: true });
  process.env.NEWSROOM_ARTIFACT_DIR = dir;
  fetchCalls = [];
  return dir;
};
let cacheNumber = 0;
const newCache = () => join(tmp, `cache-${cacheNumber++}`);
const sha256Of = (bytes) => createHash("sha256").update(bytes).digest("hex");
const today = () => new Date().toISOString().slice(0, 10);
const registered = (mod) => { const tools = new Map(); mod.default(new Proxy({}, { get: (_, key) => (key === "registerTool" ? (tool) => tools.set(tool.name, tool) : () => {}) })); return tools; };
const csvRows = (dir, file) => readFileSync(join(dir, file), "utf8").trimEnd().split("\n");
const origins = (dir) => existsSync(join(dir, "data/origins")) ? readdirSync(join(dir, "data/origins")).map((name) => JSON.parse(readFileSync(join(dir, "data/origins", name), "utf8"))) : [];
const downloads = (dir) => origins(dir).filter((o) => o.origin === "download");
// The day folder's entries: { url -> { record, data } } (only whole pairs; a stray file is listed under `stray`).
const entries = (cache, day = today()) => {
  const folder = join(cache, day);
  const found = new Map();
  const names = existsSync(folder) ? readdirSync(folder) : [];
  for (const name of names.filter((item) => item.endsWith(".json"))) {
    const record = JSON.parse(readFileSync(join(folder, name), "utf8"));
    found.set(record.requested_url, { record, data: readFileSync(join(folder, name.replace(/\.json$/, ".data"))), name: name.replace(/\.json$/, "") });
  }
  return { found, names };
};
const ALIAS = existsSync(join("/System/Volumes/Data", tmp)) ? "/System/Volumes/Data" : null;
const Q5 = { provider: "worldbank", dataset: "SP.POP.65UP.TO.ZS", years: { start: 2015, end: 2025 } };
const INDICATOR = "/indicator/SP.POP.65UP.TO.ZS";
process.env.NEWSROOM_DATA_PREPARE = "1";
delete process.env.NEWSROOM_DOWNLOAD_FROZEN;
delete process.env.NEWSROOM_WB_STORE;
const ENV_KEYS = ["NEWSROOM_NEXT", "NEWSROOM_AGENT", "NEWSROOM_DOWNLOAD_FROZEN", "HOME"];
const TEST_DIR = Symbol.for("newsroom.fetchCacheTestDir");
const HOME0 = process.env.HOME;
// One newsroom_data_prepare call with the new route under the Rust agent and the given cache setting (undefined: unset); env overrides others.
const prepare = async (m, cache, env = {}) => {
  const saved = Object.fromEntries(ENV_KEYS.map((key) => [key, process.env[key]]));
  Object.assign(process.env, { NEWSROOM_NEXT: "1", NEWSROOM_AGENT: "rust" });
  if (cache === undefined) delete globalThis[TEST_DIR]; else globalThis[TEST_DIR] = cache;
  for (const [key, value] of Object.entries(env)) { if (key === "aliasRun") continue; if (value === undefined) delete process.env[key]; else process.env[key] = value; }
  const dir = newRun();
  if (env.aliasRun) process.env.NEWSROOM_ARTIFACT_DIR = ALIAS + dir;
  try {
    const out = await registered(m).get("newsroom_data_prepare").execute("a", Q5);
    return { dir, out, d: out.details, calls: [...fetchCalls], error: null };
  } catch (error) {
    return { dir, out: null, d: null, calls: [...fetchCalls], error: String(error?.message ?? error) };
  } finally {
    for (const key of ENV_KEYS) { if (saved[key] === undefined) delete process.env[key]; else process.env[key] = saved[key]; }
    delete globalThis[TEST_DIR];
    fail = null;
  }
};
const sameRows = (a, b) => JSON.stringify(csvRows(a.dir, a.d.filePath).sort()) === JSON.stringify(csvRows(b.dir, b.d.filePath).sort());
const without = (o, keys) => Object.fromEntries(Object.entries(o).filter(([key]) => !keys.includes(key)));

// ---- the checks every mutant is run against; each returns true when the rule holds -------------------------------------------------------
const checks = {
  // a miss is fetched and kept: one whole entry per URL asked, its bytes the answer's, with URL, final URL, first fetch time and sha256;
  // the run's own records are a download's, with no cache field
  missWrites: async (mk) => {
    const cache = newCache();
    const before = Date.now();
    const r = await prepare(await mk(), cache);
    const { found, names } = entries(cache);
    const asked = [...new Set(r.calls)];
    return !r.error && asked.some((u) => u.includes(INDICATOR)) && found.size === asked.length && names.length === 2 * asked.length
      && asked.every((url) => {
        const e = found.get(url);
        const at = Date.parse(e?.record.fetched_at);
        return e && e.record.sha256 === sha256Of(e.data) && e.record.bytes === e.data.length && e.record.final_url === url && e.record.content_type === "application/json"
          && at >= before - 1000 && at <= Date.now() && e.data.equals(routes.get(url)());
      })
      && downloads(r.dir).length === asked.length && downloads(r.dir).every((o) => o.served_from === undefined && o.fetched_at === found.get(o.requested_url)?.record.fetched_at);
  },
  // a hit sends nothing; the run gets the same rows, the same data files and metas, and each origin record is the download's plus
  // served_from "cache" and the entry's first fetch time (not this call's time)
  hitServes: async (mk) => {
    const cache = newCache();
    const first = await prepare(await mk(), cache);
    // the first fetch time is moved a little earlier (still today), so a call that wrote its own time would show
    const firstAt = new Date(Math.max(Date.parse(`${today()}T00:00:00.000Z`), Date.now() - 5000)).toISOString();
    for (const [, e] of entries(cache).found) writeFileSync(join(cache, today(), `${e.name}.json`), JSON.stringify({ ...e.record, fetched_at: firstAt }, null, 2) + "\n");
    const second = await prepare(await mk(), cache);
    if (first.error || second.error || second.calls.length !== 0 || !sameRows(first, second)) return false;
    const a = downloads(first.dir), b = downloads(second.dir);
    return a.length > 0 && b.length === a.length && b.every((o) => {
      const twin = a.find((x) => x.requested_url === o.requested_url);
      const bytes = readFileSync(join(second.dir, o.file));
      return twin && o.served_from === "cache" && o.fetched_at === firstAt && sha256Of(bytes) === o.sha256
        && JSON.stringify(without(o, ["served_from", "fetched_at"])) === JSON.stringify(without(twin, ["fetched_at"])) && typeof twin.fetched_at === "string"
        && readFileSync(join(second.dir, `${o.file}.meta.json`), "utf8") === readFileSync(join(first.dir, `${twin.file}.meta.json`), "utf8");
    });
  },
  // an entry whose bytes no longer match its sha256 (same length) stops the request: no fetch of that URL, no data file or origin for it
  changedRefused: async (mk) => {
    const cache = newCache();
    await prepare(await mk(), cache);
    const e = [...entries(cache).found.values()].find((x) => x.record.requested_url.includes(INDICATOR));
    const bytes = Buffer.from(e.data);
    bytes[10] = bytes[10] === 0x30 ? 0x31 : 0x30;
    writeFileSync(join(cache, today(), `${e.name}.data`), bytes);
    const r = await prepare(await mk(), cache);
    const dataFiles = readdirSync(join(r.dir, "data")).filter((name) => !name.endsWith(".meta.json") && name !== "origins");
    return /^FETCH_CACHE_CHANGED: /.test(r.error ?? "") && r.error.includes("no longer matches its recorded sha256")
      && !r.calls.some((u) => u.includes(INDICATOR)) && !downloads(r.dir).some((o) => o.requested_url.includes(INDICATOR))
      && !dataFiles.includes(`${e.record.sha256}.json`) && !dataFiles.includes(`${sha256Of(bytes)}.json`);
  },
  // a record that is not a whole record is refused the same way, never skipped
  brokenRecordRefused: async (mk) => {
    const cache = newCache();
    await prepare(await mk(), cache);
    const e = [...entries(cache).found.values()].find((x) => x.record.requested_url.includes(INDICATOR));
    writeFileSync(join(cache, today(), `${e.name}.json`), JSON.stringify({ ...e.record, sha256: undefined }));
    const r = await prepare(await mk(), cache);
    return /^FETCH_CACHE_CHANGED: /.test(r.error ?? "") && !r.calls.some((u) => u.includes(INDICATOR));
  },
  // an earlier day's entry is never read: the provider is asked, the run's records are plain downloads, today's entry is written and
  // the earlier day's folder is left as it was
  earlierDayIgnored: async (mk) => {
    const cache = newCache();
    await prepare(await mk(), cache);
    const yesterday = new Date(Date.now() - 86400000).toISOString().slice(0, 10);
    renameSync(join(cache, today()), join(cache, yesterday));
    const yAt = new Date(Date.now() - 86400000).toISOString();
    for (const [, e] of entries(cache, yesterday).found) writeFileSync(join(cache, yesterday, `${e.name}.json`), JSON.stringify({ ...e.record, fetched_at: yAt }, null, 2) + "\n");
    const kept = JSON.stringify([...entries(cache, yesterday).found.values()].map((e) => [e.record, sha256Of(e.data)]));
    const r = await prepare(await mk(), cache);
    return !r.error && r.calls.some((u) => u.includes(INDICATOR)) && downloads(r.dir).every((o) => o.served_from === undefined)
      && entries(cache).found.size === new Set(r.calls).size
      && JSON.stringify([...entries(cache, yesterday).found.values()].map((e) => [e.record, sha256Of(e.data)])) === kept;
  },
  // a failed download (an HTTP status, a connection failure) is never kept, and fails with the very error it gives with the cache off
  failureNotKept: async (mk) => {
    for (const kind of ["http", "throw"]) {
      const cache = newCache();
      fail = { match: INDICATOR, kind };
      const on = await prepare(await mk(), cache);
      fail = { match: INDICATOR, kind };
      const off = await prepare(await load(), null);
      if (!on.error || on.error !== off.error) return false;
      if ([...entries(cache).found.keys()].some((u) => u.includes(INDICATOR))) return false;
      if (entries(cache).names.some((name) => name.endsWith(".tmp"))) return false;
    }
    return true;
  },
  // the cache is used only with its folder named or defaulted outside a temp folder and the run folder, on the new route under the Rust agent,
  // and never with frozen downloads: every other setting asks the provider and writes nothing anywhere
  offSettings: async (mk) => {
    const cache = newCache();
    await prepare(await mk(), cache);
    const kept = JSON.stringify(entries(cache).names.sort());
    const home = join(tmp, `home-${cacheNumber++}`);
    mkdirSync(home, { recursive: true });
    const aliasHome = join(tmp, `home-${cacheNumber++}`);
    mkdirSync(aliasHome, { recursive: true });
    const settings = [
      [null, {}], ["relative/cache", {}],
      [cache, { NEWSROOM_AGENT: undefined }], [cache, { NEWSROOM_AGENT: "pi" }], [cache, { NEWSROOM_DOWNLOAD_FROZEN: "1" }],
      [undefined, { HOME: home }],
      // a temp HOME with the run outside the temp folders by its name (macOS reaches the same folder through /System/Volumes/Data)
      ...(ALIAS ? [[undefined, { HOME: home, aliasRun: true }]] : []),
      // a HOME outside the temp folders by its name (macOS reaches the same folder through /System/Volumes/Data) with the run under a temp folder
      ...(ALIAS ? [[undefined, { HOME: ALIAS + aliasHome }]] : []),
    ];
    for (const [value, env] of settings) {
      const r = await prepare(await mk(), value, env);
      if (r.error || !r.calls.some((u) => u.includes(INDICATOR)) || downloads(r.dir).some((o) => o.served_from !== undefined)) return false;
      if (value === "relative/cache" && existsSync(join(process.cwd(), "relative"))) return false;
    }
    // a folder inside the run folder: the run is made first, so the folder is named after it
    const inside = await (async () => {
      const saved = process.env.NEWSROOM_ARTIFACT_DIR;
      const next = join(tmp, `run-${runNumber}`);
      const r = await prepare(await mk(), join(next, "cache"));
      process.env.NEWSROOM_ARTIFACT_DIR = saved;
      return !r.error && r.calls.some((u) => u.includes(INDICATOR)) && !existsSync(join(next, "cache"));
    })();
    return inside && JSON.stringify(entries(cache).names.sort()) === kept && !existsSync(join(home, ".local")) && !existsSync(join(aliasHome, ".local"));
  },
  // a hit passes the host circuit like a fetch: after three failed requests to the host, today's entry is refused with the block, nothing sent
  blockedHostRefused: async (mk) => {
    const cache = newCache();
    await prepare(await mk(), cache);
    const m = await mk();
    for (let i = 0; i < 3; i++) { fail = { match: "8.8.8.8", kind: "throw" }; await prepare(m, newCache()); }
    const r = await prepare(m, cache);
    return /^SOURCE_ACCESS_BLOCKED: /.test(r.error ?? "") && r.calls.length === 0 && downloads(r.dir).length === 0;
  },
  // a download that times out is never kept and fails with the timeout as without the cache (the limit is shortened in this copy only)
  timeoutNotKept: async (mk) => {
    const short = swap("const DOWNLOAD_TIMEOUT_MS = 30_000;", "const DOWNLOAD_TIMEOUT_MS = 300;");
    const cache = newCache();
    fail = { match: INDICATOR, kind: "hang" };
    const on = await prepare(await mk(short), cache);
    fail = { match: INDICATOR, kind: "hang" };
    const off = await prepare(await load(short), null);
    const strip = (text) => String(text).replace(/\d+\.\d s/g, "N s");
    return /DOWNLOAD_TIMEOUT/.test(on.error ?? "") && strip(on.error) === strip(off.error) && ![...entries(cache).found.keys()].some((u) => u.includes(INDICATOR));
  },
};

// mk(extra) loads a fresh copy of the source under test (the real one, or a mutant), with `extra` patched on top.
const maker = (patch = (text) => text) => (extra = (text) => text) => load((text) => extra(patch(text)));
for (const [name, check] of Object.entries(checks)) ok(await check(maker()), `${name} held on the real source`);
process.env.HOME = HOME0;

// ---- mutants: each breaks one rule in a copy of the source and must turn its check red --------------------------------------------------
const mutants = [
  ["no sha256 check on a hit", swap("if (bytes.byteLength !== entry.bytes || sha256Hex(bytes) !== entry.sha256) throw refuse", "if (bytes.byteLength !== entry.bytes) throw refuse"), "changedRefused"],
  ["a broken record is skipped", swap("if (!whole) throw refuse(", "if (!whole) return null; if (false) throw refuse("), "brokenRecordRefused"],
  ["this call's time on a hit", swap("served_from: \"cache\", fetched_at: cached.entry.fetched_at", "served_from: \"cache\", fetched_at: new Date().toISOString()"), "hitServes"],
  ["no served_from on a hit", swap("...(cached ? { served_from: \"cache\", fetched_at: cached.entry.fetched_at } :", "...(cached ? { fetched_at: cached.entry.fetched_at } :"), "hitServes"],
  ["no fetch time on a network download", swap(" : viaCache && fetchCacheRoute() && !frozen ? { fetched_at: fetchedAt.toISOString() } : {}),", " : {}),"), "missWrites"],
  ["the network's own time on a hit", swap("...(cached ? { served_from: \"cache\", fetched_at: cached.entry.fetched_at } :", "...(cached ? { served_from: \"cache\", fetched_at: fetchedAt.toISOString() } :"), "hitServes"],
  ["any day is read", swap("const day = fetchCacheDay(new Date());\n  const { key, data, record } = fetchCachePaths(dir, request, day);", "const day = (await readdir(dir).catch(() => [])).sort()[0] ?? fetchCacheDay(new Date());\n  const { key, data, record } = fetchCachePaths(dir, request, day);"), "earlierDayIgnored"],
  ["a failed request is kept", swap("if (bodyPhase && !timedOut && !cached) sourceAccessCircuit.recordSuccess(answeredHost);", "if (cacheDir) await fetchCacheWrite(cacheDir, request, { final_url: params.url, content_type: null }, Buffer.from(\"failed\"), new Date());\n    if (bodyPhase && !timedOut && !cached) sourceAccessCircuit.recordSuccess(answeredHost);"), "failureNotKept"],
  ["the cache under another agent", swap("return nextRouteEnabled() && process.env.NEWSROOM_AGENT === \"rust\" && !downloadFrozenEnabled();", "return nextRouteEnabled() && !downloadFrozenEnabled();"), "offSettings"],
  ["the cache under frozen downloads", swap("return nextRouteEnabled() && process.env.NEWSROOM_AGENT === \"rust\" && !downloadFrozenEnabled();", "return nextRouteEnabled() && process.env.NEWSROOM_AGENT === \"rust\";"), "offSettings"],
  ...(ALIAS ? [["the default under a temp HOME", swap("if ([dir, resolve(root)].some(", "if ([resolve(root)].some("), "offSettings"]] : []),
  ...(ALIAS ? [["the default for a run under a temp folder", swap("if ([dir, resolve(root)].some(", "if ([dir].some("), "offSettings"]] : []),
  ["a folder inside the run", swap("if (dir === run || dir.startsWith(run + sep) || run.startsWith(dir + sep)) return null;", ""), "offSettings"],
  ["a hit skips the host circuit", swap("      try { sourceAccessCircuit.assertAvailable(host); }\n      catch (error: any) { throw sourceAccessCircuit.recordFailure(\"network evidence fetch\", error, host); }\n", ""), "blockedHostRefused"],
  ["a timed-out request is kept", swap("const counted = timedOut && bodyPhase ?", "if (timedOut && cacheDir) await fetchCacheWrite(cacheDir, request, { final_url: params.url, content_type: null }, Buffer.from(\"\"), new Date());\n    const counted = timedOut && bodyPhase ?"), "timeoutNotKept"],
];
let red = 0;
for (const [label, patch, name] of mutants) {
  patch(SOURCE);
  let held;
  try { held = await checks[name](maker(patch)); } catch { held = false; }
  process.env.HOME = HOME0;
  assert.equal(held, false, `mutant "${label}" left ${name} green`);
  red++;
}
console.log(`PASS test_fetch_cache: ${n} checks, ${red} mutants went red`);
process.exit(0);
