#!/usr/bin/env node
// Mutants for the judgements of the candidate step. Two targets: the real reference gate in newsroom.ts (a candidate cannot serve as a source or a
// computation) and the candidate module (only the picked are registered, the unselected are not, the sheet lives under shadow/, the tie goes to the SQL).
// Usage: node scripts/test_claim_candidates_mutants.mjs
import { runMutants } from "./mutant_lib.mjs";

const test = "test_claim_candidates.mjs";
const controlMustSay = /PASS test_claim_candidates/;
runMutants({
  test,
  controlMustSay,
  mutants: [
    { name: "real gate also accepts shadow/ as a source", find: 'kind === "source" && !(rel.startsWith("sources/") || rel.startsWith("data/"))', replace: 'kind === "source" && !(rel.startsWith("sources/") || rel.startsWith("data/") || rel.startsWith("shadow/"))', mustSay: /Missing expected rejection|source reference/ },
    { name: "real gate also accepts shadow/ as a computation", find: 'kind === "computation" && !rel.startsWith("computations/")', replace: 'kind === "computation" && !(rel.startsWith("computations/") || rel.startsWith("shadow/"))', mustSay: /Missing expected rejection|computation reference/ },
  ],
});
runMutants({
  test,
  controlMustSay,
  target: "runtime/pi/claim_candidates.mjs",
  mutants: [
    { name: "register every candidate, not only the picked", find: "  const claims = [];\n  for (const id of picks) {", replace: "  const claims = [];\n  for (const c of candidates) await register(c);\n  for (const id of picks) {", mustSay: /deepEqual|Expected values|not equal/ },
    { name: "register one unselected candidate as well", find: "  const claims = [];\n  for (const id of picks) {", replace: "  const claims = [];\n  await register(candidates.find((c) => !picks.includes(c.id)));\n  for (const id of picks) {", mustSay: /deepEqual|Expected values|not equal/ },
    { name: "sheet written where a computation reference can name it", find: 'export const SHEET_PREFIX = "shadow/candidate_sheet-";', replace: 'export const SHEET_PREFIX = "computations/candidate_sheet-";', mustSay: /strictly equal|Missing expected rejection/ },
    { name: "sheet written where a source reference can name it", find: 'export const SHEET_PREFIX = "shadow/candidate_sheet-";', replace: 'export const SHEET_PREFIX = "data/candidate_sheet-";', mustSay: /Missing expected rejection|strictly equal/ },
    { name: "rank_top tie left to file order", edits: [{ find: "` ORDER BY value ${dir}, ${n} LIMIT 1`", replace: "` ORDER BY value ${dir} LIMIT 1`" }, { find: "${where.length ? ` WHERE ${where.join(\" AND \")}` : \"\"} ORDER BY ${n}`", replace: "${where.length ? ` WHERE ${where.join(\" AND \")}` : \"\"}`" }], mustSay: /tie|ZZ|AA/ },
    { name: "the cut total change offered without a series", find: "in {first.to_year}.`, memberMoves);", replace: "in {first.to_year}.`);", mustSay: /cut_total_change has no series_sql/ },
    { name: "composition share divided by the parts' sum, not the whole row", find: "ROUND(p.${m} / NULLIF(${whole}, 0) * 100, 1) AS share", replace: "ROUND(p.${m} / NULLIF((SELECT SUM(x.${m}) FROM ${src} x WHERE x.${P} IN (${composition.parts.map((code) => `'${code}'`).join(\", \")})${t ? ` AND x.${t} = p.${t}` : \"\"}), 0) * 100, 1) AS share", mustSay: /accounts for 50 percent|share over the whole row/ },
    { name: "a code with no name shown as the code", find: "if (typeof name !== \"string\" || !name.trim()) throw new Error(`no reviewed name for ${dims[i]} ${code.slice(0, 40)}, so the sentence is not shown`);", replace: "if (typeof name !== \"string\" || !name.trim()) return code;", mustSay: /no reviewed name|is dropped|shows no code/ },
    { name: "writeSheet does not wait for the write", find: "  await write(path, record);", replace: "  write(path, record);", mustSay: /the sheet is the only new file|waits for the write/ },
  ],
});
