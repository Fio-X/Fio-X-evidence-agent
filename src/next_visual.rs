//! New route, visual group: its one group command. Another group reaches the chart matcher only through `call`, with a
//! `Request` and back a `Reply` (both shared types under rule one); the matcher itself (shape_registry.rs) stays this group's.
//! It holds no state, writes nothing and runs no host tool. A page it draws by its recipe (next_render) and checks against
//! the ledger it came back with before handing it out; a page that passes has passed the visual gate only, which says
//! nothing about whether a number is verified. A leaf page it draws and bakes; the flow writes it (group_guard, inside this
//! group's door) and asks here whether the browser check passed those bytes.

use crate::next_facts::{compute, leaf_ledger, leaf_refs, stored_request, Fact, Row, Spec};
use crate::next_leaf::{
    bake_leaf_page, draw_page_given, hero_all, leaves, Anchor, Band, HeroMiss, Layer, Recipe,
    Record, Runner, Strip,
};
use crate::next_ledger::{check_numbers, dropped_entry, name_src, point_entry};
use crate::next_nodes::{Kind, Style};
use crate::next_render::{render, PageSpec, Rendered};
use crate::shape_registry::{Matched, PagePlan, Relation, Shape, View};
use serde_json::{json, Value};
use std::collections::BTreeMap;
use std::path::Path;
use std::process::{Command, Stdio};
use std::sync::OnceLock;
use std::time::{Duration, Instant};

