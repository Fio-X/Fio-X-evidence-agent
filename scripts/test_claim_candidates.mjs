#!/usr/bin/env node
// Candidate conclusions of the new route (runtime/pi/claim_candidates.mjs), driven through the runtime's own claim path: templates filled by the real
// fillClaimTemplate from rows DuckDB returned, registered by the real duckdb_query -> record_claim, "a candidate is not a source" judged by the real
// normalizeArtifactRefs. Loads newsroom.ts from a type-stripped copy; DuckDB runs the SQL; no network, no provider.
// Usage: node scripts/test_claim_candidates.mjs
import "./group_env_pin.mjs";
import { makeTestTmp } from "./tmp_helper.mjs";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { stripTypeScriptTypes } from "node:module";
import { join, relative } from "node:path";
import { fileURLToPath } from "node:url";
import { classifyArtifact } from "../runtime/pi/groups.mjs";
import * as cand from "../runtime/pi/claim_candidates.mjs";

const { buildCandidates, materializeCandidates, sheetRecord, writeSheet, pickCandidates, stoppedState, dataStop, SHEET_PREFIX } = cand;
const ROOT = fileURLToPath(new URL("..", import.meta.url));
const SOURCE = readFileSync(join(ROOT, "runtime/pi/claim_candidates.mjs"), "utf8");
const tmp = makeTestTmp("claim-candidates-");
const stub = (name, source) => {
  mkdirSync(join(tmp, "node_modules", name), { recursive: true });
  writeFileSync(join(tmp, "node_modules", name, "package.json"), JSON.stringify({ name, type: "module", main: "index.js" }));
  writeFileSync(join(tmp, "node_modules", name, "index.js"), source);
};
cpSync(join(ROOT, "runtime"), join(tmp, "runtime"), { recursive: true });
cpSync(join(ROOT, "config"), join(tmp, "config"), { recursive: true });
stub("typebox", "const builder = () => ({});\nexport const Type = new Proxy({}, { get: () => builder });\n");
stub("@earendil-works/pi-ai", "export const StringEnum = () => ({});\n");
const pi = join(tmp, "runtime", "pi");
writeFileSync(join(pi, "newsroom.test-copy.mjs"), stripTypeScriptTypes(readFileSync(join(pi, "newsroom.ts"), "utf8"), { mode: "strip" }));
const mod = await import(join(pi, "newsroom.test-copy.mjs"));
const { runInTool } = await import(join(pi, "groups.mjs"));
const tools = new Map();
mod.default(new Proxy({}, { get: (_, key) => (key === "registerTool" ? (tool) => tools.set(tool.name, tool) : () => {}) }));
process.env.NEWSROOM_TOOL_PROFILE = "full";
process.env.NEWSROOM_CLAIM_SQL_LINT = "1"; // the stricter claim path: no constant typed into a select list, no generated rows

let passed = 0;
const check = (label) => { passed += 1; console.log(`PASS ${label}`); };
const sha = (bytes) => createHash("sha256").update(bytes).digest("hex");
const walk = (dir) => (existsSync(dir) ? readdirSync(dir, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(join(dir, e.name)) : [join(dir, e.name)])) : []);
const tree = (dir) => Object.fromEntries(walk(dir).filter((f) => relative(dir, f) !== "runtime/cross-call-report.jsonl").map((f) => [relative(dir, f), sha(readFileSync(f))]).sort());

// A fixed table with a time column and a tie at the top of the latest year (the tied name that sorts first is listed second).
const CSV = ["geo,year,val",
  "ZZ,2015,30", "AA,2015,25", "FR,2015,20", "DE,2015,10.5", "PL,2015,5",
  "ZZ,2023,40", "AA,2023,40", "FR,2023,24", "DE,2023,21", "PL,2023,10"].join("\n") + "\n";
