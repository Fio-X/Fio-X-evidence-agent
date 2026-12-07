//! The new route's completion gate for a published leaf page (works/gate-1029 gate table): which publication is one, and what
//! it still lacks. Pure over the run folder's files; the completion check (investigate.rs) and verification (verify.rs) both
//! read it, and neither takes a page for a leaf page on its manifest's word alone.

use crate::l5geo::TableMeta;
use crate::next_facts::{Fact, Row, Spec};
use crate::next_flow::{knowledge_call, visual_call, LEAF_REQUEST};
use crate::next_run::{leaf_plan_ref, RING_ACTOR, RING_EVENT};
use serde_json::{json, Value};
use std::collections::{BTreeMap, BTreeSet};
use std::path::Path;
use std::sync::Mutex;

/// The longest headline and dek a page may print (the old critic's clarity limits, in characters).
const TITLE_MAX: usize = 100;
const DEK_MAX: usize = 300;

/// GAP-2 (gate table): the layers that answer each kind of view a question asks for (prompt::required_visual_modes), matched
/// against a recipe's layers with its groups expanded (the visual group's RecipeLayers). A kind with none, network, is never
/// answered on the new route.
const MODE_LAYERS: &[(&str, &[&str])] = &[
    ("spatial", &["map"]),
    ("flow", &["flows", "flowmap", "sankey"]),
    ("trend", &["strip", "ring", "profile", "stack_area", "step"]),
    ("composition", &["stack_area", "stacked100"]),
    ("change", &["bars", "slope"]),
    ("benchmark", &["bars", "slope"]),
    ("network", &[]),
];

/// One fetch the knowledge group recorded: the table, the file under data/, the sha256 of the bytes it wrote there and
/// whether it is World Bank's (a table id ending "@2") rather than Eurostat's.
pub struct Fetch {
    pub table: String,
    pub file: String,
    pub sha256: String,
    pub worldbank: bool,
}

/// What the leaf page in publications/<dir>/ still lacks, or None when it is no leaf page of this run: its manifest says
/// kind leaf_page, the run is the new route's (runtime/next-page.json), and a RING_EVENT of the flow (RING_ACTOR, under a
/// model call) names this folder as its recipe, this html_ref and this sha256. A None leaves the publication to the old
/// checks, which a leaf page does not pass. The completion check (investigate.rs) calls it once the run's events are
/// written; the fetches are those events.jsonl records (fetches).
pub fn leaf_gate(root: &Path, dir: &str, manifest: &Value) -> Option<Vec<String>> {
    let html_ref = manifest["html_ref"].as_str()?;
    let sha = manifest["html_sha256"].as_str()?;
    let entered = manifest["kind"] == "leaf_page"
        && root.join("runtime/next-page.json").is_file()
        && ring_events(root).iter().any(|e| {
            e["by"] == RING_ACTOR
                && e["auto_parent_call_id"].is_string()
                && e.get("stuck").is_none()
                && e["recipe"] == dir
                && e["published"] == html_ref
                && e["html_sha256"] == sha
        });
    entered.then(|| leaf_gaps(root, dir, manifest, &fetches(root)))
}

/// Every check of the gate table on a leaf page, whoever asks: the flow right after it published the page (its events are
/// not on disk yet, so it lends its own fetches) and leaf_gate at completion. Empty is a page that passes: its bytes are
/// the manifest's, its plan is the recipe's, every row it was checked against is the row the knowledge group reads again
/// from a recorded fetch (N1 b), the visual group's recheck passes on those bytes (LeafRecheck: a registered recipe, the
/// bake's own check, each series entry printing its row), every view the question asks for has a layer of the recipe
/// (GAP-2), and the text checks pass. Anything that cannot be read is a gap.
/// The folder of block `block` of a many-block page (owner 11-14 16:5x item 2): the first block, and every one-block page,
/// under its recipe's name as before; each later one under the name and -b<n> (n from 2 to 9).
pub fn block_dir(recipe: &str, block: usize) -> String {
    if block <= 1 {
        recipe.to_string()
    } else {
        format!("{recipe}-b{block}")
    }
}

/// The recipe a leaf page's folder draws: the folder's name, or for a later block's folder (block_dir) the name before its
/// -b<n>. Only the recipe's layers are looked up by it; every other match (the ring event, the plan, the manifest) is the
/// whole folder name, as for any page.
pub fn recipe_of(dir: &str) -> &str {
    match dir.rsplit_once("-b") {
        Some((recipe, n))
            if !recipe.is_empty()
                && n.len() == 1
                && n.parse::<u8>().is_ok_and(|n| (2..=9).contains(&n)) =>
        {
            recipe
        }
        _ => dir,
    }
}