pub enum Request<'a> {
    /// Every relation ranked for one data slice: `registered` lists the templates the registry has, `used_before` the
    /// relations earlier panels on the page already picked.
    Rank {
        shape: &'a Shape,
        registered: &'a [&'a str],
        used_before: &'a [Relation],
    },
    /// The same, in the first-to-last view only and whatever the slice's size: for a series of each entity's first and last
    /// value.
    RankFirstToLast {
        shape: &'a Shape,
        registered: &'a [&'a str],
        used_before: &'a [Relation],
    },
    /// The page plan row (PAGE_PLANS) of each chart's relation and view, in chart order.
    PagePlan { forms: &'a [(Relation, View)] },
    /// The page for this spec by the column recipe, its knobs at their defaults.
    #[allow(dead_code)]
    // to be wired: the flow asks for its page here when the recipe opens (a user nod)
    Page { spec: &'a PageSpec },
    /// The leaf page for these layers: drawn by the leaf child (the layers byte for byte as Rust took them, draw_page), then
    /// baked and checked (bake_leaf_page). Nothing is written.
    LeafPage { page: &'a LeafPage<'a> },
    /// A leaf page's pieces from a filled request (plain JSON: the series rows, the knobs with the spec, and the layer names
    /// in order) by a page recipe, a composite node of the leaf registry (runtime/leaves_py/knobs.json groups): the facts
    /// computed from the rows, their ledger, the refs, and one layer of the recipe's node per name, each a layer the
    /// recipe groups, with the rows, the ledger as {src, text} rows and the knobs; and the children that draw, bake and
    /// check it, from the second layer under `runtime` (the run's materialized runtime/). Nothing is drawn or written.
    LeafFill {
        recipe: &'a str,
        rows: &'a [Value],
        knobs: &'a Value,
        order: &'a [String],
        runtime: &'a Path,
    },
    /// One run of the browser check (runtime/pi/browser_qa.py as the run materialized it, or a twin) on the page file at
    /// `html`, with `QA_SPEC` written beside its report in `out`: whether its report is a PASS for the bytes `html_sha256`.
    BrowserCheck {
        qa: &'a Runner,
        html: &'a Path,
        out: &'a Path,
        html_sha256: &'a str,
    },
    /// A number knob of a leaf node as the registry states it (runtime/leaves_py/knobs.json, next_leaf::leaves): its default
    /// and range. A word knob, or one the node does not have, is no number.
    Knob { node: &'a str, knob: &'a str },
    /// The page recipes of the leaf registry (runtime/leaves_py/knobs.json recipes), in the order the flow tries them.
    Recipes,
    /// A many-block page stacked (owner 11-14 20:5x item 1): the question as its title, then each block's published page
    /// in block order, the first on top, each shown whole as it was checked (`pages`: its path from the stacked page, its
    /// width and height). No other word or number is added. Nothing is written.
    Stack {
        title: &'a str,
        pages: &'a [(String, f64, f64)],
    },
    /// A page recipe's layers, each group among them expanded into its own layers (the group's name kept), in the
    /// registry's order; none when the registry has no such recipe.
    RecipeLayers { recipe: &'a str },
    /// A published leaf page checked again at completion: the recipe is one of the registry's, the bake's own check
    /// (check_leaf_page) passes on these bytes with what it was checked against, and every `series:` entry of the ledger
    /// prints the value of the row it names. Nothing is drawn or written.
    LeafRecheck {
        recipe: &'a str,
        html: &'a str,
        ledger: &'a BTreeMap<String, String>,
        refs: &'a [String],
        /// The run's question as layer 1 keeps it (PAGE_STATE at completion), which each request constant of the page must
        /// read (next_facts::request_consts_asked).
        question: &'a str,
        facts: (&'a Spec, &'a [Row], &'a [Fact]),
        /// The knobs the page's layers were given (LeafDrawn knobs), whose page knobs (`spec.hero`) a reference layer's
        /// legend entries are read from.
        knobs: &'a Value,
    },
    /// The label point [lon, lat] of each iso3 code in the Natural Earth attributes table this group embeds (NE_ATTRIBUTES),
    /// with the table's bytes (the caller hashes and pins them). A country's point is its own feature's (adm0_a3 is its iso3:
    /// Australia, not the Indian Ocean territories filed under AUS); a code the table has no point for is listed as missing,
    /// never guessed. Which iso3 a data code is, is the knowledge group's to say.
    PlacePoints { iso3: &'a [String] },
    /// The illustration strip for a page of these tables (its refs), `width` wide: by the first piece set of PIECE_SETS that
    /// names one of them, drawn by the strip child under `runtime` (the run's materialized runtime/) in the page's ink and
    /// accent and taken only as line art in those (next_leaf::strip); none when no set names them. Nothing is written.
    IllusStrip {
        tables: &'a [String],
        width: f64,
        runtime: &'a Path,
    },
    /// The opening illustration for a page of these tables (its refs), `width` wide: the first piece set that names one of them
    /// and holds a `hero` block gives the semantic tags of its parts, which the hero child (runtime/illus_hero/run_hero.py:
    /// Blender's scene, then the painting) draws in the set's ground and accent. Blender or a package missing, or a child that
    /// takes longer than the deadline, leaves the hero out and the page's strip (IllusStrip's own answer) stands in for it, with
    /// the reason in the note. A request the child refuses is an error. Nothing is written. `lead` is the angle of the page's
    /// lead finding (its first titled section's id, runtime/leaves_py/findings.py), which picks the picture's scene (node.json
    /// stories: a path to a target, a ranking, the members as a map, events in order, ...); none, the set's panorama.
    ///
    /// `subject` is the lead finding's own rows (the findings child's `picture.subject`: members, a path, a series or groups
    /// with the values read from the page's rows): with it the child composes the picture from them, in the topic of the
    /// measure family the tables belong to (measure-families.json), the lit units recounted by the child from the rows. The
    /// reply's `omitted` is the members it does not draw.
    IllusHero {
        tables: &'a [String],
        lead: Option<&'a str>,
        subject: Option<&'a Value>,
        width: f64,
        runtime: &'a Path,
    },
    /// The story findings over a story page's rows (the findings child under `runtime`, runtime/leaves_py/findings.py): with
    /// mode "candidates" the scored findings, best first, with the ones left out and why; with mode "compose" and the picks,
    /// the page's facts (declarations layer 1 computes and checks), sections and each section's leaf data. Nothing is written.
    Story {
        request: &'a Value,
        runtime: &'a Path,
    },
    /// What the flow's fill takes from a layer its recipe binds external (next_tree_gen::declare, P4a): the rows it draws,
    /// the facts and the format it declares and its hero data, from the registry's declaration over the flow's page input
    /// (plain data: shape, picks, rows), every select recomputed by the core.
    NodeDeclare { layer: &'a str, page_in: &'a Value },
    /// The recipe's external layers over the finished fill (next_tree_gen::draw, P4a): the page tree written from the fill
    /// and the page input, each layer's node asked for its geometry by its registered runner under `runtime`, every select,
    /// fact, check, item and word the core's own and checked before the child starts (C1-C5), the reply's geometry checked
    /// against the core's recomputation (B0-B7); the checked geometry by layer, which the leaves draw.
    NodeDraw {
        fill: &'a Value,
        page_in: &'a Value,
        layers: &'a [String],
        runtime: &'a Path,
    },
}

/// The illustration piece sets the second layer describes (runtime/leaves_js/pieces-<set>.json: its pieces, knobs and the
/// tables it illustrates), in the order a page's tables are matched against them.
const PIECE_SETS: &[&str] = &[
    include_str!("../runtime/leaves_js/pieces-energy.json"),
    include_str!("../runtime/leaves_js/pieces-people.json"),
    include_str!("../runtime/leaves_js/pieces-economy.json"),
];

/// The leaf pages' palette (scmp.shell puts it on every page): a strip strokes in its ink and second pen by name, so the page
/// colours it and no second copy of a colour is kept. The second pen (the request's "accent", each piece's one marked part)
/// is a grey of the page's: the page's accent marks its focus alone (bubbles.py, column.py), never a drawing.
const PAGE_TOKENS: &str = include_str!("../runtime/leaves_py/tokens.css");
const STRIP_INK: &str = "--t-title";
const STRIP_SECOND: &str = "--t-sec";

/// The first piece set of PIECE_SETS that names one of `tables`; none when no set does.
fn pick_set(tables: &[String]) -> Result<Option<Value>, String> {
    for text in PIECE_SETS {
        let set: Value = serde_json::from_str(text)
            .map_err(|e| format!("illus: a piece set does not parse: {e}"))?;
        let named = set["tables"]
            .as_array()
            .into_iter()
            .flatten()
            .any(|t| t.as_str().is_some_and(|t| tables.iter().any(|x| x == t)));
        if named {
            return Ok(Some(set));
        }
    }
    Ok(None)
}

/// The block a finding's picture is drawn from when no piece set names its tables: no parts (the etching needs none), the warm paper and the
/// page accent, as every set's hero block gives them. The request carries `set: "default"` so the child names it in the scene it drew.
fn default_set() -> Value {
    json!({"set": "default", "hero": {"hero": "wind", "ground": "warm", "accent": "var(--accent)", "tables": {}}})
}

/// The strip of a page of `tables` and why: none when no piece set names one of them; Err when the set does not parse, the
/// palette lacks a colour, or the strip is refused or not taken.
fn illus_strip(
    tables: &[String],
    width: f64,
    runtime: &Path,
) -> Result<(Option<Strip>, String), String> {
    let Some(set) = pick_set(tables)? else {
        return Ok((
            None,
            format!("illus: no piece set illustrates {}", tables.join(", ")),
        ));
    };
    let name = set["set"].as_str().unwrap_or_default().to_string();
    let colours = [STRIP_INK, STRIP_SECOND].map(|c| format!("var({c})"));
    if let Some(c) = [STRIP_INK, STRIP_SECOND]
        .iter()
        .find(|c| !PAGE_TOKENS.contains(&format!("{c}:")))
    {
        return Err(format!("illus: the page palette defines no {c}"));
    }
    let request =
        json!({"set": set, "width": width, "ink": colours[0], "accent": colours[1], "knobs": {}});
    let runner = Runner::node(&runtime.join("leaves_js/illus_strip.cjs"));
    let strip = crate::next_leaf::strip(&runner, &request, &colours.each_ref().map(String::as_str))
        .map_err(|why| format!("illus: the {name} strip was not taken: {why}"))?;
    let note = format!(
        "illus: {name} drawn {}x{} in {} ms, left out {}: {}",
        strip.w,
        strip.h,
        strip.ms,
        strip.dropped.len(),
        strip.dropped.join("; ")
    );
    Ok((Some(strip), note))
}

/// What illus_hero answers: the hero, the strip standing in for it, the further pictures (bands), the code of why no hero
/// was drawn (none when one was) and why.
type OpeningParts = (
    Option<Strip>,
    Option<Strip>,
    Vec<Band>,
    Option<String>,
    String,
);

/// The opening illustration of a page of `tables` (Request::IllusHero): (the hero, the strip standing in for it, the further
/// pictures the hero's reply gave with it (next_leaf::hero_all; none with the strip), the code of why no hero was drawn:
/// no_set, no_parts, default_refused (the child refused the default block's picture) or the child's miss (HeroMiss), why).
/// The hero
/// is drawn from the semantic tags the set's `hero` block gives the tables (the union over the tables it names), its hero
/// part, ground and accent, in the scene the page's lead finding (`lead`, its angle) asks for; when the child cannot make it
/// here the strip of the same tables stands in, and the note says why.
fn illus_hero(
    tables: &[String],
    lead: Option<&str>,
    subject: Option<&Value>,
    width: f64,
    runtime: &Path,
) -> Result<OpeningParts, String> {
    // no piece set names the tables: a finding's picture (a subject asking for the etching or a lead scene) needs no part of a set, so it is drawn from the
    // built-in default block, and the note and the page say so; any other request has no picture without a set
    let (set, defaulted) = match pick_set(tables)? {
        Some(set) => (set, false),
        None if subject.is_some_and(|s| s["look"] == "etch" || s["look"] == "scene") => {
            (default_set(), true)
        }
        None => {
            return Ok((
                None,
                None,
                Vec::new(),
                Some("no_set".to_string()),
                format!("illus: no piece set illustrates {}", tables.join(", ")),
            ));
        }
    };
    let name = set["set"].as_str().unwrap_or_default().to_string();
    let block = &set["hero"];
    let mut tags: Vec<String> = Vec::new();
    for t in tables {
        for tag in block["tables"][t.as_str()].as_array().into_iter().flatten() {
            if let Some(tag) = tag.as_str().filter(|x| !tags.iter().any(|y| y == x)) {
                tags.push(tag.to_string());
            }
        }
    }
    let fall_back = |code: String, why: String| -> Result<OpeningParts, String> {
        let (strip, note) = illus_strip(tables, width, runtime)?;
        Ok((
            None,
            strip,
            Vec::new(),
            Some(code),
            format!("illus_hero: {why}; the strip stands in: {note}"),
        ))
    };
    // a picture composed from the finding's rows needs no hero parts; without them it needs the parts
    if tags.is_empty() && subject.is_none() {
        return fall_back(
            "no_parts".to_string(),
            format!("the {name} set gives no hero parts to these tables"),
        );
    }
    let mut request = json!({"tags": tags, "hero": block["hero"], "width": width, "ground": block["ground"], "accent": block["accent"]});
    if defaulted {
        request["set"] = json!("default");
    }
    if let Some(lead) = lead {
        request["lead"] = json!(lead);
    }
    if let Some(subject) = subject {
        request["subject"] = subject.clone();
        if let Some(family) = measure_family(tables) {
            request["family"] = json!(family);
        }
    }
    let runner = Runner::python(&runtime.join("illus_hero/run_hero.py"));
    match hero_all(&runner, &request) {
        Ok((mut h, bands)) => {
            // the subject this picture was asked with, kept with it: the gate holds its counts against this one (drawn_record)
            h.asked = subject.cloned().unwrap_or(Value::Null);
            let mut note = if defaulted {
                format!(
                    "illus_hero: default set (no piece set illustrates {}) drawn {}x{} in {} ms, lead {}",
                    tables.join(", "),
                    h.w,
                    h.h,
                    h.ms,
                    lead.unwrap_or("none")
                )
            } else {
                format!(
                    "illus_hero: {name} {} drawn {}x{} in {} ms, parts {}, lead {}",
                    block["hero"].as_str().unwrap_or(""),
                    h.w,
                    h.h,
                    h.ms,
                    tags.join(","),
                    lead.unwrap_or("none")
                )
            };
            if !bands.is_empty() {
                note.push_str(&format!("; bands {}", bands.len()));
            }
            Ok((Some(h), None, bands, None, note))
        }
        // the page opens on its lead chart (subject template lead_chart: the child draws nothing and says not_drawn): no strip stands in
        Err(HeroMiss::Unavailable { code, why })
            if code == "not_drawn" && subject.is_some_and(|s| s["template"] == "lead_chart") =>
        {
            Ok((
                None,
                None,
                Vec::new(),
                Some(code),
                format!("illus_hero: {why}; the page opens on its lead chart, no strip stands in"),
            ))
        }
        Err(HeroMiss::Crashed { code, why }) | Err(HeroMiss::Unavailable { code, why }) => {
            fall_back(code, why)
        }
        // a picture drawn from the default block was never owed (no piece set names the page's tables, so no picture was asked for before): the
        // child refusing it leaves the page without an opening, as it had none, and says so; with a set a refusal is still the request's fault
        Err(HeroMiss::Refused(why)) if defaulted => Ok((
            None,
            None,
            Vec::new(),
            Some("default_refused".to_string()),
            format!("illus_hero: default set refused: {why}"),
        )),
        Err(HeroMiss::Refused(why)) => Err(format!("illus_hero: {why}")),
    }
}

/// The page's knobs with layer 1's own record of the opening picture it placed (12-04): knobs.drawn.illus_hero {scene, counted},
/// the scene the child says it drew, what it says the picture counts (Strip::counted) and the subject it was asked with
/// (Strip::asked), written here from the picture given to the page, never by a child. It is the one writer: LeafDrawn is
/// built only in Request::LeafPage, from the page's one hero (a test holds the source to that), so the completion gate's recheck (next_facts::scene_recheck) knows a picture was
/// drawn and counts what it counts again. A page with no opening picture has no record.
fn drawn_record(mut knobs: Value, hero: Option<&Strip>) -> Value {
    if let Some(h) = hero.filter(|_| knobs.is_object() || knobs.is_null()) {
        knobs["drawn"]["illus_hero"] =
            json!({"scene": h.scene, "counted": h.counted, "asked": h.asked});
    }
    knobs
}

/// The measure families (id, and the table ids or id prefixes each holds) the knowledge group's question reading shares with
/// the picture: which topic a page's tables are about.
const MEASURE_FAMILIES: &str = include_str!("../runtime/pi/assets/measure-families.json");

/// The id of the measure family that holds one of `tables` most closely (a family lists table ids, or a prefix ending in `_`
/// or `.` for a group of tables): one that lists the table's own id before any that holds it by a prefix, a longer prefix
/// before a shorter, else the first in the file (nrg_bal_peh is electricity_mix's by its id, not energy_balance's by
/// nrg_bal_); none when no family holds them (the neutral topic's picture). The file is vendored and parsed by a test, so a
/// file that does not parse is no family either. words.py short_measure matches the same way.
fn measure_family(tables: &[String]) -> Option<String> {
    let all: Value = serde_json::from_str(MEASURE_FAMILIES).ok()?;
    let closeness = |fam: &Value| -> Option<usize> {
        fam["tables"]
            .as_array()?
            .iter()
            .filter_map(Value::as_str)
            .filter_map(|h| {
                let prefix = h.ends_with('_') || h.ends_with('.');
                tables
                    .iter()
                    .any(|t| if prefix { t.starts_with(h) } else { t == h })
                    .then_some(if prefix { h.len() } else { usize::MAX })
            })
            .max()
    };
    let mut best: Option<(usize, &Value)> = None;
    for fam in all["families"].as_array()? {
        if let Some(c) = closeness(fam) {
            if best.is_none_or(|(b, _)| c > b) {
                best = Some((c, fam));
            }
        }
    }
    best.and_then(|(_, fam)| fam["id"].as_str().map(String::from))
}

/// The vendored Natural Earth admin-0 attributes (scripts/build_ne_attributes.mjs): each country's label point
/// (features[].label, [lon, lat]) by iso3. The bytes the binary embeds are the table PlacePoints answers from and hashes.
const NE_ATTRIBUTES: &str =
    include_str!("../runtime/pi/assets/naturalearth-admin0-50m-attributes.json");

/// The label points by iso3: the NE_ATTRIBUTES features with an iso3 and a finite [lon, lat] on the globe, a country's own
/// feature only (adm0_a3 its iso3, or the one feature filed under it); an iso3 with no such feature, or with two, has none.
fn label_points() -> Result<&'static BTreeMap<String, [f64; 2]>, String> {
    static POINTS: OnceLock<Result<BTreeMap<String, [f64; 2]>, String>> = OnceLock::new();
    POINTS
        .get_or_init(|| {
            let ne: Value = serde_json::from_str(NE_ATTRIBUTES)
                .map_err(|e| format!("naturalearth attributes: {e}"))?;
            let features = ne["features"].as_array().map_or(&[][..], Vec::as_slice);
            let mut own: BTreeMap<String, Vec<[f64; 2]>> = BTreeMap::new();
            for f in features {
                let (Some(iso3), Some(lon), Some(lat)) = (
                    f["iso3"].as_str(),
                    f["label"][0].as_f64(),
                    f["label"][1].as_f64(),
                ) else {
                    continue;
                };
                if !((-180.0..=180.0).contains(&lon) && (-90.0..=90.0).contains(&lat)) {
                    return Err(format!(
                        "naturalearth attributes: {iso3} has its label off the globe"
                    ));
                }
                let mine = own.entry(iso3.to_string()).or_default();
                if f["adm0_a3"].as_str() == Some(iso3)
                    || features.iter().filter(|g| g["iso3"] == iso3).count() == 1
                {
                    mine.push([lon, lat]);
                }
            }
            Ok(own
                .into_iter()
                .filter_map(|(c, p)| (p.len() == 1).then(|| (c, p[0])))
                .collect())
        })
        .as_ref()
        .map_err(Clone::clone)
}

/// What a leaf page is drawn from: the leaf child and the bake, the panel, its layers, and the ledger with the refs, spec,
/// rows and facts the baked page is checked against.
pub struct LeafPage<'a> {
    pub draw: &'a Runner,
    pub bake: &'a Runner,
    pub w: f64,
    pub h: f64,
    pub frame: Value,
    pub layers: &'a [Layer<'a>],
    pub ledger: &'a BTreeMap<String, String>,
    pub refs: &'a [String],
    /// The run's question as layer 1 keeps it (the flow's own copy, never a child's), which each request constant of the
    /// page must read (next_facts::request_consts_asked).
    pub question: &'a str,
    pub facts: (&'a Spec, &'a [Row], &'a [Fact]),
    /// The page's illustration strip (Request::IllusStrip), placed by the page as its layer illus_strip; none, no strip.
    pub strip: Option<&'a Strip>,
    /// The page's opening picture (Request::IllusHero), placed by the page as its layer illus_hero over its header; none, no
    /// opening picture (a recipe with an opening slot then places the strip that stood in for it, if any).
    pub hero: Option<&'a Strip>,
    /// The further pictures the opening picture's reply gave (Request::IllusHero, next_leaf::Band), each placed by the page
    /// as its layer illus_band_<i> (1-based, in the reply's order) after the section its anchor names; empty, none.
    pub bands: &'a [Band],
}

/// A leaf page drawn and baked: the baked page, the one the browser check and the manifest are to name, the leaf child's
/// records, a ledger entry (src, text; next_ledger::dropped_entry, never printed) for each thing a layer dropped, which
/// the flow keeps with the page's request, and what the bake measured of its type (next_leaf::Baked).
pub struct LeafDrawn {
    pub html: String,
    pub records: Vec<Record>,
    pub dropped: Vec<(String, String)>,
    pub type_measured: Option<Value>,
    /// What the bake measured of the page's layout (next_leaf::Baked).
    pub layout_measured: Option<Value>,
    /// The radius scales the layers said they drew at (next_leaf Panel::scales), for the page's event.
    pub scales: Vec<Value>,
    /// What the drawn check compared on each external layer ({layer, compared, failed}, drawn_checked), for the page's event.
    pub drawn_checked: Vec<Value>,
    /// Whether the baked page's h1 states a relation the page checks read (next_ledger::h1_states_relation): a leaf that
    /// made its own headline from its finding, which the flow then records as no fall-back.
    pub headed: bool,
    /// The knobs the page's layers were given (the first layer's whole knob object; the page's fill knobs every layer
    /// shares), which the flow keeps with the page's request so the recheck reads what each reference layer draws
    /// (LeafRecheck knobs).
    pub knobs: Value,
}

/// A leaf page as LeafFill built it, owned but for the layer names: the flow lends it as a LeafPage with its draw and bake
/// children, and its browser check child to the publication.
pub struct LeafFill<'a> {
    pub layers: Vec<Layer<'a>>,
    pub ledger: BTreeMap<String, String>,
    pub refs: Vec<String>,
    pub spec: Spec,
    pub rows: Vec<Row>,
    pub facts: Vec<Fact>,
    /// The leaf lines its conditions held back (lines_held): each line's ledger entry (dropped:<layer>:line_<i>) and why.
    pub held: Vec<(String, String)>,
    pub frame: Value,
    pub w: f64,
    pub h: f64,
    pub draw: Runner,
    pub bake: Runner,
    pub qa: Runner,
}

/// The value of attribute `name` in one start tag's text (its first occurrence), as written.
fn attr<'t>(tag: &'t str, name: &str) -> Option<&'t str> {
    let key = format!(" {name}=\"");
    let at = tag.find(&key)? + key.len();
    tag[at..].find('"').map(|e| &tag[at..at + e])
}