const fresh = (csv = CSV) => {
  const art = join(makeTestTmp("claim-candidates-run-"), "run");
  for (const dir of ["data", "computations", "sources", "runtime/query-rows", "shadow"]) mkdirSync(join(art, dir), { recursive: true });
  cpSync(join(ROOT, "config"), join(art, "config"), { recursive: true });
  process.env.NEWSROOM_ARTIFACT_DIR = art;
  const ref = `data/${sha(csv)}.csv`;
  writeFileSync(join(art, ref), csv);
  writeFileSync(join(art, `${ref}.meta.json`), JSON.stringify({ schema_version: "0.7.0", bytes: Buffer.byteLength(csv), sha256: sha(csv), file: ref }, null, 2) + "\n");
  const runSql = async (sql) => {
    const r = spawnSync(process.env.NEWSROOM_DUCKDB_BIN || "duckdb", ["-json", ":memory:", "-c", sql], { cwd: art, encoding: "utf8" });
    if (r.status !== 0) throw new Error(`DUCKDB_QUERY_FAILED: ${String(r.stderr).split("\n")[0]}`);
    return JSON.parse(r.stdout.trim() || "[]"); // like the runtime's queryDuckDb: output that is not JSON (NaN, inf) is an error
  };
  return { art, ref, runSql };
};
const fill = (template, rows) => mod.fillClaimTemplate(template, rows);
const run = fresh();
const specs = buildCandidates({ ref: run.ref, dimension: "geo", measure: "val", time: "year" });
const { candidates, dropped } = await materializeCandidates({ specs, runSql: run.runSql, fill });
const registerIn = (r) => async (c) => {
  const text = fill(c.template, await r.runSql(c.sql)).text; // the claim sentence is filled again from the rows, never taken from the sheet; nothing is written yet
  const q = await tools.get("duckdb_query").execute("q", { sql: c.sql });
  const comp = relative(r.art, q.details.path ?? q.details.artifact);
  const rec = await tools.get("record_claim").execute("c", { claim: text, claim_kind: c.claim_kind, status: "supported", source_refs: [r.ref], computation_refs: [comp] });
  return { claim_id: rec.details.claimId, verified: rec.details.verification?.publishable === true };
};
const claimsOf = (art) => (existsSync(join(art, "claims.jsonl")) ? readFileSync(join(art, "claims.jsonl"), "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l)) : []);

// 1. which templates apply, and the sheet's sentences
// every place rose: the largest fall has no row (a fall only among places that fell, review 11-08), so it is no candidate
assert.equal(candidates.length, 7, `7 candidates with a time column; dropped: ${JSON.stringify(dropped)}`);
assert.deepEqual(dropped, [{ kind: "change_largest_fall", why: "the SQL returned no rows" }]);
assert.deepEqual(candidates.map((c) => c.id), ["c1", "c2", "c3", "c4", "c5", "c6", "c7"]);
assert.deepEqual(candidates.map((c) => c.kind), ["rank_top", "rank_bottom", "extreme_gap", "top_to_bottom_ratio", "share_of_total", "change_largest_rise", "change_total"]);
assert.equal(buildCandidates({ ref: run.ref, dimension: "geo", measure: "val" }).length, 5, "no time column: no change candidates, no year placeholders");
for (const s of buildCandidates({ ref: run.ref, dimension: "geo", measure: "val" })) assert.doesNotMatch(s.template, /year/);
for (const c of candidates) {
  assert.doesNotMatch(c.template, /\d/, `${c.id} template holds no digit`);
  assert.match(c.sql, new RegExp(`FROM '${run.ref}'`), `${c.id} reads the data file`);
  assert.doesNotMatch(c.sql, /\bprepared\b/);
}
check("8 templates, 7 with rows here (5 without a time column), each reads the data file and holds no typed number");

// 2. the sentences come from DuckDB's rows, through the real filler
const text = Object.fromEntries(candidates.map((c) => [c.kind, c.text]));
assert.equal(text.rank_top, "AA has the highest val in 2023: 40.", "tie broken by name in the SQL, not by file order");
assert.equal(text.rank_bottom, "PL has the lowest val in 2023: 10.");
assert.equal(text.extreme_gap, "The gap between the highest and the lowest val in 2023 is 30.");
assert.equal(text.share_of_total, "AA accounts for 29.6 percent of the total in 2023.");
assert.equal(text.change_total, "The total val changed by 49.2 percent from 2015 to 2023.");
assert.match(text.change_largest_rise, /^(AA|ZZ) changed the most upward from 2015 to 2023: from \d+ to 40\.$/);
check("sentences are filled by fillClaimTemplate from the rows DuckDB returned (ties broken by the SQL's own ORDER BY)");
{
  const signed = fresh(["geo,val", "DE,707.6", "FR,373.2", "SE,-6.7"].join("\n") + "\n");
  const out = await materializeCandidates({ specs: buildCandidates({ ref: signed.ref, dimension: "geo", measure: "val" }), runSql: signed.runSql, fill });
  assert.ok(!out.candidates.some((c) => c.kind === "top_to_bottom_ratio"), "no ratio over a lowest at or below zero");
  assert.ok(out.dropped.some((d) => d.kind === "top_to_bottom_ratio"), JSON.stringify(out.dropped));
  assert.ok(out.candidates.some((c) => c.kind === "extreme_gap"), "the gap still reads");
  process.env.NEWSROOM_ARTIFACT_DIR = run.art;
}
check("a lowest value at or below zero gives no top-to-bottom ratio; the gap stays");
const ties = await run.runSql(candidates[0].sql);
assert.deepEqual(ties.map((r) => r.name), ["AA"]);
check("a tie at the top returns the name that sorts first, whatever the file order");

// 3. the real claim path: pick, register, verify. Unselected leave nothing in computations/ or claims.
const before = tree(run.art);
assert.deepEqual(before, tree(run.art));
const beforeSheet = tree(run.art);
const sheetPath = await writeSheet(candidates, (p, record) => runInTool("newsroom_data_prepare", () => mod.__writeArtifactIfAbsentForTest(p, record)));
const afterSheet = tree(run.art);
assert.deepEqual(Object.keys(afterSheet).filter((k) => !(k in beforeSheet)), [sheetPath], "the sheet is the only new file");
assert.equal(Object.keys(afterSheet).filter((k) => k.startsWith("computations/")).length, 0);
assert.equal(claimsOf(run.art).length, 0);
check("building and writing the sheet adds one file under shadow/ and no computation, no claim");
const picks = ["c1", "c5", "c7"];
const registered = [];
const reg = registerIn(run);
const result = await pickCandidates({ candidates, picks, register: async (c) => { registered.push(c.id); return reg(c); } });
assert.equal(result.status, "ok", JSON.stringify(result));
assert.deepEqual(registered, picks);
const claims = claimsOf(run.art);
assert.equal(claims.length, 3);
assert.deepEqual(claims.map((c) => c.claim), picks.map((id) => candidates.find((c) => c.id === id).text), "the recorded claim is the sheet's sentence, word for word");
assert.ok(claims.every((c) => c.status === "supported" || c.verification?.publishable === true));
assert.equal(Object.keys(tree(run.art)).filter((k) => k.startsWith("computations/")).length, 3, "only the picked left a computation");
check("picked candidates register and verify through duckdb_query + record_claim, claim text equal to the sheet text; unselected leave nothing");

// 4. a candidate is not evidence: the real reference gate refuses the sheet whatever the spelling
const gate = (rel, kind) => mod.__normalizeArtifactRefsForTest([rel], kind);
writeFileSync(join(run.art, "shadow", "x.json"), "{}\n");
const spellings = [sheetPath, `./${sheetPath}`, "data/../shadow/x.json", "computations/../shadow/x.json", "sources/../shadow/x.json"];
for (const rel of spellings) {
  assert.ok(existsSync(join(run.art, rel)), `${rel} exists, so the refusal below is the prefix rule, not a missing file`);
  for (const kind of ["source", "computation"]) {
    await assert.rejects(() => gate(rel, kind), /must point into/, `${kind} reference ${rel}`);
  }
}
assert.deepEqual(await gate(run.ref, "source"), [run.ref], "control: a data file is a source");
const compFile = `computations/${readdirSync(join(run.art, "computations"))[0]}`;
assert.deepEqual(await gate(compFile, "computation"), [compFile], "control: a computation is a computation");
assert.deepEqual(classifyArtifact(sheetPath), { kind: "observation", owner: "knowledge" });
check("the real normalizeArtifactRefs refuses the sheet (4 spellings plus sources/..) as source and as computation");

// 5. the old shapes would stop the run at R2: each is refused by the real runtime
for (const [name, template, pattern] of [
  ["typed number", "FR has the highest val in 2023: 40.", /typed number/],
  ["number word", "The three highest in {first.year}: {first.name}.", /number word/],
]) {
  assert.throws(() => fill(template, [{ name: "FR", year: 2023 }]), pattern, name);
}
const bare = await pickCandidates({ candidates: [{ id: "c1", kind: "x", claim_kind: "comparative", sql: "SELECT geo AS name, val AS value FROM prepared ORDER BY val DESC LIMIT 1", text: "FR has the highest val: 40." }, ...candidates.slice(1, 3).map((c, i) => ({ ...c, id: `c${i + 2}` }))], picks: ["c1", "c2", "c3"], register: reg });
assert.equal(bare.reason, "claim_replay_failed");
assert.equal(bare.candidate, "c1");
check("old shapes are refused by the real runtime: typed number, number word, bare table name (STOPPED claim_replay_failed)");

// 6. two ways to break a registration: both stop the run, nothing already on disk changes
{
  const r = fresh();
  const rows = await r.runSql(buildCandidates({ ref: r.ref, dimension: "geo", measure: "val", time: "year" })[0].sql);
  const good = (await materializeCandidates({ specs: buildCandidates({ ref: r.ref, dimension: "geo", measure: "val", time: "year" }), runSql: r.runSql, fill })).candidates;
  assert.ok(rows.length === 1);
  const doRegister = registerIn(r);
  const first = await doRegister(good[0]);
  assert.equal(first.verified, true);
  const kept = tree(r.art);
  // a typed number in the template: the real filler refuses it
  const typed = { ...good[1], template: good[1].template.replace("lowest", "lowest (10)") };
  const stopTyped = await pickCandidates({ candidates: good, picks: ["c2", "c1", "c3"], register: (c) => doRegister(c.id === "c2" ? typed : c) });
  assert.deepEqual([stopTyped.status, stopTyped.reason, stopTyped.candidate], ["STOPPED", "claim_replay_failed", "c2"]);
  assert.match(stopTyped.detail, /typed number/);
  const tamperedSql = { ...good[2], sql: good[2].sql.replace(`'${r.ref}'`, "prepared") };
  const stopSql = await pickCandidates({ candidates: good, picks: ["c3", "c1", "c2"], register: (c) => doRegister(c.id === "c3" ? tamperedSql : c) });
  assert.deepEqual([stopSql.status, stopSql.reason, stopSql.candidate], ["STOPPED", "claim_replay_failed", "c3"]);
  console.log(`INFO bare table name, error seen: ${stopSql.detail}`);
  assert.deepEqual(tree(r.art), kept, "after both stops the run folder is byte-identical to before");
}
check("a sentence with a typed number and a SQL on a bare table both stop the run; files written before stay byte-identical");

// 7. a zero total drops the share candidate (listed, not silent); a failing SQL is not swallowed
{
  const zero = fresh(["geo,year,val", "AA,2015,0", "BB,2015,0", "AA,2023,0", "BB,2023,0"].join("\n") + "\n");
  const out = await materializeCandidates({ specs: buildCandidates({ ref: zero.ref, dimension: "geo", measure: "val", time: "year" }), runSql: zero.runSql, fill });
  assert.ok(out.dropped.some((d) => d.kind === "share_of_total"), JSON.stringify(out.dropped));
  assert.ok(out.candidates.length >= 3);
  for (const c of out.candidates) assert.doesNotMatch(c.text, /null|nan|undefined|infinity/i, `${c.id}: ${c.text}`);
  console.log(`INFO zero table dropped: ${out.dropped.map((d) => d.kind).join(", ")}`);
  await assert.rejects(() => materializeCandidates({ specs: [{ kind: "x", sql: "SELECT nope FROM", template: "{first.name}" }], runSql: zero.runSql, fill }));
}
check("a zero total drops the candidates it cannot fill (listed in dropped); a failing SQL is raised");

// 8. identifiers and determinism
assert.throws(() => buildCandidates({ ref: run.ref, dimension: 'geo"; DROP TABLE x; --', measure: "val" }), /plain identifier/);
assert.throws(() => buildCandidates({ ref: run.ref, dimension: "geo", measure: "val FROM y" }), /plain identifier/);
assert.throws(() => buildCandidates({ ref: "computations/x.json", dimension: "geo", measure: "val" }), /data\/ file name/);
assert.throws(() => buildCandidates({ ref: "data/../x.csv'; --", dimension: "geo", measure: "val" }), /data\/ file name/);
assert.deepEqual(buildCandidates({ ref: run.ref, dimension: "geo", measure: "val", time: "year" }), specs);
assert.equal(sheetRecord(candidates).path, sheetRecord((await materializeCandidates({ specs, runSql: run.runSql, fill })).candidates).path);
check("identifiers and the data reference are validated; same input, same specs and same sheet path");

// 9. the sheet is a record: candidate_only, under shadow/, no verification field, never read back
{
  const { path, record } = sheetRecord(candidates);
  assert.ok(path.startsWith(SHEET_PREFIX) && SHEET_PREFIX.startsWith("shadow/"));
  assert.equal(record.candidate_only, true);
  assert.deepEqual(Object.keys(record.candidates[0]).sort(), ["id", "kind", "sql", "template", "text"]);
  assert.doesNotMatch(JSON.stringify(record), /verified|publishable|claim_id/);
  assert.doesNotMatch(SOURCE, /node:fs|readFile|createReadStream|\bimport\(/);
  assert.deepEqual(Object.keys(cand).filter((k) => /read|load|open|reference/i.test(k)), []);
  let awaited = false;
  await writeSheet(candidates, async () => { await new Promise((r) => setTimeout(r, 5)); awaited = true; });
  assert.equal(awaited, true, "writeSheet waits for the write");
}
check("the sheet is candidate_only under shadow/, carries no verification field, the module has no reader and awaits its write");

// 10. picks
const spy = () => { const seen = []; return { seen, register: async (c) => { seen.push(c.id); return { claim_id: `claim-${c.id}`, verified: true }; } }; };
for (const [name, p] of [["number", [1, 2, 3]], ["numbered form", ["1", "2", "3"]], ["hash form", ["#1", "#2", "#3"]], ["unknown id", ["c1", "c2", "c99"]], ["duplicate", ["c1", "c1", "c2"]], ["too few", ["c1", "c2"]], ["too many", ["c1", "c2", "c3", "c4", "c5", "c6"]], ["not a list", "c1"]]) {
  const s = spy();
  const r = await pickCandidates({ candidates, picks: p, register: s.register });
  assert.equal(r.status, "refused", name);
  assert.deepEqual(s.seen, [], `${name}: nothing registered`);
}
{
  const s = spy();
  const r = await pickCandidates({ candidates, picks: ["c3", "c1", "c5"], register: s.register });
  assert.equal(r.status, "ok");
  assert.deepEqual(s.seen, ["c3", "c1", "c5"], "only the picked, in pick order");
  const seen = [];
  const stop = await pickCandidates({ candidates, picks: ["c1", "c2", "c3"], register: async (c) => { seen.push(c.id); return c.id === "c2" ? { claim_id: "x", verified: false } : { claim_id: `claim-${c.id}`, verified: true }; } });
  assert.deepEqual(stop, { status: "STOPPED", reason: "claim_replay_failed", step: "picks", kept_artifacts: true, candidate: "c2", claim_id: "x", registered: ["claim-c1"] });
  assert.deepEqual(seen, ["c1", "c2"], "no request after the stop");
  const thrown = await pickCandidates({ candidates, picks: ["c1", "c2", "c3"], register: async () => { throw new Error("DUCKDB_QUERY_FAILED: boom"); } });
  assert.equal(thrown.reason, "claim_replay_failed");
  assert.match(thrown.detail, /boom/);
}
check("picks: literal ids only (number, numbered, # forms, unknown, duplicate, count refused); only the picked are registered; a failed or throwing registration stops");

// 10b. a cut table (newsroom_data_prepare's narrow: the top codes of the open dimension and its total row)
{
  const head = "citizen,year,val";
  const members = ["AF,2023,50", "VE,2023,40", "SY,2023,30", "AF,2015,20", "VE,2015,25", "SY,2015,5"];
  const plain = [head, ...members, "TOTAL,2023,200", "TOTAL,2015,90"].join("\n") + "\n";
  const mixed = [head, ...members, "TOTAL,2023,200", "TOTAL,2015,90", "EU27_2020,2023,150", "EXT_EU27_2020,2023,190", "EU27_2020,2015,60"].join("\n") + "\n";
  const cut = { members: ["AF", "VE", "SY"], total: "TOTAL" };
  const made = async (csv, c) => {
    const r = fresh(csv);
    return { r, out: await cand.programCandidates({ ref: r.ref, dimensions: ["citizen"], measure: "val", time: "year", times: 2, runSql: r.runSql, fill, seriesMaxRows: 80, ...(c ? { cut: c } : {}) }) };
  };
  const a = await made(plain, cut);
  assert.deepEqual(a.out.conclusions.map((c) => c.kind), ["rank_top", "cut_top_share", "cut_members_share", "cut_members_largest_change", "cut_total_change"]);
  assert.deepEqual(a.out.conclusions.map((c) => c.text), ["AF has the highest val in 2023: 50.", "AF accounts for 25 percent of the total in 2023.", "The top 3 by val together account for 60 percent of the total in 2023.", "Of the top 3 in 2023, AF changed most: from 20 in 2015 to 50.", "The total val went from 90 in 2015 to 200 in 2023."]);
  for (const c of a.out.conclusions) assert.doesNotMatch(c.template, /\d/, `${c.kind} template holds no digit: the program fills the count`);
  assert.deepEqual(a.out.dropped.map((d) => d.kind).sort(), ["change_largest_fall", "change_largest_rise", "change_total", "extreme_gap", "rank_bottom", "share_of_total", "top_to_bottom_ratio"]);
  check("a cut table offers only the highest, two shares of its own total row and two changes worded within the cut, the count filled from the rows");
  for (const c of a.out.conclusions.slice(3)) {
    const years = Object.fromEntries(cand.fillCandidate(c.template, await a.r.runSql(c.sql)).bindings.map((b) => [b.column, b.value]));
    assert.deepEqual([years.from_year, years.to_year].map(Number), [2015, 2023], `${c.kind} binds both end years from the rows`);
  }
  const moved = async (rows, c = cut) => (await made([head, ...rows, "TOTAL,2023,200", "TOTAL,2015,90"].join("\n") + "\n", c)).out;
  const fall = await moved(["AF,2023,50", "VE,2023,40", "SY,2023,30", "AF,2015,20", "VE,2015,25", "SY,2015,70"]);
  assert.equal(fall.conclusions.find((c) => c.kind === "cut_members_largest_change").text, "Of the top 3 in 2023, SY changed most: from 70 in 2015 to 30.", "the largest change in either direction, not the top member");
  const tie = await moved(["AF,2023,50", "VE,2023,40", "SY,2023,30", "AF,2015,15", "VE,2015,5", "SY,2015,10"]);
  assert.match(tie.conclusions.find((c) => c.kind === "cut_members_largest_change").text, /^Of the top 3 in 2023, AF changed most/, "a tie goes to the code that sorts first");
  const gap = await moved(["AF,2023,50", "VE,2023,40", "SY,2023,30", "AF,2015,20", "VE,2015,25"]);
  assert.ok(!gap.conclusions.some((c) => c.kind === "cut_members_largest_change"), "a member with no value at the first time drops the member change: the top 3 never compares 2");
  assert.ok(gap.dropped.some((d) => d.kind === "cut_members_largest_change" && /selects a null value/.test(d.why)), JSON.stringify(gap.dropped));
  assert.ok(gap.conclusions.some((c) => c.kind === "cut_total_change"));
  const one = fresh([head, "AF,2023,50", "VE,2023,40", "SY,2023,30", "TOTAL,2023,200"].join("\n") + "\n");
  const once = await cand.programCandidates({ ref: one.ref, dimensions: ["citizen"], measure: "val", time: "year", times: 1, runSql: one.runSql, fill, seriesMaxRows: 80, cut });
  assert.deepEqual(once.conclusions.map((c) => c.kind), ["rank_top", "cut_top_share", "cut_members_share"], "one time value: no change is offered, and the first three ids do not move");
  assert.ok(["cut_members_largest_change", "cut_total_change"].every((kind) => once.dropped.some((d) => d.kind === kind && /one time value/.test(d.why))));
  check("the member change is the largest absolute change among the members (ties by code); a member with no first-time value drops it; one time value offers no change");
  const b = await made(mixed, cut);
  assert.deepEqual(b.out.conclusions.map((c) => c.text), a.out.conclusions.map((c) => c.text), "EU27_2020, EXT_EU27_2020 and TOTAL in the rows never reach the numerator or the ranking");
  assert.deepEqual(await b.r.runSql(b.out.conclusions[0].series_sql), await a.r.runSql(a.out.conclusions[0].series_sql));
  check("aggregate and total codes in the file leave the cut's slice, ranking and numerators unchanged");
  const none = await made(plain, { members: cut.members, total: null });
  assert.deepEqual(none.out.conclusions.map((c) => c.kind), ["rank_top", "cut_members_largest_change"]);
  assert.ok(none.out.dropped.some((d) => d.kind === "cut_top_share" && /no total row/.test(d.why)));
  const absent = await made([head, ...members].join("\n") + "\n", cut);
  assert.deepEqual(absent.out.conclusions.map((c) => c.kind), ["rank_top", "cut_members_largest_change"], "a total code the file lacks gives no share and no total change: the sum of the cut never stands in");
  assert.throws(() => buildCandidates({ ref: a.r.ref, dimensions: ["citizen"], measure: "val", time: "year", cut: { members: ["AF"], total: "AF" } }), /outside its members/);
  assert.throws(() => buildCandidates({ ref: a.r.ref, dimensions: ["citizen"], measure: "val", time: "year", cut: { members: ["A'F"], total: null } }), /member codes/);
  check("a cut with no total row, or a total the file lacks, offers no share; a bad cut is refused");
  const uncut = await made(mixed);
  assert.ok(!uncut.out.conclusions.some((c) => [...cand.SUM_KINDS, "cut_top_share", "cut_members_share"].includes(c.kind)), "an uncut table still offers no sum and no cut share");
  assert.ok(!buildCandidates({ ref: a.r.ref, dimension: "geo", measure: "val", time: "year" }).some((s) => s.kind.startsWith("cut_")));
  assert.deepEqual(buildCandidates({ ref: a.r.ref, dimension: "geo", measure: "val", time: "year" }).map((s) => s.sql), specs.map((s) => s.sql.replaceAll(run.ref, a.r.ref)), "uncut SQL is as before");
  check("the cut kinds appear only on a cut table; uncut tables offer no sum kind and keep their SQL");
  process.env.NEWSROOM_ARTIFACT_DIR = a.r.art; // the claim path writes in the run that holds the cut file
  const reg = registerIn(a.r);
  const done = await pickCandidates({ candidates: a.out.conclusions, picks: ["c1", "c2", "c3"], register: reg });
  assert.equal(done.status, "ok", JSON.stringify(done));
  assert.equal(claimsOf(a.r.art).length, 3, "ok means each of the three verified on the real claim path (a failed verification stops)");
  check("the three cut claims register and verify through duckdb_query and record_claim");
}

// 10c. a scoped table (a World Bank narrow: only the economies the program chose by a registered rule)
{
  const csv = ["country_iso3,year,val", "IND,2024,2.0", "CHN,2024,8.0", "USA,2024,14.0", "IND,2015,1.5", "CHN,2015,7.0", "USA,2015,16.0"].join("\n") + "\n";
  const scope = { prefix: "Among the most populous economies, " };
  const made = async (s) => {
    const r = fresh(csv);
    return { r, out: await cand.programCandidates({ ref: r.ref, dimensions: ["country_iso3"], measure: "val", time: "year", times: 2, runSql: r.runSql, fill, seriesMaxRows: 80, ...(s ? { scope: s } : {}) }) };
  };
  const a = await made(scope);
  const plain = await made();
  assert.ok(a.out.conclusions.length >= cand.PICK_MIN, "a scoped table still offers enough candidates to pick from");
  assert.ok(a.out.conclusions.every((c) => c.template.startsWith(scope.prefix) && c.text.startsWith(scope.prefix)), "every template and sentence starts with the registered words");
  assert.ok(!a.out.conclusions.some((c) => cand.SUM_KINDS.includes(c.kind)), "no sum kind on a scoped table");
  assert.ok(a.out.dropped.filter((d) => cand.SUM_KINDS.includes(d.kind)).every((d) => /not the world's/.test(d.why)));
  assert.deepEqual(a.out.conclusions.map((c) => c.kind), plain.out.conclusions.map((c) => c.kind), "the scope changes the wording, not which kinds are offered");
  assert.deepEqual(a.out.conclusions.map((c) => c.sql), plain.out.conclusions.map((c) => c.sql.replaceAll(plain.r.ref, a.r.ref)), "nor any SQL");
  assert.equal(a.out.conclusions.find((c) => c.kind === "extreme_gap").template.slice(scope.prefix.length, scope.prefix.length + 8), "the gap ", "a template that starts with a word is lowercased after the prefix");
  assert.ok(plain.out.conclusions.every((c) => !c.template.startsWith("Among")), "without a scope the templates are as before");
  assert.deepEqual(buildCandidates({ ref: a.r.ref, dimension: "geo", measure: "val", time: "year" }), specs.map((s) => ({ ...s, sql: s.sql.replaceAll(run.ref, a.r.ref), ...(s.series_sql ? { series_sql: s.series_sql.replaceAll(run.ref, a.r.ref) } : {}) })), "unscoped specs are as before");
  for (const bad of [{ prefix: "Among the 8 most populous economies, " }, { prefix: "Among {n} economies, " }, { prefix: "Of the most populous economies, " }, { prefix: "Among the most populous economies" }, {}, "Among x, "]) {
    assert.throws(() => buildCandidates({ ref: a.r.ref, dimension: "country_iso3", measure: "val", time: "year", scope: bad }), /scope's prefix/, JSON.stringify(bad));
  }
  assert.throws(() => buildCandidates({ ref: a.r.ref, dimension: "country_iso3", measure: "val", time: "year", scope, cut: { members: ["IND"], total: null } }), /cut or a scope/);
  check("a scoped table: every template starts with its registered words, no sum kind, same kinds and SQL; a prefix with a number, a placeholder or another form is refused");
  process.env.NEWSROOM_ARTIFACT_DIR = a.r.art;
  const reg = registerIn(a.r);
  const done = await pickCandidates({ candidates: a.out.conclusions, picks: ["c1", "c2", "c3"], register: reg });
  assert.equal(done.status, "ok", JSON.stringify(done));
  assert.ok(claimsOf(a.r.art).length === 3 && claimsOf(a.r.art).every((claim) => String(claim.claim).includes("Among the most populous economies")), "the three scoped claims register and verify with their words");
  check("the scoped claims register and verify through duckdb_query and record_claim");
}

// 10d. every kind has a series: the chart step reads a claim's computation_refs[1] (the rows its chart draws), and the claim cites one only when its
// candidate has a series_sql. Every table form: plain, without time, two varying columns, an alias, a cut with and without its total, a scope.
{
  const head = "citizen,year,val";
  const cutCsv = [head, "AF,2023,50", "VE,2023,40", "SY,2023,30", "AF,2015,20", "VE,2015,25", "SY,2015,5", "TOTAL,2023,200", "TOTAL,2015,90"].join("\n") + "\n";
  const pairCsv = ["orig,dest,year,val", "DE,FR,2015,3", "DE,PL,2015,4", "FR,PL,2015,1", "DE,FR,2023,6", "DE,PL,2023,2", "FR,PL,2023,5"].join("\n") + "\n";
  const isoCsv = ["country_iso2,year,val", "DE,2015,3", "FR,2015,4", "PL,2015,1", "DE,2023,6", "FR,2023,2", "PL,2023,5"].join("\n") + "\n";
  const forms = [
    ["plain", CSV, { dimensions: ["geo"], time: "year", times: 2 }],
    ["no time", CSV.split("\n").filter((l) => !l.includes(",2015,")).join("\n"), { dimensions: ["geo"], times: 1 }],
    ["two varying columns", pairCsv, { dimensions: ["orig", "dest"], time: "year", times: 2 }],
    ["iso2 alias", isoCsv, { dimensions: ["country_iso2"], time: "year", times: 2, entity: "country_iso2" }],
    ["cut with its total", cutCsv, { dimensions: ["citizen"], time: "year", times: 2, cut: { members: ["AF", "VE", "SY"], total: "TOTAL" } }],
    ["cut without a total", cutCsv, { dimensions: ["citizen"], time: "year", times: 2, cut: { members: ["AF", "VE", "SY"], total: null } }],
    ["scope", isoCsv, { dimensions: ["country_iso2"], time: "year", times: 2, scope: { prefix: "Among the most populous economies, " } }],
  ];
  const seen = new Set();
  for (const [label, csv, form] of forms) {
    const r = fresh(csv);
    const { times, ...spec } = form;
    for (const s of buildCandidates({ ref: r.ref, measure: "val", ...spec })) assert.ok(s.series_sql, `${label}: ${s.kind} has no series_sql`);
    const out = await cand.programCandidates({ ref: r.ref, measure: "val", ...form, runSql: r.runSql, fill, seriesMaxRows: 80 });
    assert.ok(out.conclusions.length > 0, `${label}: offers candidates`);
    for (const c of out.conclusions) {
      assert.ok(c.series_sql, `${label}: ${c.kind} is offered without a series`);
      assert.ok((await r.runSql(c.series_sql)).length > 1, `${label}: ${c.kind} series draws more than one row`);
      seen.add(c.kind);
    }
  }
  assert.ok(["cut_members_largest_change", "cut_total_change", "change_largest_rise", "extreme_gap"].every((kind) => seen.has(kind)), [...seen].join(", "));
  check(`every candidate kind has a series_sql, and every offered one draws its rows (${forms.length} table forms, ${seen.size} offered kinds)`);
}

// 10d. one place over the years (a World Bank country, a Eurostat geo with a fixed freq): one line, its move, its highest and lowest year
{
  const shapes = [
    { name: "World Bank", header: ["country", "date", "value"], dims: ["country"], time: "date", measure: "value", rows: [["SAU", "2016", "17.4"], ["SAU", "2020", "26.0"], ["SAU", "2025", "35.5"], ["SAU", "2018", "20.1"]], place: "SAU" },
    { name: "Eurostat", header: ["freq", "geo", "TIME_PERIOD", "OBS_VALUE"], dims: ["freq", "geo"], time: "TIME_PERIOD", measure: "OBS_VALUE", rows: [["A", "DE", "2015", "4.2"], ["A", "DE", "2019", "3.1"], ["A", "DE", "2023", "3.0"]], place: "DE" },
  ];
  for (const s of shapes) {
    const roles = cand.detectRoles({ header: s.header, rows: s.rows, dimensions: s.dims, time: s.time, measure: s.measure, emptyStop: true });
    assert.equal(roles.ok, true, `${s.name}: ${roles.problem}`);
    assert.deepEqual([roles.one, roles.dimensions, roles.times], [true, [s.dims[s.dims.length - 1]], s.rows.length], `${s.name}: the place column is the entity`);
    const old = cand.detectRoles({ header: s.header, rows: s.rows, dimensions: s.dims, time: s.time, measure: s.measure });
    assert.match(old.problem, /every dimension holds one code/, `${s.name}: the old route stops as before`);
    const once = cand.detectRoles({ header: s.header, rows: s.rows.slice(0, 1), dimensions: s.dims, time: s.time, measure: s.measure, emptyStop: true });
    assert.match(once.problem, /every dimension holds one code/, `${s.name}: one time value is nothing to compare`);
    const csv = [s.header.join(","), ...s.rows.map((r) => r.join(","))].join("\n") + "\n";
    const r = fresh(csv);
    const out = await cand.programCandidates({ ref: r.ref, dimensions: roles.dimensions, measure: s.measure, time: s.time, times: roles.times, runSql: r.runSql, fill, seriesMaxRows: 80, one: true });
    assert.deepEqual(out.conclusions.map((c) => c.kind), [...cand.ONE_KINDS], `${s.name}: ${JSON.stringify(out.dropped)}`);
    assert.ok(out.conclusions.length >= cand.PICK_MIN);
    const vals = s.rows.map((row) => Number(row[row.length - 1]));
    const years = s.rows.map((row) => row[s.header.indexOf(s.time)]);
    const first = years.indexOf([...years].sort()[0]), last = years.indexOf([...years].sort().at(-1));
    const text = (k) => out.conclusions.find((c) => c.kind === k).text;
    assert.ok(text("one_change").startsWith(`${s.place}'s `) && text("one_change").includes(`in ${years[first]} to`) && text("one_change").endsWith(`in ${years[last]}.`), text("one_change"));
    assert.ok(text("one_peak").includes(`highest in ${years[vals.indexOf(Math.max(...vals))]}`), text("one_peak"));
    assert.ok(text("one_low").includes(`lowest in ${years[vals.indexOf(Math.min(...vals))]}`), text("one_low"));
    assert.ok(out.conclusions.every((c) => !/highest .* is|times the lowest|gap between|percent of the total/.test(c.text)), "nothing ranks across places");
    const series = await r.runSql(out.conclusions[0].series_sql);
    assert.deepEqual(series.map((row) => String(row.year)), [...years].sort(), `${s.name}: the series is the whole line in time order`);
    process.env.NEWSROOM_ARTIFACT_DIR = r.art;
    const done = await pickCandidates({ candidates: out.conclusions, picks: ["c1", "c2", "c3"], register: registerIn(r) });
    assert.equal(done.status, "ok", JSON.stringify(done));
    assert.equal(claimsOf(r.art).length, 3, `${s.name}: the three verify on the real claim path`);
  }
  assert.throws(() => cand.buildOnePlace({ ref: "data/x.csv", dimensions: ["geo", "freq"], measure: "v", time: "t" }), /one place column/);
  assert.throws(() => cand.buildOnePlace({ ref: "data/x.csv", dimensions: ["geo"], measure: "v" }), /one place column/);
  check("one place over the years (World Bank country, Eurostat geo with a fixed freq): new route only, three one-place kinds that verify; one time value or the old route stops as before");
}

// 10b. a dimension's whole (the program's registered totals and aggregates, sent as `wholes`) is never ranked among its own parts: the by-month
// companion of a cut (citizen codes = the cut's members and TOTAL, no cut of its own) and a two-dimension flow table (siec TOTAL beside its fuels)
{
  const monthly = ["citizen,month,val", "AF,2025-01,6905", "SY,2025-01,9000", "ER,2025-01,800", "TOTAL,2025-01,75940",
    "AF,2025-12,8480", "SY,2025-12,4000", "ER,2025-12,715", "TOTAL,2025-12,57340"].join("\n") + "\n";
  const flow = ["nrg_bal,siec,year,val", "FC_TRA_E,TOTAL,2024,60000", "FC_TRA_E,O4000XBIO,2024,44738.3", "FC_TRA_E,G3000,2024,900",
    "FC_IND_E,TOTAL,2024,50000", "FC_IND_E,O4000XBIO,2024,3000", "FC_IND_E,G3000,2024,20000", "FC_E,TOTAL,2024,242423.8", "FC_E,O4000XBIO,2024,47738.3", "FC_E,G3000,2024,20900"].join("\n") + "\n";
  const shapes = [
    { name: "by-month citizen", csv: monthly, dims: ["citizen"], time: "month", times: 2, sent: [{ dimension: "citizen", codes: ["TOTAL"] }], whole: { citizen: ["TOTAL"] }, top: "AF has the highest val in 2025-12: 8480.", fall: "SY changed the most downward from 2025-01 to 2025-12: from 9000 to 4000." },
    { name: "flow siec x nrg_bal", csv: flow, dims: ["nrg_bal", "siec"], time: "year", times: 1, sent: [{ dimension: "siec", codes: ["TOTAL"] }, { dimension: "nrg_bal", codes: ["FC_E", "FC_OTH_E"] }], whole: { nrg_bal: ["FC_E"], siec: ["TOTAL"] }, top: "FC_TRA_E / O4000XBIO has the highest val in 2024: 44738.3." },
  ];
  for (const sh of shapes) {
    const r = fresh(sh.csv);
    const [header, ...lines] = sh.csv.trim().split("\n").map((l) => l.split(","));
    const wholes = mod.fileWholes(sh.sent, header, lines);
    assert.deepEqual(wholes, sh.whole, `${sh.name}: the sent codes the file holds, a code it lacks (FC_OTH_E) left off`);
    const roles = cand.detectRoles({ header, rows: mod.withoutWholes(wholes, header, lines), dimensions: sh.dims, time: sh.time, measure: "val", emptyStop: true });
    assert.ok(roles.ok, JSON.stringify(roles));
    assert.deepEqual(roles.dimensions, sh.dims, `${sh.name}: every dimension still varies without its whole`);
    const ask = (w) => cand.programCandidates({ ref: r.ref, dimensions: roles.dimensions, measure: "val", time: sh.time, times: sh.times, runSql: r.runSql, fill, seriesMaxRows: 80, ...(w ? { wholes: w } : {}) });
    const before = await ask();
    assert.ok(before.conclusions.some((c) => /TOTAL|FC_E /.test(c.text)), `${sh.name}: without wholes a whole is ranked (the bug): ${before.conclusions.map((c) => c.text).join(" | ")}`);
    const out = await ask(wholes);
    for (const c of out.conclusions) {
      assert.doesNotMatch(c.text, /TOTAL|FC_E\b/, `${sh.name}: ${c.kind} names no whole`);
      for (const row of await r.runSql(c.sql)) assert.ok(!Object.values(row).some((v) => /^(TOTAL|FC_E)$|\/ TOTAL$|^FC_E \//.test(String(v))), `${sh.name}: ${c.kind} reads no whole row`);
      if (c.series_sql) for (const row of await r.runSql(c.series_sql)) assert.doesNotMatch(String(row.name), /TOTAL|FC_E\b/, `${sh.name}: the chart series holds no whole`);
    }
    assert.equal(out.conclusions.find((c) => c.kind === "rank_top").text, sh.top);
    if (sh.fall) assert.equal(out.conclusions.find((c) => c.kind === "change_largest_fall").text, sh.fall);
    const gap = out.conclusions.find((c) => c.kind === "extreme_gap");
    assert.ok(gap && !/56625|242423/.test(gap.text), `${sh.name}: the gap is between parts: ${gap?.text}`);
    assert.deepEqual(out.dropped.filter((d) => d.kind === "whole_codes").map((d) => d.why.split(":")[0]), Object.entries(sh.whole).map(([d, c]) => `${d} ${c.join(", ")}`));
    process.env.NEWSROOM_ARTIFACT_DIR = r.art;
    const done = await pickCandidates({ candidates: out.conclusions, picks: out.conclusions.slice(0, 3).map((c) => c.id), register: registerIn(r) });
    assert.equal(done.status, "ok", JSON.stringify(done));
    assert.equal(claimsOf(r.art).length, 3, `${sh.name}: the picks verify on the real claim path`);
  }
  // a dimension fixed to its total, or holding one part beside it, is read as before; nothing sent, nothing left out
  const [h, ...rows] = ["siec,geo,year,val", "TOTAL,FR,2024,5", "TOTAL,DE,2024,6"].map((l) => l.split(","));
  assert.equal(mod.fileWholes([{ dimension: "siec", codes: ["TOTAL"] }], h, rows), undefined, "siec fixed to TOTAL (q3's main): kept");
  const [h2, ...rows2] = ["citizen,year,val", "TOTAL,2024,9", "AF,2024,3"].map((l) => l.split(","));
  assert.equal(mod.fileWholes([{ dimension: "citizen", codes: ["TOTAL"] }], h2, rows2), undefined, "one part beside the total: kept, as before");
  assert.equal(mod.fileWholes(undefined, h2, rows2), undefined);
  assert.equal(mod.fileWholes([{ dimension: "nope", codes: ["TOTAL"] }], h2, rows2), undefined);
  assert.throws(() => buildCandidates({ ref: "data/x.csv", dimensions: ["citizen"], measure: "val", time: "year", wholes: { geo: ["TOTAL"] } }), /varying columns/);
  assert.throws(() => buildCandidates({ ref: "data/x.csv", dimensions: ["citizen"], measure: "val", time: "year", wholes: { citizen: ["T'OTAL"] } }), /its codes/);
  assert.deepEqual(buildCandidates({ ref: "data/x.csv", dimensions: ["citizen"], measure: "val", time: "year" }), buildCandidates({ ref: "data/x.csv", dimensions: ["citizen"], measure: "val", time: "year", wholes: undefined }), "no wholes: the same specs as before");
  check("wholes: a registered total or aggregate is left out of both slices on two data shapes (by-month citizen, flow siec x nrg_bal), named in dropped; the picks verify; a dimension fixed to its total is read as before");
}

// 10c. composition (the program's one registered whole of a column, and the file's other codes of it as parts): a share's denominator is the whole
// row's own value, never a sum of codes; the sheet shows the name table's names and the measure word, never a code or the column name, and a code with
// no name or a name with a digit drops its candidate. Two data shapes: one country by source (q2: siec TOTAL beside its fuels) and members by fuel
// (q3: geo x siec, each member's own TOTAL row). The claim sentence, its SQL and its bindings stay the codes'.
{
  // the parts add up to 100, the whole is 200 (so a sum of the codes as the whole would read 50.0, not 25.0), and B000 equals the sum of A000 and C000
  const bySource = ["siec,year,OBS_VALUE", "TOTAL,2015,180", "A000,2015,40", "B000,2015,60", "C000,2015,20",
    "TOTAL,2024,200", "A000,2024,30", "B000,2024,50", "C000,2024,20"].join("\n") + "\n";
  const byMember = ["geo,siec,year,OBS_VALUE", "FR,TOTAL,2024,100", "FR,G3000,2024,20", "FR,RA000,2024,30",
    "DK,TOTAL,2024,50", "DK,G3000,2024,5", "DK,RA000,2024,40", "PL,TOTAL,2024,200", "PL,G3000,2024,30", "PL,RA000,2024,20"].join("\n") + "\n";
  const NAMES = { siec: { A000: "煤", B000: "天然气", C000: "可再生能源", G3000: "天然气", RA000: "可再生能源" }, geo: { FR: "法国", DK: "丹麦", PL: "波兰" } };
  const shapes = [
    { name: "one country by source", csv: bySource, dims: ["siec"], times: 2, sent: [{ dimension: "siec", codes: ["TOTAL"] }],
      comp: { dim: "siec", whole: "TOTAL", parts: ["A000", "B000", "C000"] }, share: 25,
      claim: "B000 accounts for 25 percent of the total OBS VALUE in 2024, the largest share.", shown: "天然气 accounts for 25 percent of the total 能源供应 in 2024, the largest share." },
    { name: "members by fuel", csv: byMember, dims: ["geo", "siec"], times: 1, sent: [{ dimension: "siec", codes: ["TOTAL"] }],
      comp: { dim: "siec", whole: "TOTAL", parts: ["G3000", "RA000"] }, share: 80,
      claim: "Of each member's own total OBS VALUE in 2024, the largest share is DK / RA000: 80 percent.", shown: "Of each member's own total 能源供应 in 2024, the largest share is 丹麦 / 可再生能源: 80 percent." },
  ];
  for (const sh of shapes) {
    const r = fresh(sh.csv);
    const [header, ...lines] = sh.csv.trim().split("\n").map((l) => l.split(","));
    const wholes = mod.fileWholes(sh.sent, header, lines);
    const comp = cand.filePartsOfWhole(wholes, header, lines);
    assert.deepEqual(comp, sh.comp, `${sh.name}: the composition is the one whole and the file's other codes of its column`);
    const roles = cand.detectRoles({ header, rows: mod.withoutWholes(wholes, header, lines), dimensions: sh.dims, time: "year", measure: "OBS_VALUE", emptyStop: true });
    assert.ok(roles.ok, JSON.stringify(roles));
    const ask = (extra = {}) => cand.programCandidates({ ref: r.ref, dimensions: roles.dimensions, measure: "OBS_VALUE", time: "year", times: sh.times, runSql: r.runSql, fill, seriesMaxRows: 80, wholes, ...extra });
    const before = await ask();
    assert.ok(!before.conclusions.some((c) => c.kind === "share_of_total"), `${sh.name}: without the composition no share is offered (the sum kind stays out)`);
    const plain = await ask({ parts_of_whole: comp });
    const share = plain.conclusions.find((c) => c.kind === "share_of_total");
    assert.equal(share?.text, sh.claim, `${sh.name}: ${plain.conclusions.map((c) => c.text).join(" | ")}`);
    assert.equal(share.shown, undefined, "no names sent: nothing else is shown, as before");
    const fromFile = await ask({ file: { header, rows: lines } });
    assert.equal(fromFile.conclusions.find((c) => c.kind === "share_of_total")?.text, sh.claim, `${sh.name}: handed the file, the candidates derive the composition themselves`);
    assert.deepEqual(plain.conclusions.filter((c) => c.kind !== "share_of_total").map((c) => [c.kind, c.text]), before.conclusions.map((c) => [c.kind, c.text]), `${sh.name}: the other candidates are unchanged`);
    // the denominator is the whole row: change the whole row only and the share follows it; the parts' own sum does not enter
    const [row] = await r.runSql(share.sql);
    assert.equal(row.share, sh.share, `${sh.name}: share over the whole row`);
    assert.match(share.sql, /HAVING COUNT\(\*\) = 1/);
    assert.doesNotMatch(share.sql, /SUM\(/, `${sh.name}: no code is summed into a whole`);
    const named = await ask({ parts_of_whole: comp, names: NAMES, measure_word: "能源供应" });
    assert.deepEqual(named.conclusions.map((c) => c.text), plain.conclusions.map((c) => c.text), `${sh.name}: the claim sentences keep the codes`);
    assert.deepEqual(named.conclusions.map((c) => c.sql), plain.conclusions.map((c) => c.sql), `${sh.name}: the SQL is unchanged by names`);
    assert.equal(named.conclusions.find((c) => c.kind === "share_of_total").shown, sh.shown);
    const codes = new RegExp(`\\b(${[...new Set(lines.flatMap((l) => l.slice(0, sh.dims.length)))].join("|")})\\b|OBS.VALUE`);
    for (const c of named.conclusions) assert.doesNotMatch(c.shown, codes, `${sh.name}: ${c.kind} shows no code and no column name: ${c.shown}`);
    const sheet = sheetRecord(named.conclusions).record.candidates;
    assert.deepEqual(sheet.map((c) => c.text), named.conclusions.map((c) => c.shown), "the sheet the model reads holds the shown sentences");
    assert.deepEqual(sheet.map((c) => c.claim_text), named.conclusions.map((c) => c.text));
    // a code with no name, or a name with a digit, drops the candidate; it never falls back to the code
    const missing = { ...NAMES, siec: Object.fromEntries(Object.entries(NAMES.siec).filter(([k]) => k !== "B000" && k !== "RA000")) };
    const lacking = await ask({ parts_of_whole: comp, names: missing, measure_word: "能源供应" });
    assert.ok(!lacking.conclusions.some((c) => c.kind === "share_of_total"), `${sh.name}: the share naming a code with no name is dropped`);
    assert.ok(lacking.dropped.some((d) => d.kind === "share_of_total" && /no reviewed name/.test(d.why)), JSON.stringify(lacking.dropped));
    for (const c of lacking.conclusions) assert.doesNotMatch(c.shown, codes);
    const digit = { ...NAMES, siec: { ...NAMES.siec, B000: "天然气2", RA000: "可再生能源3" } };
    const digits = await ask({ parts_of_whole: comp, names: digit, measure_word: "能源供应" });
    assert.ok(!digits.conclusions.some((c) => c.kind === "share_of_total"), `${sh.name}: a name with a digit drops the candidate`);
    assert.ok(digits.dropped.some((d) => d.kind === "share_of_total" && /holds a digit/.test(d.why)));
    // a column the program sent no names for keeps its codes (no name scheme): nothing is dropped for it
    if (sh.dims.length === 2) {
      const geoless = await ask({ parts_of_whole: comp, names: { siec: NAMES.siec }, measure_word: "能源供应" });
      assert.equal(geoless.conclusions.length, named.conclusions.length, `${sh.name}: no candidate dropped for a column with no names`);
      assert.equal(geoless.conclusions.find((c) => c.kind === "share_of_total").shown, "Of each member's own total 能源供应 in 2024, the largest share is DK / 可再生能源: 80 percent.");
    }
    // no measure word: "value", never the column name
    const wordless = await ask({ parts_of_whole: comp, names: NAMES });
    for (const c of wordless.conclusions) assert.doesNotMatch(c.shown, /OBS/, c.shown);
    // the picks, the share among them, verify on the real claim path with the codes' sentences
    process.env.NEWSROOM_ARTIFACT_DIR = r.art;
    const picks = [share.id, ...named.conclusions.filter((c) => c.id !== share.id).slice(0, 2).map((c) => c.id)];
    const done = await pickCandidates({ candidates: named.conclusions, picks, register: registerIn(r) });
    assert.equal(done.status, "ok", JSON.stringify(done));
    assert.ok(claimsOf(r.art).some((c) => c.claim === sh.claim), `${sh.name}: the share registers as the code sentence`);
  }
  // a missing whole row gives a null share, and the filler drops it
  const noWhole = fresh(["geo,siec,year,v", "FR,TOTAL,2024,100", "FR,G3000,2024,20", "FR,RA000,2024,30", "DK,G3000,2024,5", "DK,RA000,2024,40"].join("\n") + "\n");
  const out = await cand.programCandidates({ ref: noWhole.ref, dimensions: ["geo", "siec"], measure: "v", time: "year", times: 1, runSql: noWhole.runSql, fill, seriesMaxRows: 80, wholes: { siec: ["TOTAL"] }, parts_of_whole: { dim: "siec", whole: "TOTAL", parts: ["G3000", "RA000"] } });
  assert.ok(!out.conclusions.some((c) => c.kind === "share_of_total") && out.dropped.some((d) => d.kind === "share_of_total"), "a member with no whole row: no share");
  assert.throws(() => buildCandidates({ ref: "data/x.csv", dimensions: ["siec"], measure: "v", time: "year", wholes: { siec: ["TOTAL"] }, parts_of_whole: { dim: "siec", whole: "TOTAL", parts: ["A"] } }), /two part codes/);
  assert.throws(() => buildCandidates({ ref: "data/x.csv", dimensions: ["siec"], measure: "v", time: "year", parts_of_whole: { dim: "siec", whole: "TOTAL", parts: ["A", "B"] } }), /registered whole/);
  assert.throws(() => buildCandidates({ ref: "data/x.csv", dimensions: ["siec"], measure: "v", time: "year", names: { siec: "x" } }), /names are/);
  assert.equal(cand.filePartsOfWhole({ siec: ["TOTAL", "RA000"] }, ["siec"], [["TOTAL"], ["RA000"], ["RA100"], ["RA300"]]), undefined, "two wholes in a column: no composition");
  assert.equal(cand.filePartsOfWhole({ siec: ["TOTAL"], nrg_bal: ["FC_E"] }, ["siec", "nrg_bal"], [["TOTAL", "FC_E"]]), undefined, "wholes in two columns: no composition");
  assert.equal(cand.filePartsOfWhole(undefined, [], []), undefined);
  check("composition: a part's share over the whole row on two data shapes (one country by source, members by fuel); names and the measure word shown, codes kept for the claim; a missing name, a name with a digit or a missing whole row drops it");
}

// 11. data stop
assert.equal(dataStop([{ ok: false, dataset: "A" }]), null);
assert.deepEqual(dataStop([{ ok: false, dataset: "A" }, { ok: false, dataset: "A" }]), { status: "STOPPED", reason: "data_failed", step: "data_prepare", kept_artifacts: true, failures: 2 });
assert.equal(dataStop([{ ok: false, dataset: "A" }, { ok: false, dataset: "B" }]), null);
assert.equal(dataStop([{ ok: false, dataset: "A" }, { ok: false, dataset: "B" }, { ok: false, dataset: "B" }])?.reason, "data_failed");
assert.equal(dataStop([{ ok: true, dataset: "A" }, { ok: false, dataset: "B" }]), null);
assert.throws(() => stoppedState("made_up", "x"), /unknown stop reason/);
check("data stop: the same data call failing twice is data_failed; a new dataset is not");

// 12. timing: all candidate SQL of one sheet, run once
{
  const started = performance.now();
  await materializeCandidates({ specs, runSql: run.runSql, fill });
  const ms = Math.round(performance.now() - started);
  console.log(`TIMING all ${specs.length} candidate SQL + fill: ${ms} ms (duckdb CLI, one process per query)`);
}
console.log(`PASS test_claim_candidates (${passed} groups)`);
