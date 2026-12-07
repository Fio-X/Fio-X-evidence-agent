//! New route, visual group: the bridge to the second layer's leaf nodes (plans design-1028-node-contract). One child per panel
//! (a Node or a Python script, `Runner`); each layer is one JSON line in and one line out. Layers that reserve room are asked
//! first (`"phase": "reserve"`), in order, for the boxes and lines they will need; then every layer draws, bottom first, so a
//! layer sees the frame the base fixed, every box and line the layers under it took and every reservation. The child gets a
//! cleared environment (PATH, HOME, LANG only) and a deadline per layer. An SVG reply is taken only when every text it printed
//! has a `data-src`, a position, lies inside the panel, and touches no text or line of another layer; what a layer could not
//! place (a note or label with no free room) comes back with it as `dropped`, each named, and the panel keeps that list;
//! an HTML reply (text laid out in the browser) has no boxes here and is checked in the browser. The page's number check
//! (next_ledger::check_numbers) runs on the page as before. Each call leaves one record (node, layer, milliseconds, outcome)
//! for the caller's program event.

use std::collections::BTreeMap;
use std::io::{BufRead, BufReader, Write};
use std::ops::Range;
use std::path::Path;
use std::process::{Child, ChildStdin, Command, Stdio};
use std::sync::{mpsc, OnceLock};
use std::time::{Duration, Instant};

use serde_json::{json, Value};

use crate::next_facts::{recheck, Fact, Row, Spec, PERIOD_SRC};
use crate::next_ledger::{
    check_numbers, comment_len, tag_end, tag_parts, unescape, READ_ATTRS, VOID,
};
use crate::next_nodes::{tw, Bx, Kind, Knob, NodeInfo, Val};

/// How long one layer may take before the child is stopped and the layer refused.
pub const LAYER_DEADLINE: Duration = Duration::from_secs(2);

/// How long an external node (next_tree::node_draw) may take to send back its one reply line before the child is stopped
/// and the page refused.
pub const FILL_DEADLINE: Duration = Duration::from_secs(2);

/// How long one bake (Chrome started, the page laid out, its DOM read back) may take before the child is stopped.
pub const BAKE_DEADLINE: Duration = Duration::from_secs(20);

/// Line points closer to a text box than this (px) count as the text sitting on the line.
const LINE_PAD: f64 = 1.0;

/// The first layer samples every line a leaf returns at this step (px) itself, so a leaf's own sampling cannot hide a crossing.
const LINE_STEP: f64 = 4.0;

/// The points of a polyline every LINE_STEP px along each segment, its vertices included.
fn sampled(pts: &[(f64, f64)]) -> Vec<(f64, f64)> {
    let mut out: Vec<(f64, f64)> = pts.first().copied().into_iter().collect();
    for pair in pts.windows(2) {
        let ((x0, y0), (x1, y1)) = (pair[0], pair[1]);
        let n = ((x1 - x0).hypot(y1 - y0) / LINE_STEP).ceil().max(1.0) as usize;
        out.extend((1..=n).map(|i| {
            let f = i as f64 / n as f64;
            (x0 + (x1 - x0) * f, y0 + (y1 - y0) * f)
        }));
    }
    out
}

/// How a panel's child is started: the program and its arguments.
#[derive(Clone, Debug, PartialEq)]
pub struct Runner {
    pub program: String,
    pub args: Vec<String>,
}

impl Runner {
    /// `node <script>`.
    pub fn node(script: &Path) -> Runner {
        Runner {
            program: "node".into(),
            args: vec![script.display().to_string()],
        }
    }

    /// `python3 -I -B <script>`: no user site, no PYTHON* variables, the script's folder not on the path unless it puts it
    /// there, and no __pycache__ written beside the leaves.
    pub fn python(script: &Path) -> Runner {
        Runner {
            program: "python3".into(),
            args: vec!["-I".into(), "-B".into(), script.display().to_string()],
        }
    }
}

/// One layer to draw: a registered leaf node under its layer name, with its rows (long table, every printed value as
/// {src, text}) and its knobs already checked against the registry; `reserve` when the registry says it claims room first.
/// The fields are private so that only `Layer::registered` builds one.
pub struct Layer<'a> {
    node: &'a str,
    layer: &'a str,
    rows: Value,
    knobs: Value,
    reserve: bool,
}

/// The leaf registry, as the second layer writes it from the prototype's knobs (runtime/leaves_py/knobs.py): each leaf
/// node with its knobs and whether it reserves room before the others draw, the composite nodes (a group of layers, by
/// name, bottom first; a page recipe is one), and the nodes that still read a knob from an older page key of the same
/// name, each with the path in the hero where it reads them ([] the hero, ["data"] hero.data).
pub struct Leaves {
    pub nodes: BTreeMap<String, Leaf>,
    pub groups: BTreeMap<String, Vec<String>>,
    pub legacy: Vec<(String, Vec<String>)>,
    /// The page recipes, in the order the flow tries them: the first whose shape the tables have is the page's.
    pub recipes: Vec<Recipe>,
}

pub struct Leaf {
    pub info: &'static NodeInfo,
    pub reserve: bool,
    /// The shape conditions the node needs its tables to meet (knobs.py EATS); none stated is empty.
    pub eats: Vec<String>,
}

/// A page recipe, a page's outermost composite node (knobs.py RECIPES): the layers its page draws, bottom first; the shape
/// conditions its tables must meet, in the order they are checked; the charts the charts step must have drawn its main as
/// (none: the shape alone decides); the program's picks over the shape and the claims; the knobs it exposes (node.knob); and
/// its page's time window, the two picks it runs between (["t0", "t1"]: from t0's first month to t1's last), which every
/// layer that reads a time keeps to (none: each layer its own); the pairs of its layers that print the same measure by
/// design (same_measure; none: no two may, next_run.rs page_checks); and whether its page has a slot for the illustration
/// strip (strip; run.py STRIP_SLOT places it): only then does the flow ask for one and hold the page to placing it.
#[derive(Clone, Debug)]
pub struct Recipe {
    pub name: String,
    pub layers: Vec<String>,
    pub eats: Vec<String>,
    pub charts: Vec<String>,
    pub picks: Vec<String>,
    pub exposes: Vec<String>,
    pub window: Vec<String>,
    pub same_measure: Vec<(String, String)>,
    pub strip: bool,
    /// The page places an opening picture over its header (knobs.json recipes[].opening, run.OPENING_SLOT): the flow asks the
    /// visual group's IllusHero for it, the strip standing in when it cannot be made.
    pub opening: bool,
    /// The recipe's layers it binds external (knobs.json recipes[].external, which knobs.py writes from the page tree core's
    /// bindings; none written is rust): the flow
    /// asks the visual group's NodeDeclare and NodeDraw for them instead of a rust fill.
    pub external: Vec<String>,
    /// Its external layers the core lays out in a view frame (knobs.json recipes[].points, which knobs.py writes from the
    /// bindings' frames): the flow gives their declaration the map points and the extent it computes.
    pub points: Vec<String>,
    /// Its layers whose dropped items are short notes, each with where the page spec lists them, a JSON pointer (knobs.json
    /// recipes[].short_notes, from knobs.py SHORT_NOTES): a page goes on without a few of them (next_run notes_let_go).
    pub short_notes: Vec<(String, String)>,
    /// The data relation the recipe answers, by its name in RELATIONS (knobs.json recipes[].relation, from knobs.py): the flow
    /// passes over it when the table step kept another for the main table; None answers any relation.
    pub relation: Option<String>,
    /// Only a block of a many-block page draws it (knobs.json recipes[].blocks_only, from knobs.py): a short page passes over it.
    pub blocks_only: bool,
    /// The one condition of its eats the recipe may go without, and the minimums it then takes the page behind (knobs.json
    /// recipes[].without, from knobs.py, the reason beside them there): next_run shape_for, recipe_request.
    pub without: Option<Without>,
    /// The rows the recipe asks layer 1 to fetch beyond the main's own when its shape is short of its without minimums
    /// (knobs.json recipes[].wants, from knobs.py WANTS; none written is empty): next_flow wanted_rows fetches them once, and
    /// only a recipe that declares the same wants reads them (next_run recipe_request).
    pub wants: Vec<Want>,
    /// The most findings the recipe's findings step may tell (knobs.json recipes[].picks_max, from knobs.py; none written: the
    /// flow's own most, next_run STORY_TOLD). Data of the second layer: a page whose findings child tells more sections in one
    /// fixed order declares that many; layer 1 only compares counts.
    pub picks_max: Option<usize>,
}

/// One kind of rows a recipe wants beyond the main's (knobs.py WANTS, a closed list): every place of the main's table
/// (AllPlaces), the aggregates over them too (ParentAggregates), the years before the main's up to n in all (HistoryYears),
/// a companion table of a relation (Companion; knobs.py refuses it until layer 1 fetches it).
#[derive(Clone, Debug, PartialEq)]
pub enum Want {
    AllPlaces,
    ParentAggregates,
    HistoryYears(u32),
    Companion(String),
}

/// A recipe's minimums when it goes without one of its conditions (knobs.json recipes[].without): the condition passed over
/// when the tables do not meet it, the countries the main must then hold at least, and the findings its findings step must
/// then give at least. All three are data in the registry; layer 1 compares counts only.
#[derive(Debug, Clone, PartialEq)]
pub struct Without {
    pub condition: String,
    pub members: usize,
    /// The most countries the main may then hold (knobs.json recipes[].without.members_max); None: no most.
    pub members_max: Option<usize>,
    pub findings: usize,
    /// The relations, besides the recipe's own, the table step may have kept when the recipe went without its condition
    /// (a ranking of the last year has the years' rows too): with its condition met, only the recipe's own relation counts.
    pub relations: Vec<String>,
}

const LEAVES: &str = include_str!("../runtime/leaves_py/knobs.json");

/// The registry, read once; the table is checked in, so a malformed one fails the first test, not a run.
pub fn leaves() -> &'static Leaves {
    static TABLE: OnceLock<Leaves> = OnceLock::new();
    // NodeInfo keeps 'static names, as the Rust-drawn nodes have; the table is read once, so leaking it is bounded.
    fn word(s: &Value) -> &'static str {
        Box::leak(
            s.as_str()
                .expect("knobs.json: a word")
                .to_string()
                .into_boxed_str(),
        )
    }
    // a list of words; an absent one is empty
    fn words(v: &Value) -> Vec<String> {
        v.as_array()
            .into_iter()
            .flatten()
            .map(|w| w.as_str().expect("knobs.json: a word").to_string())
            .collect()
    }
    TABLE.get_or_init(|| {
        let t: Value = serde_json::from_str(LEAVES).expect("knobs.json");
        let knob = |k: &Value| Knob {
            name: word(&k["name"]),
            kind: match k["options"].as_array() {
                None if k["codes"].as_bool() == Some(true) => Kind::Codes {
                    default: word(&k["default"]),
                },
                Some(o) => Kind::Pick {
                    default: word(&k["default"]),
                    options: Box::leak(o.iter().map(word).collect::<Vec<_>>().into_boxed_slice()),
                },
                None => {
                    let n = |f: &str| k[f].as_f64().expect("knobs.json: a number");
                    Kind::Range {
                        default: n("default"),
                        min: n("min"),
                        max: n("max"),
                        step: n("step"),
                    }
                }
            },
        };
        let nodes = t["nodes"]
            .as_object()
            .expect("knobs.json: nodes")
            .iter()
            .map(|(name, n)| {
                let knobs: Vec<Knob> = n["knobs"]
                    .as_array()
                    .expect("knobs.json: knobs")
                    .iter()
                    .map(knob)
                    .collect();
                let info = NodeInfo {
                    name: word(&json!(name)),
                    needs: &[],
                    knobs: Box::leak(knobs.into_boxed_slice()),
                    inner: None,
                };
                let reserve = n["reserve"].as_bool().expect("knobs.json: reserve");
                (
                    name.clone(),
                    Leaf {
                        info: Box::leak(Box::new(info)),
                        reserve,
                        eats: words(&n["eats"]),
                    },
                )
            });
        let legacy = t["legacy"]
            .as_object()
            .expect("knobs.json: legacy")
            .iter()
            .map(|(node, at)| {
                (
                    node.clone(),
                    at.as_array()
                        .expect("knobs.json: a path")
                        .iter()
                        .map(|p| word(p).to_string())
                        .collect(),
                )
            });
        let legacy = legacy.collect();
        let groups = t["groups"]
            .as_object()
            .expect("knobs.json: groups")
            .iter()
            .map(|(name, layers)| {
                (
                    name.clone(),
                    layers
                        .as_array()
                        .expect("knobs.json: a group")
                        .iter()
                        .map(|l| word(l).to_string())
                        .collect(),
                )
            });
        // a recipe's wants as knobs.json writes them (recipes[].wants, knobs.py WANTS): a word, or an object of one key;
        // absent is none; anything else panics, as the rest of the table does, so a malformed registry fails the first test
        let wants_of = |v: &Value| -> Vec<Want> {
            v.as_array()
                .into_iter()
                .flatten()
                .map(|w| match (w.as_str(), w.as_object()) {
                    (Some("all_places"), _) => Want::AllPlaces,
                    (Some("parent_aggregates"), _) => Want::ParentAggregates,
                    (_, Some(o)) if o.len() == 1 && o.contains_key("history_years") => {
                        Want::HistoryYears(
                            o["history_years"]
                                .as_u64()
                                .and_then(|n| u32::try_from(n).ok())
                                .expect("knobs.json: history_years is a whole number"),
                        )
                    }
                    (_, Some(o)) if o.len() == 1 && o.contains_key("companion") => Want::Companion(
                        o["companion"]
                            .as_str()
                            .expect("knobs.json: a companion want names a relation")
                            .to_string(),
                    ),
                    _ => panic!("knobs.json: a recipe's want {w} is none of WANTS"),
                })
                .collect()
        };
        let recipes = t["recipes"]
            .as_array()
            .expect("knobs.json: recipes")
            .iter()
            .map(|r| Recipe {
                name: r["name"]
                    .as_str()
                    .expect("knobs.json: a recipe name")
                    .to_string(),
                layers: words(&r["layers"]),
                eats: words(&r["eats"]),
                charts: words(&r["charts"]),
                picks: words(&r["picks"]),
                exposes: words(&r["exposes"]),
                window: words(&r["window"]),
                // TODO(item 5): the column page's map (bubbles) and its bars show the same numbers; once item 5 gives one of
                // them other values, the column recipe's declaration goes, and with it page_checks' warning path
                same_measure: r["same_measure"]
                    .as_array()
                    .into_iter()
                    .flatten()
                    .map(|p| match &words(p)[..] {
                        [a, b] => (a.clone(), b.clone()),
                        _ => panic!("knobs.json: a same_measure pair is two layers"),
                    })
                    .collect(),
                strip: match &r["strip"] {
                    Value::Null => false,
                    v => v
                        .as_bool()
                        .expect("knobs.json: a recipe's strip is true or false"),
                },
                opening: match &r["opening"] {
                    Value::Null => false,
                    v => v
                        .as_bool()
                        .expect("knobs.json: a recipe's opening is true or false"),
                },
                external: words(&r["external"]),
                points: words(&r["points"]),
                short_notes: r["short_notes"]
                    .as_array()
                    .into_iter()
                    .flatten()
                    .map(|n| (word(&n["layer"]).to_string(), word(&n["at"]).to_string()))
                    .collect(),
                relation: r["relation"].as_str().map(str::to_string),
                blocks_only: match &r["blocks_only"] {
                    Value::Null => false,
                    v => v
                        .as_bool()
                        .expect("knobs.json: a recipe's blocks_only is true or false"),
                },
                without: match &r["without"] {
                    Value::Null => None,
                    w => {
                        let n = |k: &str| {
                            w[k].as_u64()
                                .expect("knobs.json: a recipe's without minimum is a whole number")
                                as usize
                        };
                        Some(Without {
                            condition: word(&w["condition"]).to_string(),
                            members: n("members"),
                            members_max: match &w["members_max"] {
                                Value::Null => None,
                                m => Some(m.as_u64().expect(
                                    "knobs.json: a recipe's without members_max is a whole number",
                                ) as usize),
                            },
                            findings: n("findings"),
                            relations: w["relations"]
                                .as_array()
                                .expect("knobs.json: a recipe's without relations is a list")
                                .iter()
                                .map(|r| {
                                    r.as_str()
                                        .expect("knobs.json: a relation is a name")
                                        .to_string()
                                })
                                .collect(),
                        })
                    }
                },
                wants: wants_of(&r["wants"]),
                picks_max: match &r["picks_max"] {
                    Value::Null => None,
                    v => Some(
                        v.as_u64()
                            .expect("knobs.json: a recipe's picks_max is a whole number")
                            as usize,
                    ),
                },
            });
        Leaves {
            nodes: nodes.collect(),
            groups: groups.collect(),
            legacy,
            recipes: recipes.collect(),
        }
    })
}

/// Every knob value a page sets for its leaves against the registry: `hero.style` ({node: {knob: value}}) and the older
/// keys each legacy node reads, where it reads them (frame the hero's, base hero.data's). One refusal per value that is off its node, its knob or its range, naming what is
/// allowed and one example; the ranges are the prototype's and are never widened here.
pub fn check_style(hero: &Value) -> Vec<String> {
    let t = leaves();
    let mut bad = vec![];
    let mut set: Vec<(String, &str, &str, &Value)> = vec![];
    match hero.get("style").map(Value::as_object) {
        None => {}
        Some(None) => bad.push("style: not a table of nodes".to_string()),
        Some(Some(style)) => {
            for (node, kv) in style {
                match kv.as_object() {
                    Some(kv) => {
                        set.extend(kv.iter().map(|(k, v)| {
                            (format!("style.{node}.{k}"), node.as_str(), k.as_str(), v)
                        }))
                    }
                    None => bad.push(format!("style.{node}: not a table of knobs")),
                }
            }
        }
    }
    for (node, at) in &t.legacy {
        let Some(cfg) = at.iter().try_fold(hero, |c, p| c.get(p)) else {
            continue;
        };
        for k in t.nodes.get(node).map_or(&[][..], |l| l.info.knobs) {
            if let Some(v) = cfg.get(k.name) {
                let path = at
                    .iter()
                    .map(String::as_str)
                    .chain([k.name])
                    .collect::<Vec<_>>()
                    .join(".");
                set.push((format!("{path} (read by {node})"), node, k.name, v));
            }
        }
    }
    for (path, node, k, v) in set {
        let Some(leaf) = t.nodes.get(node).filter(|l| !l.info.knobs.is_empty()) else {
            let with: Vec<_> = t
                .nodes
                .iter()
                .filter(|(_, l)| !l.info.knobs.is_empty())
                .map(|(n, _)| n.as_str())
                .collect();
            bad.push(format!(
                "{path}: no leaf node {node} takes knobs; e.g. one of {}",
                with.join("|")
            ));
            continue;
        };
        let Some(knob) = leaf.info.knobs.iter().find(|x| x.name == k) else {
            let names: Vec<_> = leaf.info.knobs.iter().map(|x| x.name).collect();
            bad.push(format!(
                "{path}: {node} has no knob {k}; e.g. one of {}",
                names.join("|")
            ));
            continue;
        };
        let val = match v {
            Value::Number(x) => Val::Num(x.as_f64().unwrap_or(f64::NAN)),
            Value::String(w) => Val::Word(w.clone()),
            _ => {
                bad.push(format!(
                    "{path}: {v} is neither a number nor a word; e.g. {}",
                    knob.default_val()
                ));
                continue;
            }
        };
        if let Err(e) = knob.check(&path, &val) {
            bad.push(e);
        }
    }
    bad
}

impl<'a> Layer<'a> {
    /// The layer's name in its recipe.
    pub fn name(&self) -> &str {
        self.layer
    }

    /// The knobs the layer's child is given (the page's fill knobs, with the recipe's external layers and their placed
    /// geometry, next_visual fill).
    pub fn knobs(&self) -> &Value {
        &self.knobs
    }

    /// A layer of a registered leaf node or composite node: it reserves room first when the registry says the leaf does
    /// (a composite reserves none itself), and the page's knob values (`knobs.spec.hero`) are checked against the registry
    /// before any leaf runs.
    pub fn registered(
        node: &'a str,
        layer: &'a str,
        rows: Value,
        knobs: Value,
    ) -> Result<Layer<'a>, Vec<String>> {
        let t = leaves();
        let reserve = match t.nodes.get(node) {
            Some(leaf) => leaf.reserve,
            None if t.groups.contains_key(node) => false,
            None => {
                let names: Vec<_> = t
                    .nodes
                    .keys()
                    .chain(t.groups.keys())
                    .map(String::as_str)
                    .collect();
                return Err(vec![format!(
                    "{layer}: no leaf or composite node {node}; e.g. one of {}",
                    names.join("|")
                )]);
            }
        };
        let bad = knobs
            .pointer("/spec/hero")
            .map(check_style)
            .unwrap_or_default();
        if !bad.is_empty() {
            return Err(bad.into_iter().map(|b| format!("{layer}: {b}")).collect());
        }
        Ok(Layer {
            node,
            layer,
            rows,
            knobs,
            reserve,
        })
    }

    /// Test-only: the layer's node and rows, to draw it again with other knobs.
    #[cfg(test)]
    pub(crate) fn parts(&self) -> (&'a str, &Value) {
        (self.node, &self.rows)
    }

    /// Test-only: a layer of a twin leaf no registry lists (fixtures/next_leaf), with no rows and its knobs as given.
    #[cfg(test)]
    pub(crate) fn twin(node: &'a str, layer: &'a str, knobs: Value) -> Layer<'a> {
        Layer {
            node,
            layer,
            rows: json!([]),
            knobs,
            reserve: false,
        }
    }
}

/// A text the leaf printed: its box before turning (by the first layer's width rule), turned `rot` degrees clockwise (as
/// SVG's rotate) about `at`, the point it was drawn at.
#[derive(Clone, Debug, PartialEq)]
pub struct Text {
    pub src: String,
    pub text: String,
    pub layer: String,
    pub bx: Bx,
    pub rot: f64,
    pub at: (f64, f64),
}

/// What one layer cost and how it ended, for the caller's program event.
#[derive(Clone, Debug, PartialEq)]
pub struct Record {
    pub node: String,
    pub layer: String,
    pub ms: u128,
    pub outcome: String,
}

/// The panel as drawn: each layer's SVG fragment bottom first, the HTML layers over it, every text with its box, the frame
/// the base fixed; `layers` holds every fragment taken under its layer's name, in the order taken and whether it is html, the
/// bytes the page phase is sent and must keep; `dropped` what the taken layers said they could not place, in the order said.
#[derive(Debug, Default)]
pub struct Panel {
    pub svg: Vec<String>,
    pub html: Vec<String>,
    pub layers: Vec<(String, String, bool)>,
    pub texts: Vec<Text>,
    pub lines: Vec<(String, Vec<(f64, f64)>)>,
    pub frame: Value,
    pub dropped: Vec<Dropped>,
    /// The radius scale each taken layer that says one drew at, as it said it: {"layer", "r_used", "r_steps", "r_min_lifted",
    /// "r_min_codes"} (the bubbles leaf: the scale drawn, how many knob steps under its r_max, and how many circles, and whose
    /// codes, it lifted to r_min on that scale, off the scale by area), in the order taken; the flow writes it into the page's event.
    pub scales: Vec<Value>,
}

/// One thing a layer was given and did not draw: its layer, its id (the place's code where the leaf has one, else the
/// leaf's own name for it, e.g. note3) and why, in the leaf's words. The page goes out without it; the flow keeps it in the
/// page's ledger (next_ledger::dropped_entry), so what is missing is on record with the request.
#[derive(Clone, Debug, PartialEq)]
pub struct Dropped {
    pub layer: String,
    pub id: String,
    pub why: String,
}

/// A reply's `dropped` list ([{"id", "why"}], each a non-empty string, no id twice), or why it cannot be taken. A layer
/// that dropped all it was given is taken too (drawn empty): its items are kept like any other, and the page goes out.
fn dropped_items(layer: &str, reply: &Value) -> Result<Vec<Dropped>, Vec<String>> {
    let (mut out, mut bad) = (Vec::<Dropped>::new(), Vec::new());
    let items = match &reply["dropped"] {
        Value::Null => return Ok(out),
        Value::Array(items) => items,
        other => return Err(vec![format!("{layer}: dropped {other} is no list")]),
    };
    for item in items {
        let said = |k: &str| item[k].as_str().map(str::trim).filter(|s| !s.is_empty());
        match (said("id"), said("why")) {
            (Some(id), _) if out.iter().any(|d| d.id == id) => {
                bad.push(format!("{layer}: dropped {id} twice"))
            }
            (Some(id), Some(why)) => out.push(Dropped {
                layer: layer.to_string(),
                id: id.to_string(),
                why: why.to_string(),
            }),
            _ => bad.push(format!(
                "{layer}: a dropped item {item} names no id and why"
            )),
        }
    }
    if bad.is_empty() {
        Ok(out)
    } else {
        Err(bad)
    }
}

/// The box of a text drawn at (x, y) with the given anchor, by `tw`: on its baseline, ascent 0.9 em and descent 0.25 em
/// (runtime/nodes/common.mjs uses the same); with `baseline` "middle" or "central", the same height centred on y.
fn text_box(x: f64, y: f64, size: f64, anchor: &str, baseline: &str, text: &str) -> Bx {
    let w = tw(text, size);
    let x0 = match anchor {
        "middle" => x - w / 2.0,
        "end" => x - w,
        _ => x,
    };
    let (up, down) = match baseline {
        "middle" | "central" => (0.575, 0.575),
        _ => (0.9, 0.25),
    };
    [x0, y - size * up, x0 + w, y + size * down]
}

/// The point p turned with the text by `deg` about `at`.
fn turn(p: (f64, f64), at: (f64, f64), deg: f64) -> (f64, f64) {
    let (s, c) = deg.to_radians().sin_cos();
    let (dx, dy) = (p.0 - at.0, p.1 - at.1);
    (at.0 + dx * c - dy * s, at.1 + dx * s + dy * c)
}

/// The four corners of a text's box as drawn.
fn corners(t: &Text) -> [(f64, f64); 4] {
    let b = t.bx;
    [(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])].map(|p| turn(p, t.at, t.rot))
}

