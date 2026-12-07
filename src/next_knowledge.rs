//! New route, knowledge group: its one group command. Another group reaches the catalogue only through `call`, with a `Request`
//! and back a `Reply` (both shared types under rule one); the catalogue itself (l5geo.rs) stays this group's. The opened catalogue
//! is a handle the caller keeps for the run (loaded once, about 1.4 seconds): this module holds no state of its own, so two runs
//! (or two tests) in one process may open different directories. The reference lists classify reads are opened the same way.
//! The group's one host tool (the fetch, `DATA_PREPARE_TOOL`) is run only through `call` too: the reply is the run itself,
//! which the caller awaits outside the door as it awaits a probe, and records.

/// The partition classify finds, as the knowledge group answers it (a shared word, cross-group rule one). An alias, not a
/// re-export, so the cross-group check reads it as this file's own type.
pub type Partition = crate::classify::Partition;
/// The companion tables a page adds to its main table (D8), as the knowledge group answers them: aliases, like Partition.
pub type CompanionCandidate = crate::next_companion::Candidate;
pub type CompanionRow = crate::next_companion::Row;
pub type Companion = crate::next_companion::Companion;
pub type DropWhy = crate::next_companion::DropWhy;
pub type ChainLink = crate::next_companion::Link;
pub type ChainCompanion = crate::next_companion::ChainCompanion;

/// A hub table, as hub_origin finds it: its one geo code (an aggregate with members) and the dimension holding its countries.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct HubOrigin {
    pub hub: String,
    pub origin: String,
}

/// Why a table is not a hub table, for the caller's own words.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum HubMiss {
    /// No dimension holds two or more countries.
    NoOrigin,
    /// More than one does (the geo dimension last).
    ManyOrigins(Vec<String>),
    /// The one origin found, but geo is not one aggregate with members: these are its codes.
    NoHub(Vec<String>),
}
use crate::classify::{self, DimInput, Slice, TableInput};
use crate::l5geo::{Catalog, Place, RankAsked, Ranking, Raw, TableMeta};
use crate::next_companion::{self, CompanionIndex};
use crate::shape_registry::Shape;
use serde_json::{json, Value};
use std::collections::{BTreeMap, BTreeSet};
use std::future::Future;
use std::path::Path;
use std::pin::Pin;
use std::sync::OnceLock;
use std::time::Duration;

/// The vendored name table the visual group's economy_names.mjs reads (the same file, built from CLDR and the World Bank list).
pub(crate) const ECONOMY_NAMES: &str = include_str!("../runtime/pi/assets/economy-names.json");

/// The reviewed Chinese names of catalogue tables (table-names-zh.json): a source line prints one in place of the English
/// title; a table it does not list keeps its English title.
const TABLE_NAMES: &str = include_str!("../runtime/pi/assets/table-names-zh.json");

/// The reviewed Chinese names of the codes of dimensions that are no place (code-names-zh.json, in table-names-zh.json's
/// form): a page prints one marked name:zh_names:<dim>:<code>; a code of a listed dimension with no entry has no name.
const CODE_NAMES: &str = include_str!("../runtime/pi/assets/code-names-zh.json");

/// The words of the page line that names the countries a question names on their own and the page has no row of at its
/// year (asked-places-zh.json: `said` with {missing}, the names' `join`, and `lead` from the unit line to it). A
/// vocabulary constant the flow reads; the names come from the name table, never from here.
pub const ASKED_PLACES_ZH: &str = include_str!("../runtime/pi/assets/asked-places-zh.json");

/// The words that make a page sentence a saying over a whole set of places, and the words of a narrowed page's set
/// description (set-sayings-zh.json). A vocabulary constant the flow's sayings check reads (next_sayings); nothing prints it.
pub const SET_SAYINGS_ZH: &str = include_str!("../runtime/pi/assets/set-sayings-zh.json");

/// Names of measures and terms that hold a change word's character but name no change over time (增加值, value added), each
/// with where it comes from (level-terms-zh.json). A vocabulary constant the flow's text check reads (next_flow change_word);
/// nothing prints it.
pub const LEVEL_TERMS_ZH: &str = include_str!("../runtime/pi/assets/level-terms-zh.json");

/// The words that say where a place or part stands (最高, 领先, 居前, 明显, 为主; title-findings-zh.json). A vocabulary
/// constant the flow's text check reads (next_flow finding_word: a reworded title that names a drawn place or part with one
/// of them is refused); nothing prints it.
pub const TITLE_FINDINGS_ZH: &str = include_str!("../runtime/pi/assets/title-findings-zh.json");
/// The words that make a lead compare (than, times, most, ranks first ... in Chinese), as the story page's lead test holds them (story.py LEAD_COMPARE reads
/// runtime/leaves_py/words.zh.json story.lead.compare); the flow's text check and the page's headline test read it (a question title
/// is allowed only over a lead that holds one); a test holds the two strings equal. A vocabulary constant; nothing prints it.
pub const LEAD_COMPARE_ZH: &str =
    "比、倍、最、居首、高于、低于、超过、不及、不到、差距、领先、落后、多于、少于";
/// Words that hold a LEAD_COMPARE_ZH character (bi "than", zui "most") and compare nothing: a measure's name (zhanbi, bili, bizhong, bilv, the share
/// a part has), a time (zuijin "recent", zuixin "latest", zuizhong "final", zuichu "initial", zuihou "last", zuizao "earliest") or an example (biru "for example"). The flow's text check reads a lead without them (each read as a space, so no
/// new word forms across it) before it looks for a comparison word (next_flow lead_gap): "Sweden's renewable energy share is ..." compares
/// nothing, and "share higher than ..." (zhanbi bi ... gao) keeps its bi. A vocabulary constant; nothing prints it.
pub const COMPARE_FREE_ZH: &str =
    "占比、比例、比重、比率、最近、最新、最终、最初、最后、最早、比如";
/// The words that say a number went up or came out higher (rise), and down or lower (fall), as the program's own finding
/// sentences say it (shape_registry DEK_FINDINGS, HERO_LABELS: increase, growth, rise / decrease, decline, fall, as Chinese words), each picked by the finding
/// case the fact's sign holds (node-bindings finding: Rise and Grew above 0, Fall and Shrank below), and the words of a gap
/// that widens or narrows (widen, pull apart / shrink, narrow, as Chinese words). The flow's text check reads them (next_flow direction_against: a reworded
/// field whose draft says one way says no word of the other in a clause that holds a placeholder). Single duo "many" and shao "few" are not
/// here: they stand in "most", "majority", "at least" (Chinese compounds), words of no direction. A vocabulary constant; nothing prints it.
pub const DIRECTION_RISE_ZH: &str =
    "升、涨、增、提高、扩大、拉开、翻倍、翻番、走高、上扬、多于、高于";
pub const DIRECTION_FALL_ZH: &str = "降、跌、减、缩小、收窄、下滑、回落、走低、萎缩、少于、低于";
/// The words that put a place at the top end (top) or the bottom end (bottom) of a set, as the program's own ranking sentences
/// say it (shape_registry: "highest" / "lowest" in Chinese), and the two units a comparison of two numbers is said in (times: bei, points: baifendian). The
/// flow's text check reads each pair as it reads the rise and fall words (next_flow direction_against: a reworded field whose
/// draft says one side says no word of the other in a clause that holds a placeholder). A vocabulary constant; nothing prints it.
pub const DIRECTION_TOP_ZH: &str = "最高、最多、最大、最快、最强、居首";
pub const DIRECTION_BOTTOM_ZH: &str = "最低、最少、最小、最慢、最弱、垫底";
/// The words a comparison of two places turns into when the two places swap their seats ("A is higher than B" and "B is lower than A" say one thing):
/// the two lists are read side by side, the nth word of the first against the nth of the second. A reworded field that puts its
/// compared placeholders in the other order is let through when it turns one of these pairs the same time, and only then.
pub const DIRECTION_MIRROR_A_ZH: &str = "高、多、大、快、强、领先、超过";
pub const DIRECTION_MIRROR_B_ZH: &str = "低、少、小、慢、弱、落后、不及";
pub const DIRECTION_TIMES_ZH: &str = "倍";
pub const DIRECTION_POINTS_ZH: &str = "百分点";
/// Words that hold a rise or fall word's character and say no direction: a weather measure (precipitation, rain and snow), a measure's
/// name (value added, growth rate, growth speed), an act (cut emissions, lose weight, add) or a step (upgrade, enter a higher school, land), all Chinese compounds. The flow's text check reads a wording without
/// them (each read as a space, so no new word forms across it) before it looks for a direction word (next_flow
/// direction_against): "precipitation went up" (jiangshuiliang duo le) says no fall, and a draft "precipitation increased" keeps its rise. A vocabulary constant; nothing prints it.
pub const DIRECTION_FREE_ZH: &str =
    "降水、降雨、降雪、降落、增值、增添、增长率、增速、减排、减肥、升级、升学";
/// The units whose values do not divide into a meaningful "N 倍" (years, scores, base-year indices, rates of change), a
/// knowledge word list: a level page in one of them says its highest place with no ratio (next_tree_gen finding_declared).
pub const RATIO_FREE_UNITS: &str = include_str!("../runtime/pi/assets/ratio-free-units.json");

/// The UN M49 standard as data (m49-regions.json: each country's iso2, iso3 and M49 sub-region, the groups' names) and this
/// group's decisions over it (m49-overrides.json): what M49Groups groups places by.
const M49_REGIONS: &str = include_str!("../runtime/pi/assets/m49-regions.json");
const M49_OVERRIDES: &str = include_str!("../runtime/pi/assets/m49-overrides.json");

/// Registry: Eurostat's SDMX 3.0 data endpoint. Its named filters (`c[geo]=DE,FR`) need no dimension order: the metabase
/// lists a table's dimensions alphabetically, not in its DSD's order (30 of 30 sampled tables differ, 10-28), and a DSD call
/// would add about 1.2 s per table.
pub const HELD_BASE: &str =
    "https://ec.europa.eu/eurostat/api/dissemination/sdmx/3.0/data/dataflow/ESTAT";
/// A probe past this is unprobed: the table keeps the metabase codes (works/held-wall-1028.md, about 1 in 8 probes).
pub const HELD_TIMEOUT: Duration = Duration::from_secs(3);
/// This group's fetch tool on the host: it downloads one table under its filters and writes the candidate claims, or with
/// `sheet` and `picks` registers the picked ones.
pub const DATA_PREPARE_TOOL: &str = "newsroom_data_prepare";
/// The words the data tool's host starts a download timeout with (evidence_gate.mjs DOWNLOAD_TIMEOUT: the request ran past the
/// download limit; one identical retry is allowed). Its refusal of a repeat (DOWNLOAD_TIMEOUT_REPEAT) does not hold them.
pub const DOWNLOAD_TIMEOUT_WORDS: &str = "DOWNLOAD_TIMEOUT: ";

/// The two columns an SDMX 3.0 csvdata reply starts with; the dimensions follow.
const HELD_LEAD: [&str; 2] = ["STRUCTURE", "STRUCTURE_ID"];

/// The probe's raw reply (HTTP status and body), or the network error's text as reqwest gave it (the caller redacts it).
pub type HeldFuture = Pin<Box<dyn Future<Output = Result<(u16, String), String>> + Send>>;

/// What a probe says about a table's series under the key.
#[derive(Clone, Debug, PartialEq)]
pub enum Held {
    /// An HTTP 200 csvdata reply: its dimension columns and each series key's codes in that order. No row is no series.
    Series {
        dims: Vec<String>,
        keys: Vec<Vec<String>>,
    },
    /// Anything else (a 400, 404, 413, a timeout, a queued or unreadable reply): the reason. Never read as no series.
    Unprobed(String),
}

/// One opened catalogue directory. Its fields are this group's: the caller only passes it back in later requests.
pub struct Opened {
    catalog: Catalog,
    /// The catalogue's folders, dimensions and indicator families, built from the same files as `catalog`.
    companions: CompanionIndex,
}

/// The reference lists classify reads (ISO codes, NUTS, the World Bank list, the energy formulas, the flow tables), opened once.
pub struct OpenedRefs {
    refs: classify::Refs,
}