pub fn leaf_gaps(root: &Path, dir: &str, manifest: &Value, fetched: &[Fetch]) -> Vec<String> {
    let at = format!("publications/{dir}");
    let mut gaps = Vec::new();
    let (Some(html_ref), Some(sha)) = (
        manifest["html_ref"].as_str(),
        manifest["html_sha256"].as_str(),
    ) else {
        return vec![format!(
            "leaf page {at}: the manifest names no html_ref and html_sha256"
        )];
    };
    if html_ref != format!("{at}/index.html") {
        gaps.push(format!(
            "leaf page {at}: html_ref {html_ref} is not its index.html"
        ));
    }
    let html = match std::fs::read(root.join(&at).join("index.html")) {
        Ok(bytes) if crate::hash::sha256_bytes(&bytes) == sha => String::from_utf8(bytes).ok(),
        Ok(_) => {
            gaps.push(format!(
                "leaf page {at}: index.html is not the bytes its manifest and ring event name"
            ));
            None
        }
        Err(e) => {
            gaps.push(format!("leaf page {at}: index.html: {e}"));
            None
        }
    };
    let plan_ref = leaf_plan_ref(dir);
    match read_json(root, &plan_ref) {
        Some(plan) if plan["kind"] == "leaf_plan" && plan["recipe"] == dir => {}
        Some(_) => gaps.push(format!(
            "leaf page {at}: {plan_ref} is not this recipe's leaf plan"
        )),
        None => gaps.push(format!("leaf page {at}: no readable plan {plan_ref}")),
    }
    let calls = Mutex::new(Vec::new());
    let layers = match visual_call(
        &calls,
        "recipe_layers",
        crate::next_visual::Request::RecipeLayers {
            recipe: recipe_of(dir),
        },
    ) {
        Ok(crate::next_visual::Reply::Layers(Some(layers))) => layers,
        Ok(_) => {
            gaps.push(format!(
                "leaf page {at}: {dir} is no recipe of the leaf registry"
            ));
            Vec::new()
        }
        Err(e) => {
            gaps.push(format!("leaf page {at}: the recipe's layers: {e}"));
            Vec::new()
        }
    };
    // the run's question as layer 1 kept it (PAGE_STATE): the views it asks for, and the text every request constant of the
    // page must read (LeafRecheck); none kept is a gap, and an empty question then fits no request constant
    let question = read_json(root, "runtime/next-page.json")
        .and_then(|state| state["question"].as_str().map(str::to_string));
    match &question {
        Some(question) => gaps.extend(
            unanswered_modes(question, &layers)
                .into_iter()
                .map(|mode| format!("leaf page {at}: the question asks for a {mode} view, which no layer of {dir} draws")),
        ),
        None => gaps.push(format!("leaf page {at}: runtime/next-page.json names no question")),
    }
    let Some(html) = html else {
        return gaps;
    };
    match request(root, &at) {
        Ok((spec, rows, facts, ledger, refs, knobs)) => {
            gaps.extend(
                reread_gaps(root, &rows, fetched)
                    .into_iter()
                    .map(|off| format!("leaf page {at}: {off}")),
            );
            let recheck = crate::next_visual::Request::LeafRecheck {
                recipe: recipe_of(dir),
                html: &html,
                ledger: &ledger,
                refs: &refs,
                question: question.as_deref().unwrap_or_default(),
                facts: (&spec, &rows, &facts),
                knobs: &knobs,
            };
            match visual_call(&calls, "leaf_recheck", recheck) {
                Ok(crate::next_visual::Reply::Rechecked(off)) => {
                    gaps.extend(off.into_iter().map(|off| format!("leaf page {at}: {off}")))
                }
                Ok(_) => unreachable!("the visual group answered leaf_recheck with another reply"),
                Err(e) => gaps.push(format!("leaf page {at}: the recheck: {e}")),
            }
        }
        Err(why) => gaps.push(format!("leaf page {at}: {LEAF_REQUEST}: {why}")),
    }
    gaps.extend(
        text_gaps(&html)
            .into_iter()
            .map(|off| format!("leaf page {at}: {off}")),
    );
    gaps
}

/// GAP-2: each view the question asks for (prompt::required_visual_modes) that none of these layers draws (MODE_LAYERS).
/// The flow asks it of each recipe before it picks one, and the gate again of the published page.
pub fn unanswered_modes(question: &str, layers: &[String]) -> Vec<&'static str> {
    crate::prompt::required_visual_modes(question)
        .into_iter()
        .filter(|(_, kinds)| {
            !kinds.iter().any(|kind| {
                MODE_LAYERS
                    .iter()
                    .filter(|(k, _)| k == kind)
                    .any(|(_, want)| want.iter().any(|w| layers.iter().any(|l| l == w)))
            })
        })
        .map(|(mode, _)| mode)
        .collect()
}

/// The table a target row names: this and its main table, as the knowledge group's targets registry writes it (a test holds
/// the two the same).
const TARGET_TABLE: &str = "target_";

/// The knowledge group's fetches as events.jsonl records them: a program-run (auto) DATA_PREPARE_TOOL call that ended
/// without error and names its provider, a dataset, its file and that file's sha256. A Eurostat dataset is its table (an id
/// ending "@2" is none); a World Bank indicator is the table "<indicator>@2" (an indicator with an "@" is none). Any other
/// provider is no fetch.
pub(crate) fn fetches(root: &Path) -> Vec<Fetch> {
    std::fs::read_to_string(root.join("events.jsonl"))
        .unwrap_or_default()
        .lines()
        .filter_map(|line| serde_json::from_str::<Value>(line).ok())
        .filter(|e| {
            e["type"] == "tool_execution_end"
                && e["toolName"] == crate::next_knowledge::DATA_PREPARE_TOOL
                && e["auto"] == true
                && e["isError"] == false
        })
        .filter_map(|e| {
            let d = &e["result"]["details"];
            let dataset = d["dataset"].as_str()?;
            let (table, worldbank) = match d["provider"].as_str()? {
                "eurostat" if !dataset.ends_with("@2") => (dataset.to_string(), false),
                "worldbank" if !dataset.contains('@') => (format!("{dataset}@2"), true),
                _ => return None,
            };
            Some(Fetch {
                table,
                file: d["filePath"].as_str()?.to_string(),
                sha256: d["sha256"].as_str()?.to_string(),
                worldbank,
            })
        })
        .collect()
}