/// The upright box around a text as drawn: what other layers are told it takes.
fn bounds(t: &Text) -> Bx {
    corners(t).iter().fold(
        [
            f64::INFINITY,
            f64::INFINITY,
            f64::NEG_INFINITY,
            f64::NEG_INFINITY,
        ],
        |b, &(x, y)| [b[0].min(x), b[1].min(y), b[2].max(x), b[3].max(y)],
    )
}

/// Two drawn boxes share area: no edge direction of either separates them (touching edges do not count).
fn overlap(a: &Text, b: &Text) -> bool {
    let (ca, cb) = (corners(a), corners(b));
    let span = |cs: &[(f64, f64); 4], (ux, uy): (f64, f64)| {
        cs.iter()
            .map(|&(x, y)| x * ux + y * uy)
            .fold((f64::INFINITY, f64::NEG_INFINITY), |(lo, hi), v| {
                (lo.min(v), hi.max(v))
            })
    };
    [a.rot, b.rot].iter().all(|&deg| {
        let (s, c) = deg.to_radians().sin_cos();
        [(c, s), (-s, c)].iter().all(|&axis| {
            let ((a0, a1), (b0, b1)) = (span(&ca, axis), span(&cb, axis));
            a0 < b1 && a1 > b0
        })
    })
}

fn on_line(t: &Text, pts: &[(f64, f64)]) -> bool {
    let b = t.bx;
    pts.iter().any(|&p| {
        let (x, y) = turn(p, t.at, -t.rot);
        b[0] - LINE_PAD < x && x < b[2] + LINE_PAD && b[1] - LINE_PAD < y && y < b[3] + LINE_PAD
    })
}

/// Every reason a reply cannot go on the panel: a text with no source, no position or out of the panel, a text over another
/// text or over a line of another layer, a line of this layer over a text below it.
fn faults(
    panel: &Panel,
    w: f64,
    h: f64,
    layer: &str,
    texts: &[Text],
    lines: &[Vec<(f64, f64)>],
) -> Vec<String> {
    let mut out = Vec::new();
    for (i, t) in texts.iter().enumerate() {
        let b = bounds(t);
        if t.src.is_empty() {
            out.push(format!("{layer}: {:?} has no src", t.text));
        }
        if !b.iter().all(|v| v.is_finite()) {
            out.push(format!("{layer}: {:?} has no position", t.text));
        } else if b[0] < 0.0 || b[1] < 0.0 || b[2] > w || b[3] > h {
            out.push(format!(
                "{layer}: {:?} at {b:?} is outside the panel {w}x{h}",
                t.text
            ));
        }
        for o in panel.texts.iter().chain(&texts[i + 1..]) {
            if overlap(t, o) {
                out.push(format!(
                    "{layer}: {:?} overlaps {:?} of {}",
                    t.text, o.text, o.layer
                ));
            }
        }
        for (other, pts) in &panel.lines {
            if on_line(t, pts) {
                out.push(format!("{layer}: {:?} sits on a line of {other}", t.text));
            }
        }
    }
    for t in &panel.texts {
        if lines.iter().any(|pts| on_line(t, pts)) {
            out.push(format!(
                "{layer}: a line runs over {:?} of {}",
                t.text, t.layer
            ));
        }
    }
    out
}

/// The strings of a reply's array field (`refused`).
fn strs(reply: &Value, key: &str) -> Vec<String> {
    reply[key]
        .as_array()
        .map(|r| {
            r.iter()
                .filter_map(|x| x.as_str().map(str::to_string))
                .collect()
        })
        .unwrap_or_default()
}

/// Every `<text>` element of a fragment as (source, text): the source is its `data-src`, or else the `data-src` of each
/// element inside it joined by "+" (a text holding several numbers), or else ""; the text is its content, tags dropped.
fn drawn_texts(svg: &str) -> Vec<(String, String)> {
    let src_of = |attrs: &[(String, String)]| {
        attrs
            .iter()
            .find(|(k, _)| k == "data-src")
            .map(|(_, v)| v.clone())
    };
    let mut out = Vec::new();
    let mut rest = svg;
    while let Some(at) = rest.find('<') {
        rest = &rest[at..];
        let Some(end) = tag_end(rest) else { break };
        let (name, attrs) = tag_parts(&rest[1..end]);
        rest = &rest[end + 1..];
        if name != "text" {
            continue;
        }
        let close = rest.find("</text>").unwrap_or(rest.len());
        let (mut body, mut words, mut inner) = (&rest[..close], String::new(), Vec::new());
        while let Some(lt) = body.find('<') {
            words.push_str(&body[..lt]);
            body = &body[lt..];
            let Some(gt) = tag_end(body) else { break };
            inner.extend(src_of(&tag_parts(&body[1..gt]).1));
            body = &body[gt + 1..];
        }
        if !body.contains('<') {
            words.push_str(body);
        }
        out.push((
            src_of(&attrs).unwrap_or_else(|| inner.join("+")),
            unescape(&words),
        ));
        rest = &rest[close..];
    }
    out
}

/// The elements an svg layer may hold, lower-case. Inside inline svg the browser leaves svg at any html start tag (div,
/// span, b, font with color, ...) and shows it as html, a text `drawn_texts` never sees; so the list is closed, not open.
/// Filter primitives go in by name: feImage loads a file like image does. Out until a node needs one: image and a, and
/// use, symbol, pattern, marker and textPath, which re-place, repeat or bend a text where `drawn_texts` reads no box.
const SVG_TAGS: &[&str] = &[
    "svg",
    "g",
    "path",
    "line",
    "polyline",
    "polygon",
    "rect",
    "circle",
    "ellipse",
    "text",
    "tspan",
    "defs",
    "clippath",
    "lineargradient",
    "radialgradient",
    "stop",
    "title",
    "desc",
    "filter",
    "fegaussianblur",
];

/// Why an svg fragment cannot be drawn as svg: a start tag off `SVG_TAGS` (any prefix such as `svg:` dropped), a CDATA
/// section (shown as text, read by no check here), an `on*` handler, or an href that points anywhere but a `#` inside the page. None when it is plain svg.
fn svg_markup(svg: &str) -> Option<String> {
    let b = svg.as_bytes();
    let mut i = 0;
    while let Some(off) = svg[i..].find('<') {
        i += off + 1;
        if svg[i..].starts_with("![CDATA[") {
            return Some("holds a CDATA section, a text no reader here sees".to_string());
        }
        if let Some(body) = svg[i..].strip_prefix("!--") {
            match comment_len(body) {
                Ok(n) => i += 3 + n,
                Err(e) => return Some(format!("holds {e}")),
            }
            continue;
        }
        if !b.get(i).is_some_and(u8::is_ascii_alphabetic) {
            continue; // an end tag or a bare "<"
        }
        let start = i;
        while i < b.len() && !b[i].is_ascii_whitespace() && b[i] != b'/' && b[i] != b'>' {
            i += 1;
        }
        let name = svg[start..i].to_ascii_lowercase();
        let local = name.rsplit(':').next().unwrap_or("");
        if !SVG_TAGS.contains(&local) {
            return Some(format!(
                "holds <{}>, which is not svg; html goes in an html layer",
                &svg[start..i]
            ));
        }
        loop {
            while i < b.len() && (b[i].is_ascii_whitespace() || b[i] == b'/') {
                i += 1;
            }
            if i >= b.len() || b[i] == b'>' {
                break;
            }
            let at = i;
            while i < b.len() && !b[i].is_ascii_whitespace() && !matches!(b[i], b'=' | b'>' | b'/')
            {
                i += 1;
            }
            let attr = svg[at..i].to_ascii_lowercase();
            let mut value = "";
            if b.get(i) == Some(&b'=') {
                i += 1;
                let q = b.get(i).copied().filter(|c| *c == b'"' || *c == b'\'');
                let from = i + q.is_some() as usize;
                let end = match q {
                    Some(q) => svg[from..].find(q as char).map_or(b.len(), |e| from + e),
                    None => svg[from..]
                        .find(|c: char| c.is_ascii_whitespace() || c == '>')
                        .map_or(b.len(), |e| from + e),
                };
                value = &svg[from..end];
                i = (end + q.is_some() as usize).min(b.len());
            }
            if attr.starts_with("on") {
                return Some(format!("<{name}> carries the handler {attr}"));
            }
            if (attr == "href" || attr.ends_with(":href")) && !value.trim_start().starts_with('#') {
                return Some(format!(
                    "<{name}> {attr} points outside the page ({value:?}); only #ids inside it"
                ));
            }
        }
    }
    None
}

/// The src a word laid over a layer's picture as html takes in the checks (take's `words`): never a ledger entry's.
pub const WORDS_OVER: &str = "~words";

/// Reads one reply into the panel, or the reasons it was refused. Only the first layer (the base) may fix the frame.
fn take(
    panel: &mut Panel,
    w: f64,
    h: f64,
    layer: &str,
    first: bool,
    reply: &Value,
) -> Result<(), Vec<String>> {
    let refused = strs(reply, "refused");
    if !refused.is_empty() {
        return Err(refused);
    }
    // What a leaf could not place does not stop the page: it is kept on the panel, named, once the layer is taken.
    let dropped = dropped_items(layer, reply)?;
    if !first && !reply["frame"].is_null() {
        return Err(vec![format!(
            "{layer}: only the base layer fixes the frame"
        )]);
    }
    let reported = reply["texts"].as_array().cloned().unwrap_or_default();
    let lines_given = reply["lines"].as_array().is_some_and(|l| !l.is_empty());
    if let Some(html) = reply["html"].as_str() {
        // Laid out in the browser: no boxes here, so it may report none; check_numbers and the browser check read it.
        if !reported.is_empty() || lines_given || !reply["svg"].is_null() {
            return Err(vec![format!(
                "{layer}: an html layer reports no texts or lines and draws no svg; they are checked in the browser"
            )]);
        }
        panel.html.push(html.to_string());
        panel
            .layers
            .push((layer.to_string(), html.to_string(), true));
        panel.dropped.extend(dropped);
        return Ok(());
    }
    let svg = reply["svg"]
        .as_str()
        .ok_or_else(|| vec![format!("{layer}: no svg")])?;
    // html inside an svg would be a text the reader below never sees, past the html layers' own rule
    if let Some(why) = svg_markup(svg) {
        return Err(vec![format!("{layer}: an svg layer {why}")]);
    }
    let mut bad = Vec::new();
    let as_text = |t: &Value, src: Option<&str>, bad: &mut Vec<String>| {
        let s = |k: &str| t[k].as_str().unwrap_or("").to_string();
        let n = |k: &str| t[k].as_f64().unwrap_or(f64::NAN);
        let (x, y, size) = (n("x"), n("y"), n("size"));
        if !(size.is_finite() && size > 0.0) {
            bad.push(format!("{layer}: {:?} has no size", s("text")));
        }
        Text {
            src: src.map_or_else(|| s("src"), str::to_string),
            text: s("text"),
            layer: layer.to_string(),
            bx: text_box(x, y, size, &s("anchor"), &s("baseline"), &s("text")),
            rot: t["rot"].as_f64().unwrap_or(0.0),
            at: (x, y),
        }
    };
    // the words a story layer lays over its picture as html (WORDS_OVER): no ledger entry, so no src of their own, but
    // placed, sized and checked here as its svg texts are (inside the panel, over no other text or line); a digit among
    // them, an empty one or an svg text claiming to be one refuses (a number is printed only marked)
    let words: Vec<Text> = reply["words"]
        .as_array()
        .into_iter()
        .flatten()
        .map(|t| as_text(t, Some(WORDS_OVER), &mut bad))
        .collect();
    for t in &words {
        if t.text.trim().is_empty() || t.text.chars().any(char::is_numeric) {
            bad.push(format!(
                "{layer}: the word laid over {:?} is empty or holds a digit",
                t.text
            ));
        }
    }
    let texts: Vec<Text> = reported
        .iter()
        .map(|t| as_text(t, None, &mut bad))
        .collect();
    // The texts reported are the texts drawn: a <text> left out of the report would escape the checks below.
    let mut drawn = drawn_texts(svg);
    let mut said: Vec<(String, String)> = texts
        .iter()
        .map(|t| (t.src.clone(), t.text.clone()))
        .collect();
    drawn.sort();
    said.sort();
    if drawn != said {
        bad.push(format!(
            "{layer}: the svg draws texts {drawn:?} but reports {said:?}"
        ));
    }
    if texts.iter().any(|t| t.src == WORDS_OVER) {
        bad.push(format!(
            "{layer}: an svg text names itself a word laid over the picture"
        ));
    }
    let texts: Vec<Text> = texts.into_iter().chain(words).collect();
    let lines: Vec<Vec<(f64, f64)>> = reply["lines"]
        .as_array()
        .map(|ls| {
            ls.iter()
                .map(|l| {
                    let vertices: Vec<(f64, f64)> = l
                        .as_array()
                        .into_iter()
                        .flatten()
                        .filter_map(|p| Some((p[0].as_f64()?, p[1].as_f64()?)))
                        .collect();
                    sampled(&vertices)
                })
                .collect()
        })
        .unwrap_or_default();
    bad.extend(faults(panel, w, h, layer, &texts, &lines));
    if !bad.is_empty() {
        return Err(bad);
    }
    panel.svg.push(svg.to_string());
    panel
        .layers
        .push((layer.to_string(), svg.to_string(), false));
    panel.texts.extend(texts);
    panel
        .lines
        .extend(lines.into_iter().map(|l| (layer.to_string(), l)));
    if !reply["frame"].is_null() {
        panel.frame = reply["frame"].clone();
    }
    panel.dropped.extend(dropped);
    if !reply["r_used"].is_null() {
        panel.scales.push(
            json!({"layer": layer, "r_used": reply["r_used"], "r_steps": reply["r_steps"],
            "r_min_lifted": reply["r_min_lifted"], "r_min_codes": reply["r_min_codes"]}),
        );
    }
    Ok(())
}

fn stop(mut child: Child) {
    let _ = child.kill();
    let _ = child.wait();
}

/// The reply lines of a child's output, read on their own thread.
type Lines = mpsc::Receiver<std::io::Result<String>>;

/// A child started with a cleared environment (PATH, HOME, LANG only), its input and its reply lines.
fn start(runner: &Runner) -> Result<(Child, ChildStdin, Lines), String> {
    let mut child = Command::new(&runner.program)
        .args(&runner.args)
        .env_clear()
        .envs(
            ["PATH", "HOME", "LANG"]
                .iter()
                .filter_map(|k| Some((*k, std::env::var(k).ok()?))),
        )
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .spawn()
        .map_err(|e| format!("{} did not start: {e}", runner.program))?;
    let (Some(stdin), Some(stdout)) = (child.stdin.take(), child.stdout.take()) else {
        stop(child);
        return Err(format!("{} gave no pipes", runner.program));
    };
    let (tx, rx) = mpsc::channel();
    std::thread::spawn(move || {
        for line in BufReader::new(stdout).lines() {
            if tx.send(line).is_err() {
                break;
            }
        }
    });
    Ok((child, stdin, rx))
}

/// One request line to a fill child started by `runner` and its one reply line back within `deadline`, the child stopped
/// after: (the line, milliseconds from start to reply). The child's environment is tighter than a leaf's: PATH and LANG
/// only (no HOME), and it runs in its own folder.
pub fn ask_once(
    runner: &Runner,
    request: &str,
    deadline: Duration,
) -> Result<(String, u128), String> {
    let started = Instant::now();
    let dir = runner
        .args
        .last()
        .map(Path::new)
        .and_then(Path::parent)
        .filter(|d| d.is_dir());
    let mut cmd = Command::new(&runner.program);
    cmd.args(&runner.args)
        .env_clear()
        .envs(
            ["PATH", "LANG"]
                .iter()
                .filter_map(|k| Some((*k, std::env::var(k).ok()?))),
        )
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::null());
    if let Some(dir) = dir {
        cmd.current_dir(dir);
    }
    let mut child = cmd
        .spawn()
        .map_err(|e| format!("{} did not start: {e}", runner.program))?;
    let (Some(mut stdin), Some(stdout)) = (child.stdin.take(), child.stdout.take()) else {
        stop(child);
        return Err(format!("{} gave no pipes", runner.program));
    };
    let (tx, rx) = mpsc::channel();
    std::thread::spawn(move || {
        let mut line = String::new();
        let got = BufReader::new(stdout).read_line(&mut line).map(|_| line);
        let _ = tx.send(got);
    });
    let sent = writeln!(stdin, "{request}").and_then(|_| stdin.flush());
    drop(stdin);
    let reply = match (sent, rx.recv_timeout(deadline)) {
        (Err(_), _) => Err("the node closed its input".to_string()),
        (_, Ok(Ok(line))) if !line.trim().is_empty() => Ok(line.trim_end().to_string()),
        (_, Ok(Ok(_))) => Err("the node exited with no reply".to_string()),
        (_, Ok(Err(e))) => Err(format!("reading the reply: {e}")),
        (_, Err(_)) => Err(format!("no reply in {deadline:?}")),
    };
    stop(child);
    reply.map(|line| (line, started.elapsed().as_millis()))
}

/// A refused panel: the records so far and every reason the refused layer gave.
pub type Refused = (Vec<Record>, Vec<String>);

/// One request line out and its reply line back within the deadline.
fn ask(
    stdin: &mut impl Write,
    rx: &mpsc::Receiver<std::io::Result<String>>,
    layer: &str,
    request: &Value,
    deadline: Duration,
) -> Result<Value, String> {
    ask_coded(stdin, rx, layer, request, deadline).map_err(|(_, why)| why)
}

/// `ask` with its miss coded by what happened, not by its words: crashed, timeout or bad_reply.
fn ask_coded(
    stdin: &mut impl Write,
    rx: &mpsc::Receiver<std::io::Result<String>>,
    layer: &str,
    request: &Value,
    deadline: Duration,
) -> Result<Value, (&'static str, String)> {
    writeln!(stdin, "{request}")
        .and_then(|_| stdin.flush())
        .map_err(|_| ("crashed", format!("{layer}: the leaf closed its input")))?;
    match rx.recv_timeout(deadline) {
        Ok(Ok(line)) => serde_json::from_str::<Value>(&line)
            .map_err(|e| ("bad_reply", format!("{layer}: reply is not JSON: {e}"))),
        Ok(Err(e)) => Err(("bad_reply", format!("{layer}: reading the reply: {e}"))),
        Err(mpsc::RecvTimeoutError::Timeout) => {
            Err(("timeout", format!("{layer}: no reply in {deadline:?}")))
        }
        Err(mpsc::RecvTimeoutError::Disconnected) => {
            Err(("crashed", format!("{layer}: the leaf exited")))
        }
    }
}

/// A reservation's entries with the reserving layer as their tag where the leaf gave none: boxes [x0, y0, x1, y1, tag],
/// lines {layer, pts, ...}. They only steer the layers' placing; the checks read what is drawn.
fn reserved(layer: &str, reply: &Value) -> (Vec<Value>, Vec<Value>) {
    let items = |k: &str| reply[k].as_array().cloned().unwrap_or_default();
    let boxes = items("boxes")
        .into_iter()
        .map(|mut b| {
            if let Some(a) = b.as_array_mut().filter(|a| a.len() == 4) {
                a.push(json!(layer));
            }
            b
        })
        .collect();
    let lines = items("lines")
        .into_iter()
        .map(|mut l| {
            if let Some(o) = l.as_object_mut() {
                o.entry("layer").or_insert(json!(layer));
            }
            l
        })
        .collect();
    (boxes, lines)
}

/// Draws a panel of `w`×`h` (`h` 0: the size the child says first) from its layers through one child started by `runner`: the reserving layers first, then every
/// layer bottom first. Err: the records so far and every reason the first refused call gave; nothing of a refused panel is
/// kept.
pub fn draw(
    runner: &Runner,
    w: f64,
    h: f64,
    frame: Value,
    layers: &[Layer<'_>],
) -> Result<(Panel, Vec<Record>), Refused> {
    drawn(runner, w, h, frame, layers, false, &[], &Value::Null)
        .map(|(panel, _, records)| (panel, records))
}

/// The same panel, then the page around it from the same child: Rust sends the page line the fragments it took (layer ->
/// bytes), and the page comes back only if it holds each of them byte for byte (`held`). The page is not yet baked or checked.
pub fn draw_page(
    runner: &Runner,
    w: f64,
    h: f64,
    frame: Value,
    layers: &[Layer<'_>],
) -> Result<(Panel, String, Vec<Record>), Refused> {
    draw_page_given(runner, w, h, frame, layers, &[], &Value::Null)
}

/// The same page with pieces another child drew and the first layer took (`given`: layer name and strip), each sent to the
/// page line as a layer of the panel's own, with its size (`sizes`), and held on the page byte for byte like them. `anchors`
/// says where given pieces go, by layer name ({"illus_band_1": {"after": 0}}); sent to the page line as `anchors` only when
/// it names one (Null or an empty object sends nothing, so a page with no such piece asks as before).
pub fn draw_page_given(
    runner: &Runner,
    w: f64,
    h: f64,
    frame: Value,
    layers: &[Layer<'_>],
    given: &[(&str, &Strip)],
    anchors: &Value,
) -> Result<(Panel, String, Vec<Record>), Refused> {
    drawn(runner, w, h, frame, layers, true, given, anchors)
        .map(|(panel, html, records)| (panel, html.unwrap_or_default(), records))
}

/// Every way the page does not hold the layers as Rust took them. Each layer's bytes sit on the page exactly once, its root
/// element gaining at most its own ` data-layer="<name>"` right after the tag name (the page tags a bare inset that way), and
/// not inside a comment, template, script, style or noscript; the longest layer is found first and its bytes are spent, so a
/// short layer cannot pass on a longer one's. The svg layers in one svg (or in none) keep the order Rust took them, bottom
/// first, as the html layers do; and no svg on the page draws anything of its own or moves or hides its layers: past them it
/// holds only `<g>`, `</g>` and `<g data-layer="<name>">` naming a layer in it (a transform or style on a group would draw the
/// same bytes elsewhere or not at all).
fn held(html: &str, layers: &[(String, String, bool)]) -> Vec<String> {
    let unseen = unseen(html);
    let mut page = html.to_string();
    let mut at = vec![None; layers.len()];
    let mut off = Vec::new();
    let mut longest: Vec<usize> = (0..layers.len())
        .filter(|&i| !layers[i].1.is_empty())
        .collect();
    longest.sort_by_key(|&i| std::cmp::Reverse(layers[i].1.len()));
    for i in longest {
        let (name, frag, _) = &layers[i];
        let tagged = frag.strip_prefix('<').and_then(|rest| {
            let n = rest
                .find(|c: char| !c.is_ascii_alphanumeric())
                .filter(|n| *n > 0)?;
            Some(format!(
                "<{} data-layer=\"{name}\"{}",
                &rest[..n],
                &rest[n..]
            ))
        });
        // spent bytes are NULs, which no layer holds
        let found: Vec<(usize, usize)> = std::iter::once(frag.as_str())
            .chain(tagged.as_deref())
            .filter(|f| !f.contains('\0'))
            .flat_map(|f| {
                page.match_indices(f)
                    .map(|(p, _)| (p, f.len()))
                    .collect::<Vec<_>>()
            })
            .collect();
        match found[..] {
            [] => off.push(format!("page: the layer {name} is not on the page byte for byte as it was drawn")),
            [(p, _)] if unseen.iter().any(|r| r.contains(&p)) => off.push(format!(
                "page: the layer {name} sits inside a comment, template, script, style or noscript, where nothing is drawn"
            )),
            [(p, n)] => {
                at[i] = Some(p);
                page.replace_range(p..p + n, &"\0".repeat(n));
            }
            _ => off.push(format!("page: the layer {name} is on the page {} times; it was drawn once", found.len())),
        }
    }
    let svgs = svgs(&page, &unseen);
    let inside = |p: usize| {
        svgs.iter()
            .filter(|s| s.1 <= p && p < s.2)
            .max_by_key(|s| s.1)
            .map(|s| s.0)
    };
    type Kept<'a> = BTreeMap<(bool, Option<usize>), Vec<(usize, &'a str)>>;
    let mut kept: Kept = BTreeMap::new();
    for ((name, _, is_html), p) in layers.iter().zip(&at) {
        if let Some(p) = *p {
            let svg = if *is_html { None } else { inside(p) };
            kept.entry((*is_html, svg))
                .or_default()
                .push((p, name.as_str()));
        }
    }
    for taken in kept.values() {
        if taken.windows(2).any(|w| w[0].0 > w[1].0) {
            let mut on_page = taken.clone();
            on_page.sort();
            let names =
                |l: &[(usize, &str)]| l.iter().map(|(_, n)| n.to_string()).collect::<Vec<_>>();
            off.push(format!(
                "page: the layers {:?} are on the page as {:?}; they keep the order they were drawn, bottom first",
                names(taken),
                names(&on_page)
            ));
        }
    }
    for &(start, body, end) in &svgs {
        let names: Vec<&str> = kept
            .get(&(false, Some(start)))
            .map_or(Vec::new(), |t| t.iter().map(|(_, n)| *n).collect());
        if let Some(own) = drawing(&page[body..end], &names) {
            let own: String = own.chars().take_while(|c| *c != '\0').take(60).collect();
            off.push(format!(
                "page: an svg draws {own:?} of its own; past its layers an svg holds only <g>, </g> and <g data-layer=\"<a layer in it>\">"
            ));
        }
    }
    off
}

/// Whether `s` opens the element `name` (lower case): `<name` and then white space, `>`, `/` or the end.
fn element(s: &str, name: &str) -> bool {
    s.strip_prefix('<')
        .and_then(|r| r.strip_prefix(name))
        .is_some_and(|r| {
            r.is_empty() || r.starts_with(|c: char| c == '>' || c == '/' || c.is_ascii_whitespace())
        })
}

/// The parts of the page nothing is drawn from, by byte range: comments, and the elements template (to its own close,
/// counting the templates inside it), script, style and noscript; one left open runs to the page end.
fn unseen(html: &str) -> Vec<Range<usize>> {
    let low = html.to_ascii_lowercase();
    let mut out = Vec::new();
    let mut i = 0;
    while let Some(p) = low[i..].find('<').map(|p| p + i) {
        let end = if low[p..].starts_with("<!--") {
            low[p + 4..]
                .find("-->")
                .map_or(low.len(), |e| p + 4 + e + 3)
        } else if let Some(name) = ["template", "script", "style", "noscript"]
            .into_iter()
            .find(|n| element(&low[p..], n))
        {
            let close = format!("/{name}");
            let (mut depth, mut j, mut end) = (0, p, low.len());
            while let Some(q) = low[j..].find('<').map(|q| q + j) {
                if q == p || (name == "template" && element(&low[q..], name)) {
                    depth += 1;
                } else if element(&low[q..], &close) {
                    depth -= 1;
                    if depth == 0 {
                        end = low[q..].find('>').map_or(low.len(), |e| q + e + 1);
                        break;
                    }
                }
                j = q + 1;
            }
            end
        } else {
            i = p + 1;
            continue;
        };
        out.push(p..end);
        i = end;
    }
    out
}

/// Every svg element on the page outside `unseen`: where its start tag begins, and its body, from past the start tag to its
/// end tag (or the page end).
fn svgs(page: &str, unseen: &[Range<usize>]) -> Vec<(usize, usize, usize)> {
    let low = page.to_ascii_lowercase();
    let (mut out, mut open) = (Vec::new(), Vec::new());
    let mut i = 0;
    while let Some(p) = low[i..].find('<').map(|p| p + i) {
        i = p + 1;
        if unseen.iter().any(|r| r.contains(&p)) {
            continue;
        }
        if element(&low[p..], "svg") {
            let Some(e) = low[p..].find('>').map(|e| p + e + 1) else {
                break;
            };
            if !low[p..e].ends_with("/>") {
                open.push((p, e));
            }
            i = e;
        } else if element(&low[p..], "/svg") {
            if let Some((o, b)) = open.pop() {
                out.push((o, b, p));
            }
        }
    }
    out.extend(open.into_iter().map(|(o, b)| (o, b, page.len())));
    out
}

/// The first thing an svg body draws past its spent layers (NULs), white space and the group tags `<g>`, `</g>` and
/// `<g data-layer="<name>">` for a name in `names`, as the page line tags a layer.
fn drawing<'a>(mut s: &'a str, names: &[&str]) -> Option<&'a str> {
    loop {
        s = s.trim_start_matches(|c: char| c == '\0' || c.is_ascii_whitespace());
        if s.is_empty() {
            return None;
        }
        let tag = if s.starts_with("</g>") {
            Some(4)
        } else if s.starts_with("<g>") {
            Some(3)
        } else {
            s.strip_prefix("<g data-layer=\"").and_then(|r| {
                let e = r.find('"')?;
                (names.contains(&&r[..e]) && r[e..].starts_with("\">"))
                    .then_some("<g data-layer=\"".len() + e + 2)
            })
        };
        match tag {
            Some(n) => s = &s[n..],
            None => return Some(s),
        }
    }
}