pub enum Request<'a> {
    /// Reads SOURCE.json first, so a wrong directory stops before the load; then the catalogue's original files.
    OpenCatalogue { dir: &'a Path },
    /// The first five tables for the Chinese question and the English search texts, with the scope and places it judged;
    /// `months` when the caller read that the question asks for months (a monthly-only table then keeps its place), and
    /// `latest_year` the latest year it read the question to name (a monthly-only table keeps its place when its annual
    /// twin ends before it), and `first_year` the first (a table whose annual series starts after it is not offered while
    /// another listed one covers it).
    Top5 {
        catalogue: &'a Opened,
        question: &'a str,
        texts: &'a [String],
        months: bool,
        latest_year: Option<i32>,
        first_year: Option<i32>,
    },
    /// English place names in the search texts that the question does not name.
    PlacesOutside {
        catalogue: &'a Opened,
        question: &'a str,
        texts: &'a [String],
    },
    /// The dimensions and codes of one listed table.
    Table { catalogue: &'a Opened, id: &'a str },
    /// Which of these World Bank codes (iso3) name an economy (l5geo::Catalog::economies), in the order asked: an aggregate
    /// is none, also World or a region a table's places hold so that a question may name it. Replied as Countries.
    Economies {
        catalogue: &'a Opened,
        codes: &'a [String],
    },
    /// The places the Chinese question names.
    Places {
        catalogue: &'a Opened,
        question: &'a str,
    },
    /// The ranking the Chinese question asks for in place of named places (the ten most populous economies), read by rule
    /// from its words (rank-phrases-zh.json); None when it asks for none.
    RankAsked { question: &'a str },
    /// Whether the Chinese question asks for the lowest of its places (answer_plan::asks_lowest), read by rule from its words.
    AsksLowest { question: &'a str },
    /// Whether the Chinese question asks for the total of its places (answer_plan::asks_total), read by rule from its words.
    AsksTotal { question: &'a str },
    /// The first n at one end the Chinese question asks for, with whether it is the low end (answer_plan::asks_top), read by
    /// rule from its words.
    AsksTop { question: &'a str },
    /// The second place the Chinese question compares its end with, the top's (false) or the bottom's (true)
    /// (answer_plan::asks_second), read by rule from its words; None when it names none.
    AsksSecond { question: &'a str },
    /// Whether the Chinese question asks how its places fell (answer_plan::asks_fall), read by rule from its words.
    AsksFall { question: &'a str },
    /// The level threshold the Chinese question holds its members against (answer_plan::level_line: the comparison and the
    /// number as the question writes it), read by rule from its words; None when it asks none.
    LevelLine { question: &'a str },
    /// Whether the Chinese question asks where one place stands in its ranking (answer_plan::asks_position), read by rule
    /// from its words.
    AsksPosition { question: &'a str },
    /// The direction and the period the Chinese question asks (answer_plan::asked_ways), read by rule from its words: what a
    /// story page's findings read as plain data.
    AskedWays { question: &'a str },
    /// The whole class of question the new route cannot answer, read by rule from its words (scope-refusal-zh.json); None
    /// when no class takes it. `this_year` is the program's clock year (a later four-digit year is a forecast).
    ScopeRefused { question: &'a str, this_year: i32 },
    /// The shape request of a question the scope refusal let through (answer_plan::split_ask): the three many-block shapes,
    /// the one its words point to first, and the quantities it names as the slots a reply picks from.
    SplitAsk {
        catalogue: &'a Opened,
        question: &'a str,
    },
    /// The table of one quantity family for a block of a many-block page (l5geo::Catalog::family_table).
    FamilyTable {
        catalogue: &'a Opened,
        question: &'a str,
        family: &'a str,
    },
    /// The plan of a question for the model's shape reply (answer_plan::plan_for), the reply held against the request
    /// first (answer_plan::check_reply): Err with the refusal's words when it does not hold.
    AnswerPlan {
        catalogue: &'a Opened,
        question: &'a str,
        reply: &'a crate::answer_plan::SplitReply,
    },
    /// What a page drawn for the group the Chinese question names counts, from the page's first and last years, its place
    /// codes and those with a row at the last (l5geo::Catalog::group_basis).
    GroupBasis {
        catalogue: &'a Opened,
        question: &'a str,
        years: (Option<i32>, i32),
        places: (&'a [String], &'a [String]),
    },
    /// Reads the six reference files of classify::load_refs from one directory.
    OpenRefs { dir: &'a Path },
    /// The matcher's view of one fetched file: its rows read into classify, every dimension with one code fixed, every other one
    /// (and the time, when it holds more than one period) varying over the codes present.
    Shape {
        refs: &'a OpenedRefs,
        table: &'a TableMeta,
        /// The fetched file as written: Eurostat SDMX-CSV.
        csv: &'a str,
        /// What the matcher is asked; None asks the default.
        ask: Option<&'a classify::Ask>,
    },
    /// The Chinese name of each code in the name table's `scheme` (iso2, Eurostat's EL and UK included, or iso3; or a dimension
    /// code-names-zh.json lists, such as siec), exact match only: a code the table does not hold is listed as missing, never
    /// translated or kept as it is.
    ZhNames {
        scheme: &'a str,
        codes: &'a [String],
    },
    /// The reviewed Chinese name of a catalogue table (TABLE_NAMES), exact id only; none when the file lists none for it,
    /// never translated.
    TableZh { id: &'a str },
    /// The short name of the quantity a table holds, measure-families.json's reviewed `zh` of the first family listing it
    /// (l5geo::family_zh_of_table); none for a table no family lists or a name with a digit.
    MeasureShort { id: &'a str },
    /// The ids of the quantities the Chinese question asks for once `table` is the chosen table: its reviewed name
    /// (TABLE_NAMES), said whole in the question, is one quantity, a family word inside it no second one (l5geo
    /// asked_beside_table).
    AskedBeside { question: &'a str, table: &'a str },
    /// The iso3 code of each code, from the name table only: two letters through its economies' and territories' iso2 to
    /// iso3 (Eurostat's EL and UK by its iso2 aliases), three capital letters as they are. A code it cannot map (an aggregate
    /// such as EU27_2020, an unknown two-letter code) is listed as missing, never guessed. Where a place lies on a map is the
    /// visual group's (its PlacePoints, from the Natural Earth table it owns); this group answers only the code.
    Iso3Of { codes: &'a [String] },
    /// The places grouped by their M49 sub-region (m49_groups): each code's iso3 as Iso3Of finds it (Eurostat's EL is
    /// Greece), its sub-region from m49-regions.json, an m49-overrides.json entry applied when the country would otherwise
    /// stand alone in its own sub-region among the codes asked. A code with no iso3 or no sub-region (an aggregate) is
    /// listed as missing, never guessed.
    M49Groups { codes: &'a [String] },
    /// The series keys a Eurostat table holds under `filters` (dimension, codes; a dimension not listed is open): the GET
    /// to start, which writes nothing. Its proxy is the environment's only, never the system's.
    HeldSeries {
        table: &'a str,
        filters: &'a [(String, Vec<String>)],
    },
    /// A probe's reply read: only an HTTP 200 in csvdata form is series (none when it has no row); anything else is unprobed.
    ReadHeld { status: u16, body: &'a str },
    /// Whether a Eurostat unit code adds up across a dimension's codes (classify's unit rule); None for a code it does not cover.
    UnitAdditive { code: &'a str },
    /// The members of an aggregate geo code (EU27_2020) by their Eurostat geo codes, from the reference lists' member list.
    Members {
        refs: &'a OpenedRefs,
        aggregate: &'a str,
    },
    /// The target rows the legal-targets registry (next_targets) holds for a main table, each {src "target:<id>", main, table,
    /// dims (geo only), time, value}; empty for a main no target is read against. Err when the registry fails its checks.
    Targets { main: &'a str },
    /// Which of these codes name a country (classify's country_code: ISO 3166-1 alpha-2, Eurostat's EL and UK included), in
    /// the order asked; a total, an aggregate or a rest (TOTAL, EU27_2020, AFR_OTH) is none.
    Countries {
        refs: &'a OpenedRefs,
        codes: &'a [String],
    },
    /// Whether a table is a hub table (hub_origin), from the codes each of its dimensions holds, which of those codes are
    /// countries (Countries) and which geo codes are aggregates with members (Members).
    HubOrigin {
        dims: &'a BTreeMap<String, BTreeSet<String>>,
        countries: &'a BTreeSet<String>,
        aggregates: &'a BTreeSet<String>,
    },
    /// The finest split of a dimension into codes that add up to its total code in the fetched rows (classify's partition).
    #[allow(dead_code)] // to be wired: the composition chart's split (2e6b6189)
    Partition {
        table: &'a TableMeta,
        /// The fetched file as written, as for Shape.
        csv: &'a str,
        dim: &'a str,
        total: &'a str,
    },
    /// The tables worth a fetch as companions of `main`, best first, each with its catalogue title; nothing is fetched.
    CompanionShortlist {
        catalogue: &'a Opened,
        main: &'a str,
    },
    /// A fetched file's rows as the companion overlap reads them: place, year (a month's year), unit, and whether the place
    /// is a country (an ISO code; a Eurostat or World Bank aggregate is not). A hub table's place is its origin code.
    CompanionRows {
        refs: &'a OpenedRefs,
        table: &'a TableMeta,
        csv: &'a str,
    },
    /// A fetched file's rows as the leaf fill reads them, one per observed value in file order: {src, table, dims, time,
    /// value}, the value as the file writes it. Eurostat SDMX-CSV: src "series:<table>/<key>:<period>:OBS_VALUE", the key the
    /// row's codes between LAST UPDATE and TIME_PERIOD joined by "."; World Bank (the cells worldbank_csv reads): src
    /// "series:<table>/<place>:<date>:value", dims the one place dimension "country" with its code as written (an aggregate
    /// such as WLD kept, as Eurostat's EU27_2020 is). A cell with no value is left out; a value that is not a finite number
    /// (NaN and inf included) stops the read.
    SeriesRows { table: &'a TableMeta, csv: &'a str },
    /// The companions kept: `rows` holds the fetched rows of the main and of each candidate that was fetched; a candidate
    /// with none is dropped. Each shortlisted candidate not kept comes back with why.
    Companions {
        catalogue: &'a Opened,
        main: &'a str,
        rows: &'a BTreeMap<String, Vec<CompanionRow>>,
    },
    /// The links of the main's event chain a story page fetches (next_companion::chain_links), in the chain's order.
    ChainLinks {
        catalogue: &'a Opened,
        main: &'a str,
    },
    /// The chain links kept (next_companion::chain_companions): `rows` holds the fetched rows of the main and of each link
    /// fetched, `on_page` the tables the page already has; each link not kept comes back with why.
    ChainCompanions {
        catalogue: &'a Opened,
        main: &'a str,
        on_page: &'a [&'a str],
        rows: &'a BTreeMap<String, Vec<CompanionRow>>,
    },
    /// One run of `DATA_PREPARE_TOOL` on the host the caller lends, with these arguments (a fetch, or the picks to register).
    DataPrepare {
        host: crate::next_flow::HostRun<'a>,
        args: Value,
    },
}

pub enum Reply<'a> {
    /// The handle and SOURCE.json of the directory (the original files and their hashes).
    Opened {
        catalogue: Box<Opened>,
        source: Value,
    },
    Ranking(Ranking),
    Names(Vec<String>),
    /// An aggregate's members, in the member list's order.
    Members(Vec<String>),
    /// The codes asked that name a country, in the order asked.
    Countries(Vec<String>),
    /// The target rows of a main table (Request::Targets).
    Targets(Vec<Value>),
    Table(Option<TableMeta>),
    Places(Vec<Place>),
    RankAsked(Option<RankAsked>),
    AsksLowest(bool),
    AsksTotal(bool),
    AsksTop(Option<(usize, bool)>),
    AsksSecond(Option<bool>),
    AsksFall(bool),
    LevelLine(Option<crate::answer_plan::LevelLine>),
    AsksPosition(bool),
    AskedWays(crate::answer_plan::AskedWays),
    ScopeRefused(Option<crate::l5geo::ScopeRefusal>),
    SplitAsk(crate::answer_plan::SplitAsk),
    AnswerPlan(Result<crate::answer_plan::Plan, String>),
    FamilyTable(Option<crate::l5geo::Candidate>),
    GroupBasis(Option<crate::l5geo::GroupBasis>),
    Refs(OpenedRefs),
    Shape(Shape),
    ZhNames {
        names: BTreeMap<String, String>,
        missing: Vec<String>,
    },
    TableZh(Option<String>),
    MeasureShort(Option<String>),
    /// AskedBeside: the ids of the quantities still asked.
    AskedIds(Vec<String>),
    /// Each code mapped (code -> iso3), and the codes asked that have none, in the order asked.
    Iso3 {
        iso3: BTreeMap<String, String>,
        missing: Vec<String>,
    },
    /// M49Groups: {"groups": [{"id", "name_zh", "members"}], "moved": [{"code", "from_zh", "to_zh"}], "missing": [code]}.
    M49Groups(Value),
    HeldProbe {
        url: String,
        reply: HeldFuture,
    },
    Held(Held),
    UnitAdditive(Option<bool>),
    /// Err names why the data proves no split; the caller keeps the total alone.
    Partition(Result<Partition, String>),
    Shortlist(Vec<(CompanionCandidate, String)>),
    Rows(Vec<CompanionRow>),
    SeriesRows(Vec<Value>),
    Companions(Vec<Companion>, Vec<(String, DropWhy)>),
    ChainLinks(Vec<ChainLink>),
    ChainCompanions(Vec<ChainCompanion>, Vec<(String, DropWhy)>),
    HubOrigin(Result<HubOrigin, HubMiss>),
    Run(crate::next_flow::ToolFuture<'a>),
}

/// The knowledge group's command. Opening a directory and reading a fetched file can fail; the other requests are pure, but
/// for the host tool's run, which the reply holds and the caller awaits.
pub fn call(request: Request<'_>) -> Result<Reply<'_>, String> {
    Ok(match request {
        Request::OpenCatalogue { dir } => {
            let source = std::fs::read_to_string(dir.join("SOURCE.json"))
                .map_err(|e| e.to_string())
                .and_then(|text| serde_json::from_str::<Value>(&text).map_err(|e| e.to_string()))
                .map_err(|e| format!("SOURCE.json cannot be read: {e}"))?;
            let raw = Raw::read(dir).map_err(|e| format!("the catalogue cannot be read: {e:#}"))?;
            Reply::Opened {
                catalogue: Box::new(Opened {
                    catalog: Catalog::from_raw(&raw),
                    companions: CompanionIndex::from_raw(&raw),
                }),
                source,
            }
        }
        Request::Top5 {
            catalogue,
            question,
            texts,
            months,
            latest_year,
            first_year,
        } => {
            Reply::Ranking(
                catalogue
                    .catalog
                    .top5(question, texts, months, latest_year, first_year),
            )
        }
        Request::PlacesOutside {
            catalogue,
            question,
            texts,
        } => Reply::Names(catalogue.catalog.places_outside(question, texts)),
        Request::Table { catalogue, id } => Reply::Table(catalogue.catalog.table(id)),
        Request::Economies { catalogue, codes } => {
            Reply::Countries(catalogue.catalog.economies(codes))
        }
        Request::Places {
            catalogue,
            question,
        } => Reply::Places(catalogue.catalog.places(question)),
        Request::RankAsked { question } => Reply::RankAsked(crate::l5geo::rank_asked_zh(question)),
        Request::AsksLowest { question } => {
            Reply::AsksLowest(crate::answer_plan::asks_lowest(question))
        }
        Request::AsksTotal { question } => {
            Reply::AsksTotal(crate::answer_plan::asks_total(question))
        }
        Request::AsksTop { question } => Reply::AsksTop(crate::answer_plan::asks_top(question)),
        Request::AsksSecond { question } => {
            Reply::AsksSecond(crate::answer_plan::asks_second(question))
        }
        Request::AsksFall { question } => Reply::AsksFall(crate::answer_plan::asks_fall(question)),
        Request::LevelLine { question } => {
            Reply::LevelLine(crate::answer_plan::level_line(question))
        }
        Request::AsksPosition { question } => {
            Reply::AsksPosition(crate::answer_plan::asks_position(question))
        }
        Request::AskedWays { question } => {
            Reply::AskedWays(crate::answer_plan::asked_ways(question))
        }
        Request::ScopeRefused {
            question,
            this_year,
        } => {
            // a registry that cannot be read holds no year: every future year refuses as before
            let years: Vec<i32> = crate::next_targets::targets()
                .map(|ts| ts.iter().map(|t| t.year).collect())
                .unwrap_or_default();
            Reply::ScopeRefused(crate::l5geo::scope_refused_targets_zh(
                question, this_year, &years,
            ))
        }
        Request::SplitAsk {
            catalogue,
            question,
        } => Reply::SplitAsk(crate::answer_plan::split_ask(&catalogue.catalog, question)),
        Request::FamilyTable {
            catalogue,
            question,
            family,
        } => Reply::FamilyTable(catalogue.catalog.family_table(question, family)),
        Request::AnswerPlan {
            catalogue,
            question,
            reply,
        } => {
            let ask = crate::answer_plan::split_ask(&catalogue.catalog, question);
            Reply::AnswerPlan(
                crate::answer_plan::check_reply(&ask, reply)
                    .map(|()| crate::answer_plan::plan_for(&catalogue.catalog, question, reply)),
            )
        }
        Request::GroupBasis {
            catalogue,
            question,
            years,
            places,
        } => Reply::GroupBasis(catalogue.catalog.group_basis(question, years, places)),
        Request::OpenRefs { dir } => Reply::Refs(OpenedRefs {
            refs: classify::load_refs(dir)
                .map_err(|e| format!("the reference lists cannot be read: {e}"))?,
        }),
        Request::Shape {
            refs,
            table,
            csv,
            ask,
        } => {
            let input = sdmx_csv(table, csv)?;
            let default = classify::Ask::default();
            let roles = classify::classify(&input, &refs.refs, ask.unwrap_or(&default));
            let mut slice = Slice::new();
            let mut present: Vec<(String, Vec<String>)> = Vec::new();
            let periods: BTreeSet<String> = input.rows.iter().filter_map(|r| r.1.clone()).collect();
            let columns = input.dims.iter().map(|d| (d.id.clone(), d.codes.clone()));
            for (dim, codes) in columns.chain([("time".to_string(), periods.into_iter().collect())])
            {
                match codes.as_slice() {
                    [] => {}
                    [one] => {
                        slice.insert(dim, one.clone());
                    }
                    _ => present.push((dim, codes)),
                }
            }
            let varying: Vec<(&str, &[String])> = present
                .iter()
                .map(|(d, c)| (d.as_str(), c.as_slice()))
                .collect();
            Reply::Shape(classify::varying(&roles, &slice, &varying))
        }
        Request::ZhNames { scheme, codes } => {
            let table = match name_tables()?.get(scheme) {
                Some(table) => table,
                None => code_names()?.get(scheme).ok_or_else(|| {
                    format!("the name table has no scheme '{scheme}' (iso2, iso3 or a dimension code-names-zh.json lists)")
                })?,
            };
            let (mut names, mut missing) = (BTreeMap::new(), Vec::new());
            for code in codes.iter().map(|c| c.trim()) {
                match table.get(code) {
                    Some(zh) => {
                        names.insert(code.to_string(), zh.clone());
                    }
                    None if !missing.iter().any(|m| m == code) => missing.push(code.to_string()),
                    None => {}
                }
            }
            Reply::ZhNames { names, missing }
        }
        Request::TableZh { id } => Reply::TableZh(table_names()?.get(id).cloned()),
        Request::MeasureShort { id } => Reply::MeasureShort(crate::l5geo::family_zh_of_table(id)),
        Request::AskedBeside { question, table } => {
            Reply::AskedIds(crate::l5geo::asked_beside_table(
                question,
                table,
                table_names()?.get(table).map(String::as_str),
            ))
        }
        Request::Iso3Of { codes } => {
            let iso3_of = iso3_table()?;
            let (mut iso3, mut missing) = (BTreeMap::new(), Vec::new());
            for code in codes.iter().map(|c| c.trim()) {
                let three = code.len() == 3 && code.bytes().all(|b| b.is_ascii_uppercase());
                match if three {
                    Some(code)
                } else {
                    iso3_of.get(code).map(String::as_str)
                } {
                    Some(c) => {
                        iso3.insert(code.to_string(), c.to_string());
                    }
                    None if !missing.iter().any(|m| m == code) => missing.push(code.to_string()),
                    None => {}
                }
            }
            Reply::Iso3 { iso3, missing }
        }
        Request::M49Groups { codes } => Reply::M49Groups(m49_groups(codes)?),
        Request::HeldSeries { table, filters } => {
            let url = held_url(table, filters);
            Reply::HeldProbe {
                reply: held_get(held_client()?, url.clone()),
                url,
            }
        }
        Request::ReadHeld { status, body } => Reply::Held(read_held(status, body)),
        Request::UnitAdditive { code } => Reply::UnitAdditive(classify::unit_additive(code)),
        Request::Members { refs, aggregate } => Reply::Members(
            refs.refs
                .members
                .get(aggregate)
                .cloned()
                .ok_or_else(|| format!("the member list has no aggregate {aggregate}"))?,
        ),
        Request::Targets { main } => Reply::Targets(crate::next_targets::target_rows(main)?),
        Request::Countries { refs, codes } => Reply::Countries(
            codes
                .iter()
                .filter(|c| classify::country_code(c, &refs.refs))
                .cloned()
                .collect(),
        ),
        Request::Partition {
            table,
            csv,
            dim,
            total,
        } => Reply::Partition(classify::partition(&sdmx_csv(table, csv)?, dim, total)),
        Request::CompanionShortlist { catalogue, main } => Reply::Shortlist(
            catalogue
                .companions
                .shortlist(main)
                .into_iter()
                .map(|c| {
                    let title = catalogue.catalog.title(&c.id).unwrap_or_default();
                    (c, title)
                })
                .collect(),
        ),
        Request::CompanionRows { refs, table, csv } => {
            Reply::Rows(companion_rows(&refs.refs, table, csv)?)
        }
        Request::SeriesRows { table, csv } => Reply::SeriesRows(series_rows(table, csv)?),
        Request::Companions {
            catalogue,
            main,
            rows,
        } => {
            let (kept, dropped) = next_companion::companions(&catalogue.companions, main, &|id| {
                rows.get(id).cloned()
            });
            Reply::Companions(kept, dropped)
        }
        Request::ChainLinks { catalogue, main } => {
            Reply::ChainLinks(next_companion::chain_links(&catalogue.companions, main))
        }
        Request::ChainCompanions {
            catalogue,
            main,
            on_page,
            rows,
        } => {
            let (kept, dropped) =
                next_companion::chain_companions(&catalogue.companions, main, on_page, &|id| {
                    rows.get(id).cloned()
                });
            Reply::ChainCompanions(kept, dropped)
        }
        Request::HubOrigin {
            dims,
            countries,
            aggregates,
        } => Reply::HubOrigin(hub_origin(dims, countries, aggregates)),
        Request::DataPrepare { host, args } => Reply::Run(host(DATA_PREPARE_TOOL, args)),
    })
}

/// A fetched file read for the companion overlap: one row per value, its place, its period's year, its unit (Eurostat) and
/// whether the place is a country (Eurostat: an ISO code classify's list holds; World Bank: a listed country, not an
/// aggregate). A period with no year is left out.
fn companion_rows(
    refs: &classify::Refs,
    table: &TableMeta,
    csv: &str,
) -> Result<Vec<CompanionRow>, String> {
    let input = sdmx_csv(table, csv)?;
    let at = |id: &str| input.dims.iter().position(|d| d.id == id);
    let (geo, unit) = if table.worldbank {
        (Some(0), None)
    } else {
        (at("geo"), at("unit"))
    };
    let geo = geo.ok_or("the fetched file has no geo column")?;
    let via = if table.worldbank {
        None
    } else {
        let mut dims: BTreeMap<String, BTreeSet<String>> = BTreeMap::new();
        for (codes, _, _) in &input.rows {
            for (d, c) in input.dims.iter().zip(codes) {
                dims.entry(d.id.clone()).or_default().insert(c.clone());
            }
        }
        let countries = dims
            .values()
            .flatten()
            .filter(|c| classify::country_code(c, refs))
            .cloned()
            .collect();
        let aggregates = dims
            .get("geo")
            .into_iter()
            .flatten()
            .filter(|g| refs.members.contains_key(*g))
            .cloned()
            .collect();
        hub_origin(&dims, &countries, &aggregates)
            .ok()
            .map(|h| h.origin)
    };
    let place_at = match &via {
        Some(origin) => at(origin).ok_or("the fetched file has no column for its origin")?,
        None => geo,
    };
    Ok(input
        .rows
        .iter()
        .filter_map(|(codes, period, _)| {
            let year = period.as_deref()?.get(..4)?.parse().ok()?;
            let place = codes.get(place_at)?.clone();
            let country = if table.worldbank {
                refs.wb.get(&place).is_some_and(|(_, aggregate)| !aggregate)
            } else if via.is_some() {
                classify::country_code(&place, refs)
            } else {
                refs.iso2.contains(&place)
            };
            Some(CompanionRow {
                geo: place,
                year,
                unit: unit.and_then(|u| codes.get(u).cloned()),
                country,
                via: via.clone(),
            })
        })
        .collect())
}

/// The one rule for a hub table (the ring page's shape and the companion overlap both ask it): the dimension whose codes
/// hold at least two countries is the origin, and it must be the only one (geo counted when it holds more than one code);
/// the table's geo must then be one code, an aggregate with members, the hub. `dims` holds each dimension's codes,
/// `countries` the codes among them that name a country, `aggregates` the geo codes that have members. No hub is listed by
/// name: whether a page can draw one is the visual group's to say.
pub fn hub_origin(
    dims: &BTreeMap<String, BTreeSet<String>>,
    countries: &BTreeSet<String>,
    aggregates: &BTreeSet<String>,
) -> Result<HubOrigin, HubMiss> {
    let holds = |codes: &BTreeSet<String>| {
        codes.len() > 1 && codes.iter().filter(|c| countries.contains(*c)).count() >= 2
    };
    let mut origins: Vec<String> = dims
        .iter()
        .filter(|(d, c)| d.as_str() != "geo" && holds(c))
        .map(|(d, _)| d.clone())
        .collect();
    let geo: Vec<String> = dims.get("geo").into_iter().flatten().cloned().collect();
    if dims.get("geo").is_some_and(holds) {
        origins.push("geo".into());
    }
    let origin = match <[String; 1]>::try_from(origins) {
        Ok([one]) => one,
        Err(none) if none.is_empty() => return Err(HubMiss::NoOrigin),
        Err(many) => return Err(HubMiss::ManyOrigins(many)),
    };
    match geo.as_slice() {
        [hub] if aggregates.contains(hub) => Ok(HubOrigin {
            hub: hub.clone(),
            origin,
        }),
        _ => Err(HubMiss::NoHub(geo)),
    }
}

/// Request::SeriesRows: the file's columns as sdmx_csv reads them (a World Bank file's as worldbank_csv does, from the same
/// cells), each value kept as written.
fn series_rows(table: &TableMeta, csv: &str) -> Result<Vec<Value>, String> {
    if table.worldbank {
        return worldbank_cells(csv)?
            .cells
            .into_iter()
            .map(|(line, place, date, v)| {
                if !v.parse::<f64>().is_ok_and(f64::is_finite) {
                    return Err(format!("line {line}: {WB_VALUE} {v} is not a number"));
                }
                Ok(json!({"src": format!("series:{}/{place}:{date}:{WB_VALUE}", table.id), "table": table.id,
                    "dims": {WB_COUNTRY: place}, "time": date, "value": v}))
            })
            .collect();
    }
    let mut lines = csv.lines().filter(|l| !l.trim().is_empty());
    let header = fields(lines.next().ok_or("the fetched file is empty")?);
    let at = |name: &str| {
        header
            .iter()
            .position(|h| h == name)
            .ok_or(format!("the fetched file has no {name} column"))
    };
    let (first, time, value) = (at("LAST UPDATE")? + 1, at("TIME_PERIOD")?, at("OBS_VALUE")?);
    if first >= time {
        return Err("the fetched file has no dimension column before TIME_PERIOD".into());
    }
    let mut rows = Vec::new();
    for (n, line) in lines.enumerate() {
        let f = fields(line);
        if f.len() < header.len() {
            return Err(format!(
                "line {} of the fetched file has {} fields, the header {}",
                n + 2,
                f.len(),
                header.len()
            ));
        }
        let v = f[value].trim();
        if v.is_empty() {
            continue;
        }
        if !v.parse::<f64>().is_ok_and(f64::is_finite) {
            return Err(format!("line {}: OBS_VALUE {v} is not a number", n + 2));
        }
        let dims: serde_json::Map<String, Value> = (first..time)
            .map(|i| (header[i].clone(), json!(f[i])))
            .collect();
        let key = f[first..time].join(".");
        rows.push(json!({"src": format!("series:{}/{key}:{}:OBS_VALUE", table.id, f[time]), "table": table.id,
            "dims": dims, "time": f[time], "value": v}));
    }
    Ok(rows)
}

/// The probe's URL: series keys only (no attribute, no value), one `c[dim]=a,b` filter per fixed dimension.
fn held_url(table: &str, filters: &[(String, Vec<String>)]) -> String {
    let mut url = format!("{HELD_BASE}/{table}/1.0/*?attributes=none&measures=none&format=csvdata");
    for (dim, codes) in filters {
        url.push_str(&format!("&c[{dim}]={}", codes.join(",")));
    }
    url
}

/// The probe itself: it holds the client and the URL only, so awaiting it, which the flow does outside any writer door
/// (the knowledge group has one entry, `call`), can do nothing but this one GET.
fn held_get(client: reqwest::Client, url: String) -> HeldFuture {
    Box::pin(async move {
        let reply = client.get(&url).send().await.map_err(|e| e.to_string())?;
        let status = reply.status().as_u16();
        let body = reply.text().await.map_err(|e| e.to_string())?;
        Ok((status, body))
    })
}

/// The probe's client: HELD_TIMEOUT, and the proxy the environment names or none (reqwest's own system-proxy discovery is
/// unsafe in a headless process, llm/client.rs).
fn held_client() -> Result<reqwest::Client, String> {
    let proxy = [
        "HTTPS_PROXY",
        "https_proxy",
        "HTTP_PROXY",
        "http_proxy",
        "ALL_PROXY",
        "all_proxy",
    ]
    .into_iter()
    .find_map(|name| std::env::var(name).ok().filter(|v| !v.trim().is_empty()));
    let builder = reqwest::Client::builder().timeout(HELD_TIMEOUT);
    let builder = match proxy {
        Some(proxy) => builder.proxy(reqwest::Proxy::all(proxy).map_err(|e| e.to_string())?),
        None => builder.no_proxy(),
    };
    builder.build().map_err(|e| e.to_string())
}

fn read_held(status: u16, body: &str) -> Held {
    if status != 200 {
        return Held::Unprobed(format!("HTTP {status}"));
    }
    let mut lines = body.lines().filter(|l| !l.trim().is_empty());
    let header: Vec<&str> = lines.next().unwrap_or("").split(',').collect();
    if header.len() <= HELD_LEAD.len()
        || header[..HELD_LEAD.len()] != HELD_LEAD
        || body.contains('"')
    {
        return Held::Unprobed(format!(
            "HTTP 200 that is not a csvdata series list ({} bytes, starting {:?})",
            body.len(),
            body.chars().take(60).collect::<String>()
        ));
    }
    let dims: Vec<String> = header[HELD_LEAD.len()..]
        .iter()
        .map(|d| d.to_string())
        .collect();
    let mut keys = Vec::new();
    for line in lines {
        let cells: Vec<&str> = line.split(',').collect();
        if cells.len() != header.len() {
            return Held::Unprobed(format!(
                "a series row has {} cells, the header {}",
                cells.len(),
                header.len()
            ));
        }
        keys.push(
            cells[HELD_LEAD.len()..]
                .iter()
                .map(|c| c.to_string())
                .collect(),
        );
    }
    Held::Series { dims, keys }
}

/// The iso2 and iso3 name tables: code to name.
type NameTables = BTreeMap<&'static str, BTreeMap<String, String>>;

/// The iso2 and iso3 tables of economy-names.json as economy_names.mjs builds them: economies and territories by iso2,
/// aggregates too by iso3, then the listed aliases, then the except codes by iso2 (an alias that names no entry, or an alias
/// or except code that shadows a code, is a broken table).
fn name_tables() -> Result<&'static NameTables, String> {
    static TABLES: OnceLock<Result<NameTables, String>> = OnceLock::new();
    TABLES
        .get_or_init(|| {
            let asset: Value = serde_json::from_str(ECONOMY_NAMES).map_err(|e| format!("economy-names.json: {e}"))?;
            let list = |key: &str| asset[key].as_array().cloned().unwrap_or_default();
            let (places, aggregates) = ([list("economies"), list("territories")].concat(), list("aggregates"));
            let by = |entries: &[Value], key: &str| -> BTreeMap<String, String> {
                entries
                    .iter()
                    .filter_map(|e| Some((e[key].as_str()?.to_string(), e["zh"].as_str()?.to_string())))
                    .collect()
            };
            let mut tables = BTreeMap::from([("iso2", by(&places, "iso2")), ("iso3", by(&[places, aggregates].concat(), "iso3"))]);
            for alias in list("aliases") {
                let (mode, name, target) = (alias["mode"].as_str().unwrap_or(""), alias["alias"].as_str().unwrap_or(""), alias["target"].as_str().unwrap_or(""));
                let table = tables.get_mut(mode).ok_or_else(|| format!("economy-names.json: alias '{name}' has mode '{mode}'"))?;
                let zh = table.get(target).cloned().ok_or_else(|| format!("economy-names.json: alias '{name}' targets '{target}', which is not a {mode} code"))?;
                if table.insert(name.to_string(), zh).is_some() {
                    return Err(format!("economy-names.json: alias '{name}' shadows a primary {mode} code"));
                }
            }
            let iso2 = tables.get_mut("iso2").expect("the iso2 table");
            for place in list("except_places") {
                let (code, zh) = (place["code"].as_str().unwrap_or(""), place["zh"].as_str().unwrap_or(""));
                if iso2.insert(code.to_string(), zh.to_string()).is_some() {
                    return Err(format!("economy-names.json: except code '{code}' shadows an iso2 code"));
                }
            }
            Ok(tables)
        })
        .as_ref()
        .map_err(Clone::clone)
}

/// The reviewed table names by id (TABLE_NAMES): each entry an id, a name and zh_source "reviewed" with its date; any other
/// entry, or an id twice, is a broken file.
fn table_names() -> Result<&'static BTreeMap<String, String>, String> {
    static NAMES: OnceLock<Result<BTreeMap<String, String>, String>> = OnceLock::new();
    NAMES
        .get_or_init(|| {
            let file: Value = serde_json::from_str(TABLE_NAMES)
                .map_err(|e| format!("table-names-zh.json: {e}"))?;
            let mut names = BTreeMap::new();
            for t in file["tables"].as_array().into_iter().flatten() {
                let (Some(id), Some(zh), Some("reviewed"), Some(_)) = (
                    t["id"].as_str(),
                    t["zh"].as_str(),
                    t["zh_source"].as_str(),
                    t["reviewed"].as_str(),
                ) else {
                    return Err(format!(
                        "table-names-zh.json: {t} is not an id with a reviewed name and its date"
                    ));
                };
                if names.insert(id.to_string(), zh.to_string()).is_some() {
                    return Err(format!("table-names-zh.json: {id} is listed twice"));
                }
            }
            Ok(names)
        })
        .as_ref()
        .map_err(Clone::clone)
}

/// The reviewed names of each dimension's codes: dimension, then code, then name.
type NamesByDimension = BTreeMap<String, BTreeMap<String, String>>;

/// The reviewed code names by dimension (CODE_NAMES), read as table_names reads table-names-zh.json: each dimension of
/// `dims` a table (empty while none is reviewed), each entry of `codes` a listed dimension, a code, a name and zh_source
/// "reviewed" with its date; any other entry, or a code listed twice, is a broken file.
fn code_names() -> Result<&'static NamesByDimension, String> {
    static NAMES: OnceLock<Result<NamesByDimension, String>> = OnceLock::new();
    NAMES
        .get_or_init(|| read_code_names(CODE_NAMES))
        .as_ref()
        .map_err(Clone::clone)
}

/// A code-names-zh.json text read by dimension (code_names).
fn read_code_names(text: &str) -> Result<BTreeMap<String, BTreeMap<String, String>>, String> {
    let file: Value = serde_json::from_str(text).map_err(|e| format!("code-names-zh.json: {e}"))?;
    let mut names: BTreeMap<String, BTreeMap<String, String>> = BTreeMap::new();
    for dim in file["dims"].as_array().into_iter().flatten() {
        let dim = dim
            .as_str()
            .ok_or_else(|| format!("code-names-zh.json: dims holds {dim}, not a dimension id"))?;
        names.insert(dim.to_string(), BTreeMap::new());
    }
    for c in file["codes"].as_array().into_iter().flatten() {
        let (Some(dim), Some(code), Some(zh), Some("reviewed"), Some(_)) = (
            c["dim"].as_str(),
            c["code"].as_str(),
            c["zh"].as_str(),
            c["zh_source"].as_str(),
            c["reviewed"].as_str(),
        ) else {
            return Err(format!("code-names-zh.json: {c} is not a dimension's code with a reviewed name and its date"));
        };
        let table = names.get_mut(dim).ok_or_else(|| {
            format!("code-names-zh.json: {c} names a dimension dims does not list")
        })?;
        if table.insert(code.to_string(), zh.to_string()).is_some() {
            return Err(format!("code-names-zh.json: {dim} {code} is listed twice"));
        }
    }
    Ok(names)
}

/// The name table's iso2 to iso3 (economy-names.json economies and territories, then its iso2 aliases EL and UK to their
/// targets' iso3); an alias whose target has no iso3 is a broken table.
/// The codes grouped by M49 sub-region (Request::M49Groups): the groups in sub-region code order, each with its Chinese
/// name as the UN prints it and its members in the order asked; the countries an override moved (the UN's sub-region and
/// the one it was placed in, by name); the codes with no iso3 or no sub-region.
fn m49_groups(codes: &[String]) -> Result<Value, String> {
    let m49: Value =
        serde_json::from_str(M49_REGIONS).map_err(|e| format!("m49-regions.json: {e}"))?;
    let over: Value =
        serde_json::from_str(M49_OVERRIDES).map_err(|e| format!("m49-overrides.json: {e}"))?;
    let iso3_of = iso3_table()?;
    let sub_of: BTreeMap<&str, &str> = m49["countries"]
        .as_array()
        .into_iter()
        .flatten()
        .filter_map(|c| Some((c["iso3"].as_str()?, c["sub_region"].as_str()?)))
        .collect();
    let name_of = |id: &str| -> Result<String, String> {
        m49["regions"][id]["name_zh"]
            .as_str()
            .map(str::to_string)
            .ok_or_else(|| format!("m49-regions.json names no sub-region {id}"))
    };
    let (mut at, mut missing): (Vec<(String, String, String)>, Vec<String>) =
        (Vec::new(), Vec::new());
    for code in codes.iter().map(|c| c.trim()) {
        let three = code.len() == 3 && code.bytes().all(|b| b.is_ascii_uppercase());
        let iso3 = if three {
            Some(code)
        } else {
            iso3_of.get(code).map(String::as_str)
        };
        match iso3.and_then(|i| Some((i, *sub_of.get(i)?))) {
            Some((i, sub)) if !at.iter().any(|(c, _, _)| c == code) => {
                at.push((code.to_string(), i.to_string(), sub.to_string()))
            }
            Some(_) => {}
            None if !missing.iter().any(|m| m == code) => missing.push(code.to_string()),
            None => {}
        }
    }
    let mut moved = Vec::new();
    for o in over["overrides"].as_array().into_iter().flatten() {
        let (Some(iso3), Some(to)) = (o["iso3"].as_str(), o["sub_region"].as_str()) else {
            return Err("m49-overrides.json: an override names no iso3 or sub_region".into());
        };
        let Some(k) = at.iter().position(|(_, i, _)| i == iso3) else {
            continue;
        };
        let from = at[k].2.clone();
        let alone = at.iter().filter(|(_, _, s)| *s == from).count() == 1;
        if from == to || (o["when_alone"].as_bool() == Some(true) && !alone) {
            continue;
        }
        moved.push(json!({"code": at[k].0, "from_zh": name_of(&from)?, "to_zh": name_of(to)?}));
        at[k].2 = to.to_string();
    }
    let subs: BTreeSet<&str> = at.iter().map(|(_, _, s)| s.as_str()).collect();
    let mut groups = Vec::new();
    for sub in subs {
        let members: Vec<&str> = at
            .iter()
            .filter(|(_, _, s)| s == sub)
            .map(|(c, _, _)| c.as_str())
            .collect();
        groups.push(json!({"id": sub, "name_zh": name_of(sub)?, "members": members}));
    }
    Ok(json!({"groups": groups, "moved": moved, "missing": missing}))
}

fn iso3_table() -> Result<&'static BTreeMap<String, String>, String> {
    static TABLE: OnceLock<Result<BTreeMap<String, String>, String>> = OnceLock::new();
    TABLE
        .get_or_init(|| {
            let names: Value = serde_json::from_str(ECONOMY_NAMES)
                .map_err(|e| format!("economy-names.json: {e}"))?;
            let list = |key: &str| names[key].as_array().cloned().unwrap_or_default();
            let mut iso3_of: BTreeMap<String, String> = [list("economies"), list("territories")]
                .concat()
                .iter()
                .filter_map(|e| {
                    Some((
                        e["iso2"].as_str()?.to_string(),
                        e["iso3"].as_str()?.to_string(),
                    ))
                })
                .collect();
            for alias in list("aliases").iter().filter(|a| a["mode"] == "iso2") {
                let (name, target) = (
                    alias["alias"].as_str().unwrap_or(""),
                    alias["target"].as_str().unwrap_or(""),
                );
                let iso3 = iso3_of.get(target).cloned().ok_or_else(|| {
                    format!(
                        "economy-names.json: alias '{name}' targets '{target}', which has no iso3"
                    )
                })?;
                iso3_of.insert(name.to_string(), iso3);
            }
            Ok(iso3_of)
        })
        .as_ref()
        .map_err(Clone::clone)
}

/// One CSV line split on commas, a quoted field kept whole ("" inside it is one quote).
fn fields(line: &str) -> Vec<String> {
    let mut out = vec![String::new()];
    let mut quoted = false;
    let mut chars = line.chars().peekable();
    while let Some(c) = chars.next() {
        match c {
            '"' if quoted && chars.peek() == Some(&'"') => {
                chars.next();
                out.last_mut().expect("one field").push('"');
            }
            '"' => quoted = !quoted,
            ',' if !quoted => out.push(String::new()),
            _ => out.last_mut().expect("one field").push(c),
        }
    }
    out
}

/// Eurostat's flag for a cell with no value because the data cannot exist (classify reads it as 0 in the self-check only).
const CANNOT_EXIST: &str = "m";

/// A fetched Eurostat SDMX-CSV file as classify's input: the dimensions are the columns between LAST UPDATE and TIME_PERIOD,
/// each with the codes the file holds in the metabase's order (a code the metabase does not list follows, in file order).
/// A cell with no value is kept only when flagged as data that cannot exist; a value that is not a number stops the read.
fn sdmx_csv(table: &TableMeta, csv: &str) -> Result<TableInput, String> {
    if table.worldbank {
        return worldbank_csv(table, csv);
    }
    let mut lines = csv.lines().filter(|l| !l.trim().is_empty());
    let header = fields(lines.next().ok_or("the fetched file is empty")?);
    let at = |name: &str| {
        header
            .iter()
            .position(|h| h == name)
            .ok_or(format!("the fetched file has no {name} column"))
    };
    let (first, time, value) = (at("LAST UPDATE")? + 1, at("TIME_PERIOD")?, at("OBS_VALUE")?);
    let flag = header.iter().position(|h| h == "OBS_FLAG");
    if first >= time {
        return Err("the fetched file has no dimension column before TIME_PERIOD".into());
    }
    let mut seen: Vec<Vec<String>> = vec![Vec::new(); time - first];
    let mut rows = Vec::new();
    let mut zero_cells = Vec::new();
    for (n, line) in lines.enumerate() {
        let f = fields(line);
        if f.len() < header.len() {
            return Err(format!(
                "line {} of the fetched file has {} fields, the header {}",
                n + 2,
                f.len(),
                header.len()
            ));
        }
        let codes: Vec<String> = f[first..time].to_vec();
        for (known, code) in seen.iter_mut().zip(&codes) {
            if !known.contains(code) {
                known.push(code.clone());
            }
        }
        let period = Some(f[time].clone()).filter(|p| !p.is_empty());
        match f[value].trim() {
            "" if flag.is_some_and(|i| f[i].trim() == CANNOT_EXIST) => {
                zero_cells.push((codes, period))
            }
            "" => {}
            v => rows.push((
                codes,
                period,
                v.parse::<f64>()
                    .map_err(|_| format!("line {}: OBS_VALUE {v} is not a number", n + 2))?,
            )),
        }
    }
    let dims = header[first..time]
        .iter()
        .zip(seen)
        .map(|(id, in_file)| {
            let listed: Vec<&String> = table
                .dims
                .iter()
                .find(|(d, _)| d == id)
                .map(|(_, c)| c.iter().map(|(code, _)| code).collect())
                .unwrap_or_default();
            let mut codes: Vec<String> = listed
                .into_iter()
                .filter(|c| in_file.contains(c))
                .cloned()
                .collect();
            codes.extend(
                in_file
                    .into_iter()
                    .filter(|c| !codes.contains(c))
                    .collect::<Vec<_>>(),
            );
            DimInput {
                id: id.clone(),
                codes,
            }
        })
        .collect();
    Ok(TableInput {
        provider: "eurostat".into(),
        dataset: table.id.clone(),
        dims,
        rows,
        zero_cells,
    })
}

/// The columns of the World Bank file newsroom.ts writes (country, country_name, region, date, value): the place code, the time
/// and the value. The name and the region are labels of the place, not dimensions.
const WB_COUNTRY: &str = "country";
const WB_DATE: &str = "date";
const WB_VALUE: &str = "value";

/// A fetched World Bank file's cells: the place codes it holds in file order, and each cell with a value as (its line, place,
/// date, value trimmed and as written). The World Bank has no flags, so a row with no value is no cell; a line short of the
/// header stops the read. worldbank_csv and series_rows both read a World Bank file through it, so they read the same cells.
struct WbCells {
    places: Vec<String>,
    cells: Vec<(usize, String, String, String)>,
}

fn worldbank_cells(csv: &str) -> Result<WbCells, String> {
    let mut lines = csv.lines().filter(|l| !l.trim().is_empty());
    let header = fields(lines.next().ok_or("the fetched file is empty")?);
    let at = |name: &str| {
        header
            .iter()
            .position(|h| h == name)
            .ok_or(format!("the fetched file has no {name} column"))
    };
    let (place, time, value) = (at(WB_COUNTRY)?, at(WB_DATE)?, at(WB_VALUE)?);
    let mut read = WbCells {
        places: Vec::new(),
        cells: Vec::new(),
    };
    for (n, line) in lines.enumerate() {
        let f = fields(line);
        if f.len() < header.len() {
            return Err(format!(
                "line {} of the fetched file has {} fields, the header {}",
                n + 2,
                f.len(),
                header.len()
            ));
        }
        if !read.places.contains(&f[place]) {
            read.places.push(f[place].clone());
        }
        match f[value].trim() {
            "" => {}
            v => read
                .cells
                .push((n + 2, f[place].clone(), f[time].clone(), v.to_string())),
        }
    }
    Ok(read)
}

/// A fetched World Bank file as classify's input: one dimension, the country, with the codes the file holds in the catalogue's
/// order (a code the catalogue does not list follows, in file order). The World Bank has no flags, so a row with no value is left
/// out; a value that is not a number stops the read.
fn worldbank_csv(table: &TableMeta, csv: &str) -> Result<TableInput, String> {
    let WbCells {
        places: in_file,
        cells,
    } = worldbank_cells(csv)?;
    let rows = cells
        .into_iter()
        .map(|(line, place, date, v)| {
            let value = v
                .parse::<f64>()
                .map_err(|_| format!("line {line}: {WB_VALUE} {v} is not a number"))?;
            Ok((vec![place], Some(date).filter(|p| !p.is_empty()), value))
        })
        .collect::<Result<Vec<_>, String>>()?;
    let mut codes: Vec<String> = table
        .places
        .iter()
        .map(|(_, id)| id)
        .filter(|id| in_file.contains(id))
        .cloned()
        .collect();
    codes.extend(
        in_file
            .into_iter()
            .filter(|c| !codes.contains(c))
            .collect::<Vec<_>>(),
    );
    Ok(TableInput {
        provider: "worldbank".into(),
        dataset: table.id.strip_suffix("@2").unwrap_or(&table.id).to_string(),
        dims: vec![DimInput {
            id: WB_COUNTRY.into(),
            codes,
        }],
        rows,
        zero_cells: Vec::new(),
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn read(status: u16, body: &str) -> Held {
        match call(Request::ReadHeld { status, body }) {
            Ok(Reply::Held(held)) => held,
            _ => panic!("no held reply"),
        }
    }

    /// The replies measured 10-28 on nrg_cb_pem: a 200 with series, a 200 with the header only (held codes, no series), a 400
    /// (a code the table does not hold), a 404 (no such table) and an asynchronous or HTML reply.
    #[test]
    fn only_a_200_csvdata_reply_is_series_and_a_header_alone_is_none() {
        let body = "STRUCTURE,STRUCTURE_ID,freq,siec,unit,geo\r\ndataflow,ESTAT:NRG_CB_PEM(1.0),M,C0000,GWH,DE\r\ndataflow,ESTAT:NRG_CB_PEM(1.0),M,C0000,PC,DE\r\n";
        assert_eq!(
            read(200, body),
            Held::Series {
                dims: ["freq", "siec", "unit", "geo"].map(str::to_string).to_vec(),
                keys: vec![
                    ["M", "C0000", "GWH", "DE"].map(str::to_string).to_vec(),
                    ["M", "C0000", "PC", "DE"].map(str::to_string).to_vec()
                ],
            }
        );
        assert_eq!(
            read(200, "STRUCTURE,STRUCTURE_ID,freq,siec,unit,geo\r\n"),
            Held::Series {
                dims: ["freq", "siec", "unit", "geo"].map(str::to_string).to_vec(),
                keys: Vec::new()
            }
        );
        let fault = "<?xml version=\"1.0\"?><S:Fault><faultcode>150</faultcode></S:Fault>";
        for (status, body) in [
            (400, fault),
            (404, fault),
            (413, ""),
            (200, fault),
            (200, "<html>queued</html>"),
            (200, ""),
            (200, "STRUCTURE,STRUCTURE_ID\n"),
        ] {
            assert!(
                matches!(read(status, body), Held::Unprobed(_)),
                "{status} {body}"
            );
        }
        assert!(
            matches!(
                read(200, "STRUCTURE,STRUCTURE_ID,freq,geo\ndataflow,X,A\n"),
                Held::Unprobed(_)
            ),
            "a short row"
        );
    }

    #[test]
    fn the_probe_url_names_each_fixed_dimension_and_asks_for_series_keys_only() {
        let filters = [
            ("freq".to_string(), vec!["M".to_string()]),
            ("geo".to_string(), vec!["DE".to_string(), "FR".to_string()]),
        ];
        assert_eq!(
            held_url("nrg_cb_pem", &filters),
            format!("{HELD_BASE}/nrg_cb_pem/1.0/*?attributes=none&measures=none&format=csvdata&c[freq]=M&c[geo]=DE,FR")
        );
    }

    /// sdg_07_40, the 73 tables reviewed on 2026-10-31 and nrg_ind_id (2026-11-10) and the three event-chain tables (2026-11-22) have the names the owner reviewed; a table the file does not list
    /// has none (its English title stays), and an id is matched exactly. Ten reviewed names hold a digit: they are listed as
    /// reviewed, and the source line still prints none of them (next_run source_line, its digit check).
    #[test]
    fn a_table_gets_its_reviewed_chinese_name_or_none() {
        let zh = |id: &str| match call(Request::TableZh { id }) {
            Ok(Reply::TableZh(name)) => name,
            _ => panic!("not a table name"),
        };
        assert_eq!(
            zh("sdg_07_40").as_deref(),
            Some("可再生能源在最终能源消费总量中的占比（按部门）")
        );
        assert_eq!(zh("nrg_ind_ren").as_deref(), Some("可再生能源占比"));
        assert_eq!(zh("nrg_x"), None);
        assert_eq!(zh("SDG_07_40"), None);
        assert_eq!(zh("EG.FEC.RNEW.ZS@2"), None);
        let names = table_names().unwrap();
        let digits: Vec<&str> = names
            .iter()
            .filter(|(_, zh)| zh.chars().any(char::is_numeric))
            .map(|(id, _)| id.as_str())
            .collect();
        assert_eq!((names.len(), digits.len()), (81, 10), "{digits:?}");
        let file: Value = serde_json::from_str(TABLE_NAMES).unwrap();
        let dated = |d: &str| {
            file["tables"]
                .as_array()
                .unwrap()
                .iter()
                .filter(|t| t["reviewed"] == d)
                .count()
        };
        // the three World Bank tables of sample A, reviewed 11-16 (人口，总数; 人均 GDP（现价美元）; 城镇人口（占总人口比例）)
        assert_eq!(
            (
                dated("2026-10-30"),
                dated("2026-10-31"),
                dated("2026-11-16")
            ),
            (1, 73, 3)
        );
        // the three tables of the event-chain sample, reviewed 11-22 (owner 19:29: household electricity prices (half-yearly);
        // greenhouse gas emissions (by source sector); renewable and waste electricity generating capacity)
        assert_eq!(dated("2026-11-22"), 3);
        assert_eq!(zh("nrg_pc_204").as_deref(), Some("家庭用户电价（半年度）"));
        assert_eq!(
            zh("env_air_gge").as_deref(),
            Some("温室气体排放（按来源部门）")
        );
        assert_eq!(
            zh("nrg_inf_epcrw").as_deref(),
            Some("可再生能源和废弃物发电装机容量")
        );
        assert_eq!(zh("SP.POP.TOTL@2").as_deref(), Some("人口，总数"));
    }

    /// AskedBeside reads the chosen table's reviewed name from the file: a family word inside it is no second quantity,
    /// and a table the file names none for leaves every quantity the question asks for.
    #[test]
    fn asked_beside_reads_the_tables_reviewed_name() {
        let ids = |question: &str, table: &str| match call(Request::AskedBeside { question, table })
        {
            Ok(Reply::AskedIds(ids)) => ids,
            _ => panic!("not asked ids"),
        };
        assert_eq!(
            ids("各国 65岁和65岁以上的人口总数", "SP.POP.65UP.TO@2"),
            ["pop65"]
        );
        assert_eq!(
            ids("各国 65岁和65岁以上的人口总数", "SP.POP.65UP.FE.ZS@2"),
            ["pop65", "population"]
        );
        assert_eq!(
            ids("各国 65岁和65岁以上的人口总数", "nrg_x"),
            ["pop65", "population"]
        );
        // s3: the energy import dependency table's reviewed name holds the energy imports family's words
        assert!(ids("德国、法国、意大利二十年来的能源进口依存度", "nrg_ind_id").is_empty());
    }

    /// A composition's four groups of SIEC leaves (estat-parts.tsv group_en) are named by reviewed entries of their own
    /// dimension, siec_group, as a fuel is: the page prints a group by this name only.
    #[test]
    fn a_composition_group_is_named_by_a_reviewed_entry() {
        let codes: Vec<String> = ["fossil", "renewable", "nuclear", "other", "coal"]
            .iter()
            .map(|c| c.to_string())
            .collect();
        let Ok(Reply::ZhNames { names, missing }) = call(Request::ZhNames {
            scheme: "siec_group",
            codes: &codes,
        }) else {
            panic!("no names")
        };
        let got: Vec<(&str, &str)> = names
            .iter()
            .map(|(c, z)| (c.as_str(), z.as_str()))
            .collect();
        assert_eq!(
            got,
            [
                ("fossil", "化石能源"),
                ("nuclear", "核能"),
                ("other", "其他"),
                ("renewable", "可再生能源")
            ]
        );
        assert_eq!(missing, ["coal"]);
        // every group a registered leaf is in has its name
        let parts = include_str!("../runtime/pi/assets/estat-parts.tsv");
        let groups: BTreeSet<&str> = parts
            .lines()
            .skip(1)
            .filter_map(|l| l.split('\t').nth(7))
            .filter(|g| !g.is_empty())
            .collect();
        assert_eq!(
            groups.iter().copied().collect::<Vec<_>>(),
            ["fossil", "nuclear", "other", "renewable"]
        );
        assert!(groups
            .iter()
            .all(|g| code_names().unwrap()["siec_group"].contains_key(*g)));
    }

    #[test]
    fn a_code_gets_the_name_tables_chinese_name_and_an_unknown_one_is_missing() {
        let codes: Vec<String> = ["SE", "EL", "UK", "EU27_2020", "SE", "XX"]
            .iter()
            .map(|c| c.to_string())
            .collect();
        let Ok(Reply::ZhNames { names, missing }) = call(Request::ZhNames {
            scheme: "iso2",
            codes: &codes,
        }) else {
            panic!("no names")
        };
        assert_eq!(names.get("SE").map(String::as_str), Some("瑞典"));
        assert_eq!(names.get("EL").map(String::as_str), Some("希腊"));
        assert_eq!(names.get("UK").map(String::as_str), Some("英国"));
        assert_eq!(missing, ["EU27_2020", "XX"]);
        let codes = vec!["SWE".to_string(), "WLD".to_string()];
        let Ok(Reply::ZhNames { names, missing }) = call(Request::ZhNames {
            scheme: "iso3",
            codes: &codes,
        }) else {
            panic!("no names")
        };
        assert_eq!((names.len(), missing.len()), (2, 0));
        assert!(call(Request::ZhNames {
            scheme: "worldbank",
            codes: &codes
        })
        .is_err());
    }

    /// A fuel or a sector (siec, nrg_bal: dimensions code-names-zh.json lists) is named only by a reviewed entry of that file,
    /// in table-names-zh.json's form: its short name; a code it does not list is missing (a page stops, printing none), and a
    /// scheme neither table lists is no table. An unreviewed entry, a dimension the file does not list or a code twice is a
    /// broken file.
    #[test]
    fn a_code_of_a_listed_dimension_is_named_only_by_a_reviewed_entry() {
        let codes: Vec<String> = ["G3000", "E7000", "XX"]
            .iter()
            .map(|c| c.to_string())
            .collect();
        let Ok(Reply::ZhNames { names, missing }) = call(Request::ZhNames {
            scheme: "siec",
            codes: &codes,
        }) else {
            panic!("no names")
        };
        assert_eq!(
            (names["G3000"].as_str(), names["E7000"].as_str()),
            ("天然气", "电力")
        );
        assert_eq!(missing, ["XX"]);
        assert!(call(Request::ZhNames {
            scheme: "unit",
            codes: &codes
        })
        .is_err());
        let file = |codes: &str| format!(r#"{{"dims": ["siec", "nrg_bal"], "codes": [{codes}]}}"#);
        let entry = |dim: &str, source: &str| {
            format!(
                r#"{{"dim": "{dim}", "code": "G3000", "zh": "名", "zh_source": "{source}", "reviewed": "2026-10-31"}}"#
            )
        };
        let read = read_code_names(&file(&entry("siec", "reviewed"))).unwrap();
        assert_eq!(read["siec"]["G3000"], "名");
        assert!(read["nrg_bal"].is_empty());
        for broken in [
            entry("siec", "machine"),
            entry("unit", "reviewed"),
            [entry("siec", "reviewed"), entry("siec", "reviewed")].join(","),
        ] {
            assert!(read_code_names(&file(&broken)).is_err(), "{broken}");
        }
    }

    /// Every code estat-parts.tsv registers for a dimension code-names-zh.json lists in a family of tables with a registered
    /// flow (each fuel and sector of the balance tables, their totals and subtotal included: a sankey prints each node's name)
    /// has a reviewed name, with its full name and its source beside it. A family with no flow (nrg_bal_peh) is drawn as a
    /// composition, which prints its groups' names only (composition_groups), never a code's: its codes need none here.
    #[test]
    fn every_registered_balance_code_has_a_reviewed_name() {
        let parts = include_str!("../runtime/pi/assets/estat-parts.tsv");
        let mut lines = parts.lines();
        let header: Vec<&str> = lines.next().unwrap().split('\t').collect();
        let at = |name: &str| header.iter().position(|h| *h == name).unwrap();
        let (t, d, c, fl) = (at("tables"), at("dim"), at("code"), at("flow"));
        let rows: Vec<Vec<&str>> = lines
            .filter(|l| !l.is_empty())
            .map(|l| l.split('\t').collect())
            .collect();
        let flowing: Vec<&str> = rows
            .iter()
            .filter(|f| f.get(fl).is_some_and(|v| !v.is_empty()))
            .map(|f| f[t])
            .collect();
        assert_eq!(
            flowing.iter().collect::<BTreeSet<_>>().len(),
            1,
            "{flowing:?}"
        );
        let names = code_names().unwrap();
        let mut seen = 0;
        for f in rows.iter().filter(|f| flowing.contains(&f[t])) {
            let Some(table) = names.get(f[d]) else {
                continue;
            };
            assert!(
                table.get(f[c]).is_some_and(|zh| !zh.is_empty()),
                "{} {} has no reviewed name",
                f[d],
                f[c]
            );
            seen += 1;
        }
        assert_eq!(seen, 21);
        let file: Value = serde_json::from_str(CODE_NAMES).unwrap();
        for e in file["codes"].as_array().unwrap() {
            assert!(
                e["zh_full"].as_str().is_some_and(|z| !z.is_empty())
                    && e["source"]
                        .as_str()
                        .is_some_and(|s| s.starts_with("https://")),
                "{e}"
            );
        }
    }

    /// A code's iso3 comes from the name table only: two letters through its iso2 (EL is Greece, UK Britain), three capital
    /// letters as they are; an aggregate or an unknown code is missing, once, in the order asked.
    #[test]
    fn a_code_gets_its_iso3_from_the_name_table_and_one_without_is_missing() {
        let codes: Vec<String> = ["DE", "EL", "UK", "DEU", "EU27_2020", "XX", "DE", "XX"]
            .iter()
            .map(|c| c.to_string())
            .collect();
        let Ok(Reply::Iso3 { iso3, missing }) = call(Request::Iso3Of { codes: &codes }) else {
            panic!("no iso3")
        };
        assert_eq!(iso3["DE"], "DEU");
        assert_eq!(iso3["DEU"], "DEU");
        assert_eq!(iso3["EL"], "GRC");
        assert_eq!(iso3["UK"], "GBR");
        assert_eq!(iso3.len(), 4);
        assert_eq!(missing, ["EU27_2020", "XX"]);
    }

    /// The EU members grouped by M49 sub-region: EL is Greece (Southern Europe), Cyprus (Western Asia in M49) stands alone
    /// in its sub-region and is placed in Southern Europe by the override, the move named; the aggregate is missing.
    #[test]
    fn eu_members_group_by_m49_sub_region_with_greece_and_cyprus_in_southern_europe() {
        let eu = [
            "AT",
            "BE",
            "BG",
            "CY",
            "CZ",
            "DE",
            "DK",
            "EE",
            "EL",
            "ES",
            "FI",
            "FR",
            "HR",
            "HU",
            "IE",
            "IT",
            "LT",
            "LU",
            "LV",
            "MT",
            "NL",
            "PL",
            "PT",
            "RO",
            "SE",
            "SI",
            "SK",
            "EU27_2020",
        ];
        let codes: Vec<String> = eu.iter().map(|c| c.to_string()).collect();
        let Ok(Reply::M49Groups(got)) = call(Request::M49Groups { codes: &codes }) else {
            panic!("no groups")
        };
        let groups: BTreeMap<&str, (&str, Vec<&str>)> = got["groups"]
            .as_array()
            .unwrap()
            .iter()
            .map(|g| {
                let members = g["members"]
                    .as_array()
                    .unwrap()
                    .iter()
                    .filter_map(Value::as_str)
                    .collect();
                (
                    g["id"].as_str().unwrap(),
                    (g["name_zh"].as_str().unwrap(), members),
                )
            })
            .collect();
        assert_eq!(
            groups.keys().copied().collect::<Vec<_>>(),
            ["039", "151", "154", "155"]
        );
        assert_eq!(
            groups["039"].1,
            ["CY", "EL", "ES", "HR", "IT", "MT", "PT", "SI"]
        );
        assert_eq!(groups["154"].1, ["DK", "EE", "FI", "IE", "LT", "LV", "SE"]);
        assert_eq!(groups["155"].1, ["AT", "BE", "DE", "FR", "LU", "NL"]);
        assert_eq!(groups["151"].1, ["BG", "CZ", "HU", "PL", "RO", "SK"]);
        assert_eq!(groups["039"].0, "\u{5357}\u{6b27}");
        assert_eq!(
            got["moved"],
            json!([{"code": "CY", "from_zh": "\u{897f}\u{4e9a}", "to_zh": "\u{5357}\u{6b27}"}])
        );
        assert_eq!(got["missing"], json!(["EU27_2020"]));
    }

    /// A World Bank table's iso3 codes keep the UN's grouping: Cyprus beside Turkey stays in Western Asia (the override
    /// applies only to a country alone in its sub-region), each continent's sub-regions apart, an aggregate missing.
    #[test]
    fn world_bank_codes_group_by_the_continents_sub_regions_and_cyprus_stays_with_others_of_its_own(
    ) {
        let codes: Vec<String> = [
            "USA", "CAN", "BRA", "MEX", "CHN", "JPN", "IND", "TUR", "CYP", "DEU", "NGA", "WLD",
        ]
        .iter()
        .map(|c| c.to_string())
        .collect();
        let Ok(Reply::M49Groups(got)) = call(Request::M49Groups { codes: &codes }) else {
            panic!("no groups")
        };
        let of = |id: &str| {
            got["groups"]
                .as_array()
                .unwrap()
                .iter()
                .find(|g| g["id"] == id)
                .map(|g| g["members"].clone())
        };
        assert_eq!(of("021"), Some(json!(["USA", "CAN"])));
        assert_eq!(of("419"), Some(json!(["BRA", "MEX"])));
        assert_eq!(of("030"), Some(json!(["CHN", "JPN"])));
        assert_eq!(of("145"), Some(json!(["TUR", "CYP"])));
        assert_eq!(of("034"), Some(json!(["IND"])));
        assert_eq!(of("039"), None);
        assert_eq!(got["moved"], json!([]));
        assert_eq!(got["missing"], json!(["WLD"]));
    }

    #[test]
    fn an_except_code_gets_its_composed_name_by_iso2_only_and_one_whose_parts_the_table_lacks_is_missing(
    ) {
        let codes: Vec<String> = ["CN_X_HK", "CN", "EU27_2020_X_DK"]
            .iter()
            .map(|c| c.to_string())
            .collect();
        let Ok(Reply::ZhNames { names, missing }) = call(Request::ZhNames {
            scheme: "iso2",
            codes: &codes,
        }) else {
            panic!("no names")
        };
        assert_eq!(
            names.get("CN_X_HK").map(String::as_str),
            Some("中国（不含香港）")
        );
        assert_eq!(names.get("CN").map(String::as_str), Some("中国"));
        assert_eq!(missing, ["EU27_2020_X_DK"]);
        let codes = vec!["CN_X_HK".to_string()];
        let Ok(Reply::ZhNames { missing, .. }) = call(Request::ZhNames {
            scheme: "iso3",
            codes: &codes,
        }) else {
            panic!("no names")
        };
        assert_eq!(missing, ["CN_X_HK"]);
    }

    #[test]
    fn a_directory_without_source_or_catalogue_files_cannot_be_opened() {
        let dir = tempfile::tempdir().unwrap();
        let opened = |dir: &Path| call(Request::OpenCatalogue { dir }).err().unwrap();
        assert!(opened(dir.path()).starts_with("SOURCE.json cannot be read"));
        std::fs::write(dir.path().join("SOURCE.json"), "{}").unwrap();
        assert!(opened(dir.path()).starts_with("the catalogue cannot be read"));
    }

    fn meta() -> TableMeta {
        let codes = |c: &[&str]| c.iter().map(|c| (c.to_string(), String::new())).collect();
        TableMeta {
            id: "sdg_07_40".into(),
            worldbank: false,
            dims: vec![
                ("freq".into(), codes(&["A"])),
                ("nrg_bal".into(), codes(&["REN", "REN_TRA"])),
                ("unit".into(), codes(&["PC"])),
                ("geo".into(), codes(&["EU27_2020", "BE", "SE", "AT"])),
            ],
            end_year: Some(2025),
            places: Vec::new(),
            place_members: Vec::new(),
            freqs: Vec::new(),
            unit: None,
        }
    }

    /// The head of the q1 stand-in run's file (ab/run-rel10), with the EU aggregate and one cell that cannot exist added.
    const Q1_CSV: &str =
        "DATAFLOW,LAST UPDATE,freq,nrg_bal,unit,geo,TIME_PERIOD,OBS_VALUE,OBS_FLAG,CONF_STATUS
ESTAT:SDG_07_40(1.0),15/09/26 23:00:00,A,REN,PC,AT,2025,44.2,p,
ESTAT:SDG_07_40(1.0),15/09/26 23:00:00,A,REN,PC,BE,2025,14.9,p,
ESTAT:SDG_07_40(1.0),15/09/26 23:00:00,A,REN,PC,SE,2025,65.4,p,
ESTAT:SDG_07_40(1.0),\"15/09/26 23:00:00\",A,REN,PC,EU27_2020,2025,25.2,p,
ESTAT:SDG_07_40(1.0),15/09/26 23:00:00,A,REN,PC,XX,2025,,m,
";

    fn refs() -> OpenedRefs {
        let refs = classify::Refs {
            iso2: ["AT", "BE", "GR", "SE"]
                .iter()
                .map(|c| c.to_string())
                .collect(),
            members: [(
                "EU27_2020".to_string(),
                vec!["AT".to_string(), "EL".to_string()],
            )]
            .into(),
            ..Default::default()
        };
        OpenedRefs { refs }
    }

    /// The q1 head read as series rows: one per value in file order (the quoted LAST UPDATE read whole, the cell that cannot
    /// exist left out), the value as written; a value that is not a finite number is refused, and so is the file read as a
    /// World Bank table's (it has no country column).
    #[test]
    fn a_fetched_file_reads_as_series_rows_with_each_value_as_written() {
        let Ok(Reply::SeriesRows(rows)) = call(Request::SeriesRows {
            table: &meta(),
            csv: Q1_CSV,
        }) else {
            panic!("no series rows")
        };
        assert_eq!(rows.len(), 4);
        assert_eq!(
            rows[3],
            json!({"src": "series:sdg_07_40/A.REN.PC.EU27_2020:2025:OBS_VALUE", "table": "sdg_07_40",
                "dims": {"freq": "A", "nrg_bal": "REN", "unit": "PC", "geo": "EU27_2020"}, "time": "2025", "value": "25.2"})
        );
        let wb = TableMeta {
            worldbank: true,
            ..meta()
        };
        assert_eq!(
            call(Request::SeriesRows {
                table: &wb,
                csv: Q1_CSV
            })
            .err()
            .unwrap(),
            "the fetched file has no country column"
        );
        for cell in [",n/a,", ",NaN,", ",inf,"] {
            let bad = Q1_CSV.replace(",44.2,", cell);
            let why = call(Request::SeriesRows {
                table: &meta(),
                csv: &bad,
            })
            .err()
            .unwrap();
            assert!(why.contains("not a number"), "{why}");
        }
    }

    /// A hub table (geo one aggregate with members, the countries in another dimension) is placed by its origin codes; a
    /// table whose geo holds the countries keeps geo, and two dimensions of countries or a geo with no members is no hub.
    #[test]
    fn a_hub_table_is_placed_by_its_one_dimension_of_countries() {
        let set = |c: &[&str]| {
            c.iter()
                .map(|c| c.to_string())
                .collect::<BTreeSet<String>>()
        };
        let dims = |d: &[(&str, &[&str])]| {
            d.iter()
                .map(|(k, c)| (k.to_string(), set(c)))
                .collect::<BTreeMap<_, _>>()
        };
        let countries = set(&["AT", "BE", "SE", "SY", "AF", "DE", "FR"]);
        let aggregates = set(&["EU27_2020"]);
        let q6 = dims(&[
            ("citizen", &["SY", "AF", "TOTAL"]),
            ("geo", &["EU27_2020"]),
            ("unit", &["PER"]),
        ]);
        let gas = dims(&[
            ("partner", &["DE", "FR", "NSP"]),
            ("geo", &["EU27_2020"]),
            ("siec", &["G3000"]),
        ]);
        for (d, origin) in [(&q6, "citizen"), (&gas, "partner")] {
            let hub = HubOrigin {
                hub: "EU27_2020".into(),
                origin: origin.into(),
            };
            assert_eq!(hub_origin(d, &countries, &aggregates), Ok(hub));
        }
        let by_geo = dims(&[("geo", &["AT", "BE", "EU27_2020"]), ("unit", &["PC"])]);
        assert_eq!(
            hub_origin(&by_geo, &countries, &aggregates),
            Err(HubMiss::NoHub(vec![
                "AT".into(),
                "BE".into(),
                "EU27_2020".into()
            ]))
        );
        let two = dims(&[
            ("citizen", &["SY", "AF"]),
            ("partner", &["DE", "FR"]),
            ("geo", &["EU27_2020"]),
        ]);
        assert_eq!(
            hub_origin(&two, &countries, &aggregates),
            Err(HubMiss::ManyOrigins(vec![
                "citizen".into(),
                "partner".into()
            ]))
        );
        let ea = dims(&[("citizen", &["SY", "AF"]), ("geo", &["EA20"])]);
        assert_eq!(
            hub_origin(&ea, &countries, &aggregates),
            Err(HubMiss::NoHub(vec!["EA20".into()]))
        );
        assert_eq!(
            hub_origin(&dims(&[("geo", &["EU27_2020"])]), &countries, &aggregates),
            Err(HubMiss::NoOrigin)
        );

        let table = TableMeta {
            id: "migr_hub".into(),
            dims: vec![
                ("freq".into(), vec![("A".into(), String::new())]),
                (
                    "citizen".into(),
                    ["AT", "BE", "TOTAL"]
                        .iter()
                        .map(|c| (c.to_string(), String::new()))
                        .collect(),
                ),
                ("geo".into(), vec![("EU27_2020".into(), String::new())]),
            ],
            ..meta()
        };
        let csv = "DATAFLOW,LAST UPDATE,freq,citizen,geo,TIME_PERIOD,OBS_VALUE,OBS_FLAG,CONF_STATUS
ESTAT:MIGR(1.0),15/09/26 23:00:00,A,AT,EU27_2020,2025,10,,
ESTAT:MIGR(1.0),15/09/26 23:00:00,A,BE,EU27_2020,2025,20,,
ESTAT:MIGR(1.0),15/09/26 23:00:00,A,TOTAL,EU27_2020,2025,30,,
";
        let Ok(Reply::Rows(rows)) = call(Request::CompanionRows {
            refs: &refs(),
            table: &table,
            csv,
        }) else {
            panic!("no rows")
        };
        let placed: Vec<(&str, bool, Option<&str>)> = rows
            .iter()
            .map(|r| (r.geo.as_str(), r.country, r.via.as_deref()))
            .collect();
        assert_eq!(
            placed,
            [
                ("AT", true, Some("citizen")),
                ("BE", true, Some("citizen")),
                ("TOTAL", false, Some("citizen"))
            ]
        );
        let Ok(Reply::Rows(rows)) = call(Request::CompanionRows {
            refs: &refs(),
            table: &meta(),
            csv: Q1_CSV,
        }) else {
            panic!("no rows")
        };
        assert!(
            rows.iter().all(|r| r.via.is_none())
                && rows.iter().any(|r| r.geo == "EU27_2020" && !r.country)
        );
    }

    #[test]
    fn an_aggregate_s_members_come_from_the_member_list_or_not_at_all() {
        let refs = refs();
        let Ok(Reply::Members(m)) = call(Request::Members {
            refs: &refs,
            aggregate: "EU27_2020",
        }) else {
            panic!("no members")
        };
        assert_eq!(m, ["AT", "EL"]);
        let e = call(Request::Members {
            refs: &refs,
            aggregate: "EA20",
        })
        .err()
        .unwrap();
        assert_eq!(e, "the member list has no aggregate EA20");
    }

    /// (12-06 asks 1 and 5) The door reads the direction and the period a question asks (answer_plan::asked_ways), by rule.
    #[test]
    fn the_door_reads_the_direction_and_the_period_a_question_asks() {
        let Ok(Reply::AskedWays(ways)) = call(Request::AskedWays {
            question: "2010 年以来德国和法国谁的失业率更低？",
        }) else {
            panic!("no asked ways")
        };
        assert_eq!((ways.direction, ways.period), (Some("lower"), Some("span")));
        let Ok(Reply::AskedWays(none)) = call(Request::AskedWays {
            question: "各国人口",
        }) else {
            panic!("no asked ways")
        };
        assert_eq!(none, crate::answer_plan::AskedWays::default());
    }

    #[test]
    fn a_country_is_an_iso_code_the_list_holds_or_eurostat_s_name_for_one() {
        let codes: Vec<String> = ["SE", "EL", "UK", "TOTAL", "EU27_2020", "AFR_OTH", "AT"]
            .iter()
            .map(|c| c.to_string())
            .collect();
        let Ok(Reply::Countries(c)) = call(Request::Countries {
            refs: &refs(),
            codes: &codes,
        }) else {
            panic!("no countries")
        };
        // UK is Eurostat's name for GB, which this list does not hold
        assert_eq!(c, ["SE", "EL", "AT"]);
    }

    #[test]
    fn a_fetched_file_is_read_in_the_metabase_order_with_its_cells_that_cannot_exist() {
        let input = sdmx_csv(&meta(), Q1_CSV).unwrap();
        let geo = input.dims.iter().find(|d| d.id == "geo").unwrap();
        assert_eq!(geo.codes, ["EU27_2020", "BE", "SE", "AT", "XX"]);
        assert_eq!(
            input.dims.iter().map(|d| d.id.as_str()).collect::<Vec<_>>(),
            ["freq", "nrg_bal", "unit", "geo"]
        );
        assert_eq!(input.rows.len(), 4);
        assert_eq!(
            input.rows[2],
            (
                vec!["A".into(), "REN".into(), "PC".into(), "SE".into()],
                Some("2025".into()),
                65.4
            )
        );
        assert_eq!(
            input.zero_cells,
            [(
                vec!["A".to_string(), "REN".into(), "PC".into(), "XX".into()],
                Some("2025".to_string())
            )]
        );
        let bad = Q1_CSV.replace("44.2", "4x");
        assert!(sdmx_csv(&meta(), &bad)
            .unwrap_err()
            .contains("OBS_VALUE 4x is not a number"));
        let wb = TableMeta {
            worldbank: true,
            ..meta()
        };
        assert_eq!(
            sdmx_csv(&wb, Q1_CSV).unwrap_err(),
            "the fetched file has no country column"
        );
    }

    fn wb_meta() -> TableMeta {
        TableMeta {
            id: "EN.GHG.CO2.PC.CE.AR5@2".into(),
            worldbank: true,
            dims: Vec::new(),
            end_year: None,
            places: [("CN", "CHN"), ("IN", "IND"), ("US", "USA")]
                .iter()
                .map(|(i, id)| (i.to_string(), id.to_string()))
                .collect(),
            place_members: Vec::new(),
            freqs: Vec::new(),
            unit: None,
        }
    }

    /// The head of the q4 stand-in run's narrowed file (b1028 runs.b2), with an aggregate, a row with no value and a quoted name.
    const Q4_CSV: &str = "country,country_name,region,date,value
USA,\"United States\",\"North America\",2024,13.8
USA,\"United States\",\"North America\",2023,14.1
CHN,\"China\",\"East Asia & Pacific\",2024,9.2
CHN,\"China\",\"East Asia & Pacific\",2023,
WLD,\"World\",\"Aggregates\",2024,4.7
IND,\"India\",\"South Asia\",2024,2.1
";

    /// The q4 head read as series rows from the cells classify's input is read from: one per value in file order, the one
    /// place dimension "country" with the code as written (the aggregate WLD kept, as Eurostat's EU27_2020 is; which codes
    /// are countries is the shape's to say), the value as written; the row with no value left out, a value that is not a
    /// finite number refused. Each row is a value classify reads, at the same place and year.
    #[test]
    fn a_world_bank_file_reads_as_series_rows_from_the_cells_classify_reads() {
        let Ok(Reply::SeriesRows(rows)) = call(Request::SeriesRows {
            table: &wb_meta(),
            csv: Q4_CSV,
        }) else {
            panic!("no series rows")
        };
        assert_eq!(rows.len(), 5, "the row with no value is left out");
        assert_eq!(
            rows[0],
            json!({"src": "series:EN.GHG.CO2.PC.CE.AR5@2/USA:2024:value", "table": "EN.GHG.CO2.PC.CE.AR5@2",
                "dims": {"country": "USA"}, "time": "2024", "value": "13.8"})
        );
        let places: Vec<&str> = rows
            .iter()
            .filter_map(|r| r["dims"]["country"].as_str())
            .collect();
        assert_eq!(places, ["USA", "USA", "CHN", "WLD", "IND"]);
        assert_eq!(
            rows[3]["src"],
            "series:EN.GHG.CO2.PC.CE.AR5@2/WLD:2024:value"
        );
        let input = sdmx_csv(&wb_meta(), Q4_CSV).unwrap();
        let read: Vec<(String, String, f64)> = rows
            .iter()
            .map(|r| {
                let text = |k: &str| r[k].as_str().unwrap().to_string();
                (
                    r["dims"]["country"].as_str().unwrap().to_string(),
                    text("time"),
                    text("value").parse().unwrap(),
                )
            })
            .collect();
        let classified: Vec<(String, String, f64)> = input
            .rows
            .iter()
            .map(|(codes, period, v)| (codes[0].clone(), period.clone().unwrap(), *v))
            .collect();
        assert_eq!(read, classified);
        for cell in [",1x\n", ",NaN\n", ",inf\n"] {
            let bad = Q4_CSV.replace(",13.8\n", cell);
            let why = call(Request::SeriesRows {
                table: &wb_meta(),
                csv: &bad,
            })
            .err()
            .unwrap();
            assert!(
                why.starts_with("line 2: value ") && why.ends_with(" is not a number"),
                "{why}"
            );
        }
        let short = Q4_CSV.replace(
            "USA,\"United States\",\"North America\",2023,14.1",
            "USA,2023",
        );
        assert_eq!(
            call(Request::SeriesRows {
                table: &wb_meta(),
                csv: &short
            })
            .err()
            .unwrap(),
            "line 3 of the fetched file has 2 fields, the header 5"
        );
        assert_eq!(
            call(Request::SeriesRows {
                table: &wb_meta(),
                csv: ""
            })
            .err()
            .unwrap(),
            "the fetched file is empty"
        );
    }

    #[test]
    fn a_world_bank_file_is_read_as_one_country_dimension_in_the_catalogue_order() {
        let input = sdmx_csv(&wb_meta(), Q4_CSV).unwrap();
        assert_eq!(
            (input.provider.as_str(), input.dataset.as_str()),
            ("worldbank", "EN.GHG.CO2.PC.CE.AR5")
        );
        assert_eq!(input.dims.len(), 1);
        assert_eq!(input.dims[0].id, "country");
        assert_eq!(input.dims[0].codes, ["CHN", "IND", "USA", "WLD"]);
        assert_eq!(input.rows.len(), 5, "the row with no value is left out");
        assert_eq!(
            input.rows[2],
            (vec!["CHN".into()], Some("2024".into()), 9.2)
        );
        assert!(input.zero_cells.is_empty());
        let bad = Q4_CSV.replace("13.8", "1x");
        assert_eq!(
            sdmx_csv(&wb_meta(), &bad).unwrap_err(),
            "line 2: value 1x is not a number"
        );
        let short = Q4_CSV.replace(",2024,2.1", "");
        assert!(sdmx_csv(&wb_meta(), &short)
            .unwrap_err()
            .starts_with("line 7 of the fetched file has 3 fields"));
        assert_eq!(
            sdmx_csv(&wb_meta(), Q1_CSV).unwrap_err(),
            "the fetched file has no country column"
        );
    }

    #[test]
    fn the_shape_of_a_world_bank_file_varies_over_its_economies_and_years_with_the_aggregate_a_total(
    ) {
        let mut refs = refs();
        for (id, iso2, kind) in [
            ("CHN", "CN", false),
            ("IND", "IN", false),
            ("USA", "US", false),
            ("WLD", "1W", true),
        ] {
            refs.refs.wb.insert(id.into(), (iso2.into(), kind));
        }
        let input = sdmx_csv(&wb_meta(), Q4_CSV).unwrap();
        let roles = classify::classify(&input, &refs.refs, &classify::Ask::default());
        let country = roles.dims.iter().find(|d| d.dim == "country").unwrap();
        assert!(country.is_place, "{country:?}");
        let Reply::Shape(shape) = call(Request::Shape {
            refs: &refs,
            table: &wb_meta(),
            csv: Q4_CSV,
            ask: None,
        })
        .unwrap() else {
            panic!("a shape");
        };
        let dims: Vec<&str> = shape.dims.iter().map(|d| d.dim.as_str()).collect();
        assert_eq!(dims, ["country", "time"], "{shape:?}");
    }

    #[test]
    fn a_summed_year_file_is_read_as_a_fetched_file_is() {
        // The bytes newsroom_data_prepare writes for a summed year (scripts/test_data_prepare.mjs checks its output is this file):
        // classify reads its dimensions between LAST UPDATE and TIME_PERIOD, so the e8 q3 stop ("no LAST UPDATE column") cannot recur.
        let csv = include_str!("../scripts/fixtures/summed-year-toy.csv");
        let codes = |c: &[&str]| c.iter().map(|c| (c.to_string(), String::new())).collect();
        let table = TableMeta {
            id: "toy_month".into(),
            worldbank: false,
            dims: vec![
                ("freq".into(), codes(&["M"])),
                ("siec".into(), codes(&["TOTAL", "C0100"])),
                ("unit".into(), codes(&["TJ"])),
                ("partner".into(), codes(&["X1", "A2"])),
                ("geo".into(), codes(&["DE", "FR"])),
            ],
            end_year: Some(2026),
            places: Vec::new(),
            place_members: Vec::new(),
            freqs: Vec::new(),
            unit: None,
        };
        let input = sdmx_csv(&table, csv).unwrap();
        let ids: Vec<&str> = input.dims.iter().map(|d| d.id.as_str()).collect();
        assert_eq!(ids, ["freq", "siec", "unit", "partner", "geo"]);
        let Reply::Shape(shape) = call(Request::Shape {
            refs: &refs(),
            table: &table,
            csv,
            ask: None,
        })
        .unwrap() else {
            panic!("a shape");
        };
        let dims: Vec<&str> = shape.dims.iter().map(|d| d.dim.as_str()).collect();
        assert_eq!(dims, ["siec", "partner", "geo"], "{shape:?}");
    }

    #[test]
    fn the_shape_of_a_one_year_file_varies_over_its_places_only() {
        let refs = refs();
        // Without the cell that cannot exist: its code XX is in no reference list, so it would count against geo being a place.
        let csv: String = Q1_CSV
            .lines()
            .filter(|l| !l.contains(",XX,"))
            .map(|l| format!("{l}\n"))
            .collect();
        let Reply::Shape(shape) = call(Request::Shape {
            refs: &refs,
            table: &meta(),
            csv: &csv,
            ask: None,
        })
        .unwrap() else {
            panic!("a shape");
        };
        assert_eq!(shape.dims.len(), 1, "{shape:?}");
        let geo = &shape.dims[0];
        assert_eq!(
            (geo.dim.as_str(), geo.is_place, geo.members),
            ("geo", true, 3)
        );
        assert!(geo.iso_countries);
    }
}