/// N1(b): each row the page was checked against, as the knowledge group reads it again (SeriesRows) from a recorded fetch
/// of its table whose file still holds the bytes the fetch recorded. A row no such file holds as it is, a table with no
/// such fetch, or one source read two ways is a finding. A World Bank table ("@2") is read only from a World Bank fetch and
/// any other only from a Eurostat one.
fn reread_gaps(root: &Path, rows: &[Row], fetched: &[Fetch]) -> Vec<String> {
    let calls = Mutex::new(Vec::new());
    let mut off = Vec::new();
    let mut read: BTreeMap<String, Row> = BTreeMap::new();
    let tables: BTreeSet<&str> = rows.iter().map(|r| r.table.as_str()).collect();
    for table in tables {
        // a target row is no fetch: the knowledge group reads it again from the legal-targets registry (next_targets), whose
        // entries are checked against the stored excerpts of the acts before any row is given out
        if let Some(main) = table.strip_prefix(TARGET_TABLE) {
            let request = crate::next_knowledge::Request::Targets { main };
            match knowledge_call(&calls, "targets", json!({"main": main}), request) {
                Ok(crate::next_knowledge::Reply::Targets(found)) => {
                    if found.is_empty() {
                        off.push(format!(
                            "no registered target of {main} to read {table}'s rows again from"
                        ));
                    }
                    for t in found {
                        // the registry gives the value as the act prints it (text, a decimal point), as the flow reads it
                        let value = t["value"]
                            .as_f64()
                            .or_else(|| t["value"].as_str()?.trim().parse::<f64>().ok());
                        let again = match serde_json::from_value::<Row>(json!({
                            "src": t["src"], "table": t["table"], "dims": t["dims"], "time": t["time"], "value": value,
                        })) {
                            Ok(row) => row,
                            Err(e) => {
                                off.push(format!("{table}: a target row the knowledge group read is not a row: {e}"));
                                continue;
                            }
                        };
                        match read.get(&again.src) {
                            Some(first) if *first != again => off.push(format!(
                                "{} is read two ways from the targets registry",
                                again.src
                            )),
                            Some(_) => {}
                            None => {
                                read.insert(again.src.clone(), again);
                            }
                        }
                    }
                }
                Ok(_) => unreachable!("the knowledge group answered targets with another reply"),
                Err(e) => off.push(format!("{table}: the targets registry: {e}")),
            }
            continue;
        }
        let files: Vec<&Fetch> = fetched.iter().filter(|f| f.table == table).collect();
        if files.is_empty() {
            off.push(format!(
                "no recorded fetch of {table} to read its rows again from"
            ));
        }
        for fetch in files {
            let file = &fetch.file;
            if fetch.worldbank != table.ends_with("@2") {
                off.push(format!(
                    "the fetch of {table} in {file} is not its provider's"
                ));
                continue;
            }
            if !file.starts_with("data/")
                || file.split('/').any(|part| part == ".." || part.is_empty())
            {
                off.push(format!(
                    "the fetch of {table} names {file}, not a file under data/"
                ));
                continue;
            }
            let bytes = match std::fs::read(root.join(file)) {
                Ok(bytes) if crate::hash::sha256_bytes(&bytes) == fetch.sha256 => bytes,
                Ok(_) => {
                    off.push(format!(
                        "{file} is not the bytes the fetch of {table} recorded"
                    ));
                    continue;
                }
                Err(e) => {
                    off.push(format!("{file}: {e}"));
                    continue;
                }
            };
            let Ok(csv) = String::from_utf8(bytes) else {
                off.push(format!("{file} is not text"));
                continue;
            };
            // SeriesRows reads only the id and whether the table is World Bank's
            let meta = TableMeta {
                id: table.to_string(),
                worldbank: fetch.worldbank,
                dims: Vec::new(),
                end_year: None,
                places: Vec::new(),
                place_members: Vec::new(),
                freqs: Vec::new(),
                unit: None,
            };
            let args = json!({"table": table, "csv_sha256": fetch.sha256});
            let request = crate::next_knowledge::Request::SeriesRows {
                table: &meta,
                csv: &csv,
            };
            let found = match knowledge_call(&calls, "series_rows", args, request) {
                Ok(crate::next_knowledge::Reply::SeriesRows(found)) => found,
                Ok(_) => {
                    unreachable!("the knowledge group answered series_rows with another reply")
                }
                Err(e) => {
                    off.push(format!("{file}: {e}"));
                    continue;
                }
            };
            for row in found {
                let value = row["value"]
                    .as_str()
                    .and_then(|v| v.trim().parse::<f64>().ok());
                let (Some(src), Some(value), Ok(dims)) = (
                    row["src"].as_str(),
                    value,
                    serde_json::from_value::<BTreeMap<String, String>>(row["dims"].clone()),
                ) else {
                    off.push(format!(
                        "{file}: a row the knowledge group read is not a series row"
                    ));
                    continue;
                };
                let again = Row {
                    src: src.to_string(),
                    table: table.to_string(),
                    dims,
                    time: row["time"].as_str().unwrap_or_default().to_string(),
                    value,
                };
                match read.get(src) {
                    Some(first) if *first != again => {
                        off.push(format!("{src} is read two ways from the fetched files"))
                    }
                    Some(_) => {}
                    None => {
                        read.insert(src.to_string(), again);
                    }
                }
            }
        }
    }
    for row in rows {
        match read.get(&row.src) {
            Some(again) if again == row => {}
            Some(_) => off.push(format!("{}: not as its fetched file holds it", row.src)),
            None => off.push(format!("{}: no recorded fetch holds it", row.src)),
        }
    }
    off
}

/// The run's RING_EVENT lines (a line that does not parse is none).
fn ring_events(root: &Path) -> Vec<Value> {
    std::fs::read_to_string(root.join("events.jsonl"))
        .unwrap_or_default()
        .lines()
        .filter_map(|line| serde_json::from_str::<Value>(line).ok())
        .filter(|e| e["type"] == RING_EVENT)
        .collect()
}

fn read_json(root: &Path, rel: &str) -> Option<Value> {
    serde_json::from_str(&std::fs::read_to_string(root.join(rel)).ok()?).ok()
}

type Checked = (
    Spec,
    Vec<Row>,
    Vec<Fact>,
    BTreeMap<String, String>,
    Vec<String>,
    Value,
);

/// What the page was checked against at its bake, as publish_leaf_page wrote it beside index.html.
fn request(root: &Path, at: &str) -> Result<Checked, String> {
    let text =
        std::fs::read_to_string(root.join(at).join(LEAF_REQUEST)).map_err(|e| e.to_string())?;
    let mut value: Value = serde_json::from_str(&text).map_err(|e| e.to_string())?;
    let mut take = |key: &str| {
        value
            .get_mut(key)
            .map(Value::take)
            .ok_or(format!("no {key}"))
    };
    let field = |e: serde_json::Error| e.to_string();
    Ok((
        serde_json::from_value(take("spec")?).map_err(field)?,
        serde_json::from_value(take("rows")?).map_err(field)?,
        serde_json::from_value(take("facts")?).map_err(field)?,
        serde_json::from_value(take("ledger")?).map_err(field)?,
        serde_json::from_value(take("refs")?).map_err(field)?,
        take("knobs").unwrap_or(Value::Null),
    ))
}

/// The page's text checks the old critic made and nothing else here does: one headline of at most TITLE_MAX characters, a dek
/// of at most DEK_MAX, and every `role="img"` graphic named (aria-label) and described (aria-describedby an element with text).
pub(crate) fn text_gaps(html: &str) -> Vec<String> {
    let mut gaps = Vec::new();
    let heads = elements(html, "h1");
    match heads.as_slice() {
        [title] if title.trim().is_empty() => gaps.push("the headline is empty".to_string()),
        [title] if title.chars().count() > TITLE_MAX => {
            gaps.push(format!("the headline is over {TITLE_MAX} characters"))
        }
        [_] => {}
        _ => gaps.push(format!("the page has {} headlines, not one", heads.len())),
    }
    if elements(html, "p")
        .iter()
        .zip(attrs(html, "p"))
        .any(|(text, a)| a.contains("class=\"dek\"") && text.chars().count() > DEK_MAX)
    {
        gaps.push(format!("the dek is over {DEK_MAX} characters"));
    }
    for a in attrs(html, "svg")
        .into_iter()
        .filter(|a| a.contains("role=\"img\""))
    {
        let label = attr(&a, "aria-label").unwrap_or_default();
        let described = attr(&a, "aria-describedby")
            .and_then(|id| {
                let open = format!("id=\"{id}\"");
                let at = html.find(&open)?;
                let rest = &html[at..];
                let body = &rest[rest.find('>')? + 1..];
                Some(strip(&body[..body.find('<').unwrap_or(body.len())]))
            })
            .is_some_and(|text| !text.trim().is_empty());
        if label.trim().is_empty() || !described {
            gaps.push("a graphic has no alt text (aria-label and a described-by text)".to_string());
        }
    }
    gaps
}