#[allow(clippy::too_many_arguments)]
fn drawn(
    runner: &Runner,
    w: f64,
    h: f64,
    frame: Value,
    layers: &[Layer<'_>],
    page: bool,
    given: &[(&str, &Strip)],
    anchors: &Value,
) -> Result<(Panel, Option<String>, Vec<Record>), Refused> {
    let mut records = Vec::new();
    let (child, mut stdin, rx) = match start(runner) {
        Ok(started) => started,
        Err(why) => return Err((records, vec![why])),
    };
    let mut panel = Panel {
        frame,
        ..Panel::default()
    };
    let (mut w, mut h) = (w, h);
    if let Some(l) = layers.first().filter(|_| h <= 0.0) {
        // The height is left to the child: before any layer it says the panel it lays out, no wider than the one given, and
        // every text is checked against that.
        let started = Instant::now();
        let request = json!({"phase": "size", "node": l.node, "panel": {"w": w, "h": h, "frame": panel.frame},
            "rows": l.rows, "knobs": l.knobs});
        let sized = ask(&mut stdin, &rx, "size", &request, LAYER_DEADLINE)
            .map_err(|e| vec![e])
            .and_then(|r| {
                let refused = strs(&r, "refused");
                if !refused.is_empty() {
                    return Err(refused);
                }
                match (r["w"].as_f64(), r["h"].as_f64()) {
                    (Some(cw), Some(ch)) if cw > 0.0 && ch > 0.0 && ch.is_finite() && cw <= w => {
                        Ok((cw, ch))
                    }
                    _ => Err(vec![format!(
                        "size: the panel {} {} is no size within the width {w}",
                        r["w"], r["h"]
                    )]),
                }
            });
        records.push(Record {
            node: l.node.to_string(),
            layer: "size".to_string(),
            ms: started.elapsed().as_millis(),
            outcome: if sized.is_ok() { "sized" } else { "refused" }.to_string(),
        });
        match sized {
            Ok(size) => (w, h) = size,
            Err(why) => {
                stop(child);
                return Err((records, why));
            }
        }
    }
    let (mut held_boxes, mut held_lines) = (Vec::new(), Vec::new());
    let calls = layers
        .iter()
        .filter(|l| l.reserve)
        .map(|l| (l, true))
        .chain(layers.iter().map(|l| (l, false)));
    let mut first = true;
    for (l, reserve) in calls {
        let started = Instant::now();
        let request = if reserve {
            json!({
                "phase": "reserve", "node": l.node, "layer": l.layer,
                "panel": {"w": w, "h": h, "frame": panel.frame}, "rows": l.rows, "knobs": l.knobs,
            })
        } else {
            let occ_boxes: Vec<Value> = panel
                .texts
                .iter()
                .map(|t| {
                    let b = bounds(t);
                    json!([b[0], b[1], b[2], b[3], t.layer])
                })
                .chain(held_boxes.iter().cloned())
                .collect();
            let occ_lines: Vec<Value> = panel
                .lines
                .iter()
                .map(|(layer, pts)| json!({"layer": layer, "pts": pts.iter().map(|&(x, y)| json!([x, y])).collect::<Vec<_>>()}))
                .chain(held_lines.iter().cloned())
                .collect();
            json!({
                "node": l.node, "layer": l.layer, "panel": {"w": w, "h": h, "frame": panel.frame},
                "rows": l.rows, "knobs": l.knobs, "occ": {"boxes": occ_boxes, "lines": occ_lines},
            })
        };
        let taken = ask(&mut stdin, &rx, l.layer, &request, LAYER_DEADLINE)
            .map_err(|e| vec![e])
            .and_then(|r| {
                if reserve {
                    let refused = strs(&r, "refused");
                    if !refused.is_empty() {
                        return Err(refused);
                    }
                    let (b, ls) = reserved(l.layer, &r);
                    held_boxes.extend(b);
                    held_lines.extend(ls);
                    Ok(())
                } else {
                    take(&mut panel, w, h, l.layer, std::mem::take(&mut first), &r)
                }
            });
        let record = |outcome: &str| Record {
            node: l.node.to_string(),
            layer: l.layer.to_string(),
            ms: started.elapsed().as_millis(),
            outcome: outcome.to_string(),
        };
        match taken {
            Ok(()) => records.push(record(if reserve { "reserved" } else { "drawn" })),
            Err(why) => {
                records.push(record("refused"));
                stop(child);
                return Err((records, why));
            }
        }
    }
    let mut html = None;
    if page {
        let started = Instant::now();
        // a strip is svg: held in the svg the page puts it in, as a layer of that svg
        panel.layers.extend(
            given
                .iter()
                .map(|(name, s)| (name.to_string(), s.svg.clone(), false)),
        );
        let sent: serde_json::Map<String, Value> = panel
            .layers
            .iter()
            .map(|(n, f, _)| (n.clone(), json!(f)))
            .collect();
        // claim_words: the words check_claims reads a title's claim by, so the leaf keeps a title only where the check holds it
        let mut request = json!({"phase": "page", "layers": sent, "claim_words": crate::next_ledger::claim_words()});
        if !given.is_empty() {
            request["sizes"] = given
                .iter()
                .map(|(name, s)| (name.to_string(), json!([s.w, s.h])))
                .collect();
            // a piece that leaves members out says so on the page, in words with no number (the count is the child's, not a fact)
            let left_out: serde_json::Map<String, Value> = given
                .iter()
                .filter(|(_, s)| s.omitted > 0)
                .map(|(name, _)| (name.to_string(), json!(true)))
                .collect();
            if !left_out.is_empty() {
                request["left_out"] = Value::Object(left_out);
            }
            if let Some(drawn) = drawn_as(given) {
                request["drawn_as"] = drawn;
            }
        }
        if anchors.as_object().is_some_and(|a| !a.is_empty()) {
            request["anchors"] = anchors.clone();
        }
        let taken = ask(&mut stdin, &rx, "page", &request, LAYER_DEADLINE)
            .map_err(|e| vec![e])
            .and_then(|r| {
                let refused = strs(&r, "refused");
                if !refused.is_empty() {
                    return Err(refused);
                }
                let page = r["html"]
                    .as_str()
                    .ok_or_else(|| vec!["page: no html".to_string()])?;
                let off = held(page, &panel.layers);
                if off.is_empty() {
                    Ok(page.to_string())
                } else {
                    Err(off)
                }
            });
        let record = |outcome: &str| Record {
            node: layers.first().map_or("", |l| l.node).to_string(),
            layer: "page".to_string(),
            ms: started.elapsed().as_millis(),
            outcome: outcome.to_string(),
        };
        match taken {
            Ok(p) => {
                records.push(record("drawn"));
                html = Some(p);
            }
            Err(why) => {
                records.push(record("refused"));
                stop(child);
                return Err((records, why));
            }
        }
    }
    drop(stdin);
    stop(child);
    Ok((panel, html, records))
}

/// What a reader reads on a page, in order: every text run (character references read; script and style bodies and
/// comments are not text and do not split a run; a run of only white space is none) and every attribute a reader is read,
/// and, apart, each `data-src` element with all the text inside it.
#[derive(Debug, PartialEq)]
struct Read {
    texts: Vec<String>,
    marks: Vec<(String, String)>,
}

fn read(html: &str) -> Result<Read, String> {
    let mut out = Read {
        texts: Vec::new(),
        marks: Vec::new(),
    };
    let mut run = String::new();
    let flush = |run: &mut String, texts: &mut Vec<String>| {
        if !run.trim().is_empty() {
            texts.push(std::mem::take(run));
        }
        run.clear();
    };
    // Open elements: name and, for a data-src one, its src, where its mark sits in `marks` and the text so far.
    let mut open: Vec<(String, Option<(String, String)>)> = Vec::new();
    let shut = |o: (String, Option<(String, String)>), marks: &mut Vec<(String, String)>| {
        if let Some(m) = o.1 {
            marks.push(m);
        }
    };
    let mut rest = html;
    while !rest.is_empty() {
        if let Some(comment) = rest.strip_prefix("<!--") {
            rest = &comment[comment_len(comment)?..];
            continue;
        }
        if rest.starts_with('<') {
            let end = tag_end(rest).ok_or("a tag is not closed")?;
            let tag = &rest[1..end];
            rest = &rest[end + 1..];
            if tag.starts_with('!') {
                continue;
            }
            let (name, attrs) = tag_parts(tag.trim_start_matches('/'));
            if name == "style" || name == "script" {
                if !tag.starts_with('/') {
                    let at = rest
                        .to_ascii_lowercase()
                        .find(&format!("</{name}"))
                        .ok_or(format!("a {name} is not closed"))?;
                    rest = &rest[at..];
                    rest = tag_end(rest).map_or("", |e| &rest[e + 1..]);
                }
                continue;
            }
            flush(&mut run, &mut out.texts);
            if tag.starts_with('/') {
                if open.iter().any(|o| o.0 == name) {
                    while let Some(o) = open.pop() {
                        let done = o.0 == name;
                        shut(o, &mut out.marks);
                        if done {
                            break;
                        }
                    }
                }
                continue;
            }
            for (key, value) in &attrs {
                if READ_ATTRS.contains(&key.as_str()) {
                    out.texts.push(format!("{key}={value}"));
                }
            }
            if tag.trim_end().ends_with('/') || VOID.contains(&name.as_str()) {
                continue;
            }
            let src = attrs
                .iter()
                .find(|(k, _)| k == "data-src")
                .map(|(_, v)| (v.clone(), String::new()));
            open.push((name, src));
            continue;
        }
        let next = rest.find('<').unwrap_or(rest.len());
        let text = unescape(&rest[..next]);
        rest = &rest[next..];
        for o in open.iter_mut() {
            if let Some((_, t)) = o.1.as_mut() {
                t.push_str(&text);
            }
        }
        run.push_str(&text);
    }
    flush(&mut run, &mut out.texts);
    while let Some(o) = open.pop() {
        shut(o, &mut out.marks);
    }
    out.marks.sort();
    Ok(out)
}

/// A page laid out once in the browser by the second layer's bake (runtime/leaves_py/bake.py): its layout scripts have run
/// and are gone, only `ready` (the renderer's script) is kept. The baked page is taken only when a reader reads the same as
/// before, every text and every `data-src` with its text, compared here; baking may move and draw, never write.
pub struct Baked {
    pub html: String,
    pub ms: u128,
    /// What the bake's type check (runtime/leaves_py/type-contrast.js) measured on the laid-out page: {min_font_px,
    /// min_contrast_body, min_contrast_large, texts, below}, held to its floors by the page checks (next_run page_checks).
    /// None when the reply holds no such object, which those checks fail.
    pub type_measured: Option<Value>,
    /// What the bake's layout measure (bake.py LAYOUT_JS) found on the laid-out page: its story root's layout, its opening,
    /// its sections down the page; held to what the page's leaf declared by the page checks (next_run layout_check).
    pub layout_measured: Option<Value>,
}

/// The opening the bake's layout measure (bake.py LAYOUT_JS) reads when the page strip stands in for the opening picture;
/// the flow gives it as the opening it handed the page (next_run layout_check), a word of this group's vocabulary.
pub const OPENING_STRIP: &str = "strip";

pub fn bake(runner: &Runner, html: &str, ready: &str, width: u32) -> Result<Baked, String> {
    let started = Instant::now();
    let before = read(html).map_err(|e| format!("bake: the page as assembled: {e}"))?;
    let (child, mut stdin, rx) = start(runner)?;
    let reply = ask(
        &mut stdin,
        &rx,
        "bake",
        &json!({"html": html, "ready": ready, "width": width}),
        BAKE_DEADLINE,
    );
    drop(stdin);
    stop(child);
    let reply = reply?;
    if let Some(why) = reply["error"].as_str() {
        return Err(format!("bake: {why}"));
    }
    let baked = reply["html"]
        .as_str()
        .ok_or("bake: the reply has no html")?
        .to_string();
    let after = read(&baked).map_err(|e| format!("bake: the laid-out page: {e}"))?;
    if let Some(i) = (0..before.texts.len().max(after.texts.len()))
        .find(|&i| before.texts.get(i) != after.texts.get(i))
    {
        return Err(format!(
            "bake: text {i} was {:?}, the laid-out page reads {:?}",
            before.texts.get(i),
            after.texts.get(i)
        ));
    }
    if before.marks != after.marks {
        let gone: Vec<_> = before
            .marks
            .iter()
            .filter(|m| !after.marks.contains(m))
            .take(3)
            .collect();
        let came: Vec<_> = after
            .marks
            .iter()
            .filter(|m| !before.marks.contains(m))
            .take(3)
            .collect();
        return Err(format!(
            "bake: the data-src marks differ: before only {gone:?}, after only {came:?}"
        ));
    }
    Ok(Baked {
        html: baked,
        ms: started.elapsed().as_millis(),
        type_measured: Some(reply["type"].clone()).filter(Value::is_object),
        layout_measured: Some(reply["layout"].clone()).filter(Value::is_object),
    })
}

/// How long the illustration strip's child may take to draw its strip.
pub const STRIP_DEADLINE: Duration = Duration::from_secs(5);

/// A page's illustration strip as the strip child drew it (runtime/leaves_js/illus_strip.cjs) and the first layer took it:
/// its paths and groups (no outer svg), its size, and what the child left out as too small to draw.
#[derive(Clone, Debug, PartialEq)]
pub struct Strip {
    pub svg: String,
    pub w: f64,
    pub h: f64,
    pub dropped: Vec<String>,
    pub ms: u128,
    /// The members of the finding the picture does not draw (a ranking shows its head and tail): the child's own count,
    /// 0 for a strip and for a picture that draws them all. The page's caption says only that the middle is left out, with
    /// no number (a number would be a page number, owed a fact).
    pub omitted: u64,
    /// The scene the opening picture's child says it drew (its reply's `scene`, e.g. "people.proportion"); empty for a strip
    /// and for a reply that names none. The page is told it (drawn_as) and decides from it what it prints.
    pub scene: String,
    /// What the opening picture's child says the picture counts (its reply's `counted`, runtime/illus_hero/run_hero.py
    /// counted_of: the scene's columns with their facts, a tally's members, rule and lit count, a proportion's K of N), kept
    /// so layer 1 counts it again (next_facts::scene_recheck); {} for a picture that counts nothing, null for a strip and for
    /// a reply that says nothing (a drawn opening picture that says nothing is refused there).
    pub counted: Value,
    /// The subject the opening picture was asked to draw (Request::IllusHero's `subject`, set by next_visual illus_hero from
    /// the request it sent; null for a strip, a picture asked with no subject, and a reply as the child gives it): what
    /// next_facts::scene_recheck holds the counts against, so the gate never picks a section of its own.
    pub asked: Value,
}

/// What each given piece was drawn as, by its layer name (the child's scene name, passed on as it is: the page decides what it
/// prints from it); none when no piece names a scene.
fn drawn_as(given: &[(&str, &Strip)]) -> Option<Value> {
    let drawn: serde_json::Map<String, Value> = given
        .iter()
        .filter(|(_, s)| !s.scene.is_empty())
        .map(|(name, s)| (name.to_string(), json!(s.scene)))
        .collect();
    (!drawn.is_empty()).then_some(Value::Object(drawn))
}

/// The strip one request draws, through one child started by `runner`: taken only when it is as wide as asked and
/// `strip_faults` finds nothing on it (`colours`, the page's colour names it may stroke with). Err is every reason.
pub fn strip(runner: &Runner, request: &Value, colours: &[&str]) -> Result<Strip, String> {
    let started = Instant::now();
    let (child, mut stdin, rx) = start(runner)?;
    let reply = ask(&mut stdin, &rx, "strip", request, STRIP_DEADLINE);
    drop(stdin);
    stop(child);
    let reply = reply?;
    let refused = strs(&reply, "refused");
    if !refused.is_empty() {
        return Err(refused.join("\n"));
    }
    let (Some(svg), Some(w), Some(h)) = (
        reply["svg"].as_str(),
        reply["w"].as_f64(),
        reply["h"].as_f64(),
    ) else {
        return Err("strip: the reply has no svg, w or h".into());
    };
    let mut off = strip_faults(svg, colours);
    if Some(w) != request["width"].as_f64() || !(h > 0.0 && h.is_finite()) {
        off.push(format!(
            "strip: drawn {w}x{h}, asked {} wide",
            request["width"]
        ));
    }
    if !off.is_empty() {
        return Err(off.join("\n"));
    }
    Ok(Strip {
        svg: svg.to_string(),
        w,
        h,
        dropped: strs(&reply, "dropped"),
        ms: started.elapsed().as_millis(),
        omitted: 0,
        scene: String::new(),
        counted: Value::Null,
        asked: Value::Null,
    })
}

/// The page theme colours a strip may fill a shape with, as `fill="var(--name)"` (runtime/leaves_py/tokens.css defines them,
/// so the page colours the shape and the strip holds no colour of its own): --bg the paper (a figure's light detail, a pale
/// shirt), --bar the light grey (skin, pale clothes), --t-sec the grey of the second pen (mid tones, the near arm), --t-title
/// the ink (silhouettes, hair, dark clothes). Not the accent: it marks the page's focus alone and a strip lights nobody.
pub const STRIP_FILLS: &[&str] = &["--bg", "--bar", "--t-sec", "--t-title"];

/// Every way a strip is more than line art and flat shapes in the page's colours: it holds only `<g>` groups (a transform at
/// most) and `<path/>`s (a path, a stroke of one of `colours`, its width, a fill that is none or `var(--name)` of
/// STRIP_FILLS, round caps and joins, a transform; the stroke and the fill always named), balanced, with nothing between
/// the tags but white space: no text, no other element, no link, script, style, opacity, filter or colour of its own.
pub fn strip_faults(svg: &str, colours: &[&str]) -> Vec<String> {
    let transform = |v: &str| {
        let num = |s: &str| s.parse::<f64>().is_ok_and(f64::is_finite);
        let Some(rest) = v.strip_prefix("translate(") else {
            return false;
        };
        let Some((xy, rest)) = rest.split_once(')') else {
            return false;
        };
        let at = xy.split(',').collect::<Vec<_>>();
        let scale = rest.is_empty()
            || rest
                .strip_prefix(" scale(")
                .and_then(|r| r.strip_suffix(')'))
                .is_some_and(num);
        at.len() == 2 && at.iter().all(|s| num(s)) && scale
    };
    let mut off = Vec::new();
    let (mut depth, mut rest) = (0usize, svg);
    while !rest.is_empty() {
        let lt = rest.find('<').unwrap_or(rest.len());
        if !rest[..lt].trim().is_empty() {
            off.push(format!(
                "strip: text {:?} between the tags",
                &rest[..lt.min(40)]
            ));
            break;
        }
        rest = &rest[lt..];
        if rest.is_empty() {
            break;
        }
        let Some(gt) = rest.find('>') else {
            off.push("strip: a tag is not closed".into());
            break;
        };
        let tag = &rest[1..gt];
        rest = &rest[gt + 1..];
        if tag == "/g" {
            if depth == 0 {
                off.push("strip: a </g> closes no group".into());
                break;
            }
            depth -= 1;
            continue;
        }
        let (name, attrs, closed) = match tag.strip_suffix('/') {
            Some(t) => (t.split(' ').next().unwrap_or(""), t, true),
            None => (tag.split(' ').next().unwrap_or(""), tag, false),
        };
        let allowed: &[&str] = match (name, closed) {
            ("g", false) => &["transform"],
            ("path", true) => &[
                "d",
                "stroke",
                "stroke-width",
                "fill",
                "stroke-linecap",
                "stroke-linejoin",
                "transform",
            ],
            _ => {
                off.push(format!(
                    "strip: <{name}> is no element a strip draws; e.g. <path .../>"
                ));
                break;
            }
        };
        let mut a = attrs[name.len()..].trim_end_matches('/').trim();
        while !a.is_empty() {
            let Some((key, after)) = a.split_once("=\"") else {
                off.push(format!(
                    "strip: <{name}> has an attribute that is not key=\"value\": {:?}",
                    &a[..a.len().min(40)]
                ));
                break;
            };
            let Some((value, after)) = after.split_once('"') else {
                off.push(format!("strip: <{name}> {key} is not closed"));
                break;
            };
            let ok = allowed.contains(&key)
                && match key {
                    "d" => value
                        .chars()
                        .all(|c| c.is_ascii_digit() || " ,.-eEMCLQTZmclqtz".contains(c)),
                    "stroke" => colours.contains(&value),
                    "stroke-width" => value.parse::<f64>().is_ok_and(|w| w > 0.0 && w.is_finite()),
                    "fill" => {
                        value == "none"
                            || value
                                .strip_prefix("var(")
                                .and_then(|v| v.strip_suffix(')'))
                                .is_some_and(|t| STRIP_FILLS.contains(&t))
                    }
                    "stroke-linecap" | "stroke-linejoin" => value == "round",
                    "transform" => transform(value),
                    _ => false,
                };
            if !ok {
                off.push(format!(
                    "strip: <{name} {key}={value:?}> is not drawn by a strip; strokes only in {}, fills none or var() of {}",
                    colours.join(" or "),
                    STRIP_FILLS.join(" ")
                ));
            }
            a = after.trim_start();
        }
        if name == "path" && !attrs.contains(" stroke=\"") {
            off.push("strip: a path names no stroke colour".into());
        }
        if name == "path" && !attrs.contains(" fill=\"") {
            off.push(
                "strip: a path names no fill (unnamed, it paints black); e.g. fill=\"none\"".into(),
            );
        }
        if name == "g" {
            depth += 1;
        }
    }
    if depth > 0 && off.is_empty() {
        off.push(format!("strip: {depth} group(s) not closed"));
    }
    off
}

/// How long the opening illustration's child may take: Blender draws the scene, the painting follows.
pub const HERO_DEADLINE: Duration = Duration::from_secs(60);

/// The most bytes a hero picture may be (it holds its paper and paint rasters inline).
pub const HERO_MAX_BYTES: usize = 4 * 1024 * 1024;

/// Why no hero came back: the child could not make it here (Blender or a package missing, too slow, a broken child), which
/// the caller answers with the strip; or it refused the request or gave a picture the page may not hold, which is a fault of
/// the request's own data and stops. Crashed is no reply read at all, coded by Rust (not_started, crashed, timeout,
/// bad_reply); Unavailable carries the child's own code (empty when it gave none).
#[derive(Clone, Debug, PartialEq)]
pub enum HeroMiss {
    Crashed { code: String, why: String },
    Unavailable { code: String, why: String },
    Refused(String),
}

/// Where a further picture of the opening's reply goes on the page: `Opening` is the first picture's own place (over the
/// header), which no further picture may take; `After(n)` follows the page's section n (0, the first section after the
/// opening). Whether section n is there is the page's to check: the reply does not know the page's sections.
#[derive(Clone, Debug, PartialEq)]
pub enum Anchor {
    Opening,
    After(usize),
}

/// A further picture the opening's child drew in the same reply (its `bands`), taken as the first picture is (`hero_faults`,
/// as wide as asked), and where it goes.
#[derive(Clone, Debug, PartialEq)]
pub struct Band {
    pub strip: Strip,
    pub anchor: Anchor,
}

/// The most further pictures one opening reply may give.
pub const HERO_MAX_BANDS: usize = 3;

/// The reply of one hero child started by `runner` for `request`: Unavailable when the child cannot start, gives no reply in
/// time or says it is unavailable here; Refused when it refuses.
fn hero_reply(runner: &Runner, request: &Value) -> Result<Value, HeroMiss> {
    let (child, mut stdin, rx) = start(runner).map_err(|why| HeroMiss::Crashed {
        code: "not_started".to_string(),
        why,
    })?;
    let reply = ask_coded(&mut stdin, &rx, "hero", request, HERO_DEADLINE);
    drop(stdin);
    stop(child);
    let reply = reply.map_err(|(code, why)| HeroMiss::Crashed {
        code: code.to_string(),
        why,
    })?;
    if let Some(why) = reply["unavailable"].as_str() {
        return Err(HeroMiss::Unavailable {
            code: reply["code"].as_str().unwrap_or_default().to_string(),
            why: why.to_string(),
        });
    }
    let refused = strs(&reply, "refused");
    if !refused.is_empty() {
        return Err(HeroMiss::Refused(refused.join("\n")));
    }
    Ok(reply)
}

/// One picture of a hero reply (the reply itself for the first, an element of its `bands` for a further one): taken only
/// as wide as `asked` (the request's width) and when `hero_faults` finds nothing on it. Err is every reason.
fn hero_drawn(piece: &Value, asked: &Value, started: Instant) -> Result<Strip, Vec<String>> {
    let (Some(svg), Some(w), Some(h)) = (
        piece["svg"].as_str(),
        piece["w"].as_f64(),
        piece["h"].as_f64(),
    ) else {
        return Err(vec!["hero: the reply has no svg, w or h".to_string()]);
    };
    let mut off = hero_faults(svg);
    if Some(w) != asked.as_f64() || !(h > 0.0 && h.is_finite()) {
        off.push(format!("hero: drawn {w}x{h}, asked {asked} wide"));
    }
    if !off.is_empty() {
        return Err(off);
    }
    Ok(Strip {
        svg: svg.to_string(),
        w,
        h,
        dropped: strs(piece, "dropped"),
        ms: started.elapsed().as_millis(),
        omitted: piece["omitted"].as_u64().unwrap_or(0),
        scene: piece["scene"].as_str().unwrap_or_default().to_string(),
        counted: piece["counted"].clone(),
        asked: Value::Null,
    })
}

/// The opening picture one request draws, through one child started by `runner` (runtime/illus_hero/run_hero.py): taken only
/// as wide as asked and when `hero_faults` finds nothing on it. The picture's markup comes back as the strip's does (no outer
/// svg, its size, what was left out). The reply's further pictures (`bands`) are not read here (hero_all reads them).
#[allow(dead_code)] // the single-picture reader, kept beside hero_all for the callers that take the first picture only
pub fn hero(runner: &Runner, request: &Value) -> Result<Strip, HeroMiss> {
    let started = Instant::now();
    let reply = hero_reply(runner, request)?;
    hero_drawn(&reply, &request["width"], started).map_err(|off| HeroMiss::Refused(off.join("\n")))
}

/// The opening picture and the further pictures the same reply gives (`bands`, each {svg, w, h, anchor} and optionally
/// dropped, omitted, scene; anchor {"after": n}, n a section index from 0): at most HERO_MAX_BANDS, each taken as the first
/// picture is, none anchored "opening" (that place is the first picture's). Any picture refused refuses the reply, naming
/// the band (1-based). A reply with no `bands` is the opening picture alone, as `hero` takes it; other fields are ignored.
pub fn hero_all(runner: &Runner, request: &Value) -> Result<(Strip, Vec<Band>), HeroMiss> {
    let started = Instant::now();
    let reply = hero_reply(runner, request)?;
    let opening = hero_drawn(&reply, &request["width"], started)
        .map_err(|off| HeroMiss::Refused(off.join("\n")))?;
    let listed: &[Value] = match &reply["bands"] {
        Value::Null => &[],
        Value::Array(bands) => bands.as_slice(),
        other => return Err(HeroMiss::Refused(format!("hero: bands {other} is no list"))),
    };
    if listed.len() > HERO_MAX_BANDS {
        return Err(HeroMiss::Refused(format!(
            "hero: {} bands, over the {HERO_MAX_BANDS} a reply may give",
            listed.len()
        )));
    }
    let (mut bands, mut off) = (Vec::new(), Vec::new());
    for (i, piece) in listed.iter().enumerate() {
        let at = i + 1;
        let anchor = match &piece["anchor"] {
            Value::String(s) if s == "opening" => Some(Anchor::Opening),
            a => a["after"].as_u64().map(|n| Anchor::After(n as usize)),
        };
        match (anchor, hero_drawn(piece, &request["width"], started)) {
            (Some(Anchor::After(n)), Ok(strip)) => bands.push(Band {
                strip,
                anchor: Anchor::After(n),
            }),
            (anchor, drawn) => {
                match anchor {
                    Some(Anchor::Opening) => off.push(format!(
                        "hero band {at}: the anchor \"opening\" is the first picture's; a band goes {{\"after\": <section index>}}"
                    )),
                    None => off.push(format!(
                        "hero band {at}: anchor {} is not {{\"after\": <section index>}}",
                        piece["anchor"]
                    )),
                    Some(Anchor::After(_)) => {}
                }
                off.extend(
                    drawn
                        .err()
                        .into_iter()
                        .flatten()
                        .map(|m| format!("hero band {at}: {m}")),
                );
            }
        }
    }
    if !off.is_empty() {
        return Err(HeroMiss::Refused(off.join("\n")));
    }
    Ok((opening, bands))
}

/// The keys under knobs.spec a story findings child's composed page may give (its facts, its sections, its leaf data in the
/// hero, and the page's headline words: the lead finding's conclusion as the title and its text as the dek, each a wording
/// whose numbers are placeholders of its facts; and its declared layout, intent, which the flow measures back from the published
/// page); any other key of its reply is layer 1's and refused (next_run story_page).
pub const STORY_TAKEN: [&str; 7] = ["facts", "sections", "hero", "title", "dek", "end", "intent"];
/// The page's own words among STORY_TAKEN (the headline, the dek and the closing line of the story's arc): written over the
/// fill's draft (the text step's, the picked recipe's), never merged.
pub const STORY_WORDS: [&str; 3] = ["title", "dek", "end"];

/// The key of a story findings request that holds the reviewed Chinese name of each of its members ({code: name}, layer 1's
/// leaf labels): the codes the child may name (findings.py Req.labels).
pub const STORY_LABELS: &str = "labels";

/// How long the story findings child may take for one request (it works over the request's rows only).
pub const STORY_DEADLINE: Duration = Duration::from_secs(30);

/// One request to the story findings child (runtime/leaves_py/findings.py) through one child started by `runner`: its reply
/// (the candidates, or the composed page). Err when the child cannot start, gives no reply in time or refuses.
pub fn story(runner: &Runner, request: &Value) -> Result<Value, String> {
    let (child, mut stdin, rx) = start(runner)?;
    let reply = ask(&mut stdin, &rx, "findings", request, STORY_DEADLINE);
    drop(stdin);
    stop(child);
    let reply = reply?;
    let refused = strs(&reply, "refused");
    if !refused.is_empty() {
        return Err(refused.join("\n"));
    }
    Ok(reply)
}

/// Every way an opening picture is more than shapes and paint: it holds only the elements `g`, `path`, `image`, `defs`,
/// `linearGradient`, `stop` and `mask`, each with the attributes of its kind and values of its kind (colours as hex, `none` or
/// a `url(#id)` of an id the picture defines; numbers; a path's d of path characters; an image's href a png or jpeg data
/// URL), balanced, with nothing between the tags but white space: no text, no other element, no link, script, style, event
/// attribute or outside reference. A picture prints no number and no word.
pub fn hero_faults(svg: &str) -> Vec<String> {
    let num = |s: &str| s.parse::<f64>().is_ok_and(f64::is_finite);
    let hex = |s: &str| {
        s.len() == 7 && s.starts_with('#') && s[1..].chars().all(|c| c.is_ascii_hexdigit())
    };
    let id = |s: &str| {
        !s.is_empty()
            && s.chars()
                .all(|c| c.is_ascii_alphanumeric() || c == '_' || c == '-')
    };
    let transform = |v: &str| {
        // translate(x,y) and scale(k), in that order, either one
        let mut rest = v;
        let mut ok = false;
        if let Some(r) = rest.strip_prefix("translate(") {
            let Some((xy, r)) = r.split_once(')') else {
                return false;
            };
            let at: Vec<&str> = xy.split(',').collect();
            if at.len() != 2 || !at.iter().all(|s| num(s)) {
                return false;
            }
            rest = r.trim_start();
            ok = true;
        }
        if let Some(r) = rest.strip_prefix("scale(") {
            let Some((k, r)) = r.split_once(')') else {
                return false;
            };
            return num(k) && r.is_empty();
        }
        ok && rest.is_empty()
    };
    let mut off = Vec::new();
    if svg.len() > HERO_MAX_BYTES {
        off.push(format!(
            "hero: {} bytes, over the {HERO_MAX_BYTES} a hero may be",
            svg.len()
        ));
    }
    let (mut stack, mut rest) = (Vec::<String>::new(), svg);
    let (mut defined, mut used) = (Vec::<String>::new(), Vec::<String>::new());
    while !rest.is_empty() && off.is_empty() {
        let lt = rest.find('<').unwrap_or(rest.len());
        if !rest[..lt].trim().is_empty() {
            off.push(format!(
                "hero: text {:?} between the tags",
                &rest[..lt.min(40)]
            ));
            break;
        }
        rest = &rest[lt..];
        if rest.is_empty() {
            break;
        }
        let Some(gt) = rest.find('>') else {
            off.push("hero: a tag is not closed".into());
            break;
        };
        let tag = &rest[1..gt];
        rest = &rest[gt + 1..];
        if let Some(name) = tag.strip_prefix('/') {
            if stack.pop().as_deref() != Some(name) {
                off.push(format!("hero: a </{name}> closes nothing open"));
                break;
            }
            continue;
        }
        let (body, closed) = match tag.strip_suffix('/') {
            Some(t) => (t, true),
            None => (tag, false),
        };
        let name = body.split(' ').next().unwrap_or("");
        let allowed: &[&str] = match (name, closed) {
            ("g", false) => &[
                "fill",
                "stroke",
                "stroke-width",
                "stroke-linejoin",
                "opacity",
                "transform",
                "mask",
            ],
            ("path", true) => &[
                "d",
                "fill",
                "stroke",
                "stroke-width",
                "stroke-linejoin",
                "opacity",
                "transform",
                "mask",
            ],
            ("image", true) => &["href", "width", "height", "preserveAspectRatio"],
            ("defs", false) => &[],
            ("linearGradient", false) => &["id", "x1", "y1", "x2", "y2"],
            ("stop", true) => &["offset", "stop-color", "stop-opacity"],
            ("mask", false) => &["id", "maskUnits", "x", "y", "width", "height"],
            _ => {
                off.push(format!(
                    "hero: <{name}{}> is no element a hero draws; e.g. <path .../>",
                    if closed { "/" } else { "" }
                ));
                break;
            }
        };
        let mut a = body[name.len()..].trim();
        while !a.is_empty() {
            let Some((key, after)) = a.split_once("=\"") else {
                off.push(format!(
                    "hero: <{name}> has an attribute that is not key=\"value\": {:?}",
                    &a[..a.len().min(40)]
                ));
                break;
            };
            let Some((value, after)) = after.split_once('"') else {
                off.push(format!("hero: <{name}> {key} is not closed"));
                break;
            };
            let paint = |v: &str, used: &mut Vec<String>| {
                if v == "none" || hex(v) {
                    return true;
                }
                match v.strip_prefix("url(#").and_then(|r| r.strip_suffix(')')) {
                    Some(i) if id(i) => {
                        used.push(i.to_string());
                        true
                    }
                    _ => false,
                }
            };
            let ok = allowed.contains(&key)
                && match key {
                    "d" => value
                        .chars()
                        .all(|c| c.is_ascii_digit() || " ,.-eEMCLQTZHVmclqtzhv".contains(c)),
                    "fill" | "stroke" | "stop-color" => paint(value, &mut used),
                    "mask" => value.starts_with("url(#") && paint(value, &mut used),
                    "stroke-width" | "x1" | "y1" | "x2" | "y2" | "x" | "y" | "width" | "height"
                    | "offset" | "opacity" | "stop-opacity" => num(value),
                    "stroke-linejoin" => value == "round",
                    "transform" => transform(value),
                    "id" => {
                        defined.push(value.to_string());
                        id(value)
                    }
                    "maskUnits" => value == "userSpaceOnUse",
                    "preserveAspectRatio" => value == "none",
                    "href" => value
                        .strip_prefix("data:image/png;base64,")
                        .or_else(|| value.strip_prefix("data:image/jpeg;base64,"))
                        .is_some_and(|b| {
                            !b.is_empty()
                                && b.chars()
                                    .all(|c| c.is_ascii_alphanumeric() || "+/=".contains(c))
                        }),
                    _ => false,
                };
            if !ok {
                let shown: String = value.chars().take(40).collect();
                off.push(format!(
                    "hero: <{name} {key}={shown:?}> is not drawn by a hero"
                ));
                break;
            }
            a = after.trim_start();
        }
        if !closed {
            stack.push(name.to_string());
        }
    }
    if off.is_empty() && !stack.is_empty() {
        off.push(format!("hero: {} element(s) not closed", stack.len()));
    }
    if off.is_empty() {
        if let Some(i) = used.iter().find(|i| !defined.contains(i)) {
            off.push(format!(
                "hero: url(#{i}) names an id the picture does not define"
            ));
        }
    }
    off
}

/// Every `{key}` placeholder left anywhere on a page, its scripts and styles included (a script may build one at run time,
/// which only the baked page shows). A `${...}` refuses too: after the bake the page's one script is READY_JS, which has
/// none, so nothing here is skipped (run.py's pre-bake scan still passes a layout script's `${...}`).
fn placeholders(html: &str) -> Vec<String> {
    let chars: Vec<char> = html.chars().collect();
    let mut out: Vec<String> = Vec::new();
    for i in (0..chars.len()).filter(|&i| chars[i] == '{') {
        let Some(&first) = chars.get(i + 1) else {
            continue;
        };
        if !(first.is_alphabetic() || first == '_') {
            continue;
        }
        let end = (i + 1..chars.len())
            .find(|&j| !(chars[j].is_alphanumeric() || matches!(chars[j], '_' | '.')));
        if let Some(end) = end.filter(|&e| chars[e] == '}') {
            let k: String = chars[i..=end].iter().collect();
            if !out.contains(&k) {
                out.push(k);
            }
        }
    }
    out.sort();
    out
}

/// A month's year and month printed from two keys: each `period:<t>:<YYYY-MM>.y` mark must be followed by its own `.m`
/// mark, and each `.m` follow its own `.y`, in page order, so a date reads as one period of the data; a half year's the same
/// with its `.h` (`period:<t>:<YYYY-Sn>.y`, then `.h`).
fn split_months(html: &str) -> Vec<String> {
    const AT: &str = "data-src=\"";
    let srcs: Vec<&str> = html
        .match_indices(AT)
        .filter_map(|(i, _)| html[i + AT.len()..].split('"').next())
        .collect();
    let mut off = Vec::new();
    for (i, src) in srcs.iter().enumerate() {
        let Some(key) = src
            .strip_prefix(PERIOD_SRC)
            .and_then(|r| r.rsplit_once(':'))
            .map(|(_, k)| k)
            .filter(|k| k.contains('-'))
        else {
            continue;
        };
        let stem = &src[..src.len() - key.len()];
        let second = if key.contains("-S") { "h" } else { "m" };
        let (want, next) = match key.rsplit_once('.') {
            Some((m, "y")) => (format!("{stem}{m}.{second}"), srcs.get(i + 1)),
            Some((m, tail)) if tail == second => (
                format!("{stem}{m}.y"),
                i.checked_sub(1).and_then(|j| srcs.get(j)),
            ),
            _ => continue,
        };
        if next.is_none_or(|n| **n != want) {
            off.push(format!("{src}: printed beside {next:?}, not beside {want} (a month's or a half year's two parts come from one period)"));
        }
    }
    off
}

/// The whole-page check on the page as written (after the bake): no `{key}` placeholder anywhere, nothing skipped; no
/// month whose year and month come from two keys; every digit printing its ledger entry or naming one of `refs`, exactly
/// (next_ledger::check_numbers; `refs` is next_facts::leaf_refs, the request's table ids); every `fact:`, `period:` and `record:` entry recomputed from the request rows
/// (next_facts::recheck); each request constant read from `asked`, the run's question as layer 1 keeps it, not from a text
/// its fact carries (next_facts::request_consts_asked); and each fact printed in one unit (next_ledger::check_units_bound).
/// One line per finding; empty when the page passes.
pub fn check_leaf_page(
    html: &str,
    ledger: &BTreeMap<String, String>,
    refs: &[String],
    asked: &str,
    spec: &Spec,
    rows: &[Row],
    facts: &[Fact],
) -> Vec<String> {
    let mut off: Vec<String> = placeholders(html)
        .into_iter()
        .map(|k| format!("page: the page still holds the placeholder {k}"))
        .collect();
    off.extend(split_months(html));
    off.extend(check_numbers(html, ledger, refs));
    off.extend(recheck(ledger, spec, rows, facts));
    off.extend(crate::next_facts::request_consts_asked(spec, asked));
    off.extend(crate::next_ledger::check_relations(
        html, ledger, spec, facts, rows,
    ));
    off.extend(crate::next_ledger::check_claims(
        html, ledger, spec, facts, rows,
    ));
    off.extend(crate::next_ledger::check_accent_named(html));
    off.extend(crate::next_ledger::check_question_lead(html));
    off.extend(crate::next_ledger::check_names_drawn(html));
    off.extend(crate::next_ledger::check_units_bound(html, ledger, |k| {
        crate::next_facts::data_row(spec, k)
    }));
    off.extend(places_answered(html, ledger, spec, rows, facts));
    off.extend(basis_said(html, ledger, spec, rows, facts));
    off
}

/// The members a page leaves out for asking the first or the last n (basis.cut), held against the request's rows: each a
/// member, not drawn, with one row of the basis table at its year, and a value no better than any drawn place's (for the
/// first n no higher than the lowest drawn, for the last n no lower than the highest drawn). A drawn place with no such row
/// leaves nothing to hold the cut against, and is said.
fn cut_said(
    b: &crate::next_facts::Basis,
    cut: &crate::next_facts::BasisCut,
    drawn: &[String],
    by: &str,
    rows: &[Row],
) -> Vec<String> {
    let mut off = Vec::new();
    let value = |code: &String| -> Result<f64, String> {
        let at: Vec<f64> = rows
            .iter()
            .filter(|r| r.table == b.table && r.time == b.year && r.dims.get(by) == Some(code))
            .map(|r| r.value)
            .collect();
        match at.as_slice() {
            [v] => Ok(*v),
            _ => Err(format!(
                "basis: {code} has {} rows of {} at {}, so the cut cannot be held against it",
                at.len(),
                b.table,
                b.year
            )),
        }
    };
    if cut.codes.is_empty() {
        off.push("basis: the page cuts no member and says it draws only some".to_string());
    }
    let mut bound: Option<f64> = None;
    for code in drawn {
        match value(code) {
            Ok(v) => {
                bound = Some(match bound {
                    None => v,
                    Some(x) if cut.low => x.max(v),
                    Some(x) => x.min(v),
                })
            }
            Err(why) => off.push(why),
        }
    }
    for code in &cut.codes {
        if !b.members.contains(code) {
            off.push(format!(
                "basis: the page leaves out {code}, no member in {}",
                b.year
            ));
        }
        if drawn.contains(code) {
            off.push(format!("basis: the page leaves out {code} and draws it"));
        }
        match (value(code), bound) {
            (Ok(v), Some(x)) if cut.low && v < x => off.push(format!(
                "basis: the page leaves out {code} at {v}, below the highest drawn {x}, asking the last n"
            )),
            (Ok(v), Some(x)) if !cut.low && v > x => off.push(format!(
                "basis: the page leaves out {code} at {v}, above the lowest drawn {x}, asking the first n"
            )),
            (Ok(_), Some(_)) => {}
            (Ok(_), None) => off.push(format!("basis: the page leaves out {code} and draws no value to hold it against")),
            (Err(why), _) => off.push(why),
        }
    }
    off
}

/// A page for a country group whose request keeps a member basis (spec.basis, the knowledge group's words) is held to it:
/// its count fact counts at the basis year, only members and the places the question names beside them, and the members
/// it does not count are exactly the ones the basis names as having no data, which the line must name; the page's text
/// holds the line's words with the year as its period entry in the basis table, the count as the count fact's bare number
/// and each member with no data as its name row, all printed marked. A basis with no line asks only the count's rule (and
/// no member missing); a request with no basis asks nothing of the page.
fn basis_said(
    html: &str,
    ledger: &BTreeMap<String, String>,
    spec: &Spec,
    rows: &[Row],
    facts: &[Fact],
) -> Vec<String> {
    let Some(b) = &spec.basis else {
        return Vec::new();
    };
    if let Some(why) = &b.unread {
        return vec![format!(
            "basis: the request's member basis does not read: {why}"
        )];
    }
    let mut off = Vec::new();
    if !b.unfetched.is_empty() {
        off.push(format!("basis: members {:?} of {} were never fetched, so the page cannot say they have no data", b.unfetched, b.year));
    }
    // a member is the basis line's to name: the countries the question names on its own are asked of the page only when
    // they are no member, so no member is named twice
    for code in spec
        .asked_places
        .iter()
        .flat_map(|a| &a.asked)
        .filter(|c| b.members.contains(c))
    {
        off.push(format!("basis: {code} is a member of the group in {} and is asked again as a place the question names", b.year));
    }
    let uses = |key: &str| b.words.as_deref().is_some_and(|w| w.contains(key));
    let count_src = b
        .count
        .as_ref()
        .map(|c| format!("{}{c}.n", crate::next_facts::FACT_SRC));
    // the places the count fact counts, each once
    let counted: Option<Vec<String>> = b.count.as_ref().and_then(|count| {
        match (
            spec.facts.iter().find(|(k, _)| k == count),
            facts.iter().find(|f| &f.key == count),
        ) {
            (Some((_, q)), Some(f)) if f.op == "n" => {
                if q["time"].as_str() != Some(b.year.as_str()) {
                    off.push(format!(
                        "basis: {count} counts at {}, the basis is of {}",
                        q["time"], b.year
                    ));
                }
                let by = q["by"].as_str().unwrap_or_default();
                let mut codes: Vec<String> = Vec::new();
                for r in rows.iter().filter(|r| f.reads.contains(&r.src)) {
                    match r.dims.get(by) {
                        Some(code) if !codes.contains(code) => codes.push(code.clone()),
                        Some(_) => {}
                        None => {
                            off.push(format!("basis: {count} reads {}, which has no {by}", r.src))
                        }
                    }
                }
                Some(codes)
            }
            _ => {
                off.push(format!(
                    "basis: the request holds no count fact {count} for the member basis"
                ));
                None
            }
        }
    });
    match &counted {
        Some(codes) => {
            for code in codes
                .iter()
                .filter(|c| !b.members.contains(c) && !b.named.contains(c))
            {
                off.push(format!(
                    "basis: the page counts {code}, no member in {} and not named in the question",
                    b.year
                ));
            }
            // a member the page leaves out for asking the first or the last n is no member it must name as with no data:
            // the cut is verified on its own (cut_said), each such member's value against the drawn ones
            let cut: Vec<&String> = b.cut.iter().flat_map(|c| &c.codes).collect();
            let lacking: std::collections::BTreeSet<&String> = b
                .members
                .iter()
                .filter(|m| !codes.contains(m) && !cut.contains(m))
                .collect();
            let said: std::collections::BTreeSet<&String> = b.missing.iter().collect();
            if lacking != said {
                off.push(format!("basis: the members of {} the page does not draw are {lacking:?}, it names {said:?} as with no data", b.year));
            }
            if let Some(c) = &b.cut {
                let by = b
                    .count
                    .as_ref()
                    .and_then(|k| spec.facts.iter().find(|(x, _)| x == k))
                    .and_then(|(_, q)| q["by"].as_str())
                    .unwrap_or_default();
                off.extend(cut_said(b, c, codes, by, rows));
            }
        }
        None if b.count.is_none() && (b.words.is_some() || !b.missing.is_empty()) => {
            off.push(
                "basis: the page states a member basis and has no count of its places".to_string(),
            );
        }
        None => {}
    }
    if !b.missing.is_empty() && !uses("{missing}") {
        off.push(format!(
            "basis: members {:?} have no data and the page's line does not name them",
            b.missing
        ));
    }
    let Some(words) = &b.words else { return off };
    let mut want = words.clone();
    let mut marked: Vec<String> = Vec::new();
    // the member list's year: its own entry when it is not the data year, else the data year's period
    let year_src = match &b.member_year {
        Some(_) => crate::next_facts::BASIS_YEAR_SRC.to_string(),
        None => format!("{PERIOD_SRC}{}:{}", b.table, b.year),
    };
    for (key, src) in [("{year}", Some(&year_src)), ("{n}", count_src.as_ref())] {
        if !uses(key) {
            continue;
        }
        match src.and_then(|s| ledger.get(s).map(|t| (s, t))) {
            Some((s, t)) => {
                want = want.replace(key, t);
                marked.push(s.clone());
            }
            None => {
                off.push(format!(
                    "basis: the ledger holds no entry for {key} of the member basis {words:?}"
                ));
                return off;
            }
        }
    }
    if uses("{missing}") {
        let mut names = Vec::new();
        for code in &b.missing {
            let src = crate::next_ledger::name_src(code);
            match ledger.get(&src) {
                Some(name) => names.push(name.as_str()),
                None => off.push(format!(
                    "basis: the ledger names no {code}, a member with no data"
                )),
            }
            marked.push(src);
        }
        want = want.replace("{missing}", &names.join(&b.missing_join));
    }
    // the page's text as read: no markup, its entities as the characters they stand for
    let mut text = String::new();
    let mut in_tag = false;
    for c in html.chars() {
        match c {
            '<' => in_tag = true,
            '>' => in_tag = false,
            _ if !in_tag => text.push(c),
            _ => {}
        }
    }
    let text = text
        .replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&quot;", "\"")
        .replace("&#39;", "'")
        .replace("&amp;", "&");
    if !text.contains(&want) {
        off.push(format!(
            "basis: the page does not say its member basis {want:?}"
        ));
    }
    for src in marked {
        if !html.contains(&format!("data-src=\"{src}\"")) {
            off.push(format!(
                "basis: the page prints no {src} for its member basis"
            ));
        }
    }
    off
}

