//! The answer plan (v5 design works/v5-answer-plan-design.md; on the flow through the knowledge group's split_ask and
//! answer_plan requests, the shape step of next_flow prepare_claims): a Chinese
//! question read by rule, with no model, into the places, the years, the quantity and the relation the page has to prove,
//! and the one sentence the page has to prove with its numbers left as placeholders (the program fills them from the
//! fetched rows, as it fills every number). The relations are the owner's nine of 2026-11-13, after the FT Visual
//! Vocabulary: what the question asks the page to show, not which chart draws it. A plan holds blocks, one sentence each;
//! a question takes one block unless the model answers one of the many-block shapes. The replay below prints the plans of a
//! question list, so they are judged against the rubrics before any flow code changes.

use serde::{Deserialize, Serialize};

use crate::l5geo::{
    asked_zh, asked_zh_in_order, group_aggregate_zh, listed_aggregates, question_span,
    rank_asked_zh, Catalog, Place,
};
// the visual group's word tables for a question's number (vocabulary only, rule one): its numerals, the words that make
// it an approximate, the characters that end its unit
use crate::next_facts::{
    QUESTION_NUMBER_VAGUE_AFTER, QUESTION_NUMBER_VAGUE_BEFORE, QUESTION_UNIT_STOPS,
    QUESTION_ZH_NUMERALS,
};

/// The years a question names (l5geo question_span, the knowledge group's own reading): from a year to a year, or on to
/// the latest (None); none named. The last n years (近十年, 过去 5 年) are read here as from n before the latest, written
/// (-n, None).
pub type Years = Option<(i32, Option<i32>)>;

/// The years of a question: question_span's, else the last n years the question asks, as (-n, None); none named (the
/// latest) for 最近一年 (owner 11-16 13:1x item 1: the latest year, not a change over one year). A question that asks the
/// last n years and names one year inside them (近二十年 … 2015 年那一年) asks the span, the year a point in it (item 2).
pub fn years_of(question: &str) -> Years {
    let q: String = question.chars().filter(|c| !c.is_whitespace()).collect();
    let last = last_years(&q);
    match question_span(question) {
        Some((a, Some(b))) if a == b && last.is_some_and(|n| n > 1) => {}
        Some(span) => return Some(span),
        None => {}
    }
    match last {
        Some(n) if n > 0 => Some((-n, None)),
        _ => None,
    }
}

/// The last n years a question asks: a count of years after 近, 过去 or 最近 (近十年, 过去 5 年), or before 年来, 年变化 or
/// 年的变化 (十年来, 五年来, 十年变化; owner 11-16 13:1x item 2); 0 for 最近一年, the latest year. A count is one or two
/// digits or Chinese numerals, so a calendar year (2010 年来) is none.
fn last_years(q: &str) -> Option<i32> {
    const NUMERALS: &str = "一二两三四五六七八九十";
    let count = |num: &str| -> Option<i32> {
        if num.chars().all(|c| c.is_ascii_digit()) {
            return num.parse::<i32>().ok().filter(|_| num.len() <= 2);
        }
        let d = |c: char| {
            "零一二三四五六七八九"
                .find(c)
                .map(|i| (i / 3) as i32)
                .or((c == '两').then_some(2))
        };
        let c: Vec<char> = num.chars().collect();
        match c.as_slice() {
            ['十'] => Some(10),
            [a] => d(*a),
            ['十', b] => d(*b).map(|b| 10 + b),
            [a, '十'] => d(*a).map(|a| a * 10),
            [a, '十', b] => Some(d(*a)? * 10 + d(*b)?),
            _ => None,
        }
    };
    let is_num = |c: char| c.is_ascii_digit() || NUMERALS.contains(c);
    for mark in ["最近", "过去", "近"] {
        let Some(i) = q.find(mark) else { continue };
        let rest = &q[i + mark.len()..];
        let num: String = rest.chars().take_while(|c| is_num(*c)).collect();
        if num.is_empty() || !rest[num.len()..].starts_with('年') {
            continue;
        }
        if let Some(n) = count(&num) {
            return Some(if mark == "最近" && n == 1 { 0 } else { n });
        }
    }
    for tail in ["年来", "年变化", "年的变化"] {
        for (i, _) in q.match_indices(tail) {
            let before: Vec<char> = q[..i].chars().rev().take_while(|c| is_num(*c)).collect();
            let num: String = before.into_iter().rev().collect();
            if let Some(n) = (!num.is_empty()).then(|| count(&num)).flatten() {
                return Some(n);
            }
        }
    }
    None
}

/// What a question asks the page to show (the owner's list, 11-13): one place against each of the others, a ranking or a
/// place's position in it, a change over time, the year a place catches up with another or crosses a line, the parts of a
/// whole, a total, a spread, a flow between stages, where on a map.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Rel {
    Deviation = 1,
    Ranking = 2,
    Change = 3,
    Threshold = 4,
    Composition = 5,
    Magnitude = 6,
    Distribution = 7,
    Flow = 8,
    Location = 9,
}

/// The relation a page recipe answers (shape_registry::Relation) for each of these that a recipe draws: the table the
/// flow gives a block's page picks its recipe by it (a rank block is drawn as a ranking, not as the change its rows also
/// hold). A relation with no row here leaves the recipe to the table step's relation.
pub const RECIPE_RELATIONS: [(Rel, crate::shape_registry::Relation); 6] = [
    (Rel::Ranking, crate::shape_registry::Relation::Ranking),
    (Rel::Change, crate::shape_registry::Relation::Change),
    (
        Rel::Composition,
        crate::shape_registry::Relation::Composition,
    ),
    (Rel::Flow, crate::shape_registry::Relation::Flow),
    (Rel::Location, crate::shape_registry::Relation::Map),
    (
        Rel::Distribution,
        crate::shape_registry::Relation::Distribution,
    ),
];

/// What the block's sentence asserts within its relation: the highest, the lowest, both, the first n, one named place's
/// position, every place's own value or change, the largest rise or fall, the first year past a line, the largest part or
/// flow, the total.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Focus {
    Max,
    Min,
    MaxMin,
    Top(usize),
    Bottom(usize),
    Position(String),
    Each,
    MostUp,
    MostDown,
    MostMoved,
    FirstPast,
    LargestPart,
    LargestFlow,
    Total,
    Against(String),
    /// A group's own whole, the year it first passed the line (a block of a many-block plan).
    WholeFirstPast,
    /// Each member's year past the line: how many were past it at the first year, how many crossed after.
    EachFirstPast,
    /// The members still below the line at the last year: the nearest and the lowest.
    BelowRest,
}

/// A later 名次对照 block's focus: the first block's highest place (plan_for), whose place the block's page says.
pub const FIRST_LEADER: &str = "{b1.max.name}";

/// One block: what it proves and the sentence it proves, numbers as {placeholders}.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Block {
    pub rel: Rel,
    pub focus: Focus,
    /// The places read (iso2, or a World Bank aggregate's code), in question order.
    pub places: Vec<String>,
    /// The words the question names them with.
    pub place_words: Vec<String>,
    /// The years named: from and to (None: on to the latest), or none (the table's latest).
    pub years: Years,
    /// The quantity families asked (measure-families.json ids) and their printed names.
    pub quantity: Vec<(String, String)>,
    pub sentence: String,
}

/// A plan: the blocks in reading order. One block, unless the question takes one of the three many-block shapes (Shape).
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Plan {
    pub blocks: Vec<Block>,
    /// One block for a question the shapes did not take (a none reply, or slots the question cannot fill): the page says
    /// it answers only part of the question.
    pub partial: bool,
}

/// Words that are a measure's name and hold a change or total word that is no change or total asked (人口增长率 is a level).
const LEVEL_NAMES_ZH: [&str; 10] = [
    "增速",
    "增长率",
    "增长速度",
    "总和生育率",
    "降水",
    "降雨",
    "减贫",
    "增加值",
    "涨幅榜",
    "最低工资",
];
const THRESHOLD_ZH: [&str; 7] = ["跨过", "越过", "突破", "过线", "追上", "赶上", "首次超过"];
const FLOW_ZH: [&str; 7] = [
    "流向",
    "去向",
    "流到",
    "用到哪",
    "从哪来",
    "来源到",
    "到各部门",
];
const COMPOSITION_ZH: [&str; 7] = [
    "构成",
    "结构",
    "组成",
    "由哪些",
    "各占",
    "份额",
    "占多大比重",
];
const MAGNITUDE_ZH: [&str; 5] = ["合计", "总共", "一共", "加起来", "加在一起"];
const DEVIATION_ZH: [&str; 12] = [
    "多多少",
    "少多少",
    "差多少",
    "差几",
    "高多少",
    "低多少",
    "长多少",
    "短多少",
    "高出",
    "相差",
    "长寿多少",
    "领先多少",
];
const CHANGE_ZH: [&str; 16] = [
    "变化",
    "怎么变",
    "变了",
    "以来",
    "走势",
    "趋势",
    "涨",
    "降",
    "增",
    "减",
    "升",
    "跌",
    "提高",
    "扩大",
    "缩小",
    "翻",
];
const LOCATION_ZH: [&str; 3] = ["地图", "地理分布", "分布在哪"];
const DISTRIBUTION_ZH: [&str; 2] = ["分布", "差异多大"];
/// The second place at the top or at the bottom a question compares with (asks_second).
const SECOND_HIGH_ZH: [&str; 5] = ["第二高", "第二多", "第二大", "第二快", "次高"];
/// A second place named with no end: the end the question asks about (the bottom's when it asks for the lowest).
const SECOND_ANY_ZH: [&str; 2] = ["第二名", "第二位"];
const SECOND_LOW_ZH: [&str; 5] = ["倒数第二", "第二低", "第二少", "第二小", "次低"];
const MAX_ZH: [&str; 10] = [
    "最高", "最多", "最大", "最快", "最长", "最贵", "最富", "领先", "居首", "第一",
];
const MIN_ZH: [&str; 8] = [
    "最低",
    "最少",
    "最小",
    "最慢",
    "最短",
    "最便宜",
    "最穷",
    "垫底",
];
const UP_ZH: [&str; 6] = ["涨", "升", "增", "提高", "扩大", "翻"];
const DOWN_ZH: [&str; 5] = ["降", "减", "跌", "缩小", "下滑"];

fn any(text: &str, words: &[&str]) -> bool {
    words.iter().any(|w| text.contains(w))
}

/// The question without its spaces and without the measure names that hold a change or total word.
fn plain(question: &str) -> String {
    let mut q: String = question.chars().filter(|c| !c.is_whitespace()).collect();
    for n in LEVEL_NAMES_ZH {
        q = q.replace(n, &"\u{3000}".repeat(n.chars().count()));
    }
    q
}

/// The count a question's characters spell from `at` on (3, the numeral twelve, the word for two): its digits or its Chinese numerals up to ninety-nine,
/// with the number of characters it took; None when no count starts there.
fn count_at(chars: &[char], at: usize) -> Option<(usize, usize)> {
    let digit = |c: char| {
        "零一二三四五六七八九"
            .find(c)
            .map(|i| i / 3)
            .or((c == '两').then_some(2))
    };
    let rest: String = chars
        .get(at..)?
        .iter()
        .take_while(|c| c.is_ascii_digit() || "一二两三四五六七八九十".contains(**c))
        .collect();
    let len = rest.chars().count();
    if len == 0 {
        return None;
    }
    if let Ok(n) = rest.parse::<usize>() {
        return Some((n, len));
    }
    let r: Vec<char> = rest.chars().collect();
    match r.as_slice() {
        ['十'] => Some(10),
        [a] => digit(*a),
        ['十', b] => digit(*b).map(|b| 10 + b),
        [a, '十'] => digit(*a).map(|a| a * 10),
        [a, '十', b] => digit(*a).zip(digit(*b)).map(|(a, b)| a * 10 + b),
        _ => None,
    }
    .map(|n| (n, len))
}

