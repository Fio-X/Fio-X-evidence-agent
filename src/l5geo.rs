//! Data side: pick the first 5 candidate tables for one question (research page v5geo, "L5geo"). Deterministic:
//! BM25 on table titles and folder paths (S) plus a member-label signal (V), places in the search text used as a
//! filter, and the question's reach (Europe or beyond) judged by the program from the Chinese question, never by the
//! model. The model only picks a number from what this returns.
//!
//! Input is one plain directory made by scripts/l5geo_inputs.py: toc.txt, metabase.txt, cl/*.tsv, wb-indicators.json,
//! wb-countries.json, wb-countries-zh.json, nuts-2024-at.csv (original files, metabase unzipped). The registered table notes
//! (runtime/pi/assets/table-notes-en.json, compiled in) add search words to a table's S text.

use std::collections::{BTreeMap, BTreeSet, HashMap, HashSet};
use std::path::Path;
use std::sync::OnceLock;

use anyhow::{Context, Result};
use serde::{Deserialize, Serialize};

/// BM25 parameters (v1 scorer).
const K1: f64 = 1.2;
const B: f64 = 0.75;
/// Weight of the member-label signal against the title score (L5-none, dir-1-values plan).
const LAMBDA: f64 = 0.5;
/// A Eurostat table with fewer non-European countries than this covers only Europe (geo-filter plan).
const WORLD_MIN: usize = 10;
const TOP: usize = 5;
/// A Eurostat table whose data ends more than this many years before the catalogue's usual last year (`usual_end`) is
/// stale for a question that asks the latest (dev r2, rounds 17-19: two tables that end in 2019 kept the live household
/// table out of the five offered).
const STALE_YEARS: i32 = 5;
/// What a stale table loses from its combined score (its title score over the best one's, plus LAMBDA times the same for
/// member labels): a freshness prior, as search engines weigh recency, that a much better match still outranks.
const STALE_PENALTY: f64 = 0.3;
const STOP: &str = "a an and the of in by to for from per on at as or with all each its is are be how what which over";
/// Search-text tokens (as `toks` cuts them) that name the question's places as a whole, the union, its member states, the
/// countries, rather than what is measured. The places are read from the Chinese question (scope, places_zh) and filter
/// the tables; in the ranking these words only lift tables whose titles name the EU or member states (EU trade by member
/// state for a house price question: dev set t4, t6, r2 and q7, 11-14). Dropped from a search text's tokens after its
/// place names (split_places), unless nothing else is left.
const SCOPE_TOKENS: &str = "eu eu27 member state country european union nation";
const SKIP_DIMS: [&str; 2] = ["geo", "time"];
/// The member-label dimension a World Bank indicator's name stands in (its table has no other).
const WB_SERIES: &str = "wb_series";
const ESTAT_ISO: [(&str, &str); 2] = [("EL", "GR"), ("UK", "GB")];
/// Region words that mean Europe: the union, the continent and its parts, and the seas inside it.
const REGION_WORDS_ZH: [&str; 15] = [
    "欧盟",
    "欧洲",
    "欧元区",
    "欧洲联盟",
    "欧洲货币联盟",
    "北欧",
    "西欧",
    "东欧",
    "南欧",
    "中东欧",
    "巴尔干",
    "斯堪的纳维亚",
    "北海",
    "地中海",
    "波罗的海",
];
const REGION: &str = "REGION";
/// The region words of REGION_WORDS_ZH that name the European Union (not the continent, its parts or the euro area): a
/// page drawn for its members counts them (Catalog::group_basis, union_basis), for the fetch takes next_params::EU27 for it.
const UNION_WORDS_ZH: [&str; 2] = ["欧盟", "欧洲联盟"];
/// The group id a page drawn for the EU's members writes in its basis.
const UNION: &str = "EU";
/// Region words that also name an aggregate with rows of its own, with its code: the World Bank's iso3 (Eurostat's is
/// next_params::ESTAT_ISO's). Named beside a country outside Europe, the word is that place (Catalog::places).
const PEER_AGGREGATES_ZH: [(&str, &str); 2] = [("欧盟", "EUU"), ("欧洲联盟", "EUU")];
/// region-aggregates-zh.json (knowledge group): the World Bank regional aggregates a question may list as places of their
/// own, each with the words a question writes for it (the official Chinese name, it less 地区, and the short forms the owner
/// reviewed 11-10). Not in the name table zh_names: a word there is read everywhere a place is (scope, groups, the page's
/// codes); an aggregate is a place only when listed_aggregates finds it listed.
pub(crate) const REGION_AGGREGATES_ZH: &str =
    include_str!("../runtime/pi/assets/region-aggregates-zh.json");
/// The marks that join the items of a list of places (撒哈拉以南非洲、南亚、拉丁美洲; 中东和北非、全世界).
const LIST_JOIN_ZH: &str = "、，,和与及跟";
/// What may follow a whole item of a list of places: a join, a mark that ends a clause, or 的 before the measure.
const ITEM_END_ZH: &str = "、，,和与及跟的？?。；;";

/// The aggregates of region-aggregates-zh.json by word, the longest word first; an unreadable file gives none.
fn region_aggregates() -> &'static [(Vec<char>, String)] {
    static WORDS: std::sync::OnceLock<Vec<(Vec<char>, String)>> = std::sync::OnceLock::new();
    WORDS.get_or_init(|| {
        let v: serde_json::Value = serde_json::from_str(REGION_AGGREGATES_ZH).unwrap_or_default();
        let mut words: Vec<(Vec<char>, String)> = v["aggregates"]
            .as_array()
            .into_iter()
            .flatten()
            // a near word (近似词: 东亚, whose nearest aggregate is EAS, owner 11-13) reads as the aggregate as its words do; the
            // page labels it by official_zh and says its near_note (next_run near_noted)
            .filter_map(|a| {
                let mut ws = a["words"].as_array()?.clone();
                ws.extend(a["near_words"].as_array().into_iter().flatten().cloned());
                Some((a["code"].as_str()?.to_string(), ws))
            })
            .flat_map(|(code, ws)| {
                ws.into_iter().filter_map(move |w| {
                    Some((w.as_str()?.chars().collect::<Vec<_>>(), code.clone()))
                })
            })
            .collect();
        words.sort_by_key(|(w, _)| std::cmp::Reverse(w.len()));
        words
    })
}

/// The World Bank aggregate codes a Chinese question lists as places of their own, in question order, each once: a word of
/// region-aggregates-zh.json that is a whole item of a list of places, with the text start or a LIST_JOIN_ZH mark before it
/// (全 aside: 全世界) and an ITEM_END_ZH mark or the text end after it (地区 aside: 中东北非地区, 南亚地区), and a join mark on
/// at least one side. A word not so listed is no place, as before the list (世界人口最多的十个国家, 排进世界前几, 东南亚
/// holding 南亚).
pub fn listed_aggregates(question_zh: &str) -> Vec<String> {
    let chars: Vec<char> = question_zh.chars().filter(|c| !c.is_whitespace()).collect();
    let join = |c: Option<&char>| c.is_some_and(|c| LIST_JOIN_ZH.contains(*c));
    let mut codes: Vec<String> = Vec::new();
    let mut i = 0;
    while i < chars.len() {
        let Some((w, code)) = region_aggregates()
            .iter()
            .find(|(w, _)| chars[i..].starts_with(w))
        else {
            i += 1;
            continue;
        };
        let start = if i > 0 && chars[i - 1] == '全' {
            i - 1
        } else {
            i
        };
        let before = start.checked_sub(1).map(|b| &chars[b]);
        let mut end = i + w.len();
        if chars[end..].starts_with(&['地', '区']) {
            end += 2;
        }
        let after = chars.get(end);
        let whole = (start == 0 || join(before))
            && (after.is_none() || after.is_some_and(|c| ITEM_END_ZH.contains(*c)));
        if whole && (join(before) || join(after)) {
            if !codes.contains(code) {
                codes.push(code.clone());
            }
            i = end;
        } else {
            i += 1;
        }
    }
    codes
}
/// Whole words that hold a place name but name no place (发展中国家 holds 中国, 增加纳税 holds 加纳). Matched with the
/// place names, longest first, so a hit swallows the name. Hand-kept: the catalog has no Chinese words to derive
/// them from. 小国 is the World Bank aggregate "Small states", which a Chinese question never means.
const NOT_PLACE_ZH: [&str; 11] = [
    "发展中国家",
    "海地区",
    "加纳税",
    "加纳入",
    "加纳米",
    "南非洲",
    "印度洋",
    "纽芬兰",
    "关岛屿",
    "小国",
    "北海道",
];
/// 中 as "among": after one of these characters (国家中, 欧盟中, 欧元区中, 其中) a name starting with 中 is not read when
/// its second character starts one of GUO_WORDS_ZH. In 欧洲国家中国防开支 the words are 国家中 and 国防, not 中国;
/// 欧盟国家中国游客 still names 中国.
const AMONG_BEFORE_ZH: &str = "家国盟区其之当体市省州";

/// The marks a question lists the countries it names in brackets with (listed_groups): the brackets, the words and marks
/// that join the names, and the marks that end a clause (a bracket past one is not the group's).
const LIST_OPEN_ZH: &str = "（(";
const LIST_CLOSE_ZH: &str = "）)";
const LIST_JOINS_ZH: &str = "、,，和与及 ";
const CLAUSE_ENDS_ZH: &str = "。；;？?！!";

/// The indexes in `found` (scan_zh's names: start, length, name, code) of each group word whose own countries the question
/// lists in brackets after it, in the same clause (金砖最早的五个成员（巴西、俄罗斯、印度、中国、南非）): two or more
/// countries and nothing else in the brackets but the marks that join them. The listed countries are then the places the
/// question asks for, and the group's member list is not read for them. A bracket holding any other word (不含, 等, a
/// word the name list skips) leaves the group word as it is.
fn listed_groups(chars: &[char], found: &[(usize, usize, String, String)]) -> Vec<usize> {
    let mut listed = Vec::new();
    for (k, (at, len, _, code)) in found.iter().enumerate() {
        if !code.starts_with(GROUP) {
            continue;
        }
        let from = at + len;
        let Some(open) = (from..chars.len())
            .find(|&j| LIST_OPEN_ZH.contains(chars[j]) || CLAUSE_ENDS_ZH.contains(chars[j]))
        else {
            continue;
        };
        if !LIST_OPEN_ZH.contains(chars[open]) {
            continue;
        }
        let Some(close) = (open + 1..chars.len()).find(|&j| LIST_CLOSE_ZH.contains(chars[j]))
        else {
            continue;
        };
        let inside: Vec<&(usize, usize, String, String)> = found
            .iter()
            .filter(|(s, _, _, _)| *s > open && *s < close)
            .collect();
        let countries = inside
            .iter()
            .all(|(s, l, _, c)| c != REGION && !c.starts_with(GROUP) && s + l <= close);
        let covered = |j: usize| inside.iter().any(|(s, l, _, _)| (*s..s + l).contains(&j));
        let bare = (open + 1..close).all(|j| covered(j) || LIST_JOINS_ZH.contains(chars[j]));
        if inside.len() >= 2 && countries && bare {
            listed.push(k);
        }
    }
    listed
}
const GUO_WORDS_ZH: [&str; 13] = [
    "国防", "国内", "国际", "国债", "国民", "国土", "国有", "国库", "国企", "国产", "国会", "国籍",
    "国营",
];
const NOT_PLACE: &str = "";
/// Words that ask for a level below the country. Eurostat has that level only for the countries of the NUTS table
/// and the World Bank has none, so a question naming another country with one of these cannot be answered. Each one
/// names the split itself (各城市, 按城市); a bare 城市 is not one, since 城市人口 and 城市化率 are national figures.
const BELOW_COUNTRY_ZH: [&str; 20] = [
    "各省",
    "省份",
    "省级",
    "分省",
    "按省",
    "各州",
    "州级",
    "分州",
    "按州",
    "各城市",
    "各大城市",
    "按城市",
    "哪些城市",
    "城市之间",
    "主要城市",
    "城市排名",
    "各县",
    "县级",
    "各地区",
    "按地区",
];
/// Words that overlap a level word without asking for the level: 节省份额 is a saved share, not 省份, and 主要城市化
/// is the urbanisation of a country. A level word that overlaps one of these does not count.
const NOT_BELOW_COUNTRY_ZH: [&str; 2] = ["省份额", "城市化"];

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Scope {
    Europe,
    Beyond,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Coverage {
    Europe,
    World,
    Unknown,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Source {
    Estat,
    Wb,
}

#[derive(Clone, Debug, Serialize)]
pub struct Candidate {
    /// Eurostat code, or World Bank indicator id with "@2" (source 2, WDI).
    pub id: String,
    pub title: String,
    pub score: f64,
    pub s: f64,
    pub v: f64,
    pub coverage: Coverage,
    /// Set when this is the annual twin of a monthly-only table the ranking reached (`top5`). Its score, s and v are those
    /// of the place it holds: the monthly table's when it took that place.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub twin_of: Option<TwinOf>,
}

/// The monthly-only table a candidate stands for: the ranking reached `asked`, and `used`, the annual table of the same
/// measure that monthly-twins.json registers for it (`found` as the file says how), is offered instead.
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub struct TwinOf {
    pub asked: String,
    pub used: String,
    pub found: String,
    /// The last period each table holds, in the metabase's own form ("2026M08", "2025"): what the swap costs in time, the
    /// annual table often ending a year or two before the monthly one.
    pub asked_end: String,
    pub used_end: String,
    pub why: String,
    /// For a presentation table's dataset (`source_swap`): per dimension of the dataset whose codes the presentation table
    /// holds fewer of, the codes it holds, the only ones the dataset is drafted and fetched with. Empty for any other twin.
    #[serde(skip_serializing_if = "Vec::is_empty")]
    pub keep: Vec<(String, Vec<String>)>,
}

/// The table a candidate stands for (`stands_for`): its id, how the pair was found, why, and the codes it is kept to.
struct StandsFor {
    to: String,
    found: &'static str,
    why: String,
    keep: Vec<(String, Vec<String>)>,
}

/// A registered pair `top5` reached and did not swap, with why (a check that failed, the question asking for months, or
/// its naming a year past the annual table's last); the monthly table stays, as without the file.
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub struct TwinRefused {
    pub monthly: String,
    pub annual: String,
    pub why: String,
}

/// Why a question cannot be answered: it asks for `level_zh` inside `place_zh`, and neither catalog has that level there.
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub struct Uncovered {
    pub place_zh: String,
    pub level_zh: String,
}

/// Why a question cannot be answered yet: it counts its places (`word_zh`, as 海合会六国 or 比荷卢三国 writes `asked` of
/// them) and the program reads fewer than that from it (`read`, countries and listed aggregates). A page drawn from the
/// places read would leave out places the question asks for and not say so.
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub struct Unread {
    pub word_zh: String,
    pub asked: usize,
    pub read: usize,
}

/// The region words that name a set of member countries (the union and the euro area), not a stretch of land or sea: a
/// count right after one (欧盟27国, 欧元区二十国) is the set's own. 北欧, 波罗的海 and the like are not among them.
const MEMBERED_REGION_WORDS_ZH: [&str; 3] = ["欧盟", "欧洲联盟", "欧元区"];
/// The words a place count is written with after its number (三国, 六个国家, 三地).
const PLACE_COUNT_UNITS_ZH: [&str; 5] = ["个国家", "国家", "个国", "国", "地"];
/// A character before the number that makes it no count of the places asked (第三国, 前十国, 这两国, 各国, 多国), or a
/// count of the places a ranking picks (哪五个国家, 人口最多的十个国家).
const NOT_COUNT_BEFORE_ZH: &str = "第前后头这那各多几每哪的";

/// A Chinese number of places, 一 to 九十九 or ASCII digits.
fn count_zh(n: &str) -> Option<usize> {
    if !n.is_empty() && n.chars().all(|c| c.is_ascii_digit()) {
        return n.parse().ok();
    }
    let digit = |c: char| {
        "零一二三四五六七八九"
            .find(c)
            .map(|i| i / 3)
            .or((c == '两').then_some(2))
    };
    let c: Vec<char> = n.chars().collect();
    match c.as_slice() {
        [a] if *a == '十' => Some(10),
        [a] => digit(*a),
        ['十', b] => Some(10 + digit(*b)?),
        [a, '十'] => Some(digit(*a)? * 10),
        [a, '十', b] => Some(digit(*a)? * 10 + digit(*b)?),
        _ => None,
    }
}

/// Each place count the text writes outside the masked spans: (the count's words with up to ten characters before it,
/// the number). `masked` marks the characters of names the program read (a group name such as 二十国集团 holds no count);
/// a count right after a name `owns` marks (one with members of its own: 欧盟27国) is that name's, and none here.
fn place_counts_zh(chars: &[char], masked: &[bool], owns: &[bool]) -> Vec<(String, usize)> {
    let numeral = |c: char| c.is_ascii_digit() || "零一二两三四五六七八九十".contains(c);
    let mut out = Vec::new();
    let mut i = 0;
    while i < chars.len() {
        if masked[i] || !numeral(chars[i]) || (i > 0 && numeral(chars[i - 1])) {
            i += 1;
            continue;
        }
        let mut j = i;
        while j < chars.len() && numeral(chars[j]) && !masked[j] {
            j += 1;
        }
        let rest: String = chars[j..].iter().collect();
        let unit = PLACE_COUNT_UNITS_ZH.iter().find(|u| rest.starts_with(**u));
        let before = i.checked_sub(1).map(|k| chars[k]);
        if i > 0 && owns[i - 1] {
            i = j;
            continue;
        }
        let year = before == Some('年') || rest.starts_with('年');
        if let (Some(u), false, false) = (
            unit,
            before.is_some_and(|b| NOT_COUNT_BEFORE_ZH.contains(b)),
            year,
        ) {
            let num: String = chars[i..j].iter().collect();
            if let Some(n) = count_zh(&num).filter(|n| *n >= 2) {
                let from = i.saturating_sub(10);
                let start = (from..i)
                    .rev()
                    .find(|&k| !chars[k].is_alphanumeric())
                    .map_or(from, |k| k + 1);
                let word: String = chars[start..j + u.chars().count()].iter().collect();
                out.push((word, n));
            }
        }
        i = j;
    }
    out
}

#[derive(Clone, Debug, Serialize)]
pub struct Ranking {
    pub scope: Scope,
    /// Place names found in the Chinese question (what the scope was judged from).
    pub places_zh: Vec<String>,
    /// Set when the question asks for a level the catalogs lack; `candidates` is then empty.
    pub uncovered: Option<Uncovered>,
    /// Set when the question counts more places than the program reads from it (`Catalog::unread`); `candidates` is then
    /// empty.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub unread: Option<Unread>,
    /// Best first; `top5` keeps 5, `rank` keeps every table that passed the filters.
    pub candidates: Vec<Candidate>,
    /// `top5` only: the registered monthly-only tables it kept, their annual twin failing a check or ending before the year
    /// the question names, or the question asking for months.
    #[serde(skip_serializing_if = "Vec::is_empty")]
    pub twins_refused: Vec<TwinRefused>,
    /// `top5` only: the listed tables it took out as unable to prove an answer (`Catalog::unproven`), with why, in rank
    /// order; the model is offered the rest, numbered as before (design 2a).
    #[serde(skip_serializing_if = "Vec::is_empty")]
    pub unproven: Vec<(String, String)>,
    /// The quantities the Chinese question asks for (`asked_zh`), each with the offered tables that hold it (`top5`).
    #[serde(skip_serializing_if = "Vec::is_empty")]
    pub asked: Vec<Asked>,
}

struct Doc {
    id: String,
    source: Source,
    title: String,
    tf: HashMap<String, u32>,
    len: usize,
    geo: HashSet<String>,
    /// The members of its other dimensions that name a place (partner, citizen: see `place_members` in from_raw).
    places: HashSet<String>,
    /// The countries those members stand for, by iso2 (CN_X_HK is CN, EL is GR).
    reach: HashSet<String>,
}

pub struct Catalog {
    docs: Vec<Doc>,
    df: HashMap<String, usize>,
    avgdl: f64,
    coverage: Vec<Coverage>,
    /// (dim, code) -> label tokens, its lidf total, and the tables that use it.
    members: Vec<(String, HashSet<String>, f64, Vec<usize>)>,
    lidf: HashMap<String, f64>,
    inv: HashMap<String, Vec<usize>>,
    place_estat: HashMap<String, String>,
    /// English place name -> the codes that stand for it, in geo or a place-valued dimension: its own code, and the versions
    /// of that code whose label starts with the same name (EU -> EU27_2020, EU28; EA -> EA20; China -> CN_X_HK), so a table
    /// listing only those still has the place.
    place_codes: HashMap<String, HashSet<String>>,
    place_wb: HashSet<String>,
    /// iso2 of the World Bank's economies (no aggregates): a place named the Eurostat way (Laos, Russia) whose iso2 is one
    /// of them is in every World Bank table, as its World Bank name (Lao PDR, Russian Federation) is.
    wb_iso: HashSet<String>,
    /// English place name (either catalog) -> iso2.
    place_iso: HashMap<String, String>,
    max_place_words: usize,
    europe: HashSet<String>,
    /// Countries with regions below the country (the NUTS table).
    regional: HashSet<String>,
    /// Chinese place names, longest first, with their iso2 code, REGION or NOT_PLACE.
    zh_names: Vec<(Vec<char>, String)>,
    /// The country groups of place-names-zh.json, members kept only when a World Bank country; a group word in zh_names
    /// stands for GROUP and the group id.
    groups: Vec<GroupZh>,
    /// What the fetch parameters are filled from (`table`): the metabase lines whole, scanned for one table when it is
    /// picked; member labels by dim in codelist order; the TOC's last data year of each Eurostat table; the World Bank's
    /// countries as (iso2, id), the aggregates a question may name as places added after them by their iso3 on both sides.
    metabase: String,
    labels: BTreeMap<String, Vec<(String, String)>>,
    end_year: HashMap<String, i32>,
    /// The last data year most Eurostat tables share (the mode of `end_year`): what a stale table is measured against.
    usual_end: Option<i32>,
    wb_places: Vec<(String, String)>,
    /// The World Bank's economies by their id (iso3): `wb_places` without the aggregates added to it (`economies`).
    wb_economies: HashSet<String>,
    /// dim -> its place-valued members outside geo and time (`place_members` in from_raw).
    place_members: HashMap<String, HashSet<String>>,
}

/// One catalogue table as the fetch parameters are filled from it.
#[derive(Clone, Debug, PartialEq)]
pub struct TableMeta {
    /// The catalogue id: a Eurostat code, or a World Bank indicator with "@2".
    pub id: String,
    pub worldbank: bool,
    /// Eurostat: every dimension the metabase lists for the table but time, with its codes as (code, English label) in
    /// the order the metabase gives them (a code with no label keeps an empty one). World Bank: none.
    pub dims: Vec<(String, Vec<(String, String)>)>,
    /// Eurostat: the TOC's "data end" year. World Bank: none (the catalogue has no years).
    pub end_year: Option<i32>,
    /// World Bank: the countries as (iso2, id), then the aggregates a question may name as a place of its own (World,
    /// a region) by their iso3 on both sides; Catalog::economies tells the economies from them. Eurostat: none (its places
    /// are the geo codes).
    pub places: Vec<(String, String)>,
    /// Eurostat: each dimension but geo and time that lists countries (partner, citizen), with those codes as (code, iso2)
    /// in the table's order (partner CN_X_HK is CN, EL is GR). World Bank: none.
    pub place_members: Vec<(String, Vec<(String, String)>)>,
    /// Eurostat: each SDMX freq the metabase's time codes hold, as (freq, first, last) in FREQS order, first and last in
    /// the metabase's own form (2008M01). The metabase lists no freq dimension, so its time codes are the only source.
    /// World Bank: none.
    pub freqs: Vec<(String, String, String)>,
    /// World Bank: the indicator's unit as wb-units.tsv registers it; None when the file has no row with a code for it.
    /// Eurostat: none (its unit is the code the fetch fixes in the unit dimension).
    pub unit: Option<Unit>,
}

/// A World Bank indicator's unit. The catalogue lists none (its "unit" field is empty), so wb-units.tsv, built offline from
/// the indicator's own unit text, registers a Eurostat unit code (runtime/pi/assets/wb-units.tsv) and the measure kind.
#[derive(Clone, Debug, PartialEq)]
pub struct Unit {
    pub code: String,
    /// The code's label in Eurostat's unit code list.
    pub label: String,
    /// One of WB_UNIT_KINDS; None when the file leaves it empty, which the page pack names, never guesses.
    pub kind: Option<&'static str>,
}

/// The registry of World Bank units, compiled in so a broken file fails its test, not a run.
const WB_UNITS: &str = include_str!("../runtime/pi/assets/wb-units.tsv");
/// The measure kinds wb-units.tsv may name (measure_semantics.mjs MEASURE_KINDS, the ones a WDI unit text states).
pub const WB_UNIT_KINDS: [&str; 7] = ["share", "rate", "change", "level", "count", "index", "mean"];

/// The unit wb-units.tsv registers for a World Bank indicator (with or without its "@2"); None for no row or an empty code.
pub fn wb_unit(id: &str) -> Option<Unit> {
    let id = id.strip_suffix("@2").unwrap_or(id);
    lines(WB_UNITS).skip(1).find_map(|line| {
        let mut p = line.split('\t');
        let (Some(indicator), Some(_name), Some(code), Some(label), Some(kind)) =
            (p.next(), p.next(), p.next(), p.next(), p.next())
        else {
            return None;
        };
        (indicator == id && !code.is_empty()).then(|| Unit {
            code: code.to_string(),
            label: label.to_string(),
            kind: WB_UNIT_KINDS.iter().copied().find(|k| *k == kind),
        })
    })
}

/// The Eurostat tables that hold monthly data only, each with the annual table of the same measure, built offline from the
/// metabase (runtime/pi/assets/monthly-twins.json), compiled in so a broken file fails its test, not a run. A pair says
/// nothing about a year being a sum of months: flow-families.json alone registers that, and this file is not read for it.
const MONTHLY_TWINS: &str = include_str!("../runtime/pi/assets/monthly-twins.json");

/// One pair of monthly-twins.json (its other fields are not read).
#[derive(Clone, Debug, PartialEq, Deserialize)]
struct Twin {
    monthly: String,
    annual: String,
    /// How the pair was found: by "id", "title" or "id+title".
    found: String,
    /// The dimensions both tables have, time left out.
    dims: Vec<String>,
    /// Per dimension, how many codes the annual table has beyond the monthly one's; a dimension not listed has none.
    #[serde(default)]
    extra_annual_codes: BTreeMap<String, usize>,
    /// The monthly table's unit codes; none when it has no unit dimension.
    #[serde(default)]
    unit: Vec<String>,
}

/// The registered pairs, read once.
/// A World Bank national-estimate id's harmonised series: the id without its NE part (SL.UEM.1524.NE.ZS@2 ->
/// SL.UEM.1524.ZS@2, SL.TLF.CACT.FM.NE.ZS@2 -> SL.TLF.CACT.FM.ZS@2); None for an id with no NE part after its first.
fn wb_harmonised(id: &str) -> Option<String> {
    let base = id.strip_suffix("@2")?;
    let parts: Vec<&str> = base.split('.').collect();
    let at = parts.iter().skip(1).position(|p| *p == "NE")? + 1;
    let kept: Vec<&str> = parts
        .iter()
        .enumerate()
        .filter(|(i, _)| *i != at)
        .map(|(_, p)| *p)
        .collect();
    Some(format!("{}@2", kept.join(".")))
}

fn monthly_twins() -> &'static [Twin] {
    static TWINS: OnceLock<Vec<Twin>> = OnceLock::new();
    TWINS.get_or_init(|| {
        #[derive(Deserialize)]
        struct File {
            pairs: Vec<Twin>,
        }
        serde_json::from_str::<File>(MONTHLY_TWINS)
            .expect("monthly-twins.json lists pairs")
            .pairs
    })
}

/// Eurostat presentation tables (toc type table) and the dataset each is cut from, found by data offline
/// (runtime/pi/assets/presentation-sources.json), compiled in so a broken file fails its test, not a run.
const PRESENTATION_SOURCES: &str = include_str!("../runtime/pi/assets/presentation-sources.json");

/// One pair of presentation-sources.json: the presentation table, its dataset, and how many cells were found equal; `codes`,
/// per dimension, the dataset's code for each table code the dataset names otherwise (tps00204's LBIRTH_NR is demo_gind's
/// LBIRTH), the cells found equal under that map; none: the same codes.
#[derive(Debug, Deserialize)]
struct PresentationSource {
    slim: String,
    source: String,
    cells: usize,
    #[serde(default)]
    codes: BTreeMap<String, BTreeMap<String, String>>,
}

/// The registered presentation tables, read once.
fn presentation_sources() -> &'static [PresentationSource] {
    static PAIRS: OnceLock<Vec<PresentationSource>> = OnceLock::new();
    PAIRS.get_or_init(|| {
        #[derive(Deserialize)]
        struct File {
            pairs: Vec<PresentationSource>,
        }
        serde_json::from_str::<File>(PRESENTATION_SOURCES)
            .expect("presentation-sources.json lists pairs")
            .pairs
    })
}

/// Extra English search words for Eurostat tables whose catalogue title is too generic for the words a question is searched
/// with (runtime/pi/assets/table-notes-en.json), compiled in so a broken file fails its test, not a run. A table's words join
/// its S text once, after its title and before its folder path; a table with no entry, and a catalogue built with no notes,
/// rank exactly as before. The words say what the table holds; they name no number and no place.
const TABLE_NOTES: &str = include_str!("../runtime/pi/assets/table-notes-en.json");

/// One entry of table-notes-en.json (its `dims`, the dimensions the words describe, are read only by the tests).
#[derive(Clone, Debug, PartialEq, Deserialize)]
struct TableNote {
    /// The Eurostat table code.
    id: String,
    words: String,
}

/// The registered notes, read once.
fn table_notes() -> &'static [TableNote] {
    static NOTES: OnceLock<Vec<TableNote>> = OnceLock::new();
    NOTES.get_or_init(|| {
        #[derive(Deserialize)]
        struct File {
            tables: Vec<TableNote>,
        }
        serde_json::from_str::<File>(TABLE_NOTES)
            .expect("table-notes-en.json lists tables")
            .tables
    })
}

/// Chinese place words the World Bank's Chinese country list does not hold (runtime/pi/assets/place-names-zh.json),
/// compiled in so a broken file fails its test, not a run: the short names of countries listed by their long form (韩国
/// for 大韩民国), and country groups (金砖国家, 东盟, 七国集团, 二十国集团) as their members by year, each with a source.
const PLACE_NAMES_ZH: &str = include_str!("../runtime/pi/assets/place-names-zh.json");

/// Where a row of place-names-zh.json is published: the page's title, its url and the day it was read.
#[derive(Clone, Debug, PartialEq, Deserialize)]
struct SourceZh {
    title: String,
    url: String,
    accessed: String,
}

/// One short name of place-names-zh.json.
#[derive(Clone, Debug, PartialEq, Deserialize)]
struct AliasZh {
    name: String,
    iso2: String,
    source: SourceZh,
}

/// One country group of place-names-zh.json: its Chinese words, its members by period, and the codes a source lists as
/// members and another does not (left out of every period).
#[derive(Clone, Debug, PartialEq, Deserialize)]
struct GroupZh {
    id: String,
    names: Vec<String>,
    /// In year order; the last one is the latest list.
    periods: Vec<GroupPeriod>,
    #[serde(default)]
    disputed: Vec<DisputedZh>,
}

/// A code one source lists as a member and another says is not, with both sources.
#[derive(Clone, Debug, PartialEq, Deserialize)]
struct DisputedZh {
    iso2: String,
    sources: Vec<SourceZh>,
}

/// The members of a group from one year to another (`to` None: still current), the members that are no country, and the
/// source of the membership change that opens the period.
#[derive(Clone, Debug, PartialEq, Deserialize)]
struct GroupPeriod {
    from: i32,
    to: Option<i32>,
    members: Vec<String>,
    #[serde(default)]
    non_country_members: Vec<NonCountryZh>,
    source: SourceZh,
}

/// A member that is no country (the EU in the G20): its Chinese name, which the page line prints, and its source.
#[derive(Clone, Debug, PartialEq, Deserialize)]
struct NonCountryZh {
    name: String,
    source: SourceZh,
}

/// The words of the page line that says which members a group's page counts: `members_of_year` ({year}, {n}) where the
/// membership changes inside the page's years, `countries_only` ({n}, {others}) where the group has members that are no
/// country, each with its `_drawn` form (the count is of the places drawn, not of the members: a member has no data, or the
/// question names a place beside the group), and `missing` ({missing}) after it when a member has no data; `line_join`
/// joins the line to the unit line, `others_join` and `missing_join` the names in it.
#[derive(Clone, Debug, PartialEq, Deserialize)]
struct BasisWordsZh {
    line_join: String,
    members_of_year: String,
    members_of_year_drawn: String,
    countries_only: String,
    countries_only_drawn: String,
    missing: String,
    union_missing: String,
    others_join: String,
    missing_join: String,
}

/// place-names-zh.json as read.
#[derive(Debug, Deserialize)]
struct PlaceNamesZh {
    aliases: Vec<AliasZh>,
    groups: Vec<GroupZh>,
    basis: BasisWordsZh,
}

/// The registered short names, groups and the basis line's words, read once.
fn place_names_zh() -> &'static PlaceNamesZh {
    static NAMES: OnceLock<PlaceNamesZh> = OnceLock::new();
    NAMES.get_or_init(|| {
        serde_json::from_str(PLACE_NAMES_ZH)
            .expect("place-names-zh.json lists aliases, groups and basis words")
    })
}

/// What a page drawn for a group the question names counts (Catalog::group_basis), every code as the page's rows write it
/// (iso2, the World Bank's iso3, or Eurostat's EL and UK; a member with no row in iso3 on an iso3 page, else iso2): the
/// group, the year its member list is of, those members (countries only), the places the question names on their own
/// (kept whatever the group), the page's places that are neither (their rows are left out), the members with no row at the
/// page's last year, and the page line's words when the page must say its basis (the membership changes inside the page's
/// years, the group has members that are no country, or a member has no data). The line's {year} and {n} are left for the
/// page's own entries of the year and the count of the places it draws, {missing} for the names of the members with no
/// data (joined by `missing_join`); `join` joins it to the unit line. Every word is the knowledge group's
/// (place-names-zh.json). A page for the EU's members (Catalog::union_basis) has the group EU, today's members as far as
/// its rows hold them, and a line only when one of them has no row at its year.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct GroupBasis {
    pub group: String,
    pub year: i32,
    /// The year of the member list (`members`): `year` when the question names a year; with none, the group's current
    /// list, the year it holds from or `year` if later (owner 11-16 08:4x item 1: 东盟 is its 11 members today). The unit
    /// line prints it.
    #[serde(default)]
    pub member_year: i32,
    pub members: Vec<String>,
    pub named: Vec<String>,
    pub dropped: Vec<String>,
    pub missing: Vec<String>,
    /// The members of `year` the flow never fetched (the question's years gave a list without them): their lack is no
    /// fact of the data, so the page is refused, never drawn with them named as having no data.
    #[serde(default)]
    pub unfetched: Vec<String>,
    pub line: Option<String>,
    /// The line a page that draws only some of the members with data says instead (its "places drawn" variant, the members
    /// with no data named as `line` names them): a page asking for the first n at one end; None where the basis has none.
    #[serde(default)]
    pub line_drawn: Option<String>,
    pub join: String,
    pub missing_join: String,
    /// The basis is said only on a page of whole years (the EU's members', union_basis: its line prints the page's year):
    /// a page of half years or months goes without it and is drawn as before (the flow's basis_of).
    #[serde(default)]
    pub whole_years_only: bool,
}

/// The last data year most tables share (the mode of their end years; the later one on a tie); None with no end year.
fn usual_end(end_year: &HashMap<String, i32>) -> Option<i32> {
    let mut count: HashMap<i32, usize> = HashMap::new();
    for &y in end_year.values() {
        *count.entry(y).or_insert(0) += 1;
    }
    count
        .into_iter()
        .max_by_key(|&(y, n)| (n, y))
        .map(|(y, _)| y)
}

/// The code a group word stands for in the Chinese name list: this prefix and the group id.
const GROUP: &str = "GROUP:";

/// The years a Chinese question writes, read as the flow's fetch window reads them (next_params question_years, its words
/// as vocabulary): a four-digit year from NAMED_FROM on standing alone directly before the year character or a range mark, spaces aside;
/// the earliest and the latest, the latest None (to this year) when the question writes one year that it runs on from or
/// compares with (a SINCE_AFTER word after it, a SINCE_BEFORE word before it). None when it writes no year.
pub(crate) fn question_span(text: &str) -> Option<(i32, Option<i32>)> {
    use crate::next_params::{NAMED_FROM, RANGE_MARKS, SINCE_AFTER, SINCE_BEFORE};
    let chars: Vec<char> = text.chars().filter(|c| !c.is_whitespace()).collect();
    let mut years: Vec<(i32, usize)> = Vec::new();
    let mut i = 0;
    while i < chars.len() {
        if !chars[i].is_ascii_digit() {
            i += 1;
            continue;
        }
        let start = i;
        while i < chars.len() && chars[i].is_ascii_digit() {
            i += 1;
        }
        let marked = chars
            .get(i)
            .is_some_and(|c| *c == '年' || RANGE_MARKS.contains(c));
        if i - start == 4 && marked {
            let y: i32 = chars[start..i]
                .iter()
                .collect::<String>()
                .parse()
                .unwrap_or(0);
            if (NAMED_FROM..=2100).contains(&y) {
                years.push((y, start));
            }
        }
    }
    let a = years.iter().map(|y| y.0).min()?;
    let b = years.iter().map(|y| y.0).max()?;
    let text = |r: std::ops::Range<usize>| chars[r].iter().collect::<String>();
    let since = a == b
        && years.iter().any(|&(_, at)| {
            let after = at + 5;
            SINCE_BEFORE.iter().any(|w| text(0..at).ends_with(w))
                || (chars.get(at + 4) == Some(&'年')
                    && SINCE_AFTER
                        .iter()
                        .any(|w| text(after.min(chars.len())..chars.len()).starts_with(w)))
        });
    Some((a, if since { None } else { Some(b) }))
}

/// The quantities a Chinese question can ask for (runtime/pi/assets/measure-families.json), compiled in so a broken file
/// fails its test, not a run. A question none of its words match asks for no listed quantity and ranks as without the file.
const MEASURE_FAMILIES: &str = include_str!("../runtime/pi/assets/measure-families.json");

/// One measure family of measure-families.json.
#[derive(Clone, Debug, PartialEq, Deserialize)]
struct Family {
    id: String,
    /// Its name as the page prints it.
    zh: String,
    /// The Chinese words that name it in a question.
    words: Vec<String>,
    /// English search words for its own tables, used only when the question asks for two or more quantities.
    en: String,
    /// The table id prefixes that hold it (a World Bank id without its "@2").
    tables: Vec<String>,
    /// Phrases that name another quantity around one of its words (人口 in 人口密度, 农村人口): a word of the family that
    /// stands inside one of them in the question is not this family's (owner 11-16 08:4x item 2: a lone 人口 is population).
    #[serde(default)]
    not_in: Vec<String>,
}

/// The registered families, read once.
fn measure_families() -> &'static [Family] {
    static FAMILIES: OnceLock<Vec<Family>> = OnceLock::new();
    FAMILIES.get_or_init(|| {
        #[derive(Deserialize)]
        struct File {
            families: Vec<Family>,
        }
        serde_json::from_str::<File>(MEASURE_FAMILIES)
            .expect("measure-families.json lists families")
            .families
    })
}

/// Whether `id` is a registered measure family.
#[cfg(test)]
pub fn family_exists(id: &str) -> bool {
    measure_families().iter().any(|f| f.id == id)
}

/// Whether the table `table` (a World Bank id with or without "@2") holds the quantity of the measure family `family`
/// (measure-families.json): its id starts with one of the family's table prefixes. False for a family the file lacks.
pub fn family_holds(family: &str, table: &str) -> bool {
    let table = table.split('@').next().unwrap_or(table);
    measure_families()
        .iter()
        .find(|f| f.id == family)
        .is_some_and(|f| f.tables.iter().any(|p| table.starts_with(p.as_str())))
}

/// The page's short name of the quantity a table holds: the reviewed `zh` of the family of measure-families.json that holds
/// it most closely, as next_visual measure_family and the leaves' words.short_measure match one (the id, its "@<version>"
/// left off): a family listing the id itself before one holding it by a listed prefix ending in "_" or ".", a longer prefix
/// before a shorter, else the first in file order (nrg_bal_peh is electricity_mix's "power generation mix" by its id, not energy_balance's
/// by "nrg_bal_"). None when no family holds it or the name holds a digit (a page line with a digit outside the table ids is
/// refused, and the short name stands where the table's own title would).
/// The page's word for a table's quantity when no family of measure-families.json holds it (family_zh_of_table gives none):
/// what a narrow's scope and selection line say in place of the short name ("among the 20 nationalities highest on this measure", in Chinese). Vocabulary for the flow.
pub const MEASURE_OTHER_ZH: &str = "本指标";

pub fn family_zh_of_table(table: &str) -> Option<String> {
    let id = table.split('@').next().unwrap_or(table);
    let mut best: Option<(&Family, usize)> = None;
    for f in measure_families() {
        let near = f
            .tables
            .iter()
            .filter_map(|h| match h.ends_with('_') || h.ends_with('.') {
                true => id.starts_with(h.as_str()).then_some(h.len()),
                false => (id == h).then_some(usize::MAX),
            })
            .max();
        if let Some(c) = near.filter(|c| best.is_none_or(|(_, b)| *c > b)) {
            best = Some((f, c));
        }
    }
    let (family, _) = best?;
    let zh = family.zh.trim();
    (!zh.is_empty() && !zh.chars().any(char::is_numeric)).then(|| zh.to_string())
}

/// measure-families.json's denominator words: a family word between an opening word (占) and the nearest closing word
/// (比重, 比例, ...) at most `max_chars` characters on is that share's whole, not a quantity the question asks for.
#[derive(Clone, Debug, Deserialize)]
struct Denominator {
    opens: Vec<String>,
    closes: Vec<String>,
    /// A joining word or a comma: the whole ends before it, so a second quantity asked after it is never blanked.
    stops: Vec<String>,
    /// Words right after an opening word that make it a share said whole (占比), with no whole to blank.
    not_after_open: Vec<String>,
    max_chars: usize,
}

fn denominator() -> &'static Denominator {
    static D: OnceLock<Denominator> = OnceLock::new();
    D.get_or_init(|| {
        #[derive(Deserialize)]
        struct File {
            denominator: Denominator,
        }
        serde_json::from_str::<File>(MEASURE_FAMILIES)
            .expect("measure-families.json has its denominator words")
            .denominator
    })
}

/// `q` (measure_chars) with each share's whole blanked (`denominator`), so no family word matches inside it.
fn blank_denominators(q: &mut [char]) {
    let d = denominator();
    let words = |ws: &[String]| {
        ws.iter()
            .map(|w| measure_chars(w))
            .filter(|w| !w.is_empty())
            .collect::<Vec<_>>()
    };
    let (opens, closes, stops, not_after) = (
        words(&d.opens),
        words(&d.closes),
        words(&d.stops),
        words(&d.not_after_open),
    );
    let at = |q: &[char], i: usize, w: &[char]| q.get(i..i + w.len()) == Some(w);
    let mut i = 0;
    while i < q.len() {
        let Some(open) = opens.iter().find(|w| at(q, i, w)) else {
            i += 1;
            continue;
        };
        let from = i + open.len();
        if not_after.iter().any(|w| at(q, from, w)) {
            i = from;
            continue;
        }
        let stop = (from..q.len().min(from + d.max_chars + 1))
            .find(|&j| stops.iter().any(|w| at(q, j, w)));
        let end = stop.unwrap_or_else(|| q.len().min(from + d.max_chars + 1));
        let close = (from..end).find(|&j| closes.iter().any(|w| at(q, j, w)));
        // with no closing word the whole runs to the clause's end (占 GDP，谁顺差最大: user 11-07 「全按推荐」⑦, only the
        // numerator is asked), a stop or the question's end within max_chars; past max_chars nothing is blanked
        let clause = stop.or((q.len() <= from + d.max_chars).then_some(q.len()));
        if let Some(to) = close.or(clause) {
            q[from..to].iter_mut().for_each(|c| *c = '\0');
            i = to;
        } else {
            i = from;
        }
    }
}

/// A question's text as the family words are matched on it: spaces removed, letters upper-cased.
fn measure_chars(text: &str) -> Vec<char> {
    text.chars()
        .filter(|c| !c.is_whitespace())
        .flat_map(char::to_uppercase)
        .collect()
}

/// The words a question asks for a ranked set of economies with (runtime/pi/assets/rank-phrases-zh.json), compiled in so a
/// broken file fails its test, not a run.
const RANK_PHRASES: &str = include_str!("../runtime/pi/assets/rank-phrases-zh.json");

/// The count slot of a rank-phrases-zh.json word.
const COUNT_SLOT: &str = "{n}";

/// A ranking the Chinese question asks for in place of named places (the ten most populous economies): the reference
/// indicator the set is ranked by, how many economies the question asks for (None: it names no count), and the words that
/// asked. Read by rule from the question alone; it holds no economy: the program ranks the set from the fetched rows of `by`.
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub struct RankAsked {
    pub by: String,
    pub n: Option<usize>,
    pub phrase: String,
}

/// One entry of rank-phrases-zh.json. Unknown fields are refused, so an entry that types a list of economies (codes,
/// members) fails to load instead of being read as a ranking.
#[derive(Clone, Debug, PartialEq, Deserialize)]
#[serde(deny_unknown_fields)]
struct RankPhrase {
    by: String,
    words: Vec<String>,
}

/// rank-phrases-zh.json read from its text: Err when it is not the registered form (an unknown field, a reference id that is
/// not an indicator code, a word with no Chinese character, a word with two count slots, two entries with one reference).
fn rank_phrases_from(text: &str) -> Result<Vec<RankPhrase>, String> {
    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    struct File {
        #[allow(dead_code)]
        note: String,
        phrases: Vec<RankPhrase>,
    }
    let file: File =
        serde_json::from_str(text).map_err(|e| format!("rank-phrases-zh.json: {e}"))?;
    let mut seen = BTreeSet::new();
    for p in &file.phrases {
        let code = !p.by.is_empty()
            && p.by.chars().next().is_some_and(|c| c.is_ascii_uppercase())
            && p.by
                .chars()
                .all(|c| c.is_ascii_uppercase() || c.is_ascii_digit() || c == '.' || c == '_');
        if !code {
            return Err(format!(
                "rank-phrases-zh.json: {:?} is not an indicator code",
                p.by
            ));
        }
        if !seen.insert(p.by.clone()) {
            return Err(format!("rank-phrases-zh.json: {} has two entries", p.by));
        }
        if p.words.is_empty() {
            return Err(format!("rank-phrases-zh.json: {} has no words", p.by));
        }
        for w in &p.words {
            if !w.chars().any(|c| ('\u{4e00}'..='\u{9fff}').contains(&c)) {
                return Err(format!(
                    "rank-phrases-zh.json: {w:?} has no Chinese character"
                ));
            }
            if w.matches(COUNT_SLOT).count() > 1 {
                return Err(format!("rank-phrases-zh.json: {w:?} has two count slots"));
            }
        }
    }
    Ok(file.phrases)
}

/// The registered ranking words, read once.
fn rank_phrases() -> &'static [RankPhrase] {
    static PHRASES: OnceLock<Vec<RankPhrase>> = OnceLock::new();
    PHRASES.get_or_init(|| {
        rank_phrases_from(RANK_PHRASES).expect("rank-phrases-zh.json is the registered form")
    })
}

/// A count written at `at`: Arabic digits (1 to 999), or one to ninety-nine in Chinese numerals (a digit word alone, ten, ten
/// and a digit word, a digit word and ten with or without one more digit word), with the characters it takes. None for no
/// count or zero.
fn count_at(chars: &[char], at: usize) -> Option<(usize, usize)> {
    let digits: String = chars[at..]
        .iter()
        .take_while(|c| c.is_ascii_digit())
        .take(3)
        .collect();
    if !digits.is_empty() {
        let n: usize = digits.parse().ok()?;
        return (n > 0).then_some((n, digits.chars().count()));
    }
    let unit = |c: char| {
        "一二三四五六七八九"
            .chars()
            .position(|d| d == c)
            .map(|i| i + 1)
            .or((c == '两').then_some(2))
    };
    let ten = |i: usize| chars.get(i) == Some(&'十');
    match (chars.get(at).copied().and_then(unit), ten(at)) {
        // ten, or ten and a digit word (10 to 19)
        (None, true) => match chars.get(at + 1).copied().and_then(unit) {
            Some(u) => Some((10 + u, 2)),
            None => Some((10, 1)),
        },
        // a digit word and ten, with or without one more (20 to 99)
        (Some(t), _) if ten(at + 1) => match chars.get(at + 2).copied().and_then(unit) {
            Some(u) => Some((t * 10 + u, 3)),
            None => Some((t * 10, 2)),
        },
        (Some(u), _) => Some((u, 1)),
        (None, false) => None,
    }
}

/// The mark before a number that makes it an ordinal (the second): such a number is no count.
const ORDINAL_MARK: char = '第';

/// `word` matched at `at` of `chars`: the count its slot read (None for a word with no slot) and the characters it took.
fn word_at(chars: &[char], at: usize, word: &str) -> Option<(Option<usize>, usize)> {
    let (before, after) = match word.split_once(COUNT_SLOT) {
        Some((b, a)) => (b, Some(a)),
        None => (word, None),
    };
    let before: Vec<char> = before.chars().collect();
    if !chars[at..].starts_with(&before) {
        return None;
    }
    let Some(after) = after else {
        return Some((None, before.len()));
    };
    // an ordinal (the second largest economy) names one place in a ranking, never how many the question asks for
    if (at + before.len())
        .checked_sub(1)
        .is_some_and(|i| chars[i] == ORDINAL_MARK)
    {
        return None;
    }
    let (n, took) = count_at(chars, at + before.len())?;
    let after: Vec<char> = after.chars().collect();
    let end = at + before.len() + took;
    chars[end..]
        .starts_with(&after)
        .then_some((Some(n), end + after.len() - at))
}

/// A level below the country asked for (BELOW_COUNTRY_ZH, NOT_BELOW_COUNTRY_ZH aside), as `Catalog::uncovered` reads it.
fn below_country_asked(question_zh: &str) -> bool {
    let not: Vec<(usize, usize)> = NOT_BELOW_COUNTRY_ZH
        .iter()
        .flat_map(|n| {
            question_zh
                .match_indices(*n)
                .map(|(at, m)| (at, at + m.len()))
        })
        .collect();
    BELOW_COUNTRY_ZH.iter().any(|w| {
        question_zh
            .match_indices(*w)
            .any(|(at, m)| !not.iter().any(|&(a, b)| at < b && a < at + m.len()))
    })
}

/// The ranking the Chinese question asks for (rank-phrases-zh.json), read by rule from the question alone, spaces aside: at
/// the first position where a registered word matches (its longest word there), that entry's reference and the count its
/// slot read. None when no word matches, when words of two references match (which one the question means is not fixed),
/// or when the question asks for a level below the country (the most populous cities): the question then reads as before.
pub fn rank_asked_zh(question_zh: &str) -> Option<RankAsked> {
    if below_country_asked(question_zh) {
        return None;
    }
    let chars: Vec<char> = question_zh.chars().filter(|c| !c.is_whitespace()).collect();
    let mut words: Vec<(&RankPhrase, &String)> = rank_phrases()
        .iter()
        .flat_map(|p| p.words.iter().map(move |w| (p, w)))
        .collect();
    words.sort_by_key(|(_, w)| std::cmp::Reverse(w.replace(COUNT_SLOT, "").chars().count()));
    let mut found: Option<RankAsked> = None;
    let mut i = 0;
    while i < chars.len() {
        match words
            .iter()
            .find_map(|(p, w)| word_at(&chars, i, w).map(|m| (p, m)))
        {
            Some((p, (n, took))) => {
                match found.as_ref().map(|f| f.by == p.by) {
                    None => {
                        found = Some(RankAsked {
                            by: p.by.clone(),
                            n,
                            phrase: chars[i..i + took].iter().collect(),
                        })
                    }
                    Some(false) => return None,
                    Some(true) => {}
                }
                i += took;
            }
            None => i += 1,
        }
    }
    found
}

/// The whole classes of questions the new route cannot answer (runtime/pi/assets/scope-refusal-zh.json, user 11-08 item 1),
/// compiled in so a broken file fails its test, not a run.
const SCOPE_REFUSAL: &str = include_str!("../runtime/pi/assets/scope-refusal-zh.json");

/// A question refused for its whole class before any search: the class id, the sentence the stop says, and the words (or
/// the rule) that matched.
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub struct ScopeRefusal {
    pub class: String,
    pub reason_zh: String,
    pub hit: String,
    /// Some(year) when the one thing refused is a future year the legal-targets registry holds a target for (owner
    /// 11-22 23:59, let target years through): the refusal is held, not lifted. The flow lets the question on to the page step and stops
    /// with this same refusal unless the picked page runs against that year's target.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub target_year: Option<i32>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct ScopeJoined {
    joiners: Vec<String>,
    suffixes: Vec<String>,
    max: usize,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct ScopeClass {
    id: String,
    reason_zh: String,
    #[serde(default)]
    words: Vec<String>,
    #[serde(default)]
    gaps: Vec<(String, String, usize)>,
    #[serde(default)]
    joined: Option<ScopeJoined>,
    #[serde(default)]
    month_numbers: bool,
    #[serde(default)]
    future_year: bool,
    #[serde(default)]
    not: Vec<String>,
    /// Gaps let through after a leader asked (owner 11-14 18:2x): see LeaderGap.
    #[serde(default)]
    leader_gaps: Vec<LeaderGap>,
    /// Words of a data ask (each year, trend, how many, which country ...): a question holding one is no hit of this class, whatever else it holds
    /// (owner 12-01: an event asked together with a countable quantity, "what is behind the electricity price surge, and how much did it rise each year", goes on to the search;
    /// letting it through costs the search's seconds, refusing it would lose a page). Empty for every class but event_claim.
    #[serde(default)]
    unless: Vec<String>,
}

/// A `gaps` rule's first word that is no hit when the words before it ask for a leader: `lead` followed by `mark` within
/// `within` characters (人最多的，是不是也最富 asks the leader's position on another quantity, the 名次对照 split; owner
/// 11-14 18:2x). Only this narrowing: a gap with no leader before it is refused as before.
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct LeaderGap {
    gap: String,
    lead: char,
    mark: char,
    within: usize,
}

fn scope_classes_from(text: &str) -> Result<Vec<ScopeClass>, String> {
    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    struct File {
        #[allow(dead_code)]
        note: String,
        classes: Vec<ScopeClass>,
    }
    let file: File =
        serde_json::from_str(text).map_err(|e| format!("scope-refusal-zh.json: {e}"))?;
    for c in &file.classes {
        if c.words
            .iter()
            .chain(c.not.iter())
            .chain(c.unless.iter())
            .any(|w| w.trim().is_empty())
            || c.reason_zh.trim().is_empty()
        {
            return Err(format!(
                "scope-refusal-zh.json: class {} holds an empty word or reason",
                c.id
            ));
        }
    }
    Ok(file.classes)
}

fn scope_classes() -> &'static [ScopeClass] {
    static CLASSES: OnceLock<Vec<ScopeClass>> = OnceLock::new();
    CLASSES.get_or_init(|| {
        scope_classes_from(SCOPE_REFUSAL).expect("scope-refusal-zh.json is the registered form")
    })
}

/// The knowledge group's country name table (economy-names.json; its Chinese names), read for the scope check's place words.
const ECONOMY_NAMES_ZH: &str = include_str!("../runtime/pi/assets/economy-names.json");

/// The Chinese place words a question may name a measure by, longest first: each country's Chinese name
/// (economy-names.json), the short names and the group words of place-names-zh.json.
fn place_words_zh() -> &'static [String] {
    static W: OnceLock<Vec<String>> = OnceLock::new();
    W.get_or_init(|| {
        let v: serde_json::Value =
            serde_json::from_str(ECONOMY_NAMES_ZH).expect("economy-names.json parses");
        let mut w: Vec<String> = v["economies"]
            .as_array()
            .into_iter()
            .flatten()
            .filter_map(|e| e["zh"].as_str().map(str::to_string))
            .collect();
        let p = place_names_zh();
        w.extend(p.aliases.iter().map(|a| a.name.clone()));
        w.extend(p.groups.iter().flat_map(|g| g.names.iter().cloned()));
        // the region words (欧元区, 北欧) and the group nouns no country holds (发展中国家, read whole, never its 中国)
        w.extend(
            REGION_WORDS_ZH
                .iter()
                .chain(NOT_PLACE_ZH.iter())
                .map(|x| x.to_string()),
        );
        w.retain(|x| !x.is_empty());
        w.sort_by(|a, b| b.chars().count().cmp(&a.chars().count()).then(a.cmp(b)));
        w.dedup();
        w
    })
}

/// The words between a place or a year and the measure they name, left out on both sides (北欧各国失业率, 欧盟平均失业率,
/// 2023年的失业率 → 失业率).
const AFTER_PLACE_ZH: [&str; 3] = ["的", "各国", "平均"];

/// The characters before a place word that make it the object of the measure, not the place the measure is of (对东欧出口).
const OBJECT_MARKS_ZH: [char; 4] = ['对', '向', '从', '自'];

/// The measure the right side of a joining word names after the place or the year it starts with (法国失业率 → 失业率,
/// 2023年的失业率 → 失业率, 法国对东欧出口总量 → 对东欧出口总量), the AFTER_PLACE_ZH words after it left out; None when
/// no place or year starts it, or nothing follows it.
fn measure_after_place(side: &str) -> Option<String> {
    let c: Vec<char> = side.chars().collect();
    let year = c.len() >= 5 && c[..4].iter().all(|d| d.is_ascii_digit()) && c[4] == '年';
    let place = place_words_zh()
        .iter()
        .find(|w| side.starts_with(w.as_str()))
        .map(|w| w.chars().count());
    let end = if year { Some(5) } else { place }?;
    let rest: String = c[end..].iter().collect();
    let mut rest = rest.as_str();
    while let Some(r) = AFTER_PLACE_ZH.iter().find_map(|p| rest.strip_prefix(p)) {
        rest = r;
    }
    (!rest.is_empty()).then(|| rest.to_string())
}

/// Whether the left side of a joining word ends with the measure `m` right after a place or a year (the AFTER_PLACE_ZH
/// words between them allowed), the place not the object of a mark before it (德国对东欧出口总量 does not name 出口总量
/// of 东欧): then the two sides name one measure twice.
fn names_measure_after_place(left: &str, m: &str) -> bool {
    let Some(mut head) = left.strip_suffix(m) else {
        return false;
    };
    while let Some(h) = AFTER_PLACE_ZH.iter().find_map(|p| head.strip_suffix(p)) {
        head = h;
    }
    let c: Vec<char> = head.chars().collect();
    let n = c.len();
    let year = n >= 5
        && c[n - 1] == '年'
        && c[n - 5..n - 1].iter().all(|d| d.is_ascii_digit())
        && (n == 5 || !c[n - 6].is_ascii_digit());
    let place = place_words_zh()
        .iter()
        .find(|w| head.ends_with(w.as_str()))
        .map(|w| w.chars().count());
    match (year, place) {
        (true, _) => true,
        (false, Some(k)) => !(n > k && OBJECT_MARKS_ZH.contains(&c[n - k - 1])),
        (false, None) => false,
    }
}

/// The class of question the knowledge group refuses from its words alone, before any search (user 11-08 item 1: causes,
/// forecasts, places below a country, two measures' relation, derived ratios, quarters and months, opinions; owner 12-01
/// 14:4x: events and claims, split off before the search); None for a question none of them takes. `this_year` is the program's clock year: a four-digit year after it is a forecast.
#[cfg(test)]
pub fn scope_refused_zh(question_zh: &str, this_year: i32) -> Option<ScopeRefusal> {
    scope_refused_targets_zh(question_zh, this_year, &[])
}

/// scope_refused_zh, where a future year that is one of `target_years` (the years the legal-targets registry holds a target
/// for) is held instead of refused: every other class and word still refuses first, a second future year refuses, and
/// the held refusal comes back with target_year set for the flow to settle at the page step.
pub fn scope_refused_targets_zh(
    question_zh: &str,
    this_year: i32,
    target_years: &[i32],
) -> Option<ScopeRefusal> {
    let mut held: Option<ScopeRefusal> = None;
    let plain: String = question_zh.chars().filter(|c| !c.is_whitespace()).collect();
    for c in scope_classes() {
        // a data ask in the question lets this class's words through (ScopeClass::unless)
        if c.unless.iter().any(|u| plain.contains(u.as_str())) {
            continue;
        }
        let mut q = plain.clone();
        for n in &c.not {
            q = q.replace(n.as_str(), &"\u{3000}".repeat(n.chars().count()));
        }
        let chars: Vec<char> = q.chars().collect();
        let refuse = |hit: String| {
            Some(ScopeRefusal {
                class: c.id.clone(),
                reason_zh: c.reason_zh.clone(),
                hit,
                target_year: None,
            })
        };
        // a word starting with 年 (年后) right after a four-digit year before this one asks from that past year on (2008年以后)
        let after_year = |i: usize| {
            let back: Vec<char> = q[..i].chars().rev().take(5).collect();
            let year: String = back.iter().take(4).rev().collect();
            back.len() >= 4
                && back[..4].iter().all(|d| d.is_ascii_digit())
                && back.get(4).is_none_or(|d| !d.is_ascii_digit())
                && year.parse::<i32>().is_ok_and(|y| y < this_year)
        };
        let hit = |w: &String| {
            q.match_indices(w.as_str())
                .any(|(i, _)| !(w.starts_with('年') && after_year(i)))
        };
        if let Some(w) = c.words.iter().find(|w| hit(w)) {
            return refuse(w.clone());
        }
        for (a, b, n) in &c.gaps {
            for (i, _) in q.match_indices(a.as_str()) {
                let after: String = q[i + a.len()..]
                    .chars()
                    .take(n + b.chars().count())
                    .collect();
                let led = c.leader_gaps.iter().any(|l| {
                    let head: Vec<char> = q[..i].chars().collect();
                    l.gap == *a
                        && head.iter().enumerate().any(|(k, &ch)| {
                            ch == l.lead
                                && head[k + 1..].iter().take(l.within).any(|&m| m == l.mark)
                        })
                });
                if after.contains(b.as_str()) && !led {
                    return refuse(format!("{a}…{b}"));
                }
            }
        }
        if let Some(j) = &c.joined {
            for joiner in &j.joiners {
                for (i, _) in q.match_indices(joiner.as_str()) {
                    let left = &q[..i];
                    let right: String = q[i + joiner.len()..].chars().take(j.max).collect();
                    // one measure named twice, by two places or two years (德国失业率和法国失业率, 2000年的失业率和2023年的
                    // 失业率): the same words follow a place or a year on both sides; two quantities that end alike
                    // (GDP增长率和人口增长率) stay two measures (review 11-08)
                    let same = |l: &str, r: &str, _x: &str| {
                        measure_after_place(r).is_some_and(|m| names_measure_after_place(l, &m))
                    };
                    let ends = |s: &str| j.suffixes.iter().find(|x| s.ends_with(x.as_str()));
                    let right_ok = (1..=right.chars().count()).any(|k| {
                        let r: String = right.chars().take(k).collect();
                        ends(&r).is_some_and(|x| !same(left, &r, x))
                    });
                    if ends(left).is_some() && right_ok {
                        return refuse(format!("…{joiner}…"));
                    }
                }
            }
        }
        if c.month_numbers {
            const NUMS: [&str; 12] = [
                "十二", "十一", "十", "一", "二", "三", "四", "五", "六", "七", "八", "九",
            ];
            for (k, ch) in chars.iter().enumerate() {
                if *ch == '月' && k > 0 {
                    let before: String = chars[..k].iter().collect();
                    let digits: String = before
                        .chars()
                        .rev()
                        .take_while(|d| d.is_ascii_digit())
                        .collect::<Vec<_>>()
                        .into_iter()
                        .rev()
                        .collect();
                    let month_digit = digits.parse::<u32>().is_ok_and(|m| (1..=12).contains(&m))
                        && digits.len() <= 2;
                    let month_word = NUMS.iter().any(|w| before.ends_with(w));
                    if month_digit || month_word {
                        return refuse(format!(
                            "{}月",
                            if month_digit { digits } else { String::new() }
                        ));
                    }
                }
                if (*ch == 'Q' || *ch == 'q')
                    && chars.get(k + 1).is_some_and(|d| ('1'..='4').contains(d))
                    && (k == 0 || !chars[k - 1].is_ascii_alphabetic())
                {
                    return refuse(format!("Q{}", chars[k + 1]));
                }
            }
        }
        if c.future_year {
            for (k, _) in chars.iter().enumerate() {
                let run: String = chars[k..].iter().take(4).collect();
                let bounded = (k == 0 || !chars[k - 1].is_ascii_digit())
                    && chars.get(k + 4).is_none_or(|d| !d.is_ascii_digit());
                if run.len() == 4
                    && run.chars().all(|d| d.is_ascii_digit())
                    && bounded
                    && run.parse::<i32>().is_ok_and(|y| y > this_year)
                {
                    let year = run.parse::<i32>().ok();
                    let target = year.filter(|y| target_years.contains(y));
                    match (&held, target) {
                        (None, Some(_)) => {
                            held = refuse(format!("{run}年")).map(|r| ScopeRefusal {
                                target_year: target,
                                ..r
                            });
                        }
                        (Some(h), Some(_)) if h.target_year == target => {}
                        _ => return refuse(format!("{run}年")),
                    }
                }
            }
        }
    }
    held
}

/// One quantity the Chinese question asks for, judged by the program from the question alone (never from the model).
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub struct Asked {
    /// The family id in measure-families.json.
    pub id: String,
    /// Its name as the page prints it, the only name the page may use for it.
    pub zh: String,
    /// The table id prefixes that hold it.
    pub tables: Vec<String>,
    /// `top5` only: the offered tables that hold it, best first. Empty means no offered table answers this quantity, the
    /// one case in which the page may say it cannot be answered.
    pub offered: Vec<String>,
}

impl Asked {
    /// Whether the table `id` (a World Bank id with or without "@2") holds this quantity.
    pub fn holds(&self, id: &str) -> bool {
        let id = id.split('@').next().unwrap_or(id);
        self.tables.iter().any(|p| id.starts_with(p.as_str()))
    }

    /// Whether the candidate holds this quantity: its id starts with one of the family's prefixes (`holds`), or its
    /// catalogue title names every word of the family's English search words (`title_names`) and no family with more of
    /// those words names it as well (a per-capita title is gdp_pc's, not gdp's). A summary table outside the prefixes
    /// (tps00191, "Asylum applicants by type - annual aggregated data") is then the asylum family's like migr_asy*.
    pub fn holds_candidate(&self, c: &Candidate) -> bool {
        self.holds(&c.id) || {
            let fams = measure_families();
            let words = |f: &Family| en_words(&f.en);
            match fams.iter().find(|f| f.id == self.id) {
                Some(f) => {
                    let mine = words(f);
                    title_names(&c.title, &mine)
                        && !fams.iter().any(|g| {
                            let theirs = words(g);
                            g.id != f.id
                                && theirs.len() > mine.len()
                                && mine.iter().all(|w| theirs.contains(w))
                                && title_names(&c.title, &theirs)
                        })
                }
                None => false,
            }
        }
    }
}

/// The content words of a family's English search words: lowercase, letters only, four letters or more.
fn en_words(en: &str) -> Vec<String> {
    en.split(|c: char| !c.is_ascii_alphabetic())
        .filter(|w| w.len() >= 4)
        .map(str::to_ascii_lowercase)
        .collect()
}

/// Whether a catalogue title holds every one of `words` as a word of its own (case aside); no words, no match.
fn title_names(title: &str, words: &[String]) -> bool {
    let t: Vec<String> = title
        .split(|c: char| !c.is_ascii_alphanumeric())
        .map(str::to_ascii_lowercase)
        .collect();
    !words.is_empty() && words.iter().all(|w| t.iter().any(|x| x == w))
}

/// The quantities the Chinese question asks for, in the order their words are matched: longest word first, a matched span
/// used up so a shorter word inside it does not match again, each family once.
pub fn asked_zh(question_zh: &str) -> Vec<Asked> {
    asked_of_chars(question_chars(question_zh))
}

/// A question in measure_chars form with the span of a ranking phrase that counts its economies (rank_asked_zh: 人口最多的
/// 十个, 经济规模最大的五个) blanked: it chooses the places, the quantity it ranks by is not one the question asks for
/// (measure-families.json's note: a big-population filter is no measure word). A phrase with no count (人口最多) stays,
/// since a question about named places says it of a quantity it asks (人口最多的是不是也最富).
fn question_chars(question_zh: &str) -> Vec<char> {
    let mut q = measure_chars(question_zh);
    if let Some(phrase) = rank_asked_zh(question_zh)
        .filter(|r| r.n.is_some())
        .map(|r| measure_chars(&r.phrase))
    {
        let mut i = 0;
        while !phrase.is_empty() && i + phrase.len() <= q.len() {
            if q[i..i + phrase.len()] == phrase[..] {
                q[i..i + phrase.len()].iter_mut().for_each(|c| *c = '\0');
                i += phrase.len();
            } else {
                i += 1;
            }
        }
    }
    q
}

/// asked_zh's quantities in the order the question first names them (the answer plan's blocks follow the question):
/// each family at the earliest place one of its words stands in the question; the set is asked_zh's.
#[cfg_attr(not(test), allow(dead_code))] // read by the answer plan prototype only (built for tests) until it is on the flow
pub fn asked_zh_in_order(question_zh: &str) -> Vec<Asked> {
    let q = question_chars(question_zh);
    let mut found = asked_of_chars(q.clone());
    let first = |a: &Asked| -> usize {
        measure_families()
            .iter()
            .find(|f| f.id == a.id)
            .map_or(usize::MAX, |f| {
                f.words
                    .iter()
                    .filter_map(|w| {
                        let w = measure_chars(w);
                        (!w.is_empty() && w.len() <= q.len())
                            .then(|| q.windows(w.len()).position(|x| x == &w[..]))
                            .flatten()
                    })
                    .min()
                    .unwrap_or(usize::MAX)
            })
    };
    found.sort_by_key(|a| first(a));
    found
}

/// The aggregate code of a group the question names that has rows of its own (PEER_AGGREGATES_ZH: 欧盟 is EUU), the whole
/// a page about its members can also draw; none for a group with no rows of its own (东盟) or no group.
#[cfg_attr(not(test), allow(dead_code))] // read by the answer plan prototype only (built for tests) until it is on the flow
pub fn group_aggregate_zh(question_zh: &str) -> Option<&'static str> {
    PEER_AGGREGATES_ZH
        .iter()
        .find(|(w, _)| question_zh.contains(w))
        .map(|(_, code)| *code)
}

/// The ids of the quantities the Chinese question asks for once the chosen table is known: its reviewed Chinese name
/// (`table_zh`, up to its first bracket or dash, where an edition or partner note starts), said whole in the question, is
/// that one table's quantity, so its span is blanked before the family words are matched and a family word inside it is
/// no second quantity asked. A family the table `table` holds is kept. With no name, or a name the question does not say
/// whole, the ids are asked_zh's.
pub fn asked_beside_table(question_zh: &str, table: &str, table_zh: Option<&str>) -> Vec<String> {
    let mut q = question_chars(question_zh);
    let name = table_zh
        .map(|zh| measure_chars(zh.split(['（', '(', '—']).next().unwrap_or(zh)))
        .unwrap_or_default();
    if name.len() >= 2 {
        let mut i = 0;
        while i + name.len() <= q.len() {
            if q[i..i + name.len()] == name[..] {
                q[i..i + name.len()].iter_mut().for_each(|c| *c = '\0');
                i += name.len();
            } else {
                i += 1;
            }
        }
    }
    let still = asked_of_chars(q);
    asked_zh(question_zh)
        .into_iter()
        .filter(|a| a.holds(table) || still.iter().any(|s| s.id == a.id))
        .map(|a| a.id)
        .collect()
}

/// asked_zh over a question already in measure_chars form.
fn asked_of_chars(mut q: Vec<char>) -> Vec<Asked> {
    blank_denominators(&mut q);
    // where each family's not_in phrases stand in the question as asked: a word of the family inside one is not matched
    let original = q.clone();
    let inside = |f: &Family, at: usize, len: usize| {
        f.not_in
            .iter()
            .map(|p| measure_chars(p))
            .filter(|p| p.len() > len)
            .any(|p| {
                (at.saturating_sub(p.len() - len)..=at)
                    .any(|s| s + p.len() <= original.len() && original[s..s + p.len()] == p[..])
            })
    };
    let mut words: Vec<(Vec<char>, &Family)> = measure_families()
        .iter()
        .flat_map(|f| f.words.iter().map(move |w| (measure_chars(w), f)))
        .filter(|(w, _)| !w.is_empty())
        .collect();
    words.sort_by_key(|a| std::cmp::Reverse(a.0.len()));
    let mut found: Vec<Asked> = Vec::new();
    for (w, f) in &words {
        let mut hit = false;
        let mut i = 0;
        while i + w.len() <= q.len() {
            if q[i..i + w.len()] == w[..] && !inside(f, i, w.len()) {
                q[i..i + w.len()].iter_mut().for_each(|c| *c = '\0');
                hit = true;
                i += w.len();
            } else {
                i += 1;
            }
        }
        if hit && !found.iter().any(|a| a.id == f.id) {
            found.push(Asked {
                id: f.id.clone(),
                zh: f.zh.clone(),
                tables: f.tables.clone(),
                offered: Vec::new(),
            });
        }
    }
    found
}

/// The SDMX freqs a Eurostat time code can hold, annual first.
pub const FREQS: [&str; 6] = ["A", "S", "Q", "M", "W", "D"];

/// The SDMX freq of a metabase time code: 2024 A, 2024S1 S, 2024Q1 Q, 2024M08 M, 2024W05 W, 2024M08D01 D; none for
/// another form (LTAA, a long-term average).
pub fn time_freq(code: &str) -> Option<&'static str> {
    let b = code.as_bytes();
    let digits =
        |r: std::ops::Range<usize>| b.get(r).is_some_and(|d| d.iter().all(u8::is_ascii_digit));
    if !digits(0..4) {
        return None;
    }
    match (b.len(), b.get(4)) {
        (4, None) => Some("A"),
        (6, Some(b'S')) if digits(5..6) => Some("S"),
        (6, Some(b'Q')) if digits(5..6) => Some("Q"),
        (7, Some(b'M')) if digits(5..7) => Some("M"),
        (7, Some(b'W')) if digits(5..7) => Some("W"),
        (10, Some(b'M')) if digits(5..7) && b[7] == b'D' && digits(8..10) => Some("D"),
        _ => None,
    }
}

impl TableMeta {
    /// The freq a Eurostat fetch asks for: A when the table holds annual codes or the metabase lists no time code (as
    /// before freqs were read), else the one other freq it holds. Err for a table holding two or more and no A: there is
    /// no one freq to ask, and the program does not guess.
    pub fn freq(&self) -> Result<&str, String> {
        match self.freqs.as_slice() {
            [] => Ok("A"),
            [(f, _, _), ..] if f == "A" => Ok("A"),
            [(f, _, _)] => Ok(f),
            more => Err(format!(
                "{} holds the freqs {} and no annual one: there is no one freq to fetch",
                self.id,
                more.iter()
                    .map(|(f, _, _)| f.as_str())
                    .collect::<Vec<_>>()
                    .join(", ")
            )),
        }
    }
}

/// A place the Chinese question names: a country's iso2 code, or a region word (the EU, Europe ...).
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Place {
    Country(String),
    Region,
}

/// The original files, already read. `cl` is (dim, file text).
pub struct Raw {
    pub toc: String,
    pub metabase: String,
    pub cl: Vec<(String, String)>,
    pub wb_indicators: serde_json::Value,
    pub wb_countries: serde_json::Value,
    pub wb_countries_zh: serde_json::Value,
    pub nuts: String,
}

impl Raw {
    pub fn read(dir: &Path) -> Result<Raw> {
        let text = |name: &str| {
            std::fs::read_to_string(dir.join(name)).with_context(|| format!("read {name}"))
        };
        let json =
            |name: &str| -> Result<serde_json::Value> { Ok(serde_json::from_str(&text(name)?)?) };
        let mut cl = Vec::new();
        for entry in std::fs::read_dir(dir.join("cl")).context("read cl/")? {
            let path = entry?.path();
            if let Some(dim) = path
                .file_name()
                .and_then(|n| n.to_str())
                .and_then(|n| n.strip_suffix(".tsv"))
            {
                cl.push((dim.to_string(), std::fs::read_to_string(&path)?));
            }
        }
        cl.sort();
        let nuts =
            String::from_utf8_lossy(&std::fs::read(dir.join("nuts-2024-at.csv"))?).into_owned();
        Ok(Raw {
            toc: text("toc.txt")?,
            metabase: text("metabase.txt")?,
            cl,
            wb_indicators: json("wb-indicators.json")?,
            wb_countries: json("wb-countries.json")?,
            wb_countries_zh: json("wb-countries-zh.json")?,
            nuts,
        })
    }
}

/// Lines as Python's text mode gives them (\r\n, \r and \n all end a line).
fn lines(text: &str) -> impl Iterator<Item = &str> {
    text.split_inclusive(['\n', '\r'])
        .scan(false, |after_cr, piece| {
            let skip = *after_cr && piece == "\n";
            *after_cr = piece.ends_with('\r');
            Some(if skip {
                None
            } else {
                Some(piece.trim_end_matches(['\n', '\r']))
            })
        })
        .flatten()
}

fn words(s: &str, digits: bool) -> Vec<String> {
    s.to_lowercase()
        .split(|c: char| !(c.is_ascii_lowercase() || (digits && c.is_ascii_digit())))
        .filter(|w| !w.is_empty())
        .map(str::to_string)
        .collect()
}

/// Search tokens: lower-case words, stop words dropped, plain plural endings cut.
pub fn toks(s: &str) -> Vec<String> {
    let stop: HashSet<&str> = STOP.split(' ').collect();
    words(s, true)
        .into_iter()
        .filter(|w| !stop.contains(w.as_str()))
        .map(|w| {
            if w.len() > 4 && w.ends_with("ies") {
                format!("{}y", &w[..w.len() - 3])
            } else if w.len() > 3 && w.ends_with('s') && !w.ends_with("ss") {
                w[..w.len() - 1].to_string()
            } else {
                w
            }
        })
        .collect()
}

/// A search text's tokens without SCOPE_TOKENS; all of them when that would leave none.
fn quantity_toks(text: &str) -> Vec<String> {
    let all = toks(text);
    let kept: Vec<String> = all
        .iter()
        .filter(|w| !SCOPE_TOKENS.split(' ').any(|t| t == w.as_str()))
        .cloned()
        .collect();
    if kept.is_empty() {
        all
    } else {
        kept
    }
}

/// A place name as matched in English text: lower case, "(...)" removed, letters only.
/// `code` is `own` or a version of it: `own`, digits, and at most an underscore and digits (EU27_2020, EU28, EA20); the
/// context-changing aggregate (EU_V); or `own` except a two-letter place (CN_X_HK, China except Hong Kong: the code keeps its
/// own label, the name tables never read it as CN). Not-allocated, capital or split codes (DE_NAL, DE_CAP, RS_ME) are other places.
fn versioned_of(code: &str, own: &str) -> bool {
    let Some(rest) = code.strip_prefix(own) else {
        return false;
    };
    if rest == "_V"
        || rest
            .strip_prefix("_X_")
            .is_some_and(|other| other.len() == 2 && other.bytes().all(|b| b.is_ascii_uppercase()))
    {
        return true;
    }
    let (count, year) = rest.split_once('_').unwrap_or((rest, ""));
    let digits = |s: &str| s.bytes().all(|b| b.is_ascii_digit());
    digits(count) && digits(year) && (year.is_empty() || !count.is_empty()) && !rest.ends_with('_')
}

fn norm_place(s: &str) -> String {
    let s = s.to_lowercase();
    let mut out = String::new();
    let mut rest = s.as_str();
    while let Some(open) = rest.find('(') {
        match rest[open..].find(')') {
            Some(close) => {
                out.push_str(&rest[..open]);
                rest = &rest[open + close + 1..];
            }
            None => break,
        }
    }
    out.push_str(rest);
    words(&out, false).join(" ")
}

fn list(v: &serde_json::Value) -> &[serde_json::Value] {
    v.get(1)
        .and_then(|l| l.as_array())
        .map(Vec::as_slice)
        .unwrap_or(&[])
}

fn field<'a>(x: &'a serde_json::Value, path: &[&str]) -> &'a str {
    path.iter().fold(x, |x, k| &x[*k]).as_str().unwrap_or("")
}

/// The country a place-valued member stands for: its own code before an "_X_" qualifier, as iso2 (CN_X_HK is CN).
fn member_iso(code: &str) -> &str {
    estat_iso(code.split_once("_X_").map_or(code, |(own, _)| own))
}

fn estat_iso(code: &str) -> &str {
    ESTAT_ISO
        .iter()
        .find(|(e, _)| *e == code)
        .map(|(_, i)| *i)
        .unwrap_or(code)
}

fn unquote(f: &str) -> &str {
    f.strip_prefix('"')
        .and_then(|f| f.strip_suffix('"'))
        .unwrap_or(f)
}

fn counts(tokens: &[String]) -> HashMap<String, u32> {
    let mut tf = HashMap::new();
    for t in tokens {
        *tf.entry(t.clone()).or_insert(0) += 1;
    }
    tf
}

impl Catalog {
    /// The directory's catalogue as the Python prototype read it, with no table notes: the replays compare against it.
    #[cfg(test)]
    pub fn load(dir: &Path) -> Result<Catalog> {
        Ok(Catalog::with_notes(&Raw::read(dir)?, &[]))
    }

    /// The catalogue of these files, with the registered table notes (table-notes-en.json).
    pub fn from_raw(raw: &Raw) -> Catalog {
        Catalog::with_notes(raw, table_notes())
    }

    /// `from_raw` with these table notes: each listed table's words join its S text. With none, or none for a listed table,
    /// every document, and so every ranking, is as without the file.
    fn with_notes(raw: &Raw, notes: &[TableNote]) -> Catalog {
        let notes: HashMap<&str, &str> = notes
            .iter()
            .map(|n| (n.id.as_str(), n.words.as_str()))
            .collect();
        let mut labels: BTreeMap<String, Vec<(String, String)>> = BTreeMap::new();
        for (dim, text) in &raw.cl {
            // first position, last label (a Python dict)
            let m = labels.entry(dim.clone()).or_default();
            let mut at: HashMap<&str, usize> = HashMap::new();
            for line in lines(text) {
                let p: Vec<&str> = line.split('\t').collect();
                if p.len() >= 2 {
                    match at.get(p[0]) {
                        Some(&k) => m[k].1 = p[1].to_string(),
                        None => {
                            at.insert(p[0], m.len());
                            m.push((p[0].to_string(), p[1].to_string()));
                        }
                    }
                }
            }
        }
        // used[table][dim] = codes (as a set: every use below takes the set)
        let mut used: HashMap<String, BTreeMap<String, HashSet<String>>> = HashMap::new();
        for line in lines(&raw.metabase) {
            let mut p = line.split('\t');
            if let (Some(t), Some(d), Some(c)) = (p.next(), p.next(), p.next()) {
                used.entry(t.into())
                    .or_default()
                    .entry(d.into())
                    .or_default()
                    .insert(c.into());
            }
        }

        let mut place_estat = HashMap::new();
        for (code, lab) in labels.get("geo").map(Vec::as_slice).unwrap_or(&[]) {
            let n = norm_place(lab);
            if code.chars().count() == 2 && !n.is_empty() {
                place_estat.insert(n, code.clone());
            }
        }
        let mut place_codes: HashMap<String, HashSet<String>> = HashMap::new();
        for (code, lab) in labels.get("geo").map(Vec::as_slice).unwrap_or(&[]) {
            let label = norm_place(lab);
            let w: Vec<&str> = label.split(' ').collect();
            for k in 1..=w.len() {
                let name = w[..k].join(" ");
                if place_estat
                    .get(&name)
                    .is_some_and(|own| versioned_of(code, own))
                {
                    place_codes.entry(name).or_default().insert(code.clone());
                }
            }
        }
        let wb: Vec<&serde_json::Value> = list(&raw.wb_countries)
            .iter()
            .filter(|x| field(x, &["region", "value"]).trim() != "Aggregates")
            .collect();
        let place_wb: HashSet<String> =
            wb.iter().map(|x| norm_place(field(x, &["name"]))).collect();
        let wb_iso: HashSet<String> = wb
            .iter()
            .map(|x| field(x, &["iso2Code"]).to_string())
            .filter(|c| !c.is_empty())
            .collect();
        let mut place_iso: HashMap<String, String> = place_estat
            .iter()
            .map(|(n, c)| (n.clone(), estat_iso(c).to_string()))
            .collect();
        for x in &wb {
            place_iso
                .entry(norm_place(field(x, &["name"])))
                .or_insert_with(|| field(x, &["iso2Code"]).to_string());
        }
        let max_place_words = place_estat
            .keys()
            .chain(place_wb.iter())
            .map(|p| p.split(' ').count())
            .max()
            .unwrap_or(1);
        // dim -> its place-valued members outside geo and time: the label starts with a place name (either catalog) and the
        // code is that place's own or a version of it (partner CN_X_HK "China except Hong Kong" is China; a unit NR "Number"
        // names no place). A table whose geo is the EU alone still has the countries it lists as partners or citizens.
        let mut place_members: HashMap<&str, HashSet<&str>> = HashMap::new();
        for (dim, m) in &labels {
            if SKIP_DIMS.contains(&dim.as_str()) {
                continue;
            }
            for (code, lab) in m {
                let label = norm_place(lab);
                let w: Vec<&str> = label.split(' ').collect();
                for k in 1..=w.len().min(max_place_words) {
                    let name = w[..k].join(" ");
                    if place_estat
                        .get(&name)
                        .or_else(|| place_iso.get(&name))
                        .is_some_and(|own| versioned_of(code, own))
                    {
                        place_members
                            .entry(dim.as_str())
                            .or_default()
                            .insert(code.as_str());
                        place_codes.entry(name).or_default().insert(code.clone());
                    }
                }
            }
        }

        // the countries of the World Bank list
        let countries: HashSet<String> = wb
            .iter()
            .map(|x| field(x, &["iso2Code"]).to_string())
            .collect();
        let mut wb_places: Vec<(String, String)> = wb
            .iter()
            .map(|x| {
                (
                    field(x, &["iso2Code"]).to_string(),
                    field(x, &["id"]).to_string(),
                )
            })
            .collect();
        let wb_economies: HashSet<String> = wb_places.iter().map(|(_, id)| id.clone()).collect();
        // an aggregate a question may name as a place of its own (PEER_AGGREGATES_ZH, and a regional aggregate of
        // region-aggregates-zh.json that listed_aggregates reads: h18, n31, n38), by its iso3 on both sides, so a table the
        // question's places pick holds it and the fetch asks for it; an open ranking keeps its economies all the same
        // (next_params: the tool drops aggregates)
        for x in list(&raw.wb_countries) {
            let id = field(x, &["id"]);
            if field(x, &["region", "value"]).trim() == "Aggregates"
                && (PEER_AGGREGATES_ZH.iter().any(|(_, c)| *c == id)
                    || region_aggregates().iter().any(|(_, c)| c == id))
                && !wb_places.iter().any(|(_, i)| i == id)
            {
                wb_places.push((id.to_string(), id.to_string()));
            }
        }
        // Europe is the NUTS 2024 table's countries, the ones Eurostat reports as a rule; the World Bank's "Europe &
        // Central Asia" also holds Belarus, Russia and Central Asia, whose names a Eurostat table may list in its geo with
        // no row of recent years (n39: demo_gind lists BY and RU and returned Poland only), so a question naming them is
        // beyond Europe and a World Bank table answers it
        let nuts = raw.nuts.strip_prefix('\u{feff}').unwrap_or(&raw.nuts);
        let regional: HashSet<String> = nuts
            .lines()
            .skip(1)
            .map(|line| {
                estat_iso(line.trim_end_matches('\r').split(',').next().unwrap_or("")).to_string()
            })
            .collect();
        // the United Kingdom left the NUTS table in 2020 and Eurostat tables still hold its rows up to then (NUTS 2016)
        let mut europe = regional.clone();
        europe.insert("GB".to_string());

        let mut zh: Vec<(String, String)> = Vec::new();
        let mut put = |name: &str, code: &str| match zh.iter_mut().find(|(n, _)| n == name) {
            Some(e) => e.1 = code.to_string(),
            None => zh.push((name.to_string(), code.to_string())),
        };
        for x in list(&raw.wb_countries_zh) {
            if countries.contains(field(x, &["iso2Code"])) {
                put(field(x, &["name"]), field(x, &["iso2Code"]));
            }
        }
        let registered = place_names_zh();
        for a in &registered.aliases {
            if countries.contains(&a.iso2) {
                put(&a.name, &a.iso2);
            }
        }
        let mut groups: Vec<GroupZh> = Vec::new();
        for g in &registered.groups {
            let mut g = g.clone();
            for p in &mut g.periods {
                p.members.retain(|c| countries.contains(c));
            }
            for n in &g.names {
                put(n, &format!("{GROUP}{}", g.id));
            }
            groups.push(g);
        }
        for w in REGION_WORDS_ZH {
            put(w, REGION);
        }
        for w in NOT_PLACE_ZH {
            put(w, NOT_PLACE);
        }
        let mut zh_names: Vec<(Vec<char>, String)> = zh
            .into_iter()
            .map(|(n, c)| (n.chars().collect(), c))
            .collect();
        zh_names.sort_by_key(|(n, _)| std::cmp::Reverse(n.len()));

        // documents: Eurostat tables from the TOC (first entry wins), then World Bank source 2
        let mut docs = Vec::new();
        let mut seen = HashSet::new();
        let mut end_year = HashMap::new();
        let mut stack: Vec<String> = Vec::new();
        for line in lines(&raw.toc).skip(1) {
            let r: Vec<&str> = line.split('\t').map(unquote).collect();
            if r.len() < 3 {
                continue;
            }
            let depth = (r[0].len() - r[0].trim_start_matches(' ').len()) / 4;
            let title = r[0].trim();
            stack.truncate(depth);
            if r[2] == "folder" {
                stack.push(title.to_string());
                continue;
            }
            if !seen.insert(r[1].to_string()) {
                continue;
            }
            let mut t = toks(title);
            t.extend(toks(title));
            if let Some(words) = notes.get(r[1]) {
                t.extend(toks(words));
            }
            t.extend(toks(
                &stack.iter().skip(1).cloned().collect::<Vec<_>>().join(" "),
            ));
            if let Some(end) = r
                .get(6)
                .and_then(|e| e.get(..4))
                .and_then(|y| y.parse::<i32>().ok())
            {
                end_year.insert(r[1].to_string(), end);
            }
            let geo = used
                .get(r[1])
                .and_then(|d| d.get("geo"))
                .cloned()
                .unwrap_or_default();
            let places: HashSet<String> = used
                .get(r[1])
                .into_iter()
                .flatten()
                .flat_map(|(dim, codes)| {
                    let members = place_members.get(dim.as_str());
                    codes
                        .iter()
                        .filter(move |c| members.is_some_and(|m| m.contains(c.as_str())))
                })
                .cloned()
                .collect();
            let reach = places.iter().map(|c| member_iso(c).to_string()).collect();
            docs.push(Doc {
                id: r[1].to_string(),
                source: Source::Estat,
                title: title.to_string(),
                tf: counts(&t),
                len: t.len(),
                geo,
                places,
                reach,
            });
        }
        for x in list(&raw.wb_indicators) {
            if field(x, &["source", "id"]) != "2" {
                continue;
            }
            let name = field(x, &["name"]);
            let topics: Vec<&str> = x["topics"]
                .as_array()
                .map(|a| {
                    a.iter()
                        .map(|t| t["value"].as_str().unwrap_or(""))
                        .filter(|v| !v.is_empty())
                        .collect()
                })
                .unwrap_or_default();
            let mut t = toks(name);
            t.extend(toks(name));
            t.extend(toks(&format!("{name} {}", topics.join(" "))));
            t.extend(toks(field(x, &["source", "value"])));
            docs.push(Doc {
                id: format!("{}@2", field(x, &["id"])),
                source: Source::Wb,
                title: name.to_string(),
                tf: counts(&t),
                len: t.len(),
                geo: HashSet::new(),
                places: HashSet::new(),
                reach: HashSet::new(),
            });
        }
        let mut df: HashMap<String, usize> = HashMap::new();
        for d in &docs {
            for w in d.tf.keys() {
                *df.entry(w.clone()).or_insert(0) += 1;
            }
        }
        let avgdl = docs.iter().map(|d| d.len).sum::<usize>() as f64 / docs.len().max(1) as f64;
        let coverage = docs
            .iter()
            .map(|d| match d.source {
                Source::Wb => Coverage::World,
                Source::Estat if d.geo.is_empty() => Coverage::Unknown,
                Source::Estat => {
                    let n = d
                        .geo
                        .iter()
                        .filter(|c| c.chars().count() == 2)
                        .map(|c| estat_iso(c))
                        .filter(|c| countries.contains(*c) && !europe.contains(*c))
                        .count();
                    if n >= WORLD_MIN {
                        Coverage::World
                    } else {
                        Coverage::Europe
                    }
                }
            })
            .collect();

        // member labels (every dim but geo and time)
        let idx_of: HashMap<&str, usize> = docs
            .iter()
            .enumerate()
            .map(|(i, d)| (d.id.as_str(), i))
            .collect();
        let mut members = Vec::new();
        let mut key_of: HashMap<(String, String), usize> = HashMap::new();
        for (dim, m) in &labels {
            if SKIP_DIMS.contains(&dim.as_str()) {
                continue;
            }
            for (code, lab) in m {
                let t: HashSet<String> = toks(lab).into_iter().collect();
                if !t.is_empty() {
                    key_of.insert((dim.clone(), code.clone()), members.len());
                    members.push((dim.clone(), t, 0.0, Vec::new()));
                }
            }
        }
        // A World Bank indicator is the one member of its table's series: its name is that member's label.
        for (i, d) in docs.iter().enumerate() {
            if d.source == Source::Wb {
                let t: HashSet<String> = toks(&d.title).into_iter().collect();
                if !t.is_empty() {
                    members.push((WB_SERIES.to_string(), t, 0.0, vec![i]));
                }
            }
        }
        let mut ldf: HashMap<String, usize> = HashMap::new();
        for (_, t, _, _) in &members {
            for w in t {
                *ldf.entry(w.clone()).or_insert(0) += 1;
            }
        }
        let m_count = members.len() as f64;
        let lidf: HashMap<String, f64> = ldf
            .iter()
            .map(|(w, &n)| {
                (
                    w.clone(),
                    (1.0 + (m_count - n as f64 + 0.5) / (n as f64 + 0.5)).ln(),
                )
            })
            .collect();
        let mut inv: HashMap<String, Vec<usize>> = HashMap::new();
        for (k, (_, t, total, _)) in members.iter_mut().enumerate() {
            *total = t.iter().map(|w| lidf[w]).sum();
            for w in t.iter() {
                inv.entry(w.clone()).or_default().push(k);
            }
        }
        for (table, dims) in &used {
            let Some(&i) = idx_of.get(table.as_str()) else {
                continue;
            };
            for (dim, codes) in dims {
                if SKIP_DIMS.contains(&dim.as_str()) {
                    continue;
                }
                for c in codes {
                    if let Some(&k) = key_of.get(&(dim.clone(), c.clone())) {
                        members[k].3.push(i);
                    }
                }
            }
        }
        let place_members = place_members
            .into_iter()
            .map(|(dim, codes)| {
                (
                    dim.to_string(),
                    codes.into_iter().map(str::to_string).collect(),
                )
            })
            .collect();
        Catalog {
            docs,
            df,
            avgdl,
            coverage,
            members,
            lidf,
            inv,
            place_estat,
            place_codes,
            place_wb,
            wb_iso,
            place_iso,
            max_place_words,
            europe,
            regional,
            zh_names,
            groups,
            metabase: raw.metabase.clone(),
            labels,
            usual_end: usual_end(&end_year),
            end_year,
            wb_places,
            wb_economies,
            place_members,
        }
    }

    /// Which of these World Bank codes (iso3) name an economy of the World Bank's country list, in the order asked: an
    /// aggregate is none, also the ones a table's places hold so that a question may name them (`table`, PEER_AGGREGATES_ZH
    /// and region-aggregates-zh.json).
    pub fn economies(&self, codes: &[String]) -> Vec<String> {
        codes
            .iter()
            .filter(|c| self.wb_economies.contains(c.as_str()))
            .cloned()
            .collect()
    }

    /// The catalogue title of a table.
    pub fn title(&self, id: &str) -> Option<String> {
        self.docs
            .iter()
            .find(|d| d.id == id)
            .map(|d| d.title.clone())
    }

    /// The table with this catalogue id, as the fetch parameters are filled from it; None when the catalogue has no such table.
    pub fn table(&self, id: &str) -> Option<TableMeta> {
        if id.ends_with("@2") {
            return self
                .docs
                .iter()
                .any(|d| d.source == Source::Wb && d.id == id)
                .then(|| TableMeta {
                    id: id.to_string(),
                    worldbank: true,
                    dims: Vec::new(),
                    end_year: None,
                    places: self.wb_places.clone(),
                    place_members: Vec::new(),
                    freqs: Vec::new(),
                    unit: wb_unit(id),
                });
        }
        let mut dims: Vec<(String, Vec<String>)> = Vec::new();
        let mut freqs: Vec<(String, String, String)> = Vec::new();
        for line in lines(&self.metabase) {
            let mut p = line.split('\t');
            let (Some(t), Some(d), Some(c)) = (p.next(), p.next(), p.next()) else {
                continue;
            };
            if t != id {
                continue;
            }
            if d == "time" {
                // One form per freq, so the codes of a freq order as text.
                if let Some(f) = time_freq(c) {
                    match freqs.iter_mut().find(|(g, _, _)| g == f) {
                        Some((_, first, last)) => {
                            if c < first.as_str() {
                                *first = c.to_string();
                            }
                            if c > last.as_str() {
                                *last = c.to_string();
                            }
                        }
                        None => freqs.push((f.to_string(), c.to_string(), c.to_string())),
                    }
                }
                continue;
            }
            match dims.iter_mut().find(|(dim, _)| dim == d) {
                Some((_, codes)) => {
                    if !codes.iter().any(|x| x == c) {
                        codes.push(c.to_string());
                    }
                }
                None => dims.push((d.to_string(), vec![c.to_string()])),
            }
        }
        if dims.is_empty() {
            return None;
        }
        let place_members = dims
            .iter()
            .filter(|(dim, _)| !SKIP_DIMS.contains(&dim.as_str()))
            .filter_map(|(dim, codes)| {
                let members = self.place_members.get(dim)?;
                let countries: Vec<(String, String)> = codes
                    .iter()
                    .filter(|c| members.contains(c.as_str()))
                    .map(|c| (c.clone(), member_iso(c).to_string()))
                    .filter(|(_, iso)| {
                        iso.len() == 2 && iso.bytes().all(|b| b.is_ascii_uppercase())
                    })
                    .collect();
                (!countries.is_empty()).then(|| (dim.clone(), countries))
            })
            .collect();
        let label = |dim: &str, code: &str| {
            self.labels
                .get(dim)
                .and_then(|m| m.iter().find(|(c, _)| c == code))
                .map(|(_, l)| l.clone())
                .unwrap_or_default()
        };
        Some(TableMeta {
            id: id.to_string(),
            worldbank: false,
            dims: dims
                .into_iter()
                .map(|(dim, codes)| {
                    let labelled = codes
                        .into_iter()
                        .map(|c| {
                            let l = label(&dim, &c);
                            (c, l)
                        })
                        .collect();
                    (dim, labelled)
                })
                .collect(),
            end_year: self.end_year.get(id).copied(),
            places: Vec::new(),
            place_members,
            freqs: {
                freqs.sort_by_key(|(f, _, _)| FREQS.iter().position(|g| g == f));
                freqs
            },
            unit: None,
        })
    }

    /// The places the Chinese question names, in question order: countries by iso2, region words as Region. A region word
    /// that names an aggregate with rows of its own (PEER_AGGREGATES_ZH) beside a country outside Europe is that aggregate,
    /// one place among the others by its code ("欧盟、美国、中国": the EU is compared, not the set its members are drawn from).
    pub fn places(&self, question_zh: &str) -> Vec<Place> {
        let named = self.places_zh(question_zh);
        let beside_far = named
            .iter()
            .any(|(_, c)| c != REGION && !self.europe.contains(c));
        let mut places: Vec<Place> = Vec::new();
        for (word, c) in named {
            let place = if c != REGION {
                Place::Country(c)
            } else if let Some((_, code)) = PEER_AGGREGATES_ZH
                .iter()
                .find(|(w, _)| beside_far && *w == word)
            {
                Place::Country(code.to_string())
            } else {
                Place::Region
            };
            // the aggregate once, however many of its words the question uses
            if !(matches!(&place, Place::Country(p) if p.len() == 3) && places.contains(&place)) {
                places.push(place);
            }
        }
        // a World Bank regional aggregate the question lists as a place of its own (n31: 撒哈拉以南非洲、南亚、拉丁美洲;
        // n38: 中东和北非、撒哈拉以南非洲、全世界), after the places the name table finds
        for code in listed_aggregates(question_zh) {
            let place = Place::Country(code);
            if !places.contains(&place) {
                places.push(place);
            }
        }
        places
    }

    /// The members of a registered group in this year (the period holding it; None for a year it did not exist), or its
    /// latest list when no year is given.
    fn group_period(&self, id: &str, year: Option<i32>) -> Option<&GroupPeriod> {
        let g = self.groups.iter().find(|g| g.id == id)?;
        match year {
            None => g.periods.last(),
            Some(y) => g
                .periods
                .iter()
                .find(|p| p.from <= y && p.to.is_none_or(|t| y <= t)),
        }
    }

    /// What a page drawn for the first group the Chinese question names counts, from the page's first and last years
    /// (`t0`, None for a page of one year, and `t1`), its place codes (`places`) and those with a row at t1 (`at_t1`): the
    /// members in `t1` (the page's last year, the year its line prints, whatever year the question names); the places the question names on
    /// their own, which stay; the page's other places, which are no member that year (left out); the members fetched with no
    /// row at t1, and those never fetched (unfetched: the page is refused); and the page line when the page must say its basis: the member list differs inside the page's t0..t1, the group has members that are no country, or a member has no data (named). The line counts the places
    /// drawn (its `_drawn` form) where they are not the members: a member missing, or a named place beside them. A question
    /// naming no group but the EU by a region word is the EU's members' (union_basis). None when the question names neither
    /// or the group has no members in that year.
    pub fn group_basis(
        &self,
        question_zh: &str,
        (t0, t1): (Option<i32>, i32),
        (places, at_t1): (&[String], &[String]),
    ) -> Option<GroupBasis> {
        let scanned = self.scan_zh(question_zh);
        let Some(id) = scanned
            .iter()
            .find_map(|(_, c)| c.strip_prefix(GROUP).map(str::to_string))
        else {
            return self.union_basis(&scanned, t1, (places, at_t1));
        };
        let g = self.groups.iter().find(|g| g.id == id)?;
        // a question naming a year: the list of the page's own year, the line printing that year from the data; one naming
        // none: the group's current list, at the year it holds from (or the page's, if later), drawn whole, a member with no
        // row at the page's year named as having no data (owner 11-16 08:4x item 1)
        let year = t1;
        let (member_year, p) = match question_span(question_zh) {
            Some(_) => (year, self.group_period(&id, Some(year))?),
            None => {
                let p = self.group_period(&id, None).filter(|p| p.to.is_none())?;
                (year.max(p.from), p)
            }
        };
        let words = &place_names_zh().basis;
        let page_code = |c: &str| self.page_code(c, places);
        let members: Vec<String> = p.members.iter().map(|m| page_code(m)).collect();
        let named = self.named_on_page(&scanned, places);
        let dropped: Vec<String> = places
            .iter()
            .filter(|c| !members.contains(c) && !named.contains(c))
            .cloned()
            .collect();
        // a member is fetched when the question's places hold it (the flow fetches places_zh's list) or the page has a row
        // of it; one that is neither was never asked for, and its lack is no fact of the data
        let asked: Vec<String> = self
            .places_zh(question_zh)
            .into_iter()
            .map(|(_, c)| page_code(&c))
            .collect();
        let unfetched: Vec<String> = members
            .iter()
            .filter(|m| !places.contains(m) && !asked.contains(m))
            .cloned()
            .collect();
        let missing: Vec<String> = members
            .iter()
            .filter(|m| !at_t1.contains(m) && !unfetched.contains(m))
            .cloned()
            .collect();
        let beside = named
            .iter()
            .any(|c| !members.contains(c) && places.contains(c));
        let drawn = !missing.is_empty() || beside;
        let tail = if missing.is_empty() {
            ""
        } else {
            words.missing.as_str()
        };
        let pick = |all: &str, part: &str| {
            if drawn {
                format!("{part}{tail}")
            } else {
                all.to_string()
            }
        };
        let mut lines = Vec::new();
        let mut lines_drawn = Vec::new();
        // the page's own years, whether or not the question names any: a question asking 2015 to 2025 spans them too
        let changes = t0.is_some_and(|t0| {
            t0 < t1
                && g.periods.iter().any(|q| {
                    q.from <= t1 && q.to.is_none_or(|to| t0 <= to) && {
                        let (mut a, mut b) = (q.members.clone(), p.members.clone());
                        a.sort();
                        b.sort();
                        a != b
                    }
                })
        });
        if !p.non_country_members.is_empty() && !changes {
            let others: Vec<&str> = p
                .non_country_members
                .iter()
                .map(|m| m.name.as_str())
                .collect();
            let line = pick(&words.countries_only, &words.countries_only_drawn);
            lines.push(line.replace("{others}", &others.join(&words.others_join)));
            let part = format!("{}{tail}", words.countries_only_drawn);
            lines_drawn.push(part.replace("{others}", &others.join(&words.others_join)));
        } else {
            // every group page says the year of its member list (owner 11-16 08:4x item 1)
            lines.push(pick(&words.members_of_year, &words.members_of_year_drawn));
            lines_drawn.push(format!("{}{tail}", words.members_of_year_drawn));
        }
        Some(GroupBasis {
            group: id.clone(),
            year,
            member_year,
            members,
            named,
            dropped,
            missing,
            unfetched,
            line: lines.pop(),
            line_drawn: lines_drawn.pop(),
            join: words.line_join.clone(),
            missing_join: words.missing_join.clone(),
            whole_years_only: false,
        })
    }

    /// An iso2 country as a page with these place codes writes it: the form its rows hold, else iso3 on an iso3 page, else
    /// iso2.
    fn page_code(&self, c: &str, places: &[String]) -> String {
        let iso3 = || {
            self.wb_places
                .iter()
                .find(|(i, _)| i == c)
                .map(|(_, id)| id.clone())
        };
        let estat = ESTAT_ISO
            .iter()
            .find(|(_, i)| *i == c)
            .map(|(e, _)| e.to_string());
        [Some(c.to_string()), iso3(), estat]
            .into_iter()
            .flatten()
            .find(|k| places.contains(k))
            .unwrap_or_else(|| match iso3() {
                Some(i) if !places.is_empty() && places.iter().all(|p| p.len() == 3) => i,
                _ => c.to_string(),
            })
    }

    /// The places a scanned question names on their own (no region, group or not-place word), as the page writes them,
    /// each once in the question's order.
    fn named_on_page(&self, scanned: &[(String, String)], places: &[String]) -> Vec<String> {
        let mut named: Vec<String> = Vec::new();
        for (_, c) in scanned {
            if c != REGION
                && c != NOT_PLACE
                && !c.starts_with(GROUP)
                && !named.contains(&self.page_code(c, places))
            {
                named.push(self.page_code(c, places));
            }
        }
        named
    }

    /// What a page drawn for the EU's members counts, for a scanned question that names the union by a region word
    /// (UNION_WORDS_ZH; the fetch takes next_params::EU27, today's members, for every year) and no registered group: the
    /// members the page's rows hold in its years (`places`; a member with no row in any of them is left as before, for the
    /// page says nothing of it), the places the question names on their own, none left out, and the members with no row at
    /// t1 (`at_t1`), which the page's line names (union_missing: no year's member list is claimed). None, and the page is as
    /// before, when no member lacks a row at t1, when no place is a member, or when a place is neither a member nor named
    /// (an aggregate, an origin country): the page is then no page of the members.
    fn union_basis(
        &self,
        scanned: &[(String, String)],
        t1: i32,
        (places, at_t1): (&[String], &[String]),
    ) -> Option<GroupBasis> {
        if !scanned
            .iter()
            .any(|(n, c)| c == REGION && UNION_WORDS_ZH.contains(&n.as_str()))
        {
            return None;
        }
        let iso2 = |e: &str| {
            crate::next_params::ESTAT_ISO
                .iter()
                .find(|(x, _)| *x == e)
                .map_or(e.to_string(), |(_, i)| i.to_string())
        };
        let members: Vec<String> = crate::next_params::EU27
            .iter()
            .map(|e| self.page_code(&iso2(e), places))
            .filter(|m| places.contains(m))
            .collect();
        let named = self.named_on_page(scanned, places);
        if members.is_empty()
            || places
                .iter()
                .any(|p| !members.contains(p) && !named.contains(p))
        {
            return None;
        }
        let missing: Vec<String> = members
            .iter()
            .filter(|m| !at_t1.contains(m))
            .cloned()
            .collect();
        if missing.is_empty() {
            return None;
        }
        let words = &place_names_zh().basis;
        Some(GroupBasis {
            group: UNION.to_string(),
            year: t1,
            member_year: t1,
            members,
            named,
            dropped: Vec::new(),
            missing,
            unfetched: Vec::new(),
            line: Some(words.union_missing.clone()),
            line_drawn: None,
            join: words.line_join.clone(),
            missing_join: words.missing_join.clone(),
            whole_years_only: true,
        })
    }

    /// Place names in the Chinese question, longest name first at each position; a NOT_PLACE word is skipped whole. A
    /// group word gives one entry per member, under the group word, of every member list over the years the question
    /// writes (question_span: a year it runs on from to the latest list; the latest list when it writes none), each once in
    /// list order, so every member of whichever year in that span the page ends at is fetched.
    fn places_zh(&self, text: &str) -> Vec<(String, String)> {
        let span = question_span(text);
        let mut found = Vec::new();
        for (name, code) in self.scan_zh(text) {
            if let Some(id) = code.strip_prefix(GROUP) {
                for c in self.group_members_over(id, span) {
                    found.push((name.clone(), c));
                }
            } else {
                found.push((name, code));
            }
        }
        found
    }

    /// The members of a registered group over a span of years (`from`, and `to` None for to the latest list), every list
    /// that overlaps it in year order, each member once; the latest list when no span is given; none when the group has no
    /// list in the span.
    fn group_members_over(&self, id: &str, span: Option<(i32, Option<i32>)>) -> Vec<String> {
        let Some(g) = self.groups.iter().find(|g| g.id == id) else {
            return Vec::new();
        };
        let periods: Vec<&GroupPeriod> = match span {
            None => g.periods.last().into_iter().collect(),
            Some((from, to)) => g
                .periods
                .iter()
                .filter(|p| p.to.is_none_or(|t| from <= t) && to.is_none_or(|to| p.from <= to))
                .collect(),
        };
        let mut members: Vec<String> = Vec::new();
        for m in periods.iter().flat_map(|p| &p.members) {
            if !members.contains(m) {
                members.push(m.clone());
            }
        }
        members
    }

    /// The Chinese name list's words in the text, longest first at each position, each with its code (an iso2, REGION or
    /// GROUP and the group id); a NOT_PLACE word is skipped whole. A name with an ASCII letter or digit at an end (G7) is
    /// read only when the text there goes on with no other one (not in G77).
    fn scan_zh(&self, text: &str) -> Vec<(String, String)> {
        let chars: Vec<char> = text.chars().collect();
        let alnum = |c: Option<&char>| c.is_some_and(|c| c.is_ascii_alphanumeric());
        let bounded = |i: usize, n: &[char]| {
            !(alnum(n.first()) && i > 0 && alnum(chars.get(i - 1)))
                && !(alnum(n.last()) && alnum(chars.get(i + n.len())))
        };
        let mut found = Vec::new();
        let mut i = 0;
        let among = |i: usize| {
            chars[i] == '中'
                && i > 0
                && AMONG_BEFORE_ZH.contains(chars[i - 1])
                && GUO_WORDS_ZH
                    .iter()
                    .any(|w| chars[i + 1..].starts_with(&w.chars().collect::<Vec<_>>()))
        };
        while i < chars.len() {
            if among(i) {
                i += 1;
                continue;
            }
            match self
                .zh_names
                .iter()
                .find(|(n, _)| chars[i..].starts_with(n) && bounded(i, n))
            {
                Some((n, code)) => {
                    if code != NOT_PLACE {
                        found.push((i, n.len(), n.iter().collect::<String>(), code.clone()));
                    }
                    i += n.len();
                }
                None => i += 1,
            }
        }
        let listed = listed_groups(&chars, &found);
        found
            .into_iter()
            .enumerate()
            .filter(|(k, _)| !listed.contains(k))
            .map(|(_, (_, _, n, c))| (n, c))
            .collect()
    }

    /// Europe only when the question names places and every one is European (or the EU, Europe, the euro area).
    pub fn scope(&self, question_zh: &str) -> (Scope, Vec<String>) {
        let found = self.places_zh(question_zh);
        let europe = !found.is_empty()
            && found
                .iter()
                .all(|(_, c)| c == REGION || self.europe.contains(c));
        let mut names: Vec<String> = Vec::new();
        for (n, _) in found {
            // a group word stands for each of its members; it is named once
            let group = self
                .zh_names
                .iter()
                .any(|(w, c)| c.starts_with(GROUP) && w.iter().copied().eq(n.chars()));
            if !(group && names.last() == Some(&n)) {
                names.push(n);
            }
        }
        (if europe { Scope::Europe } else { Scope::Beyond }, names)
    }

    /// A level below the country asked for in a named country that has no regions in either catalog. Judged from the
    /// Chinese question alone, so it is known before any search.
    pub fn uncovered(&self, question_zh: &str) -> Option<Uncovered> {
        let not: Vec<(usize, usize)> = NOT_BELOW_COUNTRY_ZH
            .iter()
            .flat_map(|n| {
                question_zh
                    .match_indices(*n)
                    .map(|(at, m)| (at, at + m.len()))
            })
            .collect();
        let level = BELOW_COUNTRY_ZH.iter().find(|w| {
            question_zh
                .match_indices(*w)
                .any(|(at, m)| !not.iter().any(|&(a, b)| at < b && a < at + m.len()))
        })?;
        let (place, _) = self
            .places_zh(question_zh)
            .into_iter()
            .find(|(_, c)| c != REGION && !self.regional.contains(c))?;
        Some(Uncovered {
            place_zh: place,
            level_zh: level.to_string(),
        })
    }

    /// The first place count the question writes (海合会六国, 比荷卢三国, 两岸三地) that is more than the places the program
    /// reads from it: its countries (a group as its members) and listed aggregates. A count inside a name read (二十国集团)
    /// is no count; nor is one after 第, 前, 各 and the like (第三国, 前十国), or next to 年.
    pub fn unread(&self, question_zh: &str) -> Option<Unread> {
        let chars: Vec<char> = question_zh.chars().collect();
        let mut masked = vec![false; chars.len()];
        // the characters of a read name that has members of its own (a group, the union, the euro area): a count right
        // after one (欧盟27国, 欧元区二十国) counts that name's members, which the page reads from the name
        let mut owns = vec![false; chars.len()];
        for (name, code) in self.scan_zh(question_zh) {
            let n: Vec<char> = name.chars().collect();
            let has_members = code.starts_with(GROUP)
                || (code == REGION && MEMBERED_REGION_WORDS_ZH.contains(&name.as_str()));
            let mut k = 0;
            while k + n.len() <= chars.len() {
                if chars[k..k + n.len()] == n[..] {
                    masked[k..k + n.len()].iter_mut().for_each(|m| *m = true);
                    owns[k..k + n.len()]
                        .iter_mut()
                        .for_each(|m| *m = has_members);
                    k += n.len();
                } else {
                    k += 1;
                }
            }
        }
        // places() holds the listed aggregates already (review 11-14: they were counted twice, so 三个地区 with two read passed)
        let read = self
            .places(question_zh)
            .iter()
            .filter(|p| matches!(p, Place::Country(_)))
            .count();
        place_counts_zh(&chars, &masked, &owns)
            .into_iter()
            .find(|(_, n)| *n > read)
            .map(|(word_zh, asked)| Unread {
                word_zh,
                asked,
                read,
            })
    }

    /// English place names in the search texts that the Chinese question does not name, each once, in text order.
    /// A name is inside when its iso2 is a country the question names, or when the question names a region word (欧盟,
    /// 欧洲 ...) and the country is in Europe. English region words (europe, eu) are not place names in either catalog,
    /// so they are never returned.
    pub fn places_outside(&self, question_zh: &str, texts: &[String]) -> Vec<String> {
        let named = self.places_zh(question_zh);
        let region = named.iter().any(|(_, c)| c == REGION);
        let inside = |iso: &String| {
            named.iter().any(|(_, c)| c == iso) || (region && self.europe.contains(iso))
        };
        let mut out: Vec<String> = Vec::new();
        for t in texts {
            for p in self.split_places(t).0 {
                if !self.place_iso.get(&p).is_some_and(inside) && !out.contains(&p) {
                    out.push(p);
                }
            }
        }
        out
    }

    /// English place names in a search text (longest match), and the text without them.
    fn split_places(&self, text: &str) -> (Vec<String>, String) {
        let w = words(text, true);
        let (mut found, mut keep, mut i) = (Vec::new(), Vec::new(), 0);
        'outer: while i < w.len() {
            for n in (1..=self.max_place_words).rev() {
                if i + n <= w.len() {
                    let g = w[i..i + n].join(" ");
                    if self.place_estat.contains_key(&g) || self.place_wb.contains(&g) {
                        found.push(g);
                        i += n;
                        continue 'outer;
                    }
                }
            }
            keep.push(w[i].clone());
            i += 1;
        }
        (found, keep.join(" "))
    }

    /// A named place must be in the table's geo or a place-valued dimension. Beyond Europe drops a table that covers only
    /// Europe, unless a place-valued dimension holds a country beyond Europe the question names (the EU's trade with China:
    /// geo is the EU, China a partner). `far` is that list, by iso2.
    fn passes(&self, i: usize, places: &[String], scope: Scope, far: &[String]) -> bool {
        let d = &self.docs[i];
        let place_ok = places.iter().all(|p| match d.source {
            Source::Estat => self.place_codes.get(p).is_some_and(|codes| {
                codes
                    .iter()
                    .any(|c| d.geo.contains(c) || d.places.contains(c))
            }),
            Source::Wb => {
                self.place_wb.contains(p)
                    || self
                        .place_iso
                        .get(p)
                        .is_some_and(|c| self.wb_iso.contains(c))
            }
        });
        let europe_only =
            self.coverage[i] == Coverage::Europe && !far.iter().any(|c| d.reach.contains(c));
        place_ok && !(scope == Scope::Beyond && europe_only)
    }

    fn s_scores(&self, qt: &[String], ok: &[bool], s: &mut HashMap<usize, f64>) {
        let n = self.docs.len() as f64;
        for (i, d) in self.docs.iter().enumerate() {
            if !ok[i] {
                continue;
            }
            let mut sc = 0.0;
            for w in qt {
                if let Some(&tf) = d.tf.get(w) {
                    let df = self.df[w] as f64;
                    let idf = (1.0 + (n - df + 0.5) / (df + 0.5)).ln();
                    let tf = tf as f64;
                    sc += idf * tf * (K1 + 1.0)
                        / (tf + K1 * (1.0 - B + B * d.len as f64 / self.avgdl));
                }
            }
            *s.entry(i).or_insert(0.0) += sc;
        }
    }

    fn v_scores(&self, qt: &[String], ok: &[bool], scope: Scope, v: &mut HashMap<usize, f64>) {
        let q: HashSet<&String> = qt.iter().collect();
        let mut cand: Vec<usize> = q
            .iter()
            .flat_map(|w| self.inv.get(*w).into_iter().flatten().copied())
            .collect();
        cand.sort_unstable();
        cand.dedup();
        let mut best: HashMap<(usize, &str), f64> = HashMap::new();
        for k in cand {
            let (dim, t, total, tabs) = &self.members[k];
            // A question about Europe alone ranks World Bank tables by their title score only.
            if scope == Scope::Europe && dim == WB_SERIES {
                continue;
            }
            let matched: f64 = t
                .iter()
                .filter(|w| q.contains(w))
                .map(|w| self.lidf[w])
                .sum();
            let ms = matched * matched / total;
            if ms <= 0.0 {
                continue;
            }
            for &i in tabs {
                let b = best.entry((i, dim.as_str())).or_insert(0.0);
                if ok[i] && ms > *b {
                    *b = ms;
                }
            }
        }
        for ((i, _), b) in best {
            if b > 0.0 {
                *v.entry(i).or_insert(0.0) += b;
            }
        }
    }

    /// Every table that passes the filters, best first, for these search texts under a given scope.
    #[cfg(test)]
    /// Several texts add up: S and V are each summed over the texts before they are combined.
    pub fn rank_in(&self, texts: &[String], scope: Scope) -> Vec<Candidate> {
        self.rank_reaching(texts, scope, &[])
    }

    /// `rank_in` for a question that names the countries `far` beyond Europe (iso2).
    fn rank_reaching(&self, texts: &[String], scope: Scope, far: &[String]) -> Vec<Candidate> {
        let (mut s, mut v) = (HashMap::new(), HashMap::new());
        for text in texts {
            let (places, rest) = self.split_places(text);
            let ok: Vec<bool> = (0..self.docs.len())
                .map(|i| self.passes(i, &places, scope, far))
                .collect();
            let qt = quantity_toks(&rest);
            self.s_scores(&qt, &ok, &mut s);
            self.v_scores(&qt, &ok, scope, &mut v);
        }
        let max_s = s.values().copied().fold(0.0, f64::max);
        let max_v = s
            .keys()
            .map(|i| v.get(i).copied().unwrap_or(0.0))
            .fold(0.0, f64::max);
        let mut out: Vec<Candidate> = s
            .iter()
            .map(|(&i, &si)| {
                let vi = v.get(&i).copied().unwrap_or(0.0);
                let fin = (if max_s > 0.0 { si / max_s } else { 0.0 })
                    + LAMBDA * (if max_v > 0.0 { vi / max_v } else { 0.0 });
                let d = &self.docs[i];
                Candidate {
                    id: d.id.clone(),
                    title: d.title.clone(),
                    score: fin,
                    s: si,
                    v: vi,
                    coverage: self.coverage[i],
                    twin_of: None,
                }
            })
            .collect();
        out.sort_by(|a, b| {
            b.score
                .total_cmp(&a.score)
                .then(b.s.total_cmp(&a.s))
                .then_with(|| a.id.cmp(&b.id))
        });
        out
    }

    /// `ranked` with each stale table (a Eurostat table whose data ends more than STALE_YEARS before `usual_end`) less
    /// STALE_PENALTY, sorted again as rank_reaching sorts; a table with no end year (World Bank) is never stale.
    fn fresh_first(&self, mut ranked: Vec<Candidate>) -> Vec<Candidate> {
        let Some(usual) = self.usual_end else {
            return ranked;
        };
        for c in &mut ranked {
            if self
                .end_year
                .get(&c.id)
                .is_some_and(|&end| end < usual - STALE_YEARS)
            {
                c.score -= STALE_PENALTY;
            }
        }
        ranked.sort_by(|a, b| {
            b.score
                .total_cmp(&a.score)
                .then(b.s.total_cmp(&a.s))
                .then_with(|| a.id.cmp(&b.id))
        });
        ranked
    }

    /// The full order for a question: scope from the Chinese question, ranking from the English search texts. No
    /// ranking when the question is uncovered.
    pub fn rank(&self, question_zh: &str, texts: &[String]) -> Ranking {
        let (scope, places_zh) = self.scope(question_zh);
        let uncovered = self.uncovered(question_zh);
        let unread = self.unread(question_zh);
        let far: Vec<String> = self
            .places_zh(question_zh)
            .into_iter()
            .map(|(_, c)| c)
            .filter(|c| c != REGION && !self.europe.contains(c))
            .collect();
        let asked = asked_zh(question_zh);
        let candidates = if uncovered.is_some() || unread.is_some() {
            Vec::new()
        } else {
            let ranked = self.rank_reaching(texts, scope, &far);
            // a question that names no year it ends at asks the latest
            let ranked = if matches!(question_span(question_zh), None | Some((_, None))) {
                self.fresh_first(ranked)
            } else {
                ranked
            };
            self.lift_asked(ranked, &asked, scope, &far)
        };
        Ranking {
            scope,
            places_zh,
            uncovered,
            unread,
            candidates,
            twins_refused: Vec::new(),
            unproven: Vec::new(),
            asked,
        }
    }

    /// A place among the first TOP for each asked quantity, one or more (dev round 17 g11 r2v15 and the smoke run's
    /// unemployment and GDP questions: a question asking one quantity whose search words rank only tables that name it,
    /// such as GDP shares and interest rates, was offered none holding it): a quantity none of the first TOP holds gets its
    /// best ranked table (one registered under the family's ids before one whose title only names it), or, when no ranked
    /// table holds it, the best table its family's own English words reach under the same filters (scored by that search,
    /// not this one). It takes the place of the last table of the first TOP that is
    /// not the only one there holding another asked quantity; the order is otherwise kept. With no asked quantity, or none
    /// to lift, `ranked` comes back unchanged.
    fn lift_asked(
        &self,
        ranked: Vec<Candidate>,
        asked: &[Asked],
        scope: Scope,
        far: &[String],
    ) -> Vec<Candidate> {
        if asked.is_empty() {
            return ranked;
        }
        let mut lifted: Vec<Candidate> = Vec::new();
        for a in asked {
            let placed = ranked
                .iter()
                .take(TOP)
                .chain(lifted.iter())
                .any(|c| a.holds_candidate(c));
            if placed {
                continue;
            }
            // a table registered under the family's own ids first (nama_10_gdp), then one whose title names it (namq_10_gdp,
            // the quarterly one, for an annual question on the smoke run's GDP question)
            let found = ranked
                .iter()
                .find(|c| a.holds(&c.id))
                .or_else(|| ranked.iter().find(|c| a.holds_candidate(c)))
                .cloned()
                .or_else(|| {
                    let family = measure_families().iter().find(|f| f.id == a.id)?;
                    self.rank_reaching(std::slice::from_ref(&family.en), scope, far)
                        .into_iter()
                        .find(|c| a.holds_candidate(c))
                });
            if let Some(c) = found {
                lifted.push(c);
            }
        }
        lifted.truncate(TOP);
        if lifted.is_empty() {
            return ranked;
        }
        let is_lifted = |c: &Candidate| lifted.iter().any(|l| l.id == c.id);
        let mut head: Vec<Candidate> = ranked
            .iter()
            .filter(|c| !is_lifted(c))
            .take(TOP)
            .cloned()
            .collect();
        while head.len() + lifted.len() > TOP {
            // The last table that is not the only one among head and lifted holding an asked quantity.
            let sole = |k: usize| {
                asked.iter().any(|a| {
                    a.holds_candidate(&head[k])
                        && head
                            .iter()
                            .enumerate()
                            .filter(|&(j, _)| j != k)
                            .map(|(_, c)| c)
                            .chain(lifted.iter())
                            .all(|c| !a.holds_candidate(c))
                })
            };
            match (0..head.len()).rev().find(|&k| !sole(k)) {
                Some(k) => {
                    head.remove(k);
                }
                None => {
                    head.pop();
                }
            }
        }
        let mut out = head;
        out.extend(lifted.iter().cloned());
        let rest: Vec<Candidate> = ranked
            .into_iter()
            .filter(|c| !out.iter().any(|o| o.id == c.id))
            .collect();
        out.extend(rest);
        out
    }

    /// Why the listed table `id` cannot prove an answer over the places the question reads (`asked`: Place::Country codes,
    /// iso2 or an aggregate's iso3) and the latest year it names, None when it can (roadmap step 3, design 2a): a place no
    /// code of the table holds (World Bank: its places, by iso2 or id; Eurostat: a code of any dimension, by the code, its
    /// Eurostat form (EL, UK, EU27_2020 for EUU) or a country member (partner CN_X_HK is CN)), or an annual Eurostat table
    /// whose last year is before `latest_year`, a year before this one. A table the catalogue lists no metadata of proves nothing either way: None.
    pub fn unproven(
        &self,
        id: &str,
        asked: &[String],
        (first_year, latest_year): (Option<i32>, Option<i32>),
    ) -> Option<String> {
        let meta = self.table(id)?;
        let estat = |c: &str| -> String {
            if c == "EUU" {
                return crate::next_params::EU_AGGREGATE.to_string();
            }
            ESTAT_ISO
                .iter()
                .find(|(_, i)| *i == c)
                .map_or(c.to_string(), |(e, _)| e.to_string())
        };
        let held = |c: &str| {
            if meta.worldbank {
                return meta.places.iter().any(|(i, w)| i == c || w == c);
            }
            let e = estat(c);
            meta.dims
                .iter()
                .any(|(_, codes)| codes.iter().any(|(k, _)| k == c || *k == e))
                || meta
                    .place_members
                    .iter()
                    .any(|(_, m)| m.iter().any(|(_, iso)| iso == c))
        };
        let missing: Vec<&String> = asked.iter().filter(|c| !held(c)).collect();
        if !missing.is_empty() {
            return Some(format!(
                "{id} holds no row of {missing:?}, places the question names"
            ));
        }
        let annual = meta.freqs.iter().find(|(f, _, _)| f == "A");
        let first = annual.and_then(|(_, first, _)| first.get(..4)?.parse::<i32>().ok());
        if let (Some(y), Some(start)) = (first_year, first) {
            if start > y {
                return Some(format!("{id}'s annual series starts at {start}, after {y}, the year the question runs from"));
            }
        }
        let last = annual.and_then(|(_, _, last)| last.get(..4)?.parse::<i32>().ok());
        // a span running to this year (X 年以来, 比 X 年: question_latest_year's end is this year) is answered at the table's
        // own last year, as the pages of rounds 8-14 were (s6, h28); only a past year the question names is held to
        let this_year = chrono::Datelike::year(&chrono::Local::now());
        match (latest_year, last) {
            (Some(y), Some(end)) if y < this_year && end < y => Some(format!(
                "{id}'s annual series ends at {end}, before {y}, the year the question names"
            )),
            _ => None,
        }
    }

    /// The first 5 of `rank`, a registered monthly-only table among them swapped for its annual twin (`twin_swap`) before
    /// the model sees any, unless `months`: the caller read that the question asks for months (a month it names, the
    /// latest months), which the annual table, ending a year or two earlier, cannot answer; nor when the annual table ends
    /// before `latest_year`, the latest year the caller read the question to name.
    /// The table of one quantity family for a block of a many-block page (owner 11-14 16:0x item 5): the first table the
    /// ranking gives for the family's own English search words whose id is one of the family's registered tables (Asked
    /// holds, by id only; a title that only names the words, as a survey's per-capita table names total population, is
    /// not one). None for a family the file does not list, or when no table of it is ranked.
    pub fn family_table(&self, question_zh: &str, family: &str) -> Option<Candidate> {
        let f = measure_families().iter().find(|f| f.id == family)?;
        let held = |id: &str| {
            let id = id.split('@').next().unwrap_or(id);
            f.tables.iter().any(|p| id.starts_with(p.as_str()))
        };
        self.rank(question_zh, std::slice::from_ref(&f.en))
            .candidates
            .into_iter()
            .find(|c| held(&c.id))
    }

    pub fn top5(
        &self,
        question_zh: &str,
        texts: &[String],
        months: bool,
        latest_year: Option<i32>,
        first_year: Option<i32>,
    ) -> Ranking {
        let mut r = self.rank(question_zh, texts);
        let ranked = std::mem::take(&mut r.candidates);
        let (candidates, refused) =
            self.twin_swap(ranked.clone(), monthly_twins(), months, latest_year);
        r.twins_refused = refused;
        // only fewer: when one listed table can prove an answer over the places the question reads and the past year it
        // names, a table that cannot is not offered, none listed in its place (design 2a). When none can, all stay as
        // before: the page answers what a table holds and says which named place has no data (answered_places; review
        // 11-14: a Eurostat table missing a named Switzerland beside EU members is still the best there is)
        let asked: Vec<String> = self
            .places(question_zh)
            .into_iter()
            .filter_map(|p| {
                if let Place::Country(c) = p {
                    Some(c)
                } else {
                    None
                }
            })
            .collect();
        r.candidates = self.source_swap(candidates, &ranked, |id| {
            self.unproven(id, &asked, (first_year, latest_year))
                .is_none()
        });
        let verdicts: Vec<Option<String>> = r
            .candidates
            .iter()
            .map(|c| self.unproven(&c.id, &asked, (first_year, latest_year)))
            .collect();
        // a table the catalogue lists no metadata of is unknown: kept, but it proves nothing for the others to be dropped by
        let proves = r
            .candidates
            .iter()
            .zip(&verdicts)
            .any(|(c, why)| why.is_none() && self.table(&c.id).is_some());
        if proves {
            let (mut kept, mut out) = (Vec::new(), Vec::new());
            for (c, why) in std::mem::take(&mut r.candidates).into_iter().zip(verdicts) {
                match why {
                    None => kept.push(c),
                    Some(why) => out.push((c.id, why)),
                }
            }
            r.candidates = kept;
            r.unproven = out;
        }
        for a in &mut r.asked {
            a.offered = r
                .candidates
                .iter()
                .filter(|c| a.holds_candidate(c))
                .map(|c| c.id.clone())
                .collect();
        }
        r
    }

    /// The first TOP of `ranked` (best first, ids once each), each monthly-only table of `twins` whose annual twin passes
    /// `twin_check` and this question's filters (is ranked too) replaced by it. The twin takes the monthly table's place
    /// and scores; a twin ranked above its monthly table is offered once, in its own place, and the monthly one is dropped,
    /// so the next table fills the five. A refused pair keeps the monthly table where it was, as without the file; with
    /// `months` every pair is refused so, unchecked, and the first TOP are those of `ranked`. With `latest_year`, a pair
    /// whose annual table ends before that year is refused too: the fill keeps the fetch to the table's last year, so the
    /// annual table would cut the year the question names with no word on the page.
    fn twin_swap(
        &self,
        ranked: Vec<Candidate>,
        twins: &[Twin],
        months: bool,
        latest_year: Option<i32>,
    ) -> (Vec<Candidate>, Vec<TwinRefused>) {
        let mut out: Vec<Candidate> = Vec::new();
        let mut refused = Vec::new();
        for c in &ranked {
            if out.len() == TOP {
                break;
            }
            // A twin already offered in its monthly table's place.
            if out.iter().any(|o| o.id == c.id) {
                continue;
            }
            let Some(t) = twins.iter().find(|t| t.monthly == c.id) else {
                out.push(c.clone());
                continue;
            };
            let swap = if months {
                Err(format!(
                    "the question asks for months, which {} ends too early to answer, so the monthly table stays",
                    t.annual
                ))
            } else {
                ranked
                    .iter()
                    .find(|a| a.id == t.annual)
                    .ok_or_else(|| format!("{} is not among the tables this question's filters keep", t.annual))
                    .and_then(|a| self.twin_check(t).map(|ends| (a, ends)))
                    .and_then(|(a, (asked_end, used_end))| match latest_year {
                        Some(y) if !used_end.parse::<i32>().is_ok_and(|end| end >= y) => Err(format!(
                            "the question names {y}, past {}'s last year {used_end}, so the monthly table (to {asked_end}) stays",
                            t.annual
                        )),
                        _ => Ok((a, (asked_end, used_end))),
                    })
            };
            let (a, (asked_end, used_end)) = match swap {
                Ok(a) => a,
                Err(why) => {
                    refused.push(TwinRefused {
                        monthly: t.monthly.clone(),
                        annual: t.annual.clone(),
                        why,
                    });
                    out.push(c.clone());
                    continue;
                }
            };
            let twin_of = |why: String| {
                Some(TwinOf {
                    asked: c.id.clone(),
                    used: a.id.clone(),
                    found: t.found.clone(),
                    asked_end: asked_end.clone(),
                    used_end: used_end.clone(),
                    why,
                    keep: Vec::new(),
                })
            };
            let held = format!(
                "{} holds monthly data only, to {asked_end}; {} is the annual table of the same measure (monthly-twins.json, found by {}), its dimensions and codes checked in this catalogue, to {used_end}",
                c.id, a.id, t.found
            );
            match out.iter_mut().find(|o| o.id == a.id) {
                Some(o) => {
                    if o.twin_of.is_none() {
                        o.twin_of = twin_of(format!(
                            "{held}; it is ranked above {}, which is not offered",
                            c.id
                        ));
                    }
                }
                None => out.push(Candidate {
                    id: a.id.clone(),
                    title: a.title.clone(),
                    coverage: a.coverage,
                    twin_of: twin_of(held),
                    ..c.clone()
                }),
            }
        }
        (out, refused)
    }

    /// The first TOP after `twin_swap` with each World Bank national estimate (an id with an NE part, SL.UEM.1524.NE.ZS)
    /// offered as its harmonised series (the id without it, SL.UEM.1524.ZS) when this question's ranking (same filters)
    /// holds that series too: the harmonised series compares countries on one method, the national ones each on its own
    /// (review list 11-15, the 选表 class of the dev set's round 15: n4, n33, n41 picked a national estimate, the rubric
    /// the harmonised series, which ranked 7th to 10th). The series takes the estimate's place and scores, `twin_of`
    /// saying what it stands for. Likewise a Eurostat presentation table (a toc "table" cut from a dataset, as tps00028
    /// from demo_pjanind) is offered as the dataset presentation-sources.json registers for it, kept to the table's codes
    /// (`keep`), so the pick asks what it asked of the table while the page cites the dataset the numbers come from
    /// (round 15's table-pick class: the rubric names the dataset for 7 of the 8 presentation tables picked). No swap when the
    /// table it stands for is already offered, or when the candidate proves the answer (`proves`: the asked places and
    /// years, as `top5` drops by) and the table does not; a twin_swap pair is left as it is.
    fn source_swap(
        &self,
        five: Vec<Candidate>,
        ranked: &[Candidate],
        proves: impl Fn(&str) -> bool,
    ) -> Vec<Candidate> {
        let mut out: Vec<Candidate> = Vec::with_capacity(five.len());
        let offered: Vec<String> = five.iter().map(|c| c.id.clone()).collect();
        for c in five {
            // a table kept to a presentation table's codes never displaces the whole table offered anywhere in the five
            let series = Some(&c)
                .filter(|c| c.twin_of.is_none())
                .and_then(|c| self.stands_for(&c.id))
                .and_then(|s| {
                    ranked
                        .iter()
                        .find(|x| x.id == s.to)
                        .filter(|x| {
                            !out.iter().any(|o| o.id == x.id)
                                && (s.keep.is_empty() || !offered.contains(&x.id))
                        })
                        .filter(|x| proves(&x.id) || !proves(&c.id))
                        .map(|x| (x, s))
                });
            let Some((x, s)) = series else {
                out.push(c);
                continue;
            };
            out.push(Candidate {
                id: x.id.clone(),
                title: x.title.clone(),
                coverage: x.coverage,
                twin_of: Some(TwinOf {
                    asked: c.id.clone(),
                    used: x.id.clone(),
                    found: s.found.to_string(),
                    asked_end: String::new(),
                    used_end: String::new(),
                    why: s.why,
                    keep: s.keep,
                }),
                ..c.clone()
            });
        }
        // a later place holding the series itself is given up to the next ranked table not offered or stood for
        let mut seen: Vec<String> = Vec::new();
        out.retain(|o| {
            let fresh = !seen.contains(&o.id);
            seen.push(o.id.clone());
            fresh
        });
        for x in ranked {
            if out.len() >= TOP {
                break;
            }
            if !out
                .iter()
                .any(|o| o.id == x.id || o.twin_of.as_ref().is_some_and(|t| t.asked == x.id))
            {
                out.push(x.clone());
            }
        }
        out
    }

    /// The table a candidate stands for in `source_swap`, when it stands for one: a World Bank national estimate's harmonised
    /// series (wb_harmonised; found "catalogue"), or the dataset a Eurostat presentation table is cut from
    /// (presentation-sources.json; found "data"), offered at the presentation table's codes (`kept_codes`; none kept, no
    /// swap).
    fn stands_for(&self, id: &str) -> Option<StandsFor> {
        if let Some(h) = wb_harmonised(id) {
            let why = format!(
                "{id} is a national estimate; {h} is the same series harmonised across countries"
            );
            return Some(StandsFor {
                to: h,
                found: "catalogue",
                why,
                keep: Vec::new(),
            });
        }
        let p = presentation_sources().iter().find(|p| p.slim == id)?;
        let keep = self.kept_codes(id, &p.source, &p.codes)?;
        let why = format!(
            "{id} is a presentation table cut from the dataset {} (presentation-sources.json: {} of its cells read again from the dataset, all equal); the dataset is offered at the table's codes",
            p.source, p.cells
        );
        Some(StandsFor {
            to: p.source.clone(),
            found: "data",
            why,
            keep,
        })
    }

    /// Per dimension of the dataset `source` but geo whose codes the presentation table `slim` holds fewer of, the codes it
    /// holds, in the dataset's order: what the dataset is kept to so the pick offers what it offered of the table. None
    /// when the catalogue lists either table's metadata not, the two have other dimensions, or a dimension of the dataset
    /// holds none of the table's codes, or the two are fetched at another frequency (a quarterly table's dataset that also
    /// holds years is fetched by year). `renamed`: the pair's map of a table code to the dataset's (PresentationSource).
    fn kept_codes(
        &self,
        slim: &str,
        source: &str,
        renamed: &BTreeMap<String, BTreeMap<String, String>>,
    ) -> Option<Vec<(String, Vec<String>)>> {
        let (s, d) = (self.table(slim)?, self.table(source)?);
        let names = |t: &TableMeta| {
            t.dims
                .iter()
                .map(|(n, _)| n.clone())
                .collect::<BTreeSet<String>>()
        };
        if names(&s) != names(&d) || s.freq().ok() != d.freq().ok() {
            return None;
        }
        let mut keep = Vec::new();
        for (dim, codes) in d.dims.iter().filter(|(n, _)| n != "geo") {
            let map = renamed.get(dim);
            let held: Vec<&String> = s
                .dims
                .iter()
                .find(|(n, _)| n == dim)?
                .1
                .iter()
                .map(|(c, _)| map.and_then(|m| m.get(c)).unwrap_or(c))
                .collect();
            let kept: Vec<String> = codes
                .iter()
                .filter(|(c, _)| held.contains(&c))
                .map(|(c, _)| c.clone())
                .collect();
            if kept.is_empty() {
                return None;
            }
            if kept.len() < codes.len() {
                keep.push((dim.clone(), kept));
            }
        }
        Some(keep)
    }

    /// The data end periods (the monthly table's, the annual one's; the metabase's own form, 2026M08 and 2025) of a
    /// registered pair whose annual table can stand for its monthly one in this catalogue; else why it cannot. The file was
    /// built from an older catalogue copy, so each pair is checked again here: both tables listed, the monthly one holding
    /// monthly codes alone and the annual one annual codes alone (as the file's builder requires), the same dimensions as
    /// the file names, every monthly code (its unit codes too) in the annual table, and no more annual codes in a dimension
    /// than the file counts. A failure only keeps the monthly table.
    fn twin_check(&self, twin: &Twin) -> Result<(String, String), String> {
        fn freqs(t: &TableMeta) -> Vec<&str> {
            t.freqs.iter().map(|(f, _, _)| f.as_str()).collect()
        }
        fn names(t: &TableMeta) -> BTreeSet<&str> {
            t.dims.iter().map(|(d, _)| d.as_str()).collect()
        }
        let (Some(m), Some(a)) = (self.table(&twin.monthly), self.table(&twin.annual)) else {
            return Err(format!(
                "the catalogue does not list both {} and {}",
                twin.monthly, twin.annual
            ));
        };
        let (m_end, a_end) = match (m.freqs.as_slice(), a.freqs.as_slice()) {
            ([(mf, _, m_end)], [(af, _, a_end)]) if mf == "M" && af == "A" => {
                (m_end.clone(), a_end.clone())
            }
            ([(mf, _, _)], _) if mf == "M" => {
                let what = if freqs(&a).contains(&"A") {
                    "more than annual data"
                } else {
                    "no annual data"
                };
                return Err(format!(
                    "{} holds {what}: its time codes hold [{}]",
                    a.id,
                    freqs(&a).join(", ")
                ));
            }
            _ => {
                return Err(format!(
                    "{} is not monthly only: its time codes hold [{}]",
                    m.id,
                    freqs(&m).join(", ")
                ))
            }
        };
        let named: BTreeSet<&str> = twin.dims.iter().map(String::as_str).collect();
        if names(&m) != named || names(&a) != named {
            let list = |s: BTreeSet<&str>| s.into_iter().collect::<Vec<_>>().join(", ");
            return Err(format!(
                "the dimensions differ: {} has [{}], {} has [{}], the file names [{}]",
                m.id,
                list(names(&m)),
                a.id,
                list(names(&a)),
                list(named)
            ));
        }
        let codes = |t: &TableMeta, dim: &str| -> HashSet<String> {
            t.dims
                .iter()
                .find(|(d, _)| d == dim)
                .map(|(_, cs)| cs.iter().map(|(c, _)| c.clone()).collect())
                .unwrap_or_default()
        };
        for (dim, _) in &m.dims {
            let (monthly, annual) = (codes(&m, dim), codes(&a, dim));
            if let Some(c) = monthly.iter().find(|c| !annual.contains(*c)) {
                return Err(format!("{} lacks the {dim} code {c} of {}", a.id, m.id));
            }
            let extra = annual.len() - monthly.len();
            let allowed = twin.extra_annual_codes.get(dim).copied().unwrap_or(0);
            if extra > allowed {
                return Err(format!(
                    "{} has {extra} {dim} codes beyond those of {}, the file counts {allowed}",
                    a.id, m.id
                ));
            }
        }
        let units = codes(&a, "unit");
        if let Some(u) = twin.unit.iter().find(|u| !units.contains(*u)) {
            return Err(format!("{} lacks the unit {u}", a.id));
        }
        Ok((m_end, a_end))
    }
}

/// The tests' small catalogue with every member of the registered groups as a World Bank country, for other groups' tests
/// that read a group as this group does.
#[cfg(test)]
pub(crate) fn test_world() -> Catalog {
    tests::world()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_listed_region_aggregate_is_a_place_and_an_unlisted_region_word_is_none() {
        // the two dev questions the table step could only offer ranked economies for (rounds 7-10)
        assert_eq!(
            listed_aggregates("撒哈拉以南非洲、南亚、拉丁美洲，能喝上安全饮用水的人口比例 2000 年到 2022 年各涨了多少？"),
            ["SSF", "SAS", "LCN"]
        );
        assert_eq!(
            listed_aggregates(
                "中东和北非、撒哈拉以南非洲、全世界的婴儿死亡率，2000 年到 2023 年各降了多少？"
            ),
            ["MEA", "SSF", "WLD"]
        );
        // beside a country, and the official name less nothing
        assert_eq!(
            listed_aggregates("中国和东亚与太平洋地区的人均 GDP"),
            ["EAS"]
        );
        assert_eq!(listed_aggregates("印度、南亚的识字率"), ["SAS"]);
        // the short forms the owner picked on 2026-11-14: 拉美 reads as Latin America & Caribbean, 中东北非 (with or without 地区) as MEA
        assert_eq!(
            listed_aggregates("拉美和中东北非地区的人均寿命 1990 年以来怎么变"),
            ["LCN", "MEA"]
        );
        assert_eq!(listed_aggregates("拉美、南亚的识字率"), ["LCN", "SAS"]);
        assert_eq!(listed_aggregates("印度和南亚地区的识字率"), ["SAS"]);
        assert!(listed_aggregates("南亚地区各国的识字率").is_empty());
        // not listed: a word in a phrase, a ranking over the world, a longer name holding the word, the region's members
        assert!(listed_aggregates("世界人口最多的十个国家的预期寿命").is_empty());
        assert!(listed_aggregates("加州的 GDP 能排进世界前几？").is_empty());
        // a near word reads as its nearest aggregate (owner 11-13: 东亚 is not EAS, the page says so), listed as a word is
        assert_eq!(listed_aggregates("东南亚、东亚的出口"), ["EAS"]);
        assert_eq!(
            listed_aggregates(
                "撒哈拉以南非洲、南亚、东亚，2000 年到 2023 年能用上电的人口比例各怎么变？"
            ),
            ["SSF", "SAS", "EAS"]
        );
        assert!(listed_aggregates("东亚国家的出口").is_empty());
        assert!(listed_aggregates("撒哈拉以南非洲哪国的识字率最高？").is_empty());
        assert!(listed_aggregates("撒哈拉以南非洲各国的识字率").is_empty());
        // each once, the longest word first (北美洲 not 北美 + 洲)
        assert_eq!(
            listed_aggregates("北美洲、世界、全球的碳排放"),
            ["NAC", "WLD"]
        );
    }

    #[test]
    fn every_region_aggregate_word_is_read_and_ecs_is_not_listed() {
        let words = region_aggregates();
        for code in ["SSF", "SAS", "EAS", "NAC", "WLD", "LCN", "MEA"] {
            assert!(words.iter().any(|(_, c)| c == code), "{code}");
        }
        assert!(
            !words.iter().any(|(_, c)| c == "ECS"),
            "Europe & Central Asia clashes with 欧洲"
        );
        assert!(
            words.windows(2).all(|p| p[0].0.len() >= p[1].0.len()),
            "longest first"
        );
    }
    use serde_json::json;

    fn texts(t: &[&str]) -> Vec<String> {
        t.iter().map(|s| s.to_string()).collect()
    }

    fn ids(c: &[Candidate]) -> Vec<&str> {
        c.iter().map(|c| c.id.as_str()).collect()
    }

    /// Four Eurostat tables and one World Bank indicator. nrg_world reaches 10 non-European countries; nrg_none has no geo.
    fn small() -> Catalog {
        Catalog::from_raw(&small_raw())
    }

    /// The files of `small`.
    fn small_raw() -> Raw {
        let toc = "\"title\"\t\"code\"\t\"type\"\n\"Database by themes\"\t\"data\"\t\"folder\"\n\
                   \"    Energy\"\t\"nrg\"\t\"folder\"\n\
                   \"        Energy balance\"\t\"nrg_bal\"\t\"table\"\n\
                   \"        Energy balance\"\t\"nrg_src\"\t\"table\"\n\
                   \"        Energy balance\"\t\"nrg_bal\"\t\"table\"\n\
                   \"        Energy prices\"\t\"nrg_world\"\t\"table\"\n\
                   \"        Energy stock\"\t\"nrg_none\"\t\"table\"\n";
        let far = ["CN", "US", "JP", "IN", "BR", "CA", "AU", "MX", "KR", "ZA"];
        let mut metabase = String::from(
            "nrg_bal\tgeo\tDE\nnrg_bal\tgeo\tFR\nnrg_src\tgeo\tFR\nnrg_src\tsiec\tSOL\n",
        );
        for c in far {
            metabase.push_str(&format!("nrg_world\tgeo\t{c}\n"));
        }
        let mut geo = String::from("DE\tGermany\r\nFR\tFrance\r\nXK\tKosovo*\r\n");
        let mut countries = vec![
            json!({"id": "DEU", "iso2Code": "DE", "name": "Germany", "region": {"value": "Europe & Central Asia"}}),
            json!({"id": "FRA", "iso2Code": "FR", "name": "France", "region": {"value": "Europe & Central Asia"}}),
            json!({"id": "MLT", "iso2Code": "MT", "name": "Malta", "region": {"value": "Middle East & North Africa"}}),
            json!({"id": "WLD", "iso2Code": "1W", "name": "World", "region": {"value": "Aggregates "}}),
            json!({"id": "FIN", "iso2Code": "FI", "name": "Finland", "region": {"value": "Europe & Central Asia"}}),
            json!({"id": "HTI", "iso2Code": "HT", "name": "Haiti", "region": {"value": "Elsewhere"}}),
            json!({"id": "GHA", "iso2Code": "GH", "name": "Ghana", "region": {"value": "Elsewhere"}}),
            json!({"id": "GUM", "iso2Code": "GU", "name": "Guam", "region": {"value": "Elsewhere"}}),
            json!({"id": "SST", "iso2Code": "S1", "name": "Small states", "region": {"value": "Aggregates "}}),
        ];
        for c in far {
            geo.push_str(&format!("{c}\tLand {c}\r\n"));
            countries.push(json!({"id": c, "iso2Code": c, "name": format!("Land {c}"), "region": {"value": "Elsewhere"}}));
        }
        Raw {
            toc: toc.into(),
            metabase,
            cl: vec![
                ("geo".into(), geo),
                (
                    "siec".into(),
                    "SOL\tSolar photovoltaic\r\nTOTAL\tTotal\r\n".into(),
                ),
            ],
            wb_indicators: json!([{}, [
                {"id": "EG.USE", "name": "Energy use", "source": {"id": "2", "value": "World Development Indicators"}, "topics": [{"value": "Energy & Mining"}]},
                {"id": "OTHER", "name": "Energy use", "source": {"id": "11", "value": "Other"}, "topics": []}
            ]]),
            wb_countries: json!([{}, countries]),
            wb_countries_zh: json!([{}, [
                {"iso2Code": "DE", "name": "德国"}, {"iso2Code": "MT", "name": "马耳他"}, {"iso2Code": "CN", "name": "中国"},
                {"iso2Code": "1W", "name": "世界"}, {"iso2Code": "FR", "name": "法国"}, {"iso2Code": "FI", "name": "芬兰"},
                {"iso2Code": "HT", "name": "海地"}, {"iso2Code": "GH", "name": "加纳"}, {"iso2Code": "ZA", "name": "南非"},
                {"iso2Code": "IN", "name": "印度"}, {"iso2Code": "GU", "name": "关岛"}, {"iso2Code": "S1", "name": "小国"},
                {"iso2Code": "JP", "name": "日本"}, {"iso2Code": "US", "name": "美国"}
            ]]),
            nuts:
                "\u{feff}CNTR_CODE,NUTS_ID\r\nMT,MT00\r\nEL,EL30\r\nDE,DE1\r\nFR,FR1\r\nFI,FI1\r\n"
                    .into(),
        }
    }

    /// `small` with the other members of the registered groups as World Bank countries.
    pub(super) fn world() -> Catalog {
        let mut raw = small_raw();
        let more = [
            "RU", "ID", "MY", "PH", "SG", "TH", "BN", "VN", "LA", "MM", "KH", "TL", "GB", "IT",
            "EG", "ET", "IR", "AE", "AR", "SA", "TR",
        ];
        let list = raw.wb_countries[1].as_array_mut().unwrap();
        for c in more {
            list.push(json!({"id": c, "iso2Code": c, "name": format!("Land {c}"), "region": {"value": "Elsewhere"}}));
        }
        Catalog::from_raw(&raw)
    }

    /// A place named the Eurostat way (Laos) is in a World Bank table, which names it Lao PDR: its iso2 is a World Bank
    /// economy. A place neither catalogue lists still drops the table only when it is a place (none here).
    #[test]
    fn a_world_bank_table_holds_a_place_named_the_eurostat_way() {
        let mut raw = small_raw();
        raw.cl[0].1.push_str("LA\tLaos\r\n");
        raw.wb_countries[1].as_array_mut().unwrap().push(
            json!({"id": "LAO", "iso2Code": "LA", "name": "Lao PDR", "region": {"value": "East Asia & Pacific"}}),
        );
        let c = Catalog::from_raw(&raw);
        for t in ["energy use Laos", "energy use Lao PDR"] {
            assert!(
                ids(&c.rank_in(&texts(&[t]), Scope::Beyond)).contains(&"EG.USE@2"),
                "{t}"
            );
        }
        // Without Laos among the World Bank's economies the Eurostat name still drops it, as before.
        let mut raw = small_raw();
        raw.cl[0].1.push_str("LA\tLaos\r\n");
        let c = Catalog::from_raw(&raw);
        assert!(
            !ids(&c.rank_in(&texts(&["energy use Laos"]), Scope::Beyond)).contains(&"EG.USE@2")
        );
    }

    /// A World Bank indicator's name is its table's one member label, scored as a Eurostat member is, beyond Europe only:
    /// a question about Europe alone ranks World Bank tables by their title score, as before.
    #[test]
    fn a_world_bank_name_is_a_member_label_beyond_europe() {
        let c = small();
        let v = |scope| {
            c.rank_in(&texts(&["energy use"]), scope)
                .into_iter()
                .find(|x| x.id == "EG.USE@2")
                .map(|x| x.v)
                .unwrap()
        };
        assert!(v(Scope::Beyond) > 0.0);
        assert_eq!(v(Scope::Europe), 0.0);
    }

    fn countries(c: &Catalog, q: &str) -> Vec<String> {
        c.places(q)
            .into_iter()
            .map(|p| match p {
                Place::Country(c) => c,
                Place::Region => REGION.to_string(),
            })
            .collect()
    }

    #[test]
    fn a_short_country_name_reads_as_its_country() {
        let c = world();
        assert_eq!(
            countries(&c, "中国、日本、韩国人口老龄化的速度"),
            ["CN", "JP", "KR"]
        );
        assert_eq!(countries(&c, "2020年韩国的人均GDP"), ["KR"]);
        assert_eq!(countries(&c, "俄罗斯和伊朗的石油出口"), ["RU", "IR"]);
        assert_eq!(countries(&c, "埃及人口"), ["EG"]);
        assert_eq!(c.scope("韩国人口").1, ["韩国"]);
        // a name not in the catalogue's countries is not read
        assert!(countries(&small(), "叙利亚人口").is_empty());
    }

    /// The EU named beside a country outside Europe is one place by its aggregate's code (n37: "欧盟、美国、中国 … 谁最高"),
    /// fetched from a World Bank table by that code; the EU's countries ("欧盟各国"), or the EU beside a member, stay the
    /// region they were.
    #[test]
    fn the_eu_beside_a_far_country_is_a_place_of_its_own() {
        let mut raw = small_raw();
        raw.wb_countries[1].as_array_mut().unwrap().push(
            json!({"id": "EUU", "iso2Code": "EU", "name": "European Union", "region": {"value": "Aggregates"}}),
        );
        let c = Catalog::from_raw(&raw);
        assert_eq!(
            countries(&c, "欧盟、美国、中国 2022 年研发支出占 GDP 的比重谁最高？"),
            ["EUU", "US", "CN"]
        );
        assert_eq!(countries(&c, "欧洲联盟和欧盟与日本的人口"), ["EUU", "JP"]);
        assert_eq!(countries(&c, "欧盟各国研发投入占GDP的比例"), [REGION]);
        assert_eq!(countries(&c, "欧盟和德国的失业率"), [REGION, "DE"]);
        assert_eq!(countries(&c, "欧洲和美国的人口"), [REGION, "US"]);
        let wb = |c: &Catalog| c.table("EG.USE@2").unwrap().places;
        assert!(wb(&c).contains(&("EUU".to_string(), "EUU".to_string())));
        // no other aggregate joins the places but a listed region's (WLD, a word of region-aggregates-zh.json), and a list
        // without the EU has none
        assert!(wb(&c).contains(&("WLD".to_string(), "WLD".to_string())));
        assert!(!wb(&c).iter().any(|(_, id)| id == "SST"));
        assert!(!wb(&small()).iter().any(|(_, id)| id == "EUU"));
        // the places hold EUU and WLD so that a question may name them; neither is an economy, the countries are
        let asked: Vec<String> = ["DEU", "EUU", "WLD", "SST", "FRA", "XXX"]
            .map(String::from)
            .to_vec();
        assert_eq!(c.economies(&asked), ["DEU", "FRA"]);
    }

    /// A World Bank regional aggregate the question lists (listed_aggregates) is a place the table holds, so the table pick
    /// keeps the table and the fetch asks for it (h18, n31, n38: "holds none of the places the question names" before).
    #[test]
    fn a_listed_region_aggregate_is_held_by_a_world_bank_table() {
        let mut raw = small_raw();
        for (id, name) in [
            ("SSF", "Sub-Saharan Africa"),
            ("SAS", "South Asia"),
            ("SST", "Small states"),
        ] {
            raw.wb_countries[1].as_array_mut().unwrap().push(json!({"id": id, "iso2Code": "ZZ", "name": name, "region": {"value": "Aggregates"}}));
        }
        let c = Catalog::from_raw(&raw);
        let places = c.table("EG.USE@2").unwrap().places;
        for id in ["SSF", "SAS"] {
            assert!(places.contains(&(id.to_string(), id.to_string())), "{id}");
        }
        assert!(!places.iter().any(|(_, id)| id == "SST"));
        assert_eq!(
            c.places("撒哈拉以南非洲、南亚，2000 年到 2023 年能用上电的人口比例各怎么变？"),
            [Place::Country("SSF".into()), Place::Country("SAS".into())]
        );
    }

    /// A group word whose countries the question lists in brackets after it, in the same clause, reads as those countries
    /// alone (n41: the first five BRICS members named, not the 2024 list), with no group basis; a bracket holding another
    /// word (不含, 等) or one country, or a list past the clause's end, leaves the group's members as before.
    #[test]
    fn countries_listed_in_brackets_after_a_group_word_are_the_places_asked() {
        let c = world();
        // n41's wording (the test world has no name for 巴西, so four of the five)
        let q = "金砖最早的四个成员（俄罗斯、印度、中国、南非）2024 年青年失业率怎么排？";
        assert_eq!(countries(&c, q), ["RU", "IN", "CN", "ZA"]);
        // a name the list does not know is another word in the brackets: the group stays
        let brics24 = ["BR", "RU", "IN", "CN", "ZA", "EG", "ET", "IR", "AE"];
        assert_eq!(
            countries(&c, "金砖最早的成员（巴西、印度）2024 年")[..9],
            brics24
        );
        let five: Vec<String> = ["RU", "IN", "CN", "ZA"].map(String::from).to_vec();
        assert_eq!(c.group_basis(q, (None, 2024), (&five, &five)), None);
        assert_eq!(
            countries(&c, "七国集团(美国, 日本 和 德国)的GDP"),
            ["US", "JP", "DE"]
        );
        assert_eq!(
            countries(&c, "2024年金砖国家（不含中国）人口")[..9],
            brics24
        );
        assert_eq!(
            countries(&c, "2024年金砖国家（印度、中国等）人口")[..9],
            brics24
        );
        assert_eq!(
            countries(&c, "2024年金砖国家（印度）人口"),
            [&brics24[..], &["IN"]].concat()
        );
        assert_eq!(
            countries(&c, "2024年金砖国家人口。（印度、中国）")[..9],
            brics24
        );
    }

    #[test]
    fn a_group_reads_as_its_members_in_the_year_asked_and_the_latest_with_none() {
        let c = world();
        let brics = |q: &str| countries(&c, q);
        assert_eq!(brics("2010年金砖国家的GDP"), ["BR", "RU", "IN", "CN"]);
        assert_eq!(
            brics("金砖国家2011年GDP增长率"),
            ["BR", "RU", "IN", "CN", "ZA"]
        );
        assert_eq!(brics("2023年金砖的人口"), ["BR", "RU", "IN", "CN", "ZA"]);
        assert_eq!(
            brics("2024年金砖国家人口"),
            ["BR", "RU", "IN", "CN", "ZA", "EG", "ET", "IR", "AE"]
        );
        let latest = ["BR", "RU", "IN", "CN", "ZA", "EG", "ET", "IR", "AE", "ID"];
        assert_eq!(brics("金砖国家近十年的GDP增长率"), latest);
        let p = c.group_period("BRICS", None).unwrap();
        assert_eq!(p.members, latest);
        assert!(
            p.source.title.contains("Indonesia") && p.source.title.contains("2025"),
            "{:?}",
            p.source
        );
        assert!(
            p.source.url.starts_with("https://www.mfa.gov.cn/"),
            "{:?}",
            p.source
        );
        assert!(brics("2000年金砖国家人口").is_empty(), "no BRICS in 2000");

        assert_eq!(
            countries(&c, "东盟国家人均GDP"),
            ["ID", "MY", "PH", "SG", "TH", "BN", "VN", "LA", "MM", "KH", "TL"]
        );
        assert_eq!(
            countries(&c, "2020年东盟国家人均GDP"),
            ["ID", "MY", "PH", "SG", "TH", "BN", "VN", "LA", "MM", "KH"]
        );
        let g7 = ["FR", "DE", "IT", "JP", "GB", "US", "CA"];
        assert_eq!(countries(&c, "七国集团的人均碳排放"), g7);
        assert_eq!(countries(&c, "2015年G7的人均碳排放"), g7);
        assert!(countries(&c, "G77的人均碳排放").is_empty(), "G77 is not G7");
        assert_eq!(countries(&c, "二十国集团的人口").len(), 19);
        // a group and a country: in question order, the group word named once
        assert_eq!(
            countries(&c, "七国集团和中国的GDP"),
            [&g7[..], &["CN"]].concat()
        );
        let (scope, named) = c.scope("七国集团和中国的GDP");
        assert_eq!(
            (scope, named),
            (
                Scope::Beyond,
                vec!["七国集团".to_string(), "中国".to_string()]
            )
        );
        // a member's English name in a search text is inside the group
        assert!(c
            .places_outside("七国集团的GDP", &texts(&["land jp gdp"]))
            .is_empty());
        assert_eq!(
            c.places_outside("七国集团的GDP", &texts(&["land cn gdp"])),
            ["land cn"]
        );
    }

    /// A group page's basis: the members of the page's last year when the question names none (of the named year when it
    /// does), the line where the list changes inside the page's years or the group has members that are no country, none
    /// for a page of one year or a list that holds; no basis for a question naming no group.
    #[test]
    fn a_group_page_counts_the_members_of_its_last_year_and_says_so_where_they_change() {
        let c = world();
        let s = |xs: &[&str]| xs.iter().map(|x| x.to_string()).collect::<Vec<_>>();
        let brics10 = ["BR", "RU", "IN", "CN", "ZA", "EG", "ET", "IR", "AE", "ID"];
        let g20 = [
            "AR", "AU", "BR", "CA", "CN", "FR", "DE", "IN", "ID", "IT", "JP", "KR", "MX", "RU",
            "SA", "ZA", "TR", "GB", "US",
        ];
        // every place with a row at t1
        let gb = |q: &str, t0: Option<i32>, t1: i32, places: &[&str]| {
            c.group_basis(q, (t0, t1), (&s(places), &s(places)))
        };
        let q = "金砖国家近十年的GDP增长率";
        let changes = "按 {year} 年成员（{n} 国）计";
        let b = gb(q, Some(2016), 2025, &brics10).unwrap();
        assert_eq!(
            (
                b.group.as_str(),
                b.year,
                b.members.len(),
                b.line.as_deref(),
                b.join.as_str()
            ),
            ("BRICS", 2025, 10, Some(changes), "；")
        );
        assert!(b.named.is_empty() && b.dropped.is_empty() && b.missing.is_empty());
        let b = gb(q, Some(2016), 2024, &[&brics10[..], &["SA"]].concat()).unwrap();
        // no year asked: today's ten, at the year they hold from (owner 11-16 08:4x item 1); Indonesia counted, Saudi Arabia left out
        assert_eq!(
            (
                b.year,
                b.member_year,
                b.members.len(),
                b.line.as_deref(),
                b.dropped.clone()
            ),
            (2024, 2025, 10, Some(changes), s(&["SA"])),
            "today's members"
        );
        // no year asked, a page of 2012-2020 holding the first five: today's other five have no row and are named
        let b = gb(q, Some(2012), 2020, &brics10[..5]).unwrap();
        assert_eq!(
            (b.member_year, b.missing.len(), b.line.as_deref()),
            (
                2025,
                5,
                Some("按 {year} 年成员计，画出 {n} 国，{missing}无数据")
            )
        );
        // every group page says its member list's year, even one of one year whose list holds (owner 11-16 08:4x item 1)
        let b = gb(q, None, 2025, &brics10).unwrap();
        assert_eq!(
            (b.member_year, b.line.as_deref()),
            (2025, Some(changes)),
            "a page of one year"
        );
        let named = gb("2010年金砖国家的GDP", Some(2005), 2010, &brics10[..4]).unwrap();
        assert_eq!(
            (
                named.year,
                named.member_year,
                named.members,
                named.line.as_deref()
            ),
            (2010, 2010, s(&brics10[..4]), Some(changes))
        );
        // a question naming its years spans them too, and the list is the page's last year's, not the year asked
        let b = gb(
            "2016年到2025年金砖国家的GDP增长率",
            Some(2016),
            2025,
            &brics10,
        )
        .unwrap();
        assert_eq!(
            (b.year, b.line.as_deref()),
            (2025, Some(changes)),
            "years named, members changed inside them"
        );
        let b = gb(
            "2025年金砖国家的GDP",
            Some(2016),
            2024,
            &[&brics10[..], &["SA"]].concat(),
        )
        .unwrap();
        assert_eq!(
            (b.year, b.members.len(), b.line.as_deref()),
            (2024, 9, Some(changes)),
            "asked 2025, the data ends 2024"
        );
        let named = gb("2010年金砖国家的GDP", Some(2005), 2015, &brics10[..5]).unwrap();
        assert_eq!(
            (named.year, named.members.len(), named.line.as_deref()),
            (2015, 5, Some(changes)),
            "the page runs past the year asked"
        );
        let g7 = gb(
            "七国集团的人均碳排放",
            Some(1990),
            2024,
            &["FR", "DE", "IT", "JP", "GB", "US", "CA"],
        )
        .unwrap();
        assert_eq!(
            (g7.member_year, g7.line.as_deref()),
            (2024, Some(changes)),
            "today's list holds since before the page's year"
        );
        let b = gb("二十国集团的人口", None, 2024, &g20).unwrap();
        assert_eq!(
            (b.members.len(), b.line.as_deref()),
            (19, Some("按 {n} 个成员国计，不含欧盟、非洲联盟"))
        );
        // no year asked: today's members, the African Union among those that are no country (it joined in 2023)
        assert_eq!(
            gb("二十国集团的人口", Some(2000), 2020, &g20)
                .unwrap()
                .line
                .as_deref(),
            Some("按 {n} 个成员国计，不含欧盟、非洲联盟")
        );
        assert_eq!(
            gb("2020年二十国集团的人口", Some(2000), 2020, &g20)
                .unwrap()
                .line
                .as_deref(),
            Some("按 {n} 个成员国计，不含欧盟"),
            "the year named"
        );
        assert_eq!(gb("中国和德国的GDP", Some(2016), 2025, &["CN", "DE"]), None);
        assert_eq!(
            gb("2000年金砖国家人口", None, 2000, &brics10),
            None,
            "a page of 2000: no BRICS that year"
        );
        // a member with no row at t1 is named: the line counts the places drawn, in every case (one year, a list that holds)
        let no_et: Vec<String> = s(&brics10).into_iter().filter(|c| c != "ET").collect();
        let b = c
            .group_basis(q, (Some(2016), 2025), (&s(&brics10), &no_et))
            .unwrap();
        assert_eq!(
            (
                b.missing.clone(),
                b.line.as_deref(),
                b.missing_join.as_str()
            ),
            (
                s(&["ET"]),
                Some("按 {year} 年成员计，画出 {n} 国，{missing}无数据"),
                "、"
            )
        );
        let b = c
            .group_basis(q, (None, 2025), (&s(&brics10), &no_et))
            .unwrap();
        assert_eq!(
            b.line.as_deref(),
            Some("按 {year} 年成员计，画出 {n} 国，{missing}无数据"),
            "one year, a member missing"
        );
        let no_us: Vec<String> = s(&g20).into_iter().filter(|c| c != "US").collect();
        let b = c
            .group_basis("二十国集团的人口", (None, 2024), (&no_us, &no_us))
            .unwrap();
        assert_eq!(
            (b.missing.clone(), b.line.as_deref()),
            (
                s(&["US"]),
                Some("按成员国计，不含欧盟、非洲联盟，画出 {n} 国，{missing}无数据")
            )
        );
        // a place the question names on its own stays, and the count is of the places drawn
        let b = gb(
            "日本和金砖国家近十年的GDP增长率",
            Some(2016),
            2025,
            &[&brics10[..], &["JP", "SA"]].concat(),
        )
        .unwrap();
        assert_eq!(
            (b.named.clone(), b.dropped.clone(), b.line.as_deref()),
            (
                s(&["JP"]),
                s(&["SA"]),
                Some("按 {year} 年成员计，画出 {n} 国")
            )
        );
        let b = gb(
            "中国和七国集团的GDP",
            Some(2016),
            2024,
            &["CN", "FR", "DE", "IT", "JP", "GB", "US", "CA"],
        )
        .unwrap();
        assert_eq!(
            (b.named.clone(), b.dropped.clone(), b.line),
            (
                s(&["CN"]),
                Vec::new(),
                Some("按 {year} 年成员计，画出 {n} 国".to_string())
            ),
            "China kept beside the G7, the count of the places drawn"
        );
        // the codes as the page's rows write them: Eurostat's UK for GB
        let b = gb(
            "七国集团的GDP",
            None,
            2024,
            &["FR", "DE", "IT", "JP", "UK", "US", "CA"],
        )
        .unwrap();
        assert!(
            b.members.contains(&"UK".to_string()) && b.dropped.is_empty() && b.missing.is_empty(),
            "{b:?}"
        );
    }

    /// `small` with the EU's other 23 members as World Bank countries by their iso3 ids, and Italy's Chinese name.
    fn eu_world() -> Catalog {
        let mut raw = small_raw();
        let more = [
            ("AT", "AUT"),
            ("BE", "BEL"),
            ("BG", "BGR"),
            ("CY", "CYP"),
            ("CZ", "CZE"),
            ("DK", "DNK"),
            ("EE", "EST"),
            ("GR", "GRC"),
            ("ES", "ESP"),
            ("HR", "HRV"),
            ("HU", "HUN"),
            ("IE", "IRL"),
            ("IT", "ITA"),
            ("LT", "LTU"),
            ("LU", "LUX"),
            ("LV", "LVA"),
            ("NL", "NLD"),
            ("PL", "POL"),
            ("PT", "PRT"),
            ("RO", "ROU"),
            ("SE", "SWE"),
            ("SI", "SVN"),
            ("SK", "SVK"),
        ];
        let list = raw.wb_countries[1].as_array_mut().unwrap();
        for (c, id) in more {
            list.push(json!({"id": id, "iso2Code": c, "name": format!("Land {c}"), "region": {"value": "Europe & Central Asia"}}));
            let nuts = if c == "GR" { "EL" } else { c };
            raw.nuts.push_str(&format!("{nuts},{nuts}0\r\n"));
        }
        raw.wb_countries_zh[1]
            .as_array_mut()
            .unwrap()
            .push(json!({"iso2Code": "IT", "name": "意大利"}));
        Catalog::from_raw(&raw)
    }

    /// A page for the EU's members (round 11's r1 and round 10's r5): a question naming the union by a region word and no
    /// group counts today's members as far as the page's rows hold them and names those with no row at its year on its
    /// line; a page with every member at its year, of the aggregate, of origin countries, or for Europe the continent has
    /// no basis and stays as before. Both shapes: the World Bank's iso3 rows (r1) and Eurostat's, Greece as EL (r5).
    #[test]
    fn a_page_for_the_eu_members_names_the_members_without_a_row_at_its_year() {
        let c = eu_world();
        let s = |xs: &[&str]| xs.iter().map(|x| x.to_string()).collect::<Vec<_>>();
        let line = Some("按现有成员国计，画出 {n} 国，{year} 年{missing}无数据");
        let wb27 = s(&[
            "AUT", "BEL", "BGR", "CYP", "CZE", "DEU", "DNK", "EST", "GRC", "ESP", "FIN", "FRA",
            "HRV", "HUN", "IRL", "ITA", "LTU", "LUX", "LVA", "MLT", "NLD", "POL", "PRT", "ROU",
            "SWE", "SVN", "SVK",
        ]);
        // r1: 15 of the 27 with a row at 2024, the other 12 with rows in earlier years only
        let r1_2024 = s(&[
            "LUX", "IRL", "DEU", "NLD", "DNK", "AUT", "SWE", "FRA", "ITA", "SVN", "PRT", "CZE",
            "EST", "LTU", "POL",
        ]);
        let q = "欧盟各国人均医疗支出";
        let b = c.group_basis(q, (None, 2024), (&wb27, &r1_2024)).unwrap();
        assert_eq!(
            (
                b.group.as_str(),
                b.year,
                b.members.clone(),
                b.line.as_deref()
            ),
            ("EU", 2024, wb27.clone(), line)
        );
        assert_eq!(
            b.missing,
            s(&[
                "BEL", "BGR", "CYP", "GRC", "ESP", "FIN", "HRV", "HUN", "LVA", "MLT", "ROU", "SVK"
            ])
        );
        assert!(
            b.named.is_empty() && b.dropped.is_empty() && b.unfetched.is_empty(),
            "{b:?}"
        );
        assert!(
            b.whole_years_only,
            "the union's line prints a year: said on a page of whole years only"
        );
        assert_eq!(
            c.group_basis(q, (None, 2023), (&wb27, &wb27)),
            None,
            "every member at 2023: no basis"
        );
        // r5: Eurostat's codes, Romania with rows to 2023 only
        let es27: Vec<String> = s(&crate::next_params::EU27);
        let no_ro: Vec<String> = es27.iter().filter(|c| *c != "RO").cloned().collect();
        let q = "欧盟各国生活垃圾回收率";
        let b = c.group_basis(q, (None, 2024), (&es27, &no_ro)).unwrap();
        assert_eq!(
            (b.members.clone(), b.missing.clone(), b.line.as_deref()),
            (es27.clone(), s(&["RO"]), line)
        );
        assert!(b.members.contains(&"EL".to_string()));
        // a member the rows hold in no year is no member of the count, as before (round 10's t4: no row of Greece)
        let no_el: Vec<String> = es27.iter().filter(|c| *c != "EL").cloned().collect();
        let no_el_ro: Vec<String> = no_el.iter().filter(|c| *c != "RO").cloned().collect();
        let b = c
            .group_basis(q, (Some(2015), 2024), (&no_el, &no_el_ro))
            .unwrap();
        assert_eq!((b.members.len(), b.missing.clone()), (26, s(&["RO"])));
        assert_eq!(c.group_basis(q, (Some(2015), 2024), (&no_el, &no_el)), None);
        // a member the question names on its own stays named (n51), as does a place beside the members
        let b = c
            .group_basis(
                "2024 年欧盟各国的早期离校率，意大利排第几？",
                (None, 2024),
                (&es27, &no_ro),
            )
            .unwrap();
        assert_eq!(
            (b.named.clone(), b.missing.clone()),
            (s(&["IT"]), s(&["RO"]))
        );
        let with_us: Vec<String> = es27.iter().cloned().chain(s(&["US"])).collect();
        let with_us_no_ro: Vec<String> = no_ro.iter().cloned().chain(s(&["US"])).collect();
        let b = c
            .group_basis(
                "欧盟各国和美国的生活垃圾回收率",
                (None, 2024),
                (&with_us, &with_us_no_ro),
            )
            .unwrap();
        assert_eq!(
            (b.named.clone(), b.missing.clone(), b.dropped.clone()),
            (s(&["US"]), s(&["RO"]), Vec::new())
        );
        // no page of the members: the aggregate beside far countries (n37), origin countries (q6), Europe the continent
        assert_eq!(
            c.group_basis(
                "欧盟、美国、中国 2022 年研发支出占 GDP 的比重谁最高？",
                (None, 2022),
                (&s(&["EU27_2020", "US", "CN"]), &s(&["EU27_2020", "US"]))
            ),
            None
        );
        assert_eq!(
            c.group_basis(
                "欧盟、美国、中国 2022 年研发支出占 GDP 的比重谁最高？",
                (None, 2022),
                (&s(&["EUU", "USA", "CHN"]), &s(&["USA"]))
            ),
            None
        );
        assert_eq!(
            c.group_basis(
                "欧盟庇护申请的来源国",
                (None, 2024),
                (&s(&["SY", "AF", "RO"]), &s(&["SY", "AF"]))
            ),
            None
        );
        assert_eq!(
            c.group_basis("欧洲各国生活垃圾回收率", (None, 2024), (&es27, &no_ro)),
            None
        );
    }

    /// A question's years fetch every member the page can end at (round-3 fix): a year it runs on from (since 2010) reads
    /// every list from that year to the latest, two years every list between them; the page's basis then names as having
    /// no data only a member that was fetched, and a member never fetched refuses the page (unfetched), never "no data".
    #[test]
    fn a_group_is_fetched_over_the_years_the_question_spans_and_a_member_never_fetched_is_no_missing_member(
    ) {
        let c = world();
        let s = |xs: &[&str]| xs.iter().map(|x| x.to_string()).collect::<Vec<_>>();
        let brics10 = ["BR", "RU", "IN", "CN", "ZA", "EG", "ET", "IR", "AE", "ID"];
        // since 2010: every list from 2010 on, so the page's 2025 members are all fetched
        let q = "2010年以来金砖国家的GDP增长率";
        assert_eq!(countries(&c, q), brics10);
        let fetched = s(&brics10);
        let b = c
            .group_basis(q, (Some(2010), 2025), (&fetched, &fetched))
            .unwrap();
        assert_eq!(
            (
                b.year,
                b.members.len(),
                b.missing.clone(),
                b.unfetched.clone()
            ),
            (2025, 10, Vec::new(), Vec::new())
        );
        assert_eq!(
            b.line.as_deref(),
            Some("按 {year} 年成员（{n} 国）计"),
            "the list changes inside 2010..2025"
        );
        // a member fetched with no row at all is missing (a fact of the data), not unfetched
        let no_et: Vec<String> = fetched.iter().filter(|c| *c != "ET").cloned().collect();
        let b = c
            .group_basis(q, (Some(2010), 2025), (&no_et, &no_et))
            .unwrap();
        assert_eq!(
            (b.missing.clone(), b.unfetched.clone()),
            (s(&["ET"]), Vec::new())
        );
        // ASEAN since 2015: Timor-Leste, which joins in 2025, is fetched
        let q = "2015年以来东盟国家人均GDP";
        let asean11 = [
            "ID", "MY", "PH", "SG", "TH", "BN", "VN", "LA", "MM", "KH", "TL",
        ];
        assert_eq!(countries(&c, q), asean11);
        let b = c
            .group_basis(q, (Some(2015), 2025), (&s(&asean11), &s(&asean11[..10])))
            .unwrap();
        assert_eq!(
            (b.members.len(), b.missing.clone(), b.unfetched.clone()),
            (11, s(&["TL"]), Vec::new()),
            "fetched, no row at 2025"
        );
        // two years: every list between them, none after
        let q = "2010年和2024年金砖国家的GDP";
        let nine = &brics10[..9];
        assert_eq!(countries(&c, q), nine);
        let b = c
            .group_basis(q, (Some(2010), 2024), (&s(nine), &s(nine)))
            .unwrap();
        assert_eq!(
            (
                b.year,
                b.members.len(),
                b.missing.clone(),
                b.unfetched.clone()
            ),
            (2024, 9, Vec::new(), Vec::new())
        );
        assert_eq!(countries(&c, "2010年至2015年金砖国家的GDP"), &brics10[..5]);
        // one year with nothing run on from: its list alone; a page that runs past it to 2025 has members never fetched,
        // which are unfetched (the page is refused), never named as having no data
        let q = "2010年金砖国家的GDP";
        assert_eq!(countries(&c, q), &brics10[..4]);
        let b = c
            .group_basis(
                q,
                (Some(2010), 2025),
                (&s(&brics10[..4]), &s(&brics10[..4])),
            )
            .unwrap();
        assert_eq!(
            (b.missing.clone(), b.unfetched.clone()),
            (Vec::new(), s(&brics10[4..]))
        );
        assert!(
            countries(&c, "2000年以来金砖国家人口").len() == 10
                && countries(&c, "2000年金砖国家人口").is_empty()
        );
    }

    #[test]
    fn the_published_lists_give_short_names_the_world_bank_list_holds_only_long() {
        let mut raw = small_raw();
        let list = raw.wb_countries[1].as_array_mut().unwrap();
        for c in [
            "HK", "MO", "SO", "YE", "BA", "CF", "CG", "CD", "ID", "SA", "BY",
        ] {
            list.push(json!({"id": c, "iso2Code": c, "name": format!("Land {c}"), "region": {"value": "Elsewhere"}}));
        }
        let c = Catalog::from_raw(&raw);
        // short names from CLDR, FAO and the zh ISO 3166-1 list
        assert_eq!(countries(&c, "香港、澳门的人口密度"), ["HK", "MO"]);
        assert_eq!(countries(&c, "索马里和也门的粮食进口"), ["SO", "YE"]);
        assert_eq!(countries(&c, "波黑的失业率"), ["BA"]);
        // short forms the project owner set: they read, and the registered long names still read as the same place
        assert_eq!(countries(&c, "印尼、沙特和白俄的人口"), ["ID", "SA", "BY"]);
        assert_eq!(
            countries(&c, "印度尼西亚共和国和沙特阿拉伯王国的人口"),
            ["ID", "SA"]
        );
        assert_eq!(countries(&c, "刚果金和刚果布的人口"), ["CD", "CG"]);
        // the excluded words do not read: China-Africa and an 'among them' split are no country, bare Congo is either one
        assert!(countries(&c, "中非合作论坛的贸易额").is_empty());
        assert!(countries(&c, "其中非洲国家的人口").is_empty());
        assert!(countries(&c, "刚果河流域的降雨").is_empty());
        let names = place_names_zh();
        assert!(names
            .aliases
            .iter()
            .all(|a| !["中非", "刚果", "欧盟"].contains(&a.name.as_str())));
        // one name, one code across all lists
        for a in &names.aliases {
            assert!(
                names
                    .aliases
                    .iter()
                    .filter(|b| b.name == a.name)
                    .all(|b| b.iso2 == a.iso2),
                "{}",
                a.name
            );
        }
    }

    /// The short forms the owner picked on 2026-11-12: 港澳 reads as Hong Kong and Macao, 大马 as Malaysia, 北欧五国 as the
    /// five Nordic countries (four before Finland joined in 1955), in question order; 北欧 alone stays a region word. On
    /// 2026-11-14: 日韩 reads as Japan and Korea, 星马泰 (三国 or not) as Singapore, Malaysia and Thailand.
    #[test]
    fn a_short_form_or_group_word_reads_as_its_places() {
        let mut raw = small_raw();
        let list = raw.wb_countries[1].as_array_mut().unwrap();
        for c in [
            "HK", "MO", "MY", "SG", "KR", "DK", "FI", "IS", "NO", "SE", "TH", "JP",
        ] {
            list.push(json!({"id": c, "iso2Code": c, "name": format!("Land {c}"), "region": {"value": "Elsewhere"}}));
        }
        let c = Catalog::from_raw(&raw);
        assert_eq!(
            countries(&c, "港澳和韩国的失业率怎么比？"),
            ["HK", "MO", "KR"]
        );
        assert_eq!(countries(&c, "韩国和大马的出口"), ["KR", "MY"]);
        let nordic = ["DK", "FI", "IS", "NO", "SE"];
        assert_eq!(countries(&c, "北欧五国的人均寿命谁最长？"), nordic);
        assert_eq!(countries(&c, "2010 年以来北欧五国各自的失业率"), nordic);
        // 北欧 alone stays the Europe region word it was
        assert_eq!(countries(&c, "北欧各国的失业率"), ["REGION"]);
        assert_eq!(
            countries(&c, "1953年北欧五国的人口"),
            ["DK", "IS", "NO", "SE"]
        );
        assert_eq!(countries(&c, "日韩 65 岁以上人口占比怎么变"), ["JP", "KR"]);
        assert_eq!(countries(&c, "日韩两国的失业率谁高"), ["JP", "KR"]);
        assert_eq!(countries(&c, "星马泰三国互联网普及率"), ["SG", "MY", "TH"]);
        assert_eq!(
            countries(&c, "星马泰和港澳的出口"),
            ["SG", "MY", "TH", "HK", "MO"]
        );
    }

    /// A question that counts its places (海合会六国, 比荷卢三国, 两岸三地) and names fewer that the program reads is unread,
    /// and the ranking offers no table; a count the program reads in full, a count inside a group name, an ordinal, a
    /// ranking's count or a year is none.
    #[test]
    fn a_question_counting_more_places_than_the_program_reads_is_unread() {
        let mut raw = small_raw();
        let list = raw.wb_countries[1].as_array_mut().unwrap();
        for c in [
            "HK", "MO", "KR", "DK", "FI", "IS", "NO", "SE", "ID", "MY", "PH", "SG", "TH", "BN",
            "VN", "LA", "MM", "KH", "TL",
        ] {
            list.push(json!({"id": c, "iso2Code": c, "name": format!("Land {c}"), "region": {"value": "Elsewhere"}}));
        }
        let c = Catalog::from_raw(&raw);
        let un = |q: &str| c.unread(q).map(|u| (u.word_zh, u.read, u.asked));
        assert_eq!(
            un("南盟八国女性劳动参与率高低"),
            Some(("南盟八国".into(), 0, 8)),
            "a group the table does not hold"
        );
        assert_eq!(un("两岸三地人均GDP"), Some(("两岸三地".into(), 0, 3)));
        assert_eq!(
            un("港澳和另一地三地的失业率"),
            Some(("港澳和另一地三地".into(), 2, 3)),
            "two of three read"
        );
        assert_eq!(
            un("欧洲小国四国失业率"),
            Some(("欧洲小国四国".into(), 0, 4)),
            "a region word is no country"
        );
        assert!(c
            .rank(
                "南盟八国女性劳动参与率",
                &texts(&["female labor participation"])
            )
            .candidates
            .is_empty());
        assert!(c
            .rank(
                "南盟八国女性劳动参与率",
                &texts(&["female labor participation"])
            )
            .unread
            .is_some());
        assert_eq!(
            un("波罗的海沿岸四国失业率"),
            Some(("波罗的海沿岸四国".into(), 0, 4)),
            "a sea's name holds no members"
        );
        for q in [
            "欧盟27国的失业率",
            "欧元区二十国通胀",
            "欧洲联盟二十七国人口",
            "2024年金砖五国人口",
            "北欧五国的人均寿命",
            "2020年东盟十国人均GDP",
            "二十国集团的人口",
            "港澳两地的失业率",
            "星马泰三国互联网普及率",
            "日韩两国的失业率",
            "韩国和印尼两国的出口",
            "韩国和印尼两个国家的出口",
            "第三国转口贸易",
            "人口前十国",
            "欧盟哪五个国家电价最高",
            "人口最多的十个国家",
            "2023年三季度",
            "各国人口",
            "韩国人口",
        ] {
            assert_eq!(un(q), None, "{q}");
        }
        assert_eq!(count_zh("十一"), Some(11));
        assert_eq!(count_zh("二十七"), Some(27));
        assert_eq!(count_zh("两"), Some(2));
        assert_eq!(count_zh("27"), Some(27));
    }

    /// The groups the owner confirmed on 2026-11-13 read as their members in the year asked: 海合会, 欧自联 over its
    /// changes (Denmark and the UK until 1972, Finland from 1986, Liechtenstein from 1991), 维谢格拉德四国, 比荷卢, 北约 and
    /// 经合组织 at their latest lists, and 波罗的海三国; a count after one of them is its own.
    #[test]
    fn the_v5_groups_read_as_their_members_by_year() {
        let mut raw = small_raw();
        let list = raw.wb_countries[1].as_array_mut().unwrap();
        let more = [
            "SA", "AE", "KW", "QA", "OM", "BH", "AT", "DK", "NO", "PT", "SE", "CH", "GB", "IS",
            "FI", "LI", "PL", "CZ", "SK", "HU", "BE", "NL", "LU", "EE", "LV", "LT",
        ];
        for c in more {
            list.push(json!({"id": c, "iso2Code": c, "name": format!("Land {c}"), "region": {"value": "Elsewhere"}}));
        }
        let c = Catalog::from_raw(&raw);
        assert_eq!(
            countries(&c, "海合会六国女性劳动参与率"),
            ["SA", "AE", "KW", "QA", "OM", "BH"]
        );
        assert_eq!(c.unread("海合会六国女性劳动参与率"), None);
        assert_eq!(
            countries(&c, "1972年欧自联的出口"),
            ["AT", "DK", "NO", "PT", "SE", "CH", "GB", "IS"]
        );
        assert_eq!(
            countries(&c, "1990年欧洲自由贸易联盟的出口"),
            ["AT", "NO", "SE", "CH", "IS", "FI"]
        );
        assert_eq!(
            countries(&c, "2024年欧洲自由贸易联盟四国失业率"),
            ["NO", "CH", "IS", "LI"]
        );
        assert_eq!(c.unread("2024年欧洲自由贸易联盟四国失业率"), None);
        assert_eq!(
            countries(&c, "维谢格拉德四国最低工资"),
            ["PL", "CZ", "SK", "HU"]
        );
        assert_eq!(
            countries(&c, "比荷卢三国可再生能源占比"),
            ["BE", "NL", "LU"]
        );
        assert_eq!(countries(&c, "波罗的海三国失业率"), ["EE", "LV", "LT"]);
        let names = place_names_zh();
        let latest = |id: &str| {
            names
                .groups
                .iter()
                .find(|g| g.id == id)
                .unwrap()
                .periods
                .last()
                .unwrap()
                .members
                .len()
        };
        assert_eq!(
            (latest("NATO"), latest("OECD"), latest("SCO"), latest("EAC")),
            (32, 38, 10, 8)
        );
    }

    #[test]
    fn a_question_naming_no_group_or_alias_reads_as_before() {
        let (c, w) = (small(), world());
        for q in [
            "德国能源从来源到各部门",
            "欧盟各国可再生能源占比",
            "2020年中国和德国的电价",
            "中国和德国",
            "各国 65 岁以上人口比例",
            "发展中国家人口",
        ] {
            assert_eq!(countries(&c, q), countries(&w, q), "{q}");
            assert_eq!(c.scope(q), w.scope(q), "{q}");
        }
        assert_eq!(countries(&w, "2020年中国和德国的电价"), ["CN", "DE"]);
    }

    #[test]
    fn the_registered_groups_are_whole() {
        let names = place_names_zh();
        let sourced = |s: &SourceZh| {
            !s.title.is_empty() && s.url.starts_with("https://") && s.accessed.len() == 10
        };
        assert!(names
            .aliases
            .iter()
            .all(|a| a.iso2.len() == 2 && !a.name.is_empty() && sourced(&a.source)));
        assert!(names
            .aliases
            .iter()
            .any(|a| a.name == "韩国" && a.iso2 == "KR"));
        for id in [
            "BRICS", "ASEAN", "G7", "G20", "HKMO", "NORDIC", "GCC", "EAEU", "EAC", "PACALL", "SCO",
            "EFTA", "V4", "BENELUX", "NATO", "OECD", "BALTIC3",
        ] {
            let g = names.groups.iter().find(|g| g.id == id).expect(id);
            assert!(!g.names.is_empty(), "{id}");
            for d in &g.disputed {
                assert!(
                    d.sources.len() >= 2 && d.sources.iter().all(sourced),
                    "{id} {}",
                    d.iso2
                );
                assert!(
                    g.periods.iter().all(|p| !p.members.contains(&d.iso2)),
                    "{id}: disputed {} is no member",
                    d.iso2
                );
            }
            for (i, p) in g.periods.iter().enumerate() {
                assert!(
                    sourced(&p.source) && !p.members.is_empty(),
                    "{id} {}",
                    p.from
                );
                assert!(
                    p.non_country_members
                        .iter()
                        .all(|m| !m.name.is_empty() && sourced(&m.source)),
                    "{id} {}",
                    p.from
                );
                assert!(p.members.iter().all(|c| c.len() == 2), "{id} {}", p.from);
                match g.periods.get(i + 1) {
                    Some(next) => {
                        assert_eq!(p.to.map(|t| t + 1), Some(next.from), "{id} periods meet")
                    }
                    None => assert_eq!(p.to, None, "{id} latest period is current"),
                }
            }
        }
        assert_eq!(question_span("2010年金砖国家"), Some((2010, Some(2010))));
        assert_eq!(question_span("2010年至2020年"), Some((2010, Some(2020))));
        assert_eq!(question_span("2015-2024 年"), Some((2015, Some(2024))));
        assert_eq!(question_span("2010 年以来金砖国家"), Some((2010, None)));
        assert_eq!(question_span("与 2015 年相比"), Some((2015, None)));
        assert_eq!(question_span("金砖国家近十年"), None);
        assert_eq!(question_span("12010年 65 岁"), None);
        assert_eq!(
            question_span("人均 2000 美元"),
            None,
            "a number before no year mark is no year"
        );
    }

    #[test]
    fn places_the_question_does_not_name_are_outside() {
        let c = small();
        let t = |xs: &[&str]| xs.iter().map(|x| x.to_string()).collect::<Vec<_>>();
        assert!(c
            .places_outside("德国和法国", &t(&["germany france electricity"]))
            .is_empty());
        assert_eq!(
            c.places_outside("德国和法国", &t(&["land jp electricity"])),
            ["land jp"]
        );
        assert_eq!(
            c.places_outside("德国电价", &t(&["france power", "france gas"])),
            ["france"],
            "once each"
        );
        assert!(
            c.places_outside("欧盟电价", &t(&["germany finland electricity"]))
                .is_empty(),
            "European under a region"
        );
        assert_eq!(
            c.places_outside("欧盟电价", &t(&["land cn electricity"])),
            ["land cn"]
        );
        assert!(
            c.places_outside("德国电价", &t(&["europe eu electricity"]))
                .is_empty(),
            "region words are no places"
        );
    }

    #[test]
    fn tokens_drop_stop_words_and_plain_plurals() {
        assert_eq!(
            toks("Shares of the Industries, glass & CO2"),
            ["share", "industry", "glass", "co2"]
        );
        assert_eq!(norm_place("Korea, Rep. (South) (x"), "korea rep x");
        assert_eq!(
            lines("a\r\nb\rc\n\nd").collect::<Vec<_>>(),
            ["a", "b", "c", "", "d"]
        );
    }

    /// A search text's words for the places as a whole (the EU, member states, countries) do not rank tables, the
    /// quantity's words do (dev set t4, 11-14: "house price index EU member states" listed EU trade tables first).
    #[test]
    fn scope_words_of_a_search_text_do_not_rank_tables() {
        assert_eq!(
            quantity_toks("house price index EU member states"),
            ["house", "price", "index"]
        );
        assert_eq!(
            quantity_toks("rail passengers by country"),
            ["rail", "passenger"]
        );
        assert_eq!(
            quantity_toks("households with internet access EU countries"),
            ["household", "internet", "access"]
        );
        assert_eq!(quantity_toks("EU countries"), ["eu", "country"]);
        assert_eq!(quantity_toks("national accounts"), ["national", "account"]);
        let mut raw = small_raw();
        raw.toc.push_str("\"        House price index\"\t\"hpi\"\t\"table\"\n\"        EU trade by member states\"\t\"trd\"\t\"table\"\n");
        let c = Catalog::from_raw(&raw);
        let r = c.rank_in(
            &texts(&["house price index EU member states"]),
            Scope::Europe,
        );
        let at = |id: &str| ids(&r).iter().position(|x| *x == id);
        assert_eq!(at("hpi"), Some(0), "{:?}", ids(&r));
        assert!(at("trd").is_none_or(|k| k > 0), "{:?}", ids(&r));
    }

    #[test]
    fn scope_is_europe_only_when_every_named_place_is() {
        let c = small();
        assert_eq!(
            c.scope("德国能源从来源到各部门"),
            (Scope::Europe, texts(&["德国"]))
        );
        assert_eq!(c.scope("欧盟各国可再生能源占比").0, Scope::Europe);
        assert_eq!(
            c.scope("马耳他人口").0,
            Scope::Europe,
            "Malta is European through the NUTS table"
        );
        assert_eq!(c.scope("中国和德国").0, Scope::Beyond);
        assert_eq!(
            c.scope("各国 65 岁以上人口比例").0,
            Scope::Beyond,
            "no place named"
        );
        assert_eq!(
            c.scope("世界人口").0,
            Scope::Beyond,
            "aggregates are not places"
        );
    }

    /// n39: a country of the World Bank's "Europe & Central Asia" outside the NUTS table (Belarus, Kazakhstan) is beyond
    /// Europe, so a Eurostat table that lists it in its geo with no recent rows no longer answers the question; a NUTS
    /// country stays European whatever its World Bank region (France in it, Malta not).
    #[test]
    fn a_country_outside_the_nuts_table_is_beyond_europe() {
        let mut raw = small_raw();
        for (c, id, zh) in [("BY", "BLR", "白俄罗斯"), ("KZ", "KAZ", "哈萨克斯坦")] {
            raw.wb_countries[1].as_array_mut().unwrap().push(
                json!({"id": id, "iso2Code": c, "name": format!("Land {c}"), "region": {"value": "Europe & Central Asia"}}),
            );
            raw.wb_countries_zh[1]
                .as_array_mut()
                .unwrap()
                .push(json!({"iso2Code": c, "name": zh}));
        }
        let c = Catalog::from_raw(&raw);
        assert_eq!(c.scope("白俄罗斯和德国的人口变化").0, Scope::Beyond);
        assert_eq!(c.scope("哈萨克斯坦人口").0, Scope::Beyond);
        assert_eq!(c.scope("法国和德国的人口变化").0, Scope::Europe);
        assert_eq!(c.scope("马耳他和法国人口").0, Scope::Europe);
    }

    /// The five questions of review seg3-l5geo-v1: a place name read across a word boundary must not decide the scope.
    #[test]
    fn a_name_inside_another_word_does_not_decide_the_scope() {
        let c = small();
        assert_eq!(
            c.scope("北海地区的海上风电装机容量"),
            (Scope::Europe, texts(&["北海"]))
        );
        assert_eq!(
            c.scope("沿海地区人口密度最高的欧盟国家"),
            (Scope::Europe, texts(&["欧盟"]))
        );
        assert_eq!(
            c.scope("德国增加纳税人的比例"),
            (Scope::Europe, texts(&["德国"]))
        );
        assert_eq!(
            c.scope("欧盟对发展中国家的援助"),
            (Scope::Europe, texts(&["欧盟"]))
        );
        assert_eq!(
            c.scope("哪些国家的可再生能源占比最高"),
            (Scope::Beyond, vec![]),
            "no place named means the world"
        );
    }

    #[test]
    fn each_not_place_word_swallows_the_name_it_holds() {
        let c = small();
        let cases: [(&str, Scope, &[&str]); 11] = [
            ("欧盟对发展中国家的援助", Scope::Europe, &["欧盟"]),
            ("中国家庭的储蓄率", Scope::Beyond, &["中国"]),
            ("法国沿海地区的房价", Scope::Europe, &["法国"]),
            ("德国增加纳税人的比例", Scope::Europe, &["德国"]),
            ("德国增加纳入医保的药品", Scope::Europe, &["德国"]),
            ("撒哈拉以南非洲的人口增长", Scope::Beyond, &[]),
            ("法国在印度洋的领地", Scope::Europe, &["法国"]),
            ("纽芬兰的渔业产量", Scope::Beyond, &[]),
            ("法国有关岛屿的旅游收入", Scope::Europe, &["法国"]),
            ("欧洲小国的人均收入", Scope::Europe, &["欧洲"]),
            ("北海道人口", Scope::Beyond, &[]),
        ];
        for (q, scope, places) in cases {
            assert_eq!(c.scope(q), (scope, texts(places)), "{q}");
        }
        assert_eq!(
            c.scope("南非和印度的电价").0,
            Scope::Beyond,
            "the names themselves still count"
        );
        assert_eq!(c.scope("关岛和芬兰").1, texts(&["关岛", "芬兰"]));
    }

    /// Review seg3-l5geo-v2: the 中 of an "among" frame must not start 中国.
    #[test]
    fn an_among_frame_keeps_its_zhong() {
        let c = small();
        let cases: [(&str, Scope, &[&str]); 12] = [
            (
                "欧洲国家中国防开支占比最高的是哪国",
                Scope::Europe,
                &["欧洲"],
            ),
            ("欧盟成员国中国内生产总值最高的", Scope::Europe, &["欧盟"]),
            ("欧盟国家中国际旅客最多的", Scope::Europe, &["欧盟"]),
            ("欧元区中国债收益率", Scope::Europe, &["欧元区"]),
            ("欧盟国家中国民收入最高", Scope::Europe, &["欧盟"]),
            ("欧洲国家中国土面积最大", Scope::Europe, &["欧洲"]),
            ("欧洲各国中国有企业占比", Scope::Europe, &["欧洲"]),
            ("欧盟国家中国游客", Scope::Beyond, &["欧盟", "中国"]),
            ("其中国际贸易占比", Scope::Beyond, &[]),
            ("中国家庭的储蓄率", Scope::Beyond, &["中国"]),
            ("德国和中国国防开支", Scope::Beyond, &["德国", "中国"]),
            ("德国增加纳米材料投资", Scope::Europe, &["德国"]),
        ];
        for (q, scope, places) in cases {
            assert_eq!(c.scope(q), (scope, texts(places)), "{q}");
        }
    }

    #[test]
    fn a_level_below_a_country_without_regions_is_uncovered() {
        let c = small();
        let un = |p: &str, l: &str| {
            Some(Uncovered {
                place_zh: p.into(),
                level_zh: l.into(),
            })
        };
        assert_eq!(c.uncovered("中国各省房价"), un("中国", "各省"));
        assert_eq!(c.uncovered("美国各州失业率"), un("美国", "各州"));
        assert_eq!(c.uncovered("日本各城市人口"), un("日本", "各城市"));
        assert_eq!(c.uncovered("中国主要城市房价"), un("中国", "主要城市"));
        assert_eq!(
            c.uncovered("日本城市人口"),
            None,
            "urban population is a national figure"
        );
        assert_eq!(
            c.uncovered("中国城市化率"),
            None,
            "the urbanisation rate is a national figure"
        );
        assert_eq!(
            c.uncovered("美国城市人口占比"),
            None,
            "a share of the national population"
        );
        assert_eq!(
            c.uncovered("中国节省份额"),
            None,
            "省份 inside 节省份额 is no level"
        );
        assert_eq!(
            c.uncovered("中国省份和节省份额"),
            un("中国", "省份"),
            "a real 省份 still counts"
        );
        assert_eq!(
            c.uncovered("中国主要城市化指标"),
            None,
            "主要城市 inside 城市化 is no level"
        );
        assert_eq!(
            c.uncovered("德国和中国各省的电价"),
            un("中国", "各省"),
            "one uncovered country is enough"
        );
        assert_eq!(
            c.uncovered("德国各州人口"),
            None,
            "Germany has NUTS regions"
        );
        assert_eq!(
            c.uncovered("欧盟各城市空气质量"),
            None,
            "a region word is not a country"
        );
        assert_eq!(
            c.uncovered("中国人均碳排放"),
            None,
            "no level below the country"
        );
        assert_eq!(c.uncovered("各国城市人口"), None, "no country named");
        assert_eq!(
            c.uncovered("美国大选民调"),
            None,
            "a topic neither catalog has is left to the table pick"
        );
        let r = c.top5("中国各省房价", &texts(&["energy"]), false, None, None);
        assert!(r.uncovered.is_some() && r.candidates.is_empty());
    }

    #[test]
    fn regions_and_seas_inside_europe_are_europe() {
        let c = small();
        for q in [
            "地中海国家的旅游收入",
            "波罗的海沿岸的风电",
            "北欧国家税率",
            "巴尔干移民",
            "中东欧国家的工资",
            "欧洲联盟预算",
        ] {
            assert_eq!(c.scope(q).0, Scope::Europe, "{q}");
        }
        assert_eq!(
            c.scope("日本和北欧的老龄化").0,
            Scope::Beyond,
            "every named place must be European"
        );
    }

    #[test]
    fn a_place_matches_the_versioned_aggregates_of_its_code_and_no_region_below_it() {
        let toc = "\"title\"\t\"code\"\t\"type\"\n\"Database by themes\"\t\"data\"\t\"folder\"\n\
                   \"        Greenhouse gas emissions\"\t\"ghg_eu27\"\t\"table\"\n\
                   \"        Greenhouse gas emissions\"\t\"ghg_eu28\"\t\"table\"\n\
                   \"        Greenhouse gas emissions\"\t\"ghg_ea\"\t\"table\"\n\
                   \"        Greenhouse gas emissions\"\t\"ghg_nuts\"\t\"table\"\n";
        let metabase = "ghg_eu27\tgeo\tEU27_2020\nghg_eu27\tgeo\tAT\nghg_eu28\tgeo\tEU28\nghg_ea\tgeo\tEA20\nghg_nuts\tgeo\tDE1\n";
        let geo = "EU\tEuropean Union (EU6-1958, EU9-1973, EU27-2020)\r\nEU27_2020\tEuropean Union - 27 countries (from 2020)\r\n\
                   EU28\tEuropean Union - 28 countries (2013-2020)\r\nEA\tEuro area (EA11-1999, EA20-2023)\r\n\
                   EA20\tEuro area \u{2013} 20 countries (from 2023)\r\nDE\tGermany\r\nDE1\tBaden-W\u{fc}rttemberg\r\nAT\tAustria\r\n";
        let c = Catalog::from_raw(&Raw {
            toc: toc.into(),
            metabase: metabase.into(),
            cl: vec![("geo".into(), geo.into())],
            wb_indicators: json!([{}, []]),
            wb_countries: json!([{}, []]),
            wb_countries_zh: json!([{}, []]),
            nuts: "\u{feff}CNTR_CODE,NUTS_ID\r\nDE,DE1\r\n".into(),
        });
        let mut eu = ids(&c.rank_in(&texts(&["greenhouse gas European Union"]), Scope::Europe))
            .into_iter()
            .map(str::to_string)
            .collect::<Vec<_>>();
        eu.sort();
        assert_eq!(eu, ["ghg_eu27", "ghg_eu28"], "EU names EU27_2020 and EU28");
        assert_eq!(
            ids(&c.rank_in(&texts(&["greenhouse gas euro area"]), Scope::Europe)),
            ["ghg_ea"],
            "EA names EA20"
        );
        assert!(
            c.rank_in(&texts(&["greenhouse gas Germany"]), Scope::Europe)
                .is_empty(),
            "DE1 is a region of DE, not DE"
        );
    }

    #[test]
    fn a_place_version_is_the_code_and_digits_eu_v_or_an_except_code_and_never_a_not_allocated_capital_or_split_code(
    ) {
        for code in ["EU", "EU27_2020", "EU28", "EA20", "EU_V", "CN_X_HK"] {
            assert!(versioned_of(code, &code[..2]), "{code}");
        }
        for (code, own) in [
            ("DE_NAL", "DE"),
            ("DE_CAP", "DE"),
            ("RS_ME", "RS"),
            ("CN_X_H", "CN"),
            ("EU_", "EU"),
            ("EU_2020", "EU"),
            ("EU_VV", "EU"),
        ] {
            assert!(!versioned_of(code, own), "{code}");
        }
    }

    #[test]
    fn a_named_place_filters_tables_and_is_not_a_search_word() {
        let c = small();
        let r = c.rank_in(&texts(&["energy balance Germany"]), Scope::Europe);
        assert_eq!(
            ids(&r),
            ["nrg_bal", "EG.USE@2"],
            "nrg_src has no DE; the World Bank has Germany"
        );
        let r = c.rank_in(&texts(&["energy Kosovo"]), Scope::Europe);
        assert!(
            r.is_empty(),
            "no table lists XK, and a Eurostat-only place drops World Bank tables"
        );
    }

    #[test]
    fn beyond_drops_europe_only_tables_and_keeps_unknown() {
        let c = small();
        let all = ids(&c.rank_in(&texts(&["energy"]), Scope::Europe)).len();
        let r = c.rank_in(&texts(&["energy"]), Scope::Beyond);
        assert_eq!(all, 5);
        let mut got = ids(&r);
        got.sort();
        assert_eq!(got, ["EG.USE@2", "nrg_none", "nrg_world"]);
        assert_eq!(
            r.iter().find(|c| c.id == "nrg_world").unwrap().coverage,
            Coverage::World
        );
    }

    #[test]
    fn wb_units_registers_one_unit_per_indicator_from_the_closed_kinds() {
        let mut rows = lines(WB_UNITS);
        assert_eq!(
            rows.next(),
            Some("indicator\tname\tunit_code\tunit_label\tmeasure_kind\trule")
        );
        let mut seen = HashSet::new();
        for row in rows {
            let p: Vec<&str> = row.split('\t').collect();
            assert_eq!(p.len(), 6, "{row}");
            let (name, code) = (p[1].to_lowercase(), p[2]);
            assert!(seen.insert(p[0]), "{} twice", p[0]);
            assert!(
                p[4].is_empty() || WB_UNIT_KINDS.contains(&p[4]),
                "{row}: kind outside WB_UNIT_KINDS"
            );
            // A kind with no code is unused: the row gives no unit, and that chart stops at the page pack, named.
            assert!(
                !code.is_empty() || p[3].is_empty(),
                "{row}: a label with no code"
            );
            assert!(!p[5].is_empty(), "{row}: no rule");
            // "% of total population" only for a part of the whole population: not a subgroup's own population (a quintile).
            if code == "PC_POP" {
                let subgroup = [
                    "quintile", "decile", "bottom", "top", "poorest", "richest", "urban", "rural",
                    "female", "male",
                ]
                .iter()
                .any(|w| {
                    name.split(|c: char| !c.is_ascii_alphanumeric())
                        .any(|x| x == *w)
                });
                assert!(
                    name.ends_with("(% of total population)")
                        || (name.ends_with("(% of population)") && !subgroup),
                    "{row}: PC_POP on a name that is not of the total population"
                );
            }
            // A per-capita amount keeps its per inhabitant: no bare volume or mass code (a percentage change is fine).
            if name.contains("per capita") && !code.is_empty() {
                assert!(
                    code.contains("HAB") || code.starts_with("PC"),
                    "{row}: a per-capita name with a code that is not per inhabitant"
                );
            }
            // PC prints a level: never on a change or growth rate, nor on an amount of money ("% of" may sit inside its name).
            assert!(
                code != "PC" || (p[4] != "change" && !p[5].contains("money")),
                "{row}: PC on a change or a money amount"
            );
        }
        // The two World Bank bench measures (q4, q5): a per-capita amount and a part of the population; a quintile's coverage
        // is a plain percentage.
        let unit = |id: &str| wb_unit(id).map(|u| (u.code, u.kind));
        assert_eq!(
            unit("EN.GHG.CO2.PC.CE.AR5@2"),
            Some(("TCO2E_HAB".into(), Some("rate")))
        );
        assert_eq!(
            unit("SP.POP.65UP.TO.ZS"),
            Some(("PC_POP".into(), Some("share")))
        );
        // A part of a subgroup's own population ("% of female population") is a plain percentage, not PC_POP: q5's two
        // companions.
        for id in ["SP.POP.65UP.FE.ZS", "SP.POP.65UP.MA.ZS@2"] {
            assert_eq!(unit(id), Some(("PC".into(), Some("share"))), "{id}");
        }
        // A percentage change against a year its unit text names ("% change from 1990") takes that change's own code,
        // whose unit line prints the basis (unit-short-zh.tsv line_zh), never PC: s6's main and its three siblings.
        for id in [
            "EN.GHG.CH4.ZG.AR5",
            "EN.GHG.CO2.ZG.AR5",
            "EN.GHG.N2O.ZG.AR5",
            "EN.GHG.TOT.ZG.AR5@2",
        ] {
            assert_eq!(unit(id), Some(("PCH_1990".into(), Some("change"))), "{id}");
        }
        // A percentage change or growth rate whose unit text states no basis the registry reads stays codeless: PC would
        // print it as a level.
        for id in [
            "FM.AST.CGOV.ZG.M3",
            "FM.AST.DOMO.ZG.M3",
            "FM.AST.PRVT.ZG.M3",
            "SI.SPR.PC40.ZG",
            "SI.SPR.PCAP.ZG",
        ] {
            assert_eq!(unit(id), None, "{id}");
        }
        // A quintile's coverage: a plain percentage too, never PC_POP (the quintile is not the total population).
        assert_eq!(
            unit("per_sa_allsa.cov_q1_tot@2"),
            Some(("PC".into(), Some("share")))
        );
        // "% of" inside the name but a money unit in its trailing parenthesis: dollars a day, never PC.
        assert_eq!(unit("SI.SPR.PC40@2"), None);
        assert_eq!(unit("ER.H2O.INTR.PC@2"), None);
        assert_eq!(unit("NO.SUCH.INDICATOR@2"), None);
    }

    #[test]
    fn a_table_s_freqs_and_spans_come_from_its_metabase_time_codes() {
        for (code, freq) in [
            ("2024", Some("A")),
            ("2024S1", Some("S")),
            ("2024Q1", Some("Q")),
            ("2024M08", Some("M")),
            ("2024W05", Some("W")),
            ("2024M08D01", Some("D")),
            ("LTAA", None),
            ("2024M8", None),
            ("2024Q", None),
            ("20245", None),
        ] {
            assert_eq!(time_freq(code), freq, "{code}");
        }
        // The metabase lists the newest first; first and last are the span, annual first, an unknown form left out.
        let toc = "\"title\"\t\"code\"\t\"type\"\n\"Database by themes\"\t\"data\"\t\"folder\"\n\
                   \"    Energy\"\t\"nrg\"\t\"folder\"\n\
                   \"        Monthly electricity\"\t\"nrg_m\"\t\"table\"\n";
        let metabase =
            "nrg_m\tgeo\tDE\nnrg_m\ttime\t2026M08\nnrg_m\ttime\t2025\nnrg_m\ttime\t2008M01\n\
                        nrg_m\ttime\tLTAA\nnrg_m\ttime\t2024\nnrg_m\ttime\t2019M03\n";
        let c = Catalog::from_raw(&Raw {
            toc: toc.into(),
            metabase: metabase.into(),
            cl: vec![("geo".into(), "DE\tGermany\r\n".into())],
            wb_indicators: json!([{}, []]),
            wb_countries: json!([{}, []]),
            wb_countries_zh: json!([{}, []]),
            nuts: "\u{feff}CNTR_CODE,NUTS_ID\r\n".into(),
        });
        let t = c.table("nrg_m").unwrap();
        let span = |f: &str, a: &str, b: &str| (f.to_string(), a.to_string(), b.to_string());
        assert_eq!(
            t.freqs,
            [span("A", "2024", "2025"), span("M", "2008M01", "2026M08")]
        );
        assert_eq!(t.freq(), Ok("A"));
        assert_eq!(t.dims.len(), 1, "time is no dimension of the fill");
        let monthly = TableMeta {
            freqs: vec![span("M", "2008M01", "2026M08")],
            ..t.clone()
        };
        assert_eq!(monthly.freq(), Ok("M"));
        let none = TableMeta {
            freqs: Vec::new(),
            ..t.clone()
        };
        assert_eq!(none.freq(), Ok("A"), "no time code asks A, as before");
        let two = TableMeta {
            freqs: vec![
                span("Q", "2008Q1", "2026Q2"),
                span("M", "2008M01", "2026M08"),
            ],
            ..t
        };
        assert!(two.freq().is_err());
    }

    #[test]
    fn a_partner_dimension_keeps_a_europe_table_for_the_country_the_question_names() {
        let toc = "\"title\"\t\"code\"\t\"type\"\n\"Database by themes\"\t\"data\"\t\"folder\"\n\
                   \"    Trade\"\t\"ext\"\t\"folder\"\n\
                   \"        Extra-EU trade by partner\"\t\"ext_partner\"\t\"table\"\n\
                   \"        Extra-EU trade by unit\"\t\"ext_unit\"\t\"table\"\n";
        let metabase = "ext_partner\tgeo\tEU27_2020\next_partner\tpartner\tCN_X_HK\next_partner\tpartner\tUS\n\
                        ext_unit\tgeo\tEU27_2020\next_unit\tunit\tMT\n";
        let c = Catalog::from_raw(&Raw {
            toc: toc.into(),
            metabase: metabase.into(),
            cl: vec![
                ("geo".into(), "EU27_2020\tEuropean Union - 27 countries (from 2020)\r\nEU\tEuropean Union\r\nCN\tChina\r\nMT\tMalta\r\n".into()),
                ("partner".into(), "CN_X_HK\tChina except Hong Kong\r\nUS\tLand US\r\n".into()),
                ("unit".into(), "MT\tMillion tonnes\r\n".into()),
            ],
            wb_indicators: json!([{}, []]),
            wb_countries: json!([{}, [
                {"id": "CHN", "iso2Code": "CN", "name": "China", "region": {"value": "East Asia & Pacific"}},
                {"id": "MLT", "iso2Code": "MT", "name": "Malta", "region": {"value": "Middle East & North Africa"}},
                {"id": "USA", "iso2Code": "US", "name": "Land US", "region": {"value": "North America"}}
            ]]),
            wb_countries_zh: json!([{}, [{"iso2Code": "CN", "name": "中国"}, {"iso2Code": "MT", "name": "马耳他"}]]),
            nuts: "\u{feff}CNTR_CODE,NUTS_ID\r\n".into(),
        });
        // Both tables cover the EU alone. A question naming China keeps the one whose partners hold China (CN_X_HK);
        // beyond Europe with no such country named, or with Malta named (MT is a unit there, no place), both are dropped.
        let r = c.rank("欧盟与中国的贸易", &texts(&["extra-EU trade"]));
        assert_eq!(
            (r.scope, ids(&r.candidates)),
            (Scope::Beyond, vec!["ext_partner"])
        );
        assert_eq!(r.candidates[0].coverage, Coverage::Europe);
        assert!(c
            .rank_in(&texts(&["extra-EU trade"]), Scope::Beyond)
            .is_empty());
        assert!(c
            .rank("欧盟与马耳他的贸易", &texts(&["extra-EU trade"]))
            .candidates
            .is_empty());
        // A place in the search text is found in a partner dimension too (Land US is a World Bank name only), never in a unit.
        assert_eq!(
            ids(&c
                .rank("欧盟与中国的贸易", &texts(&["trade China"]))
                .candidates),
            ["ext_partner"]
        );
        assert_eq!(
            ids(&c.rank_in(&texts(&["trade Land US"]), Scope::Europe)),
            ["ext_partner"]
        );
        assert!(c
            .rank_in(&texts(&["trade Malta"]), Scope::Europe)
            .is_empty());
        // The fetch parameters get the same members with the country each stands for; a unit MT is no place.
        let pair = |c: &str, i: &str| (c.to_string(), i.to_string());
        assert_eq!(
            c.table("ext_partner").unwrap().place_members,
            [(
                "partner".to_string(),
                vec![pair("CN_X_HK", "CN"), pair("US", "US")]
            )]
        );
        assert!(c.table("ext_unit").unwrap().place_members.is_empty());
    }

    #[test]
    fn a_member_label_lifts_the_table_that_uses_it() {
        let c = small();
        let r = c.rank_in(&texts(&["energy balance solar"]), Scope::Europe);
        assert_eq!(
            ids(&r)[..2],
            ["nrg_src", "nrg_bal"],
            "same title; only nrg_src has the SOL member"
        );
        assert!(r[0].v > 0.0 && r[1].v == 0.0);
        let one = c.rank_in(&texts(&["solar"]), Scope::Europe);
        let two = c.rank_in(&texts(&["solar", "solar"]), Scope::Europe);
        assert_eq!(
            two[0].v,
            2.0 * one[0].v,
            "texts add up before they are combined"
        );
    }

    #[test]
    fn a_table_note_adds_its_words_to_that_table_s_text_and_no_note_changes_nothing() {
        let raw = small_raw();
        let plain = Catalog::with_notes(&raw, &[]);
        let note = |id: &str| TableNote {
            id: id.into(),
            words: "energy supply by source".into(),
        };
        let noted = Catalog::with_notes(&raw, &[note("nrg_src")]);
        let q = texts(&["supply by source"]);
        let before = plain.rank_in(&q, Scope::Europe);
        assert!(
            before.iter().all(|c| c.s == 0.0),
            "no title or folder holds the words"
        );
        let after = noted.rank_in(&q, Scope::Europe);
        assert_eq!(ids(&after)[0], "nrg_src");
        assert!(after[0].s > 0.0 && after[1..].iter().all(|c| c.s == 0.0));
        // A note for a table the catalogue does not list, and the registered notes (none for these tables), leave every
        // ranking as with no notes, scores included.
        let absent = Catalog::with_notes(&raw, &[note("nrg_absent")]);
        let registered = Catalog::from_raw(&raw);
        for words in [
            "energy balance solar",
            "supply by source",
            "energy",
            "France energy prices",
        ] {
            for scope in [Scope::Europe, Scope::Beyond] {
                let want = serde_json::to_value(plain.rank_in(&texts(&[words]), scope)).unwrap();
                for c in [&absent, &registered] {
                    assert_eq!(
                        serde_json::to_value(c.rank_in(&texts(&[words]), scope)).unwrap(),
                        want,
                        "{words}"
                    );
                }
            }
        }
    }

    /// R1 c/d/f: a table's short quantity name as next_visual measure_family and words.short_measure match a family: its
    /// own id listed ("SP.POP.TOTL", "@2" left off) before a prefix ending in "_" or "." (q5's "SP.POP.65UP."), q3's
    /// nrg_bal_peh electricity_mix's by its id though energy_balance's "nrg_bal_" holds it too; a listed id that is no such
    /// prefix holds only itself (q6's migr_asyappctza is asylum's by its own listed id, not by "migr_asy"); every family's own listed ids name it.
    #[test]
    fn a_tables_short_quantity_name_is_its_closest_familys_name() {
        for (id, want) in [
            ("SP.POP.65UP.TO.ZS@2", Some("老年人口")),
            ("migr_asy", Some("庇护申请")),
            ("migr_asyappctza", Some("庇护申请")),
            ("migr_asydcfsta", None),
            ("SP.POP.TOTL@2", Some("人口")),
            ("SP.POP.TOTL.FE.IN@2", None),
            ("nrg_bal_peh", Some("发电结构")),
            ("nrg_bal_c", Some("能源来源与去向")),
            ("EG.ELC.RNEW.ZS@2", Some("可再生能源占比")),
            ("EG.ELC.ACCS.ZS@2", None),
            ("EG.ELC.COAL.ZS@2", Some("发电结构")),
            ("nrg_pc_204", Some("电价")),
            ("xyz_01", None),
        ] {
            assert_eq!(family_zh_of_table(id).as_deref(), want, "{id}");
        }
        for f in measure_families() {
            for id in &f.tables {
                assert!(family_zh_of_table(id).is_some(), "{id}");
                assert!(family_holds(&f.id, id), "{id}");
            }
        }
    }

    /// The shared batch of table ids (fixtures/measure_family/cases.json): the zh of each is the one next_visual
    /// measure_family's family and the leaves' words.short_measure give, each tested on the same file.
    #[test]
    fn the_short_name_of_each_shared_case_is_the_one_every_reader_gives() {
        let cases: serde_json::Value =
            serde_json::from_str(include_str!("../fixtures/measure_family/cases.json")).unwrap();
        for case in cases["cases"].as_array().unwrap() {
            let table = case["table"].as_str().unwrap();
            assert_eq!(
                family_zh_of_table(table).as_deref(),
                case["zh"].as_str(),
                "{case}"
            );
            let family = measure_families()
                .iter()
                .find(|f| Some(f.id.as_str()) == case["family"].as_str());
            assert_eq!(family.map(|f| f.zh.as_str()), case["zh"].as_str(), "{case}");
        }
    }

    #[test]
    fn measure_families_registers_each_family_once_and_each_word_in_one_family() {
        let families = measure_families();
        let file: serde_json::Value = serde_json::from_str(MEASURE_FAMILIES).unwrap();
        assert_eq!(families.len(), file["families"].as_array().unwrap().len());
        assert!(!families.is_empty());
        let ids: HashSet<&str> = families.iter().map(|f| f.id.as_str()).collect();
        assert_eq!(ids.len(), families.len(), "a family twice");
        let mut words: HashSet<Vec<char>> = HashSet::new();
        for f in families {
            assert!(
                !f.zh.is_empty()
                    && !f.words.is_empty()
                    && !toks(&f.en).is_empty()
                    && !f.tables.is_empty(),
                "{f:?}"
            );
            // The name is printed on a page that says a half cannot be answered: no number but from the data.
            assert!(!f.zh.chars().any(|c| c.is_ascii_digit()), "{f:?}");
            for w in &f.words {
                assert!(!measure_chars(w).is_empty(), "{f:?}: an empty word");
                assert!(words.insert(measure_chars(w)), "{f:?}: {w} in two families");
            }
            assert!(
                f.tables.iter().all(|t| !t.is_empty() && !t.contains('@')),
                "{f:?}"
            );
        }
    }

    /// A share's whole is its denominator, not a quantity asked (user 11-05 10:2x): 占 GDP 比重 reads no gdp, 占总人口比例
    /// no population, while the same words outside a share still ask (GDP 和 ... ; 总人口).
    #[test]
    fn a_share_s_whole_is_no_asked_quantity() {
        let ids = |q: &str| asked_zh(q).into_iter().map(|a| a.id).collect::<Vec<_>>();
        assert!(ids("各国研发支出占GDP比重的变化").is_empty());
        assert!(ids("欧盟各国研发支出占 GDP 的百分比").is_empty());
        assert_eq!(ids("各国65岁以上人口占总人口比例"), ["pop65"]);
        assert_eq!(ids("各国GDP和老年人口占总人口的比重"), ["pop65", "gdp"]);
        assert_eq!(ids("各国总人口的变化"), ["population"]);
        // an opening word with no closing word near it blanks nothing
        assert_eq!(ids("各国碳排放占了多少，和GDP"), ["co2", "gdp"]);
        // with no closing word the whole runs to the clause end (user 11-07 ⑦): 占 GDP's GDP is the whole, the numerator
        // alone is asked; a quantity after the clause still asks; 占领 opens no whole
        assert!(ids("德国、中国 2024 年经常账户余额占 GDP，谁顺差最大？")
            .iter()
            .all(|id| id != "gdp"));
        assert_eq!(ids("各国研发支出占 GDP，和总人口"), ["population"]);
        assert_eq!(ids("占领区总人口的变化"), ["population"]);
        // GDP the question asks for is still checked (user 11-08 item 4): the numerator of a share, the quantity ranked,
        // a quantity after a whole that ends at the clause
        assert_eq!(ids("各国GDP占世界比重"), ["gdp"]);
        assert_eq!(ids("各国 GDP 占世界的比重，谁最高？"), ["gdp"]);
        assert_eq!(ids("东盟各国GDP谁最高"), ["gdp"]);
        assert_eq!(ids("2023年各国GDP的高低排名"), ["gdp"]);
        assert_eq!(ids("各国研发支出占 GDP，GDP 谁最高？"), ["gdp"]);
        // a sentence's end mark ends the whole too (review 11-08): the GDP after it is asked
        assert_eq!(ids("研发占GDP多少？谁GDP最高"), ["gdp"]);
        assert_eq!(ids("研发占GDP多少。GDP谁最高"), ["gdp"]);
        // 占比 is a share said whole, and a joining word ends a whole: the quantity asked after it stays asked (review 11-05)
        assert_eq!(
            ids("可再生能源占比和人均GDP的比重"),
            ["renewable_share", "gdp_pc"]
        );
        assert_eq!(
            ids("各国可再生能源占比，以及煤炭发电份额"),
            ["renewable_share", "electricity_mix"]
        );
        // the asked list is in the families' order, not the question's
        assert_eq!(
            ids("人均GDP和可再生能源占比的关系"),
            ["renewable_share", "gdp_pc"]
        );
    }

    /// Each dev question asks for one quantity, the DE question for two, and words that only narrow (a big-population
    /// filter) or name a dimension (origin countries) ask for none.
    /// A lone 人口 asks for population; inside a phrase that names another quantity (人口密度, 农村人口 ...) it does not, and
    /// that phrase's own family is still read (owner 11-16 08:4x item 2: 农村人口数不算人口).
    #[test]
    fn a_lone_population_word_is_population_and_a_phrase_around_it_is_not() {
        let ids = |q: &str| asked_zh(q).into_iter().map(|a| a.id).collect::<Vec<_>>();
        let has = |q: &str| ids(q).iter().any(|i| i == "population");
        for q in [
            "东盟各国的人口",
            "印度和中国的人口分别是多少",
            "人口和人均GDP哪个国家最高",
            "日本人口这十年怎么变",
            "欧盟各国人口排名",
        ] {
            assert!(has(q), "should read population: {q} -> {:?}", ids(q));
        }
        for q in [
            "哪国人口密度最高",
            "农村人口数最多的是哪国",
            "城镇人口占比最高的国家",
            "劳动人口占比",
            "日本人口老龄化有多严重",
            "老年人口占比最高的欧盟国家",
            "城市人口比例变化",
            "人口超过一亿的国家里谁最富",
            "人口大国的人均碳排放",
            "65岁及以上人口占比",
            "能用上电的人口比例各怎么变",
            "在农业就业的人口比例",
        ] {
            assert!(!has(q), "should not read population: {q} -> {:?}", ids(q));
        }
        // the phrase's own family is still read
        assert!(ids("日本人口老龄化有多严重").contains(&"pop65".to_string()));
        assert!(ids("老年人口占比最高的欧盟国家").contains(&"pop65".to_string()));
        assert!(ids("城镇人口占比最高的国家").contains(&"urban_share".to_string()));
        // a lone 人口 beside a phrase: both read
        assert!(
            has("人口和人口密度都最高的国家"),
            "{:?}",
            ids("人口和人口密度都最高的国家")
        );
    }

    #[test]
    fn asked_zh_reads_the_quantities_of_the_dev_questions() {
        let ids = |q: &str| asked_zh(q).into_iter().map(|a| a.id).collect::<Vec<_>>();
        for (q, want) in [
            ("欧盟各国可再生能源占比", vec!["renewable_share"]),
            ("德国能源从来源到各部门", vec!["energy_balance"]),
            ("欧盟各国发电结构", vec!["electricity_mix"]),
            ("人口大国 × 年份的人均碳排放", vec!["co2"]),
            ("各国 65 岁以上人口比例十年变化", vec!["pop65"]),
            ("欧盟庇护申请的来源国", vec!["asylum"]),
            (
                "德国能源转型：2023 年德国的一次能源从哪里来、最终用在哪里？请用桑基图展示一次能源到终端用途的流向，并用世界地图标出德国进口化石能源的主要来源国。",
                vec!["energy_balance", "energy_imports"],
            ),
            ("人均GDP和可再生能源占比的关系", vec!["renewable_share", "gdp_pc"]),
            ("人均 gdp 与 GDP", vec!["gdp_pc", "gdp"]),
            // imports said alone are all goods and services, not energy (a page said the energy half went unanswered)
            ("香港、新加坡、韩国、日本、中国、泰国 2023 年进口占 GDP 的比重，前三是哪些？", vec![]),
            ("各国天然气进口来源", vec!["energy_imports"]),
            // the household electricity price and the installed generating capacity (the I6 tables nrg_pc_204, nrg_inf_epcrw)
            ("欧盟各国居民电价", vec!["electricity_price"]),
            ("德国和法国的电价与碳排放", vec!["co2", "electricity_price"]),
            ("欧盟各国风电装机容量", vec!["installed_capacity"]),
            ("今天天气如何", vec![]),
        ] {
            assert_eq!(ids(q), want, "{q}");
        }
        let a = &asked_zh("人均GDP和可再生能源占比的关系")[1];
        assert_eq!(a.zh, "人均GDP");
        assert!(a.holds("nama_10_pc") && a.holds("NY.GDP.PCAP.CD@2") && !a.holds("nama_10_gdp"));
    }

    /// The chosen table's reviewed name said whole in the question is one quantity: a family word inside it is no second
    /// one (a Eurostat ratio over energy imports; a World Bank count of people 65 and over, whose name holds 人口总数), a
    /// family the table holds stays, a quantity asked outside the name stays, and a table with no name, or a name the
    /// question does not say whole, leaves asked_zh's ids.
    #[test]
    fn a_family_word_inside_the_chosen_tables_name_is_no_second_quantity() {
        let ids = |q: &str| asked_zh(q).into_iter().map(|a| a.id).collect::<Vec<_>>();
        let q = "德国、法国、意大利二十年来的能源进口依存度";
        assert_eq!(ids(q), ["energy_imports"]);
        assert!(asked_beside_table(q, "nrg_ind_id", Some("能源进口依存度")).is_empty());
        assert_eq!(
            asked_beside_table(q, "nrg_ind_id", None),
            ["energy_imports"]
        );
        assert_eq!(
            asked_beside_table(
                "能源进口依存度和人均GDP",
                "nrg_ind_id",
                Some("能源进口依存度")
            ),
            ["gdp_pc"]
        );
        let q = "各国 65岁和65岁以上的人口总数";
        assert_eq!(ids(q), ["pop65", "population"]);
        assert_eq!(
            asked_beside_table(q, "SP.POP.65UP.TO@2", Some("65岁和65岁以上的人口总数")),
            ["pop65"]
        );
        assert_eq!(
            asked_beside_table(
                q,
                "SP.POP.65UP.TO@2",
                Some("65 岁和 65 岁以上女性人口（占女性人口的百分比）")
            ),
            ["pop65", "population"]
        );
        // the name up to its edition note is what the question says; the family the table holds stays
        assert_eq!(
            asked_beside_table("德国天然气进口", "nrg_ti_gas", Some("天然气进口（年度）")),
            ["energy_imports"]
        );
        // a World Bank growth rate with no reviewed name (dev round 15 n28: 人口增长率 printed "also asks about population,
        // this half cannot be answered"): the population family holds the growth table, so its 人口增长 is the table's own
        // quantity; a quantity asked beside it stays, and the total's table still holds population
        let q = "日本、韩国、意大利、尼日尔 2024 年的人口增长率各是多少？";
        assert_eq!(ids(q), ["population"]);
        assert_eq!(asked_beside_table(q, "SP.POP.GROW@2", None), ["population"]);
        assert!(asked_zh(q).iter().all(|a| a.holds("SP.POP.GROW@2")));
        let q = "日本、韩国 2024 年的人口增长率和人均GDP";
        let both = asked_beside_table(q, "SP.POP.GROW@2", None);
        assert!(
            both.contains(&"population".to_string()) && both.contains(&"gdp_pc".to_string()),
            "{both:?}"
        );
        assert!(asked_zh(q)
            .iter()
            .any(|a| a.id == "gdp_pc" && !a.holds("SP.POP.GROW@2")));
        assert!(asked_zh("各国总人口")
            .iter()
            .all(|a| a.holds("SP.POP.TOTL@2") && !a.holds("SP.POP.65UP.TO@2")));
    }

    fn cand(id: &str, score: f64) -> Candidate {
        Candidate {
            id: id.into(),
            title: id.into(),
            score,
            s: score,
            v: 0.0,
            coverage: Coverage::Europe,
            twin_of: None,
        }
    }

    /// Review list 11-15 (选表, dev round 15 n4, n33, n41): a World Bank national estimate in the first five is offered as
    /// its harmonised series when the ranking holds that series, in the estimate's place and scores; a series already
    /// offered takes no second place (the next ranked table fills it, never the estimate it stood for); no swap when the
    /// series is not ranked, or when the estimate proves the answer and the series does not; an id with no NE part stays.
    #[test]
    fn a_world_bank_national_estimate_is_offered_as_its_harmonised_series() {
        assert_eq!(
            wb_harmonised("SL.UEM.1524.NE.ZS@2").as_deref(),
            Some("SL.UEM.1524.ZS@2")
        );
        assert_eq!(
            wb_harmonised("SL.TLF.CACT.FM.NE.ZS@2").as_deref(),
            Some("SL.TLF.CACT.FM.ZS@2")
        );
        assert_eq!(wb_harmonised("SL.UEM.1524.ZS@2"), None);
        assert_eq!(
            wb_harmonised("NE.EXP.GNFS.ZS@2"),
            None,
            "an NE first part is the series' own (national accounts)"
        );
        assert_eq!(wb_harmonised("une_rt_a"), None);
        let c = small();
        let lit = ["SE.ADT.1524.LT.FE.ZS@2", "SE.ADT.1524.LT.ZS@2"];
        let five: Vec<Candidate> = lit
            .iter()
            .chain(&[
                "SL.UEM.1524.NE.ZS@2",
                "SL.UEM.1524.FE.NE.ZS@2",
                "SL.UEM.1524.ZS@2",
            ])
            .enumerate()
            .map(|(i, id)| cand(id, 2.0 - i as f64 / 10.0))
            .collect();
        let mut ranked = five.clone();
        ranked.extend([cand("SL.UEM.1524.FE.ZS@2", 1.0), cand("SP.POP.TOTL@2", 0.9)]);
        let got = c.source_swap(five.clone(), &ranked, |_| true);
        let ids: Vec<&str> = got.iter().map(|c| c.id.as_str()).collect();
        assert_eq!(
            ids,
            [
                lit[0],
                lit[1],
                "SL.UEM.1524.ZS@2",
                "SL.UEM.1524.FE.ZS@2",
                "SP.POP.TOTL@2"
            ]
        );
        let twin = got[2]
            .twin_of
            .as_ref()
            .expect("the series says what it stands for");
        assert_eq!(
            (twin.asked.as_str(), twin.used.as_str()),
            ("SL.UEM.1524.NE.ZS@2", "SL.UEM.1524.ZS@2")
        );
        assert_eq!(
            got[2].score, five[2].score,
            "the estimate's place and scores"
        );
        assert!(got[0].twin_of.is_none() && got[4].twin_of.is_none());
        // the series not ranked: the estimate stays
        let got = c.source_swap(five[..4].to_vec(), &five[..4], |_| true);
        assert_eq!(
            got.iter().map(|c| c.id.as_str()).collect::<Vec<_>>(),
            five[..4].iter().map(|c| c.id.as_str()).collect::<Vec<_>>()
        );
        // the estimate proves the asked places and years and the series does not: no swap
        let got = c.source_swap(five[..3].to_vec(), &ranked, |id| id.contains(".NE."));
        assert_eq!(got[2].id, "SL.UEM.1524.NE.ZS@2");
    }

    /// 11-15 (round 15's table-pick class): a Eurostat presentation table registered in presentation-sources.json is
    /// offered as its dataset, in its place, kept to its codes (keep: indic_de to the one code it holds; geo never kept);
    /// no swap when the dataset is not ranked, when the two have other dimensions, or when a dimension of the dataset
    /// holds none of the table's codes. The file parses, each presentation table once, never its own dataset.
    #[test]
    fn a_presentation_table_is_offered_as_its_dataset_at_its_codes() {
        let pairs = presentation_sources();
        assert!(pairs.len() > 600, "{}", pairs.len());
        let slims: BTreeSet<&str> = pairs.iter().map(|p| p.slim.as_str()).collect();
        assert_eq!(slims.len(), pairs.len(), "each presentation table once");
        assert!(pairs.iter().all(|p| p.slim != p.source && p.cells >= 3));
        assert!(pairs
            .iter()
            .any(|p| p.slim == "tps00028" && p.source == "demo_pjanind"));
        let with = |meta: &str| {
            let mut raw = small_raw();
            raw.toc.push_str("\"        Old-age share\"\t\"tps00028\"\t\"table\"\n\"        Population structure\"\t\"demo_pjanind\"\t\"table\"\n");
            raw.metabase.push_str(meta);
            Catalog::from_raw(&raw)
        };
        let both = "tps00028\tfreq\tA\ntps00028\tindic_de\tPC_Y65_MAX\ntps00028\tgeo\tDE\n\
                    demo_pjanind\tfreq\tA\ndemo_pjanind\tindic_de\tMEDAGEPOP\ndemo_pjanind\tindic_de\tPC_Y65_MAX\n\
                    demo_pjanind\tgeo\tDE\ndemo_pjanind\tgeo\tFR\n";
        let c = with(both);
        let five = vec![cand("nrg_bal", 2.0), cand("tps00028", 1.9)];
        let ranked = vec![five[0].clone(), five[1].clone(), cand("demo_pjanind", 0.5)];
        let got = c.source_swap(five.clone(), &ranked, |_| true);
        assert_eq!(
            got.iter().map(|c| c.id.as_str()).collect::<Vec<_>>(),
            ["nrg_bal", "demo_pjanind"]
        );
        let twin = got[1]
            .twin_of
            .as_ref()
            .expect("the dataset says what it stands for");
        assert_eq!(
            (twin.asked.as_str(), twin.used.as_str(), twin.found.as_str()),
            ("tps00028", "demo_pjanind", "data")
        );
        assert_eq!(
            twin.keep,
            [("indic_de".to_string(), vec!["PC_Y65_MAX".to_string()])]
        );
        assert_eq!(got[1].score, five[1].score, "the table's place and scores");
        // the dataset not ranked: the table stays
        assert_eq!(
            c.source_swap(five.clone(), &five, |_| true)[1].id,
            "tps00028"
        );
        // the table proves the answer and the dataset does not: no swap
        assert_eq!(
            c.source_swap(five.clone(), &ranked, |id| id == "tps00028")[1].id,
            "tps00028"
        );
        // other dimensions, or a dimension holding none of the table's codes: no swap
        let other = with(&both.replace(
            "demo_pjanind\tfreq\tA\n",
            "demo_pjanind\tfreq\tA\ndemo_pjanind\tsex\tT\n",
        ));
        assert_eq!(
            other.source_swap(five.clone(), &ranked, |_| true)[1].id,
            "tps00028"
        );
        let none = with(&both.replace("demo_pjanind\tindic_de\tPC_Y65_MAX\n", ""));
        assert_eq!(
            none.source_swap(five.clone(), &ranked, |_| true)[1].id,
            "tps00028"
        );
        // review 11-15: the whole dataset already offered later in the five is never displaced by its kept copy
        let both_offered = vec![cand("tps00028", 2.0), cand("demo_pjanind", 1.9)];
        let got = c.source_swap(both_offered.clone(), &both_offered, |_| true);
        assert_eq!(
            got.iter().map(|c| c.id.as_str()).collect::<Vec<_>>(),
            ["tps00028", "demo_pjanind"]
        );
        assert!(got.iter().all(|c| c.twin_of.is_none()));
        // review 11-15: a quarterly table's dataset that also holds years (fetched by year) is not offered for it
        let quarters = with(&format!(
            "{both}tps00028\ttime\t2024Q1\ndemo_pjanind\ttime\t2024\ndemo_pjanind\ttime\t2024Q1\n"
        ));
        assert_eq!(
            quarters.source_swap(five, &ranked, |_| true)[1].id,
            "tps00028"
        );
        // owner 11-16 08:4x item 4: tps00204 (births) is demo_gind under other indicator codes, kept to the dataset's codes
        let births = presentation_sources()
            .iter()
            .find(|p| p.slim == "tps00204")
            .expect("tps00204 is registered");
        assert_eq!(
            (
                births.source.as_str(),
                births.codes["indic_de"]["LBIRTH_NR"].as_str()
            ),
            ("demo_gind", "LBIRTH")
        );
        let mut raw = small_raw();
        raw.toc.push_str("\"        Live births\"\t\"tps00204\"\t\"table\"\n\"        Demographic balance\"\t\"demo_gind\"\t\"table\"\n");
        raw.metabase.push_str("tps00204\tfreq\tA\ntps00204\tindic_de\tLBIRTH_NR\ntps00204\tindic_de\tGBIRTHRT_THSP\ntps00204\tgeo\tDE\n\
                               demo_gind\tfreq\tA\ndemo_gind\tindic_de\tJAN\ndemo_gind\tindic_de\tLBIRTH\ndemo_gind\tindic_de\tGBIRTHRT\ndemo_gind\tgeo\tDE\n");
        let c = Catalog::from_raw(&raw);
        let five = vec![cand("nrg_bal", 2.0), cand("tps00204", 1.9)];
        let ranked = vec![five[0].clone(), five[1].clone(), cand("demo_gind", 0.5)];
        let got = c.source_swap(five, &ranked, |_| true);
        assert_eq!(got[1].id, "demo_gind");
        assert_eq!(
            got[1].twin_of.as_ref().unwrap().keep,
            [(
                "indic_de".to_string(),
                vec!["LBIRTH".to_string(), "GBIRTHRT".to_string()]
            )]
        );
    }

    fn asked_of(id: &str, tables: &[&str]) -> Asked {
        Asked {
            id: id.into(),
            zh: id.into(),
            tables: tables.iter().map(|t| t.to_string()).collect(),
            offered: Vec::new(),
        }
    }

    /// Two asked quantities, the first filling the first five: the second's best ranked table takes the fifth place and
    /// the one it displaces moves down. One asked quantity, or two already both in the first five, leave the order as it was.
    /// A table outside a family's prefixes holds it when its catalogue title names the family's English words, and not when
    /// a family with more of those words names the title too: asylum's summary tables, a CO2 table under another id, a
    /// per-capita GDP title (gdp_pc's, not gdp's), and titles naming another quantity or only part of the words.
    #[test]
    fn an_asked_quantity_is_held_by_a_title_naming_its_words() {
        let fam = |id: &str| {
            asked_zh(match id {
                "asylum" => "庇护申请",
                "co2" => "碳排放",
                "gdp" => "GDP",
                "gdp_pc" => "人均GDP",
                "population" => "总人口",
                _ => unreachable!(),
            })
            .remove(0)
        };
        let titled = |id: &str, title: &str| Candidate {
            title: title.into(),
            ..cand(id, 1.0)
        };
        let (asylum, co2, gdp, gdp_pc, population) = (
            fam("asylum"),
            fam("co2"),
            fam("gdp"),
            fam("gdp_pc"),
            fam("population"),
        );
        assert_eq!(
            (asylum.id.as_str(), gdp_pc.id.as_str()),
            ("asylum", "gdp_pc")
        );
        assert!(asylum.holds_candidate(&titled(
            "tps00191",
            "Asylum applicants by type - annual aggregated data"
        )));
        assert!(
            asylum.holds_candidate(&titled("migr_asyappctza", "migr_asyappctza")),
            "a prefix still holds"
        );
        assert!(co2.holds_candidate(&titled("XYZ.CO2", "Carbon dioxide emissions by sector")));
        let per_capita = titled("tec00114", "Gross domestic product per capita in PPS");
        assert!(gdp_pc.holds_candidate(&per_capita) && !gdp.holds_candidate(&per_capita));
        assert!(gdp.holds_candidate(&titled(
            "tec00001",
            "Gross domestic product at market prices"
        )));
        assert!(!asylum.holds_candidate(&titled("tps00001", "Population on 1 January")));
        assert!(
            !population.holds_candidate(&titled("tps00001", "Population on 1 January")),
            "total is not in the title"
        );
        assert!(
            !co2.holds_candidate(&titled("env_x", "Carbon footprint")),
            "part of the words"
        );
    }

    #[test]
    fn lift_asked_keeps_a_place_for_each_asked_quantity() {
        let c = small();
        let ranked: Vec<Candidate> = [
            "ren_a", "ren_b", "ren_c", "ren_d", "ren_e", "ren_f", "gdp_pc_a", "gdp_pc_b",
        ]
        .iter()
        .enumerate()
        .map(|(k, id)| cand(id, 10.0 - k as f64))
        .collect();
        let ren = asked_of("renewable_share", &["ren_"]);
        let gdp = asked_of("gdp_pc", &["gdp_pc_"]);
        let lifted = c.lift_asked(
            ranked.clone(),
            &[ren.clone(), gdp.clone()],
            Scope::Beyond,
            &[],
        );
        assert_eq!(
            ids(&lifted[..TOP]),
            ["ren_a", "ren_b", "ren_c", "ren_d", "gdp_pc_a"]
        );
        assert_eq!(ids(&lifted[TOP..]), ["ren_e", "ren_f", "gdp_pc_b"]);
        assert_eq!(
            ids(&c.lift_asked(
                ranked.clone(),
                std::slice::from_ref(&ren),
                Scope::Beyond,
                &[]
            )),
            ids(&ranked)
        );
        // one asked quantity none of the first five holds: its best ranked table takes the fifth place
        let alone = c.lift_asked(
            ranked.clone(),
            std::slice::from_ref(&gdp),
            Scope::Beyond,
            &[],
        );
        assert_eq!(
            ids(&alone[..TOP]),
            ["ren_a", "ren_b", "ren_c", "ren_d", "gdp_pc_a"]
        );
        assert_eq!(
            ids(&c.lift_asked(ranked.clone(), &[], Scope::Beyond, &[])),
            ids(&ranked),
            "none asked"
        );
        let both = c.lift_asked(
            ranked.clone(),
            &[ren.clone(), asked_of("x", &["ren_b"])],
            Scope::Beyond,
            &[],
        );
        assert_eq!(ids(&both), ids(&ranked));
        // The only table of an asked quantity in the first five is not the one displaced.
        let third = asked_of("third", &["ren_e"]);
        let kept = c.lift_asked(ranked.clone(), &[ren, third, gdp], Scope::Beyond, &[]);
        assert_eq!(
            ids(&kept[..TOP]),
            ["ren_a", "ren_b", "ren_c", "ren_e", "gdp_pc_a"]
        );
    }

    #[test]
    fn table_notes_registers_each_eurostat_table_once_with_words_that_hold_no_number() {
        let notes = table_notes();
        let file: serde_json::Value = serde_json::from_str(TABLE_NOTES).unwrap();
        assert_eq!(notes.len(), file["tables"].as_array().unwrap().len());
        assert!(!notes.is_empty());
        let tables: HashSet<&str> = notes.iter().map(|n| n.id.as_str()).collect();
        assert_eq!(tables.len(), notes.len(), "a table twice");
        for (n, entry) in notes.iter().zip(file["tables"].as_array().unwrap()) {
            assert_eq!(entry["id"], json!(n.id));
            let dims: Vec<&str> = entry["dims"]
                .as_array()
                .unwrap()
                .iter()
                .filter_map(|d| d.as_str())
                .collect();
            assert!(
                !dims.is_empty() && !dims.iter().any(|d| SKIP_DIMS.contains(d)),
                "{n:?}: {dims:?}"
            );
            assert!(!n.id.is_empty() && !n.id.ends_with("@2"), "{n:?}");
            assert!(!toks(&n.words).is_empty(), "{n:?}");
            assert!(!n.words.chars().any(|c| c.is_ascii_digit()), "{n:?}");
        }
    }

    /// The q6 pair as monthly-twins.json registers it (migr_asyappctzm monthly only, migr_asyappctza its annual twin with
    /// the same codes) among other asylum tables, and nrg_cb_pem, monthly only with no registered twin, beside tables that
    /// each differ from it in one way, for crafted pairs: nrg_pa_more (annual, two more geo codes), nrg_pa_op (annual, one
    /// more dimension), nrg_pa_few (annual, a geo code fewer), nrg_pq (quarterly) and nrg_pa_mix (annual and monthly).
    fn twins_catalog() -> Catalog {
        let toc = "\"title\"\t\"code\"\t\"type\"\n\"Database by themes\"\t\"data\"\t\"folder\"\n\
                   \"    Asylum\"\t\"migr\"\t\"folder\"\n\
                   \"        Asylum applicants by type, citizenship, age and sex - monthly data\"\t\"migr_asyappctzm\"\t\"table\"\n\
                   \"        Asylum applicants by type, citizenship, age and sex - annual aggregated data\"\t\"migr_asyappctza\"\t\"table\"\n\
                   \"        Asylum applicants considered to be unaccompanied minors\"\t\"migr_asyunaa\"\t\"table\"\n\
                   \"        First instance decisions on applications by citizenship\"\t\"migr_asydcfsta\"\t\"table\"\n\
                   \"        Beneficiaries of temporary protection at the end of the month by citizenship\"\t\"migr_asytpsm\"\t\"table\"\n\
                   \"        First permits by reason\"\t\"migr_resfirst\"\t\"table\"\n\
                   \"    Energy\"\t\"nrg\"\t\"folder\"\n\
                   \"        Net electricity generation by type of fuel - monthly data\"\t\"nrg_cb_pem\"\t\"table\"\n\
                   \"        Electricity generation by fuel and operator\"\t\"nrg_pa_op\"\t\"table\"\n\
                   \"        Electricity generation by fuel in Germany\"\t\"nrg_pa_few\"\t\"table\"\n\
                   \"        Electricity generation by fuel\"\t\"nrg_pa_more\"\t\"table\"\n\
                   \"        Electricity generation by fuel - quarterly data\"\t\"nrg_pq\"\t\"table\"\n\
                   \"        Electricity generation by fuel - annual and monthly data\"\t\"nrg_pa_mix\"\t\"table\"\n";
        let asylum: &[(&str, &[&str])] = &[
            ("age", &["TOTAL"]),
            ("applicant", &["ASY_APP"]),
            ("citizen", &["SY", "AF"]),
            ("geo", &["EU27_2020", "DE"]),
            ("sex", &["T"]),
            ("unit", &["PER"]),
        ];
        let power: &[(&str, &[&str])] = &[
            ("geo", &["DE", "FR"]),
            ("siec", &["TOTAL", "CF"]),
            ("unit", &["GWH"]),
        ];
        let monthly: &[(&str, &[&str])] = &[("time", &["2026M08", "2008M01"])];
        let annual: &[(&str, &[&str])] = &[("time", &["2025", "2008"])];
        let mut metabase = String::new();
        for (table, parts) in [
            ("migr_asyappctzm", vec![asylum, monthly]),
            ("migr_asyappctza", vec![asylum, annual]),
            (
                "migr_asyunaa",
                vec![&[("geo", &["EU27_2020"][..])][..], annual],
            ),
            (
                "migr_asydcfsta",
                vec![
                    &[("geo", &["EU27_2020"][..]), ("citizen", &["SY"][..])][..],
                    annual,
                ],
            ),
            (
                "migr_asytpsm",
                vec![&[("geo", &["EU27_2020"][..])][..], monthly],
            ),
            (
                "migr_resfirst",
                vec![&[("geo", &["EU27_2020"][..])][..], annual],
            ),
            (
                "nrg_cb_pem",
                vec![power, &[("time", &["2026M08", "2016M01"][..])][..]],
            ),
            (
                "nrg_pa_op",
                vec![power, &[("operator", &["TOTAL"][..])][..], annual],
            ),
            (
                "nrg_pa_few",
                vec![
                    &[
                        ("geo", &["DE"][..]),
                        ("siec", &["TOTAL", "CF"][..]),
                        ("unit", &["GWH"][..]),
                    ][..],
                    annual,
                ],
            ),
            (
                "nrg_pa_more",
                vec![
                    &[
                        ("geo", &["DE", "FR", "IT", "ES"][..]),
                        ("siec", &["TOTAL", "CF"][..]),
                        ("unit", &["GWH"][..]),
                    ][..],
                    annual,
                ],
            ),
            (
                "nrg_pq",
                vec![power, &[("time", &["2024Q1", "2024Q2"][..])][..]],
            ),
            (
                "nrg_pa_mix",
                vec![power, &[("time", &["2025", "2025M01"][..])][..]],
            ),
        ] {
            for (dim, codes) in parts.into_iter().flatten() {
                for code in *codes {
                    metabase.push_str(&format!("{table}\t{dim}\t{code}\n"));
                }
            }
        }
        Catalog::from_raw(&Raw {
            toc: toc.into(),
            metabase,
            cl: vec![
                ("geo".into(), "EU27_2020\tEuropean Union - 27 countries (from 2020)\r\nDE\tGermany\r\nFR\tFrance\r\nIT\tItaly\r\nES\tSpain\r\n".into()),
                ("citizen".into(), "SY\tSyria\r\nAF\tAfghanistan\r\n".into()),
                ("siec".into(), "TOTAL\tTotal\r\nCF\tCombustible fuels\r\n".into()),
                ("unit".into(), "PER\tPerson\r\nGWH\tGigawatt-hour\r\n".into()),
            ],
            wb_indicators: json!([{}, []]),
            wb_countries: json!([{}, []]),
            wb_countries_zh: json!([{}, []]),
            nuts: "\u{feff}CNTR_CODE,NUTS_ID\r\n".into(),
        })
    }

    #[test]
    fn a_monthly_only_table_is_offered_as_its_registered_annual_twin() {
        let c = twins_catalog();
        let q6 = "欧盟庇护申请的来源国";
        // The monthly table ranks first and its twin second: the twin takes the first place and its scores, once, and the
        // sixth table fills the five.
        let t = texts(&["asylum applicants citizenship monthly"]);
        let all = c.rank(q6, &t).candidates;
        assert_eq!(ids(&all)[..2], ["migr_asyappctzm", "migr_asyappctza"]);
        let r = c.top5(q6, &t, false, None, None);
        let want: Vec<&str> = std::iter::once("migr_asyappctza")
            .chain(ids(&all)[2..6].iter().copied())
            .collect();
        assert_eq!(ids(&r.candidates), want);
        let first = &r.candidates[0];
        assert_eq!(
            (first.score, first.s, first.v, first.title.as_str()),
            (all[0].score, all[0].s, all[0].v, all[1].title.as_str())
        );
        let twin = first
            .twin_of
            .as_ref()
            .expect("the twin says what it stands for");
        assert_eq!(
            (twin.asked.as_str(), twin.used.as_str(), twin.found.as_str()),
            ("migr_asyappctzm", "migr_asyappctza", "id")
        );
        // What the swap costs: the annual table ends at 2025, the monthly one at 2026M08, both in the record.
        assert_eq!(
            (twin.asked_end.as_str(), twin.used_end.as_str()),
            ("2026M08", "2025")
        );
        assert!(
            twin.why.contains("to 2026M08") && twin.why.contains("to 2025"),
            "{}",
            twin.why
        );
        assert!(r.candidates[1..].iter().all(|c| c.twin_of.is_none()));
        assert!(r.twins_refused.is_empty());
        // As the catalogue event records it: only the twin carries the new field.
        let j = serde_json::to_value(&r).unwrap();
        assert_eq!(j["candidates"][0]["twin_of"]["used"], "migr_asyappctza");
        assert_eq!(j["candidates"][0]["twin_of"]["asked_end"], "2026M08");
        assert_eq!(j["candidates"][0]["twin_of"]["used_end"], "2025");
        assert!(j["candidates"][1].get("twin_of").is_none());
        assert!(j.get("twins_refused").is_none());

        // The twin ranks above its monthly table: it keeps its own place and scores, and the monthly one is not offered.
        let t = texts(&["asylum applicants citizenship annual aggregated"]);
        let all = c.rank(q6, &t).candidates;
        assert_eq!(ids(&all)[..2], ["migr_asyappctza", "migr_asyappctzm"]);
        let r = c.top5(q6, &t, false, None, None);
        let want: Vec<&str> = std::iter::once("migr_asyappctza")
            .chain(ids(&all)[2..6].iter().copied())
            .collect();
        assert_eq!(ids(&r.candidates), want);
        assert_eq!(r.candidates[0].score, all[0].score);
        assert_eq!(
            r.candidates[0].twin_of.as_ref().map(|t| t.asked.as_str()),
            Some("migr_asyappctzm")
        );
    }

    #[test]
    fn a_question_asking_for_months_keeps_the_monthly_only_table() {
        let c = twins_catalog();
        let q6 = "2026 年 3 月欧盟庇护申请的来源国";
        for t in [
            texts(&["asylum applicants citizenship monthly"]),
            texts(&["asylum applicants citizenship annual aggregated"]),
        ] {
            let mut all = c.rank(q6, &t);
            assert!(ids(&all.candidates[..2]).contains(&"migr_asyappctzm"));
            // months: the five as ranked, the monthly table in its place, the pair recorded as not swapped
            let r = c.top5(q6, &t, true, None, None);
            all.candidates.truncate(TOP);
            assert_eq!(ids(&r.candidates), ids(&all.candidates));
            assert!(r.candidates.iter().all(|c| c.twin_of.is_none()));
            assert_eq!(r.twins_refused.len(), 1);
            let refused = &r.twins_refused[0];
            assert_eq!(
                (refused.monthly.as_str(), refused.annual.as_str()),
                ("migr_asyappctzm", "migr_asyappctza")
            );
            assert!(refused.why.contains("asks for months"), "{}", refused.why);
            // the same question and words without months: swapped
            let r = c.top5(q6, &t, false, None, None);
            assert_eq!(r.candidates[0].id, "migr_asyappctza");
            assert!(!ids(&r.candidates).contains(&"migr_asyappctzm"));
            assert!(r.twins_refused.is_empty());
        }
    }

    #[test]
    fn a_question_naming_a_year_past_the_annual_twin_keeps_the_monthly_only_table() {
        let c = twins_catalog();
        // migr_asyappctzm runs to 2026M08, its twin migr_asyappctza to 2025.
        let q6 = "2026 年欧盟庇护申请的来源国";
        for t in [
            texts(&["asylum applicants citizenship monthly"]),
            texts(&["asylum applicants citizenship annual aggregated"]),
        ] {
            let mut all = c.rank(q6, &t);
            assert!(ids(&all.candidates[..2]).contains(&"migr_asyappctzm"));
            all.candidates.truncate(TOP);
            // 2026, past the annual table's 2025: the five as ranked, the monthly table in its place, the pair recorded
            let r = c.top5(q6, &t, false, Some(2026), None);
            assert_eq!(ids(&r.candidates), ids(&all.candidates));
            assert!(r.candidates.iter().all(|c| c.twin_of.is_none()));
            assert_eq!(r.twins_refused.len(), 1);
            let refused = &r.twins_refused[0];
            assert_eq!(
                (refused.monthly.as_str(), refused.annual.as_str()),
                ("migr_asyappctzm", "migr_asyappctza")
            );
            assert!(
                refused.why.contains("names 2026")
                    && refused.why.contains("last year 2025")
                    && refused.why.contains("to 2026M08"),
                "{}",
                refused.why
            );
            // as the catalogue event records it
            let j = serde_json::to_value(&r).unwrap();
            assert_eq!(j["twins_refused"][0]["monthly"], "migr_asyappctzm");
            // months as well: refused once, for the months
            let r = c.top5(q6, &t, true, Some(2026), None);
            assert_eq!(ids(&r.candidates), ids(&all.candidates));
            assert_eq!(r.twins_refused.len(), 1);
            assert!(
                r.twins_refused[0].why.contains("asks for months"),
                "{}",
                r.twins_refused[0].why
            );
            // a year the annual table holds (its last one too), or no year named: swapped
            for year in [Some(2024), Some(2025), None] {
                let r = c.top5(q6, &t, false, year, None);
                assert_eq!(r.candidates[0].id, "migr_asyappctza", "{year:?}");
                assert_eq!(
                    r.candidates[0]
                        .twin_of
                        .as_ref()
                        .map(|t| t.used_end.as_str()),
                    Some("2025"),
                    "{year:?}"
                );
                assert!(!ids(&r.candidates).contains(&"migr_asyappctzm"), "{year:?}");
                assert!(r.twins_refused.is_empty(), "{year:?}");
            }
        }
    }

    #[test]
    fn a_monthly_only_table_with_no_registered_twin_ranks_as_before() {
        let c = twins_catalog();
        let q3 = "欧盟各国发电结构";
        let t = texts(&["net electricity generation fuel monthly"]);
        let mut all = c.rank(q3, &t);
        assert_eq!(all.candidates[0].id, "nrg_cb_pem");
        all.candidates.truncate(TOP);
        // the asked record's offered tables are the top five's (top5 fills them; rank alone offers none): nrg_cb_pem by its
        // prefix, the four annual ones by their titles ("Electricity generation by fuel ...")
        let got = c.top5(q3, &t, false, None, None);
        let want: Vec<String> = [
            "nrg_cb_pem",
            "nrg_pa_mix",
            "nrg_pa_more",
            "nrg_pa_few",
            "nrg_pa_op",
        ]
        .iter()
        .map(|s| s.to_string())
        .collect();
        assert_eq!(
            got.asked
                .iter()
                .map(|a| a.offered.clone())
                .collect::<Vec<_>>(),
            vec![want]
        );
        all.asked = got.asked.clone();
        assert_eq!(
            serde_json::to_value(got).unwrap(),
            serde_json::to_value(all).unwrap()
        );
    }

    /// The I6 tables sit among their neighbours in a toy catalogue (the catalogue itself holds all six; the families file
    /// names which hold what): a question asking for gas imports sees nrg_ti_gas among the top five, offered as the
    /// energy-imports quantity's table, whatever else the energy folder lists.
    #[test]
    fn a_gas_import_question_sees_the_gas_import_table_in_its_top_five() {
        let toc = "\"title\"\t\"code\"\t\"type\"\n\"Database by themes\"\t\"data\"\t\"folder\"\n\
                   \"    Energy\"\t\"nrg\"\t\"folder\"\n\
                   \"        Natural gas imports - annual data\"\t\"nrg_ti_gas\"\t\"table\"\n\
                   \"        Oil and petroleum products imports - annual data\"\t\"nrg_ti_oil\"\t\"table\"\n\
                   \"        Natural gas exports - annual data\"\t\"nrg_te_gas\"\t\"table\"\n\
                   \"        Energy imports dependency\"\t\"nrg_ind_id\"\t\"table\"\n\
                   \"        Electricity prices for household consumers - bi-annual data\"\t\"nrg_pc_204\"\t\"table\"\n\
                   \"        Renewables and wastes' electricity production capacities\"\t\"nrg_inf_epcrw\"\t\"table\"\n\
                   \"        Net electricity generation by type of fuel - monthly data\"\t\"nrg_cb_pem\"\t\"table\"\n";
        let geo: &[(&str, &[&str])] = &[("geo", &["EU27_2020", "DE"]), ("unit", &["MIO_M3"])];
        let annual: &[(&str, &[&str])] = &[("time", &["2024", "1990"])];
        let mut metabase = String::new();
        for table in [
            "nrg_ti_gas",
            "nrg_ti_oil",
            "nrg_te_gas",
            "nrg_ind_id",
            "nrg_pc_204",
            "nrg_inf_epcrw",
            "nrg_cb_pem",
        ] {
            for (dim, codes) in geo.iter().chain(annual) {
                for code in *codes {
                    metabase.push_str(&format!("{table}\t{dim}\t{code}\n"));
                }
            }
        }
        let geo_cl = "EU27_2020\tEuropean Union - 27 countries (from 2020)\r\nDE\tGermany\r\n";
        let unit_cl = "MIO_M3\tMillion cubic metres\r\n";
        let c = Catalog::from_raw(&Raw {
            toc: toc.into(),
            metabase,
            cl: vec![
                ("geo".into(), geo_cl.into()),
                ("unit".into(), unit_cl.into()),
            ],
            wb_indicators: json!([{}, []]),
            wb_countries: json!([{}, []]),
            wb_countries_zh: json!([{}, []]),
            nuts: "\u{feff}CNTR_CODE,NUTS_ID\r\n".into(),
        });
        let q = "欧盟各国天然气进口来源";
        let t = texts(&["natural gas imports"]);
        let got = c.top5(q, &t, false, None, None);
        assert!(
            ids(&got.candidates).contains(&"nrg_ti_gas"),
            "{:?}",
            ids(&got.candidates)
        );
        assert_eq!(got.asked.len(), 1);
        assert_eq!(got.asked[0].id, "energy_imports");
        assert!(got.asked[0].offered.iter().any(|id| id == "nrg_ti_gas"));
    }

    #[test]
    fn a_registered_twin_that_fails_a_check_in_this_catalogue_is_not_swapped() {
        let c = twins_catalog();
        let t = texts(&["net electricity generation fuel monthly"]);
        let ranked = c.rank("欧盟各国发电结构", &t).candidates;
        assert!(ids(&ranked[..TOP]).contains(&"nrg_cb_pem"));
        let pair = |annual: &str, dims: &[&str], extra: &[(&str, usize)], unit: &[&str]| Twin {
            monthly: "nrg_cb_pem".into(),
            annual: annual.into(),
            found: "id".into(),
            dims: dims.iter().map(|d| d.to_string()).collect(),
            extra_annual_codes: extra.iter().map(|(d, n)| (d.to_string(), *n)).collect(),
            unit: unit.iter().map(|u| u.to_string()).collect(),
        };
        let dims = ["geo", "siec", "unit"];
        // Every monthly code in the annual table, with no more extra codes than the file counts: swapped.
        let (got, refused) = c.twin_swap(
            ranked.clone(),
            &[pair("nrg_pa_more", &dims, &[("geo", 2)], &["GWH"])],
            false,
            None,
        );
        assert!(refused.is_empty(), "{refused:?}");
        assert_eq!(got.len(), TOP);
        assert!(!ids(&got).contains(&"nrg_cb_pem"));
        let twin: Vec<&Candidate> = got.iter().filter(|c| c.id == "nrg_pa_more").collect();
        assert_eq!(twin.len(), 1);
        assert_eq!(
            twin[0].twin_of.as_ref().map(|t| t.asked.as_str()),
            Some("nrg_cb_pem")
        );
        // Any check failing keeps the five as ranked, and says which.
        let not_monthly = Twin {
            monthly: "nrg_pa_more".into(),
            ..pair("nrg_pa_op", &dims, &[], &["GWH"])
        };
        for (twin, why) in [
            (
                pair("nrg_pa_more", &dims, &[("geo", 1)], &["GWH"]),
                "nrg_pa_more has 2 geo codes beyond those of nrg_cb_pem, the file counts 1",
            ),
            (
                pair("nrg_pa_op", &dims, &[], &["GWH"]),
                "the dimensions differ",
            ),
            (
                pair(
                    "nrg_pa_op",
                    &["geo", "operator", "siec", "unit"],
                    &[],
                    &["GWH"],
                ),
                "the dimensions differ",
            ),
            (
                pair("nrg_pa_few", &dims, &[], &["GWH"]),
                "nrg_pa_few lacks the geo code FR of nrg_cb_pem",
            ),
            (
                pair("nrg_pq", &dims, &[], &["GWH"]),
                "nrg_pq holds no annual data",
            ),
            (
                pair("nrg_pa_mix", &dims, &[], &["GWH"]),
                "nrg_pa_mix holds more than annual data",
            ),
            (
                pair("nrg_pa_more", &dims, &[("geo", 2)], &["TJ"]),
                "nrg_pa_more lacks the unit TJ",
            ),
            (
                pair("nrg_no_such", &dims, &[], &[]),
                "nrg_no_such is not among the tables",
            ),
            (not_monthly, "nrg_pa_more is not monthly only"),
        ] {
            let (got, refused) =
                c.twin_swap(ranked.clone(), std::slice::from_ref(&twin), false, None);
            assert_eq!(ids(&got), ids(&ranked[..TOP]), "{why}");
            assert!(got.iter().all(|c| c.twin_of.is_none()), "{why}");
            assert_eq!(refused.len(), 1, "{why}");
            assert!(refused[0].why.contains(why), "{} vs {why}", refused[0].why);
            assert_eq!(
                (refused[0].monthly.as_str(), refused[0].annual.as_str()),
                (twin.monthly.as_str(), twin.annual.as_str())
            );
        }
    }

    #[test]
    fn monthly_twins_registers_each_monthly_table_once_with_another_annual_one() {
        let twins = monthly_twins();
        let file: serde_json::Value = serde_json::from_str(MONTHLY_TWINS).unwrap();
        assert_eq!(twins.len(), file["pairs"].as_array().unwrap().len());
        assert!(!twins.is_empty());
        let monthly: HashSet<&str> = twins.iter().map(|t| t.monthly.as_str()).collect();
        let annual: HashSet<&str> = twins.iter().map(|t| t.annual.as_str()).collect();
        assert_eq!(monthly.len(), twins.len(), "a monthly table twice");
        assert_eq!(annual.len(), twins.len(), "an annual table twice");
        assert!(monthly.is_disjoint(&annual), "a table on both sides");
        for t in twins {
            assert!(
                ["id", "title", "id+title"].contains(&t.found.as_str()),
                "{t:?}"
            );
            assert!(
                !t.dims.is_empty() && !t.dims.iter().any(|d| d == "time"),
                "{t:?}"
            );
            assert!(
                t.extra_annual_codes.keys().all(|d| t.dims.contains(d)),
                "{t:?}"
            );
            assert_eq!(
                t.unit.is_empty(),
                !t.dims.iter().any(|d| d == "unit"),
                "{t:?}"
            );
            assert!(
                !t.monthly.ends_with("@2") && !t.annual.ends_with("@2"),
                "{t:?}"
            );
        }
    }

    const ORIG: [(&str, &str); 8] = [
        ("q1", "欧盟各国可再生能源占比"),
        ("q2", "德国能源从来源到各部门"),
        ("q3", "欧盟各国发电结构"),
        ("q4", "人口大国各年份的人均碳排放"),
        ("q5", "各国 65 岁以上人口比例十年变化"),
        ("q6", "欧盟庇护申请的来源国"),
        ("u1", "中国各省房价"),
        ("u2", "美国大选民调"),
    ];

    fn rank_of(c: &[Candidate], targets: &[serde_json::Value]) -> serde_json::Value {
        let t: Vec<&str> = targets.iter().filter_map(|t| t.as_str()).collect();
        c.iter()
            .position(|c| t.contains(&c.id.split('@').next().unwrap()))
            .map(|n| json!(n + 1))
            .unwrap_or(serde_json::Value::Null)
    }

    /// Replays the Python prototype (v5geo/out-v5geo.json): scopes, coverage counts, 24 phrasings (L5-none and
    /// L5geo ranks and top 5), and the stand-in A and B-sum rows of the 6 questions and the 2 it cannot answer.
    /// L5GEO_DIR=<registry>/l5geo/catalog L5GEO_REPLAY=<registry> cargo test l5geo::tests -- --include-ignored --nocapture
    #[test]
    #[ignore]
    fn replay_v5geo() {
        let dir = std::path::PathBuf::from(std::env::var("L5GEO_DIR").expect("L5GEO_DIR"));
        let reg = std::path::PathBuf::from(std::env::var("L5GEO_REPLAY").expect("L5GEO_REPLAY"));
        let read = |p: &str| std::fs::read_to_string(reg.join(p)).unwrap();
        let t0 = std::time::Instant::now();
        let c = Catalog::load(&dir).unwrap();
        println!(
            "load {:.2}s, {} tables",
            t0.elapsed().as_secs_f64(),
            c.docs.len()
        );
        let want: serde_json::Value = serde_json::from_str(&read("v5geo/out-v5geo.json")).unwrap();
        let qs: serde_json::Value = serde_json::from_str(&read("index-v2/questions.json")).unwrap();
        let mut bad = Vec::new();

        for (q, zh) in ORIG {
            let un = c.uncovered(zh);
            println!("uncovered {q} {zh}: {un:?}");
            if q.starts_with('q') && un.is_some() {
                bad.push(format!("uncovered {q}: {un:?}"));
            }
            let got = serde_json::to_value(c.scope(zh).0).unwrap();
            if got != want["scope"][q] {
                bad.push(format!("scope {q}: {got} vs {}", want["scope"][q]));
            }
        }
        if c.uncovered("中国各省房价").is_none() {
            bad.push("uncovered u1: None".into());
        }
        let out = |t: &str| c.places_outside("德国和法国", &[t.to_string()]);
        if !out("germany france electricity").is_empty() || out("japan electricity") != ["japan"] {
            bad.push(format!(
                "places_outside: {:?} {:?}",
                out("germany france electricity"),
                out("japan electricity")
            ));
        }
        for q in [
            "德国各州人口",
            "法国各地区失业率",
            "意大利城市空气质量",
            "中国城市化率",
            "日本城市人口",
        ] {
            if c.uncovered(q).is_some() {
                bad.push(format!("uncovered {q}: {:?}", c.uncovered(q)));
            }
        }
        let mut cov: BTreeMap<String, usize> = BTreeMap::new();
        for k in &c.coverage {
            *cov.entry(
                serde_json::to_value(k)
                    .unwrap()
                    .as_str()
                    .unwrap()
                    .to_string(),
            )
            .or_default() += 1;
        }
        if serde_json::to_value(&cov).unwrap() != want["coverage"] {
            bad.push(format!("coverage {cov:?} vs {}", want["coverage"]));
        }

        let scope_of = |q: &str| c.scope(ORIG.iter().find(|(k, _)| *k == q).unwrap().1).0;
        let mut targets: HashMap<String, Vec<serde_json::Value>> = HashMap::new();
        for q in qs.as_array().unwrap() {
            let id = q["id"].as_str().unwrap();
            if let Some(n) = id.strip_prefix('Q') {
                targets.insert(
                    format!("q{}", n.split(' ').next().unwrap()),
                    q["targets"].as_array().unwrap().clone(),
                );
            }
        }
        let mut n_ph = 0;
        for row in want["phrasings"].as_array().unwrap() {
            let q = row["q"].as_str().unwrap();
            let ph = texts(&[row["phrasing"].as_str().unwrap()]);
            for (name, scope) in [("L5-none", Scope::Europe), ("L5geo", scope_of(q))] {
                let r = c.rank_in(&ph, scope);
                let rank = rank_of(&r, &targets[q]);
                let top: Vec<serde_json::Value> = r.iter().take(TOP).map(|c| json!(c.id)).collect();
                if rank != row[name] || json!(top) != row[format!("top5-{name}")] {
                    bad.push(format!(
                        "{q} {name} {:?}: rank {rank} vs {}, top {top:?}",
                        ph[0], row[name]
                    ));
                }
            }
            n_ph += 1;
        }

        let a_file = read("standin-query-1025/A-one-query.txt");
        let a: HashMap<&str, &str> = a_file.lines().filter_map(|l| l.split_once(": ")).collect();
        let b_file = read("standin-query-1025/B-terms.jsonl");
        let b: HashMap<String, serde_json::Value> = b_file
            .lines()
            .map(|l| serde_json::from_str::<serde_json::Value>(l).unwrap())
            .map(|j| (j["id"].as_str().unwrap().to_lowercase(), j))
            .collect();
        let none = Vec::new();
        for row in want["standin"].as_array().unwrap() {
            let q = row["q"].as_str().unwrap();
            let t = if row["variant"] == "A" {
                texts(&[a[q].trim()])
            } else {
                b[q]["terms"]
                    .as_array()
                    .unwrap()
                    .iter()
                    .map(|t| t.as_str().unwrap().to_string())
                    .collect()
            };
            for (name, scope) in [("L5-none", Scope::Europe), ("L5geo", scope_of(q))] {
                let r = c.rank_in(&t, scope);
                let rank = if targets.contains_key(q) {
                    rank_of(&r, &targets[q])
                } else {
                    rank_of(&r, &none)
                };
                let max_s = r.iter().map(|c| c.s).fold(0.0, f64::max);
                let max_v = r.iter().map(|c| c.v).fold(0.0, f64::max);
                let w = &row[format!("{name}_top")];
                let close =
                    |x: f64, y: &serde_json::Value| (x - y.as_f64().unwrap()).abs() < 0.0051;
                if rank != row[name]
                    || json!(r.first().map(|c| &c.id)) != w[0]
                    || !close(max_s, &w[1])
                    || !close(max_v, &w[2])
                {
                    bad.push(format!(
                        "{q} {} {name}: rank {rank} vs {}, top {:?} {max_s:.2} {max_v:.2} vs {w}",
                        row["variant"],
                        row[name],
                        r.first().map(|c| &c.id)
                    ));
                }
            }
        }
        for (q, scope) in [
            ("北海地区的海上风电装机容量", Scope::Europe),
            ("沿海地区人口密度最高的欧盟国家", Scope::Europe),
            ("德国增加纳税人的比例", Scope::Europe),
            ("欧盟对发展中国家的援助", Scope::Europe),
            ("哪些国家的可再生能源占比最高", Scope::Beyond),
        ] {
            if c.scope(q).0 != scope {
                bad.push(format!("review question {q}: {:?}", c.scope(q)));
            }
        }

        // First-place s under the L5geo scope, for the cannot-answer threshold: 24 dev phrasings, X2's 4, stand-in rows.
        let first_s = |t: &[String], scope| c.rank_in(t, scope).first().map_or(0.0, |c| c.s);
        for row in want["phrasings"].as_array().unwrap() {
            let q = row["q"].as_str().unwrap();
            let ph = row["phrasing"].as_str().unwrap();
            println!(
                "thr dev {q} {:.2} {ph}",
                first_s(&texts(&[ph]), scope_of(q))
            );
        }
        for q in qs
            .as_array()
            .unwrap()
            .iter()
            .filter(|q| q["id"].as_str().unwrap().starts_with('X'))
        {
            for ph in q["phrasings"].as_array().unwrap() {
                let ph = ph.as_str().unwrap();
                println!(
                    "thr none u2 {:.2} {ph}",
                    first_s(&texts(&[ph]), scope_of("u2"))
                );
            }
        }
        for row in want["standin"].as_array().unwrap() {
            let q = row["q"].as_str().unwrap();
            let t = if row["variant"] == "A" {
                texts(&[a[q].trim()])
            } else {
                b[q]["terms"]
                    .as_array()
                    .unwrap()
                    .iter()
                    .map(|t| t.as_str().unwrap().to_string())
                    .collect()
            };
            let group = if q.starts_with('u') { "none" } else { "dev" };
            println!(
                "thr standin-{} {group} {q} {:.2}",
                row["variant"].as_str().unwrap(),
                first_s(&t, scope_of(q))
            );
        }

        let t1 = std::time::Instant::now();
        let r = c.top5(
            "德国能源从来源到各部门",
            &texts(&["energy balance supply sources to final consumption by sector Germany"]),
            false,
            None,
            None,
        );
        println!(
            "top5 one query {:.3}s: {}",
            t1.elapsed().as_secs_f64(),
            serde_json::to_string(&r).unwrap()
        );
        println!(
            "phrasings {n_ph}, stand-in rows {}, mismatches {}",
            want["standin"].as_array().unwrap().len(),
            bad.len()
        );
        assert!(bad.is_empty(), "{}", bad.join("\n"));
    }

    /// The registered twins on the real catalogue: each golden row of replay_v5geo (its phrasings and stand-in rows, both
    /// scopes) and the 6 questions with their stand-in A words, and the rows of L5GEO_TWINS_ROWS when set (a TSV of label,
    /// question, words), printed as one JSON line each with its first five before the swap and after it. A row may change
    /// only by a registered monthly-only table giving way to its annual twin, the next ranked table filling the five. The
    /// questions' top5 is timed with and without the swap.
    /// L5GEO_DIR=<registry>/l5geo/catalog L5GEO_REPLAY=<registry> cargo test l5geo::tests::replay_v5geo_twins -- --include-ignored --nocapture
    #[test]
    #[ignore]
    fn replay_v5geo_twins() {
        let dir = std::path::PathBuf::from(std::env::var("L5GEO_DIR").expect("L5GEO_DIR"));
        let reg = std::path::PathBuf::from(std::env::var("L5GEO_REPLAY").expect("L5GEO_REPLAY"));
        let read = |p: &str| std::fs::read_to_string(reg.join(p)).unwrap();
        let c = Catalog::load(&dir).unwrap();
        let want: serde_json::Value = serde_json::from_str(&read("v5geo/out-v5geo.json")).unwrap();
        let twins = monthly_twins();
        let monthly: HashMap<&str, &str> = twins
            .iter()
            .map(|t| (t.monthly.as_str(), t.annual.as_str()))
            .collect();
        let mut bad = Vec::new();
        let mut changed = 0;
        let mut rows = 0;
        let mut row = |kind: &str,
                       label: String,
                       scope: &str,
                       ranked: &[Candidate],
                       after: &Ranking| {
            let before = ids(&ranked[..ranked.len().min(TOP)]);
            let got = ids(&after.candidates);
            let removed: Vec<&str> = before
                .iter()
                .copied()
                .filter(|i| !got.contains(i))
                .collect();
            let added: Vec<&str> = got
                .iter()
                .copied()
                .filter(|i| !before.contains(i))
                .collect();
            for r in &removed {
                if !monthly.contains_key(r) {
                    bad.push(format!("{kind} {label} {scope}: {r} left the five and is no registered monthly table"));
                }
            }
            let fills =
                ids(&ranked[TOP.min(ranked.len())..(TOP + removed.len()).min(ranked.len())]);
            for a in &added {
                if !removed.iter().any(|r| monthly.get(r) == Some(a)) && !fills.contains(a) {
                    bad.push(format!("{kind} {label} {scope}: {a} joined the five as neither a twin nor the next ranked"));
                }
            }
            for t in after.candidates.iter().filter_map(|c| c.twin_of.as_ref()) {
                if monthly.get(t.asked.as_str()) != Some(&t.used.as_str())
                    || !before.contains(&t.asked.as_str())
                {
                    bad.push(format!("{kind} {label} {scope}: twin_of {t:?}"));
                }
            }
            rows += 1;
            changed += usize::from(before != got);
            println!(
                "twins {}",
                json!({"kind": kind, "label": label, "scope": scope, "before": before, "after": got,
                    "changed": before != got,
                    "twins": after.candidates.iter().filter_map(|c| c.twin_of.as_ref()).collect::<Vec<_>>(),
                    "refused": after.twins_refused})
            );
        };
        let swapped = |ranked: &[Candidate]| {
            let (candidates, twins_refused) = c.twin_swap(ranked.to_vec(), twins, false, None);
            Ranking {
                scope: Scope::Europe,
                places_zh: Vec::new(),
                uncovered: None,
                unread: None,
                candidates,
                twins_refused,
                unproven: Vec::new(),
                asked: Vec::new(),
            }
        };
        let scope_of = |q: &str| c.scope(ORIG.iter().find(|(k, _)| *k == q).unwrap().1).0;
        for r in want["phrasings"].as_array().unwrap() {
            let q = r["q"].as_str().unwrap();
            let ph = texts(&[r["phrasing"].as_str().unwrap()]);
            for (name, scope) in [("L5-none", Scope::Europe), ("L5geo", scope_of(q))] {
                let ranked = c.rank_in(&ph, scope);
                row(
                    "phrasing",
                    format!("{q} {}", ph[0]),
                    name,
                    &ranked,
                    &swapped(&ranked),
                );
            }
        }
        let a_file = read("standin-query-1025/A-one-query.txt");
        let a: HashMap<&str, &str> = a_file.lines().filter_map(|l| l.split_once(": ")).collect();
        let b_file = read("standin-query-1025/B-terms.jsonl");
        let b: HashMap<String, serde_json::Value> = b_file
            .lines()
            .map(|l| serde_json::from_str::<serde_json::Value>(l).unwrap())
            .map(|j| (j["id"].as_str().unwrap().to_lowercase(), j))
            .collect();
        for r in want["standin"].as_array().unwrap() {
            let q = r["q"].as_str().unwrap();
            let t: Vec<String> = if r["variant"] == "A" {
                texts(&[a[q].trim()])
            } else {
                b[q]["terms"]
                    .as_array()
                    .unwrap()
                    .iter()
                    .map(|t| t.as_str().unwrap().to_string())
                    .collect()
            };
            for (name, scope) in [("L5-none", Scope::Europe), ("L5geo", scope_of(q))] {
                let ranked = c.rank_in(&t, scope);
                let label = format!("{q} {} {}", r["variant"].as_str().unwrap(), t.join(" | "));
                row("standin", label, name, &ranked, &swapped(&ranked));
            }
        }
        let mut asked: Vec<(String, String, String)> = ORIG
            .iter()
            .map(|(q, zh)| (q.to_string(), zh.to_string(), a[q].trim().to_string()))
            .collect();
        if let Ok(path) = std::env::var("L5GEO_TWINS_ROWS") {
            for line in std::fs::read_to_string(path).unwrap().lines() {
                if let [label, question, words] = line.split('\t').collect::<Vec<_>>()[..] {
                    asked.push((label.into(), question.into(), words.into()));
                }
            }
        }
        let ms = |t: std::time::Instant| t.elapsed().as_secs_f64() * 1000.0;
        for (label, zh, words) in &asked {
            let t = texts(&[words]);
            let t0 = std::time::Instant::now();
            let mut plain = c.rank(zh, &t);
            plain.candidates.truncate(TOP);
            let plain_ms = ms(t0);
            let t1 = std::time::Instant::now();
            let after = c.top5(zh, &t, false, None, None);
            let swap_ms = ms(t1);
            let ranked = c.rank(zh, &t).candidates;
            println!(
                "time {label} rank+truncate {plain_ms:.1} ms, top5 {swap_ms:.1} ms, refused {}",
                after.twins_refused.len()
            );
            row(
                "question",
                format!("{label} {zh} {words}"),
                "top5",
                &ranked,
                &after,
            );
        }
        println!("rows {rows}, changed {changed}");
        assert!(bad.is_empty(), "{}", bad.join("\n"));
    }

    /// The search words of the other five dev questions as their stand-in runs wrote them (each run's first search answer
    /// that reached the catalogue, runs of 10-28 to 10-31), with the run's question.
    const NOTE_LOCKED: [(&str, &str, &str); 19] = [
        (
            "q1",
            "欧盟各国可再生能源占比",
            "share of renewable energy in gross final energy consumption by country",
        ),
        (
            "q1",
            "欧盟各国可再生能源占比",
            "share of renewable energy in gross final energy consumption",
        ),
        (
            "q1",
            "欧盟各国可再生能源占比",
            "share of renewable energy in gross final energy consumption EU countries",
        ),
        (
            "q1",
            "欧盟各国可再生能源占比",
            "renewable energy share of gross final energy consumption",
        ),
        (
            "q1",
            "欧盟各国可再生能源占比",
            "renewable energy share gross final energy consumption",
        ),
        (
            "q1",
            "欧盟各国可再生能源占比",
            "renewable energy share gross final energy consumption by country",
        ),
        (
            "q1",
            "欧盟各国可再生能源占比",
            "renewable energy share gross final energy consumption EU countries",
        ),
        (
            "q1",
            "欧盟各国可再生能源占比",
            "renewable energy share gross final consumption by country",
        ),
        (
            "q1",
            "欧盟各国可再生能源占比",
            "renewable energy share by country EU",
        ),
        (
            "q1",
            "欧盟各国可再生能源占比",
            "renewable energy share EU countries",
        ),
        (
            "q3",
            "欧盟各国发电结构",
            "electricity generation by fuel type EU countries",
        ),
        (
            "q4",
            "人口大国 × 年份的人均碳排放",
            "CO2 emissions per capita by country",
        ),
        (
            "q4",
            "人口大国 × 年份的人均碳排放",
            "carbon dioxide emissions per capita population country year",
        ),
        (
            "q5",
            "各国 65 岁以上人口比例十年变化",
            "population aged 65+ share of total population by country",
        ),
        (
            "q5",
            "各国 65 岁以上人口比例十年变化",
            "population aged 65+ share of total population",
        ),
        (
            "q5",
            "各国 65 岁以上人口比例十年变化",
            "population aged 65+ share by country",
        ),
        (
            "q5",
            "各国 65 岁以上人口比例十年变化",
            "population aged 65 and over percent of total population ageing age structure",
        ),
        (
            "q6",
            "欧盟庇护申请的来源国",
            "asylum applicants by citizenship",
        ),
        (
            "q6",
            "欧盟庇护申请的来源国",
            "asylum applicants by citizenship EU",
        ),
    ];

    /// n41's question on the real catalogue: the five BRICS members it lists in brackets are the places asked, not the
    /// 2024 member list, and the page has no group basis.
    /// L5GEO_DIR=<registry>/l5geo/catalog cargo test l5geo::tests::listed_members_on_the_real_catalogue -- --include-ignored
    #[test]
    #[ignore]
    fn listed_members_on_the_real_catalogue() {
        let dir = std::path::PathBuf::from(std::env::var("L5GEO_DIR").expect("L5GEO_DIR"));
        let c = Catalog::from_raw(&Raw::read(&dir).unwrap());
        let q = "金砖最早的五个成员（巴西、俄罗斯、印度、中国、南非）2024 年青年失业率怎么排？";
        let five = ["BR", "RU", "IN", "CN", "ZA"];
        assert_eq!(countries(&c, q), five);
        let codes: Vec<String> = five.map(String::from).to_vec();
        assert_eq!(c.group_basis(q, (None, 2024), (&codes, &codes)), None);
        assert_eq!(countries(&c, "2024年金砖国家青年失业率怎么排？").len(), 9);
    }

    /// Measurement, not a check (ignored): the tables offered for each recorded question on the real catalogue. TOP5_CASES
    /// rows of qid, question and the recorded search texts (a JSON array), tab-separated; prints the qid, the asked
    /// quantities each with the offered tables that hold it, and the offered ids in order (no question text), the months
    /// and years read from the question as the flow reads them.
    /// L5GEO_DIR=<registry>/l5geo/catalog TOP5_CASES=<cases.tsv> cargo test l5geo::tests::replay_top5 -- --ignored --nocapture
    #[test]
    #[ignore]
    fn replay_top5() {
        let dir = std::path::PathBuf::from(std::env::var("L5GEO_DIR").expect("L5GEO_DIR"));
        let c = Catalog::from_raw(&Raw::read(&dir).unwrap());
        let cases =
            std::fs::read_to_string(std::env::var("TOP5_CASES").expect("TOP5_CASES")).unwrap();
        for line in cases.lines() {
            let mut f = line.splitn(3, '\t');
            let (Some(q), Some(question), Some(texts)) = (f.next(), f.next(), f.next()) else {
                continue;
            };
            let texts: Vec<String> = serde_json::from_str(texts).unwrap_or_default();
            // the flow's own arguments (next_flow's search step), this year as on the recorded runs (2026)
            let r = c.top5(
                question,
                &texts,
                crate::next_params::question_months(question),
                crate::next_params::question_latest_year(question, 2026),
                crate::next_params::question_first_year(question, 2026),
            );
            let asked: Vec<String> = r
                .asked
                .iter()
                .map(|a| format!("{}={}", a.id, a.offered.join("+")))
                .collect();
            let ids: Vec<&str> = r.candidates.iter().map(|x| x.id.as_str()).collect();
            println!("T5\t{q}\t{}\t{}", asked.join(","), ids.join(" "));
        }
    }

    /// The places each question reads as on the real catalogue: Q_CASES rows of qid and question (tab-separated); prints
    /// the qid, the countries (iso2, in question order), the listed aggregates, the scope with the words named, and the
    /// place count the program reads too few places for (Catalog::unread), if any.
    /// L5GEO_DIR=<registry>/l5geo/catalog Q_CASES=<cases.tsv> cargo test l5geo::tests::replay_asked_places -- --include-ignored --nocapture
    /// design 2a: a listed table that holds no row of a place the question reads cannot prove its answer and is not offered;
    /// a World Bank table holds the countries it lists, a Eurostat one the codes of its dimensions (DE, FR), EU27_2020
    /// standing for the EU's EUU. top5 offers none it would refuse, and says which it took out.
    #[test]
    fn a_table_holding_no_row_of_a_named_place_is_not_offered() {
        let c = small();
        let s = |v: &[&str]| v.iter().map(|x| x.to_string()).collect::<Vec<_>>();
        assert!(c
            .unproven("nrg_bal", &s(&["CN"]), (None, None))
            .is_some_and(|w| w.contains("CN")));
        assert_eq!(c.unproven("nrg_bal", &s(&["DE", "FR"]), (None, None)), None);
        assert_eq!(
            c.unproven("nrg_world", &s(&["CN", "US"]), (None, None)),
            None
        );
        assert_eq!(
            c.unproven("EG.USE@2", &s(&["CN", "DE"]), (None, None)),
            None
        );
        assert!(c.unproven("nrg_bal", &s(&["EUU"]), (None, None)).is_some());
        assert_eq!(c.unproven("no_such_table", &s(&["CN"]), (None, None)), None);
        let r = c.top5("中国和美国的能源", &texts(&["energy"]), false, None, None);
        let asked = s(&["CN", "US"]);
        assert!(
            r.candidates
                .iter()
                .all(|x| c.unproven(&x.id, &asked, (None, None)).is_none()),
            "{:?}",
            r.candidates
        );
        assert!(r
            .unproven
            .iter()
            .all(|(id, _)| !r.candidates.iter().any(|x| &x.id == id)));
        // Germany and China with no World Bank table: nrg_bal holds DE only, nrg_world CN only, so none can prove and none
        // is taken out (the page says which place has no data, as before)
        let mut raw = small_raw();
        raw.wb_indicators = json!([{}, []]);
        let eu = Catalog::from_raw(&raw);
        let q = "德国和中国的能源";
        assert_eq!(countries(&eu, q), ["DE", "CN"]);
        let all: Vec<String> = eu
            .rank(q, &texts(&["energy"]))
            .candidates
            .into_iter()
            .take(TOP)
            .map(|x| x.id)
            .collect();
        assert!(
            all.iter().all(
                |id| eu.unproven(id, &s(&["DE", "CN"]), (None, None)).is_some()
                    || eu.table(id).is_none()
            ),
            "{all:?}"
        );
        let none = eu.top5(q, &texts(&["energy"]), false, None, None);
        assert!(none.unproven.is_empty(), "{:?}", none.unproven);
        assert_eq!(
            none.candidates
                .into_iter()
                .map(|x| x.id)
                .collect::<Vec<_>>(),
            all
        );
        // with the World Bank table there, it proves and the Eurostat ones are taken out
        let both = c.top5(q, &texts(&["energy"]), false, None, None);
        assert!(
            both.candidates
                .iter()
                .all(|x| c.unproven(&x.id, &s(&["DE", "CN"]), (None, None)).is_none())
                && !both.unproven.is_empty(),
            "{:?}",
            both.candidates
        );
    }

    /// Measurement, not a check (ignored; design 2a): over recorded runs, each a published page (UNPROVEN_RUNS=<label>\t
    /// <events.jsonl> lines), the five tables the run's catalogue step listed and the one its fetch used, and which of the
    /// five `unproven` would drop with this build's reading of the question's places and latest year. One line per run:
    /// UNPROVEN, the label, the used table, kept/listed, HIT when the used table is dropped, the drops with their reasons.
    /// L5GEO_DIR=<registry>/l5geo/catalog UNPROVEN_RUNS=<list> cargo test l5geo::tests::measure_unproven -- --ignored --nocapture
    #[test]
    #[ignore]
    fn measure_unproven() {
        let dir = std::path::PathBuf::from(std::env::var("L5GEO_DIR").expect("L5GEO_DIR"));
        let c = Catalog::load(&dir).unwrap();
        let this_year = chrono::Datelike::year(&chrono::Local::now());
        let list = std::fs::read_to_string(std::env::var("UNPROVEN_RUNS").expect("UNPROVEN_RUNS"))
            .unwrap();
        for line in list
            .lines()
            .filter(|l| !l.starts_with('#') && !l.is_empty())
        {
            let (label, path) = line.split_once('\t').expect("label<TAB>events path");
            let Ok(text) = std::fs::read_to_string(path) else {
                println!("UNPROVEN\t{label}\tno events");
                continue;
            };
            let events: Vec<serde_json::Value> = text
                .lines()
                .filter_map(|l| serde_json::from_str(l).ok())
                .collect();
            let Some(cat) = events.iter().find(|e| e["type"] == "next_catalogue") else {
                println!("UNPROVEN\t{label}\tno catalogue event");
                continue;
            };
            let question = cat["question"].as_str().unwrap_or_default();
            let used: Vec<String> = events
                .iter()
                .filter(|e| e["type"] == "next_params")
                .flat_map(|e| e["tables"].as_array().cloned().unwrap_or_default())
                .filter_map(|t| t["args"]["dataset"].as_str().map(str::to_string))
                .collect();
            let listed: Vec<String> = cat["ranking"]["candidates"]
                .as_array()
                .into_iter()
                .flatten()
                .take(TOP)
                .filter_map(|x| x["id"].as_str().map(str::to_string))
                .collect();
            let asked: Vec<String> = c
                .places(question)
                .into_iter()
                .filter_map(|p| {
                    if let Place::Country(x) = p {
                        Some(x)
                    } else {
                        None
                    }
                })
                .collect();
            let latest = crate::next_params::question_latest_year(question, this_year);
            let first = crate::next_params::question_first_year(question, this_year);
            let mut drops: Vec<(String, String)> = listed
                .iter()
                .filter_map(|id| {
                    c.unproven(id, &asked, (first, latest))
                        .map(|why| (id.clone(), why))
                })
                .collect();
            if !listed.iter().any(|id| {
                c.unproven(id, &asked, (first, latest)).is_none() && c.table(id).is_some()
            }) {
                drops.clear(); // none can prove: top5 keeps all
            }
            let main = used.first().cloned().unwrap_or_default();
            let hit = drops
                .iter()
                .any(|(id, _)| id.strip_suffix("@2").unwrap_or(id) == main);
            println!(
                "UNPROVEN\t{label}\t{main}\t{}/{}\t{}\t{}",
                listed.len() - drops.len(),
                listed.len(),
                if hit { "HIT" } else { "" },
                drops
                    .iter()
                    .map(|(_, w)| w.as_str())
                    .collect::<Vec<_>>()
                    .join(" | ")
            );
        }
    }

    #[test]
    #[ignore]
    fn replay_asked_places() {
        let dir = std::path::PathBuf::from(std::env::var("L5GEO_DIR").expect("L5GEO_DIR"));
        let cases = std::fs::read_to_string(std::env::var("Q_CASES").expect("Q_CASES")).unwrap();
        let c = Catalog::load(&dir).unwrap();
        for line in cases.lines().filter(|l| !l.starts_with('#')) {
            let Some((qid, q)) = line.split_once('\t') else {
                panic!("Q_CASES row without a tab: {line}")
            };
            let (scope, named) = c.scope(q);
            println!(
                "PLACES\t{qid}\t{}\t{}\t{scope:?}\t{}\t{}",
                countries(&c, q).join(","),
                listed_aggregates(q).join(","),
                named.join(","),
                c.unread(q).map_or(String::new(), |u| format!(
                    "UNREAD {} {}/{}",
                    u.word_zh, u.read, u.asked
                ))
            );
        }
    }

    /// The registered table notes on the real catalogue: q2's stand-in search words rank nrg_bal_s higher with the notes, in
    /// the first five, q3's "by source" words nrg_bal_peh, and every NOTE_LOCKED row gets the same first five with and without them, a noted table at most moving up. Each note's table is
    /// listed with the dimensions the note names, and its words hold no place name.
    /// L5GEO_DIR=<registry>/l5geo/catalog cargo test l5geo::tests::table_notes_on_the_real_catalogue -- --include-ignored --nocapture
    #[test]
    #[ignore]
    fn table_notes_on_the_real_catalogue() {
        let dir = std::path::PathBuf::from(std::env::var("L5GEO_DIR").expect("L5GEO_DIR"));
        let raw = Raw::read(&dir).unwrap();
        let with = Catalog::from_raw(&raw);
        let without = Catalog::with_notes(&raw, &[]);
        let file: serde_json::Value = serde_json::from_str(TABLE_NOTES).unwrap();
        for (n, entry) in table_notes().iter().zip(file["tables"].as_array().unwrap()) {
            let t = with
                .table(&n.id)
                .unwrap_or_else(|| panic!("{} is not in the catalogue", n.id));
            for d in entry["dims"]
                .as_array()
                .unwrap()
                .iter()
                .filter_map(|d| d.as_str())
            {
                assert!(
                    t.dims.iter().any(|(dim, _)| dim == d),
                    "{}: no dimension {d}",
                    n.id
                );
            }
            assert!(
                with.split_places(&n.words).0.is_empty(),
                "{}: a place name",
                n.id
            );
        }
        let five = |c: &Catalog, zh: &str, words: &str| -> Vec<String> {
            let r = c.top5(zh, &texts(&[words]), false, None, None);
            r.candidates.into_iter().map(|c| c.id).collect()
        };
        let (zh, words) = (
            "德国能源从来源到各部门",
            "Germany energy supply by source and final consumption by sector",
        );
        let place = |c: &Catalog| {
            let r = c.rank(zh, &texts(&[words]));
            r.candidates
                .iter()
                .position(|c| c.id == "nrg_bal_s")
                .map(|n| n + 1)
        };
        println!(
            "q2 nrg_bal_s ranked {:?} without the notes, {:?} with them",
            place(&without),
            place(&with)
        );
        let (before, after) = (five(&without, zh, words), five(&with, zh, words));
        println!("q2 first five without {before:?}, with {after:?}");
        // on 10-31 it ranked 32nd without the notes; later search changes lifted it to 5th, so the note is held to lifting it
        let (rank_without, rank_with) = (place(&without), place(&with));
        assert!(
            rank_with.is_some_and(|w| rank_without.is_none_or(|b| w < b)),
            "{rank_without:?} -> {rank_with:?}"
        );
        assert!(after.iter().any(|id| id == "nrg_bal_s"), "{after:?}");
        // q3's stand-ins that searched the power mix "by source" (10 of 69 stored runs, 11-20) were never offered the
        // table that splits it into fuels, whose title says "by type of fuel"; with its note they are
        let (zh, words) = (
            "欧盟各国发电结构",
            "electricity generation by source EU countries",
        );
        let (before, after) = (five(&without, zh, words), five(&with, zh, words));
        println!("q3 by source: first five without {before:?}, with {after:?}");
        assert!(!before.iter().any(|id| id == "nrg_bal_peh"), "{before:?}");
        assert!(after.iter().any(|id| id == "nrg_bal_peh"), "{after:?}");
        // a locked row keeps its first five; the only change let through is a noted table moving up among the same five
        // (q3 "by fuel type", 11-20: nrg_bal_peh 4th -> 1st, the others in their order)
        let noted: Vec<String> = table_notes().iter().map(|n| n.id.clone()).collect();
        let others = |five: &[String]| -> Vec<String> {
            five.iter()
                .filter(|id| !noted.contains(id))
                .cloned()
                .collect()
        };
        let mut bad = Vec::new();
        for (q, zh, words) in NOTE_LOCKED {
            let (before, after) = (five(&without, zh, words), five(&with, zh, words));
            println!("{q} {words}: {after:?}");
            let same_five = {
                let (mut b, mut a) = (before.clone(), after.clone());
                b.sort();
                a.sort();
                b == a
            };
            let lifted_only = same_five
                && others(&before) == others(&after)
                && before.iter().enumerate().all(|(i, id)| {
                    !noted.contains(id)
                        || after.iter().position(|x| x == id).is_some_and(|j| j <= i)
                });
            if before != after && !lifted_only {
                bad.push(format!("{q} {words}: {before:?} -> {after:?}"));
            }
        }
        assert!(bad.is_empty(), "{}", bad.join("\n"));
    }

    /// Review list 11-15 item 1 (owner 12:2x: the measure words missed a common way to name a quantity): each family takes
    /// the common ways news writes it, checked here on sentences of our own; a ranking phrase that counts its economies
    /// chooses places and asks no quantity, one with no count said of named places asks its quantity. Dev replay: of 132
    /// questions only e1 (65 岁及以上人口的占比) reads differently, now as pop65.
    #[test]
    fn measure_words_take_the_common_names_and_a_counted_ranking_asks_none() {
        let ids = |q: &str| asked_zh(q).into_iter().map(|a| a.id).collect::<Vec<_>>();
        for (q, want) in [
            (
                "东盟各国：人口最多的，是不是也最富？",
                &["population", "gdp_pc"][..],
            ),
            ("拉美哪国人口最少？", &["population"]),
            ("北欧五国人口规模对比", &["population"]),
            ("日本、韩国 65 岁及以上人口占比", &["pop65"]),
            ("各国六十五岁以上老年人比例", &["pop65"]),
            ("香港和新加坡的人均本地生产总值", &["gdp_pc"]),
            ("香港本地生产总值十年来的变化", &["gdp"]),
            ("金砖国家经济规模对比", &["gdp"]),
            ("中东各国城市人口占比", &["urban_share"]),
            ("欧盟各国电力来源", &["electricity_mix"]),
            ("欧盟各国 CO2 排放", &["co2"]),
            ("欧盟各国避难申请人数", &["asylum"]),
        ] {
            let mut got = ids(q);
            got.sort();
            let mut want = want.to_vec();
            want.sort();
            assert_eq!(got, want, "{q}");
        }
        // a counted ranking phrase chooses the places: no quantity of its own (t2 reads as before, none)
        assert!(ids("世界人口最多的十个国家的预期寿命").is_empty());
        assert_eq!(ids("经济规模最大的五个国家的人均GDP"), ["gdp_pc"]);
        assert_eq!(
            asked_zh_in_order("人口最多的 5 个国家的城镇化率")
                .into_iter()
                .map(|a| a.id)
                .collect::<Vec<_>>(),
            ["urban_share"]
        );
        assert_eq!(
            asked_beside_table("经济规模最大的五个国家的人均GDP", "NY.GDP.PCAP.CD@2", None),
            ["gdp_pc"]
        );
    }

    /// t2 and q4: a ranking phrase reads as a ranking by the reference indicator, with the count it writes (Chinese numerals
    /// or digits) or none; two shapes of words (a count after the phrase, a count before it) and a second reference.
    #[test]
    fn a_ranking_phrase_reads_as_a_ranking_with_its_count() {
        let asked = |q: &str| rank_asked_zh(q).map(|r| (r.by, r.n, r.phrase));
        let pop = |n: Option<usize>, phrase: &str| {
            Some(("SP.POP.TOTL".to_string(), n, phrase.to_string()))
        };
        assert_eq!(
            asked("世界人口最多的十个国家的预期寿命"),
            pop(Some(10), "人口最多的十个")
        );
        assert_eq!(asked("人口大国 × 年份的人均碳排放"), pop(None, "人口大国"));
        assert_eq!(
            asked("人口最多的 5 个国家的失业率"),
            pop(Some(5), "人口最多的5个")
        );
        assert_eq!(
            asked("人口最多的前二十个国家"),
            pop(Some(20), "人口最多的前二十个")
        );
        assert_eq!(
            asked("十二大人口国的城市化率"),
            pop(Some(12), "十二大人口国")
        );
        assert_eq!(asked("人口最多的几个国家"), pop(None, "人口最多"));
        assert_eq!(
            asked("全球十大经济体的通胀率"),
            Some((
                "NY.GDP.MKTP.CD".to_string(),
                Some(10),
                "十大经济体".to_string()
            ))
        );
        // no phrase: the question reads as before
        assert_eq!(asked("欧盟各国可再生能源占比"), None);
        assert_eq!(asked("德国、法国、意大利二十年来的能源进口依存度"), None);
    }

    /// Must fail: words of two references (which ranking is meant is not fixed) and a level below the country (the most
    /// populous cities) read as no ranking.
    #[test]
    fn a_ranking_phrase_that_is_not_fixed_or_is_below_the_country_is_not_read() {
        assert_eq!(
            rank_asked_zh("中国作为世界第二大经济体的出口增长"),
            None,
            "an ordinal is no count"
        );
        assert_eq!(rank_asked_zh("第3大人口国的城市化率"), None);
        assert_eq!(rank_asked_zh("人口最多和经济规模最大的国家"), None);
        assert_eq!(rank_asked_zh("中国人口最多的主要城市"), None);
        assert_eq!(rank_asked_zh("美国各州人口最多的十个"), None);
    }

    /// Must fail: the word list holds words and a reference only. An entry that types the economies (a members or codes
    /// list), a reference that is no indicator code, a word with no Chinese, two slots or two entries of one reference is
    /// refused when the file is read; the file in the repository is the registered form.
    #[test]
    fn a_typed_list_of_economies_in_the_ranking_words_is_refused() {
        assert!(rank_phrases_from(RANK_PHRASES).is_ok());
        assert!(scope_classes_from(SCOPE_REFUSAL).is_ok());
        let file =
            |phrases: serde_json::Value| json!({"note": "x", "phrases": phrases}).to_string();
        let typed = file(
            json!([{"by": "SP.POP.TOTL", "words": ["人口最多"], "members": ["CN", "IN", "US"]}]),
        );
        assert!(
            rank_phrases_from(&typed).unwrap_err().contains("members"),
            "{typed}"
        );
        let codes = file(json!([{"by": "SP.POP.TOTL", "words": ["人口最多"], "codes": ["CHN"]}]));
        assert!(rank_phrases_from(&codes).is_err());
        let top = json!({"note": "x", "phrases": [], "economies": ["CN"]}).to_string();
        assert!(rank_phrases_from(&top).is_err());
        let not_code = file(json!([{"by": "China, India", "words": ["人口最多"]}]));
        assert!(rank_phrases_from(&not_code)
            .unwrap_err()
            .contains("not an indicator code"));
        let no_zh = file(json!([{"by": "SP.POP.TOTL", "words": ["top {n}"]}]));
        assert!(rank_phrases_from(&no_zh)
            .unwrap_err()
            .contains("no Chinese"));
        let two = file(json!([{"by": "SP.POP.TOTL", "words": ["前{n}到{n}"]}]));
        assert!(rank_phrases_from(&two)
            .unwrap_err()
            .contains("two count slots"));
        let twice = file(
            json!([{"by": "SP.POP.TOTL", "words": ["人口最多"]}, {"by": "SP.POP.TOTL", "words": ["人口大国"]}]),
        );
        assert!(rank_phrases_from(&twice)
            .unwrap_err()
            .contains("two entries"));
    }

    #[test]
    fn a_count_reads_digits_and_chinese_numerals() {
        let at = |s: &str| count_at(&s.chars().collect::<Vec<_>>(), 0);
        assert_eq!(at("十个"), Some((10, 1)));
        assert_eq!(at("十一个"), Some((11, 2)));
        assert_eq!(at("二十个"), Some((20, 2)));
        assert_eq!(at("九十九"), Some((99, 3)));
        assert_eq!(at("两个"), Some((2, 1)));
        assert_eq!(at("12个"), Some((12, 2)));
        assert_eq!(at("0个"), None);
        assert_eq!(at("个"), None);
    }

    /// Dev r2 (rounds 17-19): a table whose data ends in 2019 outranked the live one for a question asking the latest. With
    /// most tables ending in 2025, a table ending before 2020 loses STALE_PENALTY when the question names no year it ends
    /// at, and keeps its score when it names one (the years it asks decide, not the catalogue's last year): of two titles
    /// that match nearly alike, the shorter, stale one leads for past years and the live one for the latest.
    #[test]
    fn a_stale_table_loses_ground_only_when_the_question_asks_the_latest() {
        let mut raw = small_raw();
        let row = |title: &str, code: &str, end: &str| {
            format!("\"        {title}\"\t\"{code}\"\t\"table\"\t\"\"\t\"\"\t\"2002\"\t\"{end}\"\n")
        };
        raw.toc = format!(
            "\"title\"\t\"code\"\t\"type\"\n\"Database by themes\"\t\"data\"\t\"folder\"\n\"    Society\"\t\"isoc\"\t\"folder\"\n{}{}{}{}",
            row("Households - internet access", "old_access", "2019"),
            row("Households - level of internet access", "live_access", "2025"),
            row("Enterprises - internet access", "firm_access", "2025"),
            row("Individuals - devices used", "devices", "2025"),
        );
        let c = Catalog::from_raw(&raw);
        assert_eq!(c.usual_end, Some(2025));
        let texts = ["households internet access".to_string()];
        let score = |q: &str, id: &str| {
            let r = c.rank(q, &texts);
            let at = r.candidates.iter().position(|x| x.id == id).unwrap();
            (at, r.candidates[at].score)
        };
        let latest = "欧盟各国家庭互联网普及率";
        let past = "2010 年到 2015 年欧盟各国家庭互联网普及率";
        let (old_latest, old_past) = (score(latest, "old_access"), score(past, "old_access"));
        assert!((old_past.1 - old_latest.1 - STALE_PENALTY).abs() < 1e-9);
        assert_eq!(score(latest, "live_access").1, score(past, "live_access").1);
        assert_eq!(
            old_past.0, 0,
            "the closer title leads when the question asks past years"
        );
        assert!(
            score(latest, "live_access").0 < old_latest.0,
            "the live table leads when the question asks the latest"
        );
    }

    /// Dev-set search replay: each row of R2_CASES (qid, question, search texts joined by " | ", wanted ids joined by
    /// ",") ranked on the real catalogue; prints where the first wanted table lands in the five offered and in the
    /// whole order, and the count that reach the five.
    /// L5GEO_DIR=<registry>/l5geo/catalog R2_CASES=<cases.tsv> cargo test l5geo::tests::replay_devset_search -- --include-ignored --nocapture
    #[test]
    #[ignore]
    fn replay_devset_search() {
        let dir = std::path::PathBuf::from(std::env::var("L5GEO_DIR").expect("L5GEO_DIR"));
        let cases = std::fs::read_to_string(std::env::var("R2_CASES").expect("R2_CASES")).unwrap();
        let c = Catalog::load(&dir).unwrap();
        let (mut n, mut hit) = (0, 0);
        for line in cases.lines() {
            let f: Vec<&str> = line.split('\t').collect();
            let texts: Vec<String> = f[2].split(" | ").map(String::from).collect();
            let want: Vec<&str> = f[3].split(',').collect();
            let is_want = |id: &str| want.contains(&id.split('@').next().unwrap());
            let top = c.top5(f[1], &texts, false, None, None);
            let at5 = top.candidates.iter().position(|x| is_want(&x.id));
            let all = c.rank(f[1], &texts).candidates;
            let at = all.iter().position(|x| is_want(&x.id));
            n += 1;
            if at5.is_some() {
                hit += 1;
            }
            let first: Vec<String> = top
                .candidates
                .iter()
                .take(5)
                .map(|x| format!("{}:{:.2}", x.id, x.score))
                .collect();
            let w = at
                .map(|k| {
                    format!(
                        "{}:{:.2}/s{:.1}/v{:.1}",
                        all[k].id, all[k].score, all[k].s, all[k].v
                    )
                })
                .unwrap_or_default();
            println!(
                "R2\t{}\t{}\t{}\t{}\t{}",
                f[0],
                at5.map(|k| (k + 1).to_string()).unwrap_or("-".into()),
                at.map(|k| (k + 1).to_string()).unwrap_or("none".into()),
                w,
                first.join(" ")
            );
        }
        println!("R2SUM in-five {hit}/{n}");
    }

    /// Owner 11-14 18:2x: a 是不是…也 after a leader asked (最 then 的 within four characters) asks the leader's position on
    /// another quantity, the 名次对照 split, and is let through; one asked of two quantities with no leader (dev question n56,
    /// and lookalikes written for this test) is refused as two measures' relation as before.
    #[test]
    fn a_leader_s_position_is_let_through_and_a_correlation_is_still_refused() {
        for q in [
            "东盟各国：人最多的，是不是也最富、最城市化？",
            "欧盟各国中人均GDP最高的，是不是也最长寿？",
        ] {
            assert_eq!(scope_refused_zh(q, 2026), None, "{q}");
        }
        for q in [
            "经济增长越快的国家，碳排放是不是涨得也越快？",
            "人口增长快的国家，是不是排放也快？",
            "出口多的国家是不是失业率也低？",
        ] {
            assert_eq!(
                scope_refused_zh(q, 2026).map(|r| (r.class, r.hit)),
                Some(("two_measures".to_string(), "是不是…也".to_string())),
                "{q}"
            );
        }
        // the 越…越 gap is no 是不是 gap: a leader before it lets nothing through
        assert_eq!(
            scope_refused_zh("最大的几个国家，人口越多排放越多吗？", 2026).map(|r| r.class),
            Some("two_measures".to_string())
        );
    }

    /// Owner 12-01 14:4x: a question about an event or a claim (who promoted or claimed what, what happened, what it means)
    /// is split off before the catalogue is searched (the quantum-code headline went through search, split and table for
    /// 45 s before the stand-in said no table fits); the announcement words a data question also uses (announced, officially announced, just published,
    /// just released, just now, press conference, first time, breakthrough, really; review 12-01: "what happened", as in "what changed") are no hit, and the earlier classes keep
    /// their hits.
    #[test]
    fn an_event_or_a_claim_is_split_off_and_a_data_question_with_announcement_words_is_not() {
        for (q, hit) in [
            ("Claude 刚宣传破解量子密码", "宣传"),
            ("力箭一号首次海上发射一箭三星是怎么回事？", "怎么回事"),
            ("全钙钛矿叠层电池效率提到 30.8% 意味着什么？", "意味着什么"),
            ("腾讯用 AI 从头设计双靶点多肽，突破在哪里？", "突破在哪"),
            ("某公司声称电池效率破了纪录，可信吗？", "声称"),
            ("爆料称某国隐瞒了疫情死亡人数", "爆料"),
        ] {
            let got = scope_refused_zh(q, 2026);
            assert_eq!(
                got.as_ref().map(|r| (r.class.as_str(), r.hit.as_str())),
                Some(("event_claim", hit)),
                "{q}: {got:?}"
            );
            assert!(got.unwrap().reason_zh.contains("文档取数路线在建"));
        }
        for q in [
            "欧盟统计局刚公布的通胀，哪国最高",
            "德国宣布退核后发电结构怎么变",
            "官宣加征关税后中欧贸易额变了多少",
            "刚刚发布的失业率哪国最高",
            "统计局发布会公布的失业率，欧盟各国谁最高",
            "欧盟刚宣布的可再生能源目标，各国现在完成了多少",
            "可再生能源占比首次超过一半的欧盟国家有哪些",
            "人均GDP突破一万美元的国家有哪些",
            "德国电价是不是真的比法国高",
            "各国广告曝光度最高的行业",
            "2015年以来欧盟各国人均碳排放降了多少",
            "德国能源转型：2023 年德国的一次能源从哪里来、最终用在哪里？",
            "过去十年德国发电结构发生了什么变化",
            "2015年以来欧盟各国失业率发生了什么变化",
            // an event asked with a data ask goes on to the search (ScopeClass::unless, owner 12-01)
            "德国电价飙升是怎么回事，各年涨了多少",
            "欧盟碳价创新高意味着什么，近十年走势如何",
            "某公司声称电池效率破了纪录，各国电池产量谁最高？",
        ] {
            assert_eq!(scope_refused_zh(q, 2026), None, "{q}");
        }
        // only event_claim holds unless words: a data ask lets no earlier class's question through
        for c in scope_classes() {
            assert_eq!(c.unless.is_empty(), c.id != "event_claim", "{}", c.id);
        }
        for (q, class) in [
            ("为什么欧盟各国失业率各年不同？", "cause"),
            ("未来十年欧盟各国失业率会怎么变？", "forecast"),
            ("广东和江苏哪个省 2023 年的人均 GDP 更高？", "subnational"),
            ("各国人均收入和预期寿命有没有关系？", "two_measures"),
            ("美国的军费是中国的几倍？", "derived_ratio"),
            ("2025 年第二季度欧盟各国失业率谁最高？", "sub_year"),
            ("你觉得哪个国家的医疗体系最好？", "opinion"),
        ] {
            assert_eq!(
                scope_refused_zh(q, 2026).map(|r| r.class),
                Some(class.to_string()),
                "{q}"
            );
        }
        // an earlier class still takes its question first ("why" is a cause, before the event words)
        assert_eq!(
            scope_refused_zh("为什么说这次宣传意味着什么？", 2026).map(|r| r.class),
            Some("cause".to_string())
        );
    }

    /// The scope classes over a tab-separated question list (group, id, question per line) named by PJ004_SCOPE_QS: prints
    /// one line per refused question and the count per group, for measuring a class change against past questions.
    #[test]
    #[ignore]
    fn scope_classes_over_a_question_list() {
        let Ok(path) = std::env::var("PJ004_SCOPE_QS") else {
            return;
        };
        let text = std::fs::read_to_string(&path).expect("PJ004_SCOPE_QS names a readable file");
        let mut counts: std::collections::BTreeMap<String, (usize, usize)> = Default::default();
        for line in text.lines() {
            let mut f = line.splitn(3, '\t');
            let (Some(group), Some(id), Some(q)) = (f.next(), f.next(), f.next()) else {
                continue;
            };
            let got = scope_refused_zh(q, 2026);
            let e = counts.entry(group.to_string()).or_default();
            e.0 += 1;
            if let Some(r) = got {
                e.1 += 1;
                println!("SCOPEQ {group}\t{id}\t{}\t{}", r.class, r.hit);
            }
        }
        for (group, (n, refused)) in counts {
            println!("SCOPEQSUM {group} {refused}/{n}");
        }
    }

    /// User 11-08 item 1: each whole class the new route cannot answer is refused from the question's words, with two
    /// questions it takes and two lookalikes it leaves (none of them a dev-set question).
    #[test]
    fn a_whole_class_out_of_scope_is_refused_and_its_lookalikes_are_not() {
        let cases: [(&str, [&str; 2], &[&str]); 7] = [
            (
                "cause",
                [
                    "为什么日本的老龄化比韩国更严重？",
                    "德国近十年碳排放下降的原因是什么？",
                ],
                &[
                    "德国、日本、韩国 2023 年的老龄化程度谁最高？",
                    "欧盟各国 2022 年原油进口量谁最多？",
                ],
            ),
            (
                "forecast",
                [
                    "到 2050 年印度人口会超过多少？",
                    "未来十年欧盟各国失业率会怎么变？",
                ],
                &[
                    "2015 年到 2023 年欧盟各国失业率各怎么变？",
                    "2024 年中国、印度的预期寿命谁更高？",
                ],
            ),
            (
                "subnational",
                [
                    "广东和江苏哪个省 2023 年的人均 GDP 更高？",
                    "纽约州和德克萨斯州的人口谁多？",
                ],
                &[
                    "撒哈拉以南非洲和东亚与太平洋地区的婴儿死亡率各降了多少？",
                    "巴黎协定之后，法国、德国的二氧化碳排放各降了多少？",
                    "东盟各国 2023 年城市人口比例谁最高？",
                ],
            ),
            (
                "two_measures",
                [
                    "各国人均收入和预期寿命有没有关系？",
                    "德国、法国、波兰的出生率和死亡率各是多少？",
                ],
                &[
                    "德国、法国、波兰的出生率，2000 年到 2023 年各降了多少？",
                    "印度和中国 2023 年的人口，谁更多？",
                    "2023 年欧盟各国研发支出占 GDP 的比重，谁最高？",
                ],
            ),
            (
                "derived_ratio",
                ["美国的军费是中国的几倍？", "日本人口相当于印度的几分之几？"],
                &[
                    "印度人口 2000 年到 2024 年涨了几倍？",
                    "2024 年德国和法国的人均 GDP 差多少？",
                ],
            ),
            (
                "sub_year",
                [
                    "2025 年第二季度欧盟各国失业率谁最高？",
                    "德国 2026 年 8 月的通胀率是多少？",
                ],
                &[
                    "2025 年欧盟各国失业率谁最高？",
                    "欧盟各国 2023 年的最低月工资谁最高？",
                ],
            ),
            (
                "opinion",
                ["你觉得哪个国家的医疗体系最好？", "欧盟应该提高最低工资吗？"],
                &[
                    "2023 年欧盟各国人均医疗支出谁最高？",
                    "2023 年欧盟各国的最低工资，谁最高？",
                ],
            ),
        ];
        for (class, yes, no) in cases {
            for q in yes {
                let got = scope_refused_zh(q, 2026);
                assert_eq!(
                    got.as_ref().map(|r| r.class.as_str()),
                    Some(class),
                    "{q}: {got:?}"
                );
                assert!(!got.unwrap().reason_zh.is_empty());
            }
            for q in no {
                assert_eq!(scope_refused_zh(q, 2026), None, "{q}");
            }
        }
        // review 11-08: official names and one measure named twice are no class's; 年后 after a past year is no forecast
        for q in [
            "2008年以后欧盟各国失业率怎么变？",
            "1990年后各国碳排放降了多少？",
            "各国道路交通伤害造成的死亡率谁最高？",
            "空气污染导致的死亡率，2019 年哪国最高？",
            "欧盟各国与能源相关的甲烷排放谁最多？",
            "德国失业率和法国失业率谁高？",
            "欧盟通胀率和欧元区通胀率谁高？",
            "北欧各国失业率和南欧各国失业率谁高？",
            "德国失业率和欧盟平均失业率差多少？",
            "德国对东欧出口总量和法国对东欧出口总量谁高？",
            "2000年的失业率和2023年的失业率差多少？",
            "各国6个月以下儿童纯母乳喂养比例谁最高？",
        ] {
            assert_eq!(scope_refused_zh(q, 2026), None, "{q}");
        }
        for (q, class) in [
            ("十年后印度人口会是多少？", "forecast"),
            ("5年后欧盟失业率怎么走？", "forecast"),
            ("2026年以后欧盟失业率怎么走？", "forecast"),
            ("各国失业率和通胀率谁高？", "two_measures"),
            (
                "中国、印度的GDP增长率和人口增长率各是多少？",
                "two_measures",
            ),
            ("各国出口增长率和进口增长率谁高？", "two_measures"),
            ("德国对东欧出口总量和法国出口总量谁高？", "two_measures"),
            ("德国对中国出口总量和法国出口总量谁高？", "two_measures"),
        ] {
            assert_eq!(
                scope_refused_zh(q, 2026).map(|r| r.class),
                Some(class.to_string()),
                "{q}"
            );
        }
        // the clock decides a forecast: 2027 is one in 2026, not in 2027
        assert!(scope_refused_zh("2027 年德国的人口是多少？", 2026).is_some());
        assert_eq!(scope_refused_zh("2027 年德国的人口是多少？", 2027), None);
    }

    /// Owner 11-22 23:59 (let target years through): a future year that is a registered target year is held, with the year, for the page
    /// step to settle; every other future year, a second future year, and a forecast word still refuse outright.
    #[test]
    fn a_target_year_is_held_not_let_through() {
        let held = |q: &str| scope_refused_targets_zh(q, 2026, &[2030, 2050]);
        for (q, year) in [
            (
                "欧盟可再生能源占比这些年怎么变的，离 2030 年目标还有多远",
                2030,
            ),
            ("欧盟温室气体排放离2050年的目标还差多少？", 2050),
            ("2030年欧盟可再生能源目标完成了多少？2030年还差多少？", 2030),
        ] {
            let r = held(q).unwrap_or_else(|| panic!("{q} let through"));
            assert_eq!(
                (r.class.as_str(), r.target_year),
                ("forecast", Some(year)),
                "{q}"
            );
        }
        for q in [
            "欧盟可再生能源占比离 2035 年目标还有多远",
            "2030年和2050年欧盟排放目标各差多少？",
            "预计 2030 年欧盟可再生能源占比是多少？",
            "2030年欧盟失业率和通胀率谁高？",
        ] {
            let r = held(q).unwrap_or_else(|| panic!("{q} let through"));
            assert_eq!(r.target_year, None, "{q}: {r:?}");
        }
        // no registry, nothing held: the same question is refused as before
        let q = "欧盟可再生能源占比这些年怎么变的，离 2030 年目标还有多远";
        assert_eq!(scope_refused_zh(q, 2026).map(|r| r.target_year), Some(None));
        assert_eq!(held("2024年欧盟可再生能源占比是多少？"), None);
    }

    /// User 11-08 item 1's merge condition, run by hand: SCOPE_DEVSET names a JSON list of {id, question, scope} (scope "in"
    /// or "out"); no in-scope question is refused. Prints each refusal. Ignored by default: the dev set is not in the repo.
    #[test]
    #[ignore]
    fn no_in_scope_dev_question_is_refused() {
        let Ok(path) = std::env::var("SCOPE_DEVSET") else {
            return;
        };
        let rows: Vec<serde_json::Value> =
            serde_json::from_str(&std::fs::read_to_string(path).unwrap()).unwrap();
        let (mut out_caught, mut out_all, mut wrong) = (0, 0, Vec::new());
        for r in &rows {
            let (id, q, scope) = (
                r["id"].as_str().unwrap(),
                r["question"].as_str().unwrap(),
                r["scope"].as_str().unwrap(),
            );
            let got = scope_refused_zh(q, 2026);
            if let Some(g) = &got {
                println!("SCOPE {id} {scope} {} {}", g.class, g.hit);
            }
            if scope == "out" {
                out_all += 1;
                out_caught += got.is_some() as usize;
            } else if got.is_some() {
                wrong.push(id.to_string());
            }
        }
        println!(
            "SCOPE out caught {out_caught}/{out_all}, in refused {}",
            wrong.len()
        );
        assert!(wrong.is_empty(), "in-scope questions refused: {wrong:?}");
    }
}