/// A page whose request keeps the countries the question names on their own (spec.asked_places) answers each one: the
/// page prints a value read from that place's rows (an entry it marks that is a request row of the place, one of `dims`
/// holding its code, or a `fact:` entry whose fact reads only rows of the place, through `fact:<a>` reads), or the place
/// is in `missing`; a
/// missing place has no request row at the page's `year` (never "no data" for a place the request holds a row of) and is
/// a place the question names; a named place with a row there that the page neither prints nor names is refused; and the
/// page's text holds the line's `words` with {missing} the missing places' name rows joined by `join`, each name printed
/// marked. A request with none asks nothing of the page.
fn places_answered(
    html: &str,
    ledger: &BTreeMap<String, String>,
    spec: &Spec,
    rows: &[Row],
    facts: &[Fact],
) -> Vec<String> {
    let Some(a) = &spec.asked_places else {
        return Vec::new();
    };
    if let Some(why) = &a.unread {
        return vec![format!(
            "places: the request's asked places do not read: {why}"
        )];
    }
    let mut off = Vec::new();
    let marked = crate::next_ledger::printed(html);
    let mut answered = std::collections::BTreeSet::new();
    for src in &marked {
        answered.extend(entry_places(src, &a.dims, rows, facts));
    }
    // an empty year (a page whose shape names none) is every period of the request's rows
    let has_row = |code: &str| {
        rows.iter().any(|r| {
            (a.year.is_empty() || r.time == a.year)
                && a.dims
                    .iter()
                    .any(|d| r.dims.get(d).is_some_and(|c| c == code))
        })
    };
    for code in &a.asked {
        let missing = a.missing.contains(code);
        match (answered.contains(code), missing, has_row(code.as_str())) {
            (_, true, true) => off.push(format!("places: {code} is said to have no data, and the request holds its row at {}", a.year)),
            (true, true, false) => off.push(format!("places: {code} is said to have no data, and the page prints a value of it")),
            (false, false, true) => off.push(format!(
                "places: the question names {code}, which has a row at {}, and the page neither prints a value of it nor says it has none",
                a.year
            )),
            (false, false, false) => off.push(format!("places: the question names {code}, which has no row at {}, and the page does not say so", a.year)),
            _ => {}
        }
    }
    for code in a.missing.iter().filter(|c| !a.asked.contains(c)) {
        off.push(format!(
            "places: {code} is said to have no data and the question does not name it"
        ));
    }
    if a.missing.is_empty() {
        return off;
    }
    let Some((before, after)) = a.words.split_once("{missing}") else {
        off.push(format!(
            "places: the line {:?} names no {{missing}} for {:?}",
            a.words, a.missing
        ));
        return off;
    };
    let mut names = Vec::new();
    for code in &a.missing {
        let src = crate::next_ledger::name_src(code);
        match ledger.get(&src) {
            Some(name) => names.push(name.as_str()),
            None => off.push(format!(
                "places: the ledger names no {code}, a place with no data"
            )),
        }
        if !marked.contains(&src) {
            off.push(format!(
                "places: the page prints no {src} for a place with no data"
            ));
        }
    }
    let want = format!("{before}{}{after}", names.join(&a.join));
    if !crate::next_ledger::text_outside(html, "data-none").contains(&want) {
        off.push(format!("places: the page does not say {want:?}"));
    }
    off
}