/// The text inside each `<tag ...>...</tag>`, tags stripped, in page order (no nesting of the same tag).
fn elements(html: &str, tag: &str) -> Vec<String> {
    let (open, close) = (format!("<{tag}"), format!("</{tag}>"));
    let mut out = Vec::new();
    let mut rest = html;
    while let Some(at) = rest.find(&open) {
        let after = &rest[at + open.len()..];
        if !after.starts_with(['>', ' ']) {
            rest = after;
            continue;
        }
        let Some(body) = after.find('>').map(|g| &after[g + 1..]) else {
            break;
        };
        let end = body.find(&close).unwrap_or(body.len());
        out.push(strip(&body[..end]));
        rest = &body[end..];
    }
    out
}

/// The attribute text of each `<tag ...>`, in page order, matching elements().
fn attrs(html: &str, tag: &str) -> Vec<String> {
    let open = format!("<{tag}");
    let mut out = Vec::new();
    let mut rest = html;
    while let Some(at) = rest.find(&open) {
        let after = &rest[at + open.len()..];
        rest = after;
        if after.starts_with(['>', ' ']) {
            out.push(after[..after.find('>').unwrap_or(after.len())].to_string());
        }
    }
    out
}

fn attr(attrs: &str, name: &str) -> Option<String> {
    let key = format!(" {name}=\"");
    let at = attrs.find(&key)? + key.len();
    Some(attrs[at..at + attrs[at..].find('"')?].to_string())
}