/// The first count after the Chinese word for "top" or "bottom" (top five, top 3), as in a top or bottom n.
fn count_after(q: &str, mark: char) -> Option<usize> {
    let chars: Vec<char> = q.chars().collect();
    chars
        .iter()
        .enumerate()
        .filter(|(_, c)| **c == mark)
        .find_map(|(i, _)| count_at(&chars, i + 1).map(|(n, _)| n))
}

/// The count right after a highest or lowest word, with a counter after it (the highest three, the lowest five, the slowest 3,
/// each with its counter word): the first n at one end, and whether it is the low end. A count without a counter (the
/// highest in 2023, the number followed by the word for year) is not one.
fn count_after_extreme(q: &str) -> Option<(usize, bool)> {
    let chars: Vec<char> = q.chars().collect();
    let ends = MAX_ZH
        .iter()
        .map(|w| (w, false))
        .chain(MIN_ZH.iter().map(|w| (w, true)));
    ends.filter_map(|(w, low)| {
        q.find(w)
            .map(|b| (q[..b].chars().count() + w.chars().count(), low))
    })
    .find_map(|(at, low)| {
        let at = at + usize::from(chars.get(at) == Some(&'的'));
        let (n, len) = count_at(&chars, at)?;
        "个名位国家"
            .contains(*chars.get(at + len)?)
            .then_some((n, low))
    })
}

/// The relation a question asks, by its words, in a fixed order: a line or catching up first, then a flow, the parts of a
/// whole, a total, one place against the others, a change, a map, a spread; a ranking when none of them is asked.
pub fn relation(question: &str) -> Rel {
    let q = plain(question);
    let year_range = matches!(years_of(question), Some((a, Some(b))) if a < b)
        || matches!(years_of(question), Some((_, None)));
    if any(&q, &THRESHOLD_ZH) || (q.contains("哪年") && any(&q, &["超过", "达到", "高于", "低于"]))
    {
        Rel::Threshold
    } else if any(&q, &FLOW_ZH) {
        Rel::Flow
    } else if any(&q, &COMPOSITION_ZH) {
        Rel::Composition
    } else if any(&q, &MAGNITUDE_ZH) {
        Rel::Magnitude
    } else if any(&q, &DEVIATION_ZH) {
        Rel::Deviation
    } else if any(&q, &CHANGE_ZH) || (year_range && !q.contains("各年") && !q.contains("每年"))
    {
        Rel::Change
    } else if any(&q, &LOCATION_ZH) {
        Rel::Location
    } else if any(&q, &DISTRIBUTION_ZH) {
        Rel::Distribution
    } else {
        Rel::Ranking
    }
}

/// The words that hold a member against a number the question gives, before the number, and the comparison each asks
/// (next_facts THRESHOLD_OPS): more than, at least, less than, at most. A word that holds another is listed first (at-most word (not exceed)
/// before exceed), and the first that stands right before a number (one space allowed) is the question's.
const LEVEL_BEFORE_ZH: [(&str, &str); 14] = [
    ("不超过", "le"),
    ("不高于", "le"),
    ("不多于", "le"),
    ("不低于", "ge"),
    ("不少于", "ge"),
    ("至少", "ge"),
    ("超过", "gt"),
    ("高于", "gt"),
    ("大于", "gt"),
    ("多于", "gt"),
    ("低于", "lt"),
    ("少于", "lt"),
    ("小于", "lt"),
    ("不到", "lt"),
];
/// The words after a number (and its unit) that hold a member against it: at or above it, at or below it ("and above" word and "and below" word
/// take the number in, as Chinese statutes read them).
const LEVEL_AFTER_ZH: [(&str, &str); 2] = [("以上", "ge"), ("以下", "le")];
/// The words that ask which members, or how many, are past the line.
const LEVEL_WHICH_ZH: [&str; 7] = ["哪些", "哪几", "哪个", "几个", "多少个", "谁", "有几"];

/// A level threshold a question asks its members against (members with a quantity above or below a number the question
/// gives, at one year): the comparison (gt, ge, lt, le), where the number starts (`at`, a character index of the question
/// as written) and the number exactly as the question writes it (`span`, next_facts question_number's rule: Arabic digits,
/// commas between groups of three, one point, then wan (10^4) or yi (10^8), a space allowed before it; or Chinese numerals only, one-wan),
/// standing alone (no approximate: approx-one-wan, one-wan-and-more), its value as plain digits the program computes from the span, and the
/// question it is read from (the visual group holds the span to it).
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub struct LevelLine {
    pub op: &'static str,
    pub at: usize,
    pub span: String,
    pub value: String,
    pub question: String,
}

/// The value of a number as a question writes it, as plain digits (no comma, no word; at most one point, no trailing zero
/// after it), by the rule the visual group checks a request constant by (next_facts question_number, its own reading, which
/// the tests hold this one to): Arabic digits, all together or a comma between each group of three; at most one point with
/// digits after it; then, a space allowed before it, at most one of wan (10^4) (10^4) or yi (10^8) (10^8). Or a whole number in Chinese
/// numerals only (zh_number). None for anything else.
fn written_number(span: &str) -> Option<String> {
    if span
        .chars()
        .next()
        .is_some_and(|c| QUESTION_ZH_NUMERALS.contains(c))
    {
        return zh_number(span).map(|v| v.to_string());
    }
    let (num, shift) = if let Some(h) = span.strip_suffix('万') {
        (h.strip_suffix(' ').unwrap_or(h), 4)
    } else if let Some(h) = span.strip_suffix('亿') {
        (h.strip_suffix(' ').unwrap_or(h), 8)
    } else {
        (span, 0)
    };
    let (int, frac) = num.split_once('.').unwrap_or((num, ""));
    if num.contains('.') && (frac.is_empty() || !frac.chars().all(|c| c.is_ascii_digit())) {
        return None;
    }
    let groups: Vec<&str> = int.split(',').collect();
    let digits_only = groups
        .iter()
        .all(|g| !g.is_empty() && g.chars().all(|c| c.is_ascii_digit()));
    let grouped = groups.len() == 1
        || ((1..=3).contains(&groups[0].len()) && groups[1..].iter().all(|g| g.len() == 3));
    if !digits_only || !grouped {
        return None;
    }
    let mut frac: Vec<char> = frac.chars().collect();
    let mut int: String = groups.concat();
    for _ in 0..shift {
        int.push(if frac.is_empty() { '0' } else { frac.remove(0) });
    }
    let int = int.trim_start_matches('0');
    let frac: String = frac.into_iter().collect();
    let frac = frac.trim_end_matches('0');
    match (int.is_empty(), frac.is_empty()) {
        (true, true) => Some("0".into()),
        (true, false) => Some(format!("0.{frac}")),
        (false, true) => Some(int.to_string()),
        (false, false) => Some(format!("{int}.{frac}")),
    }
}

/// The Chinese digits yi (1) to jiu (9) (index + 1 their value), er (2) written as liang (2) too.
const ZH_DIGITS: &str = "一二三四五六七八九";

/// Whether a number in Chinese numerals may begin with the character: a digit (yi (1) to jiu (9), liang (2)) or shi (10) (ten-five, ten-wan).
fn zh_starts(c: char) -> bool {
    ZH_DIGITS.contains(c) || c == '两' || c == '十'
}

/// The value of a whole number in Chinese numerals, read the other way round from the visual group's reading (next_facts
/// question_zh_number, whose grammar is the rule; the tests hold the two alike): liang (2) only before bai (100), qian (1000), wan (10^4) or yi (10^8) and read as
/// er (2); at least one place or group word; the value summed loosely (zh_loose), then the span held to the ways that value is
/// written (zh_written), or, its last digit right after bai (100), qian (1000), wan (10^4) or yi (10^8), the span with the place one lower added (one-wan-five is
/// one-wan-five-thousand). None when neither holds.
fn zh_number(span: &str) -> Option<u128> {
    let c: Vec<char> = span.chars().collect();
    if c.iter()
        .enumerate()
        .any(|(i, ch)| *ch == '两' && !matches!(c.get(i + 1), Some('百' | '千' | '万' | '亿')))
    {
        return None;
    }
    let norm: String = c
        .iter()
        .map(|ch| if *ch == '两' { '二' } else { *ch })
        .collect();
    if !norm.chars().any(|ch| "十百千万亿".contains(ch)) {
        return None;
    }
    let held = |s: &str| zh_loose(s).filter(|v| zh_written(*v).iter().any(|w| w == s));
    held(&norm).or_else(|| {
        let [.., before, word, last] = c.as_slice() else {
            return None;
        };
        // after wan (10^4) or yi (10^8) only when a digit stands right before it (one-wan-five, liang-wan-five; ten-wan-five and one-hundred-wan-five may read either way)
        let ones = ZH_DIGITS.contains(*before) || *before == '两';
        let lower = match *word {
            '百' => "十",
            '千' => "百",
            '万' if ones => "千",
            '亿' if ones => "千万",
            _ => return None,
        };
        if !ZH_DIGITS.contains(*last) {
            return None;
        }
        held(&format!("{norm}{lower}"))
    })
}

/// A Chinese numeral's value summed with no rule on its order (zh_number holds it to its writing after): each digit times
/// the place word after it, the terms before wan (10^4) times 10^4, everything before yi (10^8) times 10^8; ling (zero) skipped; two digits in a
/// row, a place word with no digit (but shi (10) first), or a group word with nothing before it: none.
fn zh_loose(s: &str) -> Option<u128> {
    let (mut total, mut group, mut digit) = (0u128, 0u128, None::<u128>);
    for (i, ch) in s.chars().enumerate() {
        match ch {
            '零' => {}
            '十' | '百' | '千' => {
                let unit = match ch {
                    '十' => 10,
                    '百' => 100,
                    _ => 1000,
                };
                group += unit
                    * match digit.take() {
                        Some(d) => d,
                        None if ch == '十' && i == 0 => 1,
                        None => return None,
                    };
            }
            '万' | '亿' => {
                group += digit.take().unwrap_or(0);
                if group == 0 {
                    return None;
                }
                total = if ch == '亿' {
                    (total + group) * 100_000_000
                } else {
                    total + group * 10_000
                };
                group = 0;
            }
            _ => {
                if digit.is_some() {
                    return None;
                }
                digit = Some(ZH_DIGITS.chars().position(|x| x == ch)? as u128 + 1);
            }
        }
    }
    Some(total + group + digit.unwrap_or(0))
}