/// The places (codes in `dims`) every request row a marked entry reads belongs to: a request row itself, or a `fact:`
/// entry's fact (the longest fact key the entry starts with) and the facts it reads in turn; none when it reads no row,
/// or anything that is neither a request row nor a fact.
fn entry_places(
    src: &str,
    dims: &[String],
    rows: &[Row],
    facts: &[Fact],
) -> std::collections::BTreeSet<String> {
    let fact_of = |src: &str| {
        facts
            .iter()
            .filter(|f| {
                src.strip_prefix(crate::next_facts::FACT_SRC)
                    .is_some_and(|k| {
                        k == f.key
                            || k.strip_prefix(f.key.as_str())
                                .is_some_and(|t| t.starts_with('.'))
                    })
            })
            .max_by_key(|f| f.key.len())
    };
    let (mut read, mut todo, mut seen) = (
        Vec::new(),
        vec![src.to_string()],
        std::collections::BTreeSet::new(),
    );
    while let Some(s) = todo.pop() {
        if !seen.insert(s.clone()) {
            continue;
        }
        match rows.iter().find(|r| r.src == s) {
            Some(r) => read.push(r),
            None => match fact_of(s.as_str()) {
                Some(f) => todo.extend(f.reads.iter().cloned()),
                None => return Default::default(),
            },
        }
    }
    let of = |r: &Row| -> std::collections::BTreeSet<String> {
        dims.iter().filter_map(|d| r.dims.get(d).cloned()).collect()
    };
    let mut rest = read.into_iter();
    let Some(first) = rest.next() else {
        return Default::default();
    };
    rest.fold(of(first), |all, r| {
        all.intersection(&of(r)).cloned().collect()
    })
}

