// The path -> artifact kind table now lives in runtime/pi/groups.json (artifact_kinds), shared with the Rust side. This test pins it:
//  1. the hand-written sample file (scripts/fixtures/group_path_samples.json, also read by the Rust test) is classified as written;
//  2. against the old regex table (copied below as an oracle): every path the old table classified keeps its kind (only the five bare
//     folder names of the run skeleton changed), and every path that changed was 待查 before: the table was filled in, no rule was edited;
//  3. the added kinds list fixed names only (exact), each with a note saying who writes it and why it is this group's;
//  4. mutants: a deleted row, a table that cannot be read and a table with a wrong owner change the answer (nothing falls back to "fine").
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = fileURLToPath(new URL("..", import.meta.url));
const g = await import(pathToFileURL(join(ROOT, "runtime/pi/groups.mjs")).href);
const samples = JSON.parse(readFileSync(join(ROOT, "scripts/fixtures/group_path_samples.json"), "utf8"));
const kindOf = (path) => g.classifyArtifact(path)?.kind ?? null;
let checks = 0;
const eq = (a, b, msg) => { assert.deepEqual(a, b, msg); checks += 1; };

// 1
for (const row of samples) eq(kindOf(row.path), row.kind, `sample ${JSON.stringify(row.path)}`);

// 2: the table as it was in groups.mjs before it moved into groups.json
const OLD = [[/^claims\.jsonl$/, "evidence"], [/^(computations|sources|searches|data)\//, "evidence"], [/^runtime\/query-rows\//, "evidence"], [/^shadow\//, "observation"], [/^visualizations\/graph-analysis\//, "evidence"], [/^editorial\/(preferences|award-runs)\//, "pass_decision"], [/^infographics\/(vision-critics|competition-preflight)\//, "pass_decision"], [/^verification-rounds\//, "pass_decision"], [/^plan\.json$/, "project_state"], [/^runtime\//, "project_state"], [/^infographics\/(plan-rejections|plan-patches|chain-rejections|chain-patches)\//, "project_state"], [/^(visualizations|infographics|editorial|maps|models|publications|lieflat)\//, "visual_spec"], [/^config\//, "rules"]];
const oldKind = (path) => { for (const [re, kind] of OLD) if (re.test(path)) return kind; return null; };
// The scene renderer's folder (runtime/illus_hero/scene/: its node and the people library copy, embedded by scripts/embed_illus_scene.mjs): every
// folder and file in it must be one runtime.rs writes; its size follows the folder, the 210 names before it stay pinned.
const SCENE_DIRS = ["runtime/illus_hero/scene"], SCENE_FILES = [];
const walkScene = (rel) => { for (const e of readdirSync(join(ROOT, rel), { withFileTypes: true })) { const r = `${rel}/${e.name}`; if (e.isDirectory()) { SCENE_DIRS.push(r); walkScene(r); } else SCENE_FILES.push(r); } };
walkScene("runtime/illus_hero/scene");
const SCENE = SCENE_DIRS.length + SCENE_FILES.length;
const SKELETON = new Set(["data/", "data/origins/", "computations/", "visualizations/", "infographics/", "runtime/", "sources/", "searches/", "runtime/assets/", "runtime/vendor/", "runtime/leaves_py/", "runtime/illus_hero/", "runtime/illus_hero/assets/", "runtime/illus_hero/line/", "runtime/illus_hero/people/", "runtime/illus_hero/collage/", "runtime/illus_hero/etch/", "runtime/illus_hero/scene_parts/", ...SCENE_DIRS.map((d) => `${d}/`)]);
// The files runtime.rs copies into the run folder, read from the source so the table cannot drift from what the program writes.
const runtimeSource = readFileSync(join(ROOT, "src/runtime.rs"), "utf8");
const MATERIALIZED = new Set();
for (const [dir, prefix] of [["runtime_dir", "runtime/"], ["assets_dir", "runtime/assets/"], ["vendor_dir", "runtime/vendor/"]]) for (const m of runtimeSource.matchAll(new RegExp(`${dir}\\s*\\.join\\("([^"]+)"\\)`, "g"))) MATERIALIZED.add(prefix + m[1]);
for (const name of [...SCENE_DIRS, ...SCENE_FILES]) assert.ok(MATERIALIZED.has(name), `${name} is under runtime/illus_hero/scene/ but runtime.rs does not write it (run node scripts/embed_illus_scene.mjs)`);
assert.ok(SCENE_FILES.includes("runtime/illus_hero/scene/scene.mjs"), "the scene node is in the scene folder");
assert.equal(MATERIALIZED.size, 241 + SCENE, "runtime.rs materializes 241 fixed names under runtime/ and the scene folder's folders and files (240th and 241st, 12-04: runtime/leaves_py/tier_map_open.py and ladder_open.py, the single-period opening nodes; 238th and 239th, 12-04: runtime/leaves_py/slope_open.py and dumbbell_open.py, the opening nodes; 236th and 237th, 12-04: runtime/leaves_py/scatter_diag.py and change_diverge.py, 76's next two leaves; 234th and 235th, 12-04: runtime/leaves_py/nested_circles.py and rank_steps.py, 76's two leaves; 233rd, 12-04: runtime/leaves_py/name_row.py, the opening name row's placing; 215th to 232nd, 12-03: runtime/leaves_py/color_presets.json, palette.py and scene_pick.json, the page colour sets and the lead scene choice; runtime/illus_hero/scene_parts/ with its 10 parts, lead_scene.py, scene_gate.py, identity.py and identity.json, the lead scene picture; 214th: runtime/leaves_py/total_columns.py, the Magnitude block's total as columns or one big number; 213th: runtime/leaves_py/sm_scale.py, the small multiples' scale and index findings.py decides with; 212th: runtime/leaves_py/parts_story.py, the composition story's findings; 210th and 211th: runtime/illus_hero/etch/ with its draw.py, the etching drawing of the opening picture; 205th to 208th: runtime/illus_hero/collage/ with its draw.py, pack.json and pack.bin, the collage drawing of the opening picture; 202nd to 204th: runtime/illus_hero/people/ with its draw.py and people.json, the people drawing of the opening picture; 196th to 201st: runtime/illus_hero/frame.py and the hand-drawn line drawing the opening picture imports, runtime/illus_hero/line/ with its draw.py, pen.py, units.py and line.json; 195th: runtime/leaves_py/dot_strip.py, the story page's all-members dot strip; 194th: runtime/leaves_py/glyph_row.py, its area glyph row; 193rd: runtime/leaves_py/unit_grid.py, its one-cell-per-member grid; 192nd: runtime/leaves_py/tile_map.py, the story page's tile map; 191st: runtime/leaves_py/rank_slope.py, its rank slope; 190th: runtime/leaves_py/change_dots.py, its change dots; 189th: runtime/leaves_py/member_map.py, the story page's member map; 188th: runtime/leaves_py/small_multiples.py, the story page's member small multiples; 187th: runtime/leaves_py/findings.py, the story page's findings, scored and composed into its sections; 186th: runtime/leaves_py/story.py, the story page's long-page layout and its title test; 162nd and 163rd: runtime/leaves_py/sketch.py and sketch.json, the sketch compare's candidates and score; 161st: runtime/leaves_py/stacked_area.py, a whole's parts over time; 160th: runtime/leaves_py/waffle.py, a whole as 100 squares; 159th: runtime/leaves_py/waterfall.py, a whole and the parts it is made of; 158th: runtime/leaves_py/dumbbell.py, each place's value at two periods; 157th: runtime/leaves_py/rank_lines.py, the places' ranks on several quantities; 156th: runtime/leaves_py/line.py, the line leaf a series over time draws in; 155th: runtime/leaves_py/bubbles_node.py, the map circles' external node the page tree core asks for geometry (P4a-2), groups.json puts it in visual; 154th: runtime/leaves_py/bars_node.py, the column bars' external node the page tree core asks for geometry, groups.json puts it in visual; 153rd: runtime/leaves_py/stacked100.py, the composition's 100% stacked bar leaf; 152nd: runtime/leaves_py/sankey.py, the flow page's sankey leaf; 151st: runtime/leaves_py/type-contrast.js, the bake's type size and contrast check; 146th-150th: runtime/leaves_js and its 4 files, the illustration strip's child, its energy piece set and self-description and the rough.js 4.6.6 bundle it draws with, groups.json puts them in visual; 118th-145th: runtime/leaves_py and its 27 leaf files, b2b, the column page and page-width.js, the bake's page-box check, which the bake read from the run's copy before the copy held it, the chart leaves wbkit.py, section_head.py, rankbar.py and bubbles.py, and the map panel's leader_notes.py and mapkit.py; 108th: runtime/record_only.mjs, 10-13 integ; 109th and 110th: runtime/location_evidence.mjs and runtime/location_proof.mjs, #202; 111th: runtime/refs_block2.mjs, #217; 112th: runtime/symbol_map_switch.mjs, added by the 10-19 switch PR, groups.json already puts it in visual; 113th: runtime/design_pack.mjs, the default-off design pack, groups.json puts its source in agent; 114th: runtime/page_skeleton.mjs, the page skeleton and frozen choice lists of the design pack's model path, groups.json puts it in visual; 115th: runtime/claim_candidates.mjs, the claim candidate lists of the data stage, groups.json puts its source in knowledge; 116th: runtime/next_layouts.mjs, the new route's whole-page layouts, groups.json puts its source in visual; 117th: runtime/assets/wb-rank-by.json, the new route's World Bank narrow options, groups.json puts its source in agent; 209th: runtime/illus_hero/one_accent.py, the accent module the opening picture child imports, groups.json lists it as a materialized runtime file)");
assert.ok(MATERIALIZED.has("runtime/record_only.mjs"), "record_only.mjs is named: the next module added to runtime.rs without a row goes red");
const dirs = ["", "data", "computations", "sources", "searches", "visualizations", "infographics", "editorial", "maps", "models", "publications", "lieflat", "config", "runtime", "shadow", "verification-rounds", "session", "plan-progress"];
const leaves = ["", "a.json", "x/y.json", "claims.jsonl", "plan.json", "story.json", "answer.md", "graph-analysis/g.json", "query-rows/q.json", "origins/o.json", "plan-rejections/r.json", "plan-patches/p.json", "chain-rejections/r.json", "chain-patches/p.json", "vision-critics/v.json", "competition-preflight/c.json", "preferences/p.json", "award-runs/a.json"];
const paths = new Set(samples.map((row) => row.path));
for (const d of dirs) for (const l of leaves) paths.add(d && l ? `${d}/${l}` : d ? `${d}/` : l);
let filledIn = 0;
for (const path of paths) {
  const before = oldKind(path), after = kindOf(path);
  if (before !== null && !SKELETON.has(path) && !MATERIALIZED.has(path)) eq(after, before, `old classification kept: ${JSON.stringify(path)}`);
  if (before === null && after !== null) filledIn += 1;
  if (before !== after && before !== null) assert.ok(SKELETON.has(path) || MATERIALIZED.has(path), `a classified path changed kind: ${JSON.stringify(path)} ${before} -> ${after}`);
}
assert.ok(filledIn >= 12, `previously-unclassified paths now classified: ${filledIn}`);
console.log(`group kinds: ${filledIn} paths in the sample went from 待查 to classified (fixed names only)`);

// 3: every rule with a note is a fixed name (exact), nothing added is a prefix; the materialized rows are exactly what runtime.rs writes
const list = g.loadGroups();
const rules = list.artifact_kinds.rules;
const added = rules.filter((r) => r.note !== undefined);
for (const rule of added) {
  assert.ok(rule.exact !== undefined && rule.prefix === undefined, `added rule is a fixed name, not a prefix: ${JSON.stringify(rule)}`);
  assert.ok(typeof rule.note === "string" && rule.note.length > 30, `added rule has a note: ${JSON.stringify(rule.exact)}`);
  checks += 2;
}
eq(added.filter((r) => r.kind === "materialized_runtime").map((r) => r.exact).sort(), [...MATERIALIZED].sort(), "materialized_runtime rows == the names runtime.rs writes");
eq(added.filter((r) => r.kind === "run_record" && (r.exact === "" || r.exact.endsWith("/"))).length, 21 + SCENE_DIRS.length, "skeleton folders (the run folder + 20 fixed subfolders and the scene folder's; 20th: runtime/illus_hero/scene_parts/, the lead scene parts; 19th: runtime/illus_hero/etch/, the etching drawing; 18th: runtime/illus_hero/collage/, the collage drawing; 17th: runtime/illus_hero/people/, the people drawing; 16th: runtime/illus_hero/line/, the hand-drawn line drawing; 12th: runtime/leaves_py/, b2b; 13th: runtime/leaves_js/, the illustration strip; 14th and 15th: runtime/illus_hero/ and its assets/, the opening illustration)");
eq(added.length, 21 + SCENE_DIRS.length + 241 + SCENE + 12 + 2 + 5, "added fixed names: 21 skeleton and the scene folders + 241 materialized and the scene folder's + 12 run files / state / verification + 2 agent-session + 5 torn copies (1011af)");
for (const name of MATERIALIZED) eq(kindOf(name), "materialized_runtime", `${name} is materialized_runtime`);
for (const name of ["runtime/query-rows/q.json", "runtime/tool-chain-events.jsonl", "runtime/fetch-split-probe/p.json", "runtime/newsroom.ts.bak", "runtime/assets/other.json", "runtime/gis/adnplot.R"]) eq(kindOf(name), name === "runtime/query-rows/q.json" ? "evidence" : "project_state", `${name} stays out of the materialized kind`);
for (const rule of rules) assert.ok(list.artifact_kinds.ownership[rule.kind]?.owner, `rule kind has an owner: ${rule.kind}`);
for (const name of ["answer.md", "assistant-answer.md", "conversation.md", "prompt.md"]) eq(g.classifyArtifact(name)?.tag, "transcript", `${name} is tagged transcript`);

// 4: mutants. The table is the parsed object groups.mjs caches, so a change here is seen by the classifier; each is undone afterwards.
const table = list.artifact_kinds;
const keep = { rules: table.rules, ownership: table.ownership };
try {
  table.rules = rules.filter((r) => r.exact !== "claims.jsonl");
  eq(kindOf("claims.jsonl"), null, "mutant: a deleted row makes the path 待查 (refused), never fine");
  table.rules = keep.rules;
  table.rules = rules.map((r) => (r.exact === "verification.json" ? { ...r, kind: "run_record" } : r));
  eq(kindOf("verification.json"), "run_record", "mutant: a changed row changes the answer");
  table.rules = keep.rules;
  table.ownership = { ...keep.ownership, evidence: { ...keep.ownership.evidence, owner: "visual" } };
  eq(g.classifyArtifact("claims.jsonl").owner, "visual", "mutant: the owner comes from the table");
  table.ownership = { ...keep.ownership };
  delete table.ownership.evidence;
  eq(g.classifyArtifact("claims.jsonl"), null, "a rule whose kind has no owner classifies nothing");
} finally { table.rules = keep.rules; table.ownership = keep.ownership; }
eq(kindOf("claims.jsonl"), "evidence", "table restored");
console.log(`group kinds: ${checks} checks -- PASS`);