/// The drawn check: on each layer its recipe binds external (knobs.external), the page as drawn (`html`, before the bake)
/// prints the geometry the core placed and checked (knobs.placed[layer]), number for number. The layer's group (its one
/// data-layer element, no group nested in it) holds one rect per placed item, in item order, at the item's mark (x, y,
/// width, height), and one text per placed text, in item order and the core's text order, at the text's x, y with its
/// anchor; each number is compared as the leaf prints it (one decimal), each anchor as a word. A reference line the core
/// placed (placed refs) is drawn as one or more lines tagged data-line="ref-<its index>" on it (x1, x2 at its x; y1, y2
/// within its span), and its label is a text after the items' texts; its pieces carry no data-src or data-ref (a line holds
/// no text: the browser writes a self-closed one back as an open element whose empty text no ledger entry or table id
/// prints), the number stands only in its label. One more or one fewer, a layer that is missing or cannot be read, or any
/// number that differs refuses the page; the leaf's other marks (an axis line, any line not tagged data-line="ref-...")
/// are no placed geometry and are not compared. A map circles layer (placed {order, marks, texts}: K3-K9) is held to its
/// circles instead (circles_drawn). Ok is {layer, compared, failed} per external layer.
fn drawn_checked(html: &str, layers: &[Layer<'_>]) -> Result<Vec<Value>, String> {
    let mut out = Vec::new();
    for layer in layers {
        let (name, knobs) = (layer.name(), layer.knobs());
        if !knobs["external"]
            .as_array()
            .is_some_and(|e| e.iter().any(|x| x == name))
        {
            continue;
        }
        let refuse = |why: String| format!("drawn: layer {name}: {why}");
        let marker = format!("data-layer=\"{name}\"");
        if html.matches(&marker).count() != 1 {
            return Err(refuse(format!(
                "the page has {} elements tagged {marker}, not one",
                html.matches(&marker).count()
            )));
        }
        let start = html.find(&marker).expect("counted once");
        if let Some(rule) = knobs["placed"][name]["leaf_stop"].as_str() {
            return Err(refuse(format!(
                "left to its leaf to stop ({rule}), and the page was drawn"
            )));
        }
        if knobs["placed"][name]["order"].is_array() {
            out.push(circles_drawn(&html[start..], &knobs["placed"][name]).map_err(refuse)?);
            out.last_mut().expect("pushed")["layer"] = json!(name);
            continue;
        }
        let body = &html[start..];
        let body = &body[..body
            .find("</g>")
            .ok_or_else(|| refuse("its group is not closed".into()))?];
        if body.contains("<g") {
            return Err(refuse(
                "a group nested in it, which the check cannot read".into(),
            ));
        }
        let (rects, texts) = (tags_in(body, "rect"), tags_in(body, "text"));
        let items = knobs["placed"][name]["items"]
            .as_array()
            .cloned()
            .unwrap_or_default();
        // the reference lines the core placed (placed refs): their labels' texts follow the items' texts
        let refs = knobs["placed"][name]["refs"]
            .as_array()
            .cloned()
            .unwrap_or_default();
        let want_texts: Vec<&Value> = items
            .iter()
            .chain(refs.iter())
            .flat_map(|it| it["texts"].as_array().into_iter().flatten())
            .collect();
        let (mut compared, mut failed, mut first) = (0usize, 0usize, None::<String>);
        let mut miss = |what: String, ok: bool, first: &mut Option<String>| {
            compared += 1;
            if !ok {
                failed += 1;
                first.get_or_insert(what);
            }
        };
        let printed = |v: Option<f64>| v.map(|v| format!("{v:.1}"));
        for (i, it) in items.iter().enumerate() {
            let rect = rects.get(i).copied().unwrap_or("");
            for (a, k) in [("x", "x"), ("y", "y"), ("width", "w"), ("height", "h")] {
                let page = printed(attr(rect, a).and_then(|v| v.parse().ok()));
                let placed = printed(it["mark"][k].as_f64());
                miss(
                    format!("item {i} rect {a}: drawn {page:?}, placed {placed:?}"),
                    page.is_some() && page == placed,
                    &mut first,
                );
            }
        }
        for (j, t) in want_texts.iter().enumerate() {
            let text = texts.get(j).copied().unwrap_or("");
            for a in ["x", "y"] {
                let page = printed(attr(text, a).and_then(|v| v.parse().ok()));
                let placed = printed(t[a].as_f64());
                miss(
                    format!("text {j} {a}: drawn {page:?}, placed {placed:?}"),
                    page.is_some() && page == placed,
                    &mut first,
                );
            }
            let anchor = if text.is_empty() {
                None
            } else {
                Some(attr(text, "text-anchor").unwrap_or("start"))
            };
            miss(
                format!("text {j} anchor: drawn {anchor:?}, placed {}", t["anchor"]),
                anchor.is_some() && anchor == t["anchor"].as_str(),
                &mut first,
            );
        }
        // each line tagged data-line="ref-<k>" stands on the k-th placed reference line: x1 and x2 at its x, y1 and y2
        // within its span (the leaf breaks it where a name or a value stands across it); every placed line is drawn; a line
        // not tagged data-line="ref-..." (the axis) is no placed geometry and is not compared
        let mut drawn_refs = vec![false; refs.len()];
        for (j, line) in tags_in(body, "line").into_iter().enumerate() {
            let Some(k) = attr(line, "data-line").and_then(|t| t.strip_prefix("ref-")) else {
                continue;
            };
            let Some((k, r)) = k
                .parse::<usize>()
                .ok()
                .and_then(|k| refs.get(k).map(|r| (k, r)))
            else {
                miss(
                    format!("line {j}: data-line \"ref-{k}\" names no placed reference line"),
                    false,
                    &mut first,
                );
                continue;
            };
            drawn_refs[k] = true;
            let m = &r["mark"];
            for a in ["x1", "x2"] {
                let page = printed(attr(line, a).and_then(|v| v.parse().ok()));
                let placed = printed(m[a].as_f64());
                miss(
                    format!("reference {k} line {j} {a}: drawn {page:?}, placed {placed:?}"),
                    page.is_some() && page == placed,
                    &mut first,
                );
            }
            let (lo, hi) = match (m["y1"].as_f64(), m["y2"].as_f64()) {
                (Some(a), Some(b)) => (a.min(b), a.max(b)),
                _ => (f64::NAN, f64::NAN),
            };
            for a in ["y1", "y2"] {
                let page: Option<f64> = attr(line, a).and_then(|v| v.parse().ok());
                miss(
                    format!("reference {k} line {j} {a}: drawn {page:?}, placed from {lo:.1} to {hi:.1}"),
                    page.is_some_and(|y| lo - 0.05 <= y && y <= hi + 0.05),
                    &mut first,
                );
            }
        }
        for (k, drawn) in drawn_refs.iter().enumerate() {
            miss(
                format!("reference {k}: placed, no line drawn tagged data-line=\"ref-{k}\""),
                *drawn,
                &mut first,
            );
        }
        miss(
            format!("{} rects drawn, {} placed", rects.len(), items.len()),
            rects.len() == items.len(),
            &mut first,
        );
        miss(
            format!("{} texts drawn, {} placed", texts.len(), want_texts.len()),
            texts.len() == want_texts.len(),
            &mut first,
        );
        if items.is_empty() {
            return Err(refuse("the request gives no placed items for it".into()));
        }
        if failed > 0 {
            return Err(refuse(format!(
                "{failed} of {compared} drawn numbers are not the placed ones, first {}",
                first.unwrap_or_default()
            )));
        }
        out.push(json!({"layer": name, "compared": compared, "failed": failed}));
    }
    Ok(out)
}

/// Each start tag `<el ...` in `body`, in order.
fn tags_in<'b>(body: &'b str, el: &str) -> Vec<&'b str> {
    let open = format!("<{el} ");
    body.match_indices(&open)
        .map(|(i, _)| &body[i..i + body[i..].find('>').unwrap_or(body.len() - i)])
        .collect()
}

/// The drawn check of a map circles layer (from its data-layer tag on): its group up to the </g> that closes it, groups
/// nested in it (the land's clip) only with no transform, so every number stands where it is printed. Its circles tagged
/// data-code are the placed circles in the placed order at their cx, cy, r; its circles tagged data-at the placed dots in
/// that order at their cx, cy; its lines the placed leaders in the order the texts were placed; and per placed text two
/// texts, the name at the text's x, y and the value a line (size x 1.4) under it, with its anchor. Each number compared as
/// the leaf prints it (one decimal), one more or one fewer of any of them refuses; the land, its frame and clip are no
/// placed geometry. Ok is {compared, failed: 0}.
fn circles_drawn(from: &str, placed: &Value) -> Result<Value, String> {
    // `from` stands inside the layer's own start tag: its group is open
    let mut depth = 1usize;
    let mut end = None;
    let mut at = 0;
    while let Some(i) = from[at..].find(['<']) {
        let rest = &from[at + i..];
        if rest.starts_with("<g") && rest[2..].starts_with([' ', '>']) {
            depth += 1;
        } else if rest.starts_with("</g>") {
            depth -= 1;
            if depth == 0 {
                end = Some(at + i);
                break;
            }
        }
        at += i + 1;
    }
    let body = &from[..end.ok_or("its group is not closed")?];
    let open_tag = body.find('>').map_or(body, |e| &body[..e]);
    if tags_in(&body[open_tag.len()..], "g")
        .iter()
        .any(|t| t.contains(" transform="))
        || body.contains("<svg")
        || open_tag.contains(" transform=")
    {
        return Err("a group in it moves what it holds, which the check cannot read".into());
    }
    let order: Vec<&str> = placed["order"]
        .as_array()
        .into_iter()
        .flatten()
        .filter_map(Value::as_str)
        .collect();
    let (marks, texts) = (
        &placed["marks"],
        placed["texts"].as_array().cloned().unwrap_or_default(),
    );
    let size = placed["size"]
        .as_f64()
        .ok_or("the placed geometry has no text size")?;
    let circles = tags_in(body, "circle");
    let (drawn, dots): (Vec<&str>, Vec<&str>) =
        circles.iter().partition(|c| attr(c, "data-code").is_some());
    let dots: Vec<&str> = dots
        .into_iter()
        .filter(|c| attr(c, "data-at").is_some())
        .collect();
    let (lines, words) = (tags_in(body, "line"), tags_in(body, "text"));
    let (mut compared, mut first) = (0usize, None::<String>);
    let mut miss = |what: String, ok: bool| {
        compared += 1;
        if !ok {
            first.get_or_insert(what);
        }
    };
    let printed = |v: Option<f64>| v.map(|v| format!("{v:.1}"));
    let num = |tag: &str, a: &str| printed(attr(tag, a).and_then(|v| v.parse().ok()));
    let same = |miss: &mut dyn FnMut(String, bool),
                what: String,
                tag: &str,
                a: &str,
                want: Option<f64>| {
        let (page, placed) = (num(tag, a), printed(want));
        miss(
            format!("{what} {a}: drawn {page:?}, placed {placed:?}"),
            page.is_some() && page == placed,
        );
    };
    for (i, c) in order.iter().enumerate() {
        let tag = drawn.get(i).copied().unwrap_or("");
        miss(
            format!("circle {i}: drawn {:?}, placed {c}", attr(tag, "data-code")),
            attr(tag, "data-code") == Some(c),
        );
        for a in ["cx", "cy", "r"] {
            same(
                &mut miss,
                format!("circle {c}"),
                tag,
                a,
                marks[*c][a].as_f64(),
            );
        }
    }
    let placed_dots: Vec<&&str> = order
        .iter()
        .filter(|c| marks[format!("{c}/dot")].is_object())
        .collect();
    for (i, c) in placed_dots.iter().enumerate() {
        let tag = dots.get(i).copied().unwrap_or("");
        miss(
            format!("dot {i}: drawn {:?}, placed {c}", attr(tag, "data-at")),
            attr(tag, "data-at") == Some(**c),
        );
        for a in ["cx", "cy"] {
            same(
                &mut miss,
                format!("dot {c}"),
                tag,
                a,
                marks[format!("{c}/dot")][a].as_f64(),
            );
        }
    }
    let leaders: Vec<&Value> = texts
        .iter()
        .filter_map(|t| t["id"].as_str())
        .map(|c| &marks[format!("{c}/leader")])
        .filter(|l| l.is_object())
        .collect();
    for (i, l) in leaders.iter().enumerate() {
        let tag = lines.get(i).copied().unwrap_or("");
        for a in ["x1", "y1", "x2", "y2"] {
            same(&mut miss, format!("leader {i}"), tag, a, l[a].as_f64());
        }
    }
    for (j, t) in texts.iter().enumerate() {
        for (k, dy) in [(0, 0.0), (1, size * 1.4)] {
            let tag = words.get(2 * j + k).copied().unwrap_or("");
            same(
                &mut miss,
                format!("text {j}.{k}"),
                tag,
                "x",
                t["x"].as_f64(),
            );
            same(
                &mut miss,
                format!("text {j}.{k}"),
                tag,
                "y",
                t["y"].as_f64().map(|y| y + dy),
            );
            let anchor = if tag.is_empty() {
                None
            } else {
                Some(attr(tag, "text-anchor").unwrap_or("start"))
            };
            miss(
                format!(
                    "text {j}.{k} anchor: drawn {anchor:?}, placed {}",
                    t["anchor"]
                ),
                anchor.is_some() && anchor == t["anchor"].as_str(),
            );
        }
    }
    for (what, n, want) in [
        ("circles", drawn.len(), order.len()),
        ("dots", dots.len(), placed_dots.len()),
        ("leaders", lines.len(), leaders.len()),
        ("texts", words.len(), 2 * texts.len()),
    ] {
        miss(format!("{n} {what} drawn, {want} placed"), n == want);
    }
    if order.is_empty() {
        return Err("the request gives no placed circles for it".into());
    }
    match first {
        Some(f) => Err(format!(
            "a drawn number is not the placed one ({compared} compared), first {f}"
        )),
        None => Ok(json!({"compared": compared, "failed": 0})),
    }
}

/// The panel a filled page is drawn in: the page's width, its height left to the child (0; it says the panel before any layer,
/// next_leaf drawn), no frame.
const FILL_W: f64 = 1140.0;
const FILL_H: f64 = 0.0;