/// The ways a whole number from 1 to under 10^12 is written in Chinese numerals (er (2) for 2): groups of four places under
/// yi (10^8), wan (10^4) and the ones, each place's digit and word, ling (zero) once for each run of empty places between two written ones (across
/// an empty group too), and a group that opens at its qian (1000) right after the group above written with or without ling (zero); one-ten first
/// also as shi (10). Empty for any other number.
fn zh_written(v: u128) -> Vec<String> {
    let groups = [
        (v / 100_000_000, "亿"),
        (v / 10_000 % 10_000, "万"),
        (v % 10_000, ""),
    ];
    if v == 0 || groups[0].0 >= 10_000 {
        return Vec::new();
    }
    let digit = |d: u128| {
        "零一二三四五六七八九"
            .chars()
            .nth(d as usize)
            .unwrap_or('零')
    };
    let mut out = Vec::new();
    for mask in 0..4u32 {
        let mut s = String::new();
        let (mut gap, mut boundary) = (false, 0);
        for (g, word) in groups {
            if g == 0 {
                gap |= !s.is_empty();
                continue;
            }
            if !s.is_empty() {
                let opens_full = g >= 1000 && !gap;
                if !opens_full || mask & (1 << boundary) != 0 {
                    s.push('零');
                }
                boundary += 1;
            }
            let (mut started, mut skipped) = (false, false);
            for (d, place) in [g / 1000, g / 100 % 10, g / 10 % 10, g % 10]
                .into_iter()
                .zip(["千", "百", "十", ""])
            {
                if d == 0 {
                    skipped |= started;
                    continue;
                }
                if skipped {
                    s.push('零');
                    skipped = false;
                }
                s.push(digit(d));
                s.push_str(place);
                started = true;
            }
            s.push_str(word);
            gap = false;
        }
        if let Some(rest) = s.strip_prefix("一十") {
            out.push(format!("十{rest}"));
        }
        out.push(s);
    }
    out.sort();
    out.dedup();
    out
}

/// Whether the number written at chars[from..stop] stands alone (the visual group's rule, next_facts
/// question_number_alone, over the same word tables; the tests hold the two alike): no digit, Chinese numeral, dian (point), or comma
/// or point beside a digit right before or after it, nor wan (10^4) or yi (10^8) one space after it; no approximate word right before it
/// (one space skipped, QUESTION_NUMBER_VAGUE_BEFORE) or within its unit words (QUESTION_NUMBER_VAGUE_AFTER).
fn stands_alone(chars: &[char], from: usize, stop: usize) -> bool {
    let at = |i: Option<usize>| i.and_then(|i| chars.get(i)).copied();
    let numeral = |c: char| c.is_ascii_digit() || c == '点' || QUESTION_ZH_NUMERALS.contains(c);
    let digit = |c: Option<char>| c.is_some_and(|c| c.is_ascii_digit());
    let (b1, b2) = (at(from.checked_sub(1)), at(from.checked_sub(2)));
    let (a1, a2) = (at(Some(stop)), at(Some(stop + 1)));
    if stop <= from
        || stop > chars.len()
        || b1.is_some_and(numeral)
        || a1.is_some_and(numeral)
        || (matches!(b1, Some(',' | '.')) && digit(b2))
        || (matches!(a1, Some(',' | '.')) && digit(a2))
        || (a1 == Some(' ') && matches!(a2, Some('万' | '亿')))
    {
        return false;
    }
    let near = if b1 == Some(' ') { b2 } else { b1 };
    if near.is_some_and(|c| QUESTION_NUMBER_VAGUE_BEFORE.contains(&c)) {
        return false;
    }
    let tail = &chars[stop..];
    let tail = tail.strip_prefix(&[' ']).unwrap_or(tail);
    let unit: String = tail
        .iter()
        .take_while(|c| {
            !c.is_ascii_digit() && !c.is_whitespace() && !QUESTION_UNIT_STOPS.contains(**c)
        })
        .take(8)
        .collect();
    !QUESTION_NUMBER_VAGUE_AFTER.iter().any(|w| unit.contains(w))
}

/// The level threshold a question asks (LevelLine), by its words: a comparison word right before a number the rule reads,
/// or a number followed within its unit (at most eight characters) by "and above" word or "and below" word, in a question that asks which members
/// or how many (LEVEL_WHICH_ZH). Not the year a place first passes a line (relation Threshold: "which year", "cross over", "first exceed": that is
/// a change over time), not a number that is a year (followed by "year" word) or a count of places ("top five"). None when it asks none.
pub fn level_line(question: &str) -> Option<LevelLine> {
    if relation(question) == Rel::Threshold || !any(question, &LEVEL_WHICH_ZH) {
        return None;
    }
    let chars: Vec<char> = question.chars().collect();
    // the number the rule reads from `from` on, as written: (span, value), or none
    let number_at = |from: usize| -> Option<(String, String)> {
        let stop = if chars.get(from).is_some_and(|c| zh_starts(*c)) {
            // a number in Chinese numerals: the whole run of them
            from + chars[from..]
                .iter()
                .take_while(|c| QUESTION_ZH_NUMERALS.contains(**c))
                .count()
        } else {
            let mut end = from;
            while end < chars.len()
                && (chars[end].is_ascii_digit() || chars[end] == ',' || chars[end] == '.')
            {
                end += 1;
            }
            // a comma or a point at the end is the sentence's, not the number's
            while end > from && matches!(chars[end - 1], ',' | '.') {
                end -= 1;
            }
            if end == from {
                return None;
            }
            let mut stop = end;
            let skip = usize::from(chars.get(end) == Some(&' '));
            if matches!(chars.get(end + skip), Some('万' | '亿')) {
                stop = end + skip + 1;
            }
            stop
        };
        // a year (2024 "year" word) or a count of the places (5 "count" word) is no threshold
        let next = chars[stop..].iter().find(|c| **c != ' ');
        if matches!(next, Some('年' | '个' | '名' | '位' | '国')) {
            return None;
        }
        // part of a longer number, or an approximate (approx-one-wan, one-wan-and-more): no threshold
        if !stands_alone(&chars, from, stop) {
            return None;
        }
        let span: String = chars[from..stop].iter().collect();
        written_number(&span).map(|v| (span, v))
    };
    for i in 0..chars.len() {
        let head: String = chars[i..].iter().collect();
        if let Some((w, op)) = LEVEL_BEFORE_ZH.iter().find(|(w, _)| head.starts_with(w)) {
            let from = i + w.chars().count();
            let from = from + usize::from(chars.get(from) == Some(&' '));
            if let Some((span, value)) = number_at(from) {
                return Some(LevelLine {
                    op,
                    at: from,
                    span,
                    value,
                    question: question.to_string(),
                });
            }
        }
    }
    for (i, c) in chars.iter().enumerate() {
        let first = c.is_ascii_digit() || zh_starts(*c);
        if !first
            || (i > 0
                && (chars[i - 1].is_ascii_digit()
                    || matches!(chars[i - 1], ',' | '.')
                    || QUESTION_ZH_NUMERALS.contains(chars[i - 1])))
        {
            continue;
        }
        let Some((span, value)) = number_at(i) else {
            continue;
        };
        let tail: String = chars[i + span.chars().count()..].iter().take(10).collect();
        if let Some((_, op)) = LEVEL_AFTER_ZH.iter().find(|(w, _)| {
            tail.find(w).is_some_and(|b| {
                tail[..b].chars().count() <= 8 && !tail[..b].contains(['的', '，', ','])
            })
        }) {
            return Some(LevelLine {
                op,
                at: i,
                span,
                value,
                question: question.to_string(),
            });
        }
    }
    None
}

/// Whether the question asks for the lowest of its places (the lowest one or the last n), by its words: the focus of its
/// relation (relation, focus) is Min or Bottom. A question that asks both ends (MaxMin), a change, or anything else: false.
pub fn asks_lowest(question: &str) -> bool {
    matches!(
        focus(question, relation(question), None),
        Focus::Min | Focus::Bottom(_)
    )
}

/// The first n at one end a question asks for (the first three, the highest five, the last three from the bottom, the lowest five), by its words: the focus of its
/// relation is Top(n) or Bottom(n), with whether it is the low end. Anything else (the highest one, both ends, a change): None.
pub fn asks_top(question: &str) -> Option<(usize, bool)> {
    match focus(question, relation(question), None) {
        Focus::Top(n) => Some((n, false)),
        Focus::Bottom(n) => Some((n, true)),
        _ => None,
    }
}

/// Whether the question asks how its places fell (how much did each fall, which fell the most, how much did it decrease): a change asked (its relation Change) with a
/// falling word (DOWN_ZH) and no rising word (UP_ZH), by its words. A change page leads with the largest fall then, not with a
/// rise that ties or outnumbers the falls (dev e11, rounds 17-19: "how much did each fall" over two rises and two falls led with a rise).
pub fn asks_fall(question: &str) -> bool {
    let q = plain(question);
    relation(question) == Rel::Change && any(&q, &DOWN_ZH) && !any(&q, &UP_ZH)
}

/// Whether the question asks where one place stands in its ranking (what rank, ranks at, position): the focus of its relation is Position.
pub fn asks_position(question: &str) -> bool {
    matches!(
        focus(question, relation(question), None),
        Focus::Position(_)
    )
}

/// Whether the question asks for the total of its places (合计, 总共: the relation Magnitude, its focus Total), by its words.
pub fn asks_total(question: &str) -> bool {
    relation(question) == Rel::Magnitude
}

/// The second place a question compares its end with, by its words (SECOND_HIGH_ZH: the top's; SECOND_LOW_ZH: the
/// bottom's; SECOND_ANY_ZH: the end the question asks about, the bottom's when it asks for the lowest, asks_lowest):
/// Some(false) at the top, Some(true) at the bottom. None when it names no second place, or when it asks for
/// the first n at one end (asks_top: that page draws only those n and says its end against its neighbour).
pub fn asks_second(question: &str) -> Option<bool> {
    if asks_top(question).is_some() {
        return None;
    }
    let q = plain(question);
    if any(&q, &SECOND_LOW_ZH) {
        Some(true)
    } else if any(&q, &SECOND_HIGH_ZH) {
        Some(false)
    } else if any(&q, &SECOND_ANY_ZH) {
        Some(asks_lowest(question))
    } else {
        None
    }
}

/// Words that ask which of the places compared is the higher (a comparison of two or three, not an end of a ranking).
const HIGHER_ZH: [&str; 10] = [
    "更高",
    "更大",
    "更多",
    "较高",
    "较大",
    "较多",
    "谁高",
    "高多少",
    "高出",
    "领先多少",
];
/// Words that ask which of the places compared is the lower.
const LOWER_ZH: [&str; 10] = [
    "更低",
    "更小",
    "更少",
    "较低",
    "较小",
    "较少",
    "谁低",
    "低多少",
    "低出",
    "落后多少",
];

/// What a story page's findings read of the question as plain data (12-06 asks 1 and 5), read by rule from its words: the
/// direction it asks its places in (`direction`: "max" the highest, "min" the lowest, "higher" or "lower" the higher or the
/// lower of the places compared; None when it asks none, or both ends), the time it asks over (`period`: "single" one
/// year, "span" a run of years; None when it names none) and the member groups it names as its scope (`groups`, the
/// aggregate codes of scope_groups; empty when it names none, and the page's scope is then its table's default whole).
#[derive(Clone, Debug, Default, PartialEq, Eq, Serialize)]
pub struct AskedWays {
    pub direction: Option<&'static str>,
    pub period: Option<&'static str>,
    pub groups: Vec<&'static str>,
}

/// The direction, the period and the scope groups a question asks (AskedWays).
pub fn asked_ways(question: &str) -> AskedWays {
    AskedWays {
        direction: asked_direction(question),
        period: asked_period(question),
        groups: scope_groups(question),
    }
}

/// The member groups a question may scope its places by, each word with the Eurostat aggregate whose member list (the
/// knowledge group's eu-members.tsv) is the group's: the euro area (euro-area word, European Monetary Union word, euro area, eurozone) EA20 and the EU
/// (EU word, European Union word) EU27_2020. A word with "non-" word before it ("non-EU countries") or "outside" word or "beyond" word after it names what is outside the group,
/// no scope.
const SCOPE_GROUPS_ZH: [(&str, &str); 6] = [
    ("欧元区", "EA20"),
    ("欧洲货币联盟", "EA20"),
    ("euroarea", "EA20"),
    ("eurozone", "EA20"),
    ("欧盟", "EU27_2020"),
    ("欧洲联盟", "EU27_2020"),
];