/// The leaf page as it is published: Rust adds the renderer's ready script once before `</body>` (the child never writes
/// it), the bake lays the page out and must leave exactly that one script, and check_leaf_page reads the baked bytes (with
/// `asked`, the run's question as the flow keeps it, which each request constant must read). A bake
/// error, a page that already holds READY_JS or has no `</body>`, any other script count, or any finding is no page: the
/// un-baked page is never written, checked or published.
pub fn bake_leaf_page(
    runner: &Runner,
    html: &str,
    ledger: &BTreeMap<String, String>,
    refs: &[String],
    asked: &str,
    (spec, rows, facts): (&Spec, &[Row], &[Fact]),
) -> Result<Baked, Vec<String>> {
    let ready = crate::next_ledger::READY_JS;
    if html.contains(ready) {
        return Err(vec!["page: the child wrote the ready script itself".into()]);
    }
    let Some(at) = html.rfind("</body>") else {
        return Err(vec!["page: the page has no </body>".into()]);
    };
    let page = format!("{}<script>{ready}</script>{}", &html[..at], &html[at..]);
    let baked = bake(runner, &page, ready, 1440).map_err(|e| vec![e])?;
    let scripts = baked.html.matches("<script").count();
    if scripts != 1 || !baked.html.contains(&format!("<script>{ready}</script>")) {
        return Err(vec![format!(
            "page: the baked page holds {scripts} scripts, not the one ready script"
        )]);
    }
    let off = check_leaf_page(&baked.html, ledger, refs, asked, spec, rows, facts);
    if off.is_empty() {
        Ok(baked)
    } else {
        Err(off)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A month's or a half year's two parts print side by side from one period: a half year's year mark followed by its
    /// own half (period:<t>:2026-S1.y, then .h), and neither beside another period's part.
    #[test]
    fn a_half_year_s_year_and_half_come_from_one_period() {
        let span =
            |src: &str, text: &str| format!(r#"<span data-src="period:t:{src}">{text}</span>"#);
        let page = |a: &str, b: &str| format!("{} 年{}半年", span(a, "2026"), span(b, "上"));
        assert_eq!(
            split_months(&page("2026-S1.y", "2026-S1.h")),
            Vec::<String>::new()
        );
        assert_eq!(
            split_months(&format!(
                "{} 年 {} 月",
                span("2026-08.y", "2026"),
                span("2026-08.m", "8")
            )),
            Vec::<String>::new()
        );
        assert_eq!(split_months(&page("2026-S1.y", "2025-S2.h")).len(), 2);
        assert_eq!(split_months(&span("2026-S1.y", "2026")).len(), 1);
        assert_eq!(split_months(&span("2026-S1.h", "上")).len(), 1);
    }

    /// A strip is taken as line art and flat shapes in the page's colours only: groups, strokes and fills of the page's theme
    /// tokens (STRIP_FILLS, each by name) pass; text, another element, a colour of its own, a fill of any other colour, a
    /// link, an opacity, a filter, a style, an odd transform, an unnamed fill, an unclosed group each refuse, naming what.
    #[test]
    fn a_strip_is_only_strokes_in_the_page_colours() {
        let colours = ["var(--t-title)", "var(--accent)"];
        let path = |attrs: &str| format!(r#"<path d="M0 1 C2.5 -3e-1, 4 5" {attrs}/>"#);
        let ok = format!(
            r#"<g transform="translate(316.00,47.38) scale(0.7190)">{}{}</g>{}"#,
            path(
                r#"stroke="var(--t-title)" stroke-width="1.8" fill="none" stroke-linecap="round" stroke-linejoin="round""#
            ),
            path(r#"stroke="var(--accent)" stroke-width="1.300" fill="none""#),
            path(
                r#"transform="translate(12.22,10.4) scale(1.4)" stroke="var(--t-title)" stroke-width="1.0" fill="none""#
            ),
        );
        assert_eq!(strip_faults(&ok, &colours), Vec::<String>::new());
        // the fills a strip may use: exactly these four theme tokens, each one the page defines
        assert_eq!(STRIP_FILLS, &["--bg", "--bar", "--t-sec", "--t-title"][..]);
        let tokens = include_str!("../runtime/leaves_py/tokens.css");
        for t in STRIP_FILLS {
            assert!(tokens.contains(&format!("{t}:")), "the page defines no {t}");
        }
        for fill in ["var(--bg)", "var(--bar)", "var(--t-sec)", "var(--t-title)"] {
            let shape = format!(
                r#"<g>{}</g>"#,
                path(&format!(
                    r#"stroke="var(--t-title)" stroke-width="0.5" fill="{fill}" stroke-linejoin="round""#
                ))
            );
            assert_eq!(
                strip_faults(&shape, &colours),
                Vec::<String>::new(),
                "{fill}"
            );
        }
        let refused = |svg: &str| {
            let off = strip_faults(svg, &colours);
            assert!(!off.is_empty(), "{svg} passed");
            off[0].clone()
        };
        let filled = |attrs: &str| path(&format!(r#"stroke="var(--t-title)" {attrs}"#));
        assert!(refused(&filled(r##"fill="#c93f2b""##)).contains("fill=\"#c93f2b\""));
        assert!(refused(&filled(r#"fill="red""#)).contains("fill=\"red\""));
        assert!(refused(&filled(r#"fill="url(#x)""#)).contains("fill=\"url(#x)\""));
        assert!(refused(&filled(r#"fill="var(--not-a-token)""#)).contains("var(--not-a-token)"));
        assert!(refused(&filled(r#"fill="var(--accent)""#)).contains("fill=\"var(--accent)\""));
        assert!(refused(&filled(r#"fill="var(--t-body)""#)).contains("var(--t-body)"));
        assert!(refused(&filled(r#"fill="var(--bg) ""#)).contains("fill"));
        assert!(refused(&filled(r#"fill="var(--bg)" fill-opacity="0.5""#)).contains("fill-opacity"));
        assert!(refused(&filled(r#"fill="var(--bg)" opacity="0.5""#)).contains("opacity"));
        assert!(refused(&filled(r#"fill="var(--bg)" filter="url(#f)""#)).contains("filter"));
        assert!(refused(&filled(r#"fill="none" style="fill:red""#)).contains("style"));
        assert!(refused(&filled(r#"stroke-width="1""#)).contains("names no fill"));
        assert!(refused(r#"<g fill="var(--bg)"></g>"#).contains("<g fill"));
        assert!(refused(&format!("{ok}<text>3</text>")).contains("<text> is no element"));
        assert!(refused(&format!("{ok} 44 ")).contains("text \" 44 \" between the tags"));
        assert!(refused(&path(r##"stroke="#D0021B""##)).contains("stroke=\"#D0021B\""));
        assert!(refused(&path(r#"stroke="var(--t-title)" href="x""#)).contains("href"));
        assert!(refused(r#"<g transform="rotate(4)"></g>"#).contains("transform"));
        assert!(refused(&path(r#"stroke-width="1""#)).contains("names no stroke colour"));
        assert!(refused("<g>").contains("not closed"));
        assert!(refused("<rect/>").contains("<rect> is no element"));
        assert!(refused("<script/>").contains("<script> is no element"));
    }

    /// A hero is taken as shapes and paint only: groups, paths, images of png or jpeg data, masks and gradients with values of
    /// their kind pass; text, another element, a script, an outside link, an event attribute, an odd transform, a colour name,
    /// an unclosed element or an id nobody defines each refuse, naming what.
    #[test]
    fn a_hero_is_only_shapes_and_paint() {
        let ok = concat!(
            r##"<defs><linearGradient id="wash" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#a86e54" stop-opacity="0.34"/></linearGradient>"##,
            r##"<mask id="dry_h" maskUnits="userSpaceOnUse" x="0" y="0" width="1440" height="560"><image href="data:image/png;base64,iVBORw0KGgo=" width="1440" height="560" preserveAspectRatio="none"/></mask></defs>"##,
            r##"<g transform="scale(0.79167)"><image href="data:image/jpeg;base64,/9j/4AAQ+Q==" width="1440" height="560" preserveAspectRatio="none"/>"##,
            r##"<g fill="url(#wash)"><path d="M0 1L2.5 -3e-1 4 5Z"/></g><g fill="none" stroke="#301a14" stroke-width="1.4" stroke-linejoin="round" opacity="0.8">"##,
            r##"<path d="M1.5,2 L3,4" transform="translate(-2.0,1.5)" fill="#14100e" mask="url(#dry_h)" opacity="0.4"/></g></g>"##,
        );
        assert_eq!(hero_faults(ok), Vec::<String>::new());
        let refused = |svg: &str| {
            let off = hero_faults(svg);
            assert!(!off.is_empty(), "{svg} passed");
            off[0].clone()
        };
        assert!(refused(&format!("{ok}<text>3</text>")).contains("<text> is no element"));
        assert!(refused(&format!("{ok} 44 ")).contains("text \" 44 \" between the tags"));
        assert!(refused(r##"<path d="M0 0" fill="red"/>"##).contains("fill"));
        assert!(refused(r##"<path d="M0 0" onclick="x()"/>"##).contains("onclick"));
        assert!(refused(r##"<path d="alert(1)"/>"##).contains("d="));
        assert!(
            refused(r##"<image href="https://x.test/a.png" width="1" height="1"/>"##)
                .contains("href")
        );
        assert!(refused(
            r##"<image href="data:image/svg+xml;base64,AAAA" width="1" height="1"/>"##
        )
        .contains("href"));
        assert!(refused(r##"<g transform="rotate(4)"></g>"##).contains("transform"));
        assert!(refused(r##"<g fill="url(#nowhere)"></g>"##).contains("does not define"));
        assert!(refused(r##"<g mask="x"></g>"##).contains("mask"));
        assert!(refused("<g>").contains("not closed"));
        assert!(refused("</g>").contains("closes nothing"));
        for el in [
            "<rect/>",
            "<script/>",
            "<use href=\"#a\"/>",
            "<foreignObject>",
            "<style>",
        ] {
            assert!(refused(el).contains("is no element"), "{el}");
        }
        let big = format!(
            r##"<path d="M0 0" stroke="#000000"/>{}"##,
            " ".repeat(HERO_MAX_BYTES)
        );
        assert!(refused(&big).contains("bytes, over"));
    }

    /// A hero child answers `unavailable` (the caller falls back), `refused` (an error), or a picture, which is taken only as
    /// wide as asked and when it holds nothing a hero may not.
    #[test]
    fn a_hero_child_is_unavailable_refused_or_drawn() {
        let child = |reply: &str| Runner {
            program: "python3".into(),
            args: vec![
                "-I".into(),
                "-B".into(),
                "-c".into(),
                format!("import sys; sys.stdin.readline(); print({reply:?})"),
            ],
        };
        let ask = json!({"tags": ["wind"], "hero": "wind", "width": 1140.0});
        let svg = r##"<g transform=\"scale(0.79167)\"><path d=\"M0 0 L1 1\" stroke=\"#301a14\" stroke-width=\"1\"/></g>"##;
        let drawn = format!(r#"{{"svg": "{svg}", "w": 1140.0, "h": 443.33, "dropped": []}}"#);
        let got = hero(&child(&drawn), &ask).unwrap();
        assert_eq!((got.w, got.h), (1140.0, 443.33));
        assert_eq!(got.scene, "");
        let named = drawn.replace(
            r#""dropped": []"#,
            r#""dropped": [], "scene": "people.proportion""#,
        );
        assert_eq!(
            hero(&child(&named), &ask).unwrap().scene,
            "people.proportion"
        );
        assert_eq!(
            hero(
                &child(r#"{"unavailable": "Blender is not installed", "code": "env_missing"}"#),
                &ask
            ),
            Err(HeroMiss::Unavailable {
                code: "env_missing".into(),
                why: "Blender is not installed".into()
            })
        );
        assert_eq!(
            hero(&child(r#"{"refused": ["tags: unknown"]}"#), &ask),
            Err(HeroMiss::Refused("tags: unknown".into()))
        );
        let narrow = drawn.replace("1140.0", "900.0");
        assert!(
            matches!(hero(&child(&narrow), &ask), Err(HeroMiss::Refused(w)) if w.contains("asked"))
        );
        let texty = drawn.replace("<g ", "<text>1</text><g ");
        assert!(
            matches!(hero(&child(&texty), &ask), Err(HeroMiss::Refused(w)) if w.contains("<text>"))
        );
        let missing = Runner {
            program: "no-such-hero-runner".into(),
            args: vec![],
        };
        assert!(
            matches!(hero(&missing, &ask), Err(HeroMiss::Crashed { code, why }) if code == "not_started" && why.contains("did not start"))
        );
    }

    /// An opening reply may give up to three further pictures (`bands`), each anchored after a section and taken as the first
    /// picture is; one refused refuses the reply and names its band. A reply with no bands is the first picture alone, as
    /// `hero` takes it, and `hero` reads no band.
    #[test]
    fn an_opening_reply_gives_its_bands_each_checked_and_anchored() {
        let child = |reply: &Value| Runner {
            program: "python3".into(),
            args: vec![
                "-I".into(),
                "-B".into(),
                "-c".into(),
                format!(
                    "import sys; sys.stdin.readline(); print({:?})",
                    reply.to_string()
                ),
            ],
        };
        let ask = json!({"tags": ["wind"], "hero": "wind", "width": 1140.0});
        let svg = r##"<g transform="scale(0.79167)"><path d="M0 0 L1 1" stroke="#301a14" stroke-width="1"/></g>"##;
        let band = |anchor: Value| json!({"svg": svg, "w": 1140.0, "h": 200.0, "anchor": anchor});
        let opening = json!({"svg": svg, "w": 1140.0, "h": 443.33, "dropped": []});
        let with = |bands: Vec<Value>| {
            let mut reply = opening.clone();
            reply["bands"] = json!(bands);
            reply
        };
        let anchors = |bands: &[Band]| bands.iter().map(|b| b.anchor.clone()).collect::<Vec<_>>();
        // the old reply: the same first picture hero takes, and no band
        let (first, bands) = hero_all(&child(&opening), &ask).unwrap();
        assert_eq!(
            (first.w, first.h, first.svg.as_str()),
            (1140.0, 443.33, svg)
        );
        assert!(bands.is_empty());
        let again = hero(&child(&opening), &ask).unwrap();
        assert_eq!(Strip { ms: 0, ..again }, Strip { ms: 0, ..first });
        // two clean bands, in the reply's order, with their anchors
        let two = with(vec![band(json!({"after": 0})), band(json!({"after": 2}))]);
        let (_, bands) = hero_all(&child(&two), &ask).unwrap();
        assert_eq!(anchors(&bands), vec![Anchor::After(0), Anchor::After(2)]);
        assert_eq!((bands[1].strip.w, bands[1].strip.h), (1140.0, 200.0));
        // two shapes: the first picture with one band after the first section; one band after a last section
        let (first, bands) =
            hero_all(&child(&with(vec![band(json!({"after": 0}))])), &ask).unwrap();
        assert_eq!((first.h, anchors(&bands)), (443.33, vec![Anchor::After(0)]));
        let (_, bands) = hero_all(&child(&with(vec![band(json!({"after": 5}))])), &ask).unwrap();
        assert_eq!(anchors(&bands), vec![Anchor::After(5)]);
        // fields the reply does not define are ignored, at the top and on a band
        let mut extra = with(vec![band(json!({"after": 1}))]);
        extra["mood"] = json!("calm");
        extra["bands"][0]["tilt"] = json!(3);
        assert_eq!(hero_all(&child(&extra), &ask).unwrap().1.len(), 1);
        let refused = |reply: &Value| match hero_all(&child(reply), &ask) {
            Err(HeroMiss::Refused(why)) => why,
            got => panic!("{reply} taken: {got:?}"),
        };
        // a band holding a word is refused, naming it (and no other band)
        let mut texty = band(json!({"after": 1}));
        texty["svg"] = json!(format!("{svg}<text>3</text>"));
        let why = refused(&with(vec![band(json!({"after": 0})), texty.clone()]));
        assert!(
            why.contains("hero band 2: ") && why.contains("<text>"),
            "{why}"
        );
        assert!(!why.contains("hero band 1"), "{why}");
        // hero takes the first picture and reads no band
        assert!(hero(&child(&with(vec![texty])), &ask).is_ok());
        // a band not as wide as asked
        let mut narrow = band(json!({"after": 0}));
        narrow["w"] = json!(900.0);
        let why = refused(&with(vec![narrow]));
        assert!(
            why.contains("hero band 1: hero: drawn 900x200, asked 1140.0 wide"),
            "{why}"
        );
        // more than three bands
        let four = with((0..4).map(|n| band(json!({"after": n}))).collect());
        assert!(refused(&four).contains("4 bands, over the 3"));
        // the opening's place is the first picture's; an anchor that is no section index
        let why = refused(&with(vec![band(json!("opening"))]));
        assert!(why.contains("hero band 1: the anchor \"opening\""), "{why}");
        for bad in [
            json!({"after": -1}),
            json!({"after": 1.5}),
            json!("end"),
            Value::Null,
        ] {
            let why = refused(&with(vec![band(bad.clone())]));
            assert!(why.contains("hero band 1: anchor "), "{bad}: {why}");
        }
        assert!(
            refused(&json!({"svg": svg, "w": 1140.0, "h": 443.33, "bands": {"after": 0}}))
                .contains("is no list")
        );
    }

    /// The page line is told where each further picture goes (`anchors`, by layer name) when the page has one, and a page with
    /// none asks as before, with no `anchors` key. The child answers the page line with the anchors it was sent.
    #[test]
    fn the_page_line_is_told_the_anchors_of_the_further_pictures() {
        let child = Runner {
            program: "python3".into(),
            args: vec![
                "-I".into(),
                "-B".into(),
                "-c".into(),
                "import json, sys\nfor line in sys.stdin:\n    req = json.loads(line)\n    print(json.dumps({\"refused\": [json.dumps(req.get(\"anchors\", \"absent\"))]}), flush=True)\n".into(),
            ],
        };
        let piece = Strip {
            svg: "<g></g>".into(),
            w: 900.0,
            h: 120.0,
            dropped: vec![],
            ms: 0,
            omitted: 0,
            scene: String::new(),
            counted: Value::Null,
            asked: Value::Null,
        };
        let given = [("illus_band_1", &piece), ("illus_band_2", &piece)];
        let anchors = json!({"illus_band_1": {"after": 0}, "illus_band_2": {"after": 2}});
        let sent = |given: &[(&str, &Strip)], anchors: &Value| {
            let (_, why) = draw_page_given(&child, 900.0, 460.0, json!({}), &[], given, anchors)
                .expect_err("the child refuses every page");
            serde_json::from_str::<Value>(&why[0]).unwrap()
        };
        assert_eq!(sent(&given, &anchors), anchors);
        assert_eq!(sent(&given[..1], &Value::Null), json!("absent"));
        assert_eq!(sent(&[], &json!({})), json!("absent"));
    }

    /// The page is told what each given piece was drawn as, by its layer name: the child's scene name passed on as it is
    /// (a proportion's and a ranking's alike; story.py decides what prints), nothing for a piece that names no scene (a strip),
    /// and none at all when no piece names one; the left-out flag is its own and unchanged.
    #[test]
    fn the_page_is_told_the_scene_each_given_piece_was_drawn_as() {
        let piece = |scene: &str, omitted: u64| Strip {
            svg: "<g></g>".into(),
            w: 1140.0,
            h: 400.0,
            dropped: vec![],
            ms: 1,
            omitted,
            scene: scene.into(),
            counted: Value::Null,
            asked: Value::Null,
        };
        let (share, rank, strip) = (
            piece("people.proportion", 0),
            piece("energy.rank", 7),
            piece("", 0),
        );
        assert_eq!(
            drawn_as(&[("illus_hero", &share)]),
            Some(json!({"illus_hero": "people.proportion"}))
        );
        assert_eq!(
            drawn_as(&[("illus_hero", &rank)]),
            Some(json!({"illus_hero": "energy.rank"}))
        );
        assert_eq!(drawn_as(&[("illus_strip", &strip)]), None);
        assert_eq!(drawn_as(&[]), None);
        assert_eq!(
            drawn_as(&[("illus_hero", &share), ("illus_strip", &strip)]),
            Some(json!({"illus_hero": "people.proportion"}))
        );
    }

    /// The scene renderer's real reply (runtime/illus_hero/run_hero.py build_scene over runtime/illus_hero/scene/scene.mjs, node on
    /// PATH) passes the hero gate as it is: a people-topic tally (2 of 5 members above the line) and a proportion (8 figures at a
    /// share of 0.284: 2 lit), each in the three styles.
    #[test]
    fn a_scene_hero_passes_the_hero_gate() {
        let child = Runner::python(Path::new("runtime/illus_hero/run_hero.py"));
        let members: Vec<Value> = (1..=5)
            .map(|i| json!({"code": format!("M{i}"), "value": f64::from(i)}))
            .collect();
        for style in ["ink", "iso", "geo"] {
            for subject in [
                json!({"members": members, "rule": {"op": "gt", "ref": 3.0}, "declared": {"count": 2, "total": 5}}),
                json!({"proportion": {"share": 0.284, "figures": 8, "declared": {"count": 2, "total": 8}}}),
            ] {
                let ask = json!({"family": "pop65", "lead": "members", "width": 1140.0, "accent": "#b8433a",
                                 "subject": subject, "composition": {"style": style}});
                let got = hero(&child, &ask).unwrap_or_else(|e| panic!("{style} {subject}: {e:?}"));
                assert_eq!(hero_faults(&got.svg), Vec::<String>::new(), "{style}");
                assert_eq!(got.w, 1140.0);
            }
        }
        // the labour topic's tally (the unemployment family): the collage, image data URLs under masks
        {
            let ask = json!({"family": "unemployment", "lead": "members", "width": 1140.0, "accent": "#b8433a",
                             "subject": {"members": members, "rule": {"op": "gt", "ref": 3.0}, "declared": {"count": 2, "total": 5}}});
            let got = hero(&child, &ask).unwrap_or_else(|e| panic!("collage: {e:?}"));
            assert_eq!(hero_faults(&got.svg), Vec::<String>::new(), "collage");
            assert_eq!(got.scene, "labour.tally");
        }
        // the economy topic's tally in its own style (geo), with its piece set's accent
        {
            let (family, accent) = ("gdp_pc", "#2b7fa6");
            let ask = json!({"family": family, "lead": "members", "width": 1140.0, "accent": accent, "ground": "warm",
                             "subject": {"members": members, "rule": {"op": "gt", "ref": 3.0}, "declared": {"count": 2, "total": 5}}});
            let got = hero(&child, &ask).unwrap_or_else(|e| panic!("{family}: {e:?}"));
            assert_eq!(hero_faults(&got.svg), Vec::<String>::new(), "{family}");
        }
        // the labour topic's proportion (the unemployment family, 30 figures, 10.5% -> 3 lit): the collage too
        {
            let ask = json!({"family": "unemployment", "width": 1140.0, "accent": "#b8433a",
                             "subject": {"proportion": {"share": 0.105, "figures": 30, "declared": {"count": 3, "total": 30}}}});
            let got = hero(&child, &ask).unwrap_or_else(|e| panic!("collage proportion: {e:?}"));
            assert_eq!(
                hero_faults(&got.svg),
                Vec::<String>::new(),
                "collage proportion"
            );
            assert_eq!(got.scene, "labour.proportion");
        }
        // the grid (30 figures, 9 lit) and the door (geo, 8 figures, 2 lit) that scene_choice picks for a proportion (a people topic)
        for (style, share, figures, count) in [("ink", 0.3, 30, 9), ("geo", 0.284, 8, 2)] {
            let ask = json!({"family": "pop65", "width": 1140.0, "accent": "#b8433a", "composition": {"style": style},
                             "subject": {"proportion": {"share": share, "figures": figures, "declared": {"count": count, "total": figures}}}});
            let got = hero(&child, &ask).unwrap_or_else(|e| panic!("{style} {figures}: {e:?}"));
            assert_eq!(
                hero_faults(&got.svg),
                Vec::<String>::new(),
                "{style} {figures}"
            );
        }
        // a rank and an ends lead (the figures highest first, the middle of 20 members folded into one gap marker, 8 omitted)
        let many: Vec<Value> = (1..=20)
            .map(|i| json!({"code": format!("M{i:02}"), "value": f64::from(i)}))
            .collect();
        for lead in ["rank", "ends"] {
            let ask = json!({"family": "unemployment", "lead": lead, "width": 1140.0, "accent": "#b8433a",
                             "subject": {"members": many}});
            let got = hero(&child, &ask).unwrap_or_else(|e| panic!("{lead}: {e:?}"));
            assert_eq!(hero_faults(&got.svg), Vec::<String>::new(), "{lead}");
            assert_eq!(got.omitted, 8, "{lead}");
        }
    }

    const LAID: &str =
        "<!doctype html><p>德国 <b data-src=\"fact:a.n\">44</b>%</p><svg><g></g></svg>\
        <div class=\"h\" title=\"t 1\">年<script>layout()</script>月</div><script>READY</script>";

    #[test]
    fn a_reader_reads_texts_and_marks_and_no_script_or_style() {
        let r = read(LAID).unwrap();
        assert_eq!(r.texts, ["德国 ", "44", "%", "title=t 1", "年月"]);
        assert_eq!(r.marks, [("fact:a.n".to_string(), "44".to_string())]);
        assert_eq!(
            read("<style>b{}</style><p>&amp;1<!--c-->2</p>")
                .unwrap()
                .texts,
            ["&12"]
        );
    }

    /// Why a leaf puts no data-src on an element that holds no text (11-29, the third q6 stop): a self-closed tag opens
    /// no element, so it is no mark; the browser's bake writes an svg element back open and closed (only an HTML void
    /// element has no end tag), and the same element is then a mark with an empty text, so the marks before and after the
    /// bake differ. Pinned as it reads, not changed.
    #[test]
    fn a_self_closed_mark_is_none_and_the_same_element_written_open_is_one_with_no_text() {
        let closed = read("<svg><line data-src=\"x\"/></svg>").unwrap();
        let open = read("<svg><line data-src=\"x\"></line></svg>").unwrap();
        assert_eq!(closed.marks, Vec::<(String, String)>::new());
        assert_eq!(open.marks, [("x".to_string(), String::new())]);
        assert!(closed.texts.is_empty() && open.texts.is_empty());
        // a line tagged data-line (the bars' reference line pieces) is no mark either way
        for line in [
            "<svg><line data-line=\"ref-0\"/></svg>",
            "<svg><line data-line=\"ref-0\"></line></svg>",
        ] {
            assert_eq!(
                read(line).unwrap(),
                Read {
                    texts: vec![],
                    marks: vec![]
                }
            );
        }
    }

    /// The bake twin drops the layout script and draws a path: taken. A page whose text it changes, or that it refuses,
    /// is refused, and nothing loose comes back.
    #[test]
    fn a_bake_may_draw_and_drop_scripts_but_never_change_a_text() {
        let twin = Runner::python(Path::new("fixtures/next_leaf/bake_twin.py"));
        let baked = bake(&twin, LAID, "READY", 1440).unwrap();
        assert!(!baked.html.contains("layout()") && baked.html.contains("<script>READY</script>"));
        assert!(
            baked
                .type_measured
                .as_ref()
                .is_some_and(|t| t["below"] == json!([])),
            "{:?}",
            baked.type_measured
        );
        assert!(baked.html.contains("<path"));
        let tampered = format!("{LAID}<!--tamper-->");
        let why = bake(&twin, &tampered, "READY", 1440).err().unwrap();
        assert!(why.starts_with("bake: text 1 was Some(\"44\")"), "{why}");
        let mark = "<p><b data-src=\"fact:a.n\">4</b></p><!--tamper-->";
        assert!(bake(&twin, mark, "READY", 1440)
            .err()
            .unwrap()
            .starts_with("bake: text 0"));
        let failed = format!("{LAID}<!--fail-->");
        assert_eq!(
            bake(&twin, &failed, "READY", 1440).err().unwrap(),
            "bake: the page asked for http://x/"
        );
    }

    /// The real bake in headless Chrome: the layout script runs (it draws a line) and is gone, the ready script stays; a page
    /// that asks the network for anything is refused.
    #[test]
    fn the_browser_bake_lays_the_page_out_and_lets_no_request_through() {
        let real = Runner::python(Path::new("runtime/leaves_py/bake.py"));
        let ready = crate::next_ledger::READY_JS;
        let page = format!(
            "<!doctype html><meta charset=\"utf-8\"><div class=\"pg\"><div id=\"h\"><b data-src=\"fact:a.n\">44</b><svg></svg></div></div>\
             <script>(()=>{{const h=document.getElementById('h');h.querySelector('svg').innerHTML=\
             '<line x2=\"'+h.offsetWidth+'\"/>';}})()</script><script>{ready}</script>"
        );
        let baked = bake(&real, &page, ready, 1440).unwrap();
        assert!(baked.html.contains("<line x2=\""), "{}", baked.html);
        assert_eq!(baked.html.matches("<script").count(), 1);
        assert!(baked.html.contains(&format!("<script>{ready}</script>")));
        assert!(!baked.html.contains("data-bake"));
        // the type check measured the one text, black on white at the default size
        let typed = baked.type_measured.as_ref().expect("the bake's type");
        assert_eq!(
            (
                &typed["texts"],
                &typed["min_font_px"],
                &typed["min_contrast_body"]
            ),
            (&json!(1), &json!(16), &json!(21))
        );
        let asks = page.replace("<svg>", "<img src=\"http://example.invalid/a.png\"><svg>");
        let why = bake(&real, &asks, ready, 1440).err().unwrap();
        assert_eq!(why, "bake: the page asked for http://example.invalid/a.png");
    }

    /// The published leaf page: Rust adds READY_JS once, the bake leaves it as the one script and the check reads the baked
    /// bytes. A child that wrote READY_JS, a page with no </body>, a bake error or a finding on the baked page is no page.
    #[test]
    fn the_leaf_page_is_baked_with_one_ready_script_and_checked_after() {
        use crate::next_facts::leaf_ledger;
        use crate::next_ledger::READY_JS;
        let twin = Runner::python(Path::new("fixtures/next_leaf/bake_twin.py"));
        let rows = [Row {
            src: "series:mo/X:2021-01:v".into(),
            table: "mo".into(),
            dims: BTreeMap::new(),
            time: "2021-01".into(),
            value: 1.0,
        }];
        let spec = Spec {
            facts: Vec::new(),
            fmts: json!({}),
            members: None,
            asked_places: None,
            basis: None,
        };
        let ledger = leaf_ledger(&spec, &rows, &[]).unwrap();
        let refs = ["MIGR_ASYAPPCTZM".to_string()];
        let y = ["y", "m"]
            .map(|p| {
                format!(
                    "<b data-src=\"period:mo:2021-01.{p}\">{}</b>",
                    ledger[&format!("period:mo:2021-01.{p}")]
                )
            })
            .join(" 年 ");
        let page = |body: &str| {
            format!("<!doctype html><html><body><p>{body}</p><svg><g></g></svg><footer><span data-ref=\"\">MIGR_ASYAPPCTZM</span></footer><script>layout()</script></body></html>")
        };
        let run = |html: &str| bake_leaf_page(&twin, html, &ledger, &refs, "", (&spec, &rows, &[]));
        let baked = run(&page(&format!("{y} 年"))).unwrap();
        assert_eq!(baked.html.matches("<script").count(), 1);
        assert!(baked
            .html
            .contains(&format!("<script>{READY_JS}</script></body>")));
        assert!(!baked.html.contains("layout()") && baked.html.contains("<path"));
        let wrote = page(&format!("{y} 年")).replace("layout()", READY_JS);
        assert_eq!(
            run(&wrote).err().unwrap(),
            ["page: the child wrote the ready script itself"]
        );
        let bodiless = page(&format!("{y} 年")).replace("</body>", "");
        assert_eq!(
            run(&bodiless).err().unwrap(),
            ["page: the page has no </body>"]
        );
        let failed = page(&format!("{y} 年<!--fail-->"));
        assert_eq!(
            run(&failed).err().unwrap(),
            ["bake: the page asked for http://x/"]
        );
        let raw = run(&page("2021 年")).err().unwrap();
        assert!(raw.iter().any(|f| f.contains("2021")), "{raw:?}");
    }

    /// st4 11-23: the type check scrolls a text into view before it reads what is under the text's centre, and a centre in the
    /// window's last pixel row (an earlier text's scroll left it there) read nothing (elementsFromPoint gives none there): the
    /// text was counted unmeasured. The page's script, at load, puts text A's centre at `a` (a whole number less half the
    /// window: the check's scroll to A's centre lands on a whole pixel) below the window and text B's at `a + innerHeight / 2 -
    /// 0.1`, so once A is scrolled to the window's middle B's centre is 0.1 px above the window's bottom edge. With the 2 px
    /// margin B is scrolled into view too and both are measured, dark on the page's white.
    #[test]
    fn the_bake_measures_a_text_whose_centre_falls_in_the_windows_last_row() {
        let real = Runner::python(Path::new("runtime/leaves_py/bake.py"));
        let text = |id: &str, words: &str| {
            format!("<div id=\"{id}\" style=\"position:absolute;left:100px;top:0px;font-size:16px;line-height:20px;color:#222\">{words}</div>")
        };
        let page = format!(
            "<!doctype html><meta charset=\"utf-8\"><body style=\"margin:0\"><div class=\"pg\" style=\"position:relative;height:6000px\">{}{}</div>\
             <script>(()=>{{const ih=innerHeight;\
             const mid=(e)=>{{const g=document.createRange();g.selectNodeContents(e.firstChild);const r=g.getBoundingClientRect();return r.top+r.height/2+scrollY;}};\
             const put=(id,want)=>{{const e=document.getElementById(id);e.style.top=(parseFloat(e.style.top)+want-mid(e))+'px';}};\
             const a=Math.max(1000,ih+200)+ih/2-Math.floor(ih/2);put('a',a);put('b',a+ih/2-0.1);}})()</script></body>",
            text("a", "甲地的文字"),
            text("b", "乙地的文字")
        );
        let baked = bake(&real, &page, "", 1440).unwrap();
        let typed = baked.type_measured.as_ref().expect("the bake's type");
        assert_eq!(
            (&typed["texts"], &typed["unmeasured"]),
            (&json!(2), &json!(0)),
            "{typed}"
        );
    }

    #[test]
    fn the_bake_refuses_a_text_over_a_text_out_of_its_svg_or_over_a_note_and_passes_a_clean_page() {
        let real = Runner::python(Path::new("runtime/leaves_py/bake.py"));
        // the page's box (.pg) as every leaf page has one: the width check refuses a page without it
        let page = |body: &str| {
            format!("<!doctype html><meta charset=\"utf-8\"><body style=\"margin:0\"><div class=\"pg\">{body}</div></body>")
        };
        let svg = |texts: &str| {
            format!("<svg width=\"400\" height=\"200\" data-layer=\"map\">{texts}</svg>")
        };
        let clean = page(&svg("<text x=\"20\" y=\"40\" font-size=\"14\">德国</text><text x=\"20\" y=\"120\" font-size=\"14\">法国</text>"));
        bake(&real, &clean, "", 1440).unwrap();
        let cases = [
            (svg("<text x=\"20\" y=\"40\" font-size=\"14\">德国</text><text x=\"24\" y=\"42\" font-size=\"14\">法国</text>"), "overlap svg0: 德国 | 法国"),
            (svg("<text x=\"380\" y=\"40\" font-size=\"14\">德国德国</text>"), "clip svg0: 德国德国"),
            (
                "<div data-layer=\"callouts\"><div class=\"rc\" style=\"position:absolute;left:10px;top:10px\">德国</div>\
                 <div class=\"rc\" style=\"position:absolute;left:14px;top:12px\">法国</div></div>"
                    .to_string(),
                "callouts × callouts: 德国 | 法国",
            ),
        ];
        for (body, why) in cases {
            let got = bake(&real, &page(&body), "", 1440).err().unwrap();
            assert!(
                got.contains("layout finding") && got.contains(why),
                "{why}: {got}"
            );
        }
    }

    /// The line rule: the base map's lines are background, and a text may sit on its own line (data-on = data-line), in the
    /// svg check and in the layer check alike; a text on any other line, or on a box edge (the base map's too), is a finding.
    #[test]
    fn the_bake_lets_a_text_cross_the_base_map_and_its_own_line_only() {
        let real = Runner::python(Path::new("runtime/leaves_py/bake.py"));
        let page = |body: &str| {
            format!("<!doctype html><meta charset=\"utf-8\"><body style=\"margin:0\"><div class=\"pg\"><svg width=\"400\" height=\"200\">{body}</svg></div></body>")
        };
        let line = |layer: &str, id: &str| {
            format!("<g data-layer=\"{layer}\"><path data-line=\"{id}\" d=\"M0,35 L400,35\" stroke=\"#c33\" stroke-width=\"1\" fill=\"none\"/></g>")
        };
        let text = |layer: &str, on: &str| {
            format!("<g data-layer=\"{layer}\"><text data-on=\"{on}\" x=\"20\" y=\"40\" font-size=\"14\">德国</text></g>")
        };
        let sea = |layer: &str| {
            format!("<g data-layer=\"{layer}\"><rect x=\"30\" y=\"0\" width=\"100\" height=\"35\" fill=\"#dde\"/></g>")
        };
        // too pale for the svg check, still a line to the layer check, which reports each text and layer pair once
        let pale = "<g data-layer=\"map.flows\"><path data-line=\"flow:FR\" d=\"M0,33 L400,33\" stroke=\"#fafafa\" stroke-width=\"1\" fill=\"none\"/></g>";
        for body in [
            line("map.base", "") + &text("map.labels", ""),
            line("map.flows", "flow:DE") + &text("map.flows", "flow:DE"),
        ] {
            bake(&real, &page(&body), "", 1440).unwrap();
        }
        let cases = [
            (
                line("map.flows", "flow:FR") + &text("map.flows", "flow:DE"),
                "line: svg0: 德国 x path (map.flows)",
            ),
            (
                line("map.flows", "flow:DE") + &text("map.labels", ""),
                "line: svg0: 德国 x path (map.flows)",
            ),
            (
                line("map.routes", "") + &text("map.labels", ""),
                "layers: map.labels × map.routes line: 德国",
            ),
            (
                sea("map") + &text("map.labels", ""),
                "line: svg0: 德国 x rect (map edge)",
            ),
            (
                sea("map.base") + &text("map.labels", ""),
                "line: svg0: 德国 x rect (map.base edge)",
            ),
            (
                pale.to_string() + &text("map.flows", "flow:DE"),
                "layers: map.flows × map.flows line: 德国",
            ),
            (
                pale.to_string() + &line("map.flows", "flow:DE") + &text("map.flows", "flow:DE"),
                "layers: map.flows × map.flows line: 德国",
            ),
        ];
        for (body, why) in cases {
            let got = bake(&real, &page(&body), "", 1440).err().unwrap();
            assert!(
                got.contains("layout finding") && got.contains(why),
                "{why}: {got}"
            );
        }
    }

    /// Measures one bake of a whole page (BAKE_PAGE=<html>; run with --ignored): seconds and the check's script finding.
    #[test]
    #[ignore]
    fn bake_a_stored_page() {
        let html = std::fs::read_to_string(std::env::var("BAKE_PAGE").unwrap()).unwrap();
        let ready = crate::next_ledger::READY_JS;
        let script = "the page holds a script that is not the renderer's".to_string();
        let as_is = crate::next_ledger::check_numbers(&html, &Default::default(), &[]);
        let baked = bake(
            &Runner::python(Path::new("runtime/leaves_py/bake.py")),
            &html,
            ready,
            1440,
        )
        .unwrap();
        let after = crate::next_ledger::check_numbers(&baked.html, &Default::default(), &[]);
        println!(
            "bake ms {} | script finding before {} after {} | findings before {} after {}",
            baked.ms,
            as_is.contains(&script),
            after.contains(&script),
            as_is.len(),
            after.len()
        );
    }

    fn runners() -> [Runner; 2] {
        [
            Runner::node(Path::new("fixtures/next_leaf/echo.mjs")),
            Runner::python(Path::new("fixtures/next_leaf/echo.py")),
        ]
    }

    fn layer<'a>(node: &'a str, name: &'a str, knobs: Value) -> Layer<'a> {
        Layer {
            node,
            layer: name,
            rows: json!([]),
            knobs,
            reserve: false,
        }
    }

    fn text(src: &str, x: f64, y: f64) -> Value {
        json!({"src": src, "text": "德国", "x": x, "y": y, "size": 12, "anchor": "start"})
    }

    /// Draws `layers` on a 900×460 panel through every runner; each runner must give the same outcome.
    fn both(layers: &[Layer<'_>]) -> Vec<Result<(Panel, Vec<Record>), Refused>> {
        runners()
            .iter()
            .map(|r| draw(r, 900.0, 460.0, json!({"projection": "equalEarth"}), layers))
            .collect()
    }

    fn reasons(layers: &[Layer<'_>]) -> Vec<String> {
        let out: Vec<Vec<String>> = both(layers)
            .into_iter()
            .map(|r| {
                let (records, why) = r.unwrap_err();
                assert_eq!(records.last().unwrap().outcome, "refused");
                why
            })
            .collect();
        assert_eq!(out[0], out[1], "node and python differ");
        out[0].clone()
    }

    /// A layer that could not place some of what it was given is still taken: the panel keeps each item it named, with its
    /// layer and why, in the order the layers said them, svg and html layers alike; the records say drawn.
    #[test]
    fn a_layer_that_drops_some_items_is_drawn_and_the_panel_names_them() {
        let notes = layer(
            "echo",
            "notes",
            json!({"texts": [text("name:x/DE", 10.0, 30.0)],
                   "dropped": [{"id": "AT", "why": "no free place for the note"}, {"id": "note3", "why": "past label_count"}]}),
        );
        let legend = layer(
            "echo",
            "legend",
            json!({"html": "<div>图例</div>", "dropped": [{"id": "LU", "why": "no free place for the label"}]}),
        );
        for done in both(&[notes, legend]) {
            let (panel, records) = done.unwrap();
            assert_eq!(panel.svg.len(), 1);
            assert_eq!(
                records
                    .iter()
                    .map(|r| r.outcome.as_str())
                    .collect::<Vec<_>>(),
                ["drawn", "drawn"]
            );
            let named: Vec<(&str, &str, &str)> = panel
                .dropped
                .iter()
                .map(|d| (d.layer.as_str(), d.id.as_str(), d.why.as_str()))
                .collect();
            assert_eq!(
                named,
                [
                    ("notes", "AT", "no free place for the note"),
                    ("notes", "note3", "past label_count"),
                    ("legend", "LU", "no free place for the label")
                ]
            );
        }
    }

    /// The echo leaves (fixtures, one in Node and one in Python) print what their knobs say, so each check can be met head on.
    #[test]
    fn a_panel_takes_layers_bottom_first_and_passes_the_base_frame_up() {
        let base = layer(
            "echo",
            "base",
            json!({"frame": {"scale": 140}, "lines": [[[0, 50], [900, 50]]]}),
        );
        let label = layer(
            "echo",
            "notes",
            json!({"texts": [{"src": "name:x/RU", "text": "俄罗斯", "x": 10, "y": 30, "size": 12, "anchor": "start"}], "echo_frame": true}),
        );
        let layers = [base, label];
        for done in both(&layers) {
            let (panel, records) = done.unwrap();
            assert_eq!(panel.svg.len(), 2);
            assert_eq!(panel.frame, json!({"scale": 140}));
            // The second layer was handed the frame the base fixed.
            assert!(panel.svg[1].contains("scale"), "{}", panel.svg[1]);
            assert_eq!(
                records
                    .iter()
                    .map(|r| r.outcome.as_str())
                    .collect::<Vec<_>>(),
                ["drawn", "drawn"]
            );
            assert_eq!(
                panel.texts[0].bx,
                [10.0, 30.0 - 12.0 * 0.9, 46.0, 30.0 + 12.0 * 0.25]
            );
        }
    }

    /// The page line is sent the bytes Rust took and the page holds each as taken: once, where something is drawn, in the
    /// order taken, with nothing else drawn in its svg and only bare or layer-named groups around it; a root element may gain
    /// only its own data-layer. The echo page puts the
    /// svg layers (events under ring) in one svg and the legend after it, the first layer by name changed as page_alter says.
    #[test]
    fn the_page_holds_every_layer_as_rust_took_it() {
        // ring may hold events' bytes, so events is found only where ring's are not
        let page = |alter: Option<&str>, ring: &str| {
            runners()
                .iter()
                .map(|r| {
                    let events = layer("echo", "events", json!({"page_alter": alter}));
                    let ring = layer("echo", "ring", json!({"extra_svg": ring}));
                    let legend = layer("echo", "legend", json!({"html": "<div>图例</div>"}));
                    draw_page(r, 900.0, 460.0, json!({}), &[events, ring, legend])
                })
                .collect::<Vec<_>>()
        };
        let inner = r#"<g data-layer="events"></g>"#;
        for done in [
            page(None, ""),
            page(Some("own"), ""),
            page(Some("wrap"), ""),
            page(None, inner),
        ]
        .into_iter()
        .flatten()
        {
            let (panel, html, records) = done.unwrap();
            assert_eq!(
                panel
                    .layers
                    .iter()
                    .map(|(n, _, h)| (n.as_str(), *h))
                    .collect::<Vec<_>>(),
                [("events", false), ("ring", false), ("legend", true)]
            );
            assert!(html.contains("<div>图例</div>"), "{html}");
            assert_eq!(
                records
                    .last()
                    .map(|r| (r.layer.as_str(), r.outcome.as_str())),
                Some(("page", "drawn"))
            );
        }
        let lost = "page: the layer events is not on the page byte for byte as it was drawn";
        let hidden = "page: the layer events sits inside a comment, template, script, style or noscript, where nothing is drawn";
        let own = r#"of its own; past its layers an svg holds only <g>, </g> and <g data-layer="<a layer in it>">"#;
        let cases: [(&str, &str, &[&str]); 11] = [
            // changed in place: lost, and the changed group is no bare or layer-named group
            ("attr", "", &[lost, own]),
            ("other", "", &[lost, own]),
            // dropped, with its bytes still inside ring's
            ("drop", inner, &[lost]),
            // kept in a comment, a changed copy drawn in its place
            ("comment", "", &[hidden, own]),
            ("template", "", &[hidden, own]),
            // not taken, so its group names no layer in that svg
            ("twice", "", &["page: the layer events is on the page 2 times; it was drawn once", own]),
            // kept, and a changed copy drawn beside it
            ("extra", "", &["page: an svg draws \"<text>24%</text></g>\" of its own"]),
            // kept as is, inside a group that draws it elsewhere, hides it, or names a layer not in that svg
            ("moved", "", &[r#"page: an svg draws "<g transform=\"translate(400,0)\">" of its own"#]),
            ("hidden", "", &[r#"page: an svg draws "<g style=\"display:none\">" of its own"#]),
            ("stranger", "", &[r#"page: an svg draws "<g data-layer=\"zz\">" of its own"#]),
            (
                "reverse",
                "",
                &["page: the layers [\"events\", \"ring\"] are on the page as [\"ring\", \"events\"]; they keep the order they were drawn, bottom first"],
            ),
        ];
        for (alter, ring, want) in cases {
            for done in page(Some(alter), ring) {
                let (records, why) = done.unwrap_err();
                assert!(
                    why.len() == want.len() && why.iter().zip(want).all(|(w, s)| w.contains(s)),
                    "{alter}: {why:?}"
                );
                assert_eq!(records.last().unwrap().outcome, "refused");
            }
        }
    }

    /// A panel whose height is left to the child (0): before any layer the child says its size, no wider than given, and
    /// every text is checked against it; a size it cannot give refuses the panel before any layer is drawn.
    #[test]
    fn a_panel_left_to_the_child_is_checked_against_the_size_it_says() {
        let at = |y: f64, size: Value| {
            layer(
                "echo",
                "notes",
                json!({"texts": [text("name:x/DE", 10.0, y)], "size": size}),
            )
        };
        for r in runners() {
            let (_, records) =
                draw(&r, 900.0, 0.0, json!({}), &[at(30.0, json!([900, 460]))]).unwrap();
            let outcomes: Vec<_> = records
                .iter()
                .map(|r| (r.layer.as_str(), r.outcome.as_str()))
                .collect();
            assert_eq!(outcomes, [("size", "sized"), ("notes", "drawn")]);
            // Given a height, no size line is sent.
            let (_, records) =
                draw(&r, 900.0, 460.0, json!({}), &[at(30.0, json!([900, 40]))]).unwrap();
            assert_eq!(records.len(), 1);
        }
        let cases = [
            (at(60.0, json!([900, 40])), "is outside the panel 900x40"),
            (
                at(30.0, json!([1200, 460])),
                "size: the panel 1200 460 is no size within the width 900",
            ),
            (
                at(30.0, json!([900, 0])),
                "size: the panel 900 0 is no size",
            ),
            (
                at(30.0, json!(null)),
                "size: the panel null null is no size",
            ),
            (
                layer("echo", "notes", json!({"size_refused": ["size: no frame"]})),
                "size: no frame",
            ),
        ];
        for (l, want) in cases {
            let out: Vec<_> = runners()
                .iter()
                .map(|r| draw(r, 900.0, 0.0, json!({}), std::slice::from_ref(&l)))
                .collect();
            for done in out {
                let (records, why) = done.unwrap_err();
                assert!(why.iter().any(|w| w.contains(want)), "{want}: {why:?}");
                assert_eq!(records.last().unwrap().outcome, "refused");
            }
        }
    }

    /// st1 11-23: a word a story layer lays over its picture as html, inside the panel and over nothing, is taken.
    #[test]
    fn a_word_laid_over_a_picture_that_fits_is_taken() {
        for done in both(&[layer(
            "echo",
            "notes",
            json!({"words": [text("", 10.0, 30.0)]}),
        )]) {
            let (panel, _) = done.unwrap();
            assert!(panel
                .texts
                .iter()
                .any(|t| t.src == WORDS_OVER && t.text == "德国"));
        }
    }

    #[test]
    fn a_text_out_of_the_panel_on_a_line_over_a_text_with_no_src_or_no_place_is_refused() {
        let no_size = json!({"src": "name:x/DE", "text": "德国", "x": 10, "y": 30, "size": 0});
        let no_x = json!({"src": "name:x/DE", "text": "德国", "y": 30, "size": 12});
        let cases = [
            (
                json!({"texts": [text("name:x/DE", 890.0, 30.0)]}),
                "outside the panel",
            ),
            (json!({"texts": [text("", 10.0, 30.0)]}), "has no src"),
            // the words a story layer lays over its picture as html are checked as its texts are, with no src and no digit
            (
                json!({"words": [text("", 890.0, 30.0)]}),
                "outside the panel",
            ),
            (
                json!({"words": [text("", 10.0, 54.0)]}),
                "sits on a line of base",
            ),
            (
                json!({"texts": [text("name:x/DE", 100.0, 30.0)], "words": [text("", 110.0, 32.0)]}),
                "overlaps",
            ),
            (
                json!({"words": [json!({"text": "2030 年", "x": 10, "y": 30, "size": 12})]}),
                "holds a digit",
            ),
            (
                json!({"words": [json!({"text": " ", "x": 10, "y": 30, "size": 12})]}),
                "is empty",
            ),
            (
                json!({"texts": [text(WORDS_OVER, 10.0, 30.0)]}),
                "names itself a word laid over",
            ),
            (
                json!({"texts": [text("name:x/DE", 10.0, 54.0)]}),
                "sits on a line of base",
            ),
            (
                json!({"texts": [text("name:x/DE", 100.0, 30.0), text("name:x/FR", 110.0, 32.0)]}),
                "overlaps",
            ),
            (json!({"texts": [no_size]}), "has no size"),
            (json!({"texts": [no_x]}), "has no position"),
            // A text drawn but not reported, or reported but not drawn, would escape the checks.
            (
                json!({"texts": [], "extra_svg": "<text x=\"10\" y=\"54\">德国</text>"}),
                "the svg draws texts",
            ),
            (
                json!({"texts": [text("name:x/DE", 10.0, 30.0)], "extra_svg": "<g/>"}),
                "the svg draws texts",
            ),
            (json!({"dropped": ["卢森堡"]}), "names no id and why"),
            (json!({"dropped": [{"id": "LU"}]}), "names no id and why"),
            (
                json!({"dropped": [{"id": "LU", "why": "x"}, {"id": "LU", "why": "y"}]}),
                "dropped LU twice",
            ),
            (json!({"dropped": "LU"}), "is no list"),
            (
                json!({"frame": {"scale": 1}}),
                "only the base layer fixes the frame",
            ),
            (
                json!({"html": "<div>德国</div>", "texts": [text("name:x/DE", 10.0, 30.0)]}),
                "an html layer",
            ),
            (
                json!({"extra_svg": "<foreignObject width=\"90\" height=\"20\"><div>德国</div></foreignObject>"}),
                "which is not svg",
            ),
            (
                json!({"extra_svg": "<g><ForeignObject/></g>"}),
                "which is not svg",
            ),
            (
                json!({"extra_svg": "<g><div>德国</div></g>"}),
                "<div>, which is not svg",
            ),
            (
                json!({"extra_svg": "<svg:foreignObject/>"}),
                "which is not svg",
            ),
            (
                json!({"extra_svg": "<g onload=\"x()\"/>"}),
                "handler onload",
            ),
            (
                json!({"extra_svg": "<g href=\"https://e.x/a.svg#p\"/>"}),
                "points outside the page",
            ),
        ];
        for (knobs, why) in cases {
            let base = layer("echo", "base", json!({"lines": [[[0, 50], [900, 50]]]}));
            let got = reasons(&[base, layer("echo", "notes", knobs)]);
            assert!(got.iter().any(|r| r.contains(why)), "{why}: {got:?}");
        }
        // A later layer's line over an earlier layer's text is refused too.
        let notes = layer(
            "echo",
            "notes",
            json!({"texts": [text("name:x/DE", 10.0, 30.0)]}),
        );
        let flows = layer("echo", "flows", json!({"lines": [[[0, 27], [900, 27]]]}));
        assert!(reasons(&[notes, flows])[0].contains("a line runs over"));
    }

    #[test]
    fn a_turned_text_is_checked_as_drawn() {
        // "德国" at 12 px is 24×13.8; turned 90° about (100, 100) it stands from y 100 to 124, x 97 to 110.8.
        let turned = |x: f64| json!({"src": "name:x/DE", "text": "德国", "x": x, "y": 100, "size": 12, "anchor": "start", "rot": 90});
        let wide = layer("echo", "base", json!({"lines": [[[0, 120], [90, 120]]]}));
        let ok = layer("echo", "notes", json!({"texts": [turned(100.0)]}));
        for done in both(&[wide, ok]) {
            let (panel, _) = done.unwrap();
            let b = bounds(&panel.texts[0]);
            assert!(
                (b[1] - 100.0).abs() < 1e-9 && (b[3] - 124.0).abs() < 1e-9,
                "{b:?}"
            );
        }
        // Upright it would clear y 120; turned, it crosses the line at x 100–110.
        let line = layer("echo", "base", json!({"lines": [[[0, 120], [900, 120]]]}));
        let over = layer("echo", "notes", json!({"texts": [turned(100.0)]}));
        assert!(reasons(&[line, over])[0].contains("sits on a line"));
        // Two turned texts side by side 20 px apart do not touch; upright boxes 24 wide would.
        let pair = layer(
            "echo",
            "notes",
            json!({"texts": [turned(100.0), {"src": "name:x/FR", "text": "法国", "x": 120, "y": 100, "size": 12, "rot": 90}]}),
        );
        for done in both(&[pair]) {
            assert!(done.is_ok());
        }
        // A middle baseline centres the box on y.
        assert_eq!(
            text_box(0.0, 50.0, 10.0, "start", "middle", "德"),
            [0.0, 50.0 - 5.75, 10.0, 50.0 + 5.75]
        );
    }

    #[test]
    fn reservations_reach_every_layer_before_any_draws_and_html_layers_are_kept_apart() {
        let mut routes = layer(
            "echo",
            "routes",
            json!({"reserve_boxes": [[1, 2, 3, 4]], "reserve_lines": [{"pts": [[0, 0], [5, 5]], "own": "RU"}]}),
        );
        routes.reserve = true;
        let names = layer("echo", "names", json!({"echo_occ": true}));
        let callouts = layer(
            "echo",
            "callouts",
            json!({"html": "<div class=\"rc\">x</div>"}),
        );
        // routes reserves, then names draws below it and already sees routes' room.
        let layers = [names, routes, callouts];
        for done in both(&layers) {
            let (panel, records) = done.unwrap();
            assert_eq!(
                records
                    .iter()
                    .map(|r| (r.layer.as_str(), r.outcome.as_str()))
                    .collect::<Vec<_>>(),
                [
                    ("routes", "reserved"),
                    ("names", "drawn"),
                    ("routes", "drawn"),
                    ("callouts", "drawn")
                ]
            );
            assert!(
                panel.svg[0].contains("[1,2,3,4,&quot;routes&quot;]"),
                "{}",
                panel.svg[0]
            );
            assert!(
                panel.svg[0].contains("&quot;own&quot;:&quot;RU&quot;"),
                "{}",
                panel.svg[0]
            );
            assert_eq!(panel.html, ["<div class=\"rc\">x</div>"]);
            assert_eq!(panel.svg.len(), 2);
        }
    }

    #[test]
    fn the_leaf_registry_is_the_prototypes() {
        let t = leaves();
        let knobs: usize = t.nodes.values().map(|l| l.info.knobs.len()).sum();
        // ring.years and ring.months (the ring's window, read by layer 1) are two of them; the column page's bignums and the
        // bars' row, size and top came with it; the scmp page's notes and strip nodes, the strip's height, gap and months and
        // the big numbers' size, label lines and alignment with that, and their min, box width and cells a row after it; the
        // chart leaves over the column page's frame (section_head 8, rankbar 10 (its fold_over and fold_to came last), bubbles 20 with its label gap and spacing, leader
        // reach, land cost, nudge, circle gap, inset and the notes' other places (noted), three of them a list of codes), then
        // the map panel's leader notes (7: a note never sits over the land, so it has no land cost; two a list of codes, the
        // highlight and the focus laid out first), the
        // bars' measure (level or change), and the bubbles' key (3: its text size, reference circles and line width); the
        // sankey over the flow page's frame (11: its highlight a list of codes, its finding auto or none), and the 100% stacked
        // bars (9: its highlight a list of codes), the line leaf (8: its highlight one code), the rank lines (10: its highlight
        // one code), the dumbbell (7: its highlight one code), the waterfall (7: its highlight one code), the waffle (7: its
        // highlight one code), the stacked area (5: its highlight one code), and the page-story leaves last (gap axis 7, winners and
        // losers 6, event chain 9, target path 7, pair bars 8, thesis claims 9, risk notes 6, small multiples 12 with its ticks and end mark, member map and the story layout 15 between them, change dots 7, rank slope 7 and tile map 6, then unit grid, glyph row and dot strip last; then nested circles 6, rank steps 8, scatter diag 7 and change diverge 6, and tile map's steps 1; then slope open 9, dumbbell open 9, tier map open 9 and ladder open 9)
        // and 2 more for the one focal point: accent_n of the big numbers and of the thesis claims, and 20 for the single column
        // (change dots 6: end notes, highlight one, legend example, note width, ring when close, row guides; member map 5: callout ends, classes,
        // legend first, marker radius, small marker; pair bars 4: axis max, bracket min, end bracket, pair by; rankbar 5: bar scale, class cuts,
        // cut labels, cut lines, end notes), and the whole as one 100% bar for the composition's story (part_whole 9), and the
        // total block's columns (total_columns 8: bar width, gap, height, size, big size, end bold, break ratio, max bars), and 1 for the
        // column's big-number block (num_block: on or off, default on), the gap ribbon of the short story page (gap_ribbon 7: text size,
        // chart name size, width, plot height, the two line widths and the tint's opacity), 7 for nest_area, the nested squares or circles
        // of the story pages (size, title size, width, shape, largest side, accent one, ratio size), and 1 more for the unit grid's pair
        // of grids (pair_gap), and 1 for glyph row's align (start, center or spread across the board)
        assert_eq!((t.nodes.len(), knobs), (70, 456));
        let reserve: Vec<_> = t
            .nodes
            .iter()
            .filter(|(_, l)| l.reserve)
            .map(|(n, _)| n.as_str())
            .collect();
        assert_eq!(reserve, ["flows", "labels", "routes"]);
        let legacy: Vec<_> = t
            .legacy
            .iter()
            .map(|(n, at)| (n.as_str(), at.join(".")))
            .collect();
        assert_eq!(
            legacy,
            [("base", "data".to_string()), ("frame", String::new())]
        );
        for l in t.nodes.values() {
            assert_eq!(crate::next_nodes::check_info(l.info), Vec::<String>::new());
        }
        assert!(
            Layer::registered("routes", "routes", json!([]), json!({})).is_ok_and(|l| l.reserve)
        );
        assert!(Layer::registered("base", "base", json!([]), json!({})).is_ok_and(|l| !l.reserve));
        assert!(Layer::registered("pie", "pie", json!([]), json!({}))
            .is_err_and(|e| e[0].contains("no leaf or composite node pie")));
        let groups: Vec<_> = t.groups.keys().map(String::as_str).collect();
        assert_eq!(
            groups,
            [
                "block_ranks",
                "change",
                "change_bars",
                "charts",
                "column",
                "composition",
                "composition_steps",
                "composition_story",
                "flow",
                "map",
                "one_line",
                "page_named",
                "page_short3",
                "page_story",
                "ranked_bars",
                "ring",
                "scmp",
                "total_columns"
            ]
        );
        assert_eq!(t.groups["composition"], t.groups["column"]);
        assert_eq!(t.groups["scmp"], ["map", "strip", "bignums", "notes"]);
        assert_eq!(
            t.groups["column"],
            [
                "bignums",
                "bars",
                "section_head",
                "rankbar",
                "bubbles",
                "bubble_key",
                "leader_notes",
                "sankey",
                "stacked100",
                "line",
                "rank_lines",
                "dumbbell",
                "waterfall",
                "waffle",
                "stacked_area",
                "gap_axis",
                "winners_losers",
                "event_chain",
                "target_path",
                "pair_bars",
                "thesis_claims",
                "risk_notes",
                "small_multiples",
                "member_map",
                "change_dots",
                "rank_slope",
                "tile_map",
                "unit_grid",
                "glyph_row",
                "dot_strip",
                "nested_circles",
                "rank_steps",
                "scatter_diag",
                "change_diverge",
                "slope_open",
                "dumbbell_open",
                "tier_map_open",
                "ladder_open",
                "total_columns"
            ]
        );
        // a change page is a column page whose bars are the places' change (bars.measure); a flow page one whose main layer
        // is the sankey (run.py MAIN)
        assert_eq!(t.groups["change"], t.groups["column"]);
        assert_eq!(t.groups["flow"], t.groups["column"]);
        assert!(matches!(
            t.nodes["bubbles"]
                .info
                .knobs
                .iter()
                .find(|k| k.name == "projection")
                .map(|k| k.kind),
            Some(Kind::Pick {
                default: "equal_earth",
                options: ["equal_earth", "equirect", "view"]
            })
        ));
        assert!(matches!(
            t.nodes["rankbar"]
                .info
                .knobs
                .iter()
                .find(|k| k.name == "highlight_row")
                .map(|k| k.kind),
            Some(Kind::Codes { default: "" })
        ));
        assert_eq!(
            t.groups["ring"],
            ["map", "ring", "events", "callouts", "legend", "inset"]
        );
        // a composite reserves no room itself, though one of its layers' leaves does
        assert!(Layer::registered("map", "routes", json!([]), json!({})).is_ok_and(|l| !l.reserve));
        assert!(Layer::registered("charts", "bars", json!([]), json!({})).is_ok_and(|l| !l.reserve));
    }

    #[test]
    fn a_page_knob_off_the_registry_is_refused() {
        // The words the prototype's pages set are the registry's (page_knobs.json): base.member #efebe4, base.land #ecebe5.
        let ok = json!({"r": 300, "style": {"names": {"font": "serif"}, "labels": {"fit": "free"}, "edge": {"join": 60}, "rankbar": {"highlight_row": "DE,EL"}},
            "data": {"member": "#efebe4", "land": "#ecebe5", "bw": 0.6}});
        assert_eq!(check_style(&ok), Vec::<String>::new());
        for (style, why) in [
            (
                json!({"style": {"edge": {"join": 61}}}),
                "style.edge.join: 61 is not 0..120 step 2; e.g. 0",
            ),
            (
                json!({"style": {"names": {"font": "comic"}}}),
                "style.names.font: comic is not one of",
            ),
            (
                json!({"style": {"names": {"glow": 1}}}),
                "names has no knob glow",
            ),
            (
                json!({"style": {"pie": {"r": 1}}}),
                "no leaf node pie takes knobs",
            ),
            (
                json!({"style": {"edge": {"join": true}}}),
                "neither a number nor a word",
            ),
            (
                json!({"style": {"rankbar": {"highlight_row": "DE\"/><script>"}}}),
                "is not a comma list of codes",
            ),
            (
                json!({"r": 999}),
                "r (read by frame): 999 is not 160..400 step 5",
            ),
            (
                json!({"data": {"member": "#000000"}}),
                "data.member (read by base): #000000 is not one of",
            ),
            (
                json!({"data": {"bw": 2.5}}),
                "data.bw (read by base): 2.5 is not",
            ),
            (json!({"style": []}), "not a table of nodes"),
        ] {
            let got = check_style(&style);
            assert!(got.iter().any(|g| g.contains(why)), "{why}: {got:?}");
        }
        let knobs = json!({"spec": {"hero": {"style": {"edge": {"join": 61}}}}});
        assert!(Layer::registered("edge", "map.edge", json!([]), knobs)
            .is_err_and(|e| e[0].starts_with("map.edge: style.edge.join")));
    }

    /// For the gates: the knob values of a stored request (`LEAF_REQ`, as the gate scripts dump it) against the registry.
    #[test]
    #[ignore]
    fn knob_values_of_a_stored_request() {
        let req: Value = serde_json::from_str(
            &std::fs::read_to_string(std::env::var("LEAF_REQ").expect("LEAF_REQ")).unwrap(),
        )
        .unwrap();
        let bad = check_style(&req["knobs"]["spec"]["hero"]);
        println!("knobcheck refused {}: {bad:?}", bad.len());
        assert!(bad.is_empty());
    }

    #[test]
    fn an_svg_layer_holds_svg_only() {
        // What the prototype's two pages draw passes, comments and inner references included.
        let plain = "<defs><clipPath id=\"c\"><rect width=\"9\" height=\"9\"/></clipPath><filter id=\"h\">\
            <feGaussianBlur stdDeviation=\"2\"/></filter></defs><!-- <div> --><g clip-path=\"url(#c)\">\
            <path d=\"M0 0L9 9\"/><text x='1' y=2>a &lt; b<tspan>c</tspan></text><path xlink:href=\"#c\"/></g>";
        assert_eq!(svg_markup(plain), None);
        assert!(read("<html><body><!--><b>44</b>--></body></html>")
            .is_err_and(|e| e.contains("ends early")));
        for (bad, why) in [
            ("<g><B>德国</B></g>", "<B>, which is not svg"),
            (
                "<font color=\"red\">德国</font>",
                "<font>, which is not svg",
            ),
            ("<feImage href=\"#a\"/>", "<feImage>, which is not svg"),
            ("<image href=\"a.png\"/>", "which is not svg"),
            ("<a><text>x</text></a>", "which is not svg"),
            ("<rect ONCLICK='x()'/>", "handler onclick"),
            (
                "<path xlink:href=\"other.svg#p\"/>",
                "points outside the page",
            ),
            ("<use href=\"#c\"/>", "<use>, which is not svg"),
            (
                "<g><textPath>x</textPath></g>",
                "<textPath>, which is not svg",
            ),
            ("<text x=\"1\" y=\"2\"><![CDATA[44%]]></text>", "CDATA"),
            ("<!--><text>44</text>-->", "ends early"),
            ("<!-- a --!><text>44</text><!-- -->", "ends early"),
            ("<!-- a -->b<div/>", "<div>, which is not svg"),
            ("<path href=\"#a", ""),
        ] {
            let got = svg_markup(bad);
            assert!(
                why.is_empty() || got.as_deref().is_some_and(|g| g.contains(why)),
                "{bad}: {got:?}"
            );
        }
    }

    /// For the gates: every `.svg` in `LEAF_SVG_DIR` (the svg layers a run of the leaves drew) through the svg check;
    /// prints one line per refused file and the count.
    #[test]
    #[ignore]
    fn svg_layers_in_a_dir_hold_svg_only() {
        let dir = std::env::var("LEAF_SVG_DIR").expect("LEAF_SVG_DIR");
        let (mut seen, mut bad) = (0, 0);
        for e in std::fs::read_dir(dir).unwrap() {
            let p = e.unwrap().path();
            if p.extension().is_some_and(|x| x == "svg") {
                seen += 1;
                if let Some(why) = svg_markup(&std::fs::read_to_string(&p).unwrap()) {
                    bad += 1;
                    println!("svgcheck refused {}: {why}", p.display());
                }
            }
        }
        println!("svgcheck files {seen} refused {bad}");
        assert!(seen > 0 && bad == 0);
    }

    #[test]
    fn the_drawn_texts_are_read_from_the_fragment() {
        assert_eq!(
            drawn_texts(
                "<g><text data-src=\"a\" x=\"1\">德&amp;国</text><text>净<tspan data-src=\"v/1\">155</tspan> 亿<tspan data-src=\"v/2\">3</tspan></text><text x=\"2\">缺</text></g>"
            ),
            [
                ("a".to_string(), "德&国".to_string()),
                ("v/1+v/2".to_string(), "净155 亿3".to_string()),
                (String::new(), "缺".to_string()),
            ]
        );
    }

    /// A leaf that prints a row's raw value gets through the bridge (its texts are marked and placed) but not the page: the
    /// number check reads the page back against the ledger.
    #[test]
    fn a_raw_row_value_a_leaf_prints_is_refused_by_the_page_check() {
        use crate::next_ledger::{check_numbers, Ledger, Num, READY_JS};
        let src = "series:nrg_ti_gasm/M.DE:2024-01:OBS_VALUE";
        let mut ledger = Ledger::default();
        ledger.num(
            "tspan",
            "n",
            &Num {
                src: src.into(),
                value: 1234.5678,
                text: "1234.6".into(),
            },
        );
        let ledger = ledger.finish().unwrap();
        let printed = |src: &str, text: &str, x: f64| json!({"src": src, "text": text, "x": x, "y": 30, "size": 12, "anchor": "start"});
        let notes = layer(
            "echo",
            "notes",
            json!({"texts": [
                printed(src, "1234.6", 10.0),
                printed(src, "1234.5678", 200.0),
                printed("series:nrg_ti_gasm/M.DE:2023-12:OBS_VALUE", "1180.2", 400.0),
            ]}),
        );
        let callouts = layer(
            "echo",
            "callouts",
            json!({"html": "<div class=\"rc\">1234.5678</div>"}),
        );
        for done in both(&[notes, callouts]) {
            let (panel, _) = done.unwrap();
            let page = format!(
                "<!doctype html><html><body><svg>{}</svg>{}<script>{READY_JS}</script></body></html>",
                panel.svg.join(""),
                panel.html.join("")
            );
            let off = check_numbers(&page, &ledger, &[]);
            assert_eq!(off.len(), 3, "{off:?}");
            assert!(off[0].contains("prints \"1234.5678\", its ledger entry is \"1234.6\""));
            assert!(off[1].contains("2023-12:OBS_VALUE is not in the ledger"));
            assert!(
                off[2].contains("the digits 1234.5678 in \"1234.5678\" come from no ledger entry")
            );
        }
    }

    #[test]
    fn a_leaf_that_refuses_hangs_or_dies_stops_the_panel() {
        let refusal = layer(
            "echo",
            "a",
            json!({"refused": ["width_max: 40 is not 1..30; e.g. 18"]}),
        );
        assert_eq!(reasons(&[refusal]), ["width_max: 40 is not 1..30; e.g. 18"]);
        for done in both(&[layer("echo", "a", json!({"hang": true}))]) {
            let (records, why) = done.unwrap_err();
            assert!(why[0].contains("no reply in"), "{why:?}");
            assert!(records[0].ms >= LAYER_DEADLINE.as_millis());
        }
        assert!(
            reasons(&[layer("echo", "a", json!({"exit": true}))])[0].contains("the leaf exited")
        );
        let missing = Runner {
            program: "no-such-leaf-runner".into(),
            args: vec![],
        };
        let (_, why) = draw(
            &missing,
            900.0,
            460.0,
            Value::Null,
            &[layer("echo", "a", json!({}))],
        )
        .unwrap_err();
        assert!(why[0].contains("did not start"), "{why:?}");
    }

    #[test]
    fn the_whole_page_check_reads_the_baked_page_and_skips_nothing() {
        use crate::next_facts::leaf_ledger;
        use crate::next_ledger::READY_JS;
        let mo = |t: &str| Row {
            src: format!("series:mo/X:{t}:v"),
            table: "mo".into(),
            dims: BTreeMap::new(),
            time: t.into(),
            value: 1.0,
        };
        let rows = [mo("2021-01"), mo("2021-02"), mo("2022-01")];
        let spec = Spec {
            facts: Vec::new(),
            fmts: json!({}),
            members: None,
            asked_places: None,
            basis: None,
        };
        let ledger = leaf_ledger(&spec, &rows, &[]).unwrap();
        let m = |src: &str| {
            format!(
                "<span data-src=\"period:mo:{src}\">{}</span>",
                ledger[&format!("period:mo:{src}")]
            )
        };
        let page = |body: &str| {
            format!("<!doctype html><html><body><p>{body}</p><footer>欧盟统计局 <span data-ref=\"\">MIGR_ASYAPPCTZM</span></footer><script>{READY_JS}</script></body></html>")
        };
        let refs = ["MIGR_ASYAPPCTZM".to_string()];
        let check = |html: &str| check_leaf_page(html, &ledger, &refs, "", &spec, &rows, &[]);
        let one_key = page(&format!("从 {} 年 {} 月起", m("2021-01.y"), m("2021-01.m")));
        assert_eq!(check(&one_key), Vec::<String>::new());
        // C2: a data-ref passes only when it equals one of the request's table ids: a World Bank id followed by "。" does,
        // a bare year in a data-ref does not
        let wb = ["AG.LND.AGRI.K2".to_string()];
        let wb_page = one_key.replace("MIGR_ASYAPPCTZM</span>", "AG.LND.AGRI.K2</span>。");
        assert_eq!(
            check_leaf_page(&wb_page, &ledger, &wb, "", &spec, &rows, &[]),
            Vec::<String>::new()
        );
        let year = one_key.replace("MIGR_ASYAPPCTZM</span>", "2022</span>");
        assert!(!check(&year).is_empty(), "a data-ref 2022 passed");
        // a year and a month from two keys, each a true entry alone
        let two_keys = page(&format!("从 {} 年 {} 月起", m("2022-01.y"), m("2021-02.m")));
        assert_eq!(check(&two_keys).len(), 2, "{:?}", check(&two_keys));
        assert!(check(&two_keys)[0].starts_with("period:mo:2022-01.y: printed beside"));
        let alone = page(&format!("{} 年", m("2021-01.y")));
        assert_eq!(check(&alone).len(), 1, "{:?}", check(&alone));
        // a {key} the page's script builds at run time is only on the baked page; a ${...} refuses as well
        for (left, key) in [
            ("<p>{zz}</p>", "{zz}"),
            (
                "<style>.a::after{content:\"{sy23_share}\"}</style>",
                "{sy23_share}",
            ),
            ("<script>var a=\"{k.n}\";</script>", "{k.n}"),
            ("<p>US${gdp}</p>", "{gdp}"),
            ("<p>${k.n}</p>", "{k.n}"),
        ] {
            let html = page(&format!(
                "{}{left}",
                m("2021-01.y") + " 年 " + &m("2021-01.m")
            ));
            assert!(
                check(&html).contains(&format!("page: the page still holds the placeholder {key}")),
                "{left}: {:?}",
                check(&html)
            );
        }
        assert_eq!(
            placeholders("<script>`${a}`; x={a:1}; y={ }</script>"),
            ["{a}"]
        );
        assert!(placeholders(READY_JS).is_empty());
        // a table id the request does not name, and an entry the rows do not give
        let off = check(&page("").replace("MIGR_ASYAPPCTZM", "MIGR_ASYAPPCTZA"));
        assert_eq!(off.len(), 1, "{off:?}");
        let mut bent = ledger.clone();
        bent.insert("period:mo:2021-03.m".into(), "3".into());
        assert_eq!(
            check_leaf_page(&page(""), &bent, &refs, "", &spec, &rows, &[]),
            ["period:mo:2021-03.m: no row of mo is in that month"]
        );
    }

    /// The whole-page check on one stored page (LEAF_REQ, LEAF_PAGE; its refs from next_facts::leaf_refs over the spec's tables; run with
    /// --ignored), for the gate that checks the dev questions' leaf pages with the ledger layer 1 gives.
    #[test]
    #[ignore]
    fn leaf_page_check_for_a_stored_page() {
        use crate::next_facts::{compute, leaf_ledger, stored_request};
        let req: Value = serde_json::from_str(
            &std::fs::read_to_string(std::env::var("LEAF_REQ").unwrap()).unwrap(),
        )
        .unwrap();
        let html = std::fs::read_to_string(std::env::var("LEAF_PAGE").unwrap()).unwrap();
        let refs = crate::next_facts::leaf_refs(&req["knobs"]["spec"]["tables"]).unwrap();
        let (spec, rows, _) = stored_request(&req);
        let facts = compute(&spec, &rows).unwrap();
        let ledger = leaf_ledger(&spec, &rows, &facts).unwrap();
        let off = match std::env::var("BAKE_OUT") {
            Err(_) => check_leaf_page(&html, &ledger, &refs, "", &spec, &rows, &facts),
            Ok(out) => {
                let python = Runner::python(Path::new("runtime/leaves_py/bake.py"));
                match bake_leaf_page(&python, &html, &ledger, &refs, "", (&spec, &rows, &facts)) {
                    Ok(baked) => {
                        std::fs::write(&out, &baked.html).unwrap();
                        println!(
                            "baked ms {} scripts {}",
                            baked.ms,
                            baked.html.matches("<script").count()
                        );
                        Vec::new()
                    }
                    Err(off) => off,
                }
            }
        };
        println!("findings {}", off.len());
        for f in off {
            println!("finding {f}");
        }
    }

    /// The members a page leaves out for the first or the last n (basis.cut) hold only when each is a member, not drawn,
    /// with one row at the basis year whose value is no better than any drawn: for the first n no higher than the lowest
    /// drawn (a tie allowed), for the last n no lower than the highest drawn. Two place dimensions (iso3 country, geo).
    #[test]
    fn a_cut_member_holds_only_with_a_value_no_better_than_any_drawn() {
        for dim in ["country", "geo"] {
            let rows: Vec<Row> = [("A", 9.0), ("B", 7.0), ("C", 5.0), ("D", 3.0), ("E", 3.0)]
                .iter()
                .map(|(c, v)| place_row(dim, c, "2024", *v))
                .collect();
            let basis = |cut: &[&str], low: bool| crate::next_facts::Basis {
                year: "2024".into(),
                table: "t".into(),
                members: ["A", "B", "C", "D", "E"].map(String::from).to_vec(),
                cut: Some(crate::next_facts::BasisCut {
                    codes: cut.iter().map(|c| c.to_string()).collect(),
                    low,
                }),
                ..Default::default()
            };
            let said = |drawn: &[&str], cut: &[&str], low: bool| {
                let b = basis(cut, low);
                let drawn: Vec<String> = drawn.iter().map(|c| c.to_string()).collect();
                cut_said(&b, b.cut.as_ref().unwrap(), &drawn, dim, &rows)
            };
            // the first two, the last two: the cut is no better (D and E tie at 3, and a tie holds)
            assert_eq!(
                said(&["A", "B"], &["C", "D", "E"], false),
                Vec::<String>::new(),
                "{dim}"
            );
            assert_eq!(
                said(&["D", "E"], &["A", "B", "C"], true),
                Vec::<String>::new(),
                "{dim}"
            );
            assert_eq!(
                said(&["A", "B", "C", "D"], &["E"], false),
                Vec::<String>::new(),
                "{dim}"
            );
            // a cut member better than a drawn one, from either end
            let top = said(&["A", "C"], &["B", "D", "E"], false);
            assert!(
                top.iter().any(|w| w.contains("leaves out B at 7")),
                "{dim}: {top:?}"
            );
            let low = said(&["C", "D"], &["A", "B", "E"], true);
            assert!(
                low.iter().any(|w| w.contains("leaves out E at 3")),
                "{dim}: {low:?}"
            );
            let low = said(&["B", "D"], &["A", "C", "E"], true);
            assert!(
                low.iter().any(|w| w.contains("leaves out C at 5")),
                "{dim}: {low:?}"
            );
            // no member, drawn as well, no row, and an empty cut
            let odd = said(&["A", "B"], &["Z", "B"], false);
            for want in [
                "leaves out Z, no member",
                "leaves out B and draws it",
                "Z has 0 rows",
            ] {
                assert!(
                    odd.iter().any(|w| w.contains(want)),
                    "{dim}: {want} in {odd:?}"
                );
            }
            assert!(
                said(&["A"], &[], false)
                    .iter()
                    .any(|w| w.contains("cuts no member")),
                "{dim}"
            );
        }
    }

    /// One request row of table t: its place in `dim`, its year and value.
    fn place_row(dim: &str, code: &str, time: &str, value: f64) -> Row {
        Row {
            src: format!("series:t/{code}:{time}:OBS_VALUE"),
            table: "t".into(),
            dims: [
                (dim.to_string(), code.to_string()),
                ("unit".to_string(), "PC".to_string()),
            ]
            .into(),
            time: time.into(),
            value,
        }
    }

    /// A fact as compute writes it, reading `reads`.
    fn read_fact(key: &str, op: &str, reads: &[String]) -> Fact {
        Fact {
            key: key.into(),
            op: op.into(),
            v: 1.0,
            t: None,
            n: None,
            who: Vec::new(),
            fmt: "pc".into(),
            reads: reads.to_vec(),
            exact: None,
        }
    }

    /// A named country whose rows sit under a member's code (a partner CN_X_HK for China) is asked by that code, as the
    /// fill writes it: the page printing that row's value passes; the same page asked by the country's own code is refused,
    /// so the fill's code is what the check reads (review 11-09).
    #[test]
    fn a_named_country_under_a_member_code_is_answered_by_that_code() {
        use crate::next_facts::AskedPlaces;
        let rows = vec![
            place_row("partner", "RU", "2024", 5.0),
            place_row("partner", "CN_X_HK", "2024", 9.0),
        ];
        let facts = vec![
            read_fact("val.RU", "value", &[rows[0].src.clone()]),
            read_fact("val.CN_X_HK", "value", &[rows[1].src.clone()]),
        ];
        let asked = |code: &str| AskedPlaces {
            asked: vec!["RU".into(), code.into()],
            missing: Vec::new(),
            words: "{missing}无数据".into(),
            join: "、".into(),
            dims: vec!["partner".into()],
            year: "2024".into(),
            unread: None,
        };
        let spec_of = |a: AskedPlaces| Spec {
            facts: Vec::new(),
            fmts: json!({}),
            members: None,
            asked_places: Some(a),
            basis: None,
        };
        let html = r#"<html><body><span data-src="fact:val.RU.n">5</span><span data-src="fact:val.CN_X_HK.n">9</span></body></html>"#;
        assert_eq!(
            places_answered(
                html,
                &BTreeMap::new(),
                &spec_of(asked("CN_X_HK")),
                &rows,
                &facts
            ),
            Vec::<String>::new()
        );
        let off = places_answered(html, &BTreeMap::new(), &spec_of(asked("CN")), &rows, &facts);
        assert!(off.iter().any(|f| f.contains("names CN")), "{off:?}");
    }

    /// The countries a question names on their own (owner 11-06 design), on two data shapes: a column page of one year
    /// (Eurostat iso2 by geo, each bar's value a fact reading its row, Italy with no row at 2024 but one at 2020) and a
    /// change page (World Bank iso3 by country, each change a fact of two facts, Korea with no row; plus a hub row, whose
    /// fixed geo is the place). One missing place named on the unit line by its name row passes; the name left out, another
    /// name in its place, "no data" said of a place with a row, a place with a row dropped from the page, a place answered
    /// only by a count over every place, and a request that does not read are each refused; a request naming none asks
    /// nothing.
    #[test]
    fn a_named_country_is_printed_from_its_rows_or_named_as_having_no_data() {
        use crate::next_facts::AskedPlaces;
        use crate::next_ledger::name_src;
        let span = |src: &str, text: &str| format!(r#"<span data-src="{src}">{text}</span>"#);
        // shape 1: a column page by geo
        let rows1 = vec![
            place_row("geo", "DE", "2024", 20.0),
            place_row("geo", "FR", "2024", 30.0),
            place_row("geo", "IT", "2020", 10.0),
        ];
        let facts1 = vec![
            read_fact("val.DE", "value", &[rows1[0].src.clone()]),
            read_fact("val.FR", "value", &[rows1[1].src.clone()]),
            read_fact("drawn", "n", &[rows1[0].src.clone(), rows1[1].src.clone()]),
        ];
        let asked1 = AskedPlaces {
            asked: vec!["DE".into(), "FR".into(), "IT".into()],
            missing: vec!["IT".into()],
            words: "{missing}无数据".into(),
            join: "、".into(),
            dims: vec!["geo".into()],
            year: "2024".into(),
            unread: None,
        };
        let ledger1: BTreeMap<String, String> = [
            (name_src("IT"), "意大利".to_string()),
            (name_src("DE"), "德国".to_string()),
        ]
        .into();
        let bars1 = format!(
            "{}{}",
            span("fact:val.DE.n", "20"),
            span("fact:val.FR.n", "30")
        );
        let page1 = |bars: &str, line: &str| {
            format!(r#"<html><body><div class="hu">单位：%；{line}</div>{bars}</body></html>"#)
        };
        let said1 = format!("{}无数据", span(&name_src("IT"), "意大利"));
        // shape 2: a change page by World Bank country, and a hub row whose geo is fixed
        let rows2 = vec![
            place_row("country", "CHN", "2025", 14.0),
            place_row("country", "CHN", "2016", 10.0),
            place_row("country", "JPN", "2025", 29.0),
            place_row("country", "JPN", "2016", 26.0),
        ];
        let facts2 = vec![
            read_fact("val1.CHN", "value", &[rows2[0].src.clone()]),
            read_fact("val0.CHN", "value", &[rows2[1].src.clone()]),
            read_fact("val1.JPN", "value", &[rows2[2].src.clone()]),
            read_fact("val0.JPN", "value", &[rows2[3].src.clone()]),
            read_fact(
                "chg.CHN",
                "minus",
                &["fact:val1.CHN".to_string(), "fact:val0.CHN".to_string()],
            ),
            read_fact(
                "chg.JPN",
                "minus",
                &["fact:val1.JPN".to_string(), "fact:val0.JPN".to_string()],
            ),
        ];
        let asked2 = AskedPlaces {
            asked: vec!["CHN".into(), "JPN".into(), "KOR".into()],
            missing: vec!["KOR".into()],
            words: "{missing}无数据".into(),
            join: "、".into(),
            dims: vec!["country".into()],
            year: "2025".into(),
            unread: None,
        };
        let ledger2: BTreeMap<String, String> = [(name_src("KOR"), "韩国".to_string())].into();
        let bars2 = format!(
            "{}{}",
            span("fact:chg.CHN.n", "4.0"),
            span("fact:chg.JPN.n", "3.0")
        );
        let said2 = format!("{}无数据", span(&name_src("KOR"), "韩国"));
        let spec_of = |a: Option<AskedPlaces>| Spec {
            facts: Vec::new(),
            fmts: json!({}),
            members: None,
            asked_places: a,
            basis: None,
        };
        let shapes = [
            (
                "column",
                rows1.clone(),
                facts1.clone(),
                asked1.clone(),
                ledger1.clone(),
                bars1.clone(),
                said1.clone(),
                "FR",
                "fact:val.FR.n",
            ),
            (
                "change",
                rows2.clone(),
                facts2.clone(),
                asked2.clone(),
                ledger2.clone(),
                bars2.clone(),
                said2.clone(),
                "JPN",
                "fact:chg.JPN.n",
            ),
        ];
        for (at, rows, facts, asked, ledger, bars, said, other, other_src) in shapes {
            let check = |html: &str, a: &AskedPlaces| {
                places_answered(html, &ledger, &spec_of(Some(a.clone())), &rows, &facts)
            };
            let refused = |html: &str, a: &AskedPlaces, why: &str| {
                let off = check(html, a);
                assert!(
                    off.iter()
                        .any(|f| f.starts_with("places:") && f.contains(why)),
                    "{at}: {why:?} not in {off:?}"
                );
            };
            // one missing place named by its name row: passes
            let good = page1(&bars, &said);
            assert_eq!(check(&good, &asked), Vec::<String>::new(), "{at}");
            assert_eq!(
                places_answered(&good, &ledger, &spec_of(None), &rows, &facts),
                Vec::<String>::new(),
                "{at}: none asked"
            );
            // the missing place not named
            refused(&page1(&bars, ""), &asked, "does not say");
            refused(&page1(&bars, ""), &asked, "prints no name:zh_names");
            // another name in its place (marked, the text not the ledger's)
            let missing = &asked.missing[0];
            refused(
                &page1(
                    &bars,
                    &format!("{}无数据", span(&name_src(missing), "另一国")),
                ),
                &asked,
                "does not say",
            );
            // "no data" said of a place the request holds a row of at the year
            let mut wrong = asked.clone();
            wrong.missing.push(other.to_string());
            refused(&good, &wrong, "the request holds its row");
            // a place with a row dropped silently: its value not printed
            let dropped = bars.replace(
                &span(other_src, if at == "column" { "30" } else { "3.0" }),
                "",
            );
            assert_ne!(dropped, bars, "{at}");
            refused(
                &page1(&dropped, &said),
                &asked,
                "neither prints a value of it nor says it has none",
            );
            // a missing place the request does not keep as missing
            let mut silent = asked.clone();
            silent.missing.clear();
            refused(&page1(&bars, ""), &silent, "and the page does not say so");
            // a request that does not read
            let unread = AskedPlaces {
                unread: Some("no dims".into()),
                ..asked.clone()
            };
            refused(&good, &unread, "do not read");
        }
        // a count over every place answers none of them
        let count_only = page1(&span("fact:drawn.n", "2"), &said1);
        let off = places_answered(
            &count_only,
            &ledger1,
            &spec_of(Some(asked1.clone())),
            &rows1,
            &facts1,
        );
        assert_eq!(
            off.iter().filter(|f| f.contains("neither prints")).count(),
            2,
            "{off:?}"
        );
        // a hub page: the place is its fixed geo, beside the varying partner, so every partner value is of the hub
        let mut hub = place_row("partner", "RU", "2024", 5.0);
        hub.dims.insert("geo".into(), "DE".into());
        let hub_fact = read_fact("val.RU", "value", &[hub.src.clone()]);
        let hub_asked = AskedPlaces {
            asked: vec!["DE".into(), "RU".into()],
            missing: Vec::new(),
            dims: vec!["partner".into(), "geo".into()],
            ..asked1.clone()
        };
        let off = places_answered(
            &page1(&span("fact:val.RU.n", "5"), ""),
            &BTreeMap::new(),
            &spec_of(Some(hub_asked)),
            &[hub],
            &[hub_fact],
        );
        assert_eq!(off, Vec::<String>::new());
        // a hub page whose shape names no year: a partner with a row in any period has data, so "no data" for it is refused,
        // and one with no row at all may be named as having none
        let mut hub2 = place_row("partner", "RU", "2023", 5.0);
        hub2.dims.insert("geo".into(), "EU27_2020".into());
        let hub2_fact = read_fact("val.RU", "value", &[hub2.src.clone()]);
        let no_year = AskedPlaces {
            asked: vec!["RU".into()],
            missing: vec!["RU".into()],
            dims: vec!["partner".into(), "geo".into()],
            year: String::new(),
            ..asked1.clone()
        };
        let ru_said = format!("{}无数据", span(&name_src("RU"), "俄罗斯"));
        let ru_ledger: BTreeMap<String, String> = [(name_src("RU"), "俄罗斯".to_string())].into();
        let off = places_answered(
            &page1("", &ru_said),
            &ru_ledger,
            &spec_of(Some(no_year.clone())),
            &[hub2.clone()],
            std::slice::from_ref(&hub2_fact),
        );
        assert!(
            off.iter().any(|f| f.contains("the request holds its row")),
            "{off:?}"
        );
        let off = places_answered(
            &page1("", &ru_said),
            &ru_ledger,
            &spec_of(Some(no_year)),
            &[],
            &[],
        );
        assert_eq!(off, Vec::<String>::new());
        // a stored request keeps its asked places, and one that does not read keeps why
        let req = json!({"knobs": {"spec": {"asked_places": asked1}}, "rows": []});
        assert_eq!(
            crate::next_facts::stored_request(&req)
                .0
                .asked_places
                .as_ref()
                .map(|a| a.missing.clone()),
            Some(vec!["IT".to_string()])
        );
        let bad = json!({"knobs": {"spec": {"asked_places": {"asked": "DE"}}}, "rows": []});
        assert!(crate::next_facts::stored_request(&bad)
            .0
            .asked_places
            .unwrap()
            .unread
            .is_some());
        let none = json!({"knobs": {"spec": {}}, "rows": []});
        assert!(crate::next_facts::stored_request(&none)
            .0
            .asked_places
            .is_none());
    }

    /// Review 11-28: a display group the leaf missed. The findings child puts fact e in a big group, so the words print it
    /// in wan (ten thousand, fact:e.wu); the picture's leaf, not counting e in the group, prints the same fact bare in the format's unit
    /// (fact:e.n under GWh). The whole-page check refuses the page through units_bound; the same page with the picture
    /// printing e's group parts too, or with the words printing e in the format's unit, has no units finding. The ledger
    /// comes from the real compute and leaf_ledger, not written by hand.
    #[test]
    fn a_group_the_leaf_missed_is_refused_by_units_bound() {
        let row = |code: &str, v: f64| Row {
            src: format!("series:t/{code}:2024:OBS_VALUE"),
            table: "t".into(),
            dims: BTreeMap::from([("s".to_string(), code.to_string())]),
            time: "2024".into(),
            value: v,
        };
        let rows = vec![row("A", 1290450.0), row("D", 450000.0)];
        let q = |code: &str| {
            json!({"op": "value", "table": "t", "time": "2024", "fmt": "v1", "filter": {"s": code},
                   "group": {"id": "g", "big": true}})
        };
        let spec = Spec {
            facts: vec![("e".to_string(), q("A")), ("f".to_string(), q("D"))],
            fmts: json!({"v1": {"scale": 1, "dec": 1, "suffix": " 吉瓦时"}, "time": {}}),
            members: None,
            asked_places: None,
            basis: None,
        };
        let facts = crate::next_facts::compute(&spec, &rows).unwrap();
        let ledger = crate::next_facts::leaf_ledger(&spec, &rows, &facts).unwrap();
        assert_eq!(
            ledger.get("fact:e.wu").map(String::as_str),
            Some("129 万吉瓦时")
        );
        let span =
            |tag: &str, src: &str| format!("<{tag} data-src=\"{src}\">{}</{tag}>", ledger[src]);
        let page = |words: &str, picture: &str| {
            format!(
                "<!doctype html><html><body><p>{}</p><svg>{}</svg></body></html>",
                span("span", words),
                span("text", picture)
            )
        };
        let units = |html: &str| -> Vec<String> {
            check_leaf_page(html, &ledger, &[], "", &spec, &rows, &facts)
                .into_iter()
                .filter(|l| l.starts_with("units:"))
                .collect()
        };
        let missed = units(&page("fact:e.wu", "fact:e.n"));
        assert_eq!(missed.len(), 1, "{missed:?}");
        assert!(
            missed[0].contains("fact:e.wu in \"万吉瓦时\"")
                && missed[0].contains("fact:e.n in \"吉瓦时\""),
            "{missed:?}"
        );
        assert_eq!(units(&page("fact:e.wu", "fact:e.w")), Vec::<String>::new());
        assert_eq!(units(&page("fact:e", "fact:e.n")), Vec::<String>::new());
    }

    /// q3 11-28: one data row under two keys. The words' fact e (a big group: 129 wan GWh) and the picture's fact pe
    /// (declared apart, the same country at the same year) print one number in two units; units_bound, keyed by fact, let
    /// it pass, and now refuses it naming the row (next_facts::data_row). A picture of another row (pf), or the row in one
    /// unit on both keys, has no units finding. The ledger comes from the real compute and leaf_ledger.
    #[test]
    fn one_row_under_two_keys_in_two_units_is_refused_by_units_bound() {
        let row = |code: &str, v: f64| Row {
            src: format!("series:t/{code}:2024:OBS_VALUE"),
            table: "t".into(),
            dims: BTreeMap::from([("s".to_string(), code.to_string())]),
            time: "2024".into(),
            value: v,
        };
        let rows = vec![row("A", 1290450.0), row("D", 450000.0)];
        let q = |code: &str, side: &str, id: &str, big: bool| {
            let mut q = json!({"op": "value", "table": "t", "time": "2024", "fmt": "v1", "filter": {"s": code}});
            q[side] = json!({"id": id, "big": big});
            q
        };
        let spec = Spec {
            facts: vec![
                ("e".to_string(), q("A", "group", "g", true)),
                ("pe".to_string(), q("A", "leaf_group", "p", false)),
                ("pf".to_string(), q("D", "leaf_group", "p", false)),
            ],
            fmts: json!({"v1": {"scale": 1, "dec": 1, "suffix": " 吉瓦时"}, "time": {}}),
            members: None,
            asked_places: None,
            basis: None,
        };
        let facts = crate::next_facts::compute(&spec, &rows).unwrap();
        let ledger = crate::next_facts::leaf_ledger(&spec, &rows, &facts).unwrap();
        assert_eq!(
            ledger.get("fact:e.wu").map(String::as_str),
            Some("129 万吉瓦时")
        );
        let span =
            |tag: &str, src: &str| format!("<{tag} data-src=\"{src}\">{}</{tag}>", ledger[src]);
        let page = |words: &str, picture: &str| {
            format!(
                "<!doctype html><html><body><p>{}</p><svg>{}</svg></body></html>",
                span("span", words),
                span("text", picture)
            )
        };
        let units = |html: &str| -> Vec<String> {
            check_leaf_page(html, &ledger, &[], "", &spec, &rows, &facts)
                .into_iter()
                .filter(|l| l.starts_with("units:"))
                .collect()
        };
        let two = units(&page("fact:e.wu", "fact:pe.n"));
        assert_eq!(
            two,
            ["units: the data row t 2024 s=A prints in 2 units on one page (fact:e.wu in \"万吉瓦时\", fact:pe.n in \"吉瓦时\"); one number takes one unit"],
            "{two:?}"
        );
        assert_eq!(units(&page("fact:e.wu", "fact:pf.n")), Vec::<String>::new());
        assert_eq!(units(&page("fact:e", "fact:pe.n")), Vec::<String>::new());
    }
}