/// The pieces of a filled leaf page (Request::LeafFill). Err lists what does not compute or register, one per line; a
/// recipe the registry does not group, or a layer it does not hold, names what it holds and one example.
fn fill<'a>(
    recipe: &'a str,
    rows: &[Value],
    knobs: &Value,
    order: &'a [String],
    runtime: &Path,
) -> Result<LeafFill<'a>, String> {
    let groups = &leaves().groups;
    let Some(holds) = groups.get(recipe) else {
        let names: Vec<_> = groups.keys().map(String::as_str).collect();
        return Err(format!(
            "fill: no recipe {recipe}; e.g. one of {}",
            names.join("|")
        ));
    };
    let stray: Vec<String> = order
        .iter()
        .filter(|n| !holds.contains(n))
        .map(|n| {
            format!(
                "fill: the recipe {recipe} holds no layer {n}; e.g. one of {}",
                holds.join("|")
            )
        })
        .collect();
    if !stray.is_empty() {
        return Err(stray.join("\n"));
    }
    let (spec, table_rows, _) = stored_request(&json!({"knobs": knobs, "rows": rows}));
    let facts = compute(&spec, &table_rows)?;
    let mut ledger = leaf_ledger(&spec, &table_rows, &facts)?;
    // the names the leaves mark (name_src), each the request's label for its code as the knowledge group gave it; the page
    // check holds every marked name to its entry
    for (code, name) in knobs["labels"].as_object().into_iter().flatten() {
        if let Some(name) = name.as_str() {
            ledger.insert(name_src(code), name.to_string());
        }
    }
    // the names of the page's own data that are no place (knobs.named, name row -> text: a table's reviewed title, which the
    // map's key prints), marked and held to their entry the same way; anything but a name row with a text refuses
    for (src, name) in knobs["named"].as_object().into_iter().flatten() {
        match name.as_str() {
            Some(name) if src.starts_with(crate::next_ledger::LABEL_SRC) => {
                ledger.insert(src.clone(), name.to_string());
            }
            _ => {
                return Err(format!(
                    "fill: knobs.named {src} is no name row ({}...) with a text",
                    crate::next_ledger::LABEL_SRC
                ))
            }
        }
    }
    // the places a group's page left out (spec.basis.dropped: no member that year, not named), each a never-printed entry
    // with why, so the page's request says what the page leaves out
    for d in spec.basis.iter().flat_map(|b| &b.dropped) {
        let (src, why) = crate::next_ledger::dropped_entry("group_members", &d.code, &d.why);
        ledger.insert(src, why);
    }
    // the map points the leaves draw places at (knobs.points, the flow's from the pinned table), kept as ledger entries
    // with the page's request: never printed, there for a replay of that table
    let points = &knobs["points"];
    for (code, at) in points["at"].as_object().into_iter().flatten() {
        let (Some(table), Some(sha), Some(lon), Some(lat)) = (
            points["table"].as_str(),
            points["sha256"].as_str(),
            at[0].as_f64(),
            at[1].as_f64(),
        ) else {
            return Err(format!(
                "fill: the map point of {code} names no table, sha256 or [lon, lat]"
            ));
        };
        let (src, text) = point_entry(table, sha, code, [lon, lat]);
        ledger.insert(src, text);
    }
    let refs = leaf_refs(&knobs["spec"]["tables"])?;
    let mut knobs = knobs.clone();
    // the recipe's external layers (knobs.json, from the registry's recipes), which the leaf draws from their placed geometry
    // only (run.py layer_fn); the leaf reads it here, never from the flow
    // only the layers the core lays out: a layer whose leaf lays itself out (bindings geometry leaf) draws as before
    let bound = crate::next_tree::bindings();
    let external: Vec<String> = leaves()
        .recipes
        .iter()
        .find(|r| r.name == recipe)
        .map(|r| {
            r.external
                .iter()
                .filter(|l| bound.g("nodes").g(l).g("geometry").s() != Some("leaf"))
                .cloned()
                .collect()
        })
        .unwrap_or_default();
    knobs["external"] = json!(external);
    // the footer marks these ids in the source line (scmp.footer), the same the page check reads; a request's own kept
    if knobs["spec"].get("refs").is_none() {
        knobs["spec"]["refs"] = json!(refs);
    }
    one_mark_per_period(&mut knobs, &facts);
    let held = lines_held(&mut knobs, &facts)?;
    ledger.extend(held.iter().cloned());
    // the comparisons the page check will judge (next_ledger::comparisons): a leaf states one only where its first and
    // second agree, with the scope phrase where the set is narrower than the request's codes
    // (always sent, an empty one too: a leaf states only what is in it)
    knobs["comparisons"] = crate::next_ledger::comparisons(&spec, &table_rows, &facts);
    let mut all = rows.to_vec();
    all.extend(
        ledger
            .iter()
            .map(|(src, text)| json!({"src": src, "text": text})),
    );
    let all = Value::Array(all);
    let (mut layers, mut off) = (Vec::new(), Vec::new());
    for name in order {
        match Layer::registered(recipe, name, all.clone(), knobs.clone()) {
            Ok(layer) => layers.push(layer),
            Err(e) => off.extend(e),
        }
    }
    if !off.is_empty() {
        return Err(off.join("\n"));
    }
    Ok(LeafFill {
        layers,
        ledger,
        refs,
        spec,
        rows: table_rows,
        facts,
        held,
        frame: Value::Null,
        w: FILL_W,
        h: FILL_H,
        draw: Runner::python(&runtime.join("leaves_py/run.py")),
        bake: Runner::python(&runtime.join("leaves_py/bake.py")),
        qa: Runner::python(&runtime.join("browser_qa.py")),
    })
}

/// The leaf lines a page prints only where their conditions hold (hero.leaves.<layer>.lines_when, one entry a line of the
/// leaf's `lines`: null, or a list of next_tree CONDITIONS read over the page's computed facts and its formats): a line whose
/// conditions do not hold is taken out before the leaf draws and kept as a never-printed ledger entry naming them
/// (dropped:<layer>:line_<i>), its lines_cmp entry with it; a line with null, or a leaf with no lines_when, stays as it was. lines_when never reaches
/// the leaf. The formats a condition reads are the spec's, with `pct` as the page prints it (next_facts text: a whole
/// percent, scale 100, no decimals), a format no spec defines. Err: a lines_when that is no list as long as the lines, or a
/// condition that cannot be read (a fact the page does not declare, a condition that reads selects or the page input,
/// which a leaf line has none of).
fn lines_held(knobs: &mut Value, facts: &[Fact]) -> Result<Vec<(String, String)>, String> {
    use crate::next_tree::{conditions_hold, parse, Got, Holding, J};
    let mut spec_fmts = knobs["spec"]["fmts"]
        .as_object()
        .cloned()
        .unwrap_or_default();
    spec_fmts.insert("pct".into(), json!({"scale": 100, "dec": 0}));
    let fmts = parse(&Value::Object(spec_fmts).to_string())?;
    let value = |k: &str| {
        facts
            .iter()
            .find(|f| f.key == k)
            .map(|f| f.v)
            .ok_or_else(|| format!("fact {k}: no fact the page declares"))
    };
    let no_word = |_: &str| -> Option<String> { None };
    let (got, page) = (Got::new(), J::Null);
    let hold = Holding {
        facts: &value,
        fmts: &fmts,
        got: &got,
        page: &page,
        code: "",
        name: None,
        word: &no_word,
    };
    let mut held = Vec::new();
    let Some(leaves) = knobs
        .pointer_mut("/spec/hero/leaves")
        .and_then(Value::as_object_mut)
    else {
        return Ok(held);
    };
    for (layer, data) in leaves.iter_mut() {
        let Some(when) = data.as_object_mut().and_then(|d| d.remove("lines_when")) else {
            continue;
        };
        let lines = data["lines"].as_array().cloned().unwrap_or_default();
        let when = when
            .as_array()
            .filter(|w| w.len() == lines.len())
            .ok_or_else(|| format!("fill: {layer}.lines_when is no list as long as its lines"))?;
        // each line's quantity relation (lines_cmp, one entry a line, wbkit.cmp_mark) goes with its line
        let cmps = data["lines_cmp"].as_array().cloned();
        if cmps.as_ref().is_some_and(|c| c.len() != lines.len()) {
            return Err(format!(
                "fill: {layer}.lines_cmp is no list as long as its lines"
            ));
        }
        let (mut kept, mut kept_cmp) = (Vec::new(), Vec::new());
        for (i, (line, w)) in lines.into_iter().zip(when).enumerate() {
            let holds = w.is_null()
                || conditions_hold(&parse(&w.to_string())?, &hold)
                    .map_err(|e| format!("fill: {layer} line {i}: {e}"))?;
            if holds {
                kept.push(line);
                if let Some(c) = &cmps {
                    kept_cmp.push(c[i].clone());
                }
            } else {
                held.push(dropped_entry(
                    layer,
                    &format!("line_{i}"),
                    &format!("its conditions do not hold: {w}"),
                ));
            }
        }
        data["lines"] = Value::Array(kept);
        if cmps.is_some() {
            data["lines_cmp"] = Value::Array(kept_cmp);
        }
    }
    Ok(held)
}

/// The ring's marks (hero.ring.marks, each {key: <fact>}) keep one per period: a mark whose fact was read at the period of
/// a mark before it (a peak in the last month) is dropped, so two marks never sit on one month.
fn one_mark_per_period(knobs: &mut Value, facts: &[Fact]) {
    let Some(marks) = knobs
        .pointer_mut("/spec/hero/ring/marks")
        .and_then(Value::as_array_mut)
    else {
        return;
    };
    let mut seen: Vec<String> = Vec::new();
    marks.retain(|m| {
        match facts
            .iter()
            .find(|f| m["key"] == f.key.as_str())
            .and_then(|f| f.t.clone())
        {
            Some(t) if seen.contains(&t) => false,
            Some(t) => {
                seen.push(t);
                true
            }
            None => true,
        }
    });
}

/// The program's browser check for a leaf page: the desktop width the bake lays the page out at, as an archive page.
pub const QA_SPEC: &str = r#"{"delivery":{"breakpoints":[1440],"packaging":"archive"}}"#;
/// How long the browser check may take before it is stopped and the page left unpublished.
const QA_DEADLINE: Duration = Duration::from_secs(90);