/// The aggregate codes of the member groups the question names as its scope (SCOPE_GROUPS_ZH), each once, in that list's
/// order: a question about Germany and France names none (their scope is the table's default whole, never the euro area
/// because both are in it); one that says euro-area word names EA20.
pub fn scope_groups(question: &str) -> Vec<&'static str> {
    let q: String = question
        .chars()
        .filter(|c| !c.is_whitespace())
        .flat_map(char::to_lowercase)
        .collect();
    let mut codes: Vec<&'static str> = Vec::new();
    for (word, code) in SCOPE_GROUPS_ZH {
        let scoped = q.match_indices(word).any(|(at, _)| {
            let after = &q[at + word.len()..];
            !q[..at].ends_with('非') && !after.starts_with("以外") && !after.starts_with("之外")
        });
        if scoped && !codes.contains(&code) {
            codes.push(code);
        }
    }
    codes
}

/// The direction a question asks its places in, by its relation and its focus (relation, focus) and its words: a change asked
/// by its rise or its fall (a rising or falling word, UP_ZH and DOWN_ZH, outside a measure's name) and a line, a whole's
/// parts, a flow or a total ask none; else an end of a ranking (the highest or the first n: "max"; the lowest or the last n:
/// "min"; both ends: none; a deviation of one place against the others asks no end), else a comparison (HIGHER_ZH: "higher";
/// LOWER_ZH: "lower"; both: none).
pub fn asked_direction(question: &str) -> Option<&'static str> {
    let q = plain(question);
    let rel = relation(question);
    match rel {
        Rel::Threshold | Rel::Composition | Rel::Flow | Rel::Magnitude => return None,
        Rel::Change if any(&q, &UP_ZH) || any(&q, &DOWN_ZH) => return None,
        _ => {}
    }
    let end = match rel {
        Rel::Ranking | Rel::Distribution | Rel::Location => match focus(question, rel, None) {
            Focus::Top(_) => Some(false),
            Focus::Bottom(_) => Some(true),
            _ => None,
        },
        _ => None,
    };
    let ends = rel != Rel::Deviation;
    let max = ends && (any(&q, &MAX_ZH) || end == Some(false));
    let min = ends && (any(&q, &MIN_ZH) || end == Some(true));
    match (max, min) {
        (true, false) => return Some("max"),
        (false, true) => return Some("min"),
        (true, true) => return None,
        (false, false) => {}
    }
    match (any(&q, &HIGHER_ZH), any(&q, &LOWER_ZH)) {
        (true, false) => Some("higher"),
        (false, true) => Some("lower"),
        _ => None,
    }
}

/// The period a question asks, by the years it names (years_of): a run of years (from a year to a later one, from a year on
/// to the latest, the last n years) is "span"; one year (a year from and to itself, or "latest year", the latest year) is "single";
/// none named is None.
pub fn asked_period(question: &str) -> Option<&'static str> {
    let q: String = question.chars().filter(|c| !c.is_whitespace()).collect();
    match years_of(question) {
        Some((a, Some(b))) if a < b => Some("span"),
        Some((_, Some(_))) => Some("single"),
        Some((_, None)) => Some("span"),
        None if last_years(&q) == Some(0) => Some("single"),
        None => None,
    }
}

/// What the sentence asserts, by the question's words, within the relation `rel`; `first_place` is the first place word,
/// the one a deviation or a position is of.
pub fn focus(question: &str, rel: Rel, first_place: Option<&str>) -> Focus {
    let q = plain(question);
    let max = any(&q, &MAX_ZH);
    let min = any(&q, &MIN_ZH);
    match rel {
        Rel::Deviation => Focus::Against(first_place.unwrap_or("").to_string()),
        Rel::Threshold => Focus::FirstPast,
        Rel::Composition => Focus::LargestPart,
        Rel::Flow => Focus::LargestFlow,
        Rel::Magnitude => Focus::Total,
        Rel::Change => {
            let up = any(&q, &UP_ZH);
            let down = any(&q, &DOWN_ZH);
            if (max || q.contains("最")) && down && !up {
                Focus::MostDown
            } else if (max || q.contains("最")) && up && !down {
                Focus::MostUp
            } else if max || q.contains("谁") || q.contains("哪") {
                Focus::MostMoved
            } else {
                Focus::Each
            }
        }
        Rel::Ranking | Rel::Distribution | Rel::Location => {
            if q.contains("第几") || q.contains("排第") || q.contains("排在") || q.contains("位置")
            {
                Focus::Position(first_place.unwrap_or("").to_string())
            } else if let Some(n) = count_after(&q, '前') {
                Focus::Top(n)
            } else if let Some(n) =
                count_after(&q, '后').filter(|_| q.contains("排名后") || q.contains("倒数"))
            {
                Focus::Bottom(n)
            } else if let Some((n, low)) = count_after_extreme(&q) {
                if low {
                    Focus::Bottom(n)
                } else {
                    Focus::Top(n)
                }
            } else if max && min || q.contains("高低") && !max && !min {
                Focus::MaxMin
            } else if min {
                Focus::Min
            } else {
                Focus::Max
            }
        }
    }
}

/// The sentence a block proves: every number a placeholder the program fills; the places and the quantity as the question
/// names them.
pub fn sentence(
    rel: Rel,
    focus: &Focus,
    places: &[String],
    quantity: &str,
    years: &Years,
) -> String {
    let who = if places.is_empty() {
        "各地".to_string()
    } else {
        places.join("、")
    };
    let span = match *years {
        Some((a, Some(b))) if a < b => format!("{a}到{b}年，"),
        Some((a, Some(_))) => format!("{a}年，"),
        Some((a, None)) if a < 0 => format!("近{}年，", -a),
        Some((a, None)) => format!("{a}年到{{last.year}}年，"),
        None => "{year}年，".to_string(),
    };
    match (rel, focus) {
        (_, Focus::Against(x)) => format!("{span}{x}的{quantity}比其余各地分别{{高或低}}{{each.d}}"),
        (_, Focus::FirstPast) => "{first.name}在{first.year}年最早过线{line}，到{last.year}年仍有{n.below}个未过线".to_string(),
        (_, Focus::LargestPart) => format!("{span}{who}的{quantity}中，{{part.max}}占{{part.share}}，是最大的部分"),
        (_, Focus::LargestFlow) => format!("{span}最大的一股是{{flow.src}}流向{{flow.dst}}，{{flow.v}}"),
        (_, Focus::Total) => format!("{span}{who}的{quantity}合计{{sum}}"),
        (_, Focus::MostUp) => format!("{span}{who}中{{up.name}}的{quantity}升得最多，{{up.d}}"),
        (_, Focus::MostDown) => format!("{span}{who}中{{down.name}}的{quantity}降得最多，{{down.d}}"),
        (_, Focus::MostMoved) => format!("{span}{who}中{{moved.name}}的{quantity}变化最大，{{moved.d}}"),
        (_, Focus::Each) => format!("{span}{who}的{quantity}各自{{升或降}}{{each.d}}"),
        (_, Focus::Max) => format!("{span}{who}中{{max.name}}的{quantity}最高，为{{max.v}}"),
        (_, Focus::Min) => format!("{span}{who}中{{min.name}}的{quantity}最低，为{{min.v}}"),
        (_, Focus::MaxMin) => format!("{span}{who}的{quantity}最高是{{max.name}}（{{max.v}}），最低是{{min.name}}（{{min.v}}）"),
        (_, Focus::Top(n)) => format!("{span}{quantity}最高的{n}个是{{top.names}}"),
        (_, Focus::Bottom(n)) => format!("{span}{quantity}最低的{n}个是{{bottom.names}}"),
        (_, Focus::Position(x)) => format!("{span}{x}的{quantity}在{{n}}个地方中排第{{rank}}"),
        (_, Focus::WholeFirstPast) => format!("{who}整体在{{whole.year}}年首次过线{{line}}，{{last.year}}年为{{whole.last}}"),
        (_, Focus::EachFirstPast) => {
            "{first.year}年已在线{line}以上的有{n.first}个；此后{n.crossed}个陆续过线，最多的一年是{peak.year}年（{peak.n}个）".to_string()
        }
        (_, Focus::BelowRest) => "到{last.year}年仍未过线的{n.below}个里，{near.name}最接近（{near.v}），{low.name}最低（{low.v}）".to_string(),
    }
}

/// Words after which a question asks whether the first quantity's leader also leads the others (是不是也最富).
const ALSO_ZH: [&str; 4] = ["是不是也", "是否也", "是不是同样", "也是不是"];
/// Words that ask where a whole comes from and, beside them, where it goes.
const FROM_ZH: [&str; 3] = ["从哪来", "从哪里来", "来自哪"];
const TO_ZH: [&str; 6] = ["到哪去", "用到哪", "用在哪", "去了哪", "去向", "流向"];
/// Words that a threshold question asks of each member of a group.
const EACH_ZH: [&str; 4] = ["各国", "各成员国", "各成员", "每个成员国"];

/// The three many-block shapes (owner 2026-11-14 16:0x item 5; works/complex-split/design.md). The model answers only a
/// shape number and its slots; the blocks, each block's quantity and the common year are the template's. The main chart
/// of each block is not named here: the sketch compare lists the nodes registered for the block's relation.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
pub enum Shape {
    /// The first quantity's leader and its position in the others (sample A).
    RankCompare = 1,
    /// A line, the year a group and each member passed it, the members still below (sample B).
    ThresholdTime = 2,
    /// A whole: its total, its parts, its flows (sample C).
    TotalToParts = 3,
}

pub const SHAPES: [Shape; 3] = [
    Shape::RankCompare,
    Shape::ThresholdTime,
    Shape::TotalToParts,
];

/// Each shape's number, its Chinese name, what it answers (the words the shape request shows the model), and the fewest
/// quantities it takes: the one list both the request's check (the flow group's, which reads it as vocabulary) and
/// check_reply hold a reply against.
pub const SPLIT_TERMS: [(u8, &str, &str, usize); 3] = [
    (1, "名次对照", "the place first (or last) on one quantity, then that place's position on each other quantity the question names", 2),
    (2, "过线和时间", "a line: the year the group and each of its members passed it, and the members still below it at the last year", 1),
    (3, "由总到分", "a whole: its total, the parts it is made of, and where it goes", 1),
];

impl Shape {
    pub fn number(self) -> u8 {
        self as u8
    }
    pub fn from_number(n: u8) -> Option<Shape> {
        SHAPES.into_iter().find(|s| s.number() == n)
    }
}