fn strip(text: &str) -> String {
    let mut out = String::new();
    let mut inside = false;
    for c in text.chars() {
        match c {
            '<' => inside = true,
            '>' => inside = false,
            c if !inside => out.push(c),
            _ => {}
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A later block's folder draws its recipe; the first block's, and any other folder, is its recipe's name: a name that
    /// only looks like a block's (-b1, -b10, -bx, a bare -b2) is a recipe's own.
    #[test]
    fn a_block_folder_draws_its_recipe_and_no_other_name_is_cut() {
        assert_eq!(block_dir("change", 1), "change");
        assert_eq!(block_dir("change", 3), "change-b3");
        for (dir, recipe) in [
            ("change-b3", "change"),
            ("change", "change"),
            ("change-b1", "change-b1"),
            ("change-b10", "change-b10"),
            ("change-bx", "change-bx"),
            ("-b2", "-b2"),
        ] {
            assert_eq!(recipe_of(dir), recipe, "{dir}");
        }
    }

    #[test]
    fn text_gaps_reads_headline_dek_and_alt() {
        let ok = "<h1>标题</h1><p class=\"dek\">导语</p><svg role=\"img\" aria-label=\"图\" aria-describedby=\"d\"></svg><p id=\"d\" hidden>说明</p>";
        assert!(text_gaps(ok).is_empty(), "{:?}", text_gaps(ok));
        let long = format!("<h1>{}</h1>", "字".repeat(TITLE_MAX + 1));
        assert_eq!(
            text_gaps(&long),
            [format!("the headline is over {TITLE_MAX} characters")]
        );
        assert_eq!(
            text_gaps("<h1>a</h1><h1>b</h1>"),
            ["the page has 2 headlines, not one"]
        );
        let dek = format!(
            "<h1>t</h1><p class=\"dek\">{}</p>",
            "字".repeat(DEK_MAX + 1)
        );
        assert_eq!(
            text_gaps(&dek),
            [format!("the dek is over {DEK_MAX} characters")]
        );
        let bare = "<h1>t</h1><svg role=\"img\" aria-label=\"图\"></svg>";
        assert_eq!(
            text_gaps(bare),
            ["a graphic has no alt text (aria-label and a described-by text)"]
        );
        let empty = "<h1>t</h1><svg role=\"img\" aria-label=\"图\" aria-describedby=\"d\"></svg><p id=\"d\"></p>";
        assert_eq!(text_gaps(empty).len(), 1);
    }

    /// A run folder holding a published leaf page as publish_leaf_page and run_page leave it: manifest, index.html, plan and
    /// the flow's ring event; `by` is the ring event's actor.
    fn leaf_run(root: &Path, by: &str) -> Value {
        leaf_run_in(root, by, "column")
    }

    /// leaf_run with the page in publications/<folder>/ (a later block's: next_gate::block_dir).
    fn leaf_run_in(root: &Path, by: &str, folder: &str) -> Value {
        let html = "<h1>t</h1><p class=\"dek\">d</p>";
        let sha = crate::hash::sha256_bytes(html.as_bytes());
        std::fs::create_dir_all(root.join(format!("publications/{folder}"))).unwrap();
        std::fs::create_dir_all(root.join("publications/plans")).unwrap();
        std::fs::create_dir_all(root.join("runtime")).unwrap();
        std::fs::write(root.join("runtime/next-page.json"), r#"{"question": "q"}"#).unwrap();
        std::fs::write(root.join(format!("publications/{folder}/index.html")), html).unwrap();
        std::fs::write(
            root.join(leaf_plan_ref(folder)),
            format!(r#"{{"kind": "leaf_plan", "recipe": "{folder}"}}"#),
        )
        .unwrap();
        let event = serde_json::json!({"type": RING_EVENT, "by": by, "auto_parent_call_id": "c1", "recipe": folder,
            "published": format!("publications/{folder}/index.html"), "html_sha256": sha});
        std::fs::write(root.join("events.jsonl"), format!("{event}\n")).unwrap();
        serde_json::json!({"kind": "leaf_page", "html_ref": format!("publications/{folder}/index.html"), "html_sha256": sha})
    }

    /// A later block's page (owner 11-14 21:4x item 2, the seam sample A's third run found): the gate enters on its folder
    /// and looks its recipe's layers up without the block's suffix, so it finds the same gaps a first block's page would.
    #[test]
    fn a_later_block_s_page_is_gated_as_its_recipe_s_page() {
        let (first, later) = (tempfile::tempdir().unwrap(), tempfile::tempdir().unwrap());
        let one = leaf_gate(
            first.path(),
            "column",
            &leaf_run_in(first.path(), RING_ACTOR, "column"),
        )
        .expect("entered");
        let two = leaf_gate(
            later.path(),
            "column-b2",
            &leaf_run_in(later.path(), RING_ACTOR, "column-b2"),
        )
        .expect("entered");
        assert!(
            two.iter()
                .all(|g| !g.contains("no recipe of the leaf registry")
                    && !g.contains("lists no layers")),
            "{two:?}"
        );
        assert_eq!(two.len(), one.len(), "{one:?} / {two:?}");
    }

    #[test]
    fn leaf_gate_enters_only_on_the_flows_ring_event() {
        let dir = tempfile::tempdir().unwrap();
        let manifest = leaf_run(dir.path(), RING_ACTOR);
        let gaps = leaf_gate(dir.path(), "column", &manifest).expect("a leaf page of this run");
        assert!(
            gaps.iter().any(|g| g.contains(LEAF_REQUEST)),
            "no request is a gap: {gaps:?}"
        );
        // the folder is a registered recipe, so the only gaps are what the run does not hold: no request, no fetch
        assert!(!gaps.iter().any(|g| g.contains("no recipe")), "{gaps:?}");
        // another actor, another folder, another kind, another sha: not a leaf page, the old checks apply
        let forged = tempfile::tempdir().unwrap();
        let m = leaf_run(forged.path(), "model");
        assert!(leaf_gate(forged.path(), "column", &m).is_none());
        assert!(leaf_gate(dir.path(), "ring-2", &manifest).is_none());
        let mut other = manifest.clone();
        other["kind"] = "publication".into();
        assert!(leaf_gate(dir.path(), "column", &other).is_none());
        other = manifest.clone();
        other["html_sha256"] = "0".repeat(64).into();
        assert!(leaf_gate(dir.path(), "column", &other).is_none());
        std::fs::remove_file(dir.path().join("runtime/next-page.json")).unwrap();
        assert!(leaf_gate(dir.path(), "column", &manifest).is_none());
    }

    #[test]
    fn leaf_gate_finds_changed_bytes_and_a_missing_plan() {
        let dir = tempfile::tempdir().unwrap();
        let manifest = leaf_run(dir.path(), RING_ACTOR);
        std::fs::write(
            dir.path().join("publications/column/index.html"),
            "<h1>other</h1>",
        )
        .unwrap();
        std::fs::remove_file(dir.path().join(leaf_plan_ref("column"))).unwrap();
        let gaps = leaf_gate(dir.path(), "column", &manifest).unwrap();
        assert!(gaps.iter().any(|g| g.contains("not the bytes")), "{gaps:?}");
        assert!(
            gaps.iter().any(|g| g.contains("no readable plan")),
            "{gaps:?}"
        );
    }

    #[test]
    fn unanswered_modes_reads_the_recipes_layers() {
        let layers = |l: &[&str]| l.iter().map(|s| s.to_string()).collect::<Vec<_>>();
        // q1's question asks for no view; a map question needs a map layer; network is never answered
        assert!(
            unanswered_modes("欧盟各国可再生能源占比", &layers(&["bignums", "bars"])).is_empty()
        );
        assert_eq!(
            unanswered_modes("show it on a map", &layers(&["bignums", "bars"])),
            ["map/spatial"]
        );
        assert!(unanswered_modes("show it on a map", &layers(&["map", "strip"])).is_empty());
        assert_eq!(
            unanswered_modes("draw it as a network graph", &layers(&["map", "flows"])),
            ["network"]
        );
        // a sankey question is answered by the flow page's sankey, and not by the column page's bars
        assert!(unanswered_modes("draw it as a sankey", &layers(&["sankey"])).is_empty());
        assert_eq!(
            unanswered_modes("draw it as a sankey", &layers(&["bignums", "bars"])),
            ["sankey/flow"]
        );
        // a composition question is answered by the 100% stacked bars, and not by the bars alone
        assert!(unanswered_modes("各国发电量的构成", &layers(&["stacked100"])).is_empty());
        assert_eq!(
            unanswered_modes("各国发电量的构成", &layers(&["bignums", "bars"])),
            ["composition"]
        );
    }

    #[test]
    fn reread_gaps_holds_rows_to_the_recorded_fetch() {
        let dir = tempfile::tempdir().unwrap();
        let csv = "DATAFLOW,LAST UPDATE,freq,unit,geo,TIME_PERIOD,OBS_VALUE,OBS_FLAG\nE,x,A,PC,AT,2025,44.2,p\n";
        let sha = crate::hash::sha256_bytes(csv.as_bytes());
        std::fs::create_dir_all(dir.path().join("data")).unwrap();
        std::fs::write(dir.path().join(format!("data/{sha}.csv")), csv).unwrap();
        let fetch = || {
            vec![Fetch {
                table: "t".into(),
                file: format!("data/{sha}.csv"),
                sha256: sha.clone(),
                worldbank: false,
            }]
        };
        let row = |value: f64| Row {
            src: "series:t/A.PC.AT:2025:OBS_VALUE".into(),
            table: "t".into(),
            dims: [("freq", "A"), ("unit", "PC"), ("geo", "AT")]
                .map(|(k, v)| (k.to_string(), v.to_string()))
                .into(),
            time: "2025".into(),
            value,
        };
        assert!(
            reread_gaps(dir.path(), &[row(44.2)], &fetch()).is_empty(),
            "{:?}",
            reread_gaps(dir.path(), &[row(44.2)], &fetch())
        );
        assert_eq!(
            reread_gaps(dir.path(), &[row(45.0)], &fetch()),
            ["series:t/A.PC.AT:2025:OBS_VALUE: not as its fetched file holds it"]
        );
        assert!(reread_gaps(dir.path(), &[row(44.2)], &[])[0].starts_with("no recorded fetch of t"));
        let mut other = fetch();
        other[0].sha256 = "0".repeat(64);
        assert!(reread_gaps(dir.path(), &[row(44.2)], &other)
            .iter()
            .any(|g| g.contains("not the bytes")));
    }

    /// A target row is read again from the legal-targets registry, not from a fetch: the registry's row passes, the same
    /// source at another value or another year is a finding, and a target table of a main no target is set on has no row.
    #[test]
    fn reread_gaps_holds_a_target_row_to_the_registry() {
        let dir = tempfile::tempdir().unwrap();
        let reg = crate::next_targets::target_rows("nrg_ind_ren").unwrap();
        let t = &reg[0];
        let row = |time: &str, value: f64| Row {
            src: t["src"].as_str().unwrap().into(),
            table: "target_nrg_ind_ren".into(),
            dims: [(
                "geo".to_string(),
                t["dims"]["geo"].as_str().unwrap().to_string(),
            )]
            .into(),
            time: time.into(),
            value,
        };
        assert_eq!(t["table"], format!("{TARGET_TABLE}nrg_ind_ren"));
        let (year, value) = (
            t["time"].as_str().unwrap(),
            t["value"].as_str().unwrap().parse::<f64>().unwrap(),
        );
        let gaps = reread_gaps(dir.path(), &[row(year, value)], &[]);
        assert!(gaps.is_empty(), "{gaps:?}");
        assert_eq!(
            reread_gaps(dir.path(), &[row(year, value + 1.0)], &[]),
            [format!(
                "{}: not as its fetched file holds it",
                t["src"].as_str().unwrap()
            )]
        );
        assert_eq!(reread_gaps(dir.path(), &[row("2040", value)], &[]).len(), 1);
        let mut none = row(year, value);
        none.table = "target_une_rt_a".into();
        none.src = "target:none".into();
        let gaps = reread_gaps(dir.path(), &[none], &[]);
        assert!(
            gaps.iter()
                .any(|g| g.starts_with("no registered target of une_rt_a")),
            "{gaps:?}"
        );
        assert!(
            gaps.iter()
                .any(|g| g == "target:none: no recorded fetch holds it"),
            "{gaps:?}"
        );
    }

    /// A World Bank fetch as the knowledge group records it, the file written under its sha256 in `root`: the events.jsonl
    /// line (auto, no error) and the row its one cell is.
    fn wb_run(root: &Path) -> (String, Value, Row) {
        let csv = "country,country_name,region,date,value\nDEU,\"Germany\",\"Europe\",2024,22.9\n";
        let sha = crate::hash::sha256_bytes(csv.as_bytes());
        std::fs::create_dir_all(root.join("data")).unwrap();
        std::fs::write(root.join(format!("data/{sha}.csv")), csv).unwrap();
        let event = json!({"type": "tool_execution_end", "toolName": crate::next_knowledge::DATA_PREPARE_TOOL, "auto": true,
            "isError": false, "result": {"details": {"provider": "worldbank", "dataset": "SP.X",
            "filePath": format!("data/{sha}.csv"), "sha256": sha}}});
        let row = Row {
            src: "series:SP.X@2/DEU:2024:value".into(),
            table: "SP.X@2".into(),
            dims: [("country".to_string(), "DEU".to_string())].into(),
            time: "2024".into(),
            value: 22.9,
        };
        (sha, event, row)
    }

    #[test]
    fn a_world_bank_fetch_is_read_back_like_a_eurostat_one() {
        let dir = tempfile::tempdir().unwrap();
        let (sha, event, row) = wb_run(dir.path());
        let write = |events: &[Value]| {
            let text: String = events.iter().map(|e| format!("{e}\n")).collect();
            std::fs::write(dir.path().join("events.jsonl"), text).unwrap();
        };
        write(std::slice::from_ref(&event));
        let got = fetches(dir.path());
        assert_eq!(got.len(), 1);
        assert_eq!(
            (
                got[0].table.as_str(),
                got[0].worldbank,
                got[0].sha256.as_str()
            ),
            ("SP.X@2", true, sha.as_str())
        );
        let gaps = reread_gaps(dir.path(), std::slice::from_ref(&row), &got);
        assert!(gaps.is_empty(), "{gaps:?}");
        // a value the file does not hold, and a row of a table no fetch read
        let mut changed = row.clone();
        changed.value = 23.0;
        assert_eq!(
            reread_gaps(dir.path(), &[changed], &got),
            ["series:SP.X@2/DEU:2024:value: not as its fetched file holds it"]
        );
        // a mismatched sha256, a missing file, a run the model made, an error, another provider: no read-back passes
        let mut bad = event.clone();
        bad["result"]["details"]["sha256"] = "0".repeat(64).into();
        write(&[bad]);
        assert!(
            reread_gaps(dir.path(), std::slice::from_ref(&row), &fetches(dir.path()))
                .iter()
                .any(|g| g.contains("not the bytes"))
        );
        let mut gone = event.clone();
        gone["result"]["details"]["filePath"] = "data/none.csv".into();
        write(&[gone]);
        assert!(
            reread_gaps(dir.path(), std::slice::from_ref(&row), &fetches(dir.path()))
                .iter()
                .any(|g| g.starts_with("data/none.csv:"))
        );
        for (key, value) in [("auto", Value::Null), ("isError", true.into())] {
            let mut not = event.clone();
            not[key] = value;
            write(&[not]);
            assert!(fetches(dir.path()).is_empty());
            assert!(
                reread_gaps(dir.path(), std::slice::from_ref(&row), &fetches(dir.path()))[0]
                    .starts_with("no recorded fetch of SP.X@2")
            );
        }
        for (provider, dataset) in [
            ("eurostat", "SP.X"),
            ("eurostat", "SP.X@2"),
            ("worldbank", "SP.X@2"),
            ("oecd", "SP.X"),
        ] {
            let mut other = event.clone();
            other["result"]["details"]["provider"] = provider.into();
            other["result"]["details"]["dataset"] = dataset.into();
            write(&[other]);
            let gaps = reread_gaps(dir.path(), std::slice::from_ref(&row), &fetches(dir.path()));
            assert!(
                gaps[0].starts_with("no recorded fetch of SP.X@2"),
                "{provider} {dataset}: {gaps:?}"
            );
        }
        // a fetch lent as Eurostat's for a World Bank table, or as World Bank's for a Eurostat one, is not read
        let mut lent = fetches_of(&sha, "SP.X@2", false);
        assert!(reread_gaps(dir.path(), std::slice::from_ref(&row), &lent)
            .iter()
            .any(|g| g.contains("is not its provider's")));
        lent = fetches_of(&sha, "t", true);
        let mut eu = row;
        eu.table = "t".into();
        assert!(reread_gaps(dir.path(), &[eu], &lent)
            .iter()
            .any(|g| g.contains("is not its provider's")));
    }

    fn fetches_of(sha: &str, table: &str, worldbank: bool) -> Vec<Fetch> {
        vec![Fetch {
            table: table.into(),
            file: format!("data/{sha}.csv"),
            sha256: sha.into(),
            worldbank,
        }]
    }

    /// The fetches the flow lends the gate on a page (next_run lent_fetches): a World Bank main of one country and the fetch
    /// made for a recipe's wants (every place, under the main's id). A page of a recipe that declares those same wants
    /// reads a place only the wants file holds; a row in neither file is still held by no fetch; a recipe with no wants, or
    /// with other wants, is never lent the wants file; a wants file whose bytes are not its content-addressed name is no fetch.
    #[test]
    fn a_wants_recipe_s_rows_are_read_again_from_its_wants_fetch_alone() {
        use crate::next_leaf::Want;
        let dir = tempfile::tempdir().unwrap();
        let root = dir.path();
        std::fs::create_dir_all(root.join("data")).unwrap();
        let write = |csv: &str| {
            let sha = crate::hash::sha256_bytes(csv.as_bytes());
            let file = format!("data/{sha}.csv");
            std::fs::write(root.join(&file), csv).unwrap();
            file
        };
        let head = "country,country_name,region,date,value\n";
        let main = write(&format!("{head}POL,\"Poland\",\"Europe\",2024,914.7\n"));
        let wants_file = write(&format!(
            "{head}POL,\"Poland\",\"Europe\",2024,914.7\nZAF,\"South Africa\",\"Africa\",2024,400.3\n"
        ));
        let row = |code: &str, value: f64| Row {
            src: format!("series:SP.X@2/{code}:2024:value"),
            table: "SP.X@2".into(),
            dims: [("country".to_string(), code.to_string())].into(),
            time: "2024".into(),
            value,
        };
        let wants = vec![Want::AllPlaces];
        let prepared = |file: &str| crate::next_flow::Prepared {
            id: "SP.X@2".into(),
            title: "t".into(),
            file: main.clone(),
            args: serde_json::Map::new(),
            sheet: "0123456789abcdef".into(),
            claims: Vec::new(),
            places_zh: Vec::new(),
            companions: Vec::new(),
            asked: json!([]),
            relation: None,
            chain: Vec::new(),
            wanted: Some(crate::next_flow::Wanted {
                recipe: "r".into(),
                wants: wants.clone(),
                file: file.to_string(),
            }),
        };
        let ok = [prepared(&wants_file)];
        let lent = crate::next_run::lent_fetches(root, &wants, &ok);
        assert_eq!(
            lent.iter().map(|f| f.file.as_str()).collect::<Vec<_>>(),
            [main.as_str(), wants_file.as_str()]
        );
        let gaps = reread_gaps(root, &[row("POL", 914.7), row("ZAF", 400.3)], &lent);
        assert!(gaps.is_empty(), "{gaps:?}");
        // a value the wants file does not hold, and a place neither file holds
        assert_eq!(
            reread_gaps(root, &[row("ZAF", 401.0), row("DEU", 1.0)], &lent),
            [
                "series:SP.X@2/ZAF:2024:value: not as its fetched file holds it",
                "series:SP.X@2/DEU:2024:value: no recorded fetch holds it",
            ]
        );
        // no wants, or other wants than the fetch was made for: the main alone is lent, and the other place is held by none
        for other in [
            vec![],
            vec![Want::AllPlaces, Want::ParentAggregates],
            vec![Want::ParentAggregates],
        ] {
            let lent = crate::next_run::lent_fetches(root, &other, &ok);
            assert_eq!(
                lent.iter().map(|f| f.file.as_str()).collect::<Vec<_>>(),
                [main.as_str()],
                "{other:?}"
            );
            assert_eq!(
                reread_gaps(root, &[row("POL", 914.7), row("ZAF", 400.3)], &lent),
                ["series:SP.X@2/ZAF:2024:value: no recorded fetch holds it"],
                "{other:?}"
            );
        }
        // a wants file that is not under the name of its bytes is no fetch
        let renamed = format!("data/{}.csv", "0".repeat(64));
        std::fs::copy(root.join(&wants_file), root.join(&renamed)).unwrap();
        let lent = crate::next_run::lent_fetches(root, &wants, &[prepared(&renamed)]);
        assert_eq!(lent.len(), 1);
        assert_eq!(
            reread_gaps(root, &[row("ZAF", 400.3)], &lent),
            ["series:SP.X@2/ZAF:2024:value: no recorded fetch holds it"]
        );
    }

    /// The same lending for a Eurostat main (run sm5-1206: nama_10_gdp at geo PL, its wants fetch naming every country of
    /// the table): the wants file is lent under the main's id as a Eurostat fetch, a page row of a country only that file
    /// holds is read again from it, the main's own row from either file alike, and a country neither holds is held by none.
    #[test]
    fn a_eurostat_wants_recipe_s_rows_are_read_again_from_its_wants_fetch() {
        use crate::next_leaf::Want;
        let dir = tempfile::tempdir().unwrap();
        let root = dir.path();
        std::fs::create_dir_all(root.join("data")).unwrap();
        let write = |csv: &str| {
            let sha = crate::hash::sha256_bytes(csv.as_bytes());
            let file = format!("data/{sha}.csv");
            std::fs::write(root.join(&file), csv).unwrap();
            file
        };
        let head = "DATAFLOW,LAST UPDATE,freq,unit,na_item,geo,TIME_PERIOD,OBS_VALUE,OBS_FLAG,CONF_STATUS\n";
        let line = |geo: &str, v: &str| {
            format!("ESTAT:NAMA_10_GDP(1.0),x,A,CLV_I20,B1GQ,{geo},2025,{v},,\n")
        };
        let main = write(&format!("{head}{}", line("PL", "121.0")));
        let wants_file = write(&format!(
            "{head}{}{}",
            line("DE", "104.2"),
            line("PL", "121.0")
        ));
        let row = |geo: &str, value: f64| Row {
            src: format!("series:nama_10_gdp/A.CLV_I20.B1GQ.{geo}:2025:OBS_VALUE"),
            table: "nama_10_gdp".into(),
            dims: [
                ("freq", "A"),
                ("unit", "CLV_I20"),
                ("na_item", "B1GQ"),
                ("geo", geo),
            ]
            .map(|(k, v)| (k.to_string(), v.to_string()))
            .into(),
            time: "2025".into(),
            value,
        };
        let wants = vec![Want::AllPlaces];
        let prepared = crate::next_flow::Prepared {
            id: "nama_10_gdp".into(),
            title: "t".into(),
            file: main.clone(),
            args: serde_json::Map::new(),
            sheet: "a6fbf7fa6fd7d830".into(),
            claims: Vec::new(),
            places_zh: Vec::new(),
            companions: Vec::new(),
            asked: json!([]),
            relation: None,
            chain: Vec::new(),
            wanted: Some(crate::next_flow::Wanted {
                recipe: "page_named".into(),
                wants: wants.clone(),
                file: wants_file.clone(),
            }),
        };
        let lent = crate::next_run::lent_fetches(root, &wants, std::slice::from_ref(&prepared));
        assert_eq!(
            lent.iter()
                .map(|f| (f.table.as_str(), f.file.as_str(), f.worldbank))
                .collect::<Vec<_>>(),
            [
                ("nama_10_gdp", main.as_str(), false),
                ("nama_10_gdp", wants_file.as_str(), false)
            ]
        );
        let gaps = reread_gaps(root, &[row("PL", 121.0), row("DE", 104.2)], &lent);
        assert!(gaps.is_empty(), "{gaps:?}");
        assert_eq!(
            reread_gaps(root, &[row("FR", 1.0)], &lent),
            ["series:nama_10_gdp/A.CLV_I20.B1GQ.FR:2025:OBS_VALUE: no recorded fetch holds it"]
        );
        let alone = crate::next_run::lent_fetches(root, &[], std::slice::from_ref(&prepared));
        assert_eq!(
            reread_gaps(root, &[row("DE", 104.2)], &alone),
            ["series:nama_10_gdp/A.CLV_I20.B1GQ.DE:2025:OBS_VALUE: no recorded fetch holds it"]
        );
    }

    /// Every row a run's recorded fetches hold, whoever ran them: each DATA_PREPARE_TOOL end event without error that names
    /// a provider, a dataset, a file and its sha256, read with SeriesRows when the file still holds those bytes. A World Bank
    /// dataset is its "@2" table. Rows are keyed by src; the first read of a src is kept.
    fn recorded_rows(root: &Path) -> Vec<Row> {
        let calls = Mutex::new(Vec::new());
        let mut rows: BTreeMap<String, Row> = BTreeMap::new();
        let events = std::fs::read_to_string(root.join("events.jsonl")).unwrap_or_default();
        for e in events
            .lines()
            .filter_map(|line| serde_json::from_str::<Value>(line).ok())
        {
            let d = &e["result"]["details"];
            if e["type"] != "tool_execution_end"
                || e["toolName"] != crate::next_knowledge::DATA_PREPARE_TOOL
                || e["isError"] != false
            {
                continue;
            }
            let (Some(provider), Some(dataset), Some(file), Some(sha)) = (
                d["provider"].as_str(),
                d["dataset"].as_str(),
                d["filePath"].as_str(),
                d["sha256"].as_str(),
            ) else {
                continue;
            };
            if !file.starts_with("data/") || file.split('/').any(|p| p == ".." || p.is_empty()) {
                continue;
            }
            let Ok(bytes) = std::fs::read(root.join(file)) else {
                continue;
            };
            if crate::hash::sha256_bytes(&bytes) != sha {
                continue;
            }
            let Ok(csv) = String::from_utf8(bytes) else {
                continue;
            };
            let worldbank = provider == "worldbank";
            let table = if worldbank {
                format!("{dataset}@2")
            } else {
                dataset.to_string()
            };
            let meta = TableMeta {
                id: table.clone(),
                worldbank,
                dims: Vec::new(),
                end_year: None,
                places: Vec::new(),
                place_members: Vec::new(),
                freqs: Vec::new(),
                unit: None,
            };
            let args = json!({"table": table, "csv_sha256": sha});
            let request = crate::next_knowledge::Request::SeriesRows {
                table: &meta,
                csv: &csv,
            };
            let Ok(crate::next_knowledge::Reply::SeriesRows(found)) =
                knowledge_call(&calls, "series_rows", args, request)
            else {
                continue;
            };
            for row in found {
                let value = row["value"]
                    .as_str()
                    .and_then(|v| v.trim().parse::<f64>().ok());
                let (Some(src), Some(value), Ok(dims)) = (
                    row["src"].as_str(),
                    value,
                    serde_json::from_value::<BTreeMap<String, String>>(row["dims"].clone()),
                ) else {
                    continue;
                };
                rows.entry(src.to_string()).or_insert(Row {
                    src: src.to_string(),
                    table: table.clone(),
                    dims,
                    time: row["time"].as_str().unwrap_or_default().to_string(),
                    value,
                });
            }
        }
        rows.into_values().collect()
    }

    /// The Germany replay (CLAUDE.md: a change to a check is first replayed on the Germany runs' events): for each run folder
    /// named in NEXT_GATE_REPLAY_RUNS (one per line), the fetches the gate takes from its events.jsonl (fetches) and what
    /// the read-back (reread_gaps) finds when held to every row the run's recorded fetches hold. One JSON line per run goes
    /// to NEXT_GATE_REPLAY_OUT; a gate change must leave that file byte for byte as it was. It only reads the folders.
    #[test]
    #[ignore]
    fn replay_germany_read_back() {
        let runs = std::env::var("NEXT_GATE_REPLAY_RUNS")
            .expect("NEXT_GATE_REPLAY_RUNS: run folders, one per line");
        let out = std::env::var("NEXT_GATE_REPLAY_OUT")
            .expect("NEXT_GATE_REPLAY_OUT: the verdict file to write");
        let mut lines = String::new();
        for run in runs.lines().map(str::trim).filter(|r| !r.is_empty()) {
            let root = Path::new(run);
            assert!(
                root.join("events.jsonl").is_file(),
                "{run}: no events.jsonl"
            );
            let fetched = fetches(root);
            let rows = recorded_rows(root);
            let gaps = reread_gaps(root, &rows, &fetched);
            let taken: Vec<Value> = fetched
                .iter()
                .map(|f| json!([f.table, f.file, f.sha256]))
                .collect();
            let verdict = json!({"run": run, "fetches": taken, "rows": rows.len(), "gaps": gaps});
            lines.push_str(&format!("{verdict}\n"));
        }
        std::fs::write(out, lines).unwrap();
    }
}