pub enum Reply<'a> {
    /// Best first; no candidate means narrow the filter.
    Matched(Matched),
    /// One row per relation asked, in the same order.
    Plans(Vec<&'static PagePlan>),
    /// The drawn page and its ledger; every digit on it was found printing its ledger entry or naming a table the spec names.
    Page(Rendered),
    /// The leaf page, baked and checked.
    Leaf(LeafDrawn),
    /// The filled page's pieces, for the flow to lend as a LeafPage.
    Filled(Box<LeafFill<'a>>),
    /// The browser check's PASS report for the bytes asked about.
    Checked(Value),
    /// A number knob's default and range.
    Knob { default: f64, min: f64, max: f64 },
    /// The page recipes, in registry order.
    Recipes(&'static [Recipe]),
    /// The stacked page's bytes.
    Stacked(String),
    /// A recipe's layers with its groups expanded; none for a recipe the registry does not have.
    Layers(Option<Vec<String>>),
    /// What a published leaf page fails, one line each; empty when it passes.
    Rechecked(Vec<String>),
    /// The page's illustration strip, none when no piece set names its tables, and what was drawn or why none.
    Strip { strip: Option<Strip>, note: String },
    /// The page's opening illustration, the strip that stands in for it when it could not be made, and what was drawn or why not.
    Opening {
        drawn: Option<Strip>,
        instead: Option<Strip>,
        /// The further pictures the drawn picture's reply gave, each with its anchor; empty with the strip and with none.
        bands: Vec<Band>,
        /// Why no opening picture was drawn, as a code (illus_hero); none when one was drawn.
        fell_back: Option<String>,
        note: String,
    },
    /// The story findings child's reply, as it gave it (the candidates, or the composed page).
    Story(Value),
    /// What the flow's fill takes from an external layer, derived by the generator (drawn rows, facts, formats, hero data).
    NodeDeclared(Box<crate::next_tree_gen::NodeDeclared>),
    /// The external layers' checked geometry by layer, and per layer the child's and the core's milliseconds.
    NodesDrawn(Box<crate::next_tree_gen::NodesDrawn>),
    /// The label point of each iso3 asked that has one, the ones that have none in the order asked, and the table read.
    Points {
        points: BTreeMap<String, [f64; 2]>,
        missing: Vec<String>,
        /// The table the points were read from, as the binary embeds it.
        table: &'static str,
    },
}

/// The visual group's command. Only a page can fail: Err lists what could not be drawn, or every digit the page check found
/// off the ledger (one per line); no page leaves with one.
pub fn call(request: Request<'_>) -> Result<Reply<'_>, String> {
    Ok(match request {
        Request::Rank {
            shape,
            registered,
            used_before,
        } => Reply::Matched(crate::shape_registry::rank(shape, registered, used_before)),
        Request::RankFirstToLast {
            shape,
            registered,
            used_before,
        } => Reply::Matched(crate::shape_registry::rank_first_to_last(
            shape,
            registered,
            used_before,
        )),
        Request::PagePlan { forms } => Reply::Plans(
            forms
                .iter()
                .map(|(r, v)| crate::shape_registry::page_plan(*r, *v))
                .collect(),
        ),
        Request::Page { spec } => {
            let page = render(spec, &Style::default())?;
            let off = check_numbers(&page.html, &page.ledger, &spec.refs);
            if !off.is_empty() {
                return Err(off.join("\n"));
            }
            Reply::Page(page)
        }
        Request::LeafPage { page } => {
            // a further picture's layer is named by its place in the reply (1-based), not by what it draws
            let band_names: Vec<String> = (1..=page.bands.len())
                .map(|i| format!("illus_band_{i}"))
                .collect();
            let given: Vec<(&str, &Strip)> = page
                .strip
                .map(|s| ("illus_strip", s))
                .into_iter()
                .chain(page.hero.map(|h| ("illus_hero", h)))
                .chain(
                    band_names
                        .iter()
                        .map(String::as_str)
                        .zip(page.bands.iter().map(|b| &b.strip)),
                )
                .collect();
            // where each further picture goes, by its layer name; none sent for a page with none
            let anchors: serde_json::Map<String, Value> = band_names
                .iter()
                .zip(page.bands)
                .map(|(name, band)| {
                    let at = match band.anchor {
                        Anchor::After(n) => json!({ "after": n }),
                        Anchor::Opening => json!("opening"),
                    };
                    (name.clone(), at)
                })
                .collect();
            let (panel, html, records) = draw_page_given(
                page.draw,
                page.w,
                page.h,
                page.frame.clone(),
                page.layers,
                &given,
                &Value::Object(anchors),
            )
            .map_err(|(_, why)| why.join("\n"))?;
            let checked = drawn_checked(&html, page.layers)?;
            let baked = bake_leaf_page(
                page.bake,
                &html,
                page.ledger,
                page.refs,
                page.question,
                page.facts,
            )
            .map_err(|off| off.join("\n"))?;
            let headed = crate::next_ledger::h1_states_relation(&baked.html);
            Reply::Leaf(LeafDrawn {
                headed,
                html: baked.html,
                records,
                dropped: panel
                    .dropped
                    .iter()
                    .map(|d| dropped_entry(&d.layer, &d.id, &d.why))
                    .collect(),
                type_measured: baked.type_measured,
                layout_measured: baked.layout_measured,
                scales: panel.scales.clone(),
                drawn_checked: checked,
                knobs: drawn_record(
                    page.layers
                        .iter()
                        .map(|l| l.knobs())
                        .find(|k| !k.is_null())
                        .cloned()
                        .unwrap_or(Value::Null),
                    page.hero,
                ),
            })
        }
        Request::LeafFill {
            recipe,
            rows,
            knobs,
            order,
            runtime,
        } => Reply::Filled(Box::new(fill(recipe, rows, knobs, order, runtime)?)),
        Request::BrowserCheck {
            qa,
            html,
            out,
            html_sha256,
        } => Reply::Checked(passed(browser_check(qa, html, out)?, html_sha256)?),
        Request::Knob { node, knob } => {
            let leaf = leaves()
                .nodes
                .get(node)
                .ok_or_else(|| format!("knob: the leaf registry has no node {node}"))?;
            match leaf
                .info
                .knobs
                .iter()
                .find(|k| k.name == knob)
                .map(|k| &k.kind)
            {
                Some(Kind::Range {
                    default, min, max, ..
                }) => Reply::Knob {
                    default: *default,
                    min: *min,
                    max: *max,
                },
                Some(Kind::Pick { .. } | Kind::Codes { .. }) => {
                    return Err(format!("knob: {node}.{knob} is a word, not a number"))
                }
                None => return Err(format!("knob: node {node} has no knob {knob}")),
            }
        }
        Request::Recipes => Reply::Recipes(&leaves().recipes),
        Request::Story { request, runtime } => Reply::Story(crate::next_leaf::story(
            &Runner::python(&runtime.join("leaves_py/findings.py")),
            request,
        )?),
        Request::Stack { title, pages } => Reply::Stacked(stack_html(title, pages)),
        Request::RecipeLayers { recipe } => Reply::Layers(recipe_layers(recipe)),
        Request::LeafRecheck {
            recipe,
            html,
            ledger,
            refs,
            question,
            facts: (spec, rows, facts),
            knobs,
        } => {
            let mut off = Vec::new();
            if !leaves().recipes.iter().any(|r| r.name == recipe) {
                off.push(format!("page: {recipe} is no recipe of the leaf registry"));
            }
            off.extend(crate::next_leaf::check_leaf_page(
                html, ledger, refs, question, spec, rows, facts,
            ));
            // the opening pictures' counts (the scene's column levels, a tally's lit k of n) counted again from the rows
            off.extend(crate::next_facts::scene_recheck(html, knobs, spec, rows));
            // each reference layer or part the registry gives the recipe prints its legend line (next_tree recipe_roles)
            let units: Vec<String> = spec
                .fmts
                .as_object()
                .into_iter()
                .flatten()
                .filter_map(|(_, f)| f["suffix"].as_str())
                .map(|u| u.trim().to_string())
                .filter(|u| !u.is_empty())
                .collect();
            let as_j = |v: &Value| crate::next_tree::parse(&v.to_string());
            let rows_j = serde_json::to_value(rows)
                .map_err(|e| e.to_string())
                .and_then(|v| as_j(&v));
            let hero = &knobs["spec"]["hero"];
            let (hero_j, members) = (as_j(hero), spec.members.clone().unwrap_or_default());
            let reads: BTreeMap<String, Vec<String>> = facts
                .iter()
                .map(|f| (f.key.clone(), f.reads.clone()))
                .collect();
            let drawn = match (&hero_j, &rows_j) {
                (Ok(h), Ok(r)) if !hero.is_null() => Some(crate::next_tree::Drawn {
                    hero: h,
                    rows: r.arr(),
                    members: &members,
                    reads: &reads,
                }),
                _ => None,
            };
            let reg = crate::next_tree::registry_in_force().0;
            off.extend(crate::next_tree::reference_legend_gaps(
                &reg,
                recipe,
                html,
                &units,
                drawn.as_ref(),
            ));
            // and a layer that splits its months by the headline's years fades those outside them and names the years
            off.extend(crate::next_tree::split_gaps(
                &reg,
                recipe,
                html,
                &units,
                drawn.as_ref(),
            ));
            for (src, text) in ledger.iter().filter(|(s, _)| s.starts_with("series:")) {
                match rows.iter().find(|r| r.src == *src) {
                    Some(row) if crate::next_ledger::prints(text, row.value) => {}
                    Some(row) => off.push(format!(
                        "{src}: prints {text:?}, the row holds {}",
                        row.value
                    )),
                    None => off.push(format!("{src}: no row of the request holds it")),
                }
            }
            Reply::Rechecked(off)
        }
        Request::PlacePoints { iso3 } => {
            let by_iso3 = label_points()?;
            let (mut points, mut missing) = (BTreeMap::new(), Vec::new());
            for code in iso3.iter().map(|c| c.trim()) {
                match by_iso3.get(code) {
                    Some(p) => {
                        points.insert(code.to_string(), *p);
                    }
                    None if !missing.iter().any(|m| m == code) => missing.push(code.to_string()),
                    None => {}
                }
            }
            Reply::Points {
                points,
                missing,
                table: NE_ATTRIBUTES,
            }
        }
        Request::IllusStrip {
            tables,
            width,
            runtime,
        } => {
            let (strip, note) = illus_strip(tables, width, runtime)?;
            Reply::Strip { strip, note }
        }
        Request::IllusHero {
            tables,
            lead,
            subject,
            width,
            runtime,
        } => {
            let (drawn, instead, bands, fell_back, note) =
                illus_hero(tables, lead, subject, width, runtime)?;
            Reply::Opening {
                drawn,
                instead,
                bands,
                fell_back,
                note,
            }
        }
        Request::NodeDeclare { layer, page_in } => {
            Reply::NodeDeclared(Box::new(crate::next_tree_gen::declare(layer, page_in)?))
        }
        Request::NodeDraw {
            fill,
            page_in,
            layers,
            runtime,
        } => Reply::NodesDrawn(Box::new(crate::next_tree_gen::draw(
            fill, page_in, layers, runtime,
        )?)),
    })
}

/// Request::RecipeLayers: the recipe's layers, a group's name followed by its own layers (a group inside it likewise).
fn recipe_layers(recipe: &str) -> Option<Vec<String>> {
    fn expand(layer: &str, groups: &BTreeMap<String, Vec<String>>, out: &mut Vec<String>) {
        if out.iter().any(|l| l == layer) {
            return;
        }
        out.push(layer.to_string());
        for inner in groups.get(layer).into_iter().flatten() {
            expand(inner, groups, out);
        }
    }
    let table = leaves();
    let found = table.recipes.iter().find(|r| r.name == recipe)?;
    let mut out = Vec::new();
    for layer in &found.layers {
        expand(layer, &table.groups, &mut out);
    }
    Some(out)
}

/// The report, when it is a PASS for the bytes `html_sha256`; a FAIL (with its first errors) or a PASS for other bytes is no
/// pass.
fn passed(report: Value, html_sha256: &str) -> Result<Value, String> {
    let status = report["status"].as_str().unwrap_or("no status");
    if status != "PASS" {
        let errors: Vec<&str> = report["errors"]
            .as_array()
            .into_iter()
            .flatten()
            .filter_map(Value::as_str)
            .take(8)
            .collect();
        return Err(format!("browser check: {status}: {}", errors.join("; ")));
    }
    if report["html_sha256"].as_str() != Some(html_sha256) {
        return Err(format!(
            "browser check: the PASS report is for html_sha256 {}, not the page written ({html_sha256})",
            report["html_sha256"]
        ));
    }
    Ok(report)
}

/// One run of the browser check on `html` (`--html --spec --output`, the spec beside its report in `out`): the report it
/// wrote. Its exit code is its status (browser_qa.py), so only the report is read; none within QA_DEADLINE is an error.
fn browser_check(runner: &Runner, html: &Path, out: &Path) -> Result<Value, String> {
    let mut command = Command::new(&runner.program);
    strip_keylike_env(&mut command);
    let mut child = command
        .args(&runner.args)
        .arg("--html")
        .arg(html)
        .arg("--spec")
        .arg(out.join("spec.json"))
        .arg("--output")
        .arg(out)
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn()
        .map_err(|e| format!("browser check: {} would not start: {e}", runner.program))?;
    let started = Instant::now();
    while child
        .try_wait()
        .map_err(|e| format!("browser check: {e}"))?
        .is_none()
    {
        if started.elapsed() > QA_DEADLINE {
            let _ = child.kill();
            let _ = child.wait();
            return Err(format!(
                "browser check: no report within {}s",
                QA_DEADLINE.as_secs()
            ));
        }
        std::thread::sleep(Duration::from_millis(50));
    }
    std::fs::read_to_string(out.join("browser-qa.json"))
        .ok()
        .and_then(|text| serde_json::from_str(&text).ok())
        .ok_or_else(|| "browser check: it wrote no readable browser-qa.json".to_string())
}

/// The stacked page (Request::Stack): the question as its h1 and title, escaped, then one frame per block page at its own
/// size, in order. The block pages are referred to, never copied or changed, so every word and number on it is one its
/// block's page checks already read.
fn stack_html(title: &str, pages: &[(String, f64, f64)]) -> String {
    let esc = |t: &str| {
        t.replace('&', "&amp;")
            .replace('<', "&lt;")
            .replace('>', "&gt;")
            .replace('"', "&quot;")
    };
    let frames: String = pages
        .iter()
        .map(|(src, w, h)| format!("<iframe src=\"{}\" width=\"{w:.0}\" height=\"{h:.0}\" loading=\"eager\"></iframe>\n", esc(src)))
        .collect();
    format!(
        "<!doctype html>\n<html lang=\"zh-CN\"><head><meta charset=\"utf-8\"><title>{t}</title>\n<style>body{{margin:0;background:#fff}}h1{{font:600 28px/1.35 sans-serif;margin:24px 32px 8px}}iframe{{display:block;border:0;margin:0 0 16px}}</style></head>\n<body><h1>{t}</h1>\n{frames}</body></html>\n",
        t = esc(title)
    )
}

/// This group's own copy of the key-name rule in tool_host.rs (`is_keylike`): the cross-group rule lets no group call another group's
/// function, so each group that starts children keeps a copy; a tool_host test holds every copy equal to the original. Names only.
pub(crate) fn keylike_env_name(name: &str) -> bool {
    let upper = name.to_ascii_uppercase();
    ["_API_KEY", "_BASE_URL", "_TOKEN", "_SECRET", "PASSWORD"]
        .iter()
        .any(|suffix| upper.ends_with(suffix))
        || upper.split('_').any(|part| {
            part == "KEY"
                || ["SECRET", "TOKEN", "PASSWORD", "PASSWD", "CREDENTIAL"]
                    .iter()
                    .any(|word| part.contains(word))
                || ["APIKEY", "ACCESSKEY", "PRIVATEKEY", "SECRETKEY"]
                    .iter()
                    .any(|compound| part.ends_with(compound))
        })
}

/// Drops every key-like name of this process's environment from a child that otherwise inherits it (see `keylike_env_name`).
fn strip_keylike_env(cmd: &mut std::process::Command) {
    for (name, _) in std::env::vars_os() {
        if name.to_str().is_none_or(keylike_env_name) {
            cmd.env_remove(&name);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The drawn check: a bars layer printed where the core placed it passes, counted; one bar 0.1 px wider, a bar more, a
    /// text short, a text at another anchor, two texts in each other's place or a layer missing from the page refuses, and
    /// a layer its recipe does not bind external, or no external layer, is not compared.
    #[test]
    fn the_drawn_check_holds_an_external_layer_to_its_placed_geometry() {
        let item = |i: usize, w: f64| {
            let y = 6.0 + 24.0 * i as f64;
            json!({"code": format!("C{i}"), "mark": {"x": 100.25, "y": y + 3.0, "w": w, "h": 18},
                "texts": [{"name": "label", "x": 92.25, "y": y + 12.0, "anchor": "end", "src": "C"},
                          {"name": "value_text", "x": 106.25 + w, "y": y + 12.0, "anchor": "start", "src": format!("fact:v.C{i}.n")}]})
        };
        let items = vec![item(0, 400.123), item(1, 200.5)];
        let bar = |it: &Value, w: Option<&str>| {
            let (m, t) = (&it["mark"], &it["texts"]);
            let w = w.map_or(format!("{:.1}", m["w"].as_f64().unwrap()), str::to_string);
            format!(
                r#"<text x="{:.1}" y="{:.1}" text-anchor="end" font-size="13">N</text><rect x="{:.1}" y="{:.1}" width="{w}" height="18" fill="x"/><text x="{:.1}" y="{:.1}" font-size="13"><tspan data-src="s">1</tspan></text>"#,
                t[0]["x"].as_f64().unwrap(),
                t[0]["y"].as_f64().unwrap(),
                m["x"].as_f64().unwrap(),
                m["y"].as_f64().unwrap(),
                t[1]["x"].as_f64().unwrap(),
                t[1]["y"].as_f64().unwrap()
            )
        };
        let page = |inner: &str| {
            format!(
                r#"<svg class="bars"><g data-layer="bars"><line x1="100.2" x2="100.2" y1="6" y2="54"/>{inner}</g></svg>"#
            )
        };
        let good = page(&format!("{}{}", bar(&items[0], None), bar(&items[1], None)));
        let knobs = json!({"external": ["bars"], "placed": {"bars": {"items": items}}});
        let layers =
            |knobs: Value| vec![Layer::registered("column", "bars", json!([]), knobs).unwrap()];
        assert_eq!(
            drawn_checked(&good, &layers(knobs.clone())).unwrap(),
            vec![json!({"layer": "bars", "compared": 22, "failed": 0})]
        );
        let refused = |html: &str, words: &str| {
            let why = drawn_checked(html, &layers(knobs.clone())).unwrap_err();
            assert!(
                why.starts_with("drawn: layer bars: ") && why.contains(words),
                "{words}: {why}"
            );
        };
        refused(
            &page(&format!(
                "{}{}",
                bar(&items[0], Some("400.2")),
                bar(&items[1], None)
            )),
            "item 0 rect width",
        );
        refused(
            &format!(
                "{}<rect x=\"1\" y=\"1\" width=\"1\" height=\"1\"/></g>",
                good.trim_end_matches("</g></svg>")
            ),
            "3 rects drawn, 2 placed",
        );
        refused(
            &good.replacen(
                "<text x=\"92.2\" y=\"18.0\" text-anchor=\"end\" font-size=\"13\">N</text>",
                "",
                1,
            ),
            "11 of 22 drawn numbers are not the placed ones, first text 0 x",
        );
        refused(
            &good.replacen("text-anchor=\"end\"", "text-anchor=\"middle\"", 1),
            "text 0 anchor",
        );
        refused(
            &page(&format!("{}{}", bar(&items[1], None), bar(&items[0], None))),
            "item 0 rect",
        );
        refused("<svg></svg>", "elements tagged");
        refused(&good.replacen("<line", "<g><line", 1), "nested");
        let off = json!({"external": [], "placed": {}});
        assert_eq!(
            drawn_checked("<svg></svg>", &layers(off)).unwrap(),
            Vec::<Value>::new()
        );
        let none = json!({"external": ["bars"], "placed": {"bars": {"items": []}}});
        assert!(drawn_checked(&page(""), &layers(none))
            .unwrap_err()
            .contains("no placed items"));
        // a layer left to its leaf to stop (P4a-2 leaf_draws) that was drawn after all never passes
        let left =
            json!({"external": ["bars"], "placed": {"bars": {"leaf_stop": "zero_end_past_frame"}}});
        assert!(drawn_checked(&good, &layers(left))
            .unwrap_err()
            .contains("left to its leaf to stop (zero_end_past_frame)"));
    }

    /// The drawn check of a bars layer with a reference line (placed refs, 11-28): its pieces tagged data-line="ref-<k>" on
    /// the placed line and its label after the items' texts pass, and a line not so tagged (the axis, a tick, the old
    /// data-ref piece) is not compared; a piece off the line's x or past its span, a placed line not drawn (one tagged only
    /// data-ref included), a data-line naming no placed line, the label elsewhere, or one more text refuses.
    #[test]
    fn the_drawn_check_holds_a_reference_line_to_its_placed_geometry() {
        let items = vec![
            json!({"code": "C0", "mark": {"x": 100.0, "y": 9.0, "w": 400.0, "h": 18},
            "texts": [{"name": "label", "x": 92.0, "y": 18.0, "anchor": "end", "src": "C"},
                      {"name": "value_text", "x": 506.0, "y": 18.0, "anchor": "start", "src": "fact:v.C0.n"}]}),
        ];
        let refs = vec![
            json!({"mark": {"x1": 300.0, "y1": 30.0, "x2": 300.0, "y2": 6.0},
            "texts": [{"name": "ref_label", "x": 300.0, "y": 46.9, "anchor": "middle",
                       "src": [{"word": "column.ref.mean"}, {"w": " "}, {"src": "fact:mean.n"}]}]}),
        ];
        let bars = r#"<text x="92.0" y="18.0" text-anchor="end">N</text><rect x="100.0" y="9.0" width="400.0" height="18"/><text x="506.0" y="18.0"><tspan data-src="s">1</tspan></text>"#;
        let line = |x: &str, y1: &str, y2: &str, k: &str| {
            format!(
                r#"<line x1="{x}" x2="{x}" y1="{y1}" y2="{y2}" stroke-dasharray="4 3" data-line="ref-{k}"/>"#
            )
        };
        let label = |x: &str| {
            format!(
                r#"<text x="{x}" y="46.9" font-size="13" text-anchor="middle"><tspan x="{x}" y="46.9">M <tspan data-src="fact:mean.n">47.3</tspan></tspan></text>"#
            )
        };
        let page = |inner: String| {
            format!(
                r#"<svg class="bars"><g data-layer="bars"><line x1="100.0" x2="100.0" y1="6" y2="30"/>{inner}</g></svg>"#
            )
        };
        let knobs =
            json!({"external": ["bars"], "placed": {"bars": {"items": items, "refs": refs}}});
        let layers =
            |knobs: Value| vec![Layer::registered("column", "bars", json!([]), knobs).unwrap()];
        let check = |html: &str| drawn_checked(html, &layers(knobs.clone()));
        // broken in two where a text stands across it
        let two = page(format!(
            "{bars}{}{}{}",
            line("300.0", "6.0", "12.0", "0"),
            line("300.0", "24.0", "30.0", "0"),
            label("300.0")
        ));
        assert_eq!(
            check(&two).unwrap(),
            vec![json!({"layer": "bars", "compared": 24, "failed": 0})]
        );
        // a line not tagged data-line="ref-..." (a tick) is no placed geometry: not compared
        let one = format!(
            "{bars}{}{}",
            line("300.0", "6.0", "30.0", "0"),
            label("300.0")
        );
        let tick = r#"<line x1="7.0" x2="7.0" y1="1.0" y2="2.0"/>"#;
        assert_eq!(
            check(&page(format!("{one}{tick}"))).unwrap(),
            check(&page(one.clone())).unwrap()
        );
        let refused = |html: String, words: &str| {
            let why = check(&html).unwrap_err();
            assert!(
                why.starts_with("drawn: layer bars: ") && why.contains(words),
                "{words}: {why}"
            );
        };
        refused(
            page(format!(
                "{bars}{}{}",
                line("301.0", "6.0", "30.0", "0"),
                label("300.0")
            )),
            "reference 0 line 1 x1: drawn Some(\"301.0\"), placed Some(\"300.0\")",
        );
        refused(
            page(format!(
                "{bars}{}{}",
                line("300.0", "2.0", "30.0", "0"),
                label("300.0")
            )),
            "reference 0 line 1 y1: drawn Some(2.0)",
        );
        refused(
            page(format!("{bars}{}", label("300.0"))),
            "reference 0: placed, no line drawn",
        );
        refused(
            page(format!(
                "{bars}{}{}",
                line("300.0", "6.0", "30.0", "1"),
                label("300.0")
            )),
            "data-line \"ref-1\" names no placed reference line",
        );
        // the old piece (data-src and data-ref on the line, 11-28) is no reference line: the placed line is not drawn
        refused(
            page(format!(
                "{bars}{}{}",
                r#"<line x1="300.0" x2="300.0" y1="6.0" y2="30.0" data-src="fact:mean.n" data-ref="0"/>"#,
                label("300.0")
            )),
            "reference 0: placed, no line drawn tagged data-line=\"ref-0\"",
        );
        refused(
            page(format!(
                "{bars}{}{}",
                line("300.0", "6.0", "30.0", "0"),
                label("310.0")
            )),
            "text 2 x",
        );
        refused(
            page(format!("{one}<text x=\"1.0\" y=\"1.0\">x</text>")),
            "4 texts drawn, 3 placed",
        );
    }

    /// The drawn check of a map circles layer (P4a-2): circles, dots, leaders and both lines of each label where the core
    /// placed them pass, the land's clip group beside them; a circle 0.1 px off, one leader missing, a label line moved, a
    /// circle of another code in its place, or a group that moves what it holds refuses.
    #[test]
    fn the_drawn_check_holds_a_circles_layer_to_its_placed_geometry() {
        let placed = json!({"order": ["AT", "BE"], "size": 13,
            "marks": {"AT": {"cx": 100.04, "cy": 50.0, "r": 22.0}, "BE": {"cx": 200.0, "cy": 80.0, "r": 10.5}, "AT/dot": {"cx": 102.0, "cy": 51.0},
                "BE/leader": {"x1": 210.5, "y1": 80.0, "x2": 260.0, "y2": 80.0}},
            "texts": [{"id": "AT", "x": 125.0, "y": 47.4, "anchor": "start"}, {"id": "BE", "x": 262.0, "y": 77.4, "anchor": "start"}],
            "r_used": 22, "dropped": []});
        let html = |circle_at: &str, leader: bool, at_y: &str| {
            format!(
                r#"<svg><g data-layer="bubbles"><clipPath id="c"><rect x="12" y="12" width="9" height="9"/></clipPath><g clip-path="url(#c)"><path d="M0 0Z"/></g><circle cx="{circle_at}" cy="50.0" r="22.0" data-code="AT"/><circle cx="200.0" cy="80.0" r="10.5" data-code="BE"/><circle cx="102.0" cy="51.0" r="1.6" data-at="AT"/>{}<text x="125.0" y="{at_y}" text-anchor="start">a</text><text x="125.0" y="65.6" text-anchor="start">1</text><text x="262.0" y="77.4" text-anchor="start">b</text><text x="262.0" y="95.6" text-anchor="start">2</text></g></svg>"#,
                if leader {
                    r#"<line x1="210.5" y1="80.0" x2="260.0" y2="80.0"/>"#
                } else {
                    ""
                }
            )
        };
        let check = |h: String| circles_drawn(&h[h.find("data-layer").unwrap()..], &placed);
        assert_eq!(
            check(html("100.0", true, "47.4")).unwrap(),
            json!({"compared": 31, "failed": 0})
        );
        for (h, words) in [
            (html("100.1", true, "47.4"), "circle AT cx"),
            (html("100.0", false, "47.4"), "leader 0 x1"),
            (html("100.0", true, "47.5"), "text 0.0 y"),
            (
                html("100.0", true, "47.4").replacen("data-code=\"AT\"", "data-code=\"BE\"", 1),
                "circle 0: drawn Some(\"BE\")",
            ),
            (
                html("100.0", true, "47.4").replacen(
                    "<g clip-path",
                    "<g transform=\"translate(1 0)\" clip-path",
                    1,
                ),
                "moves what it holds",
            ),
        ] {
            let why = check(h).unwrap_err();
            assert!(why.contains(words), "{words}: {why}");
        }
    }

    /// A leaf line is printed only where its conditions (lines_when, next_tree CONDITIONS over the computed facts) hold: a
    /// line whose sign condition fails is taken out and kept as a dropped ledger entry, a line with null stays, and
    /// lines_when never reaches the leaf; a share's condition reads it as the page prints pct (a whole percent, a format
    /// the spec does not hold); a condition over a fact the page does not declare, or a list of the wrong length, refuses.
    #[test]
    fn a_leaf_line_whose_conditions_do_not_hold_is_held_back_and_kept_in_the_ledger() {
        let fact = |key: &str, v: f64| Fact {
            key: key.into(),
            op: "minus".into(),
            v,
            t: None,
            n: None,
            who: Vec::new(),
            fmt: "p".into(),
            reads: Vec::new(),
            exact: None,
        };
        let pos = |k: &str| json!([{"if": "sign", "fact": k, "is": "pos"}]);
        let knobs = |when: Value| {
            json!({"spec": {"fmts": {}, "hero": {"leaves": {"part_whole": {"lines": [[{"w": "a"}], [{"w": "b"}], [{"w": "c"}]],
                "lines_when": when}}}}})
        };
        let facts = [fact("up", 0.2), fact("down", -0.1)];
        let mut k = knobs(json!([pos("up"), null, pos("down")]));
        let held = lines_held(&mut k, &facts).unwrap();
        assert_eq!(
            k["spec"]["hero"]["leaves"]["part_whole"],
            json!({"lines": [[{"w": "a"}], [{"w": "b"}]]})
        );
        assert_eq!(held.len(), 1);
        assert_eq!(held[0].0, "dropped:part_whole:line_2");
        assert!(held[0].1.contains("down"), "{}", held[0].1);
        // each line's quantity relation (lines_cmp) goes with its line; one of another length refuses
        let cmp = json!({"rel": "times", "a": "fact:up", "b": "fact:down"});
        let mut k = knobs(json!([pos("up"), null, pos("down")]));
        k["spec"]["hero"]["leaves"]["part_whole"]["lines_cmp"] = json!([null, cmp, cmp]);
        lines_held(&mut k, &facts).unwrap();
        assert_eq!(
            k["spec"]["hero"]["leaves"]["part_whole"]["lines_cmp"],
            json!([null, cmp])
        );
        let mut k = knobs(json!([null, null, null]));
        k["spec"]["hero"]["leaves"]["part_whole"]["lines_cmp"] = json!([cmp]);
        assert!(lines_held(&mut k, &facts)
            .unwrap_err()
            .contains("lines_cmp"));
        // a share as the page prints it (pct, a whole percent): 49.6% prints 50, above 49.5; 49.4% prints 49, not
        let half = |k: &str| json!([{"if": "prints_above", "fact": k, "fmt": "pct", "than": 49.5}]);
        let shares = [fact("near", 0.496), fact("under", 0.494)];
        let mut k = knobs(json!([half("near"), half("under"), null]));
        let held = lines_held(&mut k, &shares).unwrap();
        assert_eq!(
            k["spec"]["hero"]["leaves"]["part_whole"]["lines"],
            json!([[{"w": "a"}], [{"w": "c"}]])
        );
        assert_eq!(held[0].0, "dropped:part_whole:line_1");
        for when in [json!([pos("none"), null, null]), json!([null, null])] {
            assert!(lines_held(&mut knobs(when), &facts).is_err());
        }
        let mut plain =
            json!({"spec": {"hero": {"leaves": {"part_whole": {"lines": [[{"w": "a"}]]}}}}});
        assert!(lines_held(&mut plain, &facts).unwrap().is_empty());
        assert_eq!(
            plain["spec"]["hero"]["leaves"]["part_whole"]["lines"],
            json!([[{"w": "a"}]])
        );
    }

    /// A peak in the ring's last month leaves one mark there; marks on two months, or naming no computed fact, all stay.
    #[test]
    fn a_ring_mark_on_a_month_another_mark_has_is_dropped() {
        let fact = |key: &str, t: &str| Fact {
            key: key.into(),
            op: "peak".into(),
            v: 1.0,
            t: Some(t.into()),
            n: None,
            who: Vec::new(),
            fmt: "m".into(),
            reads: Vec::new(),
            exact: None,
        };
        let marks = |facts: &[Fact]| {
            let mut knobs = json!({"spec": {"hero": {"ring": {"marks": [{"key": "p"}, {"key": "l"}, {"key": "x"}]}}}});
            one_mark_per_period(&mut knobs, facts);
            knobs["spec"]["hero"]["ring"]["marks"].clone()
        };
        assert_eq!(
            marks(&[fact("p", "2024-03"), fact("l", "2024-03")]),
            json!([{"key": "p"}, {"key": "x"}])
        );
        assert_eq!(
            marks(&[fact("p", "2022-01"), fact("l", "2024-03")]),
            json!([{"key": "p"}, {"key": "l"}, {"key": "x"}])
        );
    }

    /// An iso3's point is its Natural Earth label point (DEU, GRC); with three features filed under AUS it is Australia's own;
    /// a code with none is missing, once; the reply carries the embedded table, the vendored file's bytes.
    #[test]
    fn an_iso3_gets_its_natural_earth_label_point_and_one_without_is_missing() {
        let iso3: Vec<String> = ["DEU", "GRC", "AUS", "WLD", "XXX", "DEU", "WLD"]
            .iter()
            .map(|c| c.to_string())
            .collect();
        let Ok(Reply::Points {
            points,
            missing,
            table,
        }) = call(Request::PlacePoints { iso3: &iso3 })
        else {
            panic!("no points")
        };
        assert_eq!(points["DEU"], [9.678348, 50.961733]);
        assert_eq!(points["GRC"], [21.72568, 39.492763]);
        assert_eq!(points["AUS"], [134.04972, -24.129522]);
        assert_eq!(points.len(), 3);
        assert_eq!(missing, ["WLD", "XXX"]);
        let file = std::fs::read(
            Path::new(env!("CARGO_MANIFEST_DIR"))
                .join("runtime/pi/assets/naturalearth-admin0-50m-attributes.json"),
        )
        .unwrap();
        assert_eq!(table.as_bytes(), &file[..]);
    }

    /// The ring's window knobs come from the registry with their ranges; a word knob or a missing one is no number.
    #[test]
    fn a_number_knob_is_read_from_the_registry_and_nothing_else_is() {
        let knob = |node, knob| match call(Request::Knob { node, knob }) {
            Ok(Reply::Knob { default, min, max }) => Ok((default, min, max)),
            Ok(_) => panic!("knob answered with another reply"),
            Err(e) => Err(e),
        };
        assert_eq!(knob("ring", "years"), Ok((5.0, 2.0, 10.0)));
        assert_eq!(knob("ring", "months"), Ok((60.0, 24.0, 120.0)));
        assert_eq!(
            knob("ring", "color"),
            Err("knob: ring.color is a word, not a number".to_string())
        );
        assert_eq!(
            knob("ring", "decades"),
            Err("knob: node ring has no knob decades".to_string())
        );
        assert_eq!(
            knob("rings", "years"),
            Err("knob: the leaf registry has no node rings".to_string())
        );
    }

    fn hero_for(tables: &[&str], runtime: &Path) -> (Option<Strip>, Option<Strip>, String) {
        lead_hero_for(tables, None, runtime)
    }

    fn lead_hero_for(
        tables: &[&str],
        lead: Option<&str>,
        runtime: &Path,
    ) -> (Option<Strip>, Option<Strip>, String) {
        let tables: Vec<String> = tables.iter().map(|t| t.to_string()).collect();
        match call(Request::IllusHero {
            tables: &tables,
            lead,
            subject: None,
            width: 1140.0,
            runtime,
        }) {
            Ok(Reply::Opening {
                drawn,
                instead,
                note,
                ..
            }) => (drawn, instead, note),
            Ok(_) => panic!("illus_hero answered with another reply"),
            Err(e) => panic!("illus_hero: {e}"),
        }
    }

    /// No piece set for the tables: no hero and no strip. A set that gives the tables hero parts but a run folder with no hero
    /// child (a machine that cannot draw one): the strip of the same tables stands in, and the note says why.
    #[test]
    fn a_hero_the_machine_cannot_draw_falls_back_to_the_strip() {
        let none = hero_for(&["sdg"], Path::new("runtime"));
        assert_eq!(
            (none.0, none.1, none.2.as_str()),
            (None, None, "illus: no piece set illustrates sdg")
        );
        let dir = tempfile::tempdir().unwrap();
        let js = dir.path().join("leaves_js");
        std::fs::create_dir_all(&js).unwrap();
        for f in std::fs::read_dir("runtime/leaves_js").unwrap() {
            let f = f.unwrap();
            std::fs::copy(f.path(), js.join(f.file_name())).unwrap();
        }
        let (hero, strip, note) = hero_for(&["nrg_ind_ren"], dir.path());
        assert!(hero.is_none(), "{note}");
        let strip = strip.expect("the strip stands in");
        assert_eq!((strip.w, strip.h), (1140.0, 225.0));
        assert!(note.starts_with("illus_hero: "), "{note}");
        assert!(
            note.contains("the strip stands in: illus: energy drawn 1140x225"),
            "{note}"
        );
        // a hero child that reads its request and exits with no reply: the strip stands in, coded crashed
        std::fs::create_dir_all(dir.path().join("illus_hero")).unwrap();
        std::fs::write(
            dir.path().join("illus_hero/run_hero.py"),
            "import sys\nsys.stdin.readline()\nsys.exit(1)\n",
        )
        .unwrap();
        let tables = vec!["nrg_ind_ren".to_string()];
        let (hero, strip, _, code, note) =
            illus_hero(&tables, None, None, 1140.0, dir.path()).unwrap();
        assert!(hero.is_none() && strip.is_some(), "{note}");
        assert_eq!(code.as_deref(), Some("crashed"), "{note}");
    }

    /// A page whose lead is a chart (subject template lead_chart) gets no strip when the child says not_drawn; any other not_drawn, and a crash, still
    /// fall back to the strip.
    #[test]
    fn a_lead_chart_page_gets_no_strip_when_the_child_draws_nothing() {
        let dir = tempfile::tempdir().unwrap();
        std::fs::create_dir_all(dir.path().join("illus_hero")).unwrap();
        let js = dir.path().join("leaves_js");
        std::fs::create_dir_all(&js).unwrap();
        for f in std::fs::read_dir("runtime/leaves_js").unwrap() {
            let f = f.unwrap();
            std::fs::copy(f.path(), js.join(f.file_name())).unwrap();
        }
        let write = |reply: &Value| {
            std::fs::write(
                dir.path().join("illus_hero/run_hero.py"),
                format!(
                    "import sys\nsys.stdin.readline()\nprint({:?})\n",
                    reply.to_string()
                ),
            )
            .unwrap()
        };
        let tables = vec!["nrg_ind_ren".to_string()];
        let not_drawn = json!({"unavailable": "lead_chart draws no picture", "code": "not_drawn"});
        write(&not_drawn);
        let lead_chart = json!({"look": "scene", "template": "lead_chart", "lit": ["SE"]});
        let (hero, strip, bands, code, note) =
            illus_hero(&tables, Some("rank"), Some(&lead_chart), 1140.0, dir.path()).unwrap();
        assert!(
            hero.is_none() && strip.is_none() && bands.is_empty(),
            "{note}"
        );
        assert_eq!(code.as_deref(), Some("not_drawn"), "{note}");
        assert!(note.contains("no strip stands in"), "{note}");
        // not_drawn for another subject (or none): the strip stands in as before
        let event = json!({"look": "scene", "template": "event_up_down", "lit": ["SE"]});
        let (hero, strip, _, code, note) =
            illus_hero(&tables, Some("rank"), Some(&event), 1140.0, dir.path()).unwrap();
        assert!(hero.is_none() && strip.is_some(), "{note}");
        assert_eq!(code.as_deref(), Some("not_drawn"), "{note}");
        // a crash on a lead_chart page still falls back
        write(&json!({"unavailable": "x", "code": "child_failed"}));
        let (_, strip, _, code, note) =
            illus_hero(&tables, Some("rank"), Some(&lead_chart), 1140.0, dir.path()).unwrap();
        assert!(strip.is_some(), "{note}");
        assert_eq!(code.as_deref(), Some("child_failed"), "{note}");
    }

    /// A drawn opening picture whose reply gives further pictures hands them on with their anchors and the note counts them;
    /// a reply with none hands on none, its note as before; a band refused refuses the opening, naming the band.
    #[test]
    fn the_opening_hands_on_the_bands_its_reply_gives() {
        let dir = tempfile::tempdir().unwrap();
        std::fs::create_dir_all(dir.path().join("illus_hero")).unwrap();
        let write = |reply: &Value| {
            std::fs::write(
                dir.path().join("illus_hero/run_hero.py"),
                format!(
                    "import sys\nsys.stdin.readline()\nprint({:?})\n",
                    reply.to_string()
                ),
            )
            .unwrap()
        };
        let svg = r##"<g transform="scale(0.79167)"><path d="M0 0 L1 1" stroke="#301a14" stroke-width="1"/></g>"##;
        let tables = vec!["nrg_ind_ren".to_string()];
        let mut reply = json!({"svg": svg, "w": 1140.0, "h": 400.0});
        write(&reply);
        let (drawn, instead, bands, fell_back, note) =
            illus_hero(&tables, None, None, 1140.0, dir.path()).unwrap();
        assert!(
            drawn.is_some() && instead.is_none() && fell_back.is_none(),
            "{note}"
        );
        assert!(bands.is_empty() && !note.contains("bands"), "{note}");
        reply["bands"] = json!([
            {"svg": svg, "w": 1140.0, "h": 180.0, "anchor": {"after": 0}},
            {"svg": svg, "w": 1140.0, "h": 180.0, "anchor": {"after": 3}}
        ]);
        write(&reply);
        let (drawn, _, bands, _, note) =
            illus_hero(&tables, None, None, 1140.0, dir.path()).unwrap();
        assert!(drawn.is_some(), "{note}");
        assert_eq!(
            bands.iter().map(|b| b.anchor.clone()).collect::<Vec<_>>(),
            vec![
                crate::next_leaf::Anchor::After(0),
                crate::next_leaf::Anchor::After(3)
            ]
        );
        assert!(note.ends_with("; bands 2"), "{note}");
        reply["bands"][1]["svg"] = json!(format!("{svg}<text>7</text>"));
        write(&reply);
        let why = illus_hero(&tables, None, None, 1140.0, dir.path()).unwrap_err();
        assert!(why.starts_with("illus_hero: hero band 2: "), "{why}");
    }

    fn subject_hero_for(
        tables: &[&str],
        lead: &str,
        subject: &Value,
    ) -> (Option<Strip>, Option<Strip>, String) {
        let tables: Vec<String> = tables.iter().map(|t| t.to_string()).collect();
        match call(Request::IllusHero {
            tables: &tables,
            lead: Some(lead),
            subject: Some(subject),
            width: 1140.0,
            runtime: Path::new("runtime"),
        }) {
            Ok(Reply::Opening {
                drawn,
                instead,
                note,
                ..
            }) => (drawn, instead, note),
            Ok(_) => panic!("illus_hero answered with another reply"),
            Err(e) => panic!("illus_hero: {e}"),
        }
    }

    fn story_subject(name: &str) -> Value {
        let specs: Value = serde_json::from_str(
            &std::fs::read_to_string("fixtures/illus-vary-specs.json").unwrap(),
        )
        .unwrap();
        specs[name]["subject"].clone()
    }

    fn etch_subject(count: usize, lit: usize) -> Value {
        let members: Vec<Value> = (0..count)
            .map(|i| {
                json!({"code": format!("M{i:02}"), "value": if i < lit { 50.0 + i as f64 } else { 10.0 + i as f64 }})
            })
            .collect();
        json!({"look": "etch", "members": members, "rule": {"op": "ge", "ref": 40.0}, "declared": {"count": lit, "total": count}})
    }

    /// A finding's picture needs no piece set: a table no set names (a World Bank emissions indicator) is drawn from the built-in default
    /// block as the etching of its topic (smoke stacks), the note and the scene name say it is the default (never silent), and the strip
    /// does not stand in. A table a set names is drawn as before (no `set` in the request, the scene without the default), and a request
    /// that is not an etching has no picture without a set, as before.
    #[test]
    fn a_table_no_set_names_is_etched_from_the_default_block_and_says_so() {
        let sub = etch_subject(8, 2);
        let (hero, strip, note) = subject_hero_for(&["EN.GHG.CO2.PC.CE.AR5"], "level", &sub);
        let hero = hero.unwrap_or_else(|| panic!("no hero: {note}"));
        assert!(strip.is_none(), "{note}");
        assert_eq!(hero.scene, "emissions.stack.default.tally");
        assert!(hero.svg.len() > 1000 && crate::next_leaf::hero_faults(&hero.svg).is_empty());
        // the default block names the accent as a variable and the gate takes hex only: the child resolves it, so none is left in the picture
        assert!(
            !hero.svg.contains("var("),
            "a colour variable is left in the default picture"
        );
        assert!(
            note.starts_with("illus_hero: default set (no piece set illustrates EN.GHG.CO2.PC.CE.AR5) drawn 1140x"),
            "{note}"
        );
        assert!(note.ends_with(", lead level"), "{note}");
        // a table a set names: the same etching of its topic, from the set, with no default in its name
        let (named, _, note) = subject_hero_for(&["nrg_ind_ren"], "level", &sub);
        let named = named.unwrap_or_else(|| panic!("no hero: {note}"));
        assert_eq!(named.scene, "energy.turbine.tally");
        assert!(
            note.starts_with("illus_hero: energy wind drawn 1140x"),
            "{note}"
        );
        // the child refusing the default picture (a declared count that is not the recount): the page goes on without an opening, the note says so
        let mut wrong = sub.clone();
        wrong["declared"] = json!({"count": 5, "total": 8});
        let (r_hero, r_strip, note) = subject_hero_for(&["EN.GHG.CO2.PC.CE.AR5"], "level", &wrong);
        assert!(r_hero.is_none() && r_strip.is_none(), "{note}");
        assert!(
            note.starts_with("illus_hero: default set refused: "),
            "{note}"
        );
        // the same refusal for a table a set names is still an error (the request's own fault)
        let tables = vec!["nrg_ind_ren".to_string()];
        assert!(call(Request::IllusHero {
            tables: &tables,
            lead: Some("level"),
            subject: Some(&wrong),
            width: 1140.0,
            runtime: Path::new("runtime"),
        })
        .is_err());
        // not an etching, and no set: no picture and no strip, the old answer
        let mut plain = sub.clone();
        plain.as_object_mut().unwrap().remove("look");
        let (none_hero, none_strip, note) =
            subject_hero_for(&["EN.GHG.CO2.PC.CE.AR5"], "level", &plain);
        assert!(none_hero.is_none() && none_strip.is_none(), "{note}");
        assert_eq!(note, "illus: no piece set illustrates EN.GHG.CO2.PC.CE.AR5");
    }

    /// An energy page's lead finding gives the picture its own rows: the hand-drawn line picture is drawn from them (no Blender, no
    /// numpy), in the page's colour variables only, and says how many members it leaves out (a ranking draws its head and tail).
    /// A layout the line drawing does not draw (the pair of ends and spread) leaves the page its strip.
    #[test]
    fn a_lead_finding_with_its_rows_is_drawn_as_the_line_picture() {
        let rank = story_subject("st2");
        let members = rank["members"].as_array().unwrap().len() as u64;
        let (hero, strip, note) = subject_hero_for(&["nrg_ind_ren"], "rank", &rank);
        let hero = hero.unwrap_or_else(|| panic!("no hero: {note}"));
        assert!(strip.is_none(), "{note}");
        assert_eq!(hero.w, 1140.0);
        assert_eq!(hero.omitted, members - 10);
        assert!(crate::next_leaf::hero_faults(&hero.svg).is_empty());
        // the page's accent as its palette gives it in hex, and no variable and no colour of the picture's own
        assert!(hero.svg.contains("#c93f2b") && !hero.svg.contains("var("));
        let need = story_subject("st1");
        let (hero, _, note) = subject_hero_for(&["nrg_ind_ren"], "need", &need);
        let hero = hero.unwrap_or_else(|| panic!("no hero: {note}"));
        assert_eq!(hero.omitted, 0);
        let (hero, strip, note) = subject_hero_for(&["nrg_ind_ren"], "ends", &rank);
        assert!(hero.is_none() && strip.is_some(), "{note}");
        assert!(note.contains("the strip stands in"), "{note}");
    }

    /// The measure family of a page is the family that holds one of its tables most closely: by its id before by a prefix.
    #[test]
    fn the_measure_family_of_the_tables_is_the_one_that_holds_them() {
        let f = |t: &[&str]| measure_family(&t.iter().map(|x| x.to_string()).collect::<Vec<_>>());
        assert_eq!(f(&["nrg_ind_ren"]).as_deref(), Some("renewable_share"));
        assert_eq!(f(&["sdg", "sdg_07_40"]).as_deref(), Some("renewable_share"));
        assert_eq!(f(&["EG.ELC.RNEW.ZS"]).as_deref(), Some("renewable_share"));
        assert_eq!(f(&["nrg_bal_c"]).as_deref(), Some("energy_balance"));
        // listed by its own id under electricity_mix, held by energy_balance's prefix nrg_bal_ only: the id wins
        assert_eq!(f(&["nrg_bal_peh"]).as_deref(), Some("electricity_mix"));
        assert_eq!(f(&["not_a_table"]), None);
        // a World Bank family prefix ends in a dot, so the page's own indicator id is held (not the neutral topic)
        assert_eq!(f(&["SL.UEM.1524.ZS"]).as_deref(), Some("unemployment"));
        assert_eq!(f(&["NY.GDP.PCAP.CD"]).as_deref(), Some("gdp_pc"));
        // a national headline rate table the family lists by its full id (the youth rate a stand-in picked, 11-25)
        assert_eq!(f(&["tipslm80"]).as_deref(), Some("unemployment"));
        assert_eq!(f(&["tipslm100"]), None);
        assert_eq!(f(&["SP.POP.TOTL"]).as_deref(), Some("population"));
    }

    /// The shared batch of table ids (fixtures/measure_family/cases.json): this group's family of each is the one the
    /// knowledge group's l5geo family_zh_of_table and the leaves' words.short_measure name by its zh, each tested on the same file.
    #[test]
    fn the_measure_family_of_each_shared_case_is_the_one_every_reader_gives() {
        let cases: Value =
            serde_json::from_str(include_str!("../fixtures/measure_family/cases.json")).unwrap();
        for case in cases["cases"].as_array().unwrap() {
            let table = case["table"].as_str().unwrap().to_string();
            assert_eq!(
                measure_family(&[table]).as_deref(),
                case["family"].as_str(),
                "{case}"
            );
        }
    }

    /// The economy tables have a piece set (so the opening picture is asked for them at all); a table no set names has none.
    #[test]
    fn the_economy_tables_have_their_piece_set() {
        let set = |t: &str| {
            pick_set(&[t.to_string()])
                .unwrap()
                .map(|s| s["set"].as_str().unwrap_or_default().to_string())
        };
        for t in ["nama_10_pc", "NY.GDP.PCAP.CD"] {
            assert_eq!(set(t).as_deref(), Some("economy"), "{t}");
        }
        assert_eq!(set("une_rt_a").as_deref(), Some("people"));
        assert_eq!(set("tipslm80").as_deref(), Some("people"));
        assert_eq!(set("tec00114"), None);
    }

    /// With Blender installed and a python3 that has the painting's packages, the energy tables get a drawn hero and no strip;
    /// the picture is as wide as asked and a hero's shapes only. Run with `-- --ignored` on such a machine.
    #[test]
    #[ignore = "needs Blender and numpy, scipy, shapely, pillow, contourpy for python3"]
    fn a_hero_is_drawn_for_the_energy_tables() {
        let (hero, strip, note) = hero_for(&["nrg_ind_ren"], Path::new("runtime"));
        let hero = hero.unwrap_or_else(|| panic!("no hero: {note}"));
        assert!(strip.is_none());
        assert_eq!(hero.w, 1140.0);
        assert!(crate::next_leaf::hero_faults(&hero.svg).is_empty());
        assert!(
            note.starts_with("illus_hero: energy wind drawn 1140x"),
            "{note}"
        );
        assert!(note.ends_with(", lead none"), "{note}");
    }

    /// The same tables under two lead findings get two different pictures (the path to a target, a ranking), each a hero's
    /// shapes only; the note names the lead. Run with `-- --ignored` on a machine that draws heroes.
    #[test]
    #[ignore = "needs Blender and numpy, scipy, shapely, pillow, contourpy for python3"]
    fn the_lead_finding_picks_the_opening_scene() {
        let rt = Path::new("runtime");
        let (path, _, a) = lead_hero_for(&["nrg_ind_ren"], Some("path"), rt);
        let (rank, _, b) = lead_hero_for(&["nrg_ind_ren"], Some("rank"), rt);
        let (path, rank) = (path.expect(&a), rank.expect(&b));
        assert!(
            a.ends_with(", lead path") && b.ends_with(", lead rank"),
            "{a}\n{b}"
        );
        assert_ne!(path.svg, rank.svg);
        assert!(crate::next_leaf::hero_faults(&path.svg).is_empty());
        assert!(crate::next_leaf::hero_faults(&rank.svg).is_empty());
    }

    /// 12-04: layer 1 records every opening picture it places. drawn_record writes knobs.drawn.illus_hero {scene, counted,
    /// asked} from the hero given (into a knob object or none), and nothing without one; and the source holds it the one
    /// writer: LeafDrawn is built in one place only, Request::LeafPage, whose knobs go through drawn_record with the page's
    /// hero, so no path publishes a page with an opening picture and no record (the gate then refuses such a page by its
    /// data-layer="illus_hero" mark, next_facts::scene_recheck).
    #[test]
    fn every_placed_opening_picture_is_recorded_by_one_writer() {
        let hero = Strip {
            svg: "<g></g>".into(),
            w: 1440.0,
            h: 560.0,
            dropped: vec![],
            ms: 0,
            omitted: 0,
            scene: "event_up_down/plant".into(),
            counted: json!({"columns": {"max": 7}}),
            asked: json!({"look": "scene", "template": "event_up_down"}),
        };
        let knobs = json!({"spec": {"hero": {}}});
        let kept = drawn_record(knobs.clone(), Some(&hero));
        assert_eq!(
            kept["drawn"]["illus_hero"],
            json!({"scene": "event_up_down/plant", "counted": {"columns": {"max": 7}},
                "asked": {"look": "scene", "template": "event_up_down"}})
        );
        assert_eq!(kept["spec"], knobs["spec"]);
        assert_eq!(drawn_record(knobs.clone(), None), knobs);
        assert!(drawn_record(Value::Null, Some(&hero))["drawn"]["illus_hero"].is_object());
        let src = include_str!("next_visual.rs");
        let code = &src[..src.find("#[cfg(test)]\nmod tests").unwrap_or(src.len())];
        assert_eq!(
            code.matches("LeafDrawn {").count(),
            2,
            "the struct and one construction"
        );
        assert_eq!(code.matches("Reply::Leaf(LeafDrawn {").count(), 1);
        let built = &code[code.find("Reply::Leaf(LeafDrawn {").unwrap()..];
        let built = &built[..built.find("})").unwrap()];
        assert!(
            built.contains("knobs: drawn_record(") && built.contains("page.hero,"),
            "{built}"
        );
    }
}