/// The shape request: the shapes in the order offered (the preselected one first, with the words that matched), and the
/// quantities the question names, in its order, as the slot values a reply picks from by index.
#[derive(Clone, Debug, PartialEq, Serialize)]
pub struct SplitAsk {
    pub offered: Vec<(Shape, Option<&'static str>)>,
    pub quantities: Vec<(String, String)>,
}

/// A reply: a shape number (0: none of them) and, for the shape, the quantities by their index in the request, in the
/// order the blocks take them (empty: the question's order).
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub struct SplitReply {
    pub number: u8,
    pub quantities: Vec<usize>,
}

/// The shape the question's words point to, and the words: the program's preselection, offered first; not a decision.
pub fn preselect(c: &Catalog, question: &str) -> Option<(Shape, &'static str)> {
    let q = plain(question);
    // the also-word after a leader asked (人最多的，是不是也最富): a leader's positions; without one (增长快的是不是排放也快),
    // or with 越 (最低气温越低，用电量是不是也越高: 最 there is the measure's name), it is the relation of two quantities,
    // which the scope refusal keeps refusing (works/complex-split/design.md)
    if let Some((at, w)) = ALSO_ZH
        .iter()
        .copied()
        .filter_map(|w| q.find(w).map(|at| (at, w)))
        .min()
    {
        if leader_asked(&q[..at]) && !q.contains('越') && asked_zh_in_order(question).len() >= 2 {
            return Some((Shape::RankCompare, w));
        }
    }
    let first = one_block(c, question).blocks.first().map(|b| b.rel);
    if first == Some(Rel::Threshold) {
        if let Some(w) = EACH_ZH.iter().copied().find(|w| q.contains(w)) {
            return Some((Shape::ThresholdTime, w));
        }
    }
    if let (Some(_), Some(w)) = (
        FROM_ZH.iter().copied().find(|w| q.contains(w)),
        TO_ZH.iter().copied().find(|w| q.contains(w)),
    ) {
        return Some((Shape::TotalToParts, w));
    }
    None
}

/// Whether the words ask for a leader: a 最 followed within four characters by 的 (人最多的, 人均GDP最高的), the place
/// that leads, not a measure named with 最 (最低工资).
fn leader_asked(head: &str) -> bool {
    let chars: Vec<char> = head.chars().collect();
    chars
        .iter()
        .enumerate()
        .any(|(i, &ch)| ch == '最' && chars[i + 1..].iter().take(5).skip(1).any(|&c| c == '的'))
}

/// The shape request of a question: the preselected shape first, the others after in number order.
pub fn split_ask(c: &Catalog, question: &str) -> SplitAsk {
    let pre = preselect(c, question);
    let mut offered: Vec<(Shape, Option<&'static str>)> =
        pre.map(|(s, w)| (s, Some(w))).into_iter().collect();
    offered.extend(
        SHAPES
            .into_iter()
            .filter(|s| pre.map(|p| p.0) != Some(*s))
            .map(|s| (s, None)),
    );
    let quantities = asked_zh_in_order(question)
        .into_iter()
        .map(|a| (a.id, a.zh))
        .collect();
    SplitAsk {
        offered,
        quantities,
    }
}

/// A reply checked against its request: a shape number offered or 0, quantity indexes in range and not repeated, and as
/// many as the shape takes (名次对照 two or more, the others one). A refusal names the allowed values and an example.
pub fn check_reply(ask: &SplitAsk, reply: &SplitReply) -> Result<(), String> {
    let allowed = format!(
        "shape: 0 (none of them) or {}; quantities: indexes 0..{} in the order the blocks take them",
        ask.offered.iter().map(|(s, _)| s.number().to_string()).collect::<Vec<_>>().join(", "),
        ask.quantities.len()
    );
    let example = match ask.offered.first() {
        Some((Shape::RankCompare, _)) => format!(
            "{{\"shape\":1,\"quantities\":[{}]}}",
            (0..ask.quantities.len().max(2))
                .map(|i| i.to_string())
                .collect::<Vec<_>>()
                .join(",")
        ),
        Some((s, _)) => format!("{{\"shape\":{},\"quantities\":[0]}}", s.number()),
        None => "{\"shape\":0,\"quantities\":[]}".to_string(),
    };
    let refuse = |why: &str| Err(format!("{why}; allowed: {allowed}; example: {example}"));
    if reply.number == 0 {
        return Ok(());
    }
    let Some(shape) = Shape::from_number(reply.number) else {
        return refuse("no such shape");
    };
    if reply.quantities.iter().any(|&i| i >= ask.quantities.len()) {
        return refuse("a quantity index past the list");
    }
    let mut seen = reply.quantities.clone();
    seen.sort_unstable();
    seen.dedup();
    if seen.len() != reply.quantities.len() {
        return refuse("a quantity picked twice");
    }
    let n = if reply.quantities.is_empty() {
        ask.quantities.len()
    } else {
        reply.quantities.len()
    };
    let (_, name, _, least) = SPLIT_TERMS
        .into_iter()
        .find(|t| t.0 == shape.number())
        .expect("every shape has its terms");
    if n < least {
        return refuse(&format!(
            "{name} takes {least} quantities or more, and the reply gives {n}"
        ));
    }
    Ok(())
}

/// The plan of a question on the catalogue `c` with the preselected shape taken as the reply (the replay and the tests;
/// on the flow the model's reply is taken, plan_for).
#[cfg(test)]
pub fn plan(c: &Catalog, question: &str) -> Plan {
    let shape = preselect(c, question).map_or(0, |(s, _)| s.number());
    plan_for(
        c,
        question,
        &SplitReply {
            number: shape,
            quantities: vec![],
        },
    )
}

/// The plan of a question for a checked reply: the shape's template, or, for 0 or a shape whose slots the question cannot
/// fill, its best one block marked partial (the page says it answers only part of the question; graded 没答全).
/// - 名次对照: a block per quantity in the reply's order, the first its highest (or lowest, when the words before the
///   also-word ask the lowest), each later one that place's position;
/// - 过线和时间: the group's own whole when it has rows of its own, each member's year, the members still below at the
///   last year (needs a line: the one block reads a threshold);
/// - 由总到分: its total, its parts, its flows.
pub fn plan_for(c: &Catalog, question: &str, reply: &SplitReply) -> Plan {
    let mut one = one_block(c, question);
    let Some(b) = one.blocks.first().cloned() else {
        return one;
    };
    let all: Vec<(String, String)> = asked_zh_in_order(question)
        .into_iter()
        .map(|a| (a.id, a.zh))
        .collect();
    let picked: Vec<(String, String)> = if reply.quantities.is_empty() {
        all
    } else {
        reply
            .quantities
            .iter()
            .filter_map(|&i| all.get(i).cloned())
            .collect()
    };
    let q = plain(question);
    let with = |rel: Rel, focus: Focus, quantity: Vec<(String, String)>| {
        let name = quantity
            .first()
            .map_or("{quantity}".to_string(), |(_, zh)| zh.clone());
        let sentence = sentence(rel, &focus, &b.place_words, &name, &b.years);
        Block {
            rel,
            focus,
            quantity,
            sentence,
            ..b.clone()
        }
    };
    let first = |picked: &[(String, String)]| {
        picked
            .first()
            .map_or(b.quantity.clone(), |x| vec![x.clone()])
    };
    let blocks = match Shape::from_number(reply.number) {
        Some(Shape::RankCompare) if picked.len() >= 2 => {
            let head = ALSO_ZH
                .iter()
                .filter_map(|w| q.find(w))
                .min()
                .map_or(q.as_str(), |at| &q[..at]);
            let low = any(head, &MIN_ZH) && !any(head, &MAX_ZH);
            let lead = if low { "{b1.min.name}" } else { FIRST_LEADER };
            let mut blocks = vec![with(
                Rel::Ranking,
                if low { Focus::Min } else { Focus::Max },
                vec![picked[0].clone()],
            )];
            for a in &picked[1..] {
                blocks.push(with(
                    Rel::Ranking,
                    Focus::Position(lead.to_string()),
                    vec![a.clone()],
                ));
            }
            blocks
        }
        Some(Shape::ThresholdTime) if b.rel == Rel::Threshold => {
            let quantity = first(&picked);
            let mut blocks = Vec::new();
            if group_aggregate_zh(question).is_some() {
                blocks.push(with(
                    Rel::Threshold,
                    Focus::WholeFirstPast,
                    quantity.clone(),
                ));
            }
            blocks.push(with(Rel::Threshold, Focus::EachFirstPast, quantity.clone()));
            blocks.push(with(Rel::Ranking, Focus::BelowRest, quantity));
            blocks
        }
        Some(Shape::TotalToParts) if !first(&picked).is_empty() => {
            let quantity = first(&picked);
            vec![
                with(Rel::Magnitude, Focus::Total, quantity.clone()),
                with(Rel::Composition, Focus::LargestPart, quantity.clone()),
                with(Rel::Flow, Focus::LargestFlow, quantity),
            ]
        }
        _ => {
            one.partial = reply.number != 0 || preselect(c, question).is_some();
            return one;
        }
    };
    Plan {
        blocks,
        partial: false,
    }
}

/// The one-block plan of a question on the catalogue `c`.
fn one_block(c: &Catalog, question: &str) -> Plan {
    let (_, words) = c.scope(question);
    let mut places: Vec<String> = c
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
    places.extend(listed_aggregates(question));
    if let Some(r) = rank_asked_zh(question) {
        places.push(format!("rank:{}", r.by));
    }
    let quantity: Vec<(String, String)> = asked_zh(question)
        .into_iter()
        .map(|a| (a.id, a.zh))
        .collect();
    let years = years_of(question);
    let rel = relation(question);
    let focus = focus(question, rel, words.first().map(String::as_str));
    let q_name = quantity
        .first()
        .map_or("{quantity}".to_string(), |(_, zh)| zh.clone());
    let sentence = sentence(rel, &focus, &words, &q_name, &years);
    Plan {
        blocks: vec![Block {
            rel,
            focus,
            places,
            place_words: words,
            years,
            quantity,
            sentence,
        }],
        partial: false,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Every relation a rank-compare, threshold or whole-to-parts block takes either has its recipe relation or leaves it to
    /// the table step: a rank block is drawn as a ranking (sample A's fourth run drew its rank blocks as changes).
    #[test]
    fn a_rank_block_is_drawn_as_a_ranking() {
        let of = |r: Rel| {
            RECIPE_RELATIONS
                .iter()
                .find(|(x, _)| *x == r)
                .map(|(_, y)| *y)
        };
        assert_eq!(
            of(Rel::Ranking),
            Some(crate::shape_registry::Relation::Ranking)
        );
        assert_eq!(
            of(Rel::Location),
            Some(crate::shape_registry::Relation::Map)
        );
        assert_eq!(
            of(Rel::Threshold),
            None,
            "no recipe answers a threshold yet: the table step's relation stands"
        );
        let rels: Vec<Rel> = RECIPE_RELATIONS.iter().map(|(r, _)| *r).collect();
        assert!(
            rels.iter().enumerate().all(|(i, r)| !rels[..i].contains(r)),
            "a relation once"
        );
    }

    /// A question asks for the lowest when its focus is the lowest one or the last n (sentences written for the test): not
    /// when it asks both ends, the highest, or a change.
    #[test]
    fn a_question_asks_for_the_lowest_by_its_focus() {
        for q in [
            "2024 年欧盟哪个国家的失业率最低？",
            "人均 GDP 排名倒数后五的国家是哪些？",
        ] {
            assert!(asks_lowest(q), "{q}");
        }
        for q in [
            "2024 年欧盟哪个国家的失业率最高？",
            "欧盟各国失业率谁最高谁最低？",
            "2015 年到 2024 年哪国失业率降得最多？",
            "东盟各国人均 GDP 排名",
        ] {
            assert!(!asks_lowest(q), "{q}");
        }
    }

    /// A question asks for the first n at one end by "the first n", "the last n from the bottom", or a highest or lowest word with a count and a counter
    /// after it (sentences written for the test, in the bank's wordings): not for the highest or lowest one, both ends, a
    /// year after the word, or a change.
    #[test]
    fn a_question_asks_for_the_first_n_at_one_end() {
        for (q, want) in [
            ("2024 年，经合组织国家里失业率最高的三个是谁？", (3, false)),
            (
                "二十国集团里，2023 年每百人移动电话签约数最高的五个是谁？",
                (5, false),
            ),
            (
                "东盟十国 2024 年的实际经济增长率，最慢的三个是谁？",
                (3, true),
            ),
            (
                "2023 年欧盟各国人均 GDP（按购买力标准）最低的五个是谁？",
                (5, true),
            ),
            ("2024 年欧盟各国高等教育学历的比例，前五是谁？", (5, false)),
            ("人均 GDP 排名倒数后五的国家是哪些？", (5, true)),
            ("欧盟失业率最高的 12 个国家", (12, false)),
            ("欧盟失业率最高的十二个国家", (12, false)),
        ] {
            assert_eq!(asks_top(q), Some(want), "{q}");
        }
        for q in [
            "2024 年欧盟哪个国家的失业率最高？",
            "欧盟各国失业率谁最高谁最低？",
            "失业率最高的 2023 年是哪年？",
            "2015 年到 2023 年，欧盟各国温室气体排放降幅最大的五个是谁？",
            "东盟各国人均 GDP 排名",
        ] {
            assert_eq!(asks_top(q), None, "{q}");
        }
        assert!(asks_lowest(
            "东盟十国 2024 年的实际经济增长率，最慢的三个是谁？"
        ));
    }

    /// A question asks for the total when its relation is Magnitude (合计, 总共; sentences written for the test): not when it
    /// asks a ranking, the lowest or a change.
    #[test]
    fn a_question_asks_for_the_total_by_its_relation() {
        for q in [
            "海合会六国 GDP 合计是多少？",
            "七国集团最近一年的人口合计是多少？",
        ] {
            assert!(asks_total(q), "{q}");
        }
        for q in [
            "2024 年欧盟哪个国家的失业率最低？",
            "东盟各国人均 GDP 排名",
            "2015 年到 2024 年哪国失业率降得最多？",
        ] {
            assert!(!asks_total(q), "{q}");
        }
    }

    /// A question that asks where one place stands in its ranking (what rank it is) is read as such; the highest, a first n, a
    /// change, a total, or a ranking with no place asked is not.
    #[test]
    fn a_question_asking_where_a_place_stands_is_read_from_its_words() {
        for q in [
            "2024 年人口最多的十个国家里，某国排第几？",
            "欧盟各国失业率，某国排第几？",
            "东盟各国人均 GDP，某国排在第几位？",
        ] {
            assert!(asks_position(q), "{q}");
        }
        for q in [
            "2024 年人口最多的十个国家是哪些？",
            "欧盟各国失业率谁最高？",
            "东盟各国人均 GDP 最高的三个是谁？",
            "2015 年到 2024 年哪国失业率降得最多？",
            "东盟各国人口合计多少？",
        ] {
            assert!(!asks_position(q), "{q}");
        }
    }

    /// The direction a story's findings read as data (12-06 ask 1): an end of a ranking (the lowest, the highest, the first n)
    /// or a comparison of the places asked (who is higher, how much lower), each read whatever the years; both ends, a change
    /// asked by its rise or fall, a total, a change with no direction or a question with no direction word ask none. A rising
    /// word inside a measure's name (the growth rate) is no change asked.
    #[test]
    fn a_question_s_direction_is_read_from_its_relation_and_its_words() {
        for (q, want) in [
            ("2024 年欧盟哪个国家的失业率最低？", Some("min")),
            ("欧盟各国失业率谁最高？", Some("max")),
            ("2024 年人口最多的十个国家是哪些？", Some("max")),
            ("欧盟各国失业率排名后五的是哪些？", Some("min")),
            ("人口增长率最高的国家是哪个？", Some("max")),
            ("南非、巴西最近一年的通胀率谁高", Some("higher")),
            ("2010 年以来德国和法国谁的失业率更低？", Some("lower")),
            ("中国人均 GDP 比印度高多少？", Some("higher")),
            ("印度人均 GDP 比中国低多少？", Some("lower")),
            ("欧盟各国失业率最高和最低的是谁？", None),
            ("2015 年到 2024 年哪国失业率降得最多？", None),
            ("德国和法国谁的人口增加更多？", None),
            ("近五年，波兰的GDP变化了多少？", None),
            ("海合会六国 GDP 合计是多少？", None),
            ("东盟各国人均 GDP", None),
        ] {
            assert_eq!(asked_direction(q), want, "{q}");
        }
    }

    /// The period a story's findings read as data (12-06 ask 5): a run of years (from one year to another, the last n years,
    /// from a year on) is a span, one year (a year alone, the latest year) is single, no year named is none.
    #[test]
    fn a_question_s_period_is_one_year_a_span_or_none() {
        for (q, want) in [
            ("2015 到 2024 年哪国失业率降得最多？", Some("span")),
            ("近五年，波兰的GDP变化了多少？", Some("span")),
            ("欧盟各国出生人数十年来的变化", Some("span")),
            ("2010 年以来德国和法国谁的失业率更低？", Some("span")),
            ("2015 年印尼的谷物单产", Some("single")),
            ("南非、巴西最近一年的通胀率谁高", Some("single")),
            ("各国人口", None),
            ("欧盟各国失业率谁最高？", None),
        ] {
            assert_eq!(asked_period(q), want, "{q}");
        }
        assert_eq!(
            asked_ways("南非、巴西最近一年的通胀率谁高"),
            AskedWays {
                direction: Some("higher"),
                period: Some("single"),
                groups: Vec::new()
            }
        );
        assert_eq!(asked_ways("各国人口"), AskedWays::default());
    }

    /// (commander rule 12-07) The groups a question names as its scope: none for places asked alone (Germany and France share
    /// the euro area, which the question does not say), the euro area or the EU where it says so, each once, and none for a
    /// word that names what lies outside the group.
    #[test]
    fn the_scope_groups_are_only_the_groups_the_question_names() {
        for (q, want) in [
            ("德国和法国的GDP谁更高？", &[][..]),
            ("欧元区：德国和法国的GDP谁更高？", &["EA20"][..]),
            ("Euro area: 德国和法国的失业率", &["EA20"][..]),
            ("欧盟中波兰的GDP变化了多少？", &["EU27_2020"][..]),
            (
                "欧盟和欧元区通胀率谁高？欧盟各国呢",
                &["EA20", "EU27_2020"][..],
            ),
            ("非欧盟国家的移民人数", &[][..]),
            ("欧元区以外的国家通胀率", &[][..]),
        ] {
            assert_eq!(scope_groups(q), want, "{q}");
            assert_eq!(asked_ways(q).groups, want, "{q}");
        }
    }

    /// A change asked with a falling word and no rising word asks how its places fell (dev e11 over rounds 17-19, n38, vc5);
    /// a rise, both ways, a level, or a falling word inside a measure's name (precipitation, whose Chinese name holds the word for fall) is not.
    #[test]
    fn a_question_asking_how_places_fell_is_read_from_its_words() {
        for q in [
            "2010 年以来，中国、印度、印尼、泰国的 PM2.5 年均浓度各降了多少？",
            "2000 年到 2023 年，撒哈拉以南非洲、南亚、中东和北非的总和生育率各降了多少？",
            "2015 年到 2023 年，欧盟各国温室气体排放降幅最大的五个是谁？",
            "2015 年到 2024 年哪国失业率降得最多？",
        ] {
            assert!(asks_fall(q), "{q}");
        }
        for q in [
            "2010 年到 2020 年各国人口各增长了多少？",
            "2010 年到 2024 年各国房价的涨跌",
            "撒哈拉以南非洲、南亚、东亚，2000 年到 2023 年能用上电的人口比例各怎么变？",
            "欧盟各国失业率最新排名",
            "2024 年欧盟各国年降水量最多的是哪国？",
        ] {
            assert!(!asks_fall(q), "{q}");
        }
    }

    /// A question that compares its end with the second place (sentences written for the test): the top's or the bottom's,
    /// and none for a question naming no second place or asking for the first n.
    #[test]
    fn a_question_names_the_second_place_it_compares_with() {
        for (q, low) in [
            ("2023 年东盟谁的出口额最高？比第二高的多多少？", false),
            ("北欧五国里人均 GDP 第二名是谁，和第一差多少？", false),
            ("欧盟哪国失业率最低？比倒数第二的低多少？", true),
            ("2024 年欧盟哪国失业率最低？第二名是谁？", true),
        ] {
            assert_eq!(asks_second(q), Some(low), "{q}");
        }
        for q in [
            "2024 年欧盟哪个国家的失业率最低？",
            "七国集团研发投入最高的三个国家",
            "海合会六国 GDP 合计是多少？",
        ] {
            assert_eq!(asks_second(q), None, "{q}");
        }
    }

    /// The relation and focus of question shapes the dev set and the exam hold (not their texts).
    #[test]
    fn a_question_reads_as_its_relation_and_focus() {
        let cases: [(&str, Rel, Focus); 12] = [
            (
                "2010 年到 2020 年各国的总和生育率各降了多少？哪国降得最多？",
                Rel::Change,
                Focus::MostDown,
            ),
            (
                "韩国比日本、美国的人均寿命长多少？",
                Rel::Deviation,
                Focus::Against("韩国".into()),
            ),
            ("欧盟各国哪年跨过 20%？", Rel::Threshold, Focus::FirstPast),
            (
                "德国的能源从哪来、用到哪去？",
                Rel::Flow,
                Focus::LargestFlow,
            ),
            ("欧盟各国发电结构", Rel::Composition, Focus::LargestPart),
            ("海合会六国 GDP 合计是多少？", Rel::Magnitude, Focus::Total),
            ("2023 年金砖国家 GDP 增速排名", Rel::Ranking, Focus::Max),
            ("欧盟各国最低工资谁最低？", Rel::Ranking, Focus::Min),
            ("七国集团研发投入占比的高低", Rel::Ranking, Focus::MaxMin),
            (
                "意大利的青年失业率在欧盟排第几？",
                Rel::Ranking,
                Focus::Position("意大利".into()),
            ),
            ("人口最多的前五个国家", Rel::Ranking, Focus::Top(5)),
            (
                "中国的城镇化率 2000 年以来怎么变？",
                Rel::Change,
                Focus::Each,
            ),
        ];
        for (q, rel, f) in cases {
            assert_eq!(relation(q), rel, "{q}");
            let first = if q.starts_with("韩国") {
                Some("韩国")
            } else if q.starts_with("意大利") {
                Some("意大利")
            } else {
                None
            };
            assert_eq!(focus(q, rel, first), f, "{q}");
        }
        assert!(
            sentence(Rel::Ranking, &Focus::Max, &["德国".into()], "人口", &None)
                .contains("{max.name}")
        );
        let s = sentence(
            Rel::Change,
            &Focus::MostDown,
            &[],
            "人口",
            &Some((2000, Some(2020))),
        );
        assert_eq!(
            s, "2000到2020年，各地中{down.name}的人口降得最多，{down.d}",
            "the question's years and placeholders only"
        );
        assert_eq!(
            years_of("各国 65 岁以上人口比例近十年变化"),
            Some((-10, None))
        );
        assert_eq!(years_of("过去 5 年的房价"), Some((-5, None)));
        assert_eq!(years_of("2015 到 2024 年"), Some((2015, Some(2024))));
        assert_eq!(years_of("各国人口"), None);
        // owner 11-16 13:1x: 最近一年 is the latest year; N 年来 / N 年变化 the last N years; a lone year inside the last N
        // years asked is a point in them, not the span; a calendar year before 年来 is no count
        assert_eq!(years_of("南非、巴西最近一年的通胀率谁高"), None);
        assert_eq!(years_of("最近 1 年的失业率"), None);
        assert_eq!(years_of("欧盟各国出生人数十年来的变化"), Some((-10, None)));
        assert_eq!(
            years_of("德国、法国二十年来的能源进口依存度"),
            Some((-20, None))
        );
        assert_eq!(years_of("欧盟各国房价五年来涨了多少"), Some((-5, None)));
        assert_eq!(
            years_of("各国 65 岁以上人口比例十年变化"),
            Some((-10, None))
        );
        assert_eq!(
            years_of("印尼、越南近二十年的谷物单产怎么变？2015 年那一年有没有往下掉？"),
            Some((-20, None))
        );
        assert_eq!(years_of("2015 年印尼的谷物单产"), Some((2015, Some(2015))));
        assert_eq!(
            years_of("2010 年来的变化"),
            question_span("2010 年来的变化")
        );
        assert_eq!(years_of("近两年的房价"), Some((-2, None)));
    }

    /// The three many-block shapes (works/complex-split/design.md) give the blocks of the hand-written plans of complex
    /// samples A, B and C (works/complex-*/), each with at least one other question of its shape on other data; a
    /// question of none of them keeps its one block.
    #[test]
    fn three_question_shapes_give_the_blocks_of_the_hand_written_plans() {
        let c = crate::l5geo::test_world();
        let blocks = |q: &str| -> Vec<(Rel, Focus, Vec<String>)> {
            plan(&c, q)
                .blocks
                .into_iter()
                .map(|b| {
                    (
                        b.rel,
                        b.focus,
                        b.quantity.into_iter().map(|(id, _)| id).collect(),
                    )
                })
                .collect()
        };
        let ids = |v: &[&str]| v.iter().map(|s| s.to_string()).collect::<Vec<_>>();
        let lead = Focus::Position("{b1.max.name}".into());
        // A: the first quantity's leader, then its position in each later one, in the question's order
        assert_eq!(
            blocks("东盟各国：人最多的，是不是也最富、最城市化？"),
            [
                (Rel::Ranking, Focus::Max, ids(&["population"])),
                (Rel::Ranking, lead.clone(), ids(&["gdp_pc"])),
                (Rel::Ranking, lead.clone(), ids(&["urban_share"])),
            ]
        );
        assert_eq!(
            blocks("金砖国家里人均GDP最高的，是不是也城镇化率最高？"),
            [
                (Rel::Ranking, Focus::Max, ids(&["gdp_pc"])),
                (Rel::Ranking, lead, ids(&["urban_share"]))
            ]
        );
        let low = blocks("欧盟里人均GDP最低的，是否也城镇化率最低？");
        assert_eq!(
            (low[0].1.clone(), low[1].1.clone()),
            (Focus::Min, Focus::Position("{b1.min.name}".into()))
        );
        // B: a threshold asked of each member: the group's whole when it has rows of its own, each member, the rest below
        let b: Vec<(Rel, Focus)> = blocks("欧盟各国哪年跨过 20%？")
            .into_iter()
            .map(|(r, f, _)| (r, f))
            .collect();
        assert_eq!(
            b,
            [
                (Rel::Threshold, Focus::WholeFirstPast),
                (Rel::Threshold, Focus::EachFirstPast),
                (Rel::Ranking, Focus::BelowRest)
            ]
        );
        let b2 = blocks("欧盟各成员国的人均GDP哪年突破 3 万欧元？");
        assert_eq!(
            b2.iter().map(|x| x.1.clone()).collect::<Vec<_>>(),
            [
                Focus::WholeFirstPast,
                Focus::EachFirstPast,
                Focus::BelowRest
            ]
        );
        assert!(b2.iter().all(|x| x.2 == ids(&["gdp_pc"])), "{b2:?}");
        let asean: Vec<Focus> = blocks("东盟各国哪年城镇化率跨过 50%？")
            .into_iter()
            .map(|x| x.1)
            .collect();
        assert_eq!(
            asean,
            [Focus::EachFirstPast, Focus::BelowRest],
            "a group with no rows of its own has no whole"
        );
        // C: where a whole comes from and where it goes: its total, its parts, its flows
        let three = [
            (Rel::Magnitude, Focus::Total),
            (Rel::Composition, Focus::LargestPart),
            (Rel::Flow, Focus::LargestFlow),
        ];
        for q in [
            "德国的能源从哪来、用到哪去？",
            "法国的能源从哪里来，用在哪里？",
        ] {
            let got = blocks(q);
            assert_eq!(
                got.iter()
                    .map(|(r, f, _)| (*r, f.clone()))
                    .collect::<Vec<_>>(),
                three,
                "{q}"
            );
            assert!(
                got.iter().all(|x| x.2 == ids(&["energy_balance"])),
                "{q}: {got:?}"
            );
        }
        // none of the three shapes: one block, as before (the also-word with no 最 word before it asks two quantities'
        // relation, which the scope refusal keeps)
        for q in [
            "经济增长快的国家，是不是碳排放也增长快？",
            "各国最低气温越低，人均用电量是不是也越高？",
            "非洲各国人口越多，粮食进口是不是也越多？",
            "德国哪年跨过 20%？",
            "德国的能源从哪来？",
            "2023 年金砖国家 GDP 增速排名",
            "韩国比日本、美国的人均寿命长多少？",
            "人均GDP最高的是哪国？",
        ] {
            assert_eq!(plan(&c, q).blocks.len(), 1, "{q}");
        }
        // every block's sentence is the program's, numbers as placeholders
        for b in plan(&c, "东盟各国：人最多的，是不是也最富、最城市化？").blocks
        {
            let outside: String = b
                .sentence
                .split('{')
                .map(|part| part.split_once('}').map_or(part, |(_, rest)| rest))
                .collect();
            assert!(
                !outside.chars().any(|ch| ch.is_ascii_digit()),
                "{}",
                b.sentence
            );
        }
    }

    /// The model answers a shape number and slots (owner 11-14 16:0x item 5): the preselected shape is offered first;
    /// the reply's number is what counts, not the preselection; 0, or a shape the question cannot fill, gives one block
    /// marked partial; a reply out of the offered values is refused with the allowed values and an example.
    #[test]
    fn the_reply_shape_number_picks_the_template() {
        let c = crate::l5geo::test_world();
        let a = "东盟各国：人最多的，是不是也最富、最城市化？";
        assert_eq!(
            SPLIT_TERMS.map(|t| t.1),
            ["名次对照", "过线和时间", "由总到分"]
        );
        assert_eq!(
            SPLIT_TERMS.map(|t| t.0),
            SHAPES.map(Shape::number),
            "the terms follow the shapes"
        );
        let ask = split_ask(&c, a);
        assert_eq!(
            ask.offered
                .iter()
                .map(|(s, _)| s.number())
                .collect::<Vec<_>>(),
            [1, 2, 3]
        );
        assert_eq!(ask.offered[0].1, Some("是不是也"));
        assert_eq!(
            ask.quantities
                .iter()
                .map(|(id, _)| id.as_str())
                .collect::<Vec<_>>(),
            ["population", "gdp_pc", "urban_share"]
        );
        let c_ask = split_ask(&c, "德国的能源从哪来、用到哪去？");
        assert_eq!(
            c_ask
                .offered
                .iter()
                .map(|(s, _)| s.number())
                .collect::<Vec<_>>(),
            [3, 1, 2],
            "preselected first"
        );
        assert!(
            split_ask(&c, "2023 年金砖国家 GDP 增速排名")
                .offered
                .iter()
                .all(|(_, w)| w.is_none()),
            "no preselection"
        );
        // the reply's order of quantities is the blocks' order
        let r = SplitReply {
            number: 1,
            quantities: vec![1, 0],
        };
        assert_eq!(check_reply(&ask, &r), Ok(()));
        let got: Vec<String> = plan_for(&c, a, &r)
            .blocks
            .into_iter()
            .map(|b| b.quantity[0].0.clone())
            .collect();
        assert_eq!(got, ["gdp_pc", "population"]);
        // another shape than the preselected one: that template (由总到分 on the first quantity picked)
        let p = plan_for(
            &c,
            a,
            &SplitReply {
                number: 3,
                quantities: vec![0],
            },
        );
        assert_eq!(
            p.blocks.iter().map(|b| b.rel).collect::<Vec<_>>(),
            [Rel::Magnitude, Rel::Composition, Rel::Flow]
        );
        assert!(!p.partial);
        // none of them: the one block, marked partial
        let none = plan_for(
            &c,
            a,
            &SplitReply {
                number: 0,
                quantities: vec![],
            },
        );
        assert_eq!((none.blocks.len(), none.partial), (1, true));
        // a shape whose slots the question cannot fill (no line read for 过线和时间): one block, partial
        let unfilled = plan_for(
            &c,
            "德国的能源从哪来、用到哪去？",
            &SplitReply {
                number: 2,
                quantities: vec![],
            },
        );
        assert_eq!((unfilled.blocks.len(), unfilled.partial), (1, true));
        // a plain one-block question is not partial
        assert!(!plan(&c, "2023 年金砖国家 GDP 增速排名").partial);
        // refusals carry the allowed values and an example
        for bad in [
            SplitReply {
                number: 7,
                quantities: vec![],
            },
            SplitReply {
                number: 1,
                quantities: vec![5],
            },
            SplitReply {
                number: 1,
                quantities: vec![0, 0],
            },
            SplitReply {
                number: 1,
                quantities: vec![2],
            },
        ] {
            let e = check_reply(&ask, &bad).unwrap_err();
            assert!(
                e.contains("allowed: shape: 0 (none of them) or 1, 2, 3")
                    && e.contains("example: {\"shape\":1,"),
                "{bad:?}: {e}"
            );
        }
    }

    /// The plans of Q_CASES rows (qid, question, and optionally a shape reply `shape:i,j` — the shape number, then the
    /// quantity indexes; without it the preselected shape is taken) on the real catalogue. Per row an ASK line (qid, the
    /// shapes offered in order with the preselecting words, the quantities offered), a REFUSED line for a reply the check
    /// refuses, and a PLAN line per block: qid, relation number, focus, places, place words, years, quantity ids, sentence,
    /// partial.
    /// L5GEO_DIR=<registry>/l5geo/catalog Q_CASES=<cases.tsv> cargo test answer_plan::tests::replay_answer_plans -- --include-ignored --nocapture
    #[test]
    #[ignore]
    fn replay_answer_plans() {
        let dir = std::path::PathBuf::from(std::env::var("L5GEO_DIR").expect("L5GEO_DIR"));
        let cases = std::fs::read_to_string(std::env::var("Q_CASES").expect("Q_CASES")).unwrap();
        let c = Catalog::load(&dir).unwrap();
        for line in cases.lines().filter(|l| !l.starts_with('#')) {
            let cols: Vec<&str> = line.split('\t').collect();
            let [qid, q, rest @ ..] = cols.as_slice() else {
                panic!("Q_CASES row without a tab: {line}")
            };
            let ask = split_ask(&c, q);
            println!(
                "ASK\t{qid}\t{}\t{}",
                ask.offered
                    .iter()
                    .map(|(s, w)| format!(
                        "{}{}",
                        s.number(),
                        w.map_or(String::new(), |w| format!("({w})"))
                    ))
                    .collect::<Vec<_>>()
                    .join(","),
                ask.quantities
                    .iter()
                    .enumerate()
                    .map(|(i, (id, _))| format!("{i}={id}"))
                    .collect::<Vec<_>>()
                    .join(",")
            );
            let p = match rest.first().filter(|r| !r.is_empty()) {
                None => plan(&c, q),
                Some(r) => {
                    let (n, qs) = r.split_once(':').unwrap_or((*r, ""));
                    let reply = SplitReply {
                        number: n.trim().parse().expect("shape number"),
                        quantities: qs
                            .split(',')
                            .filter(|x| !x.trim().is_empty())
                            .map(|x| x.trim().parse().expect("quantity index"))
                            .collect(),
                    };
                    if let Err(e) = check_reply(&ask, &reply) {
                        println!("REFUSED\t{qid}\t{e}");
                        continue;
                    }
                    plan_for(&c, q, &reply)
                }
            };
            let partial = p.partial;
            for b in p.blocks {
                let years = match b.years {
                    Some((a, Some(z))) => format!("{a}-{z}"),
                    Some((a, None)) if a < 0 => format!("last{}", -a),
                    Some((a, None)) => format!("{a}-latest"),
                    None => "latest".into(),
                };
                println!(
                    "PLAN\t{qid}\t{}\t{:?}\t{}\t{}\t{years}\t{}\t{}\t{}",
                    b.rel as u8,
                    b.focus,
                    b.places.join(","),
                    b.place_words.join(","),
                    b.quantity
                        .iter()
                        .map(|(id, _)| id.as_str())
                        .collect::<Vec<_>>()
                        .join(","),
                    b.sentence,
                    if partial { "partial" } else { "" }
                );
            }
        }
    }

    /// A level threshold is read from the question's words (level_line): the comparison word before the number, or "and above" word and
    /// "and below" word after it and its unit; the number exactly as written (Arabic digits with their commas, wan (10^4) and yi (10^8) by the rule),
    /// where it starts, and its plain value. Sentences written for the test.
    #[test]
    fn a_level_threshold_is_read_as_the_question_writes_it() {
        for (q, op, span, value) in [
            (
                "2024 年东盟哪些国家的人均 GDP 超过 10,000 美元？",
                "gt",
                "10,000",
                "10000",
            ),
            ("东盟哪些国家人均 GDP 超过1万美元？", "gt", "1万", "10000"),
            ("欧盟哪些国家失业率低于 5% ？", "lt", "5", "5"),
            ("欧盟有几个国家失业率不超过 6.5%？", "le", "6.5", "6.5"),
            (
                "人均 GDP 在 1.5 万美元以上的东盟国家有哪些？",
                "ge",
                "1.5 万",
                "15000",
            ),
            (
                "欧盟哪些国家人口不低于 2,000 万？",
                "ge",
                "2,000 万",
                "20000000",
            ),
            // Chinese numerals (12-07): the real sm6 wording, and the run of numerals as written
            (
                "东盟国家中，哪些国家的人均GDP超过一万美元？",
                "gt",
                "一万",
                "10000",
            ),
            (
                "人均 GDP 超过一万美元的东盟国家有哪些？",
                "gt",
                "一万",
                "10000",
            ),
            (
                "人均GDP在一万美元以上的东盟国家有哪些？",
                "ge",
                "一万",
                "10000",
            ),
            (
                "人均GDP在两万五千美元以下的东盟国家有哪些？",
                "le",
                "两万五千",
                "25000",
            ),
            ("欧盟哪些国家人口不到三千万？", "lt", "三千万", "30000000"),
            ("欧盟哪些国家人口超过十万？", "gt", "十万", "100000"),
            ("欧盟哪些国家人口超过 1.5亿？", "gt", "1.5亿", "150000000"),
            (
                "欧盟哪些国家人均GDP超过一万五美元？",
                "gt",
                "一万五",
                "15000",
            ),
        ] {
            let line = level_line(q).unwrap_or_else(|| panic!("{q}: no threshold read"));
            assert_eq!(
                (line.op, line.span.as_str(), line.value.as_str()),
                (op, span, value),
                "{q}"
            );
            let at: String = q.chars().skip(line.at).take(span.chars().count()).collect();
            assert_eq!(at, span, "{q}: the span starts at {}", line.at);
        }
    }

    /// A question that holds no member against a number of its own is no level threshold, and its plan is as before: the
    /// year a place first passes a line (a change over time), a year or a count after a comparison word, a highest, a change,
    /// a number with no question of which members; and (12-07) a number the question writes only roughly or as a part of
    /// another (approx-one-wan, one-wan-and-more, "upwards of wan", "several wan", "nearly wan", "wan and more", "a few wan", one-wan-or-so, "fifty percent"), malformed (wan-wan, liang-ten), or a lone digit word
    /// ("generally" word, "half" word, "unify" word).
    #[test]
    fn a_question_with_no_level_threshold_is_unchanged() {
        for q in [
            "欧盟各国哪年跨过 20%？",
            "欧盟哪年可再生能源占比首次超过 20%？",
            "2024 年欧盟哪个国家的失业率最高？",
            "2015 年到 2024 年哪国失业率降得最多？",
            "哪些国家的人口超过 2020 年？",
            "东盟人均 GDP 超过 10,000 美元。",
            "人均GDP超过一万多美元的东盟国家有哪些？",
            "人均GDP一万多美元以上的东盟国家有哪些？",
            "人均GDP超过上万美元的东盟国家有哪些？",
            "人均GDP上万美元以上的东盟国家有哪些？",
            "人均GDP超过数万美元的东盟国家有哪些？",
            "人口数十万以上的欧盟国家有哪些？",
            "人均GDP接近一万美元以上的东盟国家有哪些？",
            "人均GDP近万美元以上的东盟国家有哪些？",
            "人均GDP超过万余美元的东盟国家有哪些？",
            "人均GDP万余美元以上的东盟国家有哪些？",
            "人均GDP超过几万美元的东盟国家有哪些？",
            "人均GDP约一万美元以上的东盟国家有哪些？",
            "人均GDP大约一万美元以上的东盟国家有哪些？",
            "人均GDP超过约一万美元的东盟国家有哪些？",
            "人均GDP一万左右以上的东盟国家有哪些？",
            "人均GDP超过一万美元左右的东盟国家有哪些？",
            "人均GDP超过 1万多美元的东盟国家有哪些？",
            "人均GDP约 1 万美元以上的东盟国家有哪些？",
            "可再生能源占比在百分之五十以上的欧盟国家有哪些？",
            "可再生能源占比超过十分之一的欧盟国家有哪些？",
            "人均GDP超过万万美元的东盟国家有哪些？",
            "人均GDP超过两十万美元的东盟国家有哪些？",
            "人均GDP超过1万五千美元的东盟国家有哪些？",
            "失业率高于一般水平的欧盟国家有哪些？",
            "哪些国家失业率超过一半？",
            "哪些国家税率统一在平均以上？",
        ] {
            assert_eq!(level_line(q), None, "{q}");
        }
        assert_eq!(relation("2024 年欧盟哪个国家的失业率最高？"), Rel::Ranking);
        assert_eq!(
            focus("2024 年欧盟哪个国家的失业率最高？", Rel::Ranking, None),
            Focus::Max
        );
        assert_eq!(relation("欧盟各国哪年跨过 20%？"), Rel::Threshold);
    }

    /// The knowledge group's reading of a question's number (written_number) is the visual group's rule
    /// (next_facts question_number), span for span, so the value the flow declares is the one the check recomputes.
    #[test]
    fn the_question_number_is_read_alike_on_both_sides() {
        for span in [
            "10,000",
            "10000",
            "1万",
            "1 万",
            "1.5万",
            "2.345万",
            "3亿",
            "0.25",
            "12,345.60",
            "007",
            "1,0",
            "10,0000",
            ",100",
            "1.",
            "一万",
            "1万万",
            "",
            "1.2.3",
            "1.5亿",
            "1万五千",
            "两万五千",
            "三十万零五千",
            "一亿零三千",
            "一千零五百",
            "十万五",
            "一百万五",
            "一万五千五",
            "十五万五",
            "一亿五",
            "九千九百九十九亿九千九百九十九万九千九百九十九",
        ] {
            assert_eq!(
                written_number(span),
                crate::next_facts::question_number(span),
                "{span:?}"
            );
        }
    }

    /// The two readings of a number in Chinese numerals (zh_number here, next_facts question_zh_number) agree on every
    /// string of up to four numeral characters, well formed or not, and on each way every number to 30,000 (and a spread
    /// of larger ones) is written, with its shortened form where it has one.
    #[test]
    fn a_number_in_chinese_numerals_is_read_alike_on_both_sides() {
        let alphabet: Vec<char> = QUESTION_ZH_NUMERALS.chars().collect();
        let mut spans: Vec<String> = vec![String::new()];
        let mut level = vec![String::new()];
        for _ in 0..4 {
            level = level
                .iter()
                .flat_map(|s| alphabet.iter().map(move |c| format!("{s}{c}")))
                .collect();
            spans.extend(level.iter().cloned());
        }
        let mut read = 0;
        for s in &spans {
            let theirs = crate::next_facts::question_zh_number(s);
            assert_eq!(zh_number(s), theirs, "{s:?}");
            read += usize::from(theirs.is_some());
        }
        assert!(read > 100, "{read} of {} read", spans.len());
        let values = (1..=30_000u128).chain([
            100_005,
            305_000,
            1_050_000,
            10_055_000,
            100_003_000,
            150_000_000,
            100_050_000,
            999_999_999_999,
            120_000_000_000,
            100_000_000_001,
        ]);
        for v in values {
            for w in zh_written(v) {
                // a lone digit (yi (1) to jiu (9)) is no number: it is also a word
                let want = (v >= 10).then_some(v);
                assert_eq!(crate::next_facts::question_zh_number(&w), want, "{w:?}");
                assert_eq!(zh_number(&w), want, "{w:?}");
                let two = w.replace('二', "两");
                assert_eq!(
                    zh_number(&two),
                    crate::next_facts::question_zh_number(&two),
                    "{two:?}"
                );
                // the shortened form: the last place word dropped where the term before it sits one place above
                for cut in ["十", "百", "千", "千万"] {
                    if let Some(short) = w.strip_suffix(cut) {
                        assert_eq!(
                            zh_number(short),
                            crate::next_facts::question_zh_number(short),
                            "{short:?}"
                        );
                    }
                }
            }
        }
    }

    /// Whether a number stands alone in its question (stands_alone here, next_facts question_number_alone there) is read
    /// alike for every place and length of span in a list of questions with rough, partial and plain numbers.
    #[test]
    fn a_number_standing_alone_is_read_alike_on_both_sides() {
        for q in [
            "东盟国家中，哪些国家的人均GDP超过一万美元？",
            "人均GDP一万多美元以上的东盟国家有哪些？",
            "人均GDP约 1 万美元以上的东盟国家有哪些？",
            "人均 GDP 在 1.5 万美元以上的东盟国家有哪些？",
            "2024 年东盟哪些国家的人均 GDP 超过 10,000 美元？",
            "可再生能源占比在百分之五十以上、十分之一以下的欧盟国家有哪些？",
            "人均GDP超过一万五千美元左右，近万，数十万，万余，几万，一点五万，1万五千",
            "12345",
            "约一万",
        ] {
            let chars: Vec<char> = q.chars().collect();
            for from in 0..chars.len() {
                for stop in from..=(from + 8).min(chars.len()) {
                    assert_eq!(
                        stands_alone(&chars, from, stop),
                        crate::next_facts::question_number_alone(&chars, from, stop - from),
                        "{q} {from}..{stop}"
                    );
                }
            }
        }
    }
}
