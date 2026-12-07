//! New route, visual group: the number path every node prints through. A number goes on the page only through
//! `Ledger::num`, which marks its element with where the number was read (`data-src`) and enters it in the ledger;
//! `check_numbers` reads the written page back and fails any digit that is neither inside an element printing its ledger
//! entry as entered nor a table id the page names. Dates and years are numbers too: they go through the ledger with their
//! data row, and the check exempts no digit. A name whose digits are part of it (G20, EU27, PM2.5) is a ledger entry too:
//! `Ledger::label` marks it with the code-list or name row it was read from, and the page must print that row's text
//! exactly. Pure: it holds no state and writes nothing.

use std::collections::BTreeMap;

use serde_json::Value;

use crate::next_facts::{Fact, Row, Spec, SERIES_SRC};

/// A number from the data: where it was read (a claim id and column, or a series, row key and column), its value (for the
/// geometry) and its text as the data gives it (what the page prints).
#[derive(Clone, Debug, PartialEq)]
pub struct Num {
    pub src: String,
    pub value: f64,
    pub text: String,
}

/// Where a label is read: a row of a code list or name table, never a value.
pub const LABEL_SRC: &str = "name:";

/// The name row a leaf marks a place's name with (runtime/leaves_py/prod.py name_src): the Chinese name table, two-letter
/// codes as iso2 and the rest as iso3, as next_run's leaf_labels looks them up.
pub fn name_src(code: &str) -> String {
    format!(
        "{LABEL_SRC}zh_names:{}:{code}",
        if code.len() == 2 { "iso2" } else { "iso3" }
    )
}

/// Where a map point a leaf drew a place at is read: the point table (its name and sha256) and the code. A ledger entry of
/// this kind is never printed; it keeps the point ([lon, lat] as "lon,lat") with the page's request, so a replay of that
/// table can be held to it.
pub const POINT_SRC: &str = "point:";

/// The ledger entry of a place's map point read from `table` of `sha256`, and its text.
pub fn point_entry(table: &str, sha256: &str, code: &str, at: [f64; 2]) -> (String, String) {
    (
        format!("{POINT_SRC}{table}@{sha256}:{code}"),
        format!("{},{}", at[0], at[1]),
    )
}

/// Where a thing a layer was given and did not draw is kept: the layer and the thing's id (a place's code where the leaf
/// has one). A ledger entry of this kind is never printed; its text is why, in the leaf's words, so the page's request says
/// what the page leaves out.
pub const DROPPED_SRC: &str = "dropped:";

/// The ledger entry of an item `layer` dropped, and its text.
pub fn dropped_entry(layer: &str, id: &str, why: &str) -> (String, String) {
    (format!("{DROPPED_SRC}{layer}:{id}"), why.to_string())
}

/// A name from the data: the code-list or name row it was read from (`LABEL_SRC` then the table, the list and the code) and
/// that row's text as given. It may hold digits (G20, EU27, PM2.5) but is a name, not a number.
#[derive(Clone, Debug, PartialEq)]
pub struct Label {
    pub src: String,
    pub text: String,
}

/// A piece of prose: words (drafted by the program, or reworded and checked), a number from the data, a name from the
/// data, or a table id.
#[derive(Clone, Debug, PartialEq)]
pub enum Seg {
    Text(String),
    Num(Num),
    Label(Label),
    Ref(String),
}

/// The page's one script: it only says the page is laid out once the fonts are in (browser_qa.py waits for it).
pub const READY_JS: &str = "document.fonts.ready.then(function(){window.__ADN_READY=true;});";

pub fn esc(text: &str) -> String {
    text.replace('&', "&amp;")
        .replace('<', "&lt;")
        .replace('>', "&gt;")
        .replace('"', "&quot;")
        .replace('\'', "&#39;")
}

/// Whether the text prints the value: it reads as a number within half a unit of its last place.
pub(crate) fn prints(text: &str, value: f64) -> bool {
    let Ok(read) = text.parse::<f64>() else {
        return false;
    };
    let places = text.split_once('.').map_or(0, |(_, f)| f.len()) as i32;
    value.is_finite() && (read - value).abs() <= 0.5 * 10f64.powi(-places) + 1e-9
}

/// What the page has printed so far, and what it could not print.
#[derive(Debug, Default)]
pub struct Ledger {
    entries: BTreeMap<String, String>,
    /// Each value printed so far (its bits) with the source and text it was first printed with.
    values: BTreeMap<u64, (String, String)>,
    errors: Vec<String>,
}

impl Ledger {
    /// The one way a number goes on the page: the element `tag` (span in HTML, tspan in SVG) marked with its source. One
    /// value prints one way on a page, whichever source it is read from (a claim and the series row it is about).
    pub fn num(&mut self, tag: &str, class: &str, n: &Num) -> String {
        if !prints(&n.text, n.value) {
            self.errors.push(format!(
                "{}: the text {:?} does not print the value {}",
                n.src, n.text, n.value
            ));
        }
        if n.src.starts_with(LABEL_SRC) {
            self.errors.push(format!(
                "{}: a number is read from a value, not a name row",
                n.src
            ));
        }
        let first = self
            .values
            .entry((n.value + 0.0).to_bits())
            .or_insert_with(|| (n.src.clone(), n.text.clone()));
        if first.0 != n.src && first.1 != n.text {
            self.errors.push(format!(
                "{}: the value {} is printed {:?} here and {:?} at {}",
                n.src, n.value, n.text, first.1, first.0
            ));
        }
        self.enter(tag, class, &n.src, &n.text)
    }

    /// The one way a name with digits goes on the page: marked with its code-list or name row like a number, its text as
    /// that row gives it. A text with no letter is a number and goes through `num`.
    pub fn label(&mut self, tag: &str, class: &str, l: &Label) -> String {
        if !l.src.starts_with(LABEL_SRC) {
            self.errors.push(format!(
                "{}: a label is read from a name row ({LABEL_SRC}...)",
                l.src
            ));
        }
        if !l.text.chars().any(char::is_alphabetic) {
            self.errors.push(format!(
                "{}: {:?} holds no letter, so it is a number, not a name",
                l.src, l.text
            ));
        }
        self.enter(tag, class, &l.src, &l.text)
    }

    fn enter(&mut self, tag: &str, class: &str, src: &str, text: &str) -> String {
        match self.entries.get(src) {
            Some(printed) if printed != text => self
                .errors
                .push(format!("{src}: printed as both {printed:?} and {text:?}")),
            _ => {
                self.entries.insert(src.to_string(), text.to_string());
            }
        }
        format!(
            "<{tag} class=\"{class}\" data-src=\"{}\">{}</{tag}>",
            esc(src),
            esc(text)
        )
    }

    /// A piece of prose in elements `tag`: words escaped, numbers through `num`, names through `label`, table ids marked
    /// `data-ref`.
    pub fn segs(&mut self, tag: &str, segs: &[Seg]) -> String {
        segs.iter()
            .map(|seg| match seg {
                Seg::Text(text) => esc(text),
                Seg::Num(n) => self.num(tag, "n", n),
                Seg::Label(l) => self.label(tag, "nm", l),
                Seg::Ref(id) => format!("<{tag} data-ref=\"\">{}</{tag}>", esc(id)),
            })
            .collect()
    }

    /// The ledger the page comes back with, or every number it could not print, one per line.
    pub fn finish(self) -> Result<BTreeMap<String, String>, String> {
        if self.errors.is_empty() {
            Ok(self.entries)
        } else {
            Err(self.errors.join("\n"))
        }
    }
}

pub(crate) const VOID: [&str; 6] = ["meta", "link", "br", "img", "input", "hr"];
/// Attributes a reader is given as text (a screen reader reads them), checked as text.
pub(crate) const READ_ATTRS: [&str; 3] = ["aria-label", "alt", "title"];

/// The text with its character references read (so a digit cannot hide in one).
pub(crate) fn unescape(text: &str) -> String {
    let mut out = String::new();
    let mut rest = text;
    while let Some(at) = rest.find('&') {
        out.push_str(&rest[..at]);
        rest = &rest[at..];
        let Some(end) = rest.find(';').filter(|e| *e <= 10) else {
            out.push('&');
            rest = &rest[1..];
            continue;
        };
        let name = &rest[1..end];
        let ch = match name {
            "amp" => Some('&'),
            "lt" => Some('<'),
            "gt" => Some('>'),
            "quot" => Some('"'),
            "nbsp" => Some(' '),
            _ => name
                .strip_prefix("#x")
                .or_else(|| name.strip_prefix("#X"))
                .and_then(|h| u32::from_str_radix(h, 16).ok())
                .or_else(|| name.strip_prefix('#').and_then(|d| d.parse().ok()))
                .and_then(char::from_u32),
        };
        match ch {
            Some(c) => {
                out.push(c);
                rest = &rest[end + 1..];
            }
            None => {
                out.push('&');
                rest = &rest[1..];
            }
        }
    }
    out.push_str(rest);
    out
}

/// The digit runs of a text, full-width digits read as ASCII, a point or comma kept between two digits.
fn digit_runs(text: &str) -> Vec<String> {
    let chars: Vec<char> = text
        .chars()
        .map(|c| {
            if ('０'..='９').contains(&c) {
                char::from_u32(c as u32 - '０' as u32 + '0' as u32).unwrap_or(c)
            } else {
                c
            }
        })
        .collect();
    let mut runs = Vec::new();
    let mut i = 0;
    while i < chars.len() {
        if !chars[i].is_ascii_digit() {
            i += 1;
            continue;
        }
        let start = i;
        while i < chars.len()
            && (chars[i].is_ascii_digit()
                || (matches!(chars[i], '.' | ',')
                    && chars.get(i + 1).is_some_and(char::is_ascii_digit)))
        {
            i += 1;
        }
        runs.push(chars[start..i].iter().collect());
    }
    runs
}

/// A tag's name and attributes (values unescaped); quotes may hold '>'.
pub(crate) fn tag_parts(tag: &str) -> (String, Vec<(String, String)>) {
    let tag = tag.trim_end_matches('/');
    let name_end = tag.find(|c: char| c.is_whitespace()).unwrap_or(tag.len());
    let name = tag[..name_end].to_ascii_lowercase();
    let mut attrs = Vec::new();
    let chars: Vec<char> = tag[name_end..].chars().collect();
    let mut i = 0;
    while i < chars.len() {
        while i < chars.len() && chars[i].is_whitespace() {
            i += 1;
        }
        let start = i;
        while i < chars.len() && !chars[i].is_whitespace() && chars[i] != '=' {
            i += 1;
        }
        let key = chars[start..i]
            .iter()
            .collect::<String>()
            .to_ascii_lowercase();
        let mut value = String::new();
        if i < chars.len() && chars[i] == '=' {
            i += 1;
            let quote = chars.get(i).copied().filter(|q| matches!(q, '"' | '\''));
            if quote.is_some() {
                i += 1;
            }
            let from = i;
            while i < chars.len()
                && match quote {
                    Some(q) => chars[i] != q,
                    None => !chars[i].is_whitespace(),
                }
            {
                i += 1;
            }
            value = chars[from..i].iter().collect();
            if quote.is_some() {
                i += 1;
            }
        }
        if !key.is_empty() {
            attrs.push((key, unescape(&value)));
        }
    }
    (name, attrs)
}

/// How many bytes a comment's body (what follows `<!--`) spans, its `-->` included; all of it when unclosed, as the
/// browser hides the rest. A comment the browser ends elsewhere (`<!-->`, `<!--->`, a `--!>` inside) is refused, not
/// followed: what comes after its early end would be drawn and read by nobody here.
pub(crate) fn comment_len(body: &str) -> Result<usize, String> {
    let end = body.find("-->");
    if body.starts_with('>')
        || body.starts_with("->")
        || body[..end.unwrap_or(body.len())].contains("--!>")
    {
        let head: String = body.chars().take(30).collect();
        return Err(format!(
            "a comment the browser ends early: <!--{head:?}; only <!-- ... --> is read"
        ));
    }
    Ok(end.map_or(body.len(), |e| e + 3))
}

/// Where the tag starting at `<` ends (its `>`), quotes skipped.
pub(crate) fn tag_end(html: &str) -> Option<usize> {
    let mut quote = None;
    for (i, c) in html.char_indices().skip(1) {
        match (quote, c) {
            (None, '"' | '\'') => quote = Some(c),
            (Some(q), c) if c == q => quote = None,
            (None, '>') => return Some(i),
            _ => {}
        }
    }
    None
}

enum Mark {
    Src(String),
    Ref,
}

struct Open {
    name: String,
    mark: Option<Mark>,
    text: String,
    /// the program's unanswered line (<p class="unanswered" data-asked="...">), the one place the words may stand
    unanswered: bool,
}

/// A word that says a part of the question cannot be answered (runtime/pi/assets/unanswered-words.tsv, read as data).
fn unanswered_word(text: &str) -> Option<&'static str> {
    include_str!("../runtime/pi/assets/unanswered-words.tsv")
        .lines()
        .map(str::trim)
        .filter(|w| !w.is_empty() && !w.starts_with('#'))
        .find(|w| {
            text.chars()
                .filter(|c| !c.is_whitespace())
                .collect::<String>()
                .contains(w)
        })
}

/// The page check: every text of the page (and every attribute a reader is read), with its character references read, holds
/// digits only inside an element marked `data-src` that prints its ledger entry (a number or a label) as entered, or inside an element marked
/// `data-ref` that names one of `refs`. No digit is exempt: a year or a date is a ledger entry like any number. The page's
/// one script must be READY_JS. Each finding is one line.
pub fn check_numbers(
    html: &str,
    ledger: &BTreeMap<String, String>,
    refs: &[String],
) -> Vec<String> {
    let mut off = Vec::new();
    let mut open: Vec<Open> = Vec::new();
    let plain = |text: &str, off: &mut Vec<String>| {
        for run in digit_runs(text) {
            off.push(format!(
                "the digits {run} in {:?} come from no ledger entry",
                text.trim()
            ));
        }
        // a half year's word is a period too: the leaf prints it marked (<span data-src="...Sn.h">上</span>半年), so an
        // unmarked 上半年 / 下半年 names a half no row was read for
        if ["上半年", "下半年"].iter().any(|h| text.contains(h)) {
            off.push(format!(
                "the half year in {:?} comes from no ledger entry",
                text.trim()
            ));
        }
    };
    let close = |shut: Open, off: &mut Vec<String>| match shut.mark {
        Some(Mark::Src(src)) => match ledger.get(&src) {
            Some(printed) if printed == shut.text.trim() => {}
            Some(printed) => off.push(format!(
                "{src} prints {:?}, its ledger entry is {printed:?}",
                shut.text.trim()
            )),
            None => off.push(format!(
                "{src} is not in the ledger (it prints {:?})",
                shut.text.trim()
            )),
        },
        Some(Mark::Ref) if !refs.iter().any(|r| r == shut.text.trim()) => off.push(format!(
            "{:?} is not a table the page names",
            shut.text.trim()
        )),
        _ => {}
    };
    let mut rest = html;
    while !rest.is_empty() {
        if let Some(comment) = rest.strip_prefix("<!--") {
            match comment_len(comment) {
                Ok(n) => rest = &comment[n..],
                Err(e) => {
                    off.push(e);
                    break;
                }
            }
            continue;
        }
        if let Some(section) = rest.strip_prefix("<![CDATA[") {
            // In svg the browser shows it as text, which no reader here would see: refused, never skipped.
            off.push(format!(
                "a CDATA section is not read: {:?}",
                section.split("]]>").next().unwrap_or("")
            ));
            rest = section.find("]]>").map_or("", |e| &section[e + 3..]);
            continue;
        }
        if rest.starts_with('<') {
            let Some(end) = tag_end(rest) else {
                off.push("a tag is not closed".into());
                break;
            };
            let tag = &rest[1..end];
            rest = &rest[end + 1..];
            if let Some(bang) = tag.strip_prefix('!') {
                // only comments (above) and the doctype are skipped
                if !bang.to_ascii_lowercase().starts_with("doctype") {
                    off.push(format!("<{tag}> is neither a comment nor the doctype"));
                }
                continue;
            }
            if let Some(name) = tag.strip_prefix('/') {
                let name = name.trim().to_ascii_lowercase();
                if open.iter().any(|o| o.name == name) {
                    while let Some(shut) = open.pop() {
                        let done = shut.name == name;
                        close(shut, &mut off);
                        if done {
                            break;
                        }
                    }
                }
                continue;
            }
            let (name, attrs) = tag_parts(tag);
            for (key, value) in &attrs {
                if READ_ATTRS.contains(&key.as_str()) {
                    plain(value, &mut off);
                    if let Some(w) = unanswered_word(value) {
                        off.push(format!("{w:?} in {:?} says a part cannot be answered, and only the program's unanswered line may", value.trim()));
                    }
                }
            }
            if name == "style" || name == "script" {
                let shut = format!("</{name}");
                let Some(at) = rest.to_ascii_lowercase().find(&shut) else {
                    off.push(format!("a {name} is not closed"));
                    break;
                };
                if name == "script" && &rest[..at] != READY_JS {
                    off.push("the page holds a script that is not the renderer's".into());
                }
                rest = &rest[at..];
                rest = tag_end(rest).map_or("", |e| &rest[e + 1..]);
                continue;
            }
            if tag.trim_end().ends_with('/') || VOID.contains(&name.as_str()) {
                continue;
            }
            let attr = |k: &str| {
                attrs
                    .iter()
                    .find(|(key, _)| key == k)
                    .map(|(_, v)| v.clone())
            };
            let mark = attr("data-src")
                .map(Mark::Src)
                .or_else(|| attr("data-ref").map(|_| Mark::Ref));
            let unanswered = attr("data-asked").is_some()
                && attr("class").is_some_and(|c| c.split_whitespace().any(|c| c == "unanswered"));
            open.push(Open {
                name,
                mark,
                text: String::new(),
                unanswered,
            });
            continue;
        }
        let next = rest.find('<').unwrap_or(rest.len());
        let text = unescape(&rest[..next]);
        rest = &rest[next..];
        if let Some(w) = unanswered_word(&text).filter(|_| !open.iter().any(|o| o.unanswered)) {
            off.push(format!("{w:?} in {:?} says a part cannot be answered, and only the program's unanswered line may", text.trim()));
        }
        match open.iter_mut().rev().find(|o| o.mark.is_some()) {
            Some(marked) => marked.text.push_str(&text),
            None => plain(&text, &mut off),
        }
    }
    while let Some(shut) = open.pop() {
        close(shut, &mut off);
    }
    off
}

/// The distinct saturated colours (#rrggbb, HSL saturation above 0.25 and lightness inside 0.1..0.9) the page names.
pub fn saturated_colours(html: &str) -> Vec<String> {
    let mut out: Vec<String> = Vec::new();
    for (at, _) in html.match_indices('#') {
        let Some(hex) = html
            .get(at + 1..at + 7)
            .filter(|h| h.chars().all(|c| c.is_ascii_hexdigit()))
        else {
            continue;
        };
        if html[at + 7..].starts_with(|c: char| c.is_ascii_alphanumeric()) {
            continue;
        }
        let channel =
            |i: usize| u8::from_str_radix(&hex[i..i + 2], 16).map_or(0.0, |v| v as f64 / 255.0);
        let (r, g, b) = (channel(0), channel(2), channel(4));
        let (hi, lo) = (r.max(g).max(b), r.min(g).min(b));
        let light = (hi + lo) / 2.0;
        let saturation = if hi == lo {
            0.0
        } else {
            (hi - lo) / (1.0 - (2.0 * light - 1.0).abs())
        };
        let colour = format!("#{}", hex.to_ascii_lowercase());
        if saturation > 0.25 && light > 0.1 && light < 0.9 && !out.contains(&colour) {
            out.push(colour);
        }
    }
    out
}

/// The relations a page may state over value facts (data-cmp) and the word-table keys whose words state each: a headline or
/// note marked with one must print one of them. The words are the leaf's table, read here as data (include_str), so the
/// check and the leaf hold the same few words.
const RELATIONS: [(&str, &[&str]); 3] = [
    ("max", &["column.note.vs_next"]),
    ("next", &["column.note.vs_next"]),
    ("gt", &["column.note.vs_next"]),
];

/// The change a note states of one series between two of its periods (data-cmp="change", design-1119-notes-relations 2.2,
/// sm2's one line), and the word-table keys whose words state it by its direction: kept apart from RELATIONS, whose words
/// an h1 may not hold bare (a title like "population growth rate" holds the word for growth and states no change).
const CHANGE: &str = "change";
const CHANGE_WORDS: [(&str, &[&str]); 2] =
    [("up", &["line.note.up"]), ("down", &["line.note.down"])];

/// Two relations a note states of two value facts by their quantity (12-01, the composition page's notes: a part against the
/// rest of the whole, the first against the second, a value against the mean), each judged by its own rule (quantity_holds), kept
/// apart from RELATIONS as CHANGE is (an h1 may hold their words bare: a title of "times" or "gap" states no relation):
///   times  the element prints the quotient data-a / data-b (data-b not 0), and its words hold the times word;
///   diff   it prints the difference data-a - data-b, and its words hold one of the difference words.
const TIMES: &str = "times";
const DIFF: &str = "diff";
const QUANTITY_WORDS: [(&str, &[&str]); 2] = [
    ("times", &["cmp.times"]),
    (
        "diff",
        &[
            "cmp.diff.gap",
            "cmp.diff.more",
            "cmp.diff.less",
            "cmp.diff.higher",
            "cmp.diff.lower",
        ],
    ),
];

/// quantity_holds: an element with data-cmp "times" or "diff" (QUANTITY_WORDS) names two facts the request defines, data-a and
/// data-b, whose computed values (layer 1's, from the data rows by their definitions) give the quotient a / b or the difference
/// a - b; the element prints a ledger entry of another fact whose computed value is that quantity (to PARTS_NOISE, relative),
/// at least one of the two's own codes (operand_codes) by its name row and no other code of that row (a note stands beside one of
/// them: an end note at its bar), and the relation's words outside its printed sources. data-b at 0 refuses a quotient. A note
/// that names one of two coded operands stands at the other's row: its data-at (the code of the bar it sits on, the leaf's
/// mark) is the unnamed one's code, else both are named (68 12-01 04:1x: a multiple beside a bar that is not its operand reads as
/// that bar's). One line per finding.
#[allow(clippy::too_many_arguments)]
fn quantity_holds(
    shown: &str,
    body: &str,
    rel: &str,
    (a, b): (Option<&str>, Option<&str>),
    at: Option<&str>,
    ledger: &BTreeMap<String, String>,
    spec: &Spec,
    facts: &[Fact],
) -> Vec<String> {
    let (Some(ka), Some(kb)) = (
        a.and_then(|a| fact_key(a, spec)),
        b.and_then(|b| fact_key(b, spec)),
    ) else {
        return vec![format!(
            "{shown:?}: data-cmp {rel:?} with no data-a and data-b the request defines"
        )];
    };
    let value = |k: &str| facts.iter().find(|f| f.key == k).map(|f| f.v);
    let (Some(va), Some(vb)) = (value(ka), value(kb)) else {
        return vec![format!("{shown:?}: {ka} or {kb} has no computed value")];
    };
    if rel == TIMES && vb == 0.0 {
        return vec![format!("{shown:?}: {kb} is 0, no quotient of it")];
    }
    let want = if rel == TIMES { va / vb } else { va - vb };
    let mut off = Vec::new();
    let seen = printed(body);
    // a printed entry of another fact whose computed value is that quantity (to float noise: layer 1 works both out from the
    // same rows); its text is the number check's
    let reads = |src: &str| {
        let base = src.strip_prefix("fact:").and_then(|k| k.split('.').next());
        base.is_some_and(|k| k != ka && k != kb)
            && ledger.contains_key(src)
            && base
                .and_then(value)
                .is_some_and(|v| (v - want).abs() <= PARTS_NOISE * want.abs().max(1.0))
    };
    if !seen.iter().any(|p| reads(p)) {
        off.push(format!(
            "{shown:?}: it prints no entry that reads {rel} of {ka} and {kb} ({want})"
        ));
    }
    // the names: a note stands beside one of the two (an end note at its bar, whose row's name labels it), so it names at least
    // one of the codes the two have; and no other code of the name rows it names them by (a number set against a third member)
    let codes = match operand_codes(ka, kb, spec) {
        Ok(codes) => codes,
        Err(why) => {
            off.push(format!("{shown:?}: {why}"));
            return off;
        }
    };
    let named: Vec<(&str, &str)> = seen
        .iter()
        .filter(|p| p.starts_with(LABEL_SRC))
        .filter_map(|p| p.rsplit_once(':'))
        .collect();
    let rows: Vec<&str> = named
        .iter()
        .filter(|(_, c)| codes.iter().any(|x| x == c))
        .map(|(row, _)| *row)
        .collect();
    if !codes.is_empty() && rows.is_empty() {
        off.push(format!(
            "{shown:?}: it names neither of the codes {codes:?} of {ka} and {kb}"
        ));
    }
    if let Some((_, c)) = named
        .iter()
        .find(|(row, c)| rows.contains(row) && !codes.iter().any(|x| x == c))
    {
        off.push(format!(
            "{shown:?}: it names {c}, a code of neither {ka} nor {kb}"
        ));
    }
    // one of two coded operands unnamed: the note stands at that one's row (data-at), the bar naming it
    let unnamed: Vec<&String> = codes
        .iter()
        .filter(|c| !named.iter().any(|(row, n)| rows.contains(row) && n == c))
        .collect();
    if codes.len() == 2 && unnamed.len() == 1 && at != Some(unnamed[0].as_str()) {
        off.push(match at {
            None => format!(
                "{shown:?}: it names one of {codes:?} and stands at no row (data-at): it names both"
            ),
            Some(row) => format!(
                "{shown:?}: it leaves {} unnamed but stands at {row}'s row, not at {}'s",
                unnamed[0], unnamed[0]
            ),
        });
    }
    let table = word_table();
    let said = text_outside(body, "data-src");
    let words = QUANTITY_WORDS
        .iter()
        .filter(|(r, _)| *r == rel)
        .flat_map(|(_, keys)| keys.iter())
        .filter_map(|k| table[*k].as_str())
        .filter(|w| !w.is_empty());
    if !words.into_iter().any(|w| said.contains(w)) {
        off.push(format!("{shown:?}: its words state no {rel} comparison"));
    }
    off
}

/// The words of a change's direction ("up" or "down"): each of its word-table phrases as the words between its slots
/// ({base}, {v}: printed sources, left out of the text the check reads), non-empty, in their order.
fn change_words(dir: &str) -> Vec<Vec<String>> {
    let table = word_table();
    CHANGE_WORDS
        .iter()
        .filter(|(d, _)| *d == dir)
        .flat_map(|(_, keys)| keys.iter())
        .filter_map(|k| table[*k].as_str())
        .map(|w| {
            let mut parts = Vec::new();
            let mut rest = w;
            while let Some(i) = rest.find('{') {
                parts.push(rest[..i].trim().to_string());
                rest = rest[i..].find('}').map_or("", |j| &rest[i + j + 1..]);
            }
            parts.push(rest.trim().to_string());
            parts.retain(|p| !p.is_empty());
            parts
        })
        .filter(|parts| !parts.is_empty())
        .collect()
}

/// Whether `said` holds every word of `parts` in their order.
fn says_in_order(said: &str, parts: &[String]) -> bool {
    let mut at = 0;
    parts.iter().all(|p| {
        said[at..]
            .find(p.as_str())
            .map(|i| at += i + p.len())
            .is_some()
    })
}

/// change_holds: an element with data-cmp="change" states the change of one series between two periods, from the
/// request's fact definitions alone: data-a is a fact of op minus or change whose two operands read one series (op last at
/// one period, or op value at its time: the same table, filter and format) at two different periods. Its computed value
/// must be above 0: with the first operand the later period the words say it went up (up words, never down words); with
/// it the earlier, down (a fall written as the earlier less the later, printed positive; a change is a share of its base,
/// so only up, over the earlier). The element prints data-a and the earlier period (period:<table>:<period>), the base it
/// is said from. One line per finding.
fn change_holds(
    shown: &str,
    body: &str,
    a: Option<&str>,
    spec: &Spec,
    facts: &[Fact],
) -> Vec<String> {
    let def = |k: &str| spec.facts.iter().find(|(key, _)| key == k).map(|(_, q)| q);
    let seen = printed(body);
    let Some(a) = a.filter(|a| seen.iter().any(|p| p == a)) else {
        return vec![format!(
            "{shown:?}: data-cmp \"change\" with no data-a printed in it"
        )];
    };
    let Some(key) = fact_key(a, spec) else {
        return vec![format!("{shown:?}: {a} is no defined fact")];
    };
    // one operand: its series (table, filter, format) and the period it reads
    let read = |k: &Value| -> Option<(Value, String)> {
        let q = def(k.as_str()?)?;
        let at = match q["op"].as_str()? {
            "last" if q["from"] == q["to"] => q["from"].as_str()?,
            "value" => q["time"].as_str()?,
            _ => return None,
        };
        let series = Value::Array(vec![
            q["table"].clone(),
            q["filter"].clone(),
            q["fmt"].clone(),
        ]);
        Some((series, at.to_string()))
    };
    let Some(q) = def(key).filter(|q| q["op"] == "minus" || q["op"] == "change") else {
        return vec![format!(
            "{shown:?}: {key} is not a change (op minus or change)"
        )];
    };
    let (Some((sx, px)), Some((sy, py))) = (read(&q["a"]), read(&q["b"])) else {
        return vec![format!(
            "{shown:?}: {key} is not one series read at two periods"
        )];
    };
    if sx != sy || px == py {
        return vec![format!(
            "{shown:?}: {key} is not one series read at two periods"
        )];
    }
    let Some(v) = facts.iter().find(|f| f.key == key).map(|f| f.v) else {
        return vec![format!("{shown:?}: {key} has no computed value")];
    };
    let mut off = Vec::new();
    let up = px > py;
    if v <= 0.0 || (q["op"] == "change" && !up) {
        off.push(format!(
            "{shown:?}: {key} is not a change above 0 over its earlier period"
        ));
    }
    let table = sx[0].as_str().unwrap_or_default();
    let base = if up { &py } else { &px };
    if !seen.iter().any(|p| *p == format!("period:{table}:{base}")) {
        off.push(format!(
            "{shown:?}: it does not print the period {base} it changes from"
        ));
    }
    // the series it is of: a code of the series' filter printed as a name (a number under another series' name is off)
    let codes: Vec<&str> = sx[1].as_object().map_or(Vec::new(), |f| {
        f.values().filter_map(Value::as_str).collect()
    });
    if !seen
        .iter()
        .any(|p| p.starts_with("name:") && codes.iter().any(|c| p.rsplit(':').next() == Some(*c)))
    {
        off.push(format!(
            "{shown:?}: it prints no name of the series {key} reads"
        ));
    }
    let said = text_outside(body, "data-src");
    let (dir, other) = if up { ("up", "down") } else { ("down", "up") };
    if !change_words(dir).iter().any(|w| says_in_order(&said, w)) {
        off.push(format!("{shown:?}: its words state no {dir} change"));
    }
    if change_words(other).iter().any(|w| says_in_order(&said, w)) {
        off.push(format!(
            "{shown:?}: its words state a change that went {other}, not {dir}"
        ));
    }
    off
}

/// The leaf's word table, read here as data (include_str), so the check and the leaf hold the same words.
pub(crate) fn word_table() -> &'static Value {
    static WORDS: std::sync::OnceLock<Value> = std::sync::OnceLock::new();
    WORDS.get_or_init(|| {
        serde_json::from_str(include_str!("../runtime/leaves_py/words.zh.json")).unwrap_or_default()
    })
}

/// The word-table key of the scope phrase a comparison over a set narrower than the full set says (scope_said); the leaf
/// reads the same key (wbkit.FINDING_WORDS["scope"]). The phrase says "among the ones drawn", and it is true
/// whenever the check passes: the set comparison() compares over holds every drawn member (the family) and may hold more
/// (a code the rows compute but the cut left off the picture), and the leaf names as first and second only drawn members,
/// which the check requires to be the set's first and second; first and second of a set are first and second of any part
/// of it that holds them. It does not claim "every member with data" (a member the cut left out may have data).
const SCOPE_WORD: &str = "scope.within";

/// The words of a relation, as the word table gives them, their leading and trailing punctuation trimmed.
fn relation_words(rel: &str) -> Vec<String> {
    let table = word_table();
    let keys = RELATIONS
        .iter()
        .find(|(r, _)| *r == rel)
        .map_or(&[][..], |(_, k)| *k);
    keys.iter()
        .filter_map(|k| table[*k].as_str())
        .map(|w| {
            w.trim_matches(['\u{ff0c}', '\u{3001}', '\u{ff1b}'])
                .to_string()
        })
        .filter(|w| !w.is_empty())
        .collect()
}

/// An element of a page: its name, its attributes and the byte range of its inner html (empty for a void or self-closed one).
struct El {
    name: String,
    attrs: Vec<(String, String)>,
    inner: std::ops::Range<usize>,
}

impl El {
    fn attr(&self, key: &str) -> Option<&str> {
        self.attrs
            .iter()
            .find(|(k, _)| k == key)
            .map(|(_, v)| v.as_str())
    }
}

/// Every element of the html in page order, nesting followed by name; comments, the doctype and the bodies of style and
/// script skipped.
fn elements(html: &str) -> Vec<El> {
    let (mut out, mut open): (Vec<El>, Vec<usize>) = (Vec::new(), Vec::new());
    let mut at = 0;
    while let Some(lt) = html[at..].find('<').map(|i| at + i) {
        if let Some(body) = html[lt..].strip_prefix("<!--") {
            at = lt + 4 + comment_len(body).unwrap_or(body.len());
            continue;
        }
        let Some(end) = tag_end(&html[lt..]) else {
            break;
        };
        let tag = &html[lt + 1..lt + end];
        at = lt + end + 1;
        if tag.starts_with('!') {
            continue;
        }
        if let Some(name) = tag.strip_prefix('/') {
            let name = name.trim().to_ascii_lowercase();
            if let Some(i) = open.iter().rposition(|&o| out[o].name == name) {
                open.drain(i..).for_each(|o| out[o].inner.end = lt);
            }
            continue;
        }
        let (name, attrs) = tag_parts(tag);
        let shut = tag.trim_end().ends_with('/') || VOID.contains(&name.as_str());
        out.push(El {
            name: name.clone(),
            attrs,
            inner: at..at,
        });
        if name == "style" || name == "script" {
            let close = html[at..]
                .to_ascii_lowercase()
                .find(&format!("</{name}"))
                .map_or(html.len(), |i| at + i);
            if let Some(e) = out.last_mut() {
                e.inner.end = close;
            }
            at = close;
        } else if !shut {
            open.push(out.len() - 1);
        }
    }
    open.into_iter().for_each(|o| out[o].inner.end = html.len());
    out
}

/// The text of an html fragment, character references read, leaving out what lies inside any element carrying `skip`.
pub(crate) fn text_outside(frag: &str, skip: &str) -> String {
    let inside: Vec<_> = elements(frag)
        .into_iter()
        .filter(|e| e.attr(skip).is_some())
        .map(|e| e.inner)
        .collect();
    let (mut out, mut at) = (String::new(), 0);
    while at < frag.len() {
        if frag[at..].starts_with('<') {
            at += tag_end(&frag[at..]).map_or(frag.len() - at, |e| e + 1);
            continue;
        }
        let next = frag[at..].find('<').map_or(frag.len(), |i| at + i);
        if !inside.iter().any(|r| r.contains(&at)) {
            out.push_str(&unescape(&frag[at..next]));
        }
        at = next;
    }
    out
}

/// The data-src values printed in an html fragment.
pub(crate) fn printed(frag: &str) -> Vec<String> {
    elements(frag)
        .into_iter()
        .filter_map(|e| e.attr("data-src").map(str::to_string))
        .collect()
}

/// The comparison set of a value fact, derived from the request's fact definitions alone (never from the page): every fact
/// whose definition has op value and the same table, time and format, and a filter over the same one dimension (its value
/// one code, or a list for a merged node), less a total row's (total_row: the whole is printed as ever, never compared with
/// its parts) and less a whole summed in the request (a list holding every code the set's other facts hold: a flow side's
/// whole over all its codes, while a merged node, "other", holds only its own and stays). Empty when `key` is no such
/// fact, or a whole.
fn family<'a>(key: &str, spec: &'a Spec) -> Vec<&'a str> {
    let shape = |q: &Value| {
        let filter = q.get("filter")?.as_object().filter(|f| f.len() == 1)?;
        let dim = filter.keys().next()?.clone();
        (q["op"] == "value").then(|| (q["table"].clone(), q["time"].clone(), q["fmt"].clone(), dim))
    };
    let total = |q: &Value| {
        let one = q["filter"]
            .as_object()
            .and_then(|f| f.iter().next())
            .and_then(|(d, c)| Some((d, c.as_str()?)));
        one.is_some_and(|(d, c)| total_row(q["table"].as_str().unwrap_or_default(), d, c))
    };
    let Some(want) = spec
        .facts
        .iter()
        .find(|(k, _)| k == key)
        .filter(|(_, q)| !total(q))
        .and_then(|(_, q)| shape(q))
    else {
        return Vec::new();
    };
    let mut set: Vec<&str> = spec
        .facts
        .iter()
        .filter(|(_, q)| shape(q).as_ref() == Some(&want) && !total(q))
        .map(|(k, _)| k.as_str())
        .collect();
    set.sort_unstable();
    set.dedup();
    // each member's codes on the set's one dimension; a list holding all the others' is their sum, no part of them
    let codes = |k: &str| -> (bool, Vec<String>) {
        let v = spec
            .facts
            .iter()
            .find(|(key, _)| key == k)
            .and_then(|(_, q)| q["filter"].as_object()?.values().next().cloned());
        match v {
            Some(Value::Array(cs)) => (
                true,
                cs.iter()
                    .filter_map(Value::as_str)
                    .map(str::to_string)
                    .collect(),
            ),
            Some(Value::String(c)) => (false, vec![c]),
            _ => (false, Vec::new()),
        }
    };
    let held: Vec<(&str, (bool, Vec<String>))> = set.iter().map(|k| (*k, codes(k))).collect();
    let whole = |k: &str| {
        held.iter()
            .find(|(m, _)| *m == k)
            .is_some_and(|(_, (list, cs))| {
                *list
                    && held.len() > 1
                    && held
                        .iter()
                        .filter(|(m, _)| *m != k)
                        .all(|(_, (_, o))| o.iter().all(|c| cs.contains(c)))
            })
    };
    if whole(key) {
        return Vec::new();
    }
    set.retain(|k| !whole(k));
    set
}

/// The comparison set of a share fact, from the request's fact definitions alone (never from the page), each member with its
/// code: `d` the one dimension on which its numerator and denominator (value facts the request defines) hold the same single
/// code, every share fact of the same format whose numerator and denominator hold one code on `d` alike and, `d` left out,
/// the same filter, table, time and format as its own (a list compared as written). Empty when `key` is no such fact, when
/// its numerator and denominator are one (a share of 1), when two dimensions each give two codes or more, when a share fact
/// over the same denominator stands at a code outside the set, or when the set holds fewer than two codes.
fn share_family<'a>(key: &str, spec: &'a Spec) -> Vec<(&'a str, String)> {
    share_split(key, spec).map_or_else(Vec::new, |(_, set)| set)
}

/// share_family with the dimension its codes stand on.
fn share_split<'a>(key: &str, spec: &'a Spec) -> Option<(String, Vec<(&'a str, String)>)> {
    let def = move |k: &Value| {
        k.as_str()
            .and_then(|k| spec.facts.iter().find(|(key, _)| key == k))
            .map(|(_, q)| q)
    };
    let side = |k: &Value, d: &str| {
        let q = def(k).filter(|q| q["op"] == "value")?;
        let mut filter = q.get("filter")?.as_object()?.clone();
        let code = filter.remove(d)?.as_str()?.to_string();
        Some((
            code,
            Value::Array(vec![
                Value::Object(filter),
                q["table"].clone(),
                q["time"].clone(),
                q["fmt"].clone(),
            ]),
        ))
    };
    let split = |q: &Value, d: &str| {
        let ((ca, num), (cb, den)) = (side(&q["a"], d)?, side(&q["b"], d)?);
        (q["op"] == "share" && ca == cb).then_some((ca, num, den))
    };
    let own = def(&Value::from(key)).filter(|q| q["op"] == "share")?;
    let dims: Vec<String> = def(&own["a"])
        .and_then(|q| q["filter"].as_object())
        .map(|f| f.keys().cloned().collect())
        .unwrap_or_default();
    let mut found = Vec::new();
    for d in &dims {
        let Some((code, num, den)) = split(own, d) else {
            continue;
        };
        if num == den {
            return None;
        }
        // a total row's code on `d` (total_row, at the numerator's table) is no member, nor compared
        let table = def(&own["a"])
            .and_then(|q| q["table"].as_str())
            .unwrap_or_default();
        if total_row(table, d, &code) {
            continue;
        }
        let at = |want: &Value| -> Vec<(&'a str, String, bool)> {
            let held = spec.facts.iter().filter_map(|(k, q)| {
                split(q, d).map(|(c, n, b)| (k.as_str(), c, n, b, q.get("fmt") == own.get("fmt")))
            });
            held.filter(|(_, c, _, b, _)| b == want && !total_row(table, d, c))
                .map(|(k, c, n, _, fmt)| (k, c, fmt && n == num))
                .collect()
        };
        let mut set: Vec<(&str, String)> = at(&den)
            .into_iter()
            .filter(|m| m.2)
            .map(|(k, c, _)| (k, c))
            .collect();
        let codes: std::collections::BTreeSet<&String> = set.iter().map(|(_, c)| c).collect();
        if codes.len() >= 2 {
            let covered = at(&den).iter().all(|(_, c, _)| codes.contains(c));
            set.sort_unstable();
            set.dedup();
            found.push((d.clone(), if covered { set } else { Vec::new() }));
        }
    }
    (found.len() == 1 && !found[0].1.is_empty()).then(|| found.remove(0))
}

/// The prefix of a part's code in a comparison set (share_parts): `parts:<dimension>:<its codes, sorted, comma-joined>`, so
/// a part's copies under other keys are one member, as a share's code makes them.
const PARTS_CODE: &str = "parts:";

/// The code of the rest of a whole (share_parts): one less the parts' shares, a member computed by the check.
const PARTS_REST: &str = "rest";

/// How far the parts' shares may sum past one (floating noise) before they say more than the whole.
const PARTS_NOISE: f64 = 1e-9;

/// The parts of one whole a share fact is one of (design-1119-notes-relations 2.1, q2's composition steps), from the
/// request's fact definitions alone (never from the page): a share whose numerator and denominator are plain value facts
/// (op value, nothing past table, time, fmt and filter) of one table, time and format whose filters differ on one dimension
/// only, the denominator's code there a total row (total_row) and none of the numerator's codes (one, or a list) one. Its
/// set: every share fact of the same format over the same denominator and dimension, each standing for its codes
/// (PARTS_CODE); a part's copies (the same codes under another key, as comp_top is of share.fossil.DE) are one part.
/// None when `key` is no such share, two parts' codes overlap, or fewer than two parts stand.
fn share_parts<'a>(key: &str, spec: &'a Spec) -> Option<Vec<(&'a str, String)>> {
    let def = |k: &str| spec.facts.iter().find(|(key, _)| key == k).map(|(_, q)| q);
    let plain = |q: &Value| {
        q["op"] == "value"
            && q.as_object().is_some_and(|o| {
                o.keys()
                    .all(|k| matches!(k.as_str(), "op" | "table" | "time" | "fmt" | "filter"))
            })
    };
    // a share's whole (its denominator's key), the dimension it splits on and its codes there, sorted
    let part = |q: &Value| -> Option<(String, String, Vec<String>)> {
        if q["op"] != "share" {
            return None;
        }
        let (a, b) = (def(q["a"].as_str()?)?, def(q["b"].as_str()?)?);
        if !plain(a)
            || !plain(b)
            || a["table"] != b["table"]
            || a["time"] != b["time"]
            || a["fmt"] != b["fmt"]
        {
            return None;
        }
        let (fa, fb) = (a["filter"].as_object()?, b["filter"].as_object()?);
        if fa.len() != fb.len() || fa.keys().any(|k| !fb.contains_key(k)) {
            return None;
        }
        let differ: Vec<&String> = fa.keys().filter(|k| fa[*k] != fb[*k]).collect();
        let [d] = differ[..] else {
            return None;
        };
        let table = a["table"].as_str()?;
        if !total_row(table, d, fb[d].as_str()?) {
            return None;
        }
        let mut codes: Vec<String> = match &fa[d] {
            Value::String(c) => vec![c.clone()],
            Value::Array(cs) => cs
                .iter()
                .map(|c| c.as_str().map(str::to_string))
                .collect::<Option<_>>()?,
            _ => return None,
        };
        if codes.is_empty() || codes.iter().any(|c| total_row(table, d, c)) {
            return None;
        }
        codes.sort_unstable();
        codes.dedup();
        Some((q["b"].as_str()?.to_string(), d.clone(), codes))
    };
    let own = def(key)?;
    let (whole, dim, _) = part(own)?;
    let set: Vec<(&'a str, Vec<String>)> = spec
        .facts
        .iter()
        .filter(|(_, q)| q.get("fmt") == own.get("fmt"))
        .filter_map(|(k, q)| {
            part(q)
                .filter(|(w, d, _)| *w == whole && *d == dim)
                .map(|(_, _, cs)| (k.as_str(), cs))
        })
        .collect();
    let mut distinct: Vec<&Vec<String>> = set.iter().map(|(_, cs)| cs).collect();
    distinct.sort_unstable();
    distinct.dedup();
    let overlap = distinct.iter().enumerate().any(|(i, a)| {
        distinct[i + 1..]
            .iter()
            .any(|b| a.iter().any(|c| b.contains(c)))
    });
    if overlap || distinct.len() < 2 {
        return None;
    }
    Some(
        set.into_iter()
            .map(|(k, cs)| (k, format!("{PARTS_CODE}{dim}:{}", cs.join(","))))
            .collect(),
    )
}

/// A member of a comparison set: the fact that holds it (none for a code the check computed itself), the code it stands
/// for where it is compared by code (a share's, or a computed code's; a value family's members by key), and its value.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Member<'a> {
    pub key: Option<&'a str>,
    pub code: Option<String>,
    pub v: f64,
}

impl Member<'_> {
    /// One member twice: the same fact, or the same code (a copy of a share under another key).
    fn same(&self, o: &Member) -> bool {
        (self.key.is_some() && self.key == o.key) || (self.code.is_some() && self.code == o.code)
    }

    fn label(&self) -> String {
        self.key.map_or_else(
            || format!("code:{}", self.code.as_deref().unwrap_or_default()),
            str::to_string,
        )
    }
}

/// The comparison of a fact (design-scope v2), from the request alone: its set (family, or share_family where no value
/// family holds it) with each member's computed value, then every other code of the full set (the codes its dimension
/// takes in the request rows of the set's tables and time) whose value the set's own definition computes from those rows
/// (computed_at), and whether the full set holds a code it could not compute (scoped: a comparison stated over it must say
/// its scope). None when the fact has no set of two codes or more, a member has no computed value, or a code of the full
/// set holds rows the set's definition cannot read alike (computed_at Unsupported): no comparison is judged then.
pub(crate) fn comparison<'a>(
    key: &str,
    spec: &'a Spec,
    rows: &[Row],
    facts: &[Fact],
) -> Option<(Vec<Member<'a>>, bool)> {
    let def = move |k: &str| spec.facts.iter().find(|(key, _)| key == k).map(|(_, q)| q);
    let value = move |k: &str| facts.iter().find(|f| f.key == k).map(|f| f.v);
    let fam = family(key, spec);
    // the parts of one whole (share_parts), with the rest of the whole as a member the check computed (one less the
    // distinct parts' shares, when above the noise): the set is whole as drawn, never scoped; the parts' shares past one,
    // none (they say more than the whole)
    if fam.is_empty() && share_split(key, spec).is_none() {
        if let Some(parts) = share_parts(key, spec) {
            let members = parts
                .iter()
                .map(|(k, code)| {
                    Some(Member {
                        key: Some(*k),
                        code: Some(code.clone()),
                        v: value(k)?,
                    })
                })
                .collect::<Option<Vec<_>>>()?;
            let mut once: BTreeMap<&str, f64> = BTreeMap::new();
            for m in &members {
                once.entry(m.code.as_deref().unwrap_or_default())
                    .or_insert(m.v);
            }
            let rest = 1.0 - once.values().sum::<f64>();
            if rest < -PARTS_NOISE {
                return None;
            }
            let mut members = members;
            if rest > PARTS_NOISE {
                members.push(Member {
                    key: None,
                    code: Some(PARTS_REST.to_string()),
                    v: rest,
                });
            }
            return Some((members, false));
        }
    }
    let (dim, mut members, template): (String, Vec<Member<'a>>, Vec<&'a Value>) = if !fam.is_empty()
    {
        let q = def(key)?;
        let dim = q["filter"].as_object()?.keys().next()?.clone();
        let members = fam
            .iter()
            .map(|k| {
                Some(Member {
                    key: Some(*k),
                    code: None,
                    v: value(k)?,
                })
            })
            .collect::<Option<Vec<_>>>()?;
        let template = fam
            .iter()
            .filter_map(|k| def(k))
            .find(|q| q["filter"][&dim].is_string())
            .into_iter()
            .collect();
        (dim, members, template)
    } else {
        let (dim, set) = share_split(key, spec)?;
        let members = set
            .iter()
            .map(|(k, c)| {
                Some(Member {
                    key: Some(*k),
                    code: Some(c.clone()),
                    v: value(k)?,
                })
            })
            .collect::<Option<Vec<_>>>()?;
        let first = def(set[0].0)?;
        (
            dim,
            members,
            vec![def(first["a"].as_str()?)?, def(first["b"].as_str()?)?],
        )
    };
    // the codes the set holds: each member's code on its dimension, a merged node's list whole
    let mut held: std::collections::BTreeSet<String> = std::collections::BTreeSet::new();
    for m in &members {
        match m
            .key
            .and_then(def)
            .and_then(|q| {
                if fam.is_empty() {
                    def(q["a"].as_str()?)
                } else {
                    Some(q)
                }
            })
            .map(|q| &q["filter"][&dim])
        {
            Some(Value::String(c)) => {
                held.insert(c.clone());
            }
            Some(Value::Array(cs)) => {
                held.extend(cs.iter().filter_map(Value::as_str).map(str::to_string))
            }
            _ => {}
        }
    }
    let at: Vec<(&Value, &Value)> = template.iter().map(|q| (&q["table"], &q["time"])).collect();
    let full: std::collections::BTreeSet<&String> = rows
        .iter()
        .filter(|r| {
            at.iter().any(|(t, y)| {
                t.as_str() == Some(r.table.as_str()) && y.as_str() == Some(r.time.as_str())
            })
        })
        .filter_map(|r| r.dims.get(&dim))
        .collect();
    // a total row's code (total_row, at a table of the set) is no code of the full set: the whole is not one of its parts
    let total = |c: &str| {
        at.iter()
            .any(|(t, _)| total_row(t.as_str().unwrap_or_default(), &dim, c))
    };
    let mut scoped = false;
    for c in full
        .into_iter()
        .filter(|c| !held.contains(*c) && !total(c.as_str()))
    {
        let got: Vec<At> = template
            .iter()
            .map(|q| computed_at(q, &dim, c, rows))
            .collect();
        match got[..] {
            // a definition the check cannot apply to the code's rows alike: no comparison it could stand behind
            _ if got.is_empty() || got.contains(&At::Unsupported) => return None,
            [At::Value(v)] => members.push(Member {
                key: None,
                code: Some(c.clone()),
                v,
            }),
            [At::Value(a), At::Value(b)] if b != 0.0 => members.push(Member {
                key: None,
                code: Some(c.clone()),
                v: a / b,
            }),
            _ => scoped = true,
        }
    }
    Some((members, scoped))
}

/// What computed_at finds for a code: its value; no rows of the template's kind (a numerator or denominator row missing,
/// a code of the filter with none, a 0 denominator: the set is scoped); or rows it cannot read alike (a definition with a
/// key it does not apply, or rows that do not match the template member's exactly: the comparison refuses).
#[derive(Clone, Copy, Debug, PartialEq)]
enum At {
    Value(f64),
    Missing,
    Unsupported,
}

/// The value a value fact's definition `q` (a template member of the set) takes with its code on `dim` replaced by `code`,
/// summed from the request rows as next_facts sums a value. The rows must match the template member's own exactly: on
/// every other dimension the same codes, and as many rows for each code of the filter; a row of another code there
/// (a second unit) is Unsupported, never summed, and no row of the template's codes at all is Missing, as is a code of the
/// filter with no row. A definition with keys beyond op, table, time, fmt and filter is Unsupported.
fn computed_at(q: &Value, dim: &str, code: &str, rows: &[Row]) -> At {
    use std::collections::{BTreeMap as Map, BTreeSet as Set};
    let plain = q.as_object().is_some_and(|o| {
        o.keys()
            .all(|k| matches!(k.as_str(), "op" | "table" | "time" | "fmt" | "filter"))
    });
    let Some(filter) = q["filter"]
        .as_object()
        .filter(|_| plain && q["op"] == "value")
    else {
        return At::Unsupported;
    };
    let codes = |v: &Value| match v {
        Value::String(c) => Some(vec![c.clone()]),
        Value::Array(cs) => cs.iter().map(|c| c.as_str().map(str::to_string)).collect(),
        _ => None,
    };
    let want = |swap: bool| -> Option<Vec<(&String, Vec<String>)>> {
        filter
            .iter()
            .map(|(d, v)| {
                Some((
                    d,
                    if swap && d == dim {
                        vec![code.to_string()]
                    } else {
                        codes(v)?
                    },
                ))
            })
            .collect()
    };
    let (Some(mine_want), Some(there_want)) = (want(false), want(true)) else {
        return At::Unsupported;
    };
    let pick = |want: &[(&String, Vec<String>)]| -> Vec<&Row> {
        let at = rows.iter().filter(|r| {
            Some(r.table.as_str()) == q["table"].as_str()
                && Some(r.time.as_str()) == q["time"].as_str()
        });
        at.filter(|r| {
            want.iter()
                .all(|(d, cs)| r.dims.get(*d).is_some_and(|c| cs.contains(c)))
        })
        .collect()
    };
    let (mine, there) = (pick(&mine_want), pick(&there_want));
    // the template's other dimensions and their codes, and its rows per combination of filter codes (dim left out)
    let others = |rs: &[&Row]| -> Map<String, Set<String>> {
        let mut out: Map<String, Set<String>> = Map::new();
        for r in rs {
            for (d, c) in r.dims.iter().filter(|(d, _)| !filter.contains_key(*d)) {
                out.entry(d.clone()).or_default().insert(c.clone());
            }
        }
        out
    };
    let per = |rs: &[&Row]| -> Set<usize> {
        let mut n: Map<Vec<Option<&String>>, usize> = Map::new();
        for r in rs {
            *n.entry(
                filter
                    .keys()
                    .filter(|d| *d != dim)
                    .map(|d| r.dims.get(d))
                    .collect(),
            )
            .or_default() += 1;
        }
        n.into_values().collect()
    };
    let profile = others(&mine[..]);
    let one = per(&mine[..]);
    if mine.is_empty() || one.len() != 1 {
        return At::Unsupported;
    }
    let inside: Vec<&Row> = there
        .iter()
        .copied()
        .filter(|r| {
            profile
                .iter()
                .all(|(d, cs)| r.dims.get(d).is_some_and(|c| cs.contains(c)))
        })
        .collect();
    if inside.is_empty() {
        return At::Missing;
    }
    if inside.len() != there.len() {
        return At::Unsupported;
    }
    if !there_want.iter().all(|(d, cs)| {
        cs.iter()
            .all(|c| inside.iter().any(|r| r.dims.get(*d) == Some(c)))
    }) {
        return At::Missing;
    }
    if others(&inside[..]) != profile || per(&inside[..]) != one {
        return At::Unsupported;
    }
    let v: f64 = inside.iter().map(|r| r.value).sum();
    if v.is_finite() {
        At::Value(v)
    } else {
        At::Unsupported
    }
}

/// For the leaf: each fact of a comparison set, the codes the check finds first and second over it and whether a
/// comparison stated over it must say its scope ({key: {"first", "second", "scoped"}}); a member with no code by its
/// member_code is named by its key.
pub fn comparisons(spec: &Spec, rows: &[Row], facts: &[Fact]) -> Value {
    let mut out = serde_json::Map::new();
    for (key, _) in &spec.facts {
        if out.contains_key(key) {
            continue;
        }
        let Some((mut members, scoped)) = comparison(key, spec, rows, facts) else {
            continue;
        };
        members.sort_by(|a, b| b.v.total_cmp(&a.v));
        // a part of a whole (share_parts) is named by a fact key, as the leaf names parts by their group, not by codes: the
        // key it is asked for when that key is a copy of it, else the copy whose key begins most like the asked key's (the
        // leaf's own share.<part>.<place> over a finding's comp_top), the first of those
        let name = |m: &Member, asked: &str| {
            if let Some(code) = m.code.as_deref().filter(|c| c.starts_with(PARTS_CODE)) {
                let like = |k: &str| {
                    k.bytes()
                        .zip(asked.bytes())
                        .take_while(|(a, b)| a == b)
                        .count()
                };
                let keys = members
                    .iter()
                    .filter(|o| o.code.as_deref() == Some(code))
                    .filter_map(|o| o.key);
                return keys
                    .clone()
                    .find(|k| *k == asked)
                    .or_else(|| keys.min_by(|a, b| like(b).cmp(&like(a)).then(a.cmp(b))))
                    .unwrap_or_default()
                    .to_string();
            }
            m.code
                .clone()
                .or_else(|| m.key.and_then(|k| member_code(k, spec)))
                .unwrap_or_else(|| m.label())
        };
        let first = &members[0];
        let Some(second) = members.iter().find(|m| !m.same(first)) else {
            continue;
        };
        for k in members.iter().filter_map(|m| m.key) {
            let one = serde_json::json!({"first": name(first, k), "second": name(second, k), "scoped": scoped});
            out.insert(k.to_string(), one);
        }
    }
    Value::Object(out)
}

/// The code a compared fact stands for, which its name row ends in: a share fact's code in its set (share_family), else the
/// first code of its filter (a merged node's list none).
fn member_code(key: &str, spec: &Spec) -> Option<String> {
    if let Some((_, code)) = share_family(key, spec).into_iter().find(|(k, _)| *k == key) {
        return Some(code);
    }
    let def = spec.facts.iter().find(|(k, _)| k == key).map(|(_, q)| q);
    def.and_then(|q| q["filter"].as_object())
        .and_then(|f| f.values().next())
        .and_then(Value::as_str)
        .map(str::to_string)
}

/// The member codes of a quantity note's two operands (quantity_holds): a share family's code where an operand is a share of
/// one (share_family); else, where both operands read a filter, each one's value on the one dimension their two filters differ
/// on, where it is one code (a mean's list of codes names no member). A story page's value facts read {the fixed dimensions,
/// by: code} (findings.py filt), so a filter's first value is a fixed dimension such as freq, never the member: member_code's
/// reading would make both codes that one ("A") and refuse every such note. Two filters that differ on no dimension or on more
/// than one refuse: the note's two operands then have no one member each. An operand with no filter (a fact of facts) has no
/// code.
fn operand_codes(ka: &str, kb: &str, spec: &Spec) -> Result<Vec<String>, String> {
    let share = |k: &str| {
        share_family(k, spec)
            .into_iter()
            .find(|(x, _)| *x == k)
            .map(|(_, c)| c)
    };
    let filter = |k: &str| {
        spec.facts
            .iter()
            .find(|(x, _)| x == k)
            .and_then(|(_, q)| q["filter"].as_object())
    };
    let (sa, sb) = (share(ka), share(kb));
    if sa.is_some() && sb.is_some() {
        return Ok([sa, sb].into_iter().flatten().collect());
    }
    let (Some(fa), Some(fb)) = (filter(ka), filter(kb)) else {
        return Ok([sa, sb].into_iter().flatten().collect());
    };
    let mut dims: Vec<&String> = fa
        .keys()
        .chain(fb.keys())
        .filter(|d| fa.get(*d) != fb.get(*d))
        .collect();
    dims.sort();
    dims.dedup();
    let [dim] = dims.as_slice() else {
        return Err(format!(
            "the filters of {ka} and {kb} differ on {} dimensions ({dims:?}), not on one: no one member each",
            dims.len()
        ));
    };
    let code = |f: &serde_json::Map<String, Value>| {
        f.get(dim.as_str())
            .and_then(Value::as_str)
            .map(str::to_string)
    };
    Ok([sa.or_else(|| code(fa)), sb.or_else(|| code(fb))]
        .into_iter()
        .flatten()
        .collect())
}

/// The fact key a ledger src prints (`fact:<k>.n`, `fact:<k>.r` its display part, or `fact:<k>`), when `k` is a fact the
/// request defines.
fn fact_key<'a>(src: &str, spec: &'a Spec) -> Option<&'a str> {
    let k = src.strip_prefix("fact:")?;
    let known = |k: &str| {
        spec.facts
            .iter()
            .find(|(key, _)| key == k)
            .map(|(key, _)| key.as_str())
    };
    known(k).or_else(|| {
        k.strip_suffix(".n")
            .or_else(|| k.strip_suffix(".r"))
            .and_then(known)
    })
}

/// The part of a fact a compared src prints: `.r` (display) or `.n` (bare; its text too, as the comparison has always read).
fn part_of(src: &str) -> &'static str {
    if src.ends_with(".r") {
        ".r"
    } else {
        ".n"
    }
}

/// relation_holds: every element with data-cmp states one relation of value facts over a set this check derives from the
/// request's fact definitions (spec.facts, family), never from the page:
///   max   data-a is above every other fact of its set, printing differently from each;
///   next  data-a is the max as above, and data-b the max of the rest of the set;
///   gt    data-b is in data-a's set, data-a above it, printing differently.
/// A share fact with no such set takes its share set (share_family): a member's copies under other keys (one code, one
/// value, else refused) are no other member of it. The set compared over is comparison's: the set and every other code of
/// the request rows its definition computes; where the rows hold a code it cannot compute, the words say the scope
/// (scope_said), and where they hold none they do not.
/// The element prints data-a (and data-b) as data-src and the name row of each one's own code (member_code: the code its
/// filter holds or a share's code in its set; a merged node's list is exempt), so a number cannot stand under another node's name; its words (outside data-src) hold
/// the relation's words. A set of fewer than two facts, or a fact of it with no computed value, refuses. A relation word in
/// an h1 outside a data-cmp element refuses, and every text of a g[data-notes] group must carry data-cmp. One line per finding.
pub fn check_relations(
    html: &str,
    ledger: &BTreeMap<String, String>,
    spec: &Spec,
    facts: &[Fact],
    rows: &[Row],
) -> Vec<String> {
    let mut off = Vec::new();
    let els = elements(html);
    let value = |k: &str| facts.iter().find(|f| f.key == k).map(|f| f.v);
    // "prints differently" compares the part data-a prints (`.r` or `.n`), each member read at that part (one with no such
    // entry at `.n`, then its text)
    let text = |k: &str, part: &str| {
        ledger
            .get(&format!("fact:{k}{part}"))
            .or_else(|| ledger.get(&format!("fact:{k}.n")))
            .or_else(|| ledger.get(&format!("fact:{k}")))
    };
    for g in els
        .iter()
        .filter(|e| e.name == "g" && e.attr("data-notes").is_some())
    {
        for t in els.iter().filter(|t| {
            t.name == "text" && g.inner.contains(&t.inner.start) && t.attr("data-cmp").is_none()
        }) {
            off.push(format!(
                "note {:?}: no comparison marked (data-cmp)",
                text_outside(&html[t.inner.clone()], "\0")
            ));
        }
    }
    let words: Vec<String> = RELATIONS
        .iter()
        .flat_map(|(r, _)| relation_words(r))
        .collect();
    for h in els.iter().filter(|e| e.name == "h1") {
        let bare = text_outside(&html[h.inner.clone()], "data-cmp");
        off.extend(
            words
                .iter()
                .filter(|w| bare.contains(w.as_str()))
                .map(|w| format!("h1: the relation word {w:?} with no data-cmp")),
        );
    }
    for e in els.iter().filter(|e| e.attr("data-cmp").is_some()) {
        let body = &html[e.inner.clone()];
        let shown = text_outside(body, "\0");
        let rel = e.attr("data-cmp").unwrap_or_default();
        // a change of one series between two periods, judged by its own rule (change_holds), no set compared over
        if rel == CHANGE {
            off.extend(change_holds(&shown, body, e.attr("data-a"), spec, facts));
            continue;
        }
        // a quotient or a difference of two facts, judged by its own rule (quantity_holds), no set compared over
        if rel == TIMES || rel == DIFF {
            let ab = (e.attr("data-a"), e.attr("data-b"));
            off.extend(quantity_holds(
                &shown,
                body,
                rel,
                ab,
                e.attr("data-at"),
                ledger,
                spec,
                facts,
            ));
            continue;
        }
        let srcs: Vec<&str> = std::iter::once(e.attr("data-a"))
            .chain((rel != "max").then(|| e.attr("data-b")))
            .flatten()
            .collect();
        if !RELATIONS.iter().any(|(r, _)| *r == rel)
            || srcs.len() != if rel == "max" { 1 } else { 2 }
        {
            off.push(format!(
                "{shown:?}: data-cmp {rel:?} is not max, next, gt or change with its entries"
            ));
            continue;
        }
        let seen = printed(body);
        if srcs.iter().any(|s| !seen.iter().any(|p| p == s)) {
            off.push(format!(
                "{shown:?}: its compared entries {srcs:?} are not all printed in it"
            ));
            continue;
        }
        let Some(keys) = srcs
            .iter()
            .map(|s| fact_key(s, spec))
            .collect::<Option<Vec<&str>>>()
        else {
            off.push(format!("{shown:?}: {srcs:?} are not all defined facts"));
            continue;
        };
        // a share fact's set where no value set holds it (share_family), its members compared once per code: a copy of a
        // member under another key (as comp_top is of share.fossil.PL) is no other member, and must hold the same value
        let mut set = family(keys[0], spec);
        let shares = if set.is_empty() {
            share_family(keys[0], spec)
        } else {
            Vec::new()
        };
        if !shares.is_empty() {
            set = shares.iter().map(|(k, _)| *k).collect();
        }
        // the parts of one whole where no value or share set holds it (share_parts); its copies are one part, as above
        let parts = if set.is_empty() {
            share_parts(keys[0], spec).unwrap_or_default()
        } else {
            Vec::new()
        };
        if !parts.is_empty() {
            set = parts.iter().map(|(k, _)| *k).collect();
        }
        if set.len() < 2 {
            off.push(format!("{shown:?}: {} has no comparison set", keys[0]));
            continue;
        }
        if set.iter().any(|k| value(k).is_none()) {
            off.push(format!(
                "{shown:?}: a fact of {set:?} has no computed value"
            ));
            continue;
        }
        // the set compared over: its members, and every code the request rows let the check compute alike (comparison)
        let Some((members, scoped)) = comparison(keys[0], spec, rows, facts) else {
            off.push(if parts.is_empty() {
                format!("{shown:?}: {} has no comparison set its rows compute alike (a code of the rows it cannot read alike)", keys[0])
            } else {
                format!("{shown:?}: the parts of {}'s whole add to more than the whole", keys[0])
            });
            continue;
        };
        if let Some((a, b)) = members
            .iter()
            .flat_map(|a| members.iter().map(move |b| (a, b)))
            .find(|(a, b)| a.code.is_some() && a.code == b.code && a.v != b.v)
        {
            off.push(format!(
                "{shown:?}: {} and {} stand for {} with different values",
                a.label(),
                b.label(),
                a.code.as_deref().unwrap_or_default()
            ));
            continue;
        }
        for k in &keys {
            if let Some(code) = member_code(k, spec).filter(|c| {
                !seen
                    .iter()
                    .any(|p| p.starts_with(LABEL_SRC) && p.ends_with(&format!(":{c}")))
            }) {
                off.push(format!(
                    "{shown:?}: {k} is printed without the name of its code {code}"
                ));
            }
        }
        let part = part_of(srcs[0]);
        // above: strictly, and printing differently from each member the page could print (a computed code prints nothing)
        let above = |a: &Member, others: &[&Member]| {
            others.iter().all(|o| {
                a.v > o.v
                    && o.key
                        .is_none_or(|k| text(a.key.unwrap_or_default(), part) != text(k, part))
            })
        };
        let find = |k: &str| members.iter().find(|m| m.key == Some(k));
        let me = find(keys[0]);
        let other = keys
            .get(1)
            .and_then(|k| find(k))
            .filter(|b| me.is_some_and(|a| !b.same(a)));
        let rest: Vec<&Member> = members
            .iter()
            .filter(|m| me.is_some_and(|a| !m.same(a)))
            .collect();
        let holds = match (rel, me, other) {
            ("max", Some(a), _) => above(a, &rest[..]),
            ("next", Some(a), Some(b)) => {
                let after: Vec<&Member> = rest.iter().copied().filter(|m| !m.same(b)).collect();
                above(a, &rest[..]) && above(b, &after[..])
            }
            ("gt", Some(a), Some(b)) => above(a, &[b][..]),
            _ => false,
        };
        if !holds {
            let set: Vec<(String, f64)> = members.iter().map(|m| (m.label(), m.v)).collect();
            off.push(format!(
                "{shown:?}: {rel} does not hold over {keys:?} and its derived set {set:?}"
            ));
        }
        let said = text_outside(body, "data-src");
        if !relation_words(rel)
            .iter()
            .any(|w| said.contains(w.as_str()))
        {
            off.push(format!("{shown:?}: its words state no {rel} comparison"));
        }
        off.extend(scope_said(&shown, body, scoped));
    }
    off
}

/// The scope rule (design-scope v2), shared by every comparison: over a set narrower than the full set (`scoped`) the
/// element's own words (outside data-src, in its markup as written, in one piece) hold the scope phrase; over the full set
/// they do not. With no phrase in the word table a scoped comparison refuses.
fn scope_said(shown: &str, body: &str, scoped: bool) -> Option<String> {
    let phrase = word_table()[SCOPE_WORD].as_str();
    match phrase {
        Some(p) if scoped && body.contains(p) && text_outside(body, "data-src").contains(p) => None,
        _ if scoped => Some(format!("{shown:?}: its set is narrower than the codes the request holds, and its words do not say {phrase:?}")),
        Some(p) if shown.contains(p) => Some(format!("{shown:?}: its set holds every code the request holds, and its words say {p:?}")),
        _ => None,
    }
}

/// Whether a page's h1 states a relation the page checks read: an element with data-cmp or data-claim in it (a headline a
/// leaf made from a finding, its relation rechecked by check_relations, or a title whose claim check_claims read from the
/// data). A title the text step's label stays as states none.
pub fn h1_states_relation(html: &str) -> bool {
    let els = elements(html);
    els.iter().filter(|e| e.name == "h1").any(|h| {
        els.iter().any(|e| {
            (e.attr("data-cmp").is_some() || e.attr("data-claim").is_some())
                && h.inner.contains(&e.inner.start)
        })
    })
}

/// The place names of the knowledge group's name table (economy-names.json: its economies and territories, ECONOMY_NAMES,
/// read as vocabulary), each of at least two characters.
fn table_place_names() -> &'static [String] {
    static NAMES: std::sync::OnceLock<Vec<String>> = std::sync::OnceLock::new();
    NAMES.get_or_init(|| {
        let table: Value =
            serde_json::from_str(crate::next_knowledge::ECONOMY_NAMES).unwrap_or_default();
        let mut names: Vec<String> = ["economies", "territories"]
            .iter()
            .flat_map(|k| table[*k].as_array().into_iter().flatten())
            .filter_map(|e| e["zh"].as_str())
            .filter(|z| z.chars().count() >= 2)
            .map(str::to_string)
            .collect();
        names.sort();
        names.dedup();
        names
    })
}

/// names_drawn: the headline (h1) and the dek (p.dek) name places only by their name rows, and only places the page draws.
/// Their words outside every marked element (data-src) hold no name of the knowledge group's place table (a bare name is
/// one no check reads: planted errors 11-13, a headline naming the second place as the first and a dek naming a place
/// the page does not draw passed every check); and each name row they mark is marked in one of the page's svg pictures
/// too, but one: on a page whose pictures mark no place row (a place table's, name:<table>:iso2|iso3:<code>: a picture of
/// one place's parts, as a flow page draws one country's energy), the h1 and the dek together may mark one place row, the
/// place every picture is of (check_numbers holds it to the page's ledger). One line per finding; empty when both hold.
pub fn check_names_drawn(html: &str) -> Vec<String> {
    let els = elements(html);
    let drawn: std::collections::BTreeSet<&str> = els
        .iter()
        .filter(|e| e.name == "svg")
        .flat_map(|s| {
            els.iter()
                .filter(move |e| s.inner.start <= e.inner.start && e.inner.start < s.inner.end)
        })
        .filter_map(|e| e.attr("data-src"))
        .filter(|src| src.starts_with(LABEL_SRC))
        .collect();
    let place = |src: &str| matches!(src.split(':').nth(2), Some("iso2" | "iso3"));
    let heads = || {
        els.iter()
            .filter(|e| e.name == "h1" || (e.name == "p" && e.attr("class") == Some("dek")))
    };
    let named_places: std::collections::BTreeSet<&str> = heads()
        .flat_map(|h| {
            els.iter().filter(move |e| {
                h.inner.start <= e.inner.start && e.inner.start < h.inner.end && e.inner != h.inner
            })
        })
        .filter_map(|e| e.attr("data-src"))
        .filter(|s| s.starts_with(LABEL_SRC) && place(s))
        .collect();
    let one_place = !drawn.iter().any(|s| place(s)) && named_places.len() == 1;
    let mut off = Vec::new();
    for el in heads() {
        let which = if el.name == "h1" { "h1" } else { "dek" };
        let within = |e: &El| {
            el.inner.start <= e.inner.start && e.inner.start < el.inner.end && e.inner != el.inner
        };
        let marked: Vec<&El> = els
            .iter()
            .filter(|e| within(e) && e.attr("data-src").is_some())
            .collect();
        // the words outside every marked element and every tag, a marked element's text and a tag each a break
        let mut bare = String::new();
        let mut in_tag = false;
        for (i, ch) in html[el.inner.clone()].char_indices() {
            let at = el.inner.start + i;
            if marked.iter().any(|m| m.inner.contains(&at)) {
                bare.push('|');
            } else if ch == '<' {
                in_tag = true;
            } else if ch == '>' {
                in_tag = false;
                bare.push('|');
            } else if !in_tag {
                bare.push(ch);
            }
        }
        // each name found where it starts, the longest there (印度尼西亚, not the 印度 in it), the words past it read on
        let bare: Vec<char> = unescape(&bare).chars().collect();
        let (mut i, mut found) = (0, Vec::new());
        while i < bare.len() {
            let at: String = bare[i..].iter().collect();
            match table_place_names()
                .iter()
                .filter(|n| at.starts_with(n.as_str()))
                .max_by_key(|n| n.chars().count())
            {
                Some(name) => {
                    if !found.contains(name) {
                        found.push(name.clone());
                    }
                    i += name.chars().count();
                }
                None => i += 1,
            }
        }
        for name in found {
            off.push(format!(
                "{which}: the place name {name:?} is printed bare, not marked by its name row"
            ));
        }
        for src in marked
            .iter()
            .filter_map(|e| e.attr("data-src"))
            .filter(|s| s.starts_with(LABEL_SRC))
        {
            if !drawn.contains(src) && !(one_place && place(src)) {
                off.push(format!(
                    "{which}: {src} is named, and no picture of the page draws it"
                ));
            }
        }
    }
    off
}

/// accent_named, on a page whose h1 states a relation (an element with data-cmp or data-claim in it: a headline a leaf
/// made from a finding, or a title whose claim it read from the data): every mark (rect, path, polygon, circle) filled with the accent that names its entity (data-code) is named in
/// the h1 or the dek (p.dek) by that code's name row. A page whose h1 states none is out of its scope (unscoped, the accent
/// circles of the published column pages would refuse: their h1 names no code by its row).
pub fn check_accent_named(html: &str) -> Vec<String> {
    let els = elements(html);
    if !h1_states_relation(html) {
        return Vec::new();
    }
    let dek = |e: &El| {
        e.name == "p"
            && e.attr("class")
                .is_some_and(|c| c.split_whitespace().any(|w| w == "dek"))
    };
    let named: Vec<String> = els
        .iter()
        .filter(|e| e.name == "h1" || dek(e))
        .flat_map(|e| printed(&html[e.inner.clone()]))
        .collect();
    let mut codes: Vec<&str> = els
        .iter()
        .filter(|e| {
            matches!(e.name.as_str(), "rect" | "path" | "polygon" | "circle")
                && e.attr("fill") == Some("var(--accent)")
        })
        .filter_map(|e| e.attr("data-code"))
        .collect();
    codes.sort_unstable();
    codes.dedup();
    codes
        .into_iter()
        .filter(|c| {
            !named
                .iter()
                .any(|p| p.starts_with(LABEL_SRC) && p.ends_with(&format!(":{c}")))
        })
        .map(|c| format!("the accent marks {c}, which the h1 and the dek do not name"))
        .collect()
}

/// question_lead (user 12-03 22:40: the h1 may be a question or a label, the finding goes in the lead, program-checked and
/// no looser than on other pages): on a page whose first h1 asks (a question mark, full-width or ASCII, or a next_flow::QUESTION_WORDS
/// word, jihu "almost" being none, as next_flow question_word reads a title), the dek (p.dek) states the finding in its first sentence
/// (up to the first full-width full stop outside a tag, else the whole dek): it prints a number from the data (an element whose data-src is a
/// fact, `fact:key` or a `.n`, `.r` part, not its time `.t` or `.t.y`; a name or a period is none) and its words outside the
/// marked elements hold a comparison word (next_knowledge LEAD_COMPARE_ZH) once the compounds that compare nothing
/// (COMPARE_FREE_ZH: zhanbi "share", zuijin "recent") are read as spaces. Where the lead marks its comparison (data-cmp) check_relations rechecks it; a lead
/// that does not mark one (the story pages': their lead's template passed lead_gap at the text step) is held to the number and the word.
/// The page-side counterpart of next_flow lead_gap, which holds the lead's template; ported, not called, since the visual
/// group reaches another group's functions only through its command (rule one), and reads its constants as vocabulary.
/// A label h1 is held the same (the approval names both): a colon label (a full-width colon or a :, as findings.py's
/// story.column.h1_label "{measure}: {scope}" and h1_label_catch "{measure}: {X} is catching up with {Y}", or the run's block label
/// "population: trend over the years") that prints no number from the data (no fact, as the lead's) and states no relation (no data-cmp or
/// data-claim inside it: a headline the leaf made from a finding). A conclusion h1 (a number in it, a marked relation, or no
/// colon: "oil is Germany's largest energy source") is out of scope. The colons are next_flow LABEL_COLONS, read as vocabulary, so the text
/// step's colon_label calls the same titles labels. One line, the first gap, or none.
pub fn check_question_lead(html: &str) -> Vec<String> {
    let els = elements(html);
    let Some(h1) = els.iter().find(|e| e.name == "h1") else {
        return Vec::new();
    };
    let fact = |s: &str| s.starts_with("fact:") && !s.ends_with(".t") && !s.ends_with(".t.y");
    let title = text_outside(&html[h1.inner.clone()], "\0");
    let unasked = title.replace("\u{51e0}\u{4e4e}", ""); // jihu (almost) asks nothing
    let asks = title.contains(['\u{ff1f}', '?'])
        || crate::next_flow::QUESTION_WORDS
            .iter()
            .any(|w| unasked.contains(*w));
    let labels = title.contains(crate::next_flow::LABEL_COLONS)
        && !elements(&html[h1.inner.clone()])
            .iter()
            .filter_map(|e| e.attr("data-src"))
            .any(fact)
        && !els.iter().any(|e| {
            (e.attr("data-cmp").is_some() || e.attr("data-claim").is_some())
                && h1.inner.contains(&e.inner.start)
        });
    let kind = if asks {
        "a question"
    } else if labels {
        "a label"
    } else {
        return Vec::new();
    };
    let Some(dek) = els.iter().find(|e| {
        e.name == "p"
            && e.attr("class")
                .is_some_and(|c| c.split_whitespace().any(|w| w == "dek"))
    }) else {
        return vec![format!(
            "h1: {kind}, and the page has no lead (p.dek) to state the finding"
        )];
    };
    let lead = &html[dek.inner.clone()];
    let (mut at, mut end) = (0, lead.len());
    while at < lead.len() {
        if lead[at..].starts_with('<') {
            at += tag_end(&lead[at..]).map_or(lead.len() - at, |e| e + 1);
            continue;
        }
        let next = lead[at..].find('<').map_or(lead.len(), |i| at + i);
        if let Some(i) = lead[at..next].find('\u{3002}') {
            end = at + i + '\u{3002}'.len_utf8();
            break;
        }
        at = next;
    }
    let first = &lead[..end];
    let marked = elements(first);
    let words = |list: &'static str| {
        list.split(|c: char| !c.is_alphanumeric() && c != '_')
            .filter(|w| !w.is_empty())
            .collect::<Vec<_>>()
    };
    let said = words(crate::next_knowledge::COMPARE_FREE_ZH)
        .into_iter()
        .fold(text_outside(first, "data-src"), |t, free| {
            t.replace(free, " ")
        });
    let gap = if !marked.iter().filter_map(|e| e.attr("data-src")).any(fact) {
        " prints no number from the data (no fact in the first sentence)"
    } else if !words(crate::next_knowledge::LEAD_COMPARE_ZH)
        .iter()
        .any(|w| said.contains(*w))
    {
        " holds no comparison word"
    } else {
        return Vec::new();
    };
    vec![format!("h1: {kind}, and its lead{gap}")]
}

/// The words a title's claim is read by (check_claims): a check vocabulary, never printed by the core. The leaf gets the
/// same lists on its page line (claim_words), so it keeps the finding's headline before this check could refuse.
///   max   a claim's words hold one of these;
///   off   and none of these: another relation, a rank below first, a negation, a trend, a multiple or share, a hedge;
///   verb  the leaf's alone (it keeps a title only when it also reads as a conclusion); the check never reads it.
pub const CLAIM_WORDS: [(&str, &[&str]); 3] = [
    (
        "max",
        &[
            "最大",
            "最多",
            "最高",
            "最粗",
            "最宽",
            "最主要",
            "居首",
            "首位",
            "第一大",
            "领先",
            "领跑",
        ],
    ),
    (
        "off",
        &[
            "最小", "最少", "最低", "最细", "最窄", "最弱", "垫底", "末位", "第二", "次之", "其次",
            "仅次", "不", "非", "没", "未", "无", "比", "倍", "半", "少于", "低于", "多于", "高于",
            "超过", "不及", "落后", "减", "增", "降", "升", "曾", "将", "约", "近", "逾", "左右",
            "？", "?",
        ],
    ),
    (
        "verb",
        &["居首", "集中", "占", "达", "成为", "领先", "是", "领跑"],
    ),
];

/// One list of CLAIM_WORDS.
fn claim_list(kind: &str) -> &'static [&'static str] {
    CLAIM_WORDS
        .iter()
        .find(|(k, _)| *k == kind)
        .map_or(&[][..], |(_, w)| *w)
}

/// CLAIM_WORDS as the page line gives them to the leaf: {"max": [...], "off": [...], "verb": [...]}.
pub fn claim_words() -> Value {
    Value::Object(
        CLAIM_WORDS
            .iter()
            .map(|(k, w)| (k.to_string(), Value::from(w.to_vec())))
            .collect(),
    )
}

/// The visual group's Rust files, each with the short name its functions go by in CHECK_REGISTRY and CHECK_HELPERS: every
/// `.rs` file runtime/pi/groups.json gives the visual group (the test below holds the two lists equal), and the one list
/// scripts/reuse_rate.py reads.
#[allow(dead_code)] // read by its test and by scripts/reuse_rate.py
pub const CHECK_FILES: &[(&str, &str)] = &[
    ("ledger", "src/next_ledger.rs"),
    ("facts", "src/next_facts.rs"),
    ("tree", "src/next_tree.rs"),
    ("tree_gen", "src/next_tree_gen.rs"),
    ("leaf", "src/next_leaf.rs"),
    ("visual", "src/next_visual.rs"),
    ("nodes", "src/next_nodes.rs"),
    ("render", "src/next_render.rs"),
    ("shape", "src/shape_registry.rs"),
];

/// The visual group's check kinds, in one place (owner 11-02: a step's reuse counts only kinds registered here, and a
/// check function outside them is an unregistered check, which must be none). Each kind: its name, the vocabulary it is
/// read by where that already lives in the group (`next_tree::CHECK_KINDS` and the like, named, not copied; "" for a kind
/// whose words are its code), and the functions that implement it, `<file>::<fn>` (the short names of CHECK_FILES). Every
/// non-test fn of those files is in a kind or in CHECK_HELPERS (the test below holds it); scripts/reuse_rate.py reads the
/// three tables at each commit. Kept here because this file holds the group's other check vocabularies (RELATIONS,
/// CLAIM_WORDS) and the checks every page meets.
#[allow(dead_code)] // read by its test and by scripts/reuse_rate.py
pub const CHECK_REGISTRY: &[(&str, &str, &[&str])] = &[
    // the page's numbers: every digit a marked ledger entry printed one way, or a table id the request names
    // a page whose comments the browser reads as written (one ended early is refused)
    ("page_html_read", "", &["ledger::comment_len"]),
    (
        "numbers",
        "",
        &[
            "ledger::check_numbers",
            "ledger::unanswered_word",
            "ledger::prints",
            "ledger::digit_runs",
            "ledger::num",
            "ledger::label",
            "ledger::enter",
            "ledger::segs",
            "ledger::finish",
            "facts::table_id",
            "facts::leaf_refs",
        ],
    ),
    // every fact recomputed from the request rows by its declared query (ops value, share, change, ...); a request constant
    // held to the question's own characters, number and unit, its question the run's as layer 1 keeps it
    (
        "fact_recompute",
        "",
        &[
            "facts::compute",
            "facts::fact",
            "facts::one",
            "facts::family",
            "facts::member_fmt",
            "facts::printed_value",
            "facts::minus_family",
            "facts::year_of",
            "facts::of_facts_over_years",
            "facts::period_totals",
            "facts::over_periods",
            "facts::select",
            "facts::word",
            "facts::members",
            "facts::finite",
            "facts::sum",
            "facts::exact_values",
            "facts::new",
            "facts::int",
            "facts::of",
            "facts::add",
            "facts::sub",
            "facts::mul",
            "facts::div",
            "facts::abs",
            "facts::gcd",
            "facts::eq",
            "facts::request_const_value",
            "facts::request_consts_asked",
            "facts::request_span",
            "facts::question_number",
            "facts::question_zh_number",
            "facts::question_number_alone",
            "facts::question_unit_after",
            "facts::question_unit_fits",
        ],
    ),
    // every ledger entry recomputed and reprinted (its text, bare .n, display .r and width .w/.wu parts, ticks, periods, dates,
    // names)
    (
        "ledger_recheck",
        "",
        &[
            "facts::recheck",
            "facts::read_entry",
            "facts::reads_back",
            "facts::leaf_ledger",
            "facts::value_year",
            "facts::who",
            "facts::text",
            "facts::scaled",
            "facts::fixed",
            "facts::fixed_exact",
            "facts::rounded",
            "facts::thousands",
            "facts::tlabel",
            "facts::num",
            "facts::display",
            "facts::width_parts",
            "facts::adds_up",
            "facts::fact_query",
            "facts::group_of",
            "facts::whole",
            "facts::big_suffix",
            "facts::ticks",
            "facts::tick0",
            "facts::periods",
            "facts::months",
            "facts::halves",
            "facts::date_parts",
            "facts::wording_segs",
            "facts::scene_recheck",
            "facts::scene_drawn_off",
            "facts::query_time",
            "facts::scene_columns_off",
            "facts::scene_lit_off",
            "facts::declared_off",
            "facts::lit_tally_off",
            "facts::lit_proportion_off",
            "facts::request_const_text",
            "facts::request_plain",
        ],
    ),
    // units_bound: each fact printed in one unit on a page (its format's, or its display group's width parts'), and each
    // data row its keys read (two keys of one row print one number)
    (
        "units_bound",
        "",
        &["ledger::check_units_bound", "facts::data_row"],
    ),
    // relation_holds: data-cmp max, next, gt over the set the request's definitions give, each named by its code's row
    (
        "relations",
        "next_ledger::RELATIONS",
        &[
            "ledger::check_relations",
            "ledger::relation_words",
            "ledger::family",
            "ledger::fact_key",
            "ledger::part_of",
            "ledger::member_code",
        ],
    ),
    // design-1119-notes-relations 2.2: data-cmp change, one series between two periods, said by its direction's words
    (
        "change",
        "next_ledger::CHANGE_WORDS",
        &[
            "ledger::change_holds",
            "ledger::change_words",
            "ledger::says_in_order",
        ],
    ),
    // data-cmp times, diff: the quotient or the difference of two facts, each judged from the facts as computed
    (
        "quantity",
        "next_ledger::QUANTITY_WORDS",
        &["ledger::quantity_holds", "ledger::operand_codes"],
    ),
    // design-1119-notes-relations 2.1: the parts of one whole (shares over its total row) and the rest no part holds
    ("share_parts", "", &["ledger::share_parts"]),
    // P4b-5: a share fact's set (one varying dimension, the rest of numerator and denominator alike), same-code copies one
    (
        "share_family",
        "",
        &[
            "ledger::share_family",
            "ledger::share_split",
            "ledger::same",
        ],
    ),
    // P4b-5: the set plus every code of the request rows its definition computes alike, or the comparison refused
    (
        "full_set_members",
        "",
        &[
            "ledger::comparison",
            "ledger::computed_at",
            "ledger::comparisons",
            "ledger::total_row",
        ],
    ),
    // P4b-5: over a narrowed set the words say the scope phrase (words.zh.json scope.within), over the full set they do not
    ("scope_phrase", "", &["ledger::scope_said"]),
    // claim_holds C1-C9: a number-free title's max claim over its derived set
    (
        "claims",
        "next_ledger::CLAIM_WORDS",
        &[
            "ledger::check_claims",
            "ledger::claim_list",
            "ledger::claim_words",
            "ledger::row_family",
        ],
    ),
    ("accent_named", "", &["ledger::check_accent_named"]),
    // question_lead (user 12-03 22:40): a question or a colon-label h1's lead states the finding (a fact, a comparison word, data-cmp)
    ("question_lead", "", &["ledger::check_question_lead"]),
    // names_drawn (planted errors 11-13): the h1 and the dek name places only by their name rows, places the page draws
    (
        "names_drawn",
        "",
        &["ledger::check_names_drawn", "ledger::table_place_names"],
    ),
    ("saturated_colours", "", &["ledger::saturated_colours"]),
    // the page tree (next_tree.rs): its schema
    // a page tree that is JSON the checker reads (each value, number, string and escape), no extra data, a number
    // where float() takes one
    // a first_holding field: the first candidate whose conditions (CONDITIONS, recomputed by the core) all hold
    (
        "tree.first_holding",
        "next_tree::CONDITIONS",
        &[
            "tree::first_holding",
            "tree::conditions_hold",
            "tree::condition_holds",
            "tree::unit_additive",
            "tree::line_width",
            "tree::with_code",
            "tree::fact_value",
            "tree_gen::plain_holding",
            "tree_gen::unit_named",
            "tree_gen::prints_no_gap",
            "tree_gen::no_fact",
            "tree_gen::no_word",
            "tree_gen::codes_in",
            "tree_gen::filter_codes",
            "tree_gen::reads_absent",
            "tree_gen::present_candidates",
            "tree_gen::path_held",
        ],
    ),
    (
        "tree.json_input",
        "",
        &[
            "tree::parse",
            "tree::err",
            "tree::num",
            "tree::value",
            "tree::number",
            "tree::string",
            "tree::hex4",
        ],
    ),
    // the node the core asks: in the page tree, bound external, its runner a code file under the runtime, its content
    // rechecked before the child starts and its reply after (C1-C5, B0-B7 and the colour checks)
    ("tree.node_bound", "", &["tree::node_draw"]),
    (
        "tree.schema",
        "",
        &[
            "tree::schema",
            "tree::is_type",
            "tree::full",
            "tree::word_c",
            "tree::nonempty_all",
            "tree::palette_id",
            "tree::ident_lower",
            "tree::pattern_match",
            "tree::schema_ref",
            "tree::schema_errors",
        ],
    ),
    // its facts recomputed by the checker's own ops (the op arms of Compute)
    (
        "tree.fact_ops",
        "next_tree::Compute ops",
        &["tree::fam", "tree::val", "tree::val_new"],
    ),
    // its selects recomputed (ranks, takes, sums) and every reference resolved
    (
        "tree.registry_list",
        "",
        &[
            "tree::registry_list",
            "tree::parts_rows",
            "tree::leaves_under_total",
        ],
    ),
    (
        "tree.printed_difference",
        "",
        &[
            "tree::differences_disagree",
            "tree::printed_keys",
            "tree::fact_fmt",
            "tree::printed_int",
            "tree::printed_differences",
        ],
    ),
    (
        "tree.roles",
        "",
        &[
            "tree::recipe_roles",
            "tree::reference_legend_gaps",
            "tree::leaf_recipe_gaps",
            "tree::reference_legend",
            "tree::element_at",
            "tree::pieces",
            "tree::is_the_word",
            "tree::draws_vars",
            "tree::template_vars",
            "tree::knob_at",
            "tree::drawn_vars",
            "tree::segs_match",
            "tree::src_is",
            "tree::drawn_entry_gaps",
            "tree::legend_line_gaps",
            "tree::split_gaps",
        ],
    ),
    (
        "tree.selects",
        "",
        &[
            "tree::ref_parts",
            "tree::is_ref",
            "tree::ref_id",
            "tree::index",
            "tree::resolve_ref",
            "tree::resolved",
            "tree::result_codes",
            "tree::dims",
            "tree::select_rows",
            "tree::plain_tie",
            "tree::last_in_only",
            "tree::text_num",
            "tree::pair_rows",
            "tree::change_from",
            "tree::part_share_key",
            "tree::part_share_of",
            "tree::cannot_rank",
            "tree::cannot_take",
            "tree::take_value",
            "tree::sel_get",
            "tree::root_rank",
            "tree::int_or_knob",
            "tree::sum_rows",
            "tree::py_fixed",
            "tree::py_grouped",
            "tree::recheck",
            "tree::recheck_one",
            "tree::strip_part",
        ],
    ),
    (
        "tree.check_kinds",
        "next_tree::CHECK_KINDS",
        &[
            "tree::evaluate",
            "tree::check_codes",
            "tree::named_in",
            "tree::names_of",
            "tree::is_knob",
            "tree::knob_problem",
            "tree::has_digit",
            "tree::pathlike",
            "tree::nodes_of",
        ],
    ),
    // P1 lints: words (no worded number), shared fields, registered nodes
    (
        "tree.lint",
        "",
        &[
            "tree::lint",
            "tree::places",
            "tree::last_name",
            "tree::sha256_hex",
            "tree::digit_runs",
            "tree::words_lint",
            "tree::worded_number",
            "tree::free_words",
            "tree::digit_terms",
            "tree::digit_term_spellings",
            "tree::number_free",
            "tree::numeral_value",
            "tree::place_count",
            "tree::places_drawn",
            "tree::literal_chars",
            "tree::shared_lint",
            "tree::codes_of",
            "tree::scope",
            "tree::registry_lint",
            "tree::scoped",
        ],
    ),
    // P1 and P2 over the page (parts A and B, R10 composition, R12)
    (
        "tree.page_parts",
        "",
        &[
            "tree::part_a",
            "tree::part_b",
            "tree::spec_diff",
            "tree::fact_rows",
            "tree::r10",
            "tree::r12",
            "tree::select_rows_read",
            "tree::composition",
        ],
    ),
    // C5: a node's registry entry names only what the core computes
    (
        "tree.registry",
        "next_tree::FIELD_KINDS",
        &[
            "tree::rows_frame_problem",
            "tree::refs_problem",
            "tree::circle_bound_problems",
            "tree::circles_registry_problems",
            "tree::load_registry",
            "tree::registry_problems",
            "tree::runner_allowed",
        ],
    ),
    (
        "tree.items",
        "next_tree::FOR_EACH",
        &[
            "tree::resolve_sel",
            "tree::at_path",
            "tree::fill_template",
            "tree::expand_items",
            "tree::cells_of",
        ],
    ),
    (
        "tree.palette",
        "",
        &[
            "tree::palettes",
            "tree::canon_hex",
            "tree::rgb_lin",
            "tree::lum",
            "tree::contrast",
            "tree::lab",
            "tree::chroma",
            "tree::de76",
            "tree::palette_problems",
        ],
    ),
    (
        "tree.no_literal_colour",
        "",
        &[
            "tree::colour_literal",
            "tree::tree_colour_problems",
            "tree::frames",
        ],
    ),
    (
        "tree.paint_matches_scale",
        "next_tree::SCALE_KINDS",
        &[
            "tree::registry_scale_problems",
            "tree::ink_on",
            "tree::needs_edge",
            "tree::printed_value",
            "tree::cuts_of",
            "tree::bin_of",
            "tree::k",
            "tree::any_missing",
            "tree::steps",
            "tree::paint_of",
            "tree::mark_attrs",
            "tree::legend_svg",
            "tree::paint_record",
            "tree::id",
            "tree::svg_elements",
            "tree::paint_problems",
            "tree::colour_problems",
        ],
    ),
    ("tree.single_accent", "", &["tree::accent_problems"]),
    // value-determined geometry the core recomputes (K1-K3, K11)
    (
        "tree.channels",
        "next_tree::CHANNELS",
        &[
            "tree::tw",
            "tree::py_round",
            "tree::tw_leaf",
            "tree::signed_room",
            "tree::rows_frame",
            "tree::signed_bars",
            "tree::ref_x",
            "tree::merc",
            "tree::fit",
            "tree::project",
            "tree::four",
            "tree::expected",
            "tree::item_of",
        ],
    ),
    // the request the core issues to a node, every number and word in it the core's
    (
        "tree.node_request",
        "",
        &[
            "tree::issue",
            "tree::query",
            "tree::fact",
            "tree::name",
            "tree::run",
            "tree::runs",
        ],
    ),
    (
        "tree.content",
        "",
        &[
            "tree::content_problems",
            "tree::asked_problems",
            "tree::fact_tables",
        ],
    ),
    // B0: a reply within the allow-list
    (
        "tree.reply_allow_list",
        "next_tree::SHAPES",
        &[
            "tree::reply_problems",
            "tree::node_problems",
            "tree::shape_fields",
        ],
    ),
    // B1-B7: a reply's geometry
    (
        "tree.geometry",
        "",
        &[
            "tree::coord",
            "tree::mbox",
            "tree::region",
            "tree::tbox",
            "tree::pmax",
            "tree::dist",
            "tree::union",
            "tree::inside",
            "tree::fmt2",
            "tree::geometry_problems",
        ],
    ),
    // K3-K9: map circles
    (
        "tree.map_circles",
        "",
        &[
            "tree::view_projection",
            "tree::ends_then_largest",
            "tree::whole_or",
            "tree::circles_request",
            "tree::lens",
            "tree::crosses",
            "tree::along",
            "tree::pdist",
            "tree::circles_problems",
        ],
    ),
    // what an external layer's leaf refuses before it draws (the page stops there): each rule a match arm of
    // next_tree_gen.rs leaf_stops, the one place the names are implemented; node-bindings.json leaf_stops and
    // leaf_stops_by_recipe name only those (the test below holds it)
    (
        "leaf_stops",
        "next_tree_gen::leaf_stops rules",
        &["tree_gen::leaf_stops"],
    ),
    // the generator (next_tree_gen.rs): what it refuses in a parts_of_whole declaration
    ("tree_gen.parts_lint", "", &["tree_gen::parts_lint"]),
    // its selects recomputed over the page input's rows, every given result held to its recomputation
    (
        "tree_gen.selects_recompute",
        "",
        &[
            "tree_gen::recompute",
            "tree_gen::recompute_over",
            "tree_gen::recheck_selects",
            "tree_gen::with_results_of",
            "tree_gen::selects_of",
            "tree_gen::given_of",
            "tree_gen::with_result",
        ],
    ),
    // a fill fact held to the page's rows, its chosen codes select references; one no select holds refuses
    (
        "tree_gen.facts_held",
        "",
        &[
            "tree_gen::held_to_page",
            "tree_gen::as_refs",
            "tree_gen::code_ref",
        ],
    ),
    // the registry's checks put on the page tree, per page and per external node
    ("tree_gen.registry_checks", "", &["tree_gen::checks_of"]),
    // a declaration the generator computes, else refused: the page input paths and knobs it reads, its dec_rule,
    // fmt_change, rows rule, line segments and frame headings, its numbers, the select its items follow, its concentration
    // (the top n's share of the whole as facts the ledger recomputes, only over code sets a select of the page holds)
    (
        "tree_gen.declaration",
        "",
        &[
            "tree_gen::concentration_of",
            "facts::concentration_facts",
            "tree_gen::sub",
            "tree_gen::declares",
            "tree_gen::held_decimals",
            "tree_gen::in_filter",
            "tree_gen::dec_of",
            "tree_gen::change_fmt",
            "tree_gen::printed_raise",
            "tree_gen::declared_j",
            "tree_gen::carries_facts",
            "tree_gen::value_of",
            "tree_gen::with_values",
            "tree_gen::extent_of",
            "tree_gen::label_px",
            "tree_gen::printed_len",
            "tree_gen::knob_default",
            "tree_gen::pairs_declared",
            "tree_gen::from",
            "tree_gen::view_path",
            "tree_gen::number_of",
            "tree_gen::segments",
            "tree_gen::frame_words",
            "tree_gen::fixed_name",
            "tree_gen::declare",
        ],
    ),
    // a parts_of_whole page stops in the registry's words: its needs, and each stop rule (the rule names parts_declared
    // reads; node-bindings.json stops name only those, the test below holds it); its expansion refuses a part with no
    // total row, a fact the declaration lacks, a format it does not compute
    (
        "tree_gen.parts_stops",
        "next_tree_gen::parts_declared rules",
        &[
            "tree_gen::parts_declared",
            "tree_gen::first_row_of_no_number",
            "tree_gen::parts_expand",
        ],
    ),
    // the page's finding (node finding): the first case that holds over the core's selects, no finding on a tie, an unnamed
    // code or a fact the page lacks; declared again over the finished fill at draw, its facts, reads, words and accent held;
    // a threshold question's finding (members past the number it gives) in its place, held the same way
    (
        "tree_gen.finding",
        "",
        &[
            "tree_gen::finding_declared",
            "tree_gen::walk",
            "tree_gen::finding_recheck",
            "tree_gen::threshold_declared",
            "tree_gen::threshold_recheck",
            "ledger::ratio_free_unit",
        ],
    ),
    // a note against the mean of the compared places: the places averaged are the places the page draws
    ("tree_gen.mean_drawn", "", &["tree_gen::mean_recheck"]),
    // the page tree over the fill: selects recompute, every format the fill names, the accent held by a select
    ("tree_gen.tree_held", "", &["tree_gen::tree_j"]),
    // a leaf's ground for its node: no refusal reason, its land rows as {band: [[x0, x1], ...]}
    ("tree_gen.ground", "", &["tree_gen::ground_of"]),
    // the page sets no knob of an external layer (the core lays it out at the registry's)
    ("tree_gen.external_knob", "", &["tree_gen::draw"]),
    // the leaf bridge (next_leaf.rs): a layer's node registered, every knob a page sets against the leaf registry's ranges
    ("leaf.style", "", &["leaf::check_style", "leaf::registered"]),
    // a child that gives no pipes, closes its input, exits with no reply or answers past its deadline
    (
        "leaf.child",
        "",
        &["leaf::start", "leaf::ask_once", "leaf::ask"],
    ),
    // a layer's reply taken onto the panel or refused: sources, positions, overlaps, dropped items, svg markup, its size
    (
        "leaf.reply",
        "",
        &[
            "leaf::take",
            "leaf::faults",
            "leaf::dropped_items",
            "leaf::text_box",
            "leaf::turn",
            "leaf::corners",
            "leaf::bounds",
            "leaf::overlap",
            "leaf::on_line",
            "leaf::drawn_texts",
            "leaf::svg_markup",
            "leaf::strs",
            "leaf::drawn",
        ],
    ),
    // the page holds each layer's bytes as Rust took them, once
    (
        "leaf.page_holds_layers",
        "",
        &[
            "leaf::held",
            "leaf::element",
            "leaf::unseen",
            "leaf::svgs",
            "leaf::drawing",
        ],
    ),
    // an illustration strip is line art in the page's colours only, as wide as asked
    ("leaf.strip", "", &["leaf::strip_faults", "leaf::strip"]),
    // the opening picture and the further pictures its reply gives, each one a hero's shapes only, as wide as asked
    (
        "leaf.hero",
        "",
        &[
            "leaf::hero_faults",
            "leaf::hero",
            "leaf::hero_all",
            "leaf::hero_reply",
            "leaf::hero_drawn",
            "leaf::ask_coded",
        ],
    ),
    // the story findings child answers in time and does not refuse; what it declares is checked as any fact (next_facts)
    ("leaf.story", "", &["leaf::story"]),
    // the bake changes no text and no mark of the page
    ("leaf.bake_keeps_text", "", &["leaf::bake", "leaf::read"]),
    // the whole page as written: no placeholder left, no month read from two periods, the ready script Rust's alone
    (
        "leaf.page",
        "",
        &[
            "leaf::check_leaf_page",
            "leaf::placeholders",
            "leaf::split_months",
            "leaf::bake_leaf_page",
        ],
    ),
    // each country the question names on its own is printed from its rows or named as having no data, never said to lack
    // data it has, never dropped silently (spec.asked_places, the knowledge group's words)
    (
        "leaf.places_answered",
        "",
        &["leaf::places_answered", "leaf::entry_places"],
    ),
    // a page for a country group says the member basis its request keeps (knowledge group words), year and count from its
    // entries, the count at that year and over the members only; a member left out for asking the first or the last n held
    // to a value no better than any drawn (cut_said)
    (
        "leaf.member_basis",
        "",
        &["leaf::basis_said", "leaf::cut_said"],
    ),
    // the group command (next_visual.rs): each external layer prints the geometry the core placed
    (
        "visual.drawn_check",
        "",
        &[
            "visual::drawn_checked",
            "visual::attr",
            "visual::tags_in",
            "visual::circles_drawn",
        ],
    ),
    // the browser check of the page, a pass only for these bytes
    (
        "visual.browser_check",
        "",
        &["visual::browser_check", "visual::passed"],
    ),
    (
        "visual.one_mark_per_period",
        "",
        &["visual::one_mark_per_period"],
    ),
    // a leaf line declared with conditions (lines_when) prints only where they hold over the computed facts (CONDITIONS,
    // recomputed by the core, shares read as the page prints pct); a line held back is a dropped ledger entry
    (
        "visual.lines_held",
        "next_tree::CONDITIONS",
        &["visual::lines_held"],
    ),
    // the strip's piece set in the page palette's colours
    ("visual.strip_palette", "", &["visual::illus_strip"]),
    (
        "visual.hero_pieces",
        "",
        &["visual::illus_hero", "visual::pick_set"],
    ),
    // the map label points the binary embeds: each on the globe, else the table is refused
    ("visual.label_points", "", &["visual::label_points"]),
    // a fill of a registered recipe: no stray knob, every named row a name row with a text, every map point a table's
    ("visual.fill", "", &["visual::fill"]),
    // the command: the page check's findings stop the page; a knob request names a leaf's number knob
    ("visual.command", "", &["visual::call"]),
    // the node registry (next_nodes.rs): a knob set within its range, else refused with the range and one example
    (
        "nodes.knob_range",
        "",
        &[
            "nodes::check",
            "nodes::range_text",
            "nodes::set",
            "nodes::find",
        ],
    ),
    // a node's registration: defaults in range, ranges sound, no name twice, every layer's node drawn by code
    (
        "nodes.registration",
        "",
        &["nodes::check_info", "nodes::layered"],
    ),
    // the Rust column page (next_render.rs): every number its spec prints, for the number checks to read
    ("render.spec_numbers", "", &["render::nums", "render::of"]),
    ("render.accent_colour", "", &["render::is_hex_colour"]),
    // a bars frame with rows whose values it can draw, a page whose every card draws
    (
        "render.page_refusals",
        "",
        &["render::new", "render::render"],
    ),
    // the chart matcher (shape_registry.rs): a template that cannot hold every varying dimension does not pass
    ("shape.gate", "", &["shape::gate", "shape::judge"]),
    // a slice cut to its cap by shape alone, a remaining dimension that adds up or has a total row, a first-to-last
    // view only of a slice whose time collapses; else refused (every relation rejected with its reason)
    (
        "shape.slice_fits",
        "",
        &["shape::fit", "shape::rank_by", "shape::rank_first_to_last"],
    ),
    // the entries that run the kinds above and refuse nothing themselves (the test below holds it): the leaf panel and
    // page draws
    (
        "entry",
        "",
        &["leaf::draw", "leaf::draw_page", "leaf::draw_page_given"],
    ),
];

/// The non-test fns of CHECK_FILES that implement no check: JSON and HTML reading and writing (Python-compatible where
/// the prototype's messages need it), ledger entry spellings, the word table, the stored request, drawing, layout,
/// declarations and expansions the checks then hold, child processes, and the chart matcher's ranking.
#[allow(dead_code)] // read by its test and by scripts/reuse_rate.py
pub const CHECK_HELPERS: &[&str] = &[
    // the parts table's total code, which tree_gen reads for a sankey's measure name row (no check)
    "tree::total_code",
    "visual::default_set",
    "visual::measure_family",
    // layer 1's record of the opening picture it placed, kept with the page's knobs (no check)
    "visual::drawn_record",
    "tree_gen::page_scale",
    "tree_gen::code_ok",
    "tree_gen::tree_tables",
    "ledger::name_src",
    "ledger::point_entry",
    "ledger::dropped_entry",
    "ledger::esc",
    "ledger::unescape",
    "ledger::tag_parts",
    "ledger::tag_end",
    "ledger::attr",
    "ledger::elements",
    "ledger::text_outside",
    "ledger::printed",
    "ledger::word_table",
    "ledger::h1_states_relation",
    "facts::stored_request",
    "tree::eq",
    "tree::num_like",
    "tree::finite",
    "tree::get",
    "tree::g",
    "tree::has",
    "tree::at",
    "tree::s",
    "tree::arr",
    "tree::obj",
    "tree::is_obj",
    "tree::is_arr",
    "tree::is_null",
    "tree::truthy",
    "tree::get_mut",
    "tree::set",
    "tree::remove",
    "tree::str",
    "tree::obj_of",
    "tree::strs",
    "tree::repr",
    "tree::dump",
    "tree::to_value",
    "tree::from_value",
    "tree::py_float",
    "tree::py_str_repr",
    "tree::repr_into",
    "tree::st",
    "tree::dump_into",
    "tree::ws",
    "tree::lit",
    "tree::walk",
    "tree::go",
    "tree::new",
    "tree::xml",
    "tree::num_attr",
    "tree::svg",
    "tree::bindings",
    "tree::registry_in_force",
    "tree::node_in",
    "tree::placed_of",
    "tree_gen::frame_knobs",
    "tree_gen::in_input_order",
    "tree_gen::node_of",
    "tree_gen::order_of",
    "tree_gen::parts_selects",
    "tree_gen::place_src",
    "tree_gen::row_num",
    "tree_gen::runs_named",
    "tree_gen::subx",
    "leaf::sampled",
    "leaf::node",
    "leaf::python",
    "leaf::drawn_as", // the scene names of the pieces the page was given, passed on as the child said them: no check
    "leaf::leaves",
    "leaf::word",
    "leaf::words",
    "leaf::name",
    "leaf::knobs",
    "leaf::stop",
    "leaf::reserved",
    "visual::recipe_layers",
    "visual::expand",
    "visual::stack_html",
    "nodes::add",
    "nodes::add_line",
    "nodes::default",
    "nodes::default_val",
    "nodes::fmt",
    "nodes::get",
    "nodes::hit",
    "nodes::list",
    "nodes::names",
    "nodes::num",
    "nodes::on_line",
    "nodes::place",
    "nodes::tw",
    "nodes::walk",
    "nodes::within",
    "nodes::word",
    "render::bar_card",
    "render::draw_bars",
    "render::draw_cards",
    "render::draw_header",
    "render::draw_hero",
    "render::draw_highlight",
    "render::draw_prose",
    "render::draw_value_labels",
    "render::height",
    "render::mid",
    "render::reserve_bars",
    "render::seg",
    "render::seg_text",
    "render::x",
    "shape::axis",
    "shape::base",
    "shape::cap",
    "shape::collapse_time",
    "shape::explain",
    "shape::first_to_last",
    "shape::has",
    "shape::name",
    "shape::page_plan",
    "shape::parts_index",
    "shape::rank",
    "shape::rows",
    "shape::score",
    "shape::template",
    "shape::time_index",
    "visual::keylike_env_name",
    "visual::strip_keylike_env",
];

/// The comparison set of a request row, from the request's rows alone: every series row of the same table and time but a
/// total row's (one whose code on a dim that varies among them is a total_row: the whole is not one of its parts), and the
/// dims whose code differs among them (the varying dims). None when `src` is no series row, or a total row.
fn row_family<'r>(src: &str, rows: &'r [Row]) -> Option<(Vec<&'r Row>, Vec<String>)> {
    let me = rows
        .iter()
        .find(|r| r.src == src && r.src.starts_with(SERIES_SRC))?;
    let vary = |same: &[&Row]| -> Vec<String> {
        let dims: std::collections::BTreeSet<&String> =
            same.iter().flat_map(|r| r.dims.keys()).collect();
        dims.into_iter()
            .filter(|d| {
                same.iter()
                    .map(|r| r.dims.get(*d))
                    .collect::<std::collections::BTreeSet<_>>()
                    .len()
                    > 1
            })
            .cloned()
            .collect()
    };
    let all: Vec<&Row> = rows
        .iter()
        .filter(|r| r.src.starts_with(SERIES_SRC) && r.table == me.table && r.time == me.time)
        .collect();
    let varying = vary(&all);
    let whole = |r: &Row| {
        varying
            .iter()
            .any(|d| r.dims.get(d).is_some_and(|c| total_row(&r.table, d, c)))
    };
    if whole(me) {
        return None;
    }
    let same: Vec<&Row> = all.into_iter().filter(|r| !whole(r)).collect();
    let vary = vary(&same);
    Some((same, vary))
}

/// A total row (the owner 11-04: the comparison set leaves out total rows by their type, and the total prints as ever): on
/// `dim` of `table`, the code Eurostat gives a dimension's whole (next_facts TOTAL_CODE, the code a rest or value query
/// leaves out with the members), or the code the registered parts table types `total` there (next_tree parts_rows, the
/// table leaves_under_total reads: a flow side's whole, FC_E on nrg_bal). No list of its own.
/// Whether `unit` is one of the knowledge group's ratio-free units (next_knowledge::RATIO_FREE_UNITS): years, scores,
/// base-year indices and rates of change, whose values do not divide into a meaningful "N 倍". A file that does not parse
/// holds none, and its test fails (next_tree_gen the_ratio_free_units_hold_years_scores_indices_and_rates_of_change). The
/// headline generator (next_tree_gen finding_declared) reads it here, in the visual group's file the cross-group rule
/// covers, so the knowledge group's constant is read as vocabulary.
pub(crate) fn ratio_free_unit(unit: &str) -> bool {
    static CODES: std::sync::OnceLock<Vec<String>> = std::sync::OnceLock::new();
    CODES
        .get_or_init(|| {
            serde_json::from_str::<serde_json::Value>(crate::next_knowledge::RATIO_FREE_UNITS)
                .ok()
                .and_then(|v| {
                    v["codes"].as_array().map(|a| {
                        a.iter()
                            .filter_map(|c| c.as_str().map(String::from))
                            .collect()
                    })
                })
                .unwrap_or_default()
        })
        .iter()
        .any(|c| c == unit)
}

pub(crate) fn total_row(table: &str, dim: &str, code: &str) -> bool {
    code == crate::next_facts::TOTAL_CODE
        || crate::next_tree::parts_rows().is_ok_and(|rows| {
            rows.iter()
                .any(|r| r[0] == table && r[1] == dim && r[2] == code && r[3] == "total")
        })
}

/// A claim's subject (its fact key or row src), its derived set with each member's computed value, its subject codes and
/// the member codes of its set.
type Claimed = (
    String,
    Vec<(String, Option<f64>)>,
    Vec<String>,
    std::collections::BTreeSet<String>,
);

/// claim_holds: every element with data-claim states the claim a number-free title makes, over a set this check derives
/// from the request (never from the page; a data-of or data-scope it carries is not read):
///   C1 it is the whole of an h1 (no words of the h1 outside it);
///   C2 data-claim is max (the one relation a title states);
///   C3 its subject data-a is a value fact (`fact:<k>`: its set the family of k, its subject the one code its filter holds)
///      or a request row (a series src: its set every series row of its table and time, its subject codes its codes on the
///      dims that vary among them); anything else, a merged fact (a list filter), a set of fewer than two or a member with
///      no computed value refuses;
///   C4 max holds: the subject's value strictly above every other member's (computed values, never page text);
///   C5 no digit in it and no fact entry printed in it: the title carries no number;
///   C6 each subject code printed in it by a name row, and no name row of another member (a fact's members: every code a
///      value fact of its table and time filters on, either side of a flow; a row's: every code of its set on the varying
///      dims);
///   C7 outside its marked names, no name of another member as the ledger's name rows give it, nor that name's first two
///      characters when it is longer;
///   C8 its words outside its marked names hold a max word and no off word (CLAIM_WORDS);
///   C9 a value fact's set is comparison's (C4 over it too), and the scope rule holds (scope_said): a set narrower than
///      the full set says the scope phrase, one over the full set (a request row's always) does not.
/// One line per finding; empty when the page passes (a page with no data-claim passes).
pub fn check_claims(
    html: &str,
    ledger: &BTreeMap<String, String>,
    spec: &Spec,
    facts: &[Fact],
    rows: &[Row],
) -> Vec<String> {
    let mut off = Vec::new();
    let els = elements(html);
    let value = |k: &str| facts.iter().find(|f| f.key == k).map(|f| f.v);
    for e in els.iter().filter(|e| e.attr("data-claim").is_some()) {
        let body = &html[e.inner.clone()];
        let shown = text_outside(body, "\0");
        let h1 = els
            .iter()
            .find(|h| h.name == "h1" && !std::ptr::eq(*h, e) && h.inner.contains(&e.inner.start));
        if h1.is_none_or(|h| text_outside(&html[h.inner.clone()], "\0").trim() != shown.trim()) {
            off.push(format!("{shown:?}: a claim is the whole of an h1 (C1)"));
            continue;
        }
        if e.attr("data-claim") != Some("max") {
            off.push(format!(
                "{shown:?}: data-claim {:?} is not max (C2)",
                e.attr("data-claim").unwrap_or_default()
            ));
            continue;
        }
        let src = e.attr("data-a").unwrap_or_default();
        let def = src
            .strip_prefix("fact:")
            .and_then(|k| spec.facts.iter().find(|(key, _)| key == k));
        let mut scoped = false;
        let (me, set, subject, members): Claimed = if let Some((k, q)) = def {
            let code = q["filter"]
                .as_object()
                .filter(|f| f.len() == 1)
                .and_then(|f| f.values().next());
            let Some(code) = code.and_then(Value::as_str) else {
                off.push(format!(
                    "{shown:?}: {k} is a merged node or filters no one code, no subject (C3)"
                ));
                continue;
            };
            let mut members = std::collections::BTreeSet::new();
            let alike = spec.facts.iter().map(|(_, o)| o).filter(|o| {
                o["op"] == "value" && o["table"] == q["table"] && o["time"] == q["time"]
            });
            for v in alike
                .filter_map(|o| o["filter"].as_object())
                .flat_map(|f| f.values())
            {
                match v {
                    Value::String(c) => {
                        members.insert(c.clone());
                    }
                    Value::Array(cs) => {
                        members.extend(cs.iter().filter_map(Value::as_str).map(str::to_string))
                    }
                    _ => {}
                }
            }
            let mut set: Vec<(String, Option<f64>)> = family(k, spec)
                .into_iter()
                .map(|o| (o.to_string(), value(o)))
                .collect();
            if set.iter().any(|(_, v)| v.is_none()) {
                off.push(format!(
                    "{shown:?}: a fact of the set of {k} has no computed value (C3)"
                ));
                continue;
            }
            // C9: the set compared over is comparison's, the codes the rows let the check compute alike with it
            let Some((all, narrower)) = comparison(k, spec, rows, facts) else {
                off.push(format!("{shown:?}: the rows hold a code of the set of {k} its definition cannot read alike (C9)"));
                continue;
            };
            set.extend(
                all.iter()
                    .filter(|m| m.key.is_none())
                    .map(|m| (m.label(), Some(m.v))),
            );
            scoped = narrower;
            (k.clone(), set, vec![code.to_string()], members)
        } else if let Some((same, vary)) = row_family(src, rows) {
            let Some(subject) = same.iter().find(|r| r.src == src).and_then(|r| {
                vary.iter()
                    .map(|d| r.dims.get(d).cloned())
                    .collect::<Option<Vec<_>>>()
            }) else {
                off.push(format!(
                    "{shown:?}: {src} holds no code on a dimension its set varies on (C3)"
                ));
                continue;
            };
            let members = same
                .iter()
                .flat_map(|r| vary.iter().filter_map(move |d| r.dims.get(d).cloned()))
                .collect();
            (
                src.to_string(),
                same.iter()
                    .map(|r| (r.src.clone(), Some(r.value)))
                    .collect(),
                subject,
                members,
            )
        } else {
            off.push(format!(
                "{shown:?}: data-a {src:?} is neither a value fact nor a request row (C3)"
            ));
            continue;
        };
        if set.len() < 2 {
            off.push(format!("{shown:?}: {me} has no comparison set (C3)"));
            continue;
        }
        let mine = set.iter().find(|(k, _)| *k == me).and_then(|(_, v)| *v);
        if mine.is_none() || !set.iter().filter(|(k, _)| *k != me).all(|(_, v)| mine > *v) {
            off.push(format!(
                "{shown:?}: max does not hold for {me} over its derived set of {} (C4)",
                set.len()
            ));
        }
        let seen = printed(body);
        if shown
            .chars()
            .any(|c| c.is_ascii_digit() || ('\u{ff10}'..='\u{ff19}').contains(&c))
            || seen.iter().any(|p| p.starts_with("fact:"))
        {
            off.push(format!("{shown:?}: a claim title carries no number (C5)"));
        }
        let names: Vec<&String> = seen.iter().filter(|p| p.starts_with(LABEL_SRC)).collect();
        for c in &subject {
            if !names.iter().any(|p| p.ends_with(&format!(":{c}"))) {
                off.push(format!(
                    "{shown:?}: the subject {c} is not named by its name row (C6)"
                ));
            }
        }
        let others: Vec<&String> = members.iter().filter(|c| !subject.contains(*c)).collect();
        for p in &names {
            if let Some(c) = others.iter().find(|o| p.ends_with(&format!(":{o}"))) {
                off.push(format!(
                    "{shown:?}: names {c}, a member that is not the subject (C6)"
                ));
            }
        }
        let bare = text_outside(body, "data-src");
        for c in &others {
            let rows_of = ledger.iter().filter(|(s, t)| {
                s.starts_with(LABEL_SRC) && s.ends_with(&format!(":{c}")) && !t.is_empty()
            });
            for (_, name) in rows_of {
                let two: String = name.chars().take(2).collect();
                let aliases = if name.chars().count() > 2 {
                    vec![name.clone(), two]
                } else {
                    vec![name.clone()]
                };
                for a in aliases.iter().filter(|a| bare.contains(a.as_str())) {
                    off.push(format!(
                        "{shown:?}: {a:?} names {c}, a member that is not the subject (C7)"
                    ));
                }
            }
        }
        if !claim_list("max").iter().any(|w| bare.contains(w)) {
            off.push(format!("{shown:?}: its words state no max (C8)"));
        }
        let held: Vec<&str> = claim_list("off")
            .iter()
            .copied()
            .filter(|w| bare.contains(w))
            .collect();
        if !held.is_empty() {
            off.push(format!("{shown:?}: its words hold {held:?}, another relation or a qualifier the claim does not state (C8)"));
        }
        off.extend(scope_said(&shown, body, scoped).map(|f| format!("{f} (C9)")));
    }
    off
}

/// units_bound: one number, one unit on a page. Each `fact:` entry the page prints (data-src) is in the unit of the form it
/// prints, read from the page's ledger alone: a fact's text (`fact:<k>`), its bare number (`.n`) and its display part (`.r`)
/// in its format's unit (what `fact:<k>` prints after `fact:<k>.n`), its width parts in the words (`.w`, `.wu`, next_facts
/// width_parts) in its words' display group's (what `.wu` prints after `.w`: a large-number unit, or the format's own) and its
/// width parts in the pictures (`.p`, `.pu`) in its pictures' group's (what `.pu` prints after `.p`). A fact printed in two units
/// (129.0 wan GWh in a headline, 1,290,450.0 under a picture's GWh) refuses: a reader takes the two for two numbers. A
/// period, a tick or any other part is no form of the number and is not read, nor is a form whose unit the ledger does not
/// give (check_numbers holds every printed entry to the ledger). One line per fact; empty when each fact keeps one unit. A
/// page with no width part has every fact in its format's unit, so this check reads more only where a display group stands.
/// Two keys that read one data row (`row_of`, next_facts::data_row: a headline's fact and a picture's fact declared apart, or
/// a family's member and a single value at its code) print one number too: a row printed in two units refuses with one line
/// a row, unless one key alone prints every one of those units (its own line says it).
pub fn check_units_bound(
    html: &str,
    ledger: &BTreeMap<String, String>,
    row_of: impl Fn(&str) -> Option<String>,
) -> Vec<String> {
    const AT: &str = "data-src=\"";
    let tail = |whole: String, bare: String| -> Option<String> {
        let (w, b) = (ledger.get(&whole)?, ledger.get(&bare)?);
        w.strip_prefix(b.as_str()).map(|u| u.trim().to_string())
    };
    // fact key -> unit -> the first src printing it in that unit
    let mut units: BTreeMap<String, BTreeMap<String, String>> = BTreeMap::new();
    for src in html
        .match_indices(AT)
        .filter_map(|(i, _)| html[i + AT.len()..].split('"').next())
    {
        let Some(rest) = src.strip_prefix(crate::next_facts::FACT_SRC) else {
            continue;
        };
        let part = [".wu", ".w", ".pu", ".p", ".n", ".r"]
            .into_iter()
            .find(|p| rest.ends_with(p) && ledger.contains_key(&src[..src.len() - p.len()]));
        // the side a width part is of: its tails (number alone, with its group's unit)
        let (key, wide) = match part {
            Some(p) if p.starts_with(".w") => (&rest[..rest.len() - p.len()], Some((".w", ".wu"))),
            Some(p) if p.starts_with(".p") => (&rest[..rest.len() - p.len()], Some((".p", ".pu"))),
            Some(p) => (&rest[..rest.len() - p.len()], None),
            // a fact's text: its key has a bare number beside it
            None if ledger.contains_key(&format!("{src}.n")) => (rest, None),
            None => continue,
        };
        let fact = format!("{}{key}", crate::next_facts::FACT_SRC);
        let unit = match wide {
            Some((bare, with_unit)) => tail(format!("{fact}{with_unit}"), format!("{fact}{bare}")),
            None => tail(fact.clone(), format!("{fact}.n")),
        };
        if let Some(u) = unit {
            units
                .entry(key.to_string())
                .or_default()
                .entry(u)
                .or_insert_with(|| src.to_string());
        }
    }
    // data row -> unit -> the first src printing it in that unit, over every key of the row
    let mut rows: BTreeMap<String, (BTreeMap<String, String>, Vec<&String>)> = BTreeMap::new();
    for (key, by) in &units {
        let Some(row) = row_of(key.as_str()) else {
            continue;
        };
        let (at, keys) = rows.entry(row).or_default();
        keys.push(key);
        for (u, src) in by {
            at.entry(u.clone()).or_insert_with(|| src.clone());
        }
    }
    let mut off: Vec<String> = units
        .iter()
        .filter(|(_, by)| by.len() > 1)
        .map(|(key, by)| {
            let said: Vec<String> = by.iter().map(|(u, src)| format!("{src} in {u:?}")).collect();
            format!(
                "units: the fact {key} prints in {} units on one page ({}); one number takes one unit",
                by.len(),
                said.join(", ")
            )
        })
        .collect();
    for (row, (at, keys)) in rows {
        if at.len() < 2 || keys.iter().any(|k| units[*k].len() == at.len()) {
            continue;
        }
        let said: Vec<String> = at
            .iter()
            .map(|(u, src)| format!("{src} in {u:?}"))
            .collect();
        off.push(format!(
            "units: the data row {row} prints in {} units on one page ({}); one number takes one unit",
            at.len(),
            said.join(", ")
        ));
    }
    off
}

#[cfg(test)]
mod tests {
    use super::*;

    /// B2 (q2 11-04): a flow page's h1 is the sankey leaf's finding (data-cmp next, its relation rechecked), so the run must
    /// not record it as a label fallback; a column page's finding headline (data-cmp max) and a title claim (data-claim)
    /// state one too; the text step's label, and a marked note outside the h1, do not.
    #[test]
    fn an_h1_states_a_relation_only_with_a_marked_comparison_inside_it() {
        let flow = r#"<h1><span data-cmp="next" data-a="fact:from.O4000XBIO.r" data-b="fact:from.G3000.r"><span data-src="name:zh_names:siec:O4000XBIO">石油</span> <b class="n"><span data-src="fact:from.O4000XBIO.r">60,699</span></b>，比第二名高（<span data-src="name:zh_names:siec:G3000">天然气</span>）</span></h1><p class="dek">从来源到去向</p>"#;
        let column = r#"<h1><span data-cmp="max" data-a="fact:hi"><span data-src="name:zh_names:iso2:SE">瑞典</span>最高</span></h1>"#;
        let claim = r#"<h1><span data-claim="max" data-a="fact:val.SE">瑞典居首</span></h1>"#;
        let label = r#"<h1>各国可再生能源占比排名</h1><svg><text data-cmp="next" data-a="fact:a" data-b="fact:b">比第二名高</text></svg>"#;
        assert!(
            h1_states_relation(flow) && h1_states_relation(column) && h1_states_relation(claim)
        );
        assert!(!h1_states_relation(label));
        assert!(!h1_states_relation(
            "<p class=\"dek\"><span data-cmp=\"next\">x</span></p>"
        ));
    }

    const ASKS: &str = "<h1>德国能源从哪来、到哪去？</h1>";

    /// question_lead (user 12-03 22:40): a question h1's lead refuses without a fact, without a comparison word (zhanbi "share" is
    /// none), and a page with no lead at all.
    #[test]
    fn a_question_h1_refuses_a_lead_that_states_no_finding() {
        let off = |dek: &str| check_question_lead(&format!("{ASKS}<p class=\"dek\">{dek}</p>"));
        assert!(
            off("从来源到去向，看最大的流量。").iter().any(|f| f
                == "h1: a question, and its lead prints no number from the data (no fact in the first sentence)"),
            "no fact: {:?}",
            off("从来源到去向，看最大的流量。")
        );
        let bare = r#"<span data-cmp="next" data-a="fact:a" data-b="fact:b"><span data-src="fact:a">60,699</span> 千吨油当量</span>。"#;
        assert!(
            off(bare)
                .iter()
                .any(|f| f.contains("holds no comparison word")),
            "no comparison word: {:?}",
            off(bare)
        );
        let lead_less = check_question_lead(&format!("{ASKS}<svg><text>x</text></svg>"));
        assert!(
            lead_less
                .iter()
                .any(|f| f
                    == "h1: a question, and the page has no lead (p.dek) to state the finding"),
            "no lead: {lead_less:?}"
        );
        let share = r#"<span data-cmp="next" data-a="fact:a" data-b="fact:b"><span data-src="fact:a">3</span> 的占比</span>。"#;
        assert!(
            off(share)
                .iter()
                .any(|f| f.contains("holds no comparison word")),
            "占比 compares nothing: {:?}",
            off(share)
        );
    }

    /// question_lead: a question h1 over a lead whose first sentence prints a fact, compares and marks it passes; a
    /// conclusion h1 is out of scope, whatever its dek.
    #[test]
    fn a_question_h1_passes_over_a_lead_that_states_the_finding() {
        let stated = r#"<p class="dek"><span data-cmp="next" data-a="fact:a" data-b="fact:b"><span data-src="name:zh_names:siec:O4000XBIO">石油</span> <b class="n"><span data-src="fact:a">60,699</span></b> 千吨油当量，比第二名高（<span data-src="fact:b">45,028</span>），是它的 1.3 倍</span>。</p>"#;
        let off = check_question_lead(&format!("{ASKS}{stated}"));
        assert!(off.is_empty(), "stated: {off:?}");
        // This case once passed as out of scope. The approval (12-03 22:40) names the question and the label h1 alike: the
        // finding goes in the lead. A colon label over a dek that prints no fact now refuses.
        let label =
            check_question_lead("<h1>德国能源：来源与去向</h1><p class=\"dek\">从来源到去向。</p>");
        assert_eq!(
            label,
            ["h1: a label, and its lead prints no number from the data (no fact in the first sentence)"],
            "label: {label:?}"
        );
        let conclusion = check_question_lead(
            "<h1>石油是德国最大的能源来源</h1><p class=\"dek\">从来源到去向。</p>",
        );
        assert!(conclusion.is_empty(), "conclusion: {conclusion:?}");
        // a story page's lead marks no comparison (its template passed the text step's lead_gap): the number and the word are what it is held to
        let unmarked = check_question_lead(&format!(
            "{ASKS}<p class=\"dek\"><span data-src=\"fact:a\">60,699</span> 比第二名高。</p>"
        ));
        assert!(unmarked.is_empty(), "unmarked: {unmarked:?}");
    }

    /// question_lead (user 12-03 22:40, the question and the label alike): a colon-label h1 refuses a lead whose first
    /// sentence prints no fact, one that prints a fact and compares nothing, a fact only after the first sentence, and a
    /// page with no lead; it passes a lead whose first sentence prints a fact, compares and marks it. A colon h1 that
    /// prints a number or marks a relation states its conclusion and stays out of scope.
    #[test]
    fn a_label_h1_is_held_to_the_lead_as_a_question_h1_is() {
        const LABEL: &str = "<h1>德国能源：来源与去向</h1>";
        const CATCH: &str = r#"<h1>老年人口：<span data-src="name:zh_names:iso2:CN">中国</span>在追<span data-src="name:zh_names:iso2:US">美国</span></h1>"#;
        let with =
            |h1: &str, dek: &str| check_question_lead(&format!("{h1}<p class=\"dek\">{dek}</p>"));
        let no_fact = with(CATCH, "老年人口占比一路走高。");
        assert_eq!(
            no_fact,
            ["h1: a label, and its lead prints no number from the data (no fact in the first sentence)"],
            "no fact: {no_fact:?}"
        );
        let no_word = with(
            LABEL,
            r#"<span data-src="name:zh_names:siec:O4000XBIO">石油</span> <b class="n"><span data-src="fact:a">60,699</span></b> 千吨油当量。"#,
        );
        assert_eq!(
            no_word,
            ["h1: a label, and its lead holds no comparison word"],
            "no comparison word: {no_word:?}"
        );
        let late = with(
            LABEL,
            r#"从来源到去向。<span data-src="fact:a">60,699</span> 比第二名高。"#,
        );
        assert!(
            late.iter()
                .any(|f| f.contains("prints no number from the data")),
            "the finding after the first sentence: {late:?}"
        );
        let time_only = with(
            LABEL,
            r#"<span data-src="fact:a.t">2023</span> 年比上年高。"#,
        );
        assert!(
            time_only
                .iter()
                .any(|f| f.contains("prints no number from the data")),
            "a year is no fact: {time_only:?}"
        );
        let lead_less = check_question_lead(&format!("{LABEL}<svg><text>x</text></svg>"));
        assert_eq!(
            lead_less,
            ["h1: a label, and the page has no lead (p.dek) to state the finding"],
            "no lead: {lead_less:?}"
        );
        // passes: a fact, a comparison word and the data-cmp mark in the first sentence
        let stated = r#"<span data-cmp="next" data-a="fact:a" data-b="fact:b"><span data-src="name:zh_names:siec:O4000XBIO">石油</span> <b class="n"><span data-src="fact:a">60,699</span></b> 千吨油当量，比第二名高（<span data-src="fact:b">45,028</span>）</span>。其余见下图。"#;
        let ok = with(LABEL, stated);
        assert!(ok.is_empty(), "label stated: {ok:?}");
        let gap = r#"<span data-cmp="gap" data-a="fact:cn" data-b="fact:us">两国差距从 <b class="n"><span data-src="fact:gap0">5.1</span></b> 个百分点缩到 <span data-src="fact:gap1">2.3</span> 个</span>。"#;
        let ok = with(CATCH, gap);
        assert!(ok.is_empty(), "catch label stated: {ok:?}");
        let ascii = with("<h1>German energy: sources and uses</h1>", "从来源到去向。");
        assert_eq!(ascii.len(), 1, "an ASCII colon labels too: {ascii:?}");
        // out of scope: a colon h1 that prints a number, or marks its relation, states its conclusion
        let numbered = with(
            r#"<h1>老年人口：中国 <b class="n"><span data-src="fact:cn">14.9</span></b>%，最高</h1>"#,
            "从来源到去向。",
        );
        assert!(numbered.is_empty(), "numbered: {numbered:?}");
        let marked = with(
            r#"<h1>可再生能源：<span data-claim="max" data-a="fact:val.SE">瑞典居首</span></h1>"#,
            "从来源到去向。",
        );
        assert!(marked.is_empty(), "marked: {marked:?}");
    }

    fn num(src: &str, value: f64, text: &str) -> Num {
        Num {
            src: src.into(),
            value,
            text: text.into(),
        }
    }

    fn label(src: &str, text: &str) -> Label {
        Label {
            src: src.into(),
            text: text.into(),
        }
    }

    fn refs() -> Vec<String> {
        vec!["sdg_07_40".into()]
    }

    /// A map point's entry names its table and that table's hash, and keeps the point as the table gives it.
    #[test]
    fn a_dropped_entry_names_its_layer_and_id_and_says_why() {
        assert_eq!(
            dropped_entry("leader_notes", "AT", "no free place for the note"),
            (
                "dropped:leader_notes:AT".to_string(),
                "no free place for the note".to_string()
            )
        );
    }

    #[test]
    fn a_map_point_entry_names_its_table_and_hash() {
        assert_eq!(
            point_entry("ne", "ab12", "DE", [9.678348, -50.5]),
            ("point:ne@ab12:DE".to_string(), "9.678348,-50.5".to_string())
        );
    }

    /// A small page put together the way a node would: a headline, a big number, prose with a year from its data row,
    /// an SVG label with a value, a source line naming its table, one style and the one script.
    fn page(
        title: &str,
        hero: &Num,
        year: &Num,
    ) -> (String, Result<BTreeMap<String, String>, String>) {
        let mut l = Ledger::default();
        let html = format!(
            "<!doctype html><html><head><style>:root{{--accent:#eb0033;--bg:#ffffff}}.big{{font:700 72px/1 sans}}</style></head><body>\
             <h1>{}</h1><p class=\"big\">{}%</p><p>{}</p>\
             <svg role=\"img\" aria-label=\"Renewable share\"><text x=\"23%\" y=\"12\"><tspan>Sweden</tspan> {}</text></svg>\
             <p>{}</p><script>{READY_JS}</script></body></html>",
            esc(title),
            l.num("span", "big", hero),
            l.segs(
                "span",
                &[
                    Seg::Text("Sweden leads in ".into()),
                    Seg::Num(year.clone()),
                    Seg::Text(" at ".into()),
                    Seg::Num(hero.clone()),
                    Seg::Text("%.".into()),
                ]
            ),
            l.num("tspan", "val", &num("series:s1:SE:value", 65.4, "65.4")),
            l.segs(
                "span",
                &[Seg::Text("Source: Eurostat ".into()), Seg::Ref("sdg_07_40".into())]
            ),
        );
        (html, l.finish())
    }

    fn sample() -> (String, BTreeMap<String, String>) {
        let (html, ledger) = page(
            "Who leads, who trails",
            &num("c1:value", 65.4, "65.4"),
            &num("series:s1:time", 2025.0, "2025"),
        );
        (html, ledger.expect("every number prints"))
    }

    #[test]
    fn every_number_on_the_page_is_in_the_ledger() {
        let (html, ledger) = sample();
        assert_eq!(ledger.get("c1:value").map(String::as_str), Some("65.4"));
        assert_eq!(
            ledger.get("series:s1:time").map(String::as_str),
            Some("2025")
        );
        assert_eq!(
            ledger.get("series:s1:SE:value").map(String::as_str),
            Some("65.4")
        );
        assert_eq!(ledger.len(), 3);
        assert_eq!(check_numbers(&html, &ledger, &refs()), Vec::<String>::new());
        assert!(html.contains("<span class=\"n\" data-src=\"series:s1:time\">2025</span>"));
    }

    #[test]
    fn a_digit_off_the_ledger_fails_the_page() {
        let (_, ledger) = sample();
        let typed = page(
            "12 of 27 passed half",
            &num("c1:value", 65.4, "65.4"),
            &num("series:s1:time", 2025.0, "2025"),
        )
        .0;
        let found = check_numbers(&typed, &ledger, &refs());
        assert!(
            found.iter().any(|f| f.contains("the digits 12")),
            "{found:?}"
        );
        let hidden = page(
            "No. &#49;",
            &num("c1:value", 65.4, "65.4"),
            &num("series:s1:time", 2025.0, "2025"),
        )
        .0;
        // esc() turns the & into &amp;, so the page shows "&#49;" as text (digits 49); written raw, it is read as a 1
        assert!(check_numbers(&hidden, &ledger, &refs())
            .iter()
            .any(|f| f.contains("the digits 49")));
        let raw = hidden.replacen("&amp;#49;", "&#49;", 1);
        assert!(check_numbers(&raw, &ledger, &refs())
            .iter()
            .any(|f| f.contains("the digits 1")));
        let wide = page(
            "１２ countries",
            &num("c1:value", 65.4, "65.4"),
            &num("series:s1:time", 2025.0, "2025"),
        )
        .0;
        assert!(check_numbers(&wide, &ledger, &refs())
            .iter()
            .any(|f| f.contains("the digits 12")));
        // only the program's unanswered line may say a part cannot be answered: a model's words saying it are refused
        let typed_line = format!("{}<p>失业率这一半答不了</p>", sample().0);
        assert!(check_numbers(&typed_line, &ledger, &refs())
            .iter()
            .any(|f| f.contains("only the program's unanswered line may")));
        let program_line = format!(
            "{}<p class=\"unanswered\" data-asked=\"population\">本题还问到人口，目录里没有能对上的表，这一半答不了。</p>",
            sample().0
        );
        assert_eq!(
            check_numbers(&program_line, &ledger, &refs()),
            check_numbers(&sample().0, &ledger, &refs())
        );
        // a year printed as plain words is not exempt: it must come from its data row through the ledger
        let year = sample().0.replacen(
            "<span class=\"n\" data-src=\"series:s1:time\">2025</span>",
            "2025",
            1,
        );
        assert!(check_numbers(&year, &ledger, &refs())
            .iter()
            .any(|f| f.contains("the digits 2025")));
        // a half year's word is not exempt either: an unmarked 下半年 names a half no row was read for (the leaf marks the
        // half's word: <span data-src="...Sn.h">上</span>半年)
        let half = sample().0.replacen(
            "<span class=\"n\" data-src=\"series:s1:time\">2025</span>",
            "<span class=\"n\" data-src=\"series:s1:time\">2025</span> 年下半年",
            1,
        );
        assert!(check_numbers(&half, &ledger, &refs())
            .iter()
            .any(|f| f.contains("the half year in")));
        assert!(check_numbers(&sample().0, &ledger, &[])
            .iter()
            .any(|f| f.contains("sdg_07_40")));
    }

    #[test]
    fn a_number_printed_off_its_value_or_twice_differently_is_refused() {
        let (_, off) = page(
            "t",
            &num("c1:value", 65.4, "65.9"),
            &num("series:s1:time", 2025.0, "2025"),
        );
        assert!(off.unwrap_err().contains("does not print"));
        let mut l = Ledger::default();
        l.num("span", "n", &num("c1:value", 65.4, "65.4"));
        l.num("span", "n", &num("c1:value", 65.4, "65.40"));
        assert!(l.finish().unwrap_err().contains("printed as both"));
        // one value read from two sources (a claim and its series row) printed two ways
        let mut l = Ledger::default();
        l.num("span", "n", &num("c1:value", 22.45, "22.4"));
        l.num("span", "n", &num("series:s1:DE:value", 22.45, "22.5"));
        let err = l.finish().unwrap_err();
        assert!(
            err.contains("series:s1:DE:value: the value 22.45 is printed \"22.5\" here and \"22.4\" at c1:value"),
            "{err}"
        );
        let mut l = Ledger::default();
        l.num("span", "n", &num("c1:value", 22.45, "22.4"));
        l.num("span", "n", &num("series:s1:DE:value", 22.45, "22.4"));
        assert!(l.finish().is_ok());
        let (_, year) = page(
            "t",
            &num("c1:value", 65.4, "65.4"),
            &num("series:s1:time", 2025.0, "2024"),
        );
        assert!(year.unwrap_err().contains("series:s1:time"));
    }

    #[test]
    fn the_check_reads_the_written_page() {
        let (html, ledger) = sample();
        let changed = html.replacen(">65.4</span>", ">65.9</span>", 1);
        assert!(check_numbers(&changed, &ledger, &refs())
            .iter()
            .any(|f| f.contains("its ledger entry is")));
        let added = html.replacen("</h1>", "<span>3.5</span></h1>", 1);
        assert!(!check_numbers(&added, &ledger, &refs()).is_empty());
        let unknown = html.replacen("data-src=\"c1:value\"", "data-src=\"c9:value\"", 1);
        assert!(check_numbers(&unknown, &ledger, &refs())
            .iter()
            .any(|f| f.contains("not in the ledger")));
        let cdata = html.replacen(
            "</body>",
            "<svg><text><![CDATA[44%]]></text></svg></body>",
            1,
        );
        assert!(check_numbers(&cdata, &ledger, &refs())
            .iter()
            .any(|f| f.contains("CDATA section is not read")));
        for early in [
            "<!--><b>44</b>-->",
            "<!---><b>44</b>-->",
            "<!-- x --!><b>44</b><!-- -->",
        ] {
            let page = html.replacen("</body>", &format!("{early}</body>"), 1);
            assert!(
                check_numbers(&page, &ledger, &refs())
                    .iter()
                    .any(|f| f.contains("ends early")),
                "{early}"
            );
        }
        let bogus = html.replacen("</body>", "<!x 7></body>", 1);
        assert!(check_numbers(&bogus, &ledger, &refs())
            .iter()
            .any(|f| f.contains("neither a comment nor the doctype")));
        let script = html.replacen("</body>", "<script>document.write(7)</script></body>", 1);
        assert!(check_numbers(&script, &ledger, &refs())
            .iter()
            .any(|f| f.contains("script")));
        let entity = html.replacen("</h1>", "&#51;</h1>", 1);
        assert!(check_numbers(&entity, &ledger, &refs())
            .iter()
            .any(|f| f.contains("the digits 3")));
        let label = html.replacen("aria-label=\"Renewable share\"", "aria-label=\"Top 5\"", 1);
        assert!(check_numbers(&label, &ledger, &refs())
            .iter()
            .any(|f| f.contains("the digits 5")));
        // digits in the style, in drawing attributes and in a comment are not page text
        assert!(html.contains("72px") && html.contains("x=\"23%\""));
        let comment = html.replacen("</h1>", "<!-- 42 --></h1>", 1);
        assert!(check_numbers(&comment, &ledger, &refs()).is_empty());
    }

    /// A page naming the G20 and EU27 from their name rows and PM2.5 from its code list, next to a number.
    fn labelled() -> (String, Result<BTreeMap<String, String>, String>) {
        let mut l = Ledger::default();
        let html = format!(
            "<!doctype html><html><body><h1>{}</h1><p>{}</p><svg><text><tspan>{}</tspan></text></svg></body></html>",
            l.label("span", "nm", &label("name:geo:G20", "G20")),
            l.segs(
                "span",
                &[
                    Seg::Label(label("name:migr_asyappctza:geo:EU27_2020", "EU27")),
                    Seg::Text(" took ".into()),
                    Seg::Num(num("c1:value", 912.0, "912")),
                    Seg::Text(" thousand.".into()),
                ]
            ),
            l.label("tspan", "nm", &label("name:env_air:airpol:PM2_5", "PM2.5")),
        );
        (html, l.finish())
    }

    #[test]
    fn a_name_with_digits_prints_its_name_row() {
        let (html, ledger) = labelled();
        let ledger = ledger.expect("every name and number prints");
        assert_eq!(ledger.get("name:geo:G20").map(String::as_str), Some("G20"));
        assert_eq!(ledger.len(), 4);
        assert_eq!(check_numbers(&html, &ledger, &[]), Vec::<String>::new());
        assert!(html.contains("<span class=\"nm\" data-src=\"name:geo:G20\">G20</span>"));
        // the page text must be the row's text exactly: a changed or longer name fails, as does one off the ledger
        let changed = html.replacen(">EU27</span>", ">EU28</span>", 1);
        assert!(check_numbers(&changed, &ledger, &[])
            .iter()
            .any(|f| f.contains("its ledger entry is \"EU27\"")));
        let longer = html.replacen(">G20</span>", ">G20 (19)</span>", 1);
        assert!(!check_numbers(&longer, &ledger, &[]).is_empty());
        let unknown = html.replacen("data-src=\"name:geo:G20\"", "data-src=\"name:geo:G7\"", 1);
        assert!(check_numbers(&unknown, &ledger, &[])
            .iter()
            .any(|f| f.contains("not in the ledger")));
        // the same name typed as plain words is a digit off the ledger: no name is exempt
        let typed = html.replacen("</h1>", " and the G7</h1>", 1);
        assert!(check_numbers(&typed, &ledger, &[])
            .iter()
            .any(|f| f.contains("the digits 7")));
    }

    #[test]
    fn a_label_is_a_name_from_a_name_row_and_a_number_is_not() {
        let mut l = Ledger::default();
        l.label("span", "nm", &label("name:geo:EU27_2020", "27"));
        assert!(l.finish().unwrap_err().contains("holds no letter"));
        let mut l = Ledger::default();
        l.label("span", "nm", &label("c1:value", "EU27"));
        assert!(l.finish().unwrap_err().contains("name row"));
        let mut l = Ledger::default();
        l.num("span", "n", &num("name:geo:G20", 20.0, "20"));
        assert!(l.finish().unwrap_err().contains("not a name row"));
        let mut l = Ledger::default();
        l.label("span", "nm", &label("name:geo:EU27_2020", "EU27"));
        l.label("span", "nm", &label("name:geo:EU27_2020", "EU-27"));
        assert!(l.finish().unwrap_err().contains("printed as both"));
    }

    #[test]
    fn a_second_saturated_colour_shows() {
        let (html, _) = sample();
        assert_eq!(saturated_colours(&html), ["#eb0033"]);
        assert_eq!(
            saturated_colours(&html.replace("--bg:#ffffff", "--bg:#2a6fdb")),
            ["#eb0033", "#2a6fdb"]
        );
    }

    use serde_json::json;

    // ---- relation_holds and accent_named (P5): a flow page's finding, the q2 run's numbers (DE 2024, ktoe), English names

    /// The request's fact definitions, computed values and ledger of a two-sided flow: sources over siec, destinations over
    /// nrg_bal, a merged node on each side, and one fact of another op.
    fn flow_request() -> (Spec, Vec<Fact>, BTreeMap<String, String>) {
        let nodes: [(&str, &str, Value, f64, &str, &str); 11] = [
            (
                "from.O4000XBIO",
                "siec",
                json!("O4000XBIO"),
                60699.059,
                "60,699.06",
                "Oil",
            ),
            (
                "from.G3000",
                "siec",
                json!("G3000"),
                45028.241,
                "45,028.24",
                "Gas",
            ),
            (
                "from.E7000",
                "siec",
                json!("E7000"),
                40566.981,
                "40,566.98",
                "Power",
            ),
            (
                "from.RA000",
                "siec",
                json!("RA000"),
                16893.734,
                "16,893.73",
                "Renewables",
            ),
            (
                "from.H8000",
                "siec",
                json!("H8000"),
                8682.741,
                "8,682.74",
                "Heat",
            ),
            (
                "from_other",
                "siec",
                json!(["C0000X0350-0370", "C0350-0370", "W6100_6220"]),
                5874.307,
                "5,874.31",
                "",
            ),
            (
                "to.FC_OTH_HH_E",
                "nrg_bal",
                json!("FC_OTH_HH_E"),
                52455.833,
                "52,455.83",
                "Homes",
            ),
            (
                "to.FC_TRA_E",
                "nrg_bal",
                json!("FC_TRA_E"),
                49522.114,
                "49,522.11",
                "Transport",
            ),
            (
                "to.FC_IND_E",
                "nrg_bal",
                json!("FC_IND_E"),
                48368.385,
                "48,368.38",
                "Industry",
            ),
            (
                "to.FC_OTH_CP_E",
                "nrg_bal",
                json!("FC_OTH_CP_E"),
                23800.773,
                "23,800.77",
                "Services",
            ),
            (
                "to_other",
                "nrg_bal",
                json!(["FC_OTH_AF_E", "FC_OTH_FISH_E", "FC_OTH_NSP_E"]),
                3597.958,
                "3,597.96",
                "",
            ),
        ];
        let fact = |key: &str, op: &str, v: f64, fmt: &str| Fact {
            key: key.into(),
            op: op.into(),
            v,
            t: None,
            n: None,
            who: Vec::new(),
            fmt: fmt.into(),
            reads: Vec::new(),
            exact: None,
        };
        let mut defs = vec![(
            "zero_flows".to_string(),
            json!({"op": "zeros", "table": "nrg_bal_c", "time": "2024", "fmt": "n"}),
        )];
        let mut facts = vec![fact("zero_flows", "zeros", 12.0, "n")];
        let mut ledger =
            BTreeMap::from([("name:unit_short_zh:KTOE".to_string(), "ktoe".to_string())]);
        for (key, dim, code, v, text, name) in nodes {
            defs.push((key.into(), json!({"op": "value", "table": "nrg_bal_c", "time": "2024", "fmt": "ktoe", "filter": {dim: code}})));
            facts.push(fact(key, "value", v, "ktoe"));
            ledger.insert(format!("fact:{key}.n"), text.into());
            if let Some(code) = code.as_str() {
                ledger.insert(format!("name:zh_names:{dim}:{code}"), name.into());
            }
        }
        (
            Spec {
                facts: defs,
                fmts: json!({}),
                members: None,
                asked_places: None,
                basis: None,
            },
            facts,
            ledger,
        )
    }

    /// A node's name and its value marked as the leaf prints them (svg: tspan, html: span), the value bold.
    fn named_value(tag: &str, dim: &str, code: &str, name: &str, key: &str, text: &str) -> String {
        let bold = if tag == "span" {
            ("<b class=\"n\">", "</b>")
        } else {
            ("<tspan font-weight=\"700\">", "</tspan>")
        };
        format!("<{tag} data-src=\"name:zh_names:{dim}:{code}\">{name}</{tag}> {}<{tag} data-src=\"fact:{key}.n\">{text}</{tag}>{}", bold.0, bold.1)
    }

    /// The flow page with its finding as the prototype leaf draws it: the headline (max) in the h1, the subject's node in the
    /// accent, one note (next) per side; the relation and paren words from the word table.
    fn flow_page() -> String {
        let above = format!("\u{ff0c}{}", relation_words("next")[0]);
        let head = format!(
            "<span data-cmp=\"max\" data-a=\"fact:from.O4000XBIO.n\">{} <span data-src=\"name:unit_short_zh:KTOE\">ktoe</span>{above}</span>",
            named_value("span", "siec", "O4000XBIO", "Oil", "from.O4000XBIO", "60,699.06")
        );
        let note = |a: (&str, &str, &str, &str, &str), b: (&str, &str, &str, &str, &str)| {
            format!(
                "<text x=\"152.6\" y=\"546.0\" data-cmp=\"next\" data-a=\"fact:{}.n\" data-b=\"fact:{}.n\">{}{above}\u{ff08}{}\u{ff09}</text>",
                a.3, b.3, named_value("tspan", a.0, a.1, a.2, a.3, a.4), named_value("tspan", b.0, b.1, b.2, b.3, b.4)
            )
        };
        format!(
            "<!doctype html><html><body><header><div class=\"kicker\">Energy from sources to sectors</div><h1>{head}</h1>\
             <p class=\"dek\">From source to use</p></header><svg><g data-layer=\"sankey\">\
             <rect x=\"147.6\" y=\"54\" width=\"14\" height=\"140\" fill=\"var(--accent)\" data-code=\"O4000XBIO\"/>\
             <rect x=\"147.6\" y=\"204\" width=\"14\" height=\"103\" fill=\"var(--t-sec)\" data-code=\"G3000\"/>\
             <rect x=\"990.4\" y=\"185\" width=\"14\" height=\"103\" fill=\"var(--t-sec)\" data-code=\"FC_TRA_E\"/>\
             <g data-notes=\"finding\"><polyline points=\"144.6,124 144.6,541 149.6,541\" fill=\"none\"/>{}{}</g></g></svg>\
             <script>{READY_JS}</script></body></html>",
            note(("siec", "O4000XBIO", "Oil", "from.O4000XBIO", "60,699.06"), ("siec", "G3000", "Gas", "from.G3000", "45,028.24")),
            note(("nrg_bal", "FC_OTH_HH_E", "Homes", "to.FC_OTH_HH_E", "52,455.83"), ("nrg_bal", "FC_TRA_E", "Transport", "to.FC_TRA_E", "49,522.11")),
        )
    }

    /// The two new check kinds on a page, and the existing number check on it (which a must-fail below must pass).
    fn new_checks(html: &str, facts: &[Fact]) -> (Vec<String>, Vec<String>) {
        let (spec, _, ledger) = flow_request();
        let mut off = check_relations(html, &ledger, &spec, facts, &[]);
        off.extend(check_accent_named(html));
        (off, check_numbers(html, &ledger, &[]))
    }

    // ---- change_holds (data-cmp "change") and share_parts (a whole's parts): the notes the line and waterfall leaves draw

    fn plain_fact(key: &str, op: &str, v: f64, fmt: &str) -> Fact {
        Fact {
            key: key.into(),
            op: op.into(),
            v,
            t: None,
            n: None,
            who: Vec::new(),
            fmt: fmt.into(),
            reads: Vec::new(),
            exact: None,
        }
    }

    fn spec_of(defs: Vec<(&str, Value)>) -> Spec {
        Spec {
            facts: defs.into_iter().map(|(k, q)| (k.to_string(), q)).collect(),
            fmts: json!({}),
            members: None,
            asked_places: None,
            basis: None,
        }
    }

    /// One series read at two periods (op last, the one_line finding's lead0/lead1) and their change `op` taken `later_first`
    /// (Grew: lead1 - lead0) or not (Shrank: lead0 - lead1), or both operands of op value at a time (`at_time`).
    fn change_request(op: &str, later_first: bool, at_time: bool, v: f64) -> (Spec, Vec<Fact>) {
        let read = |p: &str| {
            if at_time {
                json!({"op": "value", "table": "pop", "time": p, "filter": {"geo": "IN"}, "fmt": "%"})
            } else {
                json!({"op": "last", "table": "pop", "from": p, "to": p, "filter": {"geo": "IN"}, "fmt": "%"})
            }
        };
        let (a, b) = if later_first {
            ("lead1", "lead0")
        } else {
            ("lead0", "lead1")
        };
        let spec = spec_of(vec![
            ("lead0", read("2000")),
            ("lead1", read("2023")),
            ("lead", json!({"op": op, "a": a, "b": b, "fmt": "pp"})),
        ]);
        let facts = vec![
            plain_fact("lead0", "last", 1.8, "%"),
            plain_fact("lead1", "last", 0.8, "%"),
            plain_fact("lead", op, v, "pp"),
        ];
        (spec, facts)
    }

    /// The line leaf's note (line.py _change_note): the series' name, then the direction's phrase with the base period and
    /// the change in its slots.
    fn change_note(code: &str, dir: &str, base: &str) -> String {
        let phrase = word_table()[format!("line.note.{dir}")].as_str().unwrap();
        let filled = phrase
            .replace(
                "{base}",
                &format!("<tspan data-src=\"period:pop:{base}\">{base}</tspan>"),
            )
            .replace(
                "{v}",
                "<tspan font-weight=\"700\" data-src=\"fact:lead.n\">1.0</tspan>",
            );
        format!(
            "<h1>印度人口增长率</h1><svg><g data-notes=\"line\"><text x=\"1\" y=\"2\" data-cmp=\"change\" data-a=\"fact:lead.n\">\
             <tspan data-src=\"name:zh_names:geo:{code}\">印度</tspan> {filled}</text></g></svg>"
        )
    }

    /// Two members' values (DE 60, FR 30: shares of one whole, as a composition page's parts), their quotient `k` (op times)
    /// and difference `d` (op minus), each computed as layer 1 does; `kv` and `dv` the values the quotient and the difference
    /// facts hold (a wrong one stands for a fact worked out from other rows).
    fn quantity_request(kv: f64, dv: f64, vb: f64) -> (Spec, Vec<Fact>, BTreeMap<String, String>) {
        let read = |c: &str| json!({"op": "value", "table": "nrg", "time": "2024", "filter": {"geo": c}, "fmt": "gwh"});
        let spec = spec_of(vec![
            ("a", read("DE")),
            ("b", read("FR")),
            ("k", json!({"op": "times", "a": "a", "b": "b", "fmt": "x"})),
            (
                "d",
                json!({"op": "minus", "a": "a", "b": "b", "fmt": "gwh"}),
            ),
        ]);
        let facts = vec![
            plain_fact("a", "value", 60.0, "gwh"),
            plain_fact("b", "value", vb, "gwh"),
            plain_fact("k", "times", kv, "x"),
            plain_fact("d", "minus", dv, "gwh"),
        ];
        let ledger = [
            ("fact:k.n", "2.0"),
            ("fact:d.w", "30"),
            ("fact:a.w", "60"),
            ("fact:b.w", "30"),
        ]
        .iter()
        .map(|(k, v)| (k.to_string(), v.to_string()))
        .collect();
        (spec, facts, ledger)
    }

    /// A note of the two members: `rel`, its operands' order, the entry it prints and the words around it (`{}` the entry).
    fn quantity_note(rel: &str, a: &str, b: &str, entry: &str, words: &str) -> String {
        let name = |c: &str| format!("<tspan data-src=\"name:zh_names:geo:{c}\">{c}</tspan>");
        let said = words.replace(
            "{}",
            &format!("<tspan font-weight=\"700\" data-src=\"{entry}\">2.0</tspan>"),
        );
        format!(
            "<h1>t</h1><svg><g data-notes=\"x\"><text x=\"1\" y=\"2\" data-cmp=\"{rel}\" data-a=\"fact:{a}\" data-b=\"fact:{b}\">\
             {}{}{said}</text></g></svg>",
            name("DE"),
            name("FR")
        )
    }

    #[test]
    fn a_times_or_diff_note_holds_where_its_entry_is_the_two_facts_quotient_or_difference() {
        let words = |k: &str| word_table()[k].as_str().unwrap().to_string();
        let times = words("cmp.times");
        let (spec, facts, ledger) = quantity_request(2.0, 30.0, 30.0);
        let ok = |html: &str| check_relations(html, &ledger, &spec, &facts, &[]);
        assert_eq!(
            ok(&quantity_note(
                "times",
                "a",
                "b",
                "fact:k.n",
                &format!(" {{}} {times}")
            )),
            Vec::<String>::new()
        );
        for w in ["cmp.diff.more", "cmp.diff.higher", "cmp.diff.gap"] {
            assert_eq!(
                ok(&quantity_note(
                    "diff",
                    "a",
                    "b",
                    "fact:d.w",
                    &format!("{} {{}}", words(w))
                )),
                Vec::<String>::new(),
                "{w}"
            );
        }
        // the operands as part entries (.n), as a leaf names them
        assert_eq!(
            ok(&quantity_note(
                "times",
                "a.n",
                "b.n",
                "fact:k.n",
                &format!(" {{}} {times}")
            )),
            Vec::<String>::new()
        );
        // the four relations before it are untouched: a times note's words are no relation word of an h1
        assert!(!relation_words("max").contains(&times));
    }

    /// The two members' values as a story page declares them (findings.py filt: the fixed dimensions, then the member's), each
    /// filter's first value a fixed dimension (freq "A"), and the quotient `k`; `b_filter` the second operand's filter.
    fn quantity_request_dims(b_filter: Value) -> (Spec, Vec<Fact>, BTreeMap<String, String>) {
        let read = |f: Value| json!({"op": "value", "table": "nrg", "time": "2024", "filter": f, "fmt": "gwh"});
        let spec = spec_of(vec![
            ("a", read(json!({"freq": "A", "unit": "PC", "geo": "DE"}))),
            ("b", read(b_filter)),
            ("k", json!({"op": "times", "a": "a", "b": "b", "fmt": "x"})),
        ]);
        let facts = vec![
            plain_fact("a", "value", 60.0, "gwh"),
            plain_fact("b", "value", 30.0, "gwh"),
            plain_fact("k", "times", 2.0, "x"),
        ];
        let ledger = [("fact:k.n", "2.0"), ("fact:a.w", "60"), ("fact:b.w", "30")]
            .iter()
            .map(|(k, v)| (k.to_string(), v.to_string()))
            .collect();
        (spec, facts, ledger)
    }

    #[test]
    fn a_times_note_reads_its_members_on_the_one_dimension_their_filters_differ_on() {
        // (review 12-01) the members' codes are the values of the one dimension the two filters differ on (geo), not each
        // filter's first value (freq "A" for both: "names neither of the codes [A, A]" refused every story page's end note)
        let times = word_table()["cmp.times"].as_str().unwrap().to_string();
        let note = quantity_note("times", "a", "b", "fact:k.n", &format!(" {{}} {times}"));
        let check = |b: Value| {
            let (spec, facts, ledger) = quantity_request_dims(b);
            check_relations(&note, &ledger, &spec, &facts, &[])
        };
        assert_eq!(
            check(json!({"freq": "A", "unit": "PC", "geo": "FR"})),
            Vec::<String>::new()
        );
        // a filter's first value is no member: the old reading took freq's "A" for both
        let (spec, _, _) = quantity_request_dims(json!({"freq": "A", "unit": "PC", "geo": "FR"}));
        assert_eq!(member_code("a", &spec).as_deref(), Some("A"));
        assert_eq!(
            operand_codes("a", "b", &spec),
            Ok(vec!["DE".to_string(), "FR".to_string()])
        );
        // two dimensions apart (geo and unit), or none (the same filter): no one member each, refused
        for b in [
            json!({"freq": "A", "unit": "GWH", "geo": "FR"}),
            json!({"freq": "A", "unit": "PC", "geo": "DE"}),
        ] {
            let off = check(b.clone());
            assert!(
                off.iter()
                    .any(|o| o.contains("not on one: no one member each")),
                "{b}: {off:?}"
            );
        }
        // a mean over a list of members against one member: the dimension they differ on is the member's, the mean has no code
        let (spec, _, _) =
            quantity_request_dims(json!({"freq": "A", "unit": "PC", "geo": ["DE", "FR", "IT"]}));
        assert_eq!(operand_codes("a", "b", &spec), Ok(vec!["DE".to_string()]));
    }

    #[test]
    fn a_times_or_diff_note_refuses_a_wrong_quantity_word_or_name_or_a_zero_divisor() {
        let words = |k: &str| word_table()[k].as_str().unwrap().to_string();
        let (times, more) = (words("cmp.times"), words("cmp.diff.more"));
        let refused = |kv: f64, dv: f64, vb: f64, html: &str| {
            let (spec, facts, ledger) = quantity_request(kv, dv, vb);
            check_relations(html, &ledger, &spec, &facts, &[])
        };
        let note =
            |rel: &str, a: &str, b: &str, entry: &str, w: &str| quantity_note(rel, a, b, entry, w);
        let t = format!(" {{}} {times}");
        // a wrong multiple: the quotient fact worked out from other rows (2.5 for 60 / 30)
        let off = refused(2.5, 30.0, 30.0, &note("times", "a", "b", "fact:k.n", &t));
        assert!(
            off.iter()
                .any(|o| o.contains("prints no entry that reads times")),
            "{off:?}"
        );
        // the operands the other way round (b / a = 0.5)
        assert!(
            !refused(2.0, 30.0, 30.0, &note("times", "b", "a", "fact:k.n", &t)).is_empty(),
            "b over a"
        );
        // a wrong word: a quotient with no times word, a difference with none of the difference words
        let off = refused(2.0, 30.0, 30.0, &note("times", "a", "b", "fact:k.n", " {}"));
        assert!(
            off.iter().any(|o| o.contains("its words state no times")),
            "{off:?}"
        );
        let off = refused(2.0, 30.0, 30.0, &note("diff", "a", "b", "fact:d.w", " {}"));
        assert!(
            off.iter().any(|o| o.contains("its words state no diff")),
            "{off:?}"
        );
        // b at 0: no quotient (the times fact's value is whatever layer 1 left)
        let off = refused(2.0, 60.0, 0.0, &note("times", "a", "b", "fact:k.n", &t));
        assert!(
            off.iter().any(|o| o.contains("is 0, no quotient")),
            "{off:?}"
        );
        // a difference the other way round (b - a = -30, the printed fact holds +30)
        assert!(
            !refused(
                2.0,
                30.0,
                30.0,
                &note("diff", "b", "a", "fact:d.w", &format!("{more} {{}}"))
            )
            .is_empty(),
            "b - a"
        );
        // the quantity's entry is one of its operands: no entry of another fact reads it
        assert!(
            !refused(
                2.0,
                30.0,
                30.0,
                &note("diff", "a", "b", "fact:b.w", &format!("{more} {{}}"))
            )
            .is_empty(),
            "an operand"
        );
        // an operand the request does not define, or none given
        assert!(
            !refused(2.0, 30.0, 30.0, &note("times", "a", "zz", "fact:k.n", &t)).is_empty(),
            "undefined b"
        );
        let no_b = note("times", "a", "b", "fact:k.n", &t).replace(" data-b=\"fact:b\"", "");
        assert!(!refused(2.0, 30.0, 30.0, &no_b).is_empty(), "no data-b");
        // names: one of the two is enough where the note stands at the other's bar (data-at its code); neither, or a third member
        // of that row, refuses; one named with no data-at, or at a row that is not the unnamed one's, refuses (68 12-01 04:1x)
        let (spec, facts, ledger) = quantity_request(2.0, 30.0, 30.0);
        let fr = "<tspan data-src=\"name:zh_names:geo:FR\">FR</tspan>";
        let de = "<tspan data-src=\"name:zh_names:geo:DE\">DE</tspan>";
        let at = |html: &str, code: &str| {
            html.replacen(" data-cmp=", &format!(" data-at=\"{code}\" data-cmp="), 1)
        };
        let only_de = note("times", "a", "b", "fact:k.n", &t).replace(fr, "");
        assert_eq!(
            check_relations(&at(&only_de, "FR"), &ledger, &spec, &facts, &[]),
            Vec::<String>::new(),
            "at FR's bar, FR unnamed"
        );
        let off = check_relations(&only_de, &ledger, &spec, &facts, &[]);
        assert!(
            off.iter()
                .any(|o| o.contains("stands at no row (data-at): it names both")),
            "{off:?}"
        );
        for row in ["DE", "PL"] {
            let off = check_relations(&at(&only_de, row), &ledger, &spec, &facts, &[]);
            assert!(
                off.iter()
                    .any(|o| o.contains(&format!("leaves FR unnamed but stands at {row}'s row"))),
                "{row}: {off:?}"
            );
        }
        // both named: wherever it stands
        let both = note("times", "a", "b", "fact:k.n", &t);
        assert_eq!(
            check_relations(&both, &ledger, &spec, &facts, &[]),
            Vec::<String>::new()
        );
        assert_eq!(
            check_relations(&at(&both, "PL"), &ledger, &spec, &facts, &[]),
            Vec::<String>::new()
        );
        let no_fr = at(&only_de, "FR");
        let neither = no_fr.replace(de, "");
        let off = check_relations(&neither, &ledger, &spec, &facts, &[]);
        assert!(
            off.iter().any(|o| o.contains("names neither of the codes")),
            "{off:?}"
        );
        let third = note("times", "a", "b", "fact:k.n", &t)
            .replace(fr, "<tspan data-src=\"name:zh_names:geo:PL\">PL</tspan>");
        let off = check_relations(&third, &ledger, &spec, &facts, &[]);
        assert!(
            off.iter()
                .any(|o| o.contains("names PL, a code of neither")),
            "{off:?}"
        );
    }

    #[test]
    fn a_change_note_holds_over_one_series_read_at_two_periods_in_three_shapes() {
        let ok = |spec: &Spec, facts: &[Fact], html: &str| {
            check_relations(html, &BTreeMap::new(), spec, facts, &[])
        };
        // a fall (Shrank: the earlier less the later, printed positive) from its earlier period, said down; the h1's growth word
        // (a growth rate's name) is no relation word
        let (spec, facts) = change_request("minus", false, false, 1.0);
        assert_eq!(
            ok(&spec, &facts, &change_note("IN", "down", "2000")),
            Vec::<String>::new()
        );
        // a rise (Grew: the later less the earlier), said up
        let (spec, facts) = change_request("minus", true, false, 1.0);
        assert_eq!(
            ok(&spec, &facts, &change_note("IN", "up", "2000")),
            Vec::<String>::new()
        );
        // a change in percent of its base, both operands read as values at their times, said up
        let (spec, facts) = change_request("change", true, true, 12.5);
        assert_eq!(
            ok(&spec, &facts, &change_note("IN", "up", "2000")),
            Vec::<String>::new()
        );
        // its words are the word table's, read as the phrase between its slots
        assert!(change_words("up")
            .iter()
            .all(|w| !w.is_empty() && w.iter().all(|p| !p.contains('{'))));
        assert!(
            says_in_order("比 年增长", &change_words("up")[0])
                && !says_in_order("年增长 比", &change_words("up")[0])
        );
    }

    #[test]
    fn a_change_note_refuses_a_wrong_direction_base_series_or_value() {
        let refused = |spec: &Spec, facts: &[Fact], html: &str| {
            !check_relations(html, &BTreeMap::new(), spec, facts, &[]).is_empty()
        };
        let (spec, facts) = change_request("minus", false, false, 1.0);
        assert!(
            refused(&spec, &facts, &change_note("IN", "up", "2000")),
            "a fall said up"
        );
        assert!(
            refused(&spec, &facts, &change_note("IN", "down", "2023")),
            "the later period as its base"
        );
        assert!(
            refused(&spec, &facts, &change_note("CN", "down", "2000")),
            "another series' name over it"
        );
        let (spec, facts) = change_request("minus", true, false, -1.0);
        assert!(
            refused(&spec, &facts, &change_note("IN", "up", "2000")),
            "a change not above 0"
        );
        let (spec, facts) = change_request("change", false, false, 12.5);
        assert!(
            refused(&spec, &facts, &change_note("IN", "down", "2000")),
            "a percent change from the later period"
        );
        // two series, or one period twice, are no change of one series
        let (mut spec, facts) = change_request("minus", true, false, 1.0);
        spec.facts[1].1["filter"] = json!({"geo": "CN"});
        assert!(
            refused(&spec, &facts, &change_note("IN", "up", "2000")),
            "two series"
        );
        let (mut spec, facts) = change_request("minus", true, false, 1.0);
        spec.facts[1].1 = spec.facts[0].1.clone();
        assert!(
            refused(&spec, &facts, &change_note("IN", "up", "2000")),
            "one period twice"
        );
        let (spec, facts) = change_request("plus", true, false, 1.0);
        assert!(
            refused(&spec, &facts, &change_note("IN", "up", "2000")),
            "no change op"
        );
        let html = change_note("IN", "up", "2000").replace(" data-a=\"fact:lead.n\"", "");
        let (spec, facts) = change_request("minus", true, false, 1.0);
        assert!(refused(&spec, &facts, &html), "no data-a");
        // the growth word marked as a change outside a note, unmarked in an h1, is still no relation word the h1 is refused for
        assert!(!relation_words("next")
            .iter()
            .any(|w| change_words("up").iter().flatten().any(|p| p == w)));
    }

    /// A whole's parts as shares (q2's composition steps): each part's codes over the whole's total row, one copy of a part.
    fn parts_request(shares: [f64; 3]) -> (Spec, Vec<Fact>) {
        let value = |codes: Value| json!({"op": "value", "table": "nrg_bal_c", "time": "2024", "fmt": "ktoe", "filter": {"nrg_bal": "GIC", "siec": codes}});
        let spec = spec_of(vec![
            ("total", value(json!("TOTAL"))),
            (
                "fossil",
                value(json!(["C0000X0350-0370", "O4000XBIO", "G3000"])),
            ),
            ("ren", value(json!("RA000"))),
            ("nuc", value(json!("N900H"))),
            (
                "share.fossil.DE",
                json!({"op": "share", "a": "fossil", "b": "total", "fmt": "%"}),
            ),
            (
                "share.ren.DE",
                json!({"op": "share", "a": "ren", "b": "total", "fmt": "%"}),
            ),
            (
                "share.nuc.DE",
                json!({"op": "share", "a": "nuc", "b": "total", "fmt": "%"}),
            ),
            (
                "comp_top",
                json!({"op": "share", "a": "fossil", "b": "total", "fmt": "%"}),
            ),
        ]);
        let facts = vec![
            plain_fact("share.fossil.DE", "share", shares[0], "%"),
            plain_fact("share.ren.DE", "share", shares[1], "%"),
            plain_fact("share.nuc.DE", "share", shares[2], "%"),
            plain_fact("comp_top", "share", shares[0], "%"),
        ];
        (spec, facts)
    }

    /// The waterfall leaf's note (waterfall.py _share_note): the largest part above the second, over the two share facts.
    fn parts_note(a: &str, b: &str) -> String {
        let above = format!("\u{ff0c}{}", relation_words("next")[0]);
        format!(
            "<h1>Energy mix</h1><svg><g data-notes=\"share\"><text x=\"1\" y=\"2\" data-cmp=\"next\" data-a=\"fact:{a}.n\" \
             data-b=\"fact:{b}.n\"><tspan data-src=\"fact:{a}.n\">x</tspan>{above}\u{ff08}<tspan data-src=\"fact:{b}.n\">y</tspan>\u{ff09}</text></g></svg>"
        )
    }

    #[test]
    fn a_share_of_a_whole_is_compared_over_the_whole_s_parts_and_its_rest() {
        let (spec, facts) = parts_request([0.55, 0.30, 0.10]);
        let parts = share_parts("share.ren.DE", &spec).unwrap();
        assert_eq!(parts.len(), 4, "three parts and one copy");
        assert_eq!(
            parts
                .iter()
                .filter(|(_, c)| c.ends_with("O4000XBIO"))
                .count(),
            2,
            "comp_top is fossil's copy"
        );
        assert!(share_parts("fossil", &spec).is_none() && share_parts("total", &spec).is_none());
        let first = |facts: &[Fact]| comparisons(&spec, &[], facts)["share.ren.DE"].clone();
        assert_eq!(first(&facts)["first"], "share.fossil.DE");
        assert_eq!(first(&facts)["second"], "share.ren.DE");
        // the ledger prints each share as the leaf does (the check compares printed texts too)
        let check = |facts: &[Fact], html: &str| {
            let ledger: BTreeMap<String, String> = facts
                .iter()
                .map(|f| (format!("fact:{}.n", f.key), format!("{:.1}%", f.v * 100.0)))
                .collect();
            check_relations(html, &ledger, &spec, facts, &[])
        };
        assert_eq!(
            check(&facts, &parts_note("share.fossil.DE", "share.ren.DE")),
            Vec::<String>::new()
        );
        assert!(
            !check(&facts, &parts_note("share.ren.DE", "share.fossil.DE")).is_empty(),
            "swapped"
        );
        assert!(
            !check(&facts, &parts_note("share.fossil.DE", "share.nuc.DE")).is_empty(),
            "not the second"
        );
        // the rest (what no part holds) is a member: here 0.6 of the whole, above every part
        let (_, small) = parts_request([0.25, 0.10, 0.05]);
        assert_eq!(first(&small)["first"], PARTS_REST);
        assert!(
            !check(&small, &parts_note("share.fossil.DE", "share.ren.DE")).is_empty(),
            "the rest is larger"
        );
        // parts that add to more than the whole are refused, never compared
        let (_, over) = parts_request([0.80, 0.30, 0.10]);
        let off = check(&over, &parts_note("share.fossil.DE", "share.ren.DE"));
        assert!(
            off.iter().any(|l| l.contains("add to more than the whole")),
            "{off:?}"
        );
        // two parts whose codes overlap are no parts of one whole
        let (mut spec2, _) = parts_request([0.55, 0.30, 0.10]);
        spec2.facts[2].1["filter"]["siec"] = json!("G3000");
        assert!(share_parts("share.ren.DE", &spec2).is_none());
    }

    #[test]
    fn a_flow_finding_holds_over_the_set_its_fact_definitions_give() {
        let (spec, facts, _) = flow_request();
        assert_eq!(
            family("from.G3000", &spec),
            [
                "from.E7000",
                "from.G3000",
                "from.H8000",
                "from.O4000XBIO",
                "from.RA000",
                "from_other"
            ]
        );
        assert_eq!(family("to_other", &spec).len(), 5);
        assert!(family("zero_flows", &spec).is_empty() && family("nothing", &spec).is_empty());
        assert_eq!(fact_key("fact:from.G3000.n", &spec), Some("from.G3000"));
        assert_eq!(fact_key("fact:from_other", &spec), Some("from_other"));
        assert_eq!(fact_key("series:from.G3000", &spec), None);
        assert_eq!(
            new_checks(&flow_page(), &facts),
            (Vec::<String>::new(), Vec::<String>::new())
        );
        // a page with no relation marked is out of both checks' way, its accent unnamed included
        let plain = "<h1>Energy</h1><svg><circle fill=\"var(--accent)\" data-code=\"DE\"/></svg>";
        assert_eq!(new_checks(plain, &facts).0, Vec::<String>::new());
    }

    /// F6-F11, F18, F19 of the prototype: tampers the new checks refuse (some the number check refuses too).
    #[test]
    fn a_flow_finding_refuses_a_false_or_unmarked_relation() {
        let (_, facts, _) = flow_request();
        let page = flow_page();
        let word = relation_words("next")[0].clone();
        let refused = |html: &str| !new_checks(html, &facts).0.is_empty();
        assert!(
            refused(&page.replacen(&word, "x", 2)),
            "F6 a note without its comparison word"
        );
        let swapped = page.replacen(
            "data-a=\"fact:from.O4000XBIO.n\" data-b=\"fact:from.G3000.n\"",
            "data-a=\"fact:from.G3000.n\" data-b=\"fact:from.O4000XBIO.n\"",
            1,
        );
        assert!(refused(&swapped), "F7 a note's two entries swapped");
        assert!(
            refused(&page.replacen(
                "data-b=\"fact:from.G3000.n\"",
                "data-b=\"fact:from.O4000XBIO.n\"",
                1
            )),
            "F8 compared with itself"
        );
        assert!(
            refused(&page.replacen(" data-cmp=\"next\"", "", 1)),
            "F9 a note with no comparison marked"
        );
        assert!(
            refused(&page.replacen(
                "data-b=\"fact:from.G3000.n\"",
                "data-b=\"fact:from.E7000.n\"",
                1
            )),
            "F10 an entry it does not print"
        );
        let moved = page.replacen(
            "fill=\"var(--accent)\" data-code=\"O4000XBIO\"",
            "fill=\"var(--accent)\" data-code=\"G3000\"",
            1,
        );
        assert!(
            refused(&moved),
            "F11 the accent on an entity the title does not name"
        );
        let lie = page
            .replacen(
                "data-cmp=\"max\" data-a=\"fact:from.O4000XBIO.n\"",
                "data-cmp=\"max\" data-a=\"fact:from.G3000.n\"",
                1,
            )
            .replacen(
                "name:zh_names:siec:O4000XBIO\">Oil<",
                "name:zh_names:siec:G3000\">Gas<",
                1,
            )
            .replacen(
                "data-src=\"fact:from.O4000XBIO.n\">60,699.06<",
                "data-src=\"fact:from.G3000.n\">45,028.24<",
                1,
            );
        assert!(
            refused(&lie),
            "F18 the headline names a node that is not the largest"
        );
        let h1 = &page[page.find("<h1>").unwrap()..page.find("</h1>").unwrap()];
        assert!(
            refused(&page.replacen(h1, &h1.replacen(&word, "x", 1), 1)),
            "F19 the headline's comparison word removed"
        );
    }

    /// F20-F28 of the prototype: each refused by relation_holds or accent_named alone, the existing number check passing it.
    #[test]
    fn a_flow_finding_refused_by_the_new_checks_alone() {
        let (_, facts, _) = flow_request();
        let page = flow_page();
        let h1 = page[page.find("<h1>").unwrap() + 4..page.find("</h1>").unwrap()].to_string();
        let alone = |name: &str, html: &str, facts: &[Fact]| {
            let (new, old) = new_checks(html, facts);
            assert!(
                !new.is_empty() && old.is_empty(),
                "{name}: new {new:?} numbers {old:?}"
            );
        };
        let word = relation_words("max")[0].clone();
        let gas = format!(
            "{} <span data-src=\"name:unit_short_zh:KTOE\">ktoe</span>\u{ff0c}{word}",
            named_value("span", "siec", "G3000", "Gas", "from.G3000", "45,028.24")
        );
        let head = |inner: String| page.replacen(&h1, &inner, 1);
        alone(
            "F20 a short data-of that omits the true max",
            &head(format!("<span data-cmp=\"max\" data-a=\"fact:from.G3000.n\" data-of=\"fact:from.G3000.n fact:from.E7000.n\">{gas}</span>")),
            &facts,
        );
        alone(
            "F21 max over a set from the other side",
            &head(format!("<span data-cmp=\"max\" data-a=\"fact:from.G3000.n\" data-of=\"fact:from.G3000.n fact:to.FC_OTH_CP_E.n fact:to_other.n\">{gas}</span>")),
            &facts,
        );
        let tied: Vec<Fact> = facts
            .iter()
            .cloned()
            .map(|f| {
                if f.key == "from.G3000" {
                    Fact { v: 60699.059, ..f }
                } else {
                    f
                }
            })
            .collect();
        alone(
            "F22 gt where the two values tie",
            &page.replacen("data-cmp=\"next\"", "data-cmp=\"gt\"", 1),
            &tied,
        );
        alone("F23 next where the two values tie", &page, &tied);
        let third = page
            .replacen(
                "data-b=\"fact:from.G3000.n\"",
                "data-b=\"fact:from.E7000.n\"",
                1,
            )
            .replacen(
                &named_value("tspan", "siec", "G3000", "Gas", "from.G3000", "45,028.24"),
                &named_value("tspan", "siec", "E7000", "Power", "from.E7000", "40,566.98"),
                1,
            );
        alone("F24 the note's second is the third", &third, &facts);
        let cross = page
            .replacen(
                "data-b=\"fact:from.G3000.n\"",
                "data-b=\"fact:to.FC_TRA_E.n\"",
                1,
            )
            .replacen(
                &named_value("tspan", "siec", "G3000", "Gas", "from.G3000", "45,028.24"),
                &named_value(
                    "tspan",
                    "nrg_bal",
                    "FC_TRA_E",
                    "Transport",
                    "to.FC_TRA_E",
                    "49,522.11",
                ),
                1,
            );
        alone(
            "F25 a note compared with a node of the other side",
            &cross,
            &facts,
        );
        let borrowed = page
            .replacen(
                "data-cmp=\"max\" data-a=\"fact:from.O4000XBIO.n\"",
                "data-cmp=\"max\" data-a=\"fact:to.FC_OTH_HH_E.n\"",
                1,
            )
            .replacen(
                "data-src=\"fact:from.O4000XBIO.n\">60,699.06<",
                "data-src=\"fact:to.FC_OTH_HH_E.n\">52,455.83<",
                1,
            );
        alone(
            "F26 the other side's true max under another node's name",
            &borrowed,
            &facts,
        );
        alone(
            "F27 a relation word in the h1 with no data-cmp",
            &head(h1.replacen(
                "<span data-cmp=\"max\" data-a=\"fact:from.O4000XBIO.n\">",
                "<span>",
                1,
            )),
            &facts,
        );
        let on_target = page.replacen(
            "fill=\"var(--t-sec)\" data-code=\"FC_TRA_E\"",
            "fill=\"var(--accent)\" data-code=\"FC_TRA_E\"",
            1,
        );
        assert_ne!(on_target, page);
        alone(
            "F28 the accent on a code the h1 does not name",
            &on_target,
            &facts,
        );
    }

    /// The leaf's side rule (wbkit.finding_side_top) and this check agree: a side whose merged node is above its second named
    /// node, or whose second prints like its third, claims nothing; the page the leaf then draws (the finding on the other
    /// side, or that side's note left out) passes, and the page it drew before the rule matched the check is refused.
    #[test]
    fn a_side_the_leaf_leaves_out_is_one_the_check_would_refuse() {
        let (spec, facts, ledger) = flow_request();
        let page = flow_page();
        let check =
            |html: &str, facts: &[Fact], ledger: &BTreeMap<String, String>| -> Vec<String> {
                let mut off = check_relations(html, ledger, &spec, facts, &[]);
                off.extend(check_accent_named(html));
                off
            };
        let note_of = |html: &str, a: &str| -> String {
            let at = html
                .find(&format!("data-a=\"fact:{a}.n\" data-b="))
                .unwrap();
            let start = html[..at].rfind("<text").unwrap();
            let end = at + html[at..].find("</text>").unwrap() + "</text>".len();
            html[start..end].to_string()
        };
        // the merged sources above the second named source: the sources claim nothing, the destinations take the finding
        let merged: Vec<Fact> = facts
            .iter()
            .cloned()
            .map(|f| {
                if f.key == "from_other" {
                    Fact { v: 46000.0, ..f }
                } else {
                    f
                }
            })
            .collect();
        let mut merged_ledger = ledger.clone();
        merged_ledger.insert("fact:from_other.n".into(), "46,000.00".into());
        assert!(
            !check(&page, &merged, &merged_ledger).is_empty(),
            "the sources' note: its second is below the merged node"
        );
        let homes = format!(
            "<span data-cmp=\"max\" data-a=\"fact:to.FC_OTH_HH_E.n\">{} <span data-src=\"name:unit_short_zh:KTOE\">ktoe</span>\u{ff0c}{}</span>",
            named_value("span", "nrg_bal", "FC_OTH_HH_E", "Homes", "to.FC_OTH_HH_E", "52,455.83"),
            relation_words("max")[0]
        );
        let h1 = page[page.find("<h1>").unwrap() + 4..page.find("</h1>").unwrap()].to_string();
        let tra = "<rect x=\"990.4\" y=\"185\" width=\"14\" height=\"103\" fill=\"var(--t-sec)\" data-code=\"FC_TRA_E\"/>";
        let to_side = page
            .replacen(&h1, &homes, 1)
            .replacen(&note_of(&page, "from.O4000XBIO"), "", 1)
            .replacen("fill=\"var(--accent)\" data-code=\"O4000XBIO\"", "fill=\"var(--t-sec)\" data-code=\"O4000XBIO\"", 1)
            .replacen(tra, &format!("{tra}<rect x=\"990.4\" y=\"60\" width=\"14\" height=\"120\" fill=\"var(--accent)\" data-code=\"FC_OTH_HH_E\"/>"), 1);
        assert!(!to_side.contains("data-a=\"fact:from.O4000XBIO.n\""));
        assert_eq!(
            check(&to_side, &merged, &merged_ledger),
            Vec::<String>::new()
        );
        // the second destination prints like the third: the destinations claim nothing, the sources keep the finding
        let mut alike = ledger.clone();
        alike.insert("fact:to.FC_IND_E.n".into(), "49,522.11".into());
        assert!(
            !check(&page, &facts, &alike).is_empty(),
            "the destinations' note: its second prints like the third"
        );
        let from_side = page.replacen(&note_of(&page, "to.FC_OTH_HH_E"), "", 1);
        assert!(!from_side.contains("data-a=\"fact:to.FC_OTH_HH_E.n\""));
        assert_eq!(check(&from_side, &facts, &alike), Vec::<String>::new());
    }

    /// The measure for P5 (run with --ignored): both new checks over published pages (P5_PAGES, one path per line) find
    /// nothing; with P5_PAGE and P5_REQUEST (a page and the request.json it was checked against) the page passes them too.
    #[test]
    #[ignore]
    fn relation_checks_over_stored_pages() {
        let mut hits = 0;
        let list = std::fs::read_to_string(std::env::var("P5_PAGES").unwrap()).unwrap();
        let pages: Vec<&str> = list
            .lines()
            .map(str::trim)
            .filter(|l| !l.is_empty())
            .collect();
        let none = Spec {
            facts: Vec::new(),
            fmts: json!({}),
            members: None,
            asked_places: None,
            basis: None,
        };
        for p in &pages {
            let html = std::fs::read_to_string(p).unwrap();
            let mut off = check_relations(&html, &BTreeMap::new(), &none, &[], &[]);
            off.extend(check_accent_named(&html));
            hits += off.len();
            off.iter().for_each(|f| println!("finding {p}: {f}"));
        }
        println!("P5 pages {} findings {hits}", pages.len());
        if let (Ok(page), Ok(req)) = (std::env::var("P5_PAGE"), std::env::var("P5_REQUEST")) {
            let html = std::fs::read_to_string(page).unwrap();
            let req: Value = serde_json::from_str(&std::fs::read_to_string(req).unwrap()).unwrap();
            let spec: Spec = serde_json::from_value(req["spec"].clone()).unwrap();
            let facts: Vec<Fact> = serde_json::from_value(req["facts"].clone()).unwrap();
            let ledger: BTreeMap<String, String> =
                serde_json::from_value(req["ledger"].clone()).unwrap();
            let rows: Vec<Row> = req["rows"]
                .as_array()
                .into_iter()
                .flatten()
                .filter_map(|r| serde_json::from_value(r.clone()).ok())
                .collect();
            let mut off = check_relations(&html, &ledger, &spec, &facts, &rows);
            off.extend(check_claims(&html, &ledger, &spec, &facts, &rows));
            off.extend(check_accent_named(&html));
            println!("P5 page findings {} {off:?}", off.len());
            hits += off.len();
        }
        assert_eq!(hits, 0);
    }

    // ---- the share set and the scope rule (P4b-5, design-share and design-scope v2): the q3 composition request's share
    // facts, their numerators, denominators, values, ledger entries, place name rows and rows, cut from an archived run's
    // request.json (scripts/fixtures/p4b5/q3-share.json)

    type ShareRequest = (Spec, Vec<Fact>, BTreeMap<String, String>, Vec<Row>);

    fn share_request() -> ShareRequest {
        let r: Value =
            serde_json::from_str(include_str!("../scripts/fixtures/p4b5/q3-share.json")).unwrap();
        let part = |k: &str| r[k].clone();
        (
            serde_json::from_value(part("spec")).unwrap(),
            serde_json::from_value(part("facts")).unwrap(),
            serde_json::from_value(part("ledger")).unwrap(),
            serde_json::from_value(part("rows")).unwrap(),
        )
    }

    /// The request with one more fact definition; a share also with its value and its ledger entries (printed and bare).
    fn with_fact(
        mut r: ShareRequest,
        key: &str,
        def: Value,
        share: Option<(f64, &str)>,
    ) -> ShareRequest {
        if let Some((v, text)) = share {
            r.1.push(Fact {
                key: key.into(),
                op: "share".into(),
                v,
                t: None,
                n: None,
                who: Vec::new(),
                fmt: "pct".into(),
                reads: Vec::new(),
                exact: None,
            });
            r.2.insert(format!("fact:{key}"), format!("{text}%"));
            r.2.insert(format!("fact:{key}.n"), text.into());
        }
        r.0.facts.push((key.into(), def));
        r
    }

    /// A request row at 2024, its src from its codes.
    fn row_at(table: &str, dims: &[(&str, &str)], value: f64) -> Row {
        let dims: BTreeMap<String, String> = dims
            .iter()
            .map(|(d, c)| (d.to_string(), c.to_string()))
            .collect();
        let codes: Vec<&str> = dims.values().map(String::as_str).collect();
        Row {
            src: format!("{SERIES_SRC}{table}/{}:2024:OBS_VALUE", codes.join(".")),
            table: table.into(),
            dims,
            time: "2024".into(),
            value,
        }
    }

    /// The scope phrase, as the word table gives it (the leaf reads the same key).
    fn scope() -> String {
        word_table()[SCOPE_WORD]
            .as_str()
            .expect("the word table holds the scope phrase")
            .to_string()
    }

    /// A place's name as its name row prints it.
    fn place(l: &BTreeMap<String, String>, code: &str) -> String {
        format!(
            "<tspan data-src=\"name:zh_names:iso2:{code}\">{}</tspan>",
            l[&format!("name:zh_names:iso2:{code}")]
        )
    }

    /// The note under the bars as stacked100 draws it: `lead` (the scope phrase and its comma, or nothing), then `rel` of a
    /// over b, each (place code, share fact) printed by its name row and its share in bold, the relation's and the paren's
    /// words from the word table.
    fn share_note(
        l: &BTreeMap<String, String>,
        rel: &str,
        a: (&str, &str),
        b: (&str, &str),
        lead: &str,
    ) -> String {
        let nv = |(code, key): (&str, &str)| {
            format!(
                "{} <tspan font-weight=\"700\"><tspan data-src=\"fact:{key}\">{}</tspan></tspan>",
                place(l, code),
                l[&format!("fact:{key}")]
            )
        };
        format!(
            "<!doctype html><html><body><h1>Composition</h1><svg><g data-layer=\"stacked100\"><g data-notes=\"share\">\
             <text x=\"8.0\" y=\"560.0\" data-cmp=\"{rel}\" data-a=\"fact:{}\" data-b=\"fact:{}\">{lead}{}\u{ff0c}{}\u{ff08}{}\u{ff09}</text>\
             </g></g></svg></body></html>",
            a.1,
            b.1,
            nv(a),
            relation_words("next")[0],
            nv(b)
        )
    }

    fn share_page(
        l: &BTreeMap<String, String>,
        rel: &str,
        a: (&str, &str),
        b: (&str, &str),
    ) -> String {
        share_note(l, rel, a, b, "")
    }

    fn scoped_page(
        l: &BTreeMap<String, String>,
        rel: &str,
        a: (&str, &str),
        b: (&str, &str),
    ) -> String {
        share_note(l, rel, a, b, &format!("{}\u{ff0c}", scope()))
    }

    /// The relation checks on a page over a request, and the existing number check on it (which a must-fail must pass).
    fn share_checks(
        html: &str,
        (spec, facts, ledger, rows): &ShareRequest,
    ) -> (Vec<String>, Vec<String>) {
        let mut off = check_relations(html, ledger, spec, facts, rows);
        off.extend(check_accent_named(html));
        (off, check_numbers(html, ledger, &[]))
    }

    /// Transport's rows at a place: its use (FC_TRA_E) when given, its final use (FC_E) 1000.
    fn transport_rows(geo: &str, tra: Option<f64>) -> Vec<Row> {
        let at = |bal: &str, v: f64| {
            row_at(
                "nrg_bal_c",
                &[
                    ("geo", geo),
                    ("nrg_bal", bal),
                    ("siec", "TOTAL"),
                    ("unit", "KTOE"),
                ],
                v,
            )
        };
        tra.map(|v| at("FC_TRA_E", v))
            .into_iter()
            .chain([at("FC_E", 1000.0)])
            .collect()
    }

    /// P3, a second data shape: transport's share of final energy use by place, numerator and denominator one code each on
    /// nrg_bal (not siec) and alike on siec, with their rows, over the q3 request's place names.
    fn transport() -> ShareRequest {
        let mut r = (
            Spec {
                facts: Vec::new(),
                fmts: json!({}),
                members: None,
                asked_places: None,
                basis: None,
            },
            Vec::new(),
            share_request().2,
            Vec::new(),
        );
        for (geo, tra, text) in [
            ("DE", 301.0, "30"),
            ("FR", 334.0, "33"),
            ("IT", 287.0, "29"),
        ] {
            for (k, bal) in [("tra", "FC_TRA_E"), ("fc", "FC_E")] {
                let filter = json!({"geo": geo, "nrg_bal": bal, "siec": "TOTAL"});
                r = with_fact(
                    r,
                    &format!("{k}.{geo}"),
                    json!({"op": "value", "table": "nrg_bal_c", "time": "2024", "fmt": "ktoe", "filter": filter}),
                    None,
                );
            }
            r = with_fact(
                r,
                &format!("share.tra.{geo}"),
                json!({"op": "share", "a": format!("tra.{geo}"), "b": format!("fc.{geo}")}),
                Some((tra / 1000.0, text)),
            );
            r.3.extend(transport_rows(geo, Some(tra)));
        }
        r
    }

    /// q3 with Portugal's fossil share made `share` (its gas row and its total raised alike).
    fn portugal_at(share: f64) -> ShareRequest {
        let mut r = share_request();
        let fossil: Vec<String> =
            r.0.facts
                .iter()
                .find(|(k, _)| k == "sum.fossil.PT")
                .map_or_else(
                    || {
                        r.0.facts
                            .iter()
                            .find(|(k, _)| k == "sum.fossil.PL")
                            .unwrap()
                            .1["filter"]["siec"]
                            .as_array()
                            .unwrap()
                            .iter()
                            .map(|c| c.as_str().unwrap().to_string())
                            .collect()
                    },
                    |(_, q)| {
                        q["filter"]["siec"]
                            .as_array()
                            .unwrap()
                            .iter()
                            .map(|c| c.as_str().unwrap().to_string())
                            .collect()
                    },
                );
        let at = |r: &ShareRequest, siec: &str| {
            r.3.iter()
                .position(|x| x.dims["geo"] == "PT" && x.dims["siec"] == siec)
        };
        let f: f64 =
            r.3.iter()
                .filter(|x| x.dims["geo"] == "PT" && fossil.contains(&x.dims["siec"]))
                .map(|x| x.value)
                .sum();
        let t = r.3[at(&r, "TOTAL").unwrap()].value;
        let more = (share * t - f) / (1.0 - share);
        let (g, tot) = (at(&r, "G3000").unwrap(), at(&r, "TOTAL").unwrap());
        r.3[g].value += more;
        r.3[tot].value += more;
        r
    }

    /// P1, P2 (q3's fossil and renewable sets: the rows hold 27 places, Portugal computed into both, six with a total only,
    /// so a note says the scope), P3 (a second shape, first over every place, then over one with a total only and one more
    /// computed), the sets, their codes and what the leaf is handed.
    #[test]
    fn a_share_note_holds_over_the_share_set_and_the_codes_the_rows_compute() {
        let r = share_request();
        let (spec, facts, l, rows) = &r;
        let fossil = share_family("share.fossil.PL", spec);
        let codes: std::collections::BTreeSet<&str> =
            fossil.iter().map(|(_, c)| c.as_str()).collect();
        assert_eq!((fossil.len(), codes.len()), (21, 20));
        assert!(fossil.contains(&("comp_top", "PL".to_string())));
        assert!(fossil
            .iter()
            .all(|(k, c)| *k == "comp_top" || *k == format!("share.fossil.{c}")));
        assert_eq!(share_family("comp_top", spec), fossil);
        assert_eq!(share_family("share.renewable.DK", spec).len(), 20);
        assert!(
            share_family("share.nuclear.FR", spec).is_empty(),
            "nuclear holds 12 of the 20 places shared out"
        );
        assert!(
            family("share.fossil.PL", spec).is_empty() && share_family("total.PL", spec).is_empty()
        );
        assert_eq!(
            (
                member_code("comp_top", spec),
                member_code("share.renewable.AT", spec)
            ),
            (Some("PL".into()), Some("AT".into()))
        );
        let computed = |k: &str| {
            let (set, scoped) = comparison(k, spec, rows, facts).unwrap();
            let extra: Vec<(String, i64)> = set
                .iter()
                .filter(|m| m.key.is_none())
                .map(|m| (m.code.clone().unwrap(), (m.v * 1000.0).round() as i64))
                .collect();
            (extra, scoped)
        };
        assert_eq!(
            computed("share.fossil.PL"),
            (vec![("PT".to_string(), 133)], true)
        );
        assert_eq!(
            computed("share.renewable.DK"),
            (vec![("PT".to_string(), 790)], true)
        );
        assert_eq!(
            computed("share.other.AT"),
            (Vec::new(), true),
            "Portugal's other share: no E7000 row"
        );
        assert!(comparison("share.nuclear.FR", spec, rows, facts).is_none());
        let pass = |html: String, r: &ShareRequest| {
            assert_eq!(share_checks(&html, r), (Vec::new(), Vec::new()), "{html}")
        };
        let (pl, ie) = (("PL", "share.fossil.PL"), ("IE", "share.fossil.IE"));
        // P1: Poland 68% above Ireland 52% above Greece 51%, Portugal 13% computed, data-a the share or its copy comp_top
        pass(scoped_page(l, "next", pl, ie), &r);
        pass(scoped_page(l, "next", ("PL", "comp_top"), ie), &r);
        pass(scoped_page(l, "max", pl, ie), &r);
        pass(scoped_page(l, "gt", ie, ("EL", "share.fossil.EL")), &r);
        // P2: Denmark 89% above Austria 82%, Portugal 79% computed below them, a numerator of one code
        pass(
            scoped_page(
                l,
                "next",
                ("DK", "share.renewable.DK"),
                ("AT", "share.renewable.AT"),
            ),
            &r,
        );
        let handed = comparisons(spec, rows, facts);
        assert_eq!(
            handed["share.fossil.PL"],
            json!({"first": "PL", "second": "IE", "scoped": true})
        );
        assert_eq!(handed["comp_top"], handed["share.fossil.PL"]);
        assert_eq!(
            handed["share.renewable.AT"],
            json!({"first": "DK", "second": "AT", "scoped": true})
        );
        assert!(handed.get("share.nuclear.FR").is_none() && handed.get("sum.fossil.PL").is_none());
        // P3: France 33% above Germany 30% above Italy 29%, every place of the rows in the set: no phrase
        let t = transport();
        assert_eq!(
            share_family("share.tra.FR", &t.0)
                .iter()
                .map(|(_, c)| c.as_str())
                .collect::<Vec<_>>(),
            ["DE", "FR", "IT"]
        );
        assert_eq!(
            comparison("share.tra.FR", &t.0, &t.3, &t.1).map(|(m, s)| (m.len(), s)),
            Some((3, false))
        );
        let (fr, de) = (("FR", "share.tra.FR"), ("DE", "share.tra.DE"));
        pass(share_page(&t.2, "next", fr, de), &t);
        assert!(
            !share_checks(&share_page(&t.2, "next", fr, ("IT", "share.tra.IT")), &t)
                .0
                .is_empty(),
            "P3's third"
        );
        // a place with its final use only: not computed, so the set is scoped; one with both rows is computed into it
        let mut lone = t.clone();
        lone.3.extend(transport_rows("ES", None));
        assert!(
            !share_checks(&share_page(&lone.2, "next", fr, de), &lone)
                .0
                .is_empty(),
            "P3 scoped, no phrase"
        );
        pass(scoped_page(&lone.2, "next", fr, de), &lone);
        let mut more = lone.clone();
        more.3.extend(transport_rows("PL", Some(250.0)));
        let (set, scoped) = comparison("share.tra.FR", &more.0, &more.3, &more.1).unwrap();
        assert!(
            scoped
                && set.iter().any(|m| m.key.is_none()
                    && m.code.as_deref() == Some("PL")
                    && (m.v - 0.25).abs() < 1e-12)
        );
        pass(scoped_page(&more.2, "next", fr, de), &more);
        let mut above = lone.clone();
        above.3.extend(transport_rows("PL", Some(320.0)));
        assert!(
            !share_checks(&scoped_page(&above.2, "next", fr, de), &above)
                .0
                .is_empty(),
            "P3: a computed place second"
        );
    }

    /// F6-F31 over the share set and M1-M6, M8 of the scope rule: each refused by the relation check, the number check
    /// passing it.
    #[test]
    fn a_share_note_refused_by_the_share_set_or_the_scope_rule_alone() {
        let r = share_request();
        let l = r.2.clone();
        let alone = |name: &str, html: &str, r: &ShareRequest| {
            let (new, old) = share_checks(html, r);
            assert!(
                !new.is_empty() && old.is_empty(),
                "{name}: new {new:?} numbers {old:?}"
            );
            new
        };
        let said = |name: &str, html: &str, r: &ShareRequest, why: &str| {
            let off = alone(name, html, r);
            assert!(off.iter().any(|f| f.contains(why)), "{name}: {off:?}");
        };
        let (pl, ie, el) = (
            ("PL", "share.fossil.PL"),
            ("IE", "share.fossil.IE"),
            ("EL", "share.fossil.EL"),
        );
        let page = scoped_page(&l, "next", pl, ie);
        let p = scope();
        // the scope rule
        said(
            "M1 no scope phrase over a scoped set",
            &share_page(&l, "next", pl, ie),
            &r,
            "do not say",
        );
        let cut: String = p.chars().skip(1).collect();
        said(
            "M2 the phrase cut short",
            &page.replacen(&p, &cut, 1),
            &r,
            "do not say",
        );
        let k = p.char_indices().nth(3).unwrap().0;
        said(
            "M2b the phrase split by a tspan",
            &page.replacen(&p, &format!("{}<tspan>{}</tspan>", &p[..k], &p[k..]), 1),
            &r,
            "do not say",
        );
        let outside = share_page(&l, "next", pl, ie).replacen(
            "<h1>Composition</h1>",
            &format!("<h1>{p}</h1>"),
            1,
        );
        said(
            "M2c the phrase outside the data-cmp element",
            &outside,
            &r,
            "do not say",
        );
        let wrong: String = p.chars().rev().collect();
        said(
            "M4 another scope's words",
            &page.replacen(&p, &wrong, 1),
            &r,
            "do not say",
        );
        said(
            "M5 gt over a scoped set, no phrase",
            &share_page(&l, "gt", ie, el),
            &r,
            "do not say",
        );
        let of = share_page(&l, "max", pl, ie).replacen(
            "data-cmp=\"max\"",
            "data-cmp=\"max\" data-of=\"fact:share.fossil.PL fact:share.fossil.IE\"",
            1,
        );
        said("M6 a page-given set and no phrase", &of, &r, "do not say");
        // M8: Portugal computed above Poland (70%), then between Poland and Ireland (60%): refused, the phrase said
        said(
            "M8 a computed code above data-a",
            &page,
            &portugal_at(0.70),
            "does not hold",
        );
        said(
            "M8b a computed code above data-b",
            &page,
            &portugal_at(0.60),
            "does not hold",
        );
        assert_eq!(
            comparisons(
                &portugal_at(0.70).0,
                &portugal_at(0.70).3,
                &portugal_at(0.70).1
            )["share.fossil.PL"]["first"],
            "PT"
        );
        // M9: a row of Portugal's in a second unit, under its numerator's or its denominator's codes: never summed in, the
        // comparison refused and nothing handed to the leaf
        for siec in ["G3000", "TOTAL"] {
            let mut tj = r.clone();
            let mut extra =
                tj.3.iter()
                    .find(|x| x.dims["geo"] == "PT" && x.dims["siec"] == siec)
                    .unwrap()
                    .clone();
            extra.dims.insert("unit".into(), "TJ".into());
            extra.src = extra.src.replace(".GWH.", ".TJ.");
            extra.value *= 3.6;
            tj.3.push(extra);
            assert!(
                comparison("share.fossil.PL", &tj.0, &tj.3, &tj.1).is_none(),
                "{siec}"
            );
            assert!(
                comparisons(&tj.0, &tj.3, &tj.1)
                    .get("share.fossil.PL")
                    .is_none(),
                "{siec}"
            );
            said(
                &format!("M9 a second-unit row under {siec}"),
                &page,
                &tj,
                "cannot read alike",
            );
        }
        // M10: a definition with a key the check does not apply (not_eu) while the rows hold a code to compute by it: the
        // comparison refused, not scoped out; with no such code the key is never read
        let mut keyed = transport();
        keyed
            .0
            .facts
            .iter_mut()
            .filter(|(k, _)| k.starts_with("tra."))
            .for_each(|(_, q)| q["not_eu"] = json!("geo"));
        let kpage = share_page(
            &keyed.2,
            "next",
            ("FR", "share.tra.FR"),
            ("DE", "share.tra.DE"),
        );
        assert_eq!(
            share_checks(&kpage, &keyed),
            (Vec::new(), Vec::new()),
            "no code to compute: the key is not read"
        );
        let mut more = keyed.clone();
        more.3.extend(transport_rows("PL", Some(250.0)));
        assert!(comparison("share.tra.FR", &more.0, &more.3, &more.1).is_none());
        let koff = share_checks(
            &scoped_page(
                &more.2,
                "next",
                ("FR", "share.tra.FR"),
                ("DE", "share.tra.DE"),
            ),
            &more,
        )
        .0;
        assert!(
            koff.iter().any(|f| f.contains("cannot read alike"))
                && check_numbers(
                    &scoped_page(
                        &more.2,
                        "next",
                        ("FR", "share.tra.FR"),
                        ("DE", "share.tra.DE")
                    ),
                    &more.2,
                    &[]
                )
                .is_empty(),
            "M10 {koff:?}"
        );
        // the share set
        alone(
            "F6 no comparison word",
            &page.replacen(&relation_words("next")[0], "x", 1),
            &r,
        );
        alone(
            "F7 the two entries swapped",
            &scoped_page(&l, "next", ie, pl),
            &r,
        );
        alone(
            "F8 compared with itself",
            &scoped_page(&l, "next", pl, pl),
            &r,
        );
        alone(
            "F8b compared with its copy",
            &scoped_page(&l, "next", pl, ("PL", "comp_top")),
            &r,
        );
        let mut copy = r.clone();
        copy.1
            .iter_mut()
            .filter(|f| f.key == "comp_top")
            .for_each(|f| f.v = 0.70);
        said(
            "F8c a copy of a member holding another value",
            &page,
            &copy,
            "with different values",
        );
        alone(
            "F9 no comparison marked",
            &page.replacen(" data-cmp=\"next\"", "", 1),
            &r,
        );
        alone(
            "F10 an entry it does not print",
            &page.replacen(
                "data-b=\"fact:share.fossil.IE\"",
                "data-b=\"fact:share.fossil.EL\"",
                1,
            ),
            &r,
        );
        let mut tied = r.clone();
        let v_pl = r.1.iter().find(|f| f.key == "share.fossil.PL").unwrap().v;
        tied.1
            .iter_mut()
            .filter(|f| f.key == "share.fossil.IE")
            .for_each(|f| f.v = v_pl);
        alone(
            "F22 gt where the two values tie",
            &scoped_page(&l, "gt", pl, ie),
            &tied,
        );
        alone("F23 next where the two values tie", &page, &tied);
        alone(
            "F22b gt over two values printed alike (41% and 41%)",
            &scoped_page(
                &l,
                "gt",
                ("CZ", "share.fossil.CZ"),
                ("DE", "share.fossil.DE"),
            ),
            &r,
        );
        alone(
            "F24 the note's second is the third",
            &scoped_page(&l, "next", pl, el),
            &r,
        );
        alone(
            "F25 a share of another numerator",
            &scoped_page(&l, "next", pl, ("IE", "share.renewable.IE")),
            &r,
        );
        // F25b-d: Ireland's fossil share once more, over another denominator, period or numerator code list
        let value = |filter: Value, table: &str, time: &str| json!({"op": "value", "table": table, "time": time, "fmt": "gwh", "filter": filter});
        let share = |a: &str, b: &str| json!({"op": "share", "a": a, "b": b});
        let list: Vec<Value> =
            r.0.facts
                .iter()
                .find(|(k, _)| k == "sum.fossil.IE")
                .unwrap()
                .1["filter"]["siec"]
                .as_array()
                .unwrap()
                .clone();
        let other = |r: &ShareRequest, a: Option<Value>, b: Option<Value>| {
            let mut r = r.clone();
            if let Some(a) = a {
                r = with_fact(r, "sum.fossil.IE.x", a, None);
            }
            if let Some(b) = b {
                r = with_fact(r, "total.IE.x", b, None);
            }
            let num = if r.0.facts.iter().any(|(k, _)| k == "sum.fossil.IE.x") {
                "sum.fossil.IE.x"
            } else {
                "sum.fossil.IE"
            };
            let den = if r.0.facts.iter().any(|(k, _)| k == "total.IE.x") {
                "total.IE.x"
            } else {
                "total.IE"
            };
            let r = with_fact(r, "share.fossil.IE.x", share(num, den), Some((0.5, "50")));
            assert_eq!(
                share_family("share.fossil.PL", &r.0),
                share_family("share.fossil.PL", &share_request().0)
            );
            let html = scoped_page(&r.2, "next", pl, ("IE", "share.fossil.IE.x"));
            (html, r)
        };
        let (html, x) = other(
            &r,
            None,
            Some(value(
                json!({"geo": "IE", "siec": "TOTAL"}),
                "nrg_bal_c",
                "2024",
            )),
        );
        alone("F25b another denominator", &html, &x);
        let (html, x) = other(
            &r,
            Some(value(
                json!({"geo": "IE", "siec": list.clone()}),
                "nrg_bal_peh",
                "2023",
            )),
            None,
        );
        alone("F25c another period", &html, &x);
        let reversed: Vec<Value> = list.iter().rev().cloned().collect();
        let (html, x) = other(
            &r,
            Some(value(
                json!({"geo": "IE", "siec": reversed}),
                "nrg_bal_peh",
                "2024",
            )),
            None,
        );
        alone("F25d the numerator's codes in another order", &html, &x);
        let (html, x) = other(
            &r,
            Some(value(
                json!({"geo": "IE", "siec": list[1..].to_vec()}),
                "nrg_bal_peh",
                "2024",
            )),
            None,
        );
        alone("F25d2 the numerator one code short", &html, &x);
        alone(
            "F26 the true max under another place's name",
            &page.replacen(&place(&l, "PL"), &place(&l, "IE"), 1),
            &r,
        );
        alone(
            "F26b another member's name",
            &page.replacen(&place(&l, "PL"), &place(&l, "SE"), 1),
            &r,
        );
        let of = scoped_page(&l, "max", ie, el).replacen(
            "data-cmp=\"max\"",
            "data-cmp=\"max\" data-of=\"fact:share.fossil.IE fact:share.fossil.EL\"",
            1,
        );
        alone("F27 a page-given set is not read", &of, &r);
        let cross = with_fact(
            r.clone(),
            "share.fossil.PLDE",
            share("sum.fossil.PL", "total.DE"),
            Some((0.99, "99")),
        );
        assert_eq!(
            share_family("share.fossil.PL", &cross.0),
            share_family("share.fossil.PL", &r.0)
        );
        alone(
            "F28 a cross-place share as the second",
            &scoped_page(&cross.2, "next", pl, ("DE", "share.fossil.PLDE")),
            &cross,
        );
        alone(
            "F28b a cross-place share as the max",
            &scoped_page(&cross.2, "max", ("DE", "share.fossil.PLDE"), pl),
            &cross,
        );
        alone(
            "F29 nuclear, held at 12 of the 20 places",
            &scoped_page(
                &l,
                "next",
                ("FR", "share.nuclear.FR"),
                ("SK", "share.nuclear.SK"),
            ),
            &r,
        );
        let mut one = r.clone();
        for (k, q) in
            r.0.facts
                .iter()
                .filter(|(k, _)| k.starts_with("share.fossil."))
        {
            let geo = &k["share.fossil.".len()..];
            let v = r.1.iter().find(|f| &f.key == k).unwrap().v;
            one = with_fact(
                one,
                &format!("share.one.{geo}"),
                share(q["b"].as_str().unwrap(), q["b"].as_str().unwrap()),
                Some((v, l[&format!("fact:{k}.n")].as_str())),
            );
        }
        alone(
            "F30 a share of numerator equal to its denominator",
            &scoped_page(
                &one.2,
                "next",
                ("PL", "share.one.PL"),
                ("IE", "share.one.IE"),
            ),
            &one,
        );
        // F31: shares by place and by unit at once (no rows: no scope); the same page over the one unit's shares passes
        let mut two = (
            Spec {
                facts: Vec::new(),
                fmts: json!({}),
                members: None,
                asked_places: None,
                basis: None,
            },
            Vec::new(),
            l.clone(),
            Vec::new(),
        );
        for (geo, unit, v, text) in [
            ("PL", "U1", 0.6, "60"),
            ("IE", "U1", 0.5, "50"),
            ("PL", "U2", 0.4, "40"),
            ("IE", "U2", 0.3, "30"),
        ] {
            two = with_fact(
                two,
                &format!("n.{geo}.{unit}"),
                value(
                    json!({"geo": geo, "unit": unit, "siec": ["A", "B"]}),
                    "t",
                    "2024",
                ),
                None,
            );
            two = with_fact(
                two,
                &format!("d.{geo}.{unit}"),
                value(
                    json!({"geo": geo, "unit": unit, "siec": "TOTAL"}),
                    "t",
                    "2024",
                ),
                None,
            );
            two = with_fact(
                two,
                &format!("s.{geo}.{unit}"),
                share(&format!("n.{geo}.{unit}"), &format!("d.{geo}.{unit}")),
                Some((v, text)),
            );
        }
        let gt = share_page(&two.2, "gt", ("PL", "s.PL.U1"), ("IE", "s.IE.U1"));
        alone("F31 two dimensions each give a set", &gt, &two);
        let mut u1 = two.clone();
        u1.0.facts.retain(|(k, _)| !k.ends_with("U2"));
        assert_eq!(share_checks(&gt, &u1), (Vec::new(), Vec::new()));
        // M3: a set over every code of the rows (transport) saying the scope
        let t = transport();
        said(
            "M3 the phrase over the full set",
            &scoped_page(&t.2, "next", ("FR", "share.tra.FR"), ("DE", "share.tra.DE")),
            &t,
            "its words say",
        );
    }

    /// A value family by fuel (siec) of one sector's rows: A 50, B 30, C 20, and D's rows as given (another sector's rows
    /// only, in the reviewer's fixture); fact v.<code> for A, B, C; English test names.
    fn value_family(d: &[(&str, f64)]) -> ClaimRequest {
        let mut rows: Vec<Row> = [("A", 50.0), ("B", 30.0), ("C", 20.0)]
            .iter()
            .map(|(c, v)| row_at("t", &[("nrg_bal", "N1"), ("siec", c)], *v))
            .collect();
        rows.extend(
            d.iter()
                .map(|(bal, v)| row_at("t", &[("nrg_bal", bal), ("siec", "D")], *v)),
        );
        let defs: Vec<(String, Value)> = ["A", "B", "C"].map(|c| (format!("v.{c}"), json!({"op": "value", "table": "t", "time": "2024", "fmt": "n", "filter": {"siec": c}}))).into();
        let names: [(&str, &str); 4] = [
            ("A", "Alpha"),
            ("B", "Beta"),
            ("C", "Gamma"),
            ("D", "Delta"),
        ];
        claim_request(
            "t",
            rows,
            defs,
            json!({"time": {}}),
            &[("siec", &names)],
            ("name:unit_short_zh:N", "n"),
        )
    }

    /// A value note: `lead`, then A's name and value and the max word (data-cmp max).
    fn value_note(l: &BTreeMap<String, String>, lead: &str) -> String {
        format!(
            "<!doctype html><html><body><h1>Fuels</h1><svg><g data-notes=\"v\"><text data-cmp=\"max\" data-a=\"fact:v.A.n\">{lead}{} {}\u{ff0c}{}</text></g></svg></body></html>",
            nm(l, "tspan", "siec", "A"),
            nv(l, "tspan", "v.A", ".n"),
            relation_words("max")[0]
        )
    }

    /// A claim title on A (a value fact) or on A's row, `lead` before it.
    fn value_claim(l: &BTreeMap<String, String>, a: &str, lead: &str) -> String {
        format!(
            "<!doctype html><html><body><h1>{}</h1></body></html>",
            cl(
                a,
                &format!(
                    "{lead}{}{}",
                    nm(l, "span", "siec", "A"),
                    claim_list("max")[0]
                )
            )
        )
    }

    /// P5 and M7: a value family's set and the scope rule. A code of the rows the family's definition computes is compared
    /// (above A refuses, the phrase never helps; below A passes without the phrase); a code with rows under another sector
    /// only is not computed, so the set is scoped and a statement over it says the phrase, in a note and in a claim title;
    /// a claim on a request row (its set every row) never does.
    #[test]
    fn a_value_family_is_compared_over_the_codes_its_rows_compute_and_says_its_scope() {
        let lead = format!("{}\u{ff0c}", scope());
        let checks = |html: &str, (spec, rows, facts, ledger): &ClaimRequest| {
            let mut off = check_relations(html, ledger, spec, facts, rows);
            off.extend(check_claims(html, ledger, spec, facts, rows));
            assert!(check_numbers(html, ledger, &[]).is_empty(), "{html}");
            off
        };
        let below = value_family(&[("N1", 10.0)]);
        assert_eq!(
            comparison("v.A", &below.0, &below.1, &below.2).map(|(m, s)| (m.len(), s)),
            Some((4, false))
        );
        assert_eq!(
            checks(&value_note(&below.3, ""), &below),
            Vec::<String>::new(),
            "P5 a computed code below"
        );
        assert!(
            checks(&value_note(&below.3, &lead), &below)
                .iter()
                .any(|f| f.contains("its words say")),
            "M3 the phrase over the full set"
        );
        let higher = value_family(&[("N1", 60.0)]);
        assert!(
            checks(&value_note(&higher.3, ""), &higher)
                .iter()
                .any(|f| f.contains("does not hold")),
            "P5 a computed code above"
        );
        assert!(
            checks(&value_note(&higher.3, &lead), &higher)
                .iter()
                .any(|f| f.contains("does not hold")),
            "P5 the phrase does not help"
        );
        // the reviewer's fixture: D's rows under another sector only
        let other = value_family(&[("N2", 60.0)]);
        assert_eq!(
            comparison("v.A", &other.0, &other.1, &other.2).map(|(m, s)| (m.len(), s)),
            Some((3, true))
        );
        assert!(
            checks(&value_note(&other.3, ""), &other)
                .iter()
                .any(|f| f.contains("do not say")),
            "a scoped value note, no phrase"
        );
        assert_eq!(
            checks(&value_note(&other.3, &lead), &other),
            Vec::<String>::new(),
            "a scoped value note with the phrase"
        );
        // M9b: D's rows under the family's sector and another: never summed in; the note and the claim refused
        let both = value_family(&[("N1", 10.0), ("N2", 60.0)]);
        assert!(comparison("v.A", &both.0, &both.1, &both.2).is_none());
        assert!(
            checks(&value_note(&both.3, ""), &both)
                .iter()
                .any(|f| f.contains("cannot read alike")),
            "M9b a note"
        );
        assert!(
            checks(&value_claim(&both.3, "fact:v.A", ""), &both)
                .iter()
                .any(|f| f.contains("cannot read alike")),
            "M9b a claim"
        );
        // M7: claim titles
        assert_eq!(
            checks(&value_claim(&below.3, "fact:v.A", ""), &below),
            Vec::<String>::new(),
            "a value claim over the full set"
        );
        assert!(
            checks(&value_claim(&other.3, "fact:v.A", ""), &other)
                .iter()
                .any(|f| f.contains("(C9)")),
            "M7 a scoped value claim, no phrase"
        );
        assert_eq!(
            checks(&value_claim(&other.3, "fact:v.A", &lead), &other),
            Vec::<String>::new(),
            "a scoped value claim with the phrase"
        );
        let a_row = below
            .1
            .iter()
            .find(|x| x.dims["siec"] == "A")
            .unwrap()
            .src
            .clone();
        assert_eq!(
            checks(&value_claim(&below.3, &a_row, ""), &below),
            Vec::<String>::new(),
            "a row claim"
        );
        assert!(
            checks(&value_claim(&below.3, &a_row, &lead), &below)
                .iter()
                .any(|f| f.contains("(C9)")),
            "M7 a row claim saying the scope"
        );
        // q2 (P2): every flow set over every code of its rows, no phrase
        let q2 = claim_q2();
        for k in ["from.O4000XBIO", "to.FC_OTH_HH_E"] {
            assert!(!comparison(k, &q2.0, &q2.1, &q2.2).unwrap().1, "{k}");
        }
    }

    /// The owner 11-04: a page prints its total and its comparisons still hold, because the comparison set leaves total
    /// rows out by their type (total_row), never because the total is not printed. A bar page by fuel with a TOTAL row and
    /// its total fact printed: the set is A, B, C (the family, the full set of the rows and a row claim's set alike); a
    /// note or claim on the total itself has no set; a code of another type at the total's value is still compared, and
    /// above A refuses.
    #[test]
    fn a_bar_page_prints_its_total_row_and_compares_its_parts_only() {
        let lead = "";
        let bars = |extra: (&str, f64)| -> ClaimRequest {
            let mut rows: Vec<Row> = [("A", 50.0), ("B", 30.0), ("C", 20.0)]
                .iter()
                .map(|(c, v)| row_at("t", &[("nrg_bal", "N1"), ("siec", c)], *v))
                .collect();
            rows.push(row_at(
                "t",
                &[("nrg_bal", "N1"), ("siec", extra.0)],
                extra.1,
            ));
            let defs: Vec<(String, Value)> =
                ["A", "B", "C", extra.0].map(|c| (format!("v.{c}"), json!({"op": "value", "table": "t", "time": "2024", "fmt": "n", "filter": {"siec": c}}))).into();
            let names: [(&str, &str); 4] = [
                ("A", "Alpha"),
                ("B", "Beta"),
                ("C", "Gamma"),
                (extra.0, "Whole"),
            ];
            claim_request(
                "t",
                rows,
                defs,
                json!({"time": {}}),
                &[("siec", &names)],
                ("name:unit_short_zh:N", "n"),
            )
        };
        // the total printed beside the notes, outside them
        let with_total = |html: String, l: &BTreeMap<String, String>, code: &str| {
            html.replacen(
                "</svg>",
                &format!(
                    "<text>{}</text></svg>",
                    nv(l, "tspan", &format!("v.{code}"), ".n")
                ),
                1,
            )
        };
        let checks = |html: &str, (spec, rows, facts, ledger): &ClaimRequest| {
            let mut off = check_relations(html, ledger, spec, facts, rows);
            off.extend(check_claims(html, ledger, spec, facts, rows));
            assert!(check_numbers(html, ledger, &[]).is_empty(), "{html}");
            off
        };
        let total = bars(("TOTAL", 100.0));
        assert_eq!(family("v.A", &total.0), ["v.A", "v.B", "v.C"]);
        assert!(family("v.TOTAL", &total.0).is_empty());
        assert_eq!(
            comparison("v.A", &total.0, &total.1, &total.2).map(|(m, s)| (m.len(), s)),
            Some((3, false))
        );
        assert_eq!(
            checks(
                &with_total(value_note(&total.3, lead), &total.3, "TOTAL"),
                &total
            ),
            Vec::<String>::new(),
            "the total printed, A the max of its parts"
        );
        let a_row = total
            .1
            .iter()
            .find(|x| x.dims["siec"] == "A")
            .unwrap()
            .src
            .clone();
        assert_eq!(
            row_family(&a_row, &total.1).map(|(s, v)| (s.len(), v)),
            Some((3, vec!["siec".to_string()]))
        );
        assert_eq!(
            checks(&value_claim(&total.3, &a_row, ""), &total),
            Vec::<String>::new(),
            "a row claim over the parts"
        );
        let t_row = total
            .1
            .iter()
            .find(|x| x.dims["siec"] == "TOTAL")
            .unwrap()
            .src
            .clone();
        assert!(
            row_family(&t_row, &total.1).is_none(),
            "a total row is compared with nothing"
        );
        // must fail: a note stating the total the max
        let on_total = value_note(&total.3, lead)
            .replacen("data-a=\"fact:v.A.n\"", "data-a=\"fact:v.TOTAL.n\"", 1)
            .replacen(
                &nm(&total.3, "tspan", "siec", "A"),
                &nm(&total.3, "tspan", "siec", "TOTAL"),
                1,
            )
            .replacen(
                &nv(&total.3, "tspan", "v.A", ".n"),
                &nv(&total.3, "tspan", "v.TOTAL", ".n"),
                1,
            );
        assert!(
            checks(&on_total, &total)
                .iter()
                .any(|f| f.contains("has no comparison set")),
            "a total stated the max of its parts"
        );
        // must fail: a code of no total type at the same value is a part, compared as ever
        let other = bars(("E", 100.0));
        assert_eq!(family("v.A", &other.0).len(), 4);
        assert!(
            checks(
                &with_total(value_note(&other.3, lead), &other.3, "E"),
                &other
            )
            .iter()
            .any(|f| f.contains("does not hold")),
            "E is no total row"
        );
        let a_row = other
            .1
            .iter()
            .find(|x| x.dims["siec"] == "A")
            .unwrap()
            .src
            .clone();
        assert!(
            checks(&value_claim(&other.3, &a_row, ""), &other)
                .iter()
                .any(|f| f.contains("(C4)")),
            "a row claim under E"
        );
    }

    /// The owner 11-04 on a flow page: each side's whole printed (siec TOTAL; nrg_bal FC_E, typed total in the registered
    /// parts table) is no member of its side's set, so the headline and the notes hold as before; a whole stated the max has
    /// no set; a source of no total type above the largest still refuses.
    #[test]
    fn a_flow_page_prints_each_sides_total_and_its_finding_still_holds() {
        let (mut spec, mut facts, mut ledger) = flow_request();
        let add = |spec: &mut Spec,
                   facts: &mut Vec<Fact>,
                   ledger: &mut BTreeMap<String, String>,
                   (key, dim, code, v, text): (&str, &str, &str, f64, &str)| {
            spec.facts.push((key.into(), json!({"op": "value", "table": "nrg_bal_c", "time": "2024", "fmt": "ktoe", "filter": {dim: code}})));
            facts.push(Fact {
                key: key.into(),
                op: "value".into(),
                v,
                t: None,
                n: None,
                who: Vec::new(),
                fmt: "ktoe".into(),
                reads: Vec::new(),
                exact: None,
            });
            ledger.insert(format!("fact:{key}.n"), text.into());
            ledger.insert(format!("name:zh_names:{dim}:{code}"), "Whole".into());
        };
        let totals = [
            ("from.TOTAL", "siec", "TOTAL", 177745.063, "177,745.06"),
            ("to.FC_E", "nrg_bal", "FC_E", 177745.063, "177,745.06"),
        ];
        for t in totals {
            add(&mut spec, &mut facts, &mut ledger, t);
        }
        let printed = |page: String, ledger: &BTreeMap<String, String>, keys: &[&str]| {
            let texts: String = keys
                .iter()
                .map(|k| {
                    format!(
                        "<text><tspan data-src=\"fact:{k}.n\">{}</tspan></text>",
                        ledger[&format!("fact:{k}.n")]
                    )
                })
                .collect();
            page.replacen("</g></svg>", &format!("</g>{texts}</svg>"), 1)
        };
        assert_eq!(family("from.G3000", &spec).len(), 6);
        assert_eq!(family("to.FC_TRA_E", &spec).len(), 5);
        assert!(family("from.TOTAL", &spec).is_empty() && family("to.FC_E", &spec).is_empty());
        let page = printed(flow_page(), &ledger, &["from.TOTAL", "to.FC_E"]);
        assert_eq!(
            check_relations(&page, &ledger, &spec, &facts, &[]),
            Vec::<String>::new(),
            "both wholes printed, the finding holds"
        );
        // must fail: the whole stated the max
        let on_whole = page
            .replacen(
                "data-cmp=\"max\" data-a=\"fact:from.O4000XBIO.n\"",
                "data-cmp=\"max\" data-a=\"fact:from.TOTAL.n\"",
                1,
            )
            .replacen(
                "data-src=\"fact:from.O4000XBIO.n\">60,699.06",
                "data-src=\"fact:from.TOTAL.n\">177,745.06",
                1,
            );
        assert!(check_relations(&on_whole, &ledger, &spec, &facts, &[])
            .iter()
            .any(|f| f.contains("has no comparison set")));
        // must fail: a source of no total type at the whole's value
        let (mut spec, mut facts, mut ledger) = flow_request();
        add(
            &mut spec,
            &mut facts,
            &mut ledger,
            ("from.X9999", "siec", "X9999", 177745.063, "177,745.06"),
        );
        let page = printed(flow_page(), &ledger, &["from.X9999"]);
        assert!(
            check_relations(&page, &ledger, &spec, &facts, &[])
                .iter()
                .any(|f| f.contains("does not hold")),
            "X9999 is no total row"
        );
    }

    /// B1's flow side whole summed in the request ({node}_total: a list of every code its side's facts hold, in the side's
    /// own format, printed): no member of its side's set, while the merged "other" node stays one; a list that misses one
    /// code of the side is a part like any merged node and, above the largest, refuses.
    #[test]
    fn a_flow_side_summed_whole_is_no_part_and_the_other_node_stays() {
        let (mut spec, mut facts, mut ledger) = flow_request();
        let add = |spec: &mut Spec,
                   facts: &mut Vec<Fact>,
                   ledger: &mut BTreeMap<String, String>,
                   (key, dim, codes, v, text): (&str, &str, &[&str], f64, &str)| {
            spec.facts.push((key.into(), json!({"op": "value", "table": "nrg_bal_c", "time": "2024", "fmt": "ktoe", "filter": {dim: codes}})));
            facts.push(Fact {
                key: key.into(),
                op: "value".into(),
                v,
                t: None,
                n: None,
                who: Vec::new(),
                fmt: "ktoe".into(),
                reads: Vec::new(),
                exact: None,
            });
            ledger.insert(format!("fact:{key}.n"), text.into());
        };
        let sources = [
            "O4000XBIO",
            "G3000",
            "E7000",
            "RA000",
            "H8000",
            "C0000X0350-0370",
            "C0350-0370",
            "W6100_6220",
        ];
        let uses = [
            "FC_OTH_HH_E",
            "FC_TRA_E",
            "FC_IND_E",
            "FC_OTH_CP_E",
            "FC_OTH_AF_E",
            "FC_OTH_FISH_E",
            "FC_OTH_NSP_E",
        ];
        add(
            &mut spec,
            &mut facts,
            &mut ledger,
            (
                "sankey_total.source",
                "siec",
                &sources,
                177745.063,
                "177,745.06",
            ),
        );
        add(
            &mut spec,
            &mut facts,
            &mut ledger,
            (
                "sankey_total.target",
                "nrg_bal",
                &uses,
                177745.063,
                "177,745.06",
            ),
        );
        let printed = |page: String, ledger: &BTreeMap<String, String>, keys: &[&str]| {
            let texts: String = keys
                .iter()
                .map(|k| {
                    format!(
                        "<text><tspan data-src=\"fact:{k}.n\">{}</tspan></text>",
                        ledger[&format!("fact:{k}.n")]
                    )
                })
                .collect();
            page.replacen("</g></svg>", &format!("</g>{texts}</svg>"), 1)
        };
        assert_eq!(
            family("from.G3000", &spec),
            [
                "from.E7000",
                "from.G3000",
                "from.H8000",
                "from.O4000XBIO",
                "from.RA000",
                "from_other"
            ],
            "the other node stays"
        );
        assert_eq!(family("to_other", &spec).len(), 5);
        assert!(
            family("sankey_total.source", &spec).is_empty()
                && family("sankey_total.target", &spec).is_empty()
        );
        let page = printed(
            flow_page(),
            &ledger,
            &["sankey_total.source", "sankey_total.target"],
        );
        assert_eq!(
            check_relations(&page, &ledger, &spec, &facts, &[]),
            Vec::<String>::new(),
            "both summed wholes printed, the finding holds"
        );
        let on_whole = page
            .replacen(
                "data-cmp=\"max\" data-a=\"fact:from.O4000XBIO.n\"",
                "data-cmp=\"max\" data-a=\"fact:sankey_total.source.n\"",
                1,
            )
            .replacen(
                "data-src=\"fact:from.O4000XBIO.n\">60,699.06",
                "data-src=\"fact:sankey_total.source.n\">177,745.06",
                1,
            );
        assert!(check_relations(&on_whole, &ledger, &spec, &facts, &[])
            .iter()
            .any(|f| f.contains("has no comparison set")));
        // must fail: a list missing one source (RA000) is no whole, a part above the largest
        let (mut spec, mut facts, mut ledger) = flow_request();
        let short: Vec<&str> = sources.iter().copied().filter(|c| *c != "RA000").collect();
        add(
            &mut spec,
            &mut facts,
            &mut ledger,
            (
                "sankey_most.source",
                "siec",
                &short,
                160851.329,
                "160,851.33",
            ),
        );
        assert_eq!(family("from.G3000", &spec).len(), 7);
        let page = printed(flow_page(), &ledger, &["sankey_most.source"]);
        assert!(
            check_relations(&page, &ledger, &spec, &facts, &[])
                .iter()
                .any(|f| f.contains("does not hold")),
            "a list short of the side is a part"
        );
    }

    /// The comparisons a stored request hands the leaf (run with --ignored; P5_REQUEST a request.json), as one JSON line.
    #[test]
    #[ignore]
    fn comparisons_of_a_stored_request() {
        let req: Value = serde_json::from_str(
            &std::fs::read_to_string(std::env::var("P5_REQUEST").unwrap()).unwrap(),
        )
        .unwrap();
        let spec: Spec = serde_json::from_value(req["spec"].clone()).unwrap();
        let facts: Vec<Fact> = serde_json::from_value(req["facts"].clone()).unwrap();
        let rows: Vec<Row> = req["rows"]
            .as_array()
            .into_iter()
            .flatten()
            .filter_map(|r| serde_json::from_value(r.clone()).ok())
            .collect();
        println!("COMPARISONS {}", comparisons(&spec, &rows, &facts));
    }

    // ---- claim_holds (B11): a number-free title's claim over a set the check derives; the dek's numbers at the display part

    const Q2_FUELS: [(&str, &str); 8] = [
        ("O4000XBIO", "石油"),
        ("G3000", "天然气"),
        ("E7000", "电力"),
        ("RA000", "可再生能源"),
        ("H8000", "热力"),
        ("C0000X0350-0370", "固体燃料"),
        ("C0350-0370", "人造气"),
        ("W6100_6220", "不可再生废物"),
    ];
    const Q2_SECTORS: [(&str, &str); 7] = [
        ("FC_IND_E", "工业"),
        ("FC_TRA_E", "交通运输"),
        ("FC_OTH_CP_E", "商业公服"),
        ("FC_OTH_HH_E", "家庭"),
        ("FC_OTH_AF_E", "农林业"),
        ("FC_OTH_FISH_E", "渔业"),
        ("FC_OTH_NSP_E", "其他未列明"),
    ];

    /// A claim request: its spec, rows, the facts next_facts computes from them, and the ledger leaf_ledger writes (the
    /// display part with it) with the name rows.
    type ClaimRequest = (Spec, Vec<Row>, Vec<Fact>, BTreeMap<String, String>);

    fn claim_request(
        table: &str,
        rows: Vec<Row>,
        defs: Vec<(String, Value)>,
        fmts: Value,
        names: &[(&str, &[(&str, &str)])],
        unit: (&str, &str),
    ) -> ClaimRequest {
        let spec = Spec {
            facts: defs,
            fmts,
            members: None,
            asked_places: None,
            basis: None,
        };
        let facts = crate::next_facts::compute(&spec, &rows).unwrap();
        let mut ledger = crate::next_facts::leaf_ledger(&spec, &rows, &facts).unwrap();
        for (dim, list) in names {
            ledger.extend(
                list.iter()
                    .map(|(c, n)| (format!("name:zh_names:{dim}:{c}"), n.to_string())),
            );
        }
        ledger.insert(unit.0.into(), unit.1.into());
        assert!(rows.iter().all(|r| r.table == table));
        (spec, rows, facts, ledger)
    }

    /// q2's flow request (Eurostat nrg_bal_s, DE 2024, KTOE: the data_prepare fixture's rows of each fuel to each sector),
    /// its node facts with a merged node per side, the format of two places the run gives it.
    fn claim_q2() -> ClaimRequest {
        claim_q2_with(0.0)
    }

    /// q2 with `more` added to gas to households (its row read so; every fact and entry computed from the rows again).
    fn claim_q2_with(more: f64) -> ClaimRequest {
        let fixture = include_str!("../scripts/fixtures/data_prepare/nrg_bal_s_DE_2024.tsv");
        let rows: Vec<Row> = fixture
            .lines()
            .filter(|l| !l.starts_with('#'))
            .skip(1)
            .filter_map(|l| {
                let f: Vec<&str> = l.split('\t').collect();
                (Q2_SECTORS.iter().any(|(c, _)| *c == f[0])
                    && Q2_FUELS.iter().any(|(c, _)| *c == f[1]))
                .then(|| Row {
                    src: format!(
                        "series:nrg_bal_s/A.{}.{}.KTOE.DE:2024:OBS_VALUE",
                        f[0], f[1]
                    ),
                    table: "nrg_bal_s".into(),
                    dims: [
                        ("freq", "A"),
                        ("nrg_bal", f[0]),
                        ("siec", f[1]),
                        ("unit", "KTOE"),
                        ("geo", "DE"),
                    ]
                    .map(|(d, c)| (d.to_string(), c.to_string()))
                    .into(),
                    time: "2024".into(),
                    value: f[2].parse::<f64>().unwrap()
                        + if (f[0], f[1]) == ("FC_OTH_HH_E", "G3000") {
                            more
                        } else {
                            0.0
                        },
                })
            })
            .collect();
        let q = |dim: &str, code: Value| json!({"op": "value", "table": "nrg_bal_s", "time": "2024", "fmt": "ktoe", "filter": {dim: code}});
        let mut defs: Vec<(String, Value)> = ["E7000", "G3000", "H8000", "O4000XBIO", "RA000"]
            .map(|c| (format!("from.{c}"), q("siec", json!(c))))
            .into();
        defs.push((
            "from_other".into(),
            q(
                "siec",
                json!(["C0000X0350-0370", "C0350-0370", "W6100_6220"]),
            ),
        ));
        defs.extend(
            ["FC_IND_E", "FC_OTH_CP_E", "FC_OTH_HH_E", "FC_TRA_E"]
                .map(|c| (format!("to.{c}"), q("nrg_bal", json!(c)))),
        );
        defs.push((
            "to_other".into(),
            q(
                "nrg_bal",
                json!(["FC_OTH_AF_E", "FC_OTH_FISH_E", "FC_OTH_NSP_E"]),
            ),
        ));
        let fmts = json!({"ktoe": {"dec": 2, "scale": 1, "suffix": " 千吨油当量"}, "time": {}});
        claim_request(
            "nrg_bal_s",
            rows,
            defs,
            fmts,
            &[("siec", &Q2_FUELS), ("nrg_bal", &Q2_SECTORS)],
            ("name:unit_short_zh:KTOE", "千吨油当量"),
        )
    }

    /// Another data shape (test-only numbers): fuel groups to three countries, GWH in whole numbers (no display part), no
    /// merged node.
    fn claim_gen() -> ClaimRequest {
        let cells = [
            ("fossil", "DE", 200000.0),
            ("fossil", "FR", 40000.0),
            ("fossil", "ES", 60000.0),
            ("nuclear", "DE", 0.0),
            ("nuclear", "FR", 320000.0),
            ("nuclear", "ES", 50000.0),
            ("renewable", "DE", 280000.0),
            ("renewable", "FR", 140000.0),
            ("renewable", "ES", 160000.0),
            ("other", "DE", 20000.0),
            ("other", "FR", 10000.0),
            ("other", "ES", 8000.0),
        ];
        let rows = cells
            .map(|(g, c, v)| Row {
                src: format!("series:gen/{g}.{c}:2024:OBS_VALUE"),
                table: "gen".into(),
                dims: [("siec_group", g), ("geo", c)]
                    .map(|(d, c)| (d.to_string(), c.to_string()))
                    .into(),
                time: "2024".into(),
                value: v,
            })
            .into();
        let q = |dim: &str, code: &str| json!({"op": "value", "table": "gen", "time": "2024", "fmt": "gwh", "filter": {dim: code}});
        let groups = [
            ("fossil", "化石能源"),
            ("nuclear", "核能"),
            ("renewable", "可再生能源"),
            ("other", "其他能源"),
        ];
        let geos = [("DE", "德国"), ("FR", "法国"), ("ES", "西班牙")];
        let defs = groups
            .iter()
            .map(|(g, _)| (format!("n.{g}"), q("siec_group", g)))
            .chain(geos.iter().map(|(c, _)| (format!("n.{c}"), q("geo", c))))
            .collect();
        let fmts = json!({"gwh": {"dec": 0, "scale": 1, "suffix": " 吉瓦时"}, "time": {}});
        claim_request(
            "gen",
            rows,
            defs,
            fmts,
            &[("siec_group", &groups), ("iso2", &geos)],
            ("name:unit_short_zh:GWH", "吉瓦时"),
        )
    }

    /// The two largest nodes of each side and the unit of a flow page, as (name dim, code, fact key).
    struct Sides {
        a: [(&'static str, &'static str, &'static str); 2],
        b: [(&'static str, &'static str, &'static str); 2],
        unit: &'static str,
    }

    const Q2_SIDES: Sides = Sides {
        a: [
            ("siec", "O4000XBIO", "from.O4000XBIO"),
            ("siec", "G3000", "from.G3000"),
        ],
        b: [
            ("nrg_bal", "FC_OTH_HH_E", "to.FC_OTH_HH_E"),
            ("nrg_bal", "FC_TRA_E", "to.FC_TRA_E"),
        ],
        unit: "name:unit_short_zh:KTOE",
    };
    const GEN_SIDES: Sides = Sides {
        a: [
            ("siec_group", "renewable", "n.renewable"),
            ("siec_group", "nuclear", "n.nuclear"),
        ],
        b: [("iso2", "FR", "n.FR"), ("iso2", "DE", "n.DE")],
        unit: "name:unit_short_zh:GWH",
    };

    /// A name as the leaf marks it by its name row (`tag` span or tspan).
    fn nm(l: &BTreeMap<String, String>, tag: &str, dim: &str, code: &str) -> String {
        let src = format!("name:zh_names:{dim}:{code}");
        format!("<{tag} data-src=\"{src}\">{}</{tag}>", l[&src])
    }

    /// A fact's number at `part` (".r", ".n"), bold, as the leaf prints it.
    fn nv(l: &BTreeMap<String, String>, tag: &str, key: &str, part: &str) -> String {
        let src = format!("fact:{key}{part}");
        let (b, e) = if tag == "span" {
            ("<b class=\"n\">", "</b>")
        } else {
            ("<tspan font-weight=\"700\">", "</tspan>")
        };
        format!("{b}<{tag} data-src=\"{src}\">{}</{tag}>{e}", l[&src])
    }

    /// The flow page as the B11 leaf draws it: `h1` (a claim span, or None: the finding's headline at `part`), the dek (with
    /// a claim: the finding with its second, at `part`; else words), the accent on the first source, a note per side.
    fn claim_page(
        l: &BTreeMap<String, String>,
        s: &Sides,
        part: &str,
        h1: Option<String>,
        kicker: &str,
    ) -> String {
        let above = relation_words("next")[0].clone();
        let unit = format!("<span data-src=\"{}\">{}</span>", s.unit, l[s.unit]);
        let [(da, ca, ka), (db, cb, kb)] = s.a;
        let head = format!(
            "{} {} {unit}\u{ff0c}{above}",
            nm(l, "span", da, ca),
            nv(l, "span", ka, part)
        );
        let (h1, dek) = match h1 {
            Some(claim) => (
                claim,
                format!(
                    "<span data-cmp=\"next\" data-a=\"fact:{ka}{part}\" data-b=\"fact:{kb}{part}\">{head}\u{ff08}{} {}\u{ff09}</span>",
                    nm(l, "span", db, cb),
                    nv(l, "span", kb, part)
                ),
            ),
            None => (format!("<span data-cmp=\"max\" data-a=\"fact:{ka}{part}\">{head}</span>"), "words of the text step".to_string()),
        };
        let note = |side: &[(&str, &str, &str); 2]| {
            let [(d1, c1, k1), (d2, c2, k2)] = *side;
            format!(
                "<text x=\"1\" y=\"546.0\" data-cmp=\"next\" data-a=\"fact:{k1}{part}\" data-b=\"fact:{k2}{part}\">{} {}\u{ff0c}{above}\u{ff08}{} {}\u{ff09}</text>",
                nm(l, "tspan", d1, c1),
                nv(l, "tspan", k1, part),
                nm(l, "tspan", d2, c2),
                nv(l, "tspan", k2, part)
            )
        };
        format!(
            "<!doctype html><html><body><header class=\"hh wide\"><div><div class=\"kicker\">{kicker}</div><h1>{h1}</h1><p class=\"dek\">{dek}</p></div></header>\
             <svg><g data-layer=\"sankey\"><rect x=\"1\" y=\"54\" width=\"14\" height=\"140\" fill=\"var(--accent)\" data-code=\"{ca}\"/>\
             <rect x=\"1\" y=\"204\" width=\"14\" height=\"103\" fill=\"var(--t-sec)\" data-code=\"{cb}\"/>\
             <g data-notes=\"finding\">{}{}</g></g></svg><script>{READY_JS}</script></body></html>",
            note(&s.a),
            note(&s.b)
        )
    }

    /// A claim h1's span.
    fn cl(a: &str, inner: &str) -> String {
        format!("<span data-claim=\"max\" data-a=\"{a}\">{inner}</span>")
    }

    /// Every check a leaf page meets (check_leaf_page's, but the placeholders and months), each with its findings.
    fn all_checks(
        html: &str,
        (spec, rows, facts, ledger): &ClaimRequest,
    ) -> BTreeMap<&'static str, Vec<String>> {
        BTreeMap::from([
            ("numbers", check_numbers(html, ledger, &[])),
            (
                "recheck",
                crate::next_facts::recheck(ledger, spec, rows, facts),
            ),
            (
                "relations",
                check_relations(html, ledger, spec, facts, rows),
            ),
            ("claims", check_claims(html, ledger, spec, facts, rows)),
            ("accent", check_accent_named(html)),
        ])
    }

    /// The request with no display part in its ledger (a core before B11).
    fn without_display((spec, rows, facts, ledger): &ClaimRequest) -> ClaimRequest {
        let ledger = ledger
            .iter()
            .filter(|(k, _)| !(k.starts_with("fact:") && k.ends_with(".r")))
            .map(|(k, v)| (k.clone(), v.clone()))
            .collect();
        (spec.clone(), rows.clone(), facts.clone(), ledger)
    }

    /// The seven pages of the B11 prototype, each as the B11 leaf draws it (display part; a claim h1 where its title holds
    /// one) and as today's leaf draws it (no display part, the finding's headline): 14 pages, every check passes.
    fn claim_cases() -> Vec<(&'static str, &'static str, Option<String>, &'static str)> {
        let (q, g) = (claim_q2().3, claim_gen().3);
        let oil = nm(&q, "span", "siec", "O4000XBIO");
        vec![
            ("q2-opus", "q2", None, "德国能源：石油产品最大一股流向交通"),
            ("q2-sonnet", "q2", None, "德国能源从来源流向各部门"),
            (
                "q2-node",
                "q2",
                Some(cl(
                    "fact:from.O4000XBIO",
                    &format!("{oil}是德国最大的能源来源"),
                )),
                "德国能源从来源到各部门",
            ),
            (
                "q2-flow",
                "q2",
                Some(cl(
                    "series:nrg_bal_s/A.FC_TRA_E.O4000XBIO.KTOE.DE:2024:OBS_VALUE",
                    &format!(
                        "{oil}流向{}是最大的一股能源流",
                        nm(&q, "span", "nrg_bal", "FC_TRA_E")
                    ),
                )),
                "德国能源从来源到各部门",
            ),
            (
                "q2-dest",
                "q2",
                Some(cl(
                    "fact:to.FC_OTH_HH_E",
                    &format!(
                        "{}是德国用能最多的部门",
                        nm(&q, "span", "nrg_bal", "FC_OTH_HH_E")
                    ),
                )),
                "德国能源从来源到各部门",
            ),
            (
                "gen-node",
                "gen",
                Some(cl(
                    "fact:n.renewable",
                    &format!(
                        "{}是发电大国最大的电源",
                        nm(&g, "span", "siec_group", "renewable")
                    ),
                )),
                "发电流向",
            ),
            ("gen-label", "gen", None, "欧盟发电大国的能源构成"),
        ]
    }

    fn proto_page(case: &str) -> (String, ClaimRequest) {
        let (_, shape, h1, kicker) = claim_cases().into_iter().find(|c| c.0 == case).unwrap();
        let (req, sides, part) = if shape == "q2" {
            (claim_q2(), &Q2_SIDES, ".r")
        } else {
            (claim_gen(), &GEN_SIDES, ".n")
        };
        (claim_page(&req.3, sides, part, h1, kicker), req)
    }

    #[test]
    fn claim_pages_pass_every_check_as_the_b11_leaf_and_as_todays_leaf_draw_them() {
        let mut passed = 0;
        for (case, shape, h1, kicker) in claim_cases() {
            let (req, sides) = if shape == "q2" {
                (claim_q2(), &Q2_SIDES)
            } else {
                (claim_gen(), &GEN_SIDES)
            };
            let part = if shape == "q2" { ".r" } else { ".n" };
            let proto = claim_page(&req.3, sides, part, h1.clone(), kicker);
            assert_eq!(proto.contains("data-claim="), h1.is_some(), "{case}");
            let base_req = without_display(&req);
            let base = claim_page(&base_req.3, sides, ".n", None, kicker);
            for (which, html, r) in [("proto", &proto, &req), ("base", &base, &base_req)] {
                let hits: Vec<_> = all_checks(html, r)
                    .into_iter()
                    .filter(|(_, v)| !v.is_empty())
                    .collect();
                assert!(hits.is_empty(), "{case} {which}: {hits:?}");
                passed += 1;
            }
        }
        assert_eq!(passed, 14);
        // the display part is in the q2 ledger (two places held, three significant digits shown), not in gen's (no places)
        let (q, g) = (claim_q2().3, claim_gen().3);
        assert_eq!(
            (
                q["fact:from.O4000XBIO.n"].as_str(),
                q["fact:from.O4000XBIO.r"].as_str()
            ),
            ("60,699.06", "60,699")
        );
        assert_eq!(q["fact:from.G3000.r"], "45,028");
        assert!(!g.keys().any(|k| k.ends_with(".r")));
        let spec = claim_q2().0;
        assert_eq!(fact_key("fact:from.G3000.r", &spec), Some("from.G3000"));
    }

    /// The 27 must-fail tampers of the B11 prototype. A tamper marked `new` passes every check a page met before B11
    /// (numbers, recheck, relations; the accent's scope was an h1 with data-cmp) and only check_claims refuses it; the rest
    /// are refused by the check named.
    #[test]
    fn claim_tampers_are_refused_and_the_claim_ones_by_check_claims_alone() {
        let (node, req) = proto_page("q2-node");
        let (flow, _) = proto_page("q2-flow");
        let (gen, greq) = proto_page("gen-node");
        let l = &req.3;
        let h1 = |html: &str| {
            html[html.find("<h1>").unwrap()..html.find("</h1>").unwrap() + 5].to_string()
        };
        let with_h1 =
            |html: &str, inner: &str| html.replacen(&h1(html), &format!("<h1>{inner}</h1>"), 1);
        let n = |dim: &str, code: &str| nm(l, "span", dim, code);
        let (oil, gas, hh, ind, heat) = (
            n("siec", "O4000XBIO"),
            n("siec", "G3000"),
            n("nrg_bal", "FC_OTH_HH_E"),
            n("nrg_bal", "FC_IND_E"),
            n("siec", "H8000"),
        );
        let oil_k = "fact:from.O4000XBIO";
        let node_h1 = |inner: String| with_h1(&node, &cl(oil_k, &inner));
        let row = |bal: &str, siec: &str| {
            format!("series:nrg_bal_s/A.{bal}.{siec}.KTOE.DE:2024:OBS_VALUE")
        };
        let g45 = "<span data-src=\"fact:from.G3000.r\">45,028</span>";
        let bent = |key: &str, text: &str| {
            let mut r = req.clone();
            r.3.insert(key.into(), text.into());
            r
        };
        let alike = claim_q2_with(15670.5);
        let alike_page = |part: &str| {
            claim_page(
                &alike.3,
                &Q2_SIDES,
                part,
                Some(cl(oil_k, &format!("{oil}是德国最大的能源来源"))),
                "kicker",
            )
        };
        // (id, page, request, refused by: "new" check_claims alone, or the one check named)
        let cases: Vec<(&str, String, ClaimRequest, &str)> = vec![
            ("F1 a digit in the title", node_h1(format!("{oil}是德国2024年最大的能源来源")), req.clone(), "numbers"),
            ("F1b a number entry in the title", node_h1(format!("{oil}是最大的能源来源，达<span data-src=\"fact:from.O4000XBIO.r\">60,699</span>")), req.clone(), "new"),
            ("F2 a non-subject in plain words", node_h1(format!("{oil}和天然气是最大的能源来源")), req.clone(), "new"),
            ("F2b a non-subject by its row", node_h1(format!("{oil}领先{gas}，是最大的能源来源")), req.clone(), "new"),
            ("F2c a non-subject by two characters", node_h1(format!("{oil}是交通最大的能源来源")), req.clone(), "new"),
            ("F2d the subject in plain words only", node_h1("石油是德国最大的能源来源".into()), req.clone(), "new"),
            ("F3 false: gas the largest source", with_h1(&node, &cl("fact:from.G3000", &format!("{gas}是德国最大的能源来源"))), req.clone(), "new"),
            ("F3b false: industry the largest user", with_h1(&node, &cl("fact:to.FC_IND_E", &format!("{ind}是德国用能最多的部门"))), req.clone(), "new"),
            ("F3c false: oil to households the largest flow", with_h1(&flow, &cl(&row("FC_OTH_HH_E", "O4000XBIO"), &format!("{oil}流向{hh}是最大的一股能源流"))), req.clone(), "new"),
            ("F4 the wrong set: households' column", with_h1(&flow, &cl(&row("FC_OTH_HH_E", "G3000"), &format!("{gas}流向{hh}是最大的一股能源流"))), req.clone(), "new"),
            (
                "F4b a page-given set is not read",
                with_h1(&node, &format!("<span data-claim=\"max\" data-a=\"fact:from.G3000\" data-of=\"fact:from.G3000 fact:from.E7000\" data-scope=\"side\">{gas}是最大的能源来源</span>")),
                req.clone(),
                "new",
            ),
            ("F4c the merged node", with_h1(&node, &cl("fact:from_other", "其他来源是最大的能源来源")), req.clone(), "new"),
            ("F4d another side's name over oil's fact", node_h1(format!("{hh}是最大的能源来源")), req.clone(), "new"),
            ("F5 a dek number not in the ledger", node.replacen(g45, "<span data-src=\"fact:from.G3000.r0\">45,028</span>", 1), req.clone(), "numbers"),
            ("F5b a dek number changed", node.replacen(g45, "<span data-src=\"fact:from.G3000.r\">46,028</span>", 1), req.clone(), "numbers"),
            ("F5c a dek number unmarked", node.replacen(g45, "45,028", 1), req.clone(), "numbers"),
            (
                "F5d the display part made up (printed as entered)",
                // the dek's span and the note's tspan alike
                node.replace("data-src=\"fact:from.G3000.r\">45,028<", "data-src=\"fact:from.G3000.r\">45,000<"),
                bent("fact:from.G3000.r", "45,000"),
                "recheck",
            ),
            // gas 15,670.5 higher on one row: 60,698.74 below oil's 60,699.06, both 60,699 at the display part the page prints
            ("F5e two numbers alike at the display part", alike_page(".r"), alike.clone(), "relations"),
            ("F6 no max word", node_h1(format!("{oil}是德国的主要能源来源")), req.clone(), "new"),
            ("F7 a negation", node_h1(format!("{oil}不是德国最大的能源来源")), req.clone(), "new"),
            ("F7b a trend", node_h1(format!("{oil}是最大的能源来源，但在下降")), req.clone(), "new"),
            ("F7c second place", node_h1(format!("{oil}是第二大的能源来源，仅次于最大的一种")), req.clone(), "new"),
            ("F8 the claim is not the whole h1", with_h1(&node, &format!("据估计 {}", cl(oil_k, &format!("{oil}是最大的能源来源")))), req.clone(), "new"),
            ("F9 a relation other than max", with_h1(&node, &format!("<span data-claim=\"min\" data-a=\"fact:from.H8000\">{heat}是最大的来源</span>")), req.clone(), "new"),
            (
                "F10 the accent on a code the claim h1 and the dek do not name",
                node.replacen("fill=\"var(--accent)\" data-code=\"O4000XBIO\"", "fill=\"var(--accent)\" data-code=\"FC_TRA_E\"", 1),
                req.clone(),
                "accent",
            ),
            (
                "F11 gen: false, fossil the largest",
                with_h1(&gen, &cl("fact:n.fossil", &format!("{}是发电大国最大的电源", nm(&greq.3, "span", "siec_group", "fossil")))),
                greq.clone(),
                "new",
            ),
            (
                "F12 gen: a country in plain words under a fuel's claim",
                with_h1(&gen, &cl("fact:n.renewable", &format!("{}是德国最大的电源", nm(&greq.3, "span", "siec_group", "renewable")))),
                greq.clone(),
                "new",
            ),
        ];
        assert_eq!(cases.len(), 27);
        for (id, html, r, by) in &cases {
            let got = all_checks(html, r);
            let hit = |k: &str| !got[k].is_empty();
            match *by {
                // before B11: no digit, number entry, recomputed entry or relation refuses it (the accent's scope then: an
                // h1 with data-cmp, which these h1s have none of); check_claims does
                "new" => {
                    assert!(
                        !hit("numbers") && !hit("recheck") && !hit("relations"),
                        "{id}: an existing check refuses it: {got:?}"
                    );
                    assert!(hit("claims"), "{id}: check_claims passed it");
                }
                check => assert!(hit(check), "{id}: {check} passed it: {got:?}"),
            }
        }
        // F5d, F5e and F10 are each caught by the B11 change alone: the display part's recheck arm, the comparison at the
        // printed part, the accent's scope widened to a claim h1
        let f = |id: &str| cases.iter().find(|c| c.0.starts_with(id)).unwrap();
        let (_, html, r, _) = f("F5d");
        assert!(check_numbers(html, &r.3, &[]).is_empty());
        let (_, html, r, _) = f("F5e");
        assert_eq!(
            (
                alike.3["fact:from.G3000.n"].as_str(),
                alike.3["fact:from.G3000.r"].as_str()
            ),
            ("60,698.74", "60,699")
        );
        let others: Vec<_> = all_checks(html, r)
            .into_iter()
            .filter(|(k, v)| *k != "relations" && !v.is_empty())
            .collect();
        assert!(others.is_empty(), "F5e: {others:?}");
        // the same page printing .n holds (the values and their .n texts differ): what refuses is the comparison at the part
        // the page prints
        assert_eq!(
            check_relations(&alike_page(".n"), &alike.3, &alike.0, &alike.2, &alike.1),
            Vec::<String>::new()
        );
        let (_, html, _, _) = f("F10");
        assert!(
            !h1(html).contains("data-cmp=")
                && check_claims(html, &req.3, &req.0, &req.2, &req.1).is_empty()
        );
    }

    /// CLAIM_WORDS goes to the leaf as three lists; the check reads max and off, the verb list is the leaf's alone.
    #[test]
    fn claim_words_go_to_the_leaf_as_three_lists() {
        let w = claim_words();
        assert_eq!(
            w.as_object().unwrap().keys().collect::<Vec<_>>(),
            ["max", "off", "verb"]
        );
        assert!(
            w["max"].as_array().unwrap().iter().any(|x| x == "最大")
                && w["off"].as_array().unwrap().iter().any(|x| x == "不")
        );
        let (node, req) = proto_page("q2-node");
        let title =
            "<span data-src=\"name:zh_names:siec:O4000XBIO\">石油</span>是德国最大的能源来源";
        assert!(node.contains(title));
        // no verb of a conclusion: the check does not read the verb list (the leaf does, and falls back before it)
        let no_verb = node.replacen(
            title,
            "<span data-src=\"name:zh_names:siec:O4000XBIO\">石油</span>最大",
            1,
        );
        assert_eq!(
            check_claims(&no_verb, &req.3, &req.0, &req.2, &req.1),
            Vec::<String>::new()
        );
    }

    // ---- the check registry (owner 11-02): no check outside a registered kind

    /// The source with the insides of comments, string and char literals blanked (lengths kept), so a brace or a `fn` in
    /// them is not read.
    fn code_only(src: &str) -> String {
        let b = src.as_bytes();
        let (mut out, mut i) = (Vec::with_capacity(b.len()), 0);
        let blank = |out: &mut Vec<u8>, s: &[u8]| {
            out.extend(s.iter().map(|c| if *c == b'\n' { b'\n' } else { b' ' }))
        };
        // a string keeps its quotes, so a literal is seen (`self.err("...")` against `.err()`)
        let quoted = |out: &mut Vec<u8>, s: &[u8]| {
            let at = out.len();
            blank(out, s);
            if s.len() >= 2 {
                let last = out.len() - 1;
                (out[at], out[last]) = (b'"', b'"');
            }
        };
        while i < b.len() {
            let ident_before = i > 0 && (b[i - 1].is_ascii_alphanumeric() || b[i - 1] == b'_');
            if b[i..].starts_with(b"//") {
                let j = b[i..]
                    .iter()
                    .position(|c| *c == b'\n')
                    .map_or(b.len(), |p| i + p);
                blank(&mut out, &b[i..j]);
                i = j;
            } else if b[i..].starts_with(b"/*") {
                let j = src[i + 2..].find("*/").map_or(b.len(), |p| i + 2 + p + 2);
                blank(&mut out, &b[i..j]);
                i = j;
            } else if b[i] == b'r'
                && !ident_before
                && b[i + 1..]
                    .iter()
                    .position(|c| *c != b'#')
                    .is_some_and(|p| b[i + 1 + p] == b'"')
            {
                let hashes = b[i + 1..].iter().take_while(|c| **c == b'#').count();
                let open = i + 1 + hashes + 1;
                let close = format!("\"{}", "#".repeat(hashes));
                let j = src[open..]
                    .find(&close)
                    .map_or(b.len(), |p| open + p + close.len());
                quoted(&mut out, &b[i..j]);
                i = j;
            } else if b[i] == b'"' {
                let mut j = i + 1;
                while j < b.len() && b[j] != b'"' {
                    j += if b[j] == b'\\' { 2 } else { 1 };
                }
                quoted(&mut out, &b[i..(j + 1).min(b.len())]);
                i = j + 1;
            } else if b[i] == b'\''
                && (b.get(i + 1) == Some(&b'\\') || src[i + 1..].chars().nth(1) == Some('\''))
            {
                let j = src[i + 1..].find('\'').map_or(b.len(), |p| {
                    let p = if b[i + 1] == b'\\' && b[i + 2] == b'\'' {
                        p + 1
                    } else {
                        p
                    };
                    i + 1 + p + 1
                });
                blank(&mut out, &b[i..j]);
                i = j;
            } else {
                out.push(b[i]);
                i += 1;
            }
        }
        String::from_utf8(out).unwrap()
    }

    /// The names of the non-test fns of a source: every `fn` outside an item marked #[cfg(test)] (that item skipped to its
    /// closing brace, or its `;`).
    fn non_test_fns(src: &str) -> Vec<String> {
        let c = code_only(src);
        let (b, mut out, mut i) = (c.as_bytes(), Vec::new(), 0);
        while i < b.len() {
            if c[i..].starts_with("#[cfg(test)]") {
                let mut depth = 0;
                while i < b.len() {
                    match b[i] {
                        b';' if depth == 0 => break,
                        b'{' => depth += 1,
                        b'}' => {
                            depth -= 1;
                            if depth == 0 {
                                break;
                            }
                        }
                        _ => {}
                    }
                    i += 1;
                }
            } else if c[i..].starts_with("fn ")
                && (i == 0 || !(b[i - 1].is_ascii_alphanumeric() || b[i - 1] == b'_'))
            {
                let name: String = c[i + 3..]
                    .trim_start()
                    .chars()
                    .take_while(|ch| ch.is_alphanumeric() || *ch == '_')
                    .collect();
                out.push(name);
            }
            i += 1;
        }
        out
    }

    /// The rule names next_tree_gen.rs leaf_stops implements: its match arms `"name" => ...` (not the `_` arm).
    /// The rule names a next_tree_gen.rs fn implements: its match arms `"name" =>` or `Some("name") =>`, and the rules it
    /// reads by `g("rule").s() == Some("name")` (not the `_` arm). scripts/reuse_rate.py reads them alike.
    fn rules_of(gen: &str, name: &str) -> Vec<String> {
        let body = &gen[gen
            .find(&format!("\nfn {name}("))
            .unwrap_or_else(|| panic!("next_tree_gen.rs has fn {name}"))..];
        let body = &body[..body[1..].find("\nfn ").map_or(body.len(), |p| p + 1)];
        let quoted = |s: &str| {
            s.strip_prefix('"')
                .and_then(|s| s.split_once('"'))
                .map(|(n, rest)| (n.to_string(), rest.to_string()))
        };
        let mut out = Vec::new();
        for l in body.lines().map(str::trim) {
            let arm = l.strip_prefix("Some(").unwrap_or(l);
            if let Some((n, rest)) = quoted(arm) {
                if rest.trim_start_matches(')').trim_start().starts_with("=>") {
                    out.push(n);
                }
            }
            for (i, _) in l.match_indices("g(\"rule\").s() == Some(") {
                out.extend(quoted(&l[i + "g(\"rule\").s() == Some(".len()..]).map(|(n, _)| n));
            }
        }
        out
    }

    /// The `rule` of every entry of a `stops` list, anywhere in the bindings.
    fn stop_rules(v: &Value) -> Vec<&str> {
        match v {
            Value::Object(m) => m
                .iter()
                .flat_map(|(k, x)| match (k.as_str(), x) {
                    ("stops", Value::Array(a)) => {
                        a.iter().filter_map(|s| s["rule"].as_str()).collect()
                    }
                    _ => stop_rules(x),
                })
                .collect(),
            Value::Array(a) => a.iter().flat_map(stop_rules).collect(),
            _ => Vec::new(),
        }
    }

    /// Whether a line of a fn's code (code_only) refuses in its own words: `Err(` of anything but a bare name passed on,
    /// a `Halt::Stop(` or `Halt::Bad(` built, an `.ok_or(` of anything but a bare name, an `.ok_or_else(`, an `.err(` of
    /// a literal or a format! (`self.err("...")`; `.err()` is Result::err), a `.map_err(` whose closure words a message,
    /// a `Rejected {` built or a reason pushed into a `rejected` list. A match pattern before `=>` is read as no refusal,
    /// and `?` passing an error on is none. scripts/reuse_rate.py refuses() reads it alike.
    fn refuses(line: &str) -> bool {
        let line = line.split_once("=>").map_or(line, |(_, r)| r);
        let b = line.as_bytes();
        let after = |pat: &'static str| {
            line.match_indices(pat)
                .filter(move |(i, _)| {
                    pat.starts_with('.')
                        || *i == 0
                        || !(b[i - 1].is_ascii_alphanumeric() || b[i - 1] == b'_')
                })
                .map(move |(i, _)| &line[i + pat.len()..])
        };
        let passes_on = |rest: &str| {
            let r = rest.trim_start();
            let n = r
                .chars()
                .take_while(|c| c.is_alphanumeric() || *c == '_')
                .count();
            n > 0 && r[n..].trim_start().starts_with(')')
        };
        let message = |r: &str| r.starts_with('"') || r.starts_with("format!(");
        // the argument of a call opened just before `rest`, to its closing bracket
        let arg = |rest: &str| {
            let mut depth = 1;
            let end = rest.char_indices().find(|(_, c)| {
                depth += match c {
                    '(' => 1,
                    ')' => -1,
                    _ => 0,
                };
                depth == 0
            });
            rest[..end.map_or(rest.len(), |(i, _)| i)].to_string()
        };
        let rejected = line.match_indices("Rejected").any(|(i, _)| {
            let built = line[i + "Rejected".len()..].trim_start().starts_with('{');
            let before = &line[..i];
            built
                && !before.ends_with("struct ")
                && !before.ends_with('<')
                && !before.ends_with(|c: char| c.is_alphanumeric() || c == '_')
        });
        after("Err(").chain(after(".ok_or(")).any(|r| !passes_on(r))
            || line.contains("Halt::Stop(")
            || line.contains("Halt::Bad(")
            || line.contains(".ok_or_else(")
            || after(".err(").any(|r| message(r.trim_start()))
            || after(".map_err(").any(|r| {
                let a = arg(r);
                a.contains('"') || a.contains("format!(")
            })
            || rejected
            || after("rejected.push(")
                .chain(after("rejected.extend("))
                .next()
                .is_some()
    }

    /// Each non-test fn's own code (code_only), the bodies of fns nested in it blanked: (name, code). A fn runs to its
    /// matching `}`, or to a `;` outside any bracket before its body (a declaration).
    fn own_bodies(src: &str) -> Vec<(String, String)> {
        let c = code_only(src);
        let b = c.as_bytes();
        let end_of = |start: usize| {
            let (mut j, mut brace, mut bracket) = (start, 0i32, 0i32);
            while j < b.len() {
                match b[j] {
                    b'(' | b'[' => bracket += 1,
                    b')' | b']' => bracket -= 1,
                    b';' if brace == 0 && bracket == 0 => break,
                    b'{' => brace += 1,
                    b'}' => {
                        brace -= 1;
                        if brace == 0 {
                            break;
                        }
                    }
                    _ => {}
                }
                j += 1;
            }
            j.min(b.len() - 1)
        };
        let (mut spans, mut i) = (Vec::new(), 0);
        while i < b.len() {
            if c[i..].starts_with("#[cfg(test)]") {
                i = end_of(i + "#[cfg(test)]".len());
            } else if c[i..].starts_with("fn ")
                && (i == 0 || !(b[i - 1].is_ascii_alphanumeric() || b[i - 1] == b'_'))
            {
                let name: String = c[i + 3..]
                    .trim_start()
                    .chars()
                    .take_while(|ch| ch.is_alphanumeric() || *ch == '_')
                    .collect();
                spans.push((name, i, end_of(i)));
            }
            i += 1;
        }
        spans
            .iter()
            .map(|(name, a, z)| {
                let mut own = b[*a..=*z].to_vec();
                for (_, a2, z2) in &spans {
                    if a < a2 && z2 <= z {
                        own[a2 - a..=z2 - a]
                            .iter_mut()
                            .filter(|x| **x != b'\n')
                            .for_each(|x| *x = b' ');
                    }
                }
                (name.clone(), String::from_utf8(own).unwrap())
            })
            .collect()
    }

    /// Every name under a `leaf_stops` list or a `leaf_stops_by_recipe` object's lists, anywhere in the bindings.
    fn named_leaf_stops(v: &Value, out: &mut Vec<String>) {
        match v {
            Value::Object(m) => {
                for (k, x) in m {
                    match (k.as_str(), x) {
                        ("leaf_stops", Value::Array(a)) => {
                            out.extend(a.iter().filter_map(Value::as_str).map(str::to_string))
                        }
                        ("leaf_stops_by_recipe", Value::Object(r)) => out.extend(
                            r.values()
                                .flat_map(|a| a.as_array().into_iter().flatten())
                                .filter_map(Value::as_str)
                                .map(str::to_string),
                        ),
                        _ => named_leaf_stops(x, out),
                    }
                }
            }
            Value::Array(a) => a.iter().for_each(|x| named_leaf_stops(x, out)),
            _ => {}
        }
    }

    /// names_drawn: a headline and a dek naming their places by name rows the picture draws pass; a place name printed
    /// bare (the second place's put over the first's, an undrawn place added) and a name row no picture draws each fail.
    #[test]
    fn the_headline_and_the_dek_name_only_marked_places_the_page_draws() {
        let svg = r#"<svg><text><tspan data-src="name:zh_names:iso3:VNM">越南</tspan></text><text><tspan data-src="name:zh_names:iso3:IDN">印度尼西亚</tspan></text></svg>"#;
        let page = |h1: &str, dek: &str| {
            format!(
                r#"<h1>{h1}</h1><p class="dek">{dek}</p>{svg}<p id="d" hidden="">越南增幅最大</p>"#
            )
        };
        let vn = r#"<span data-src="name:zh_names:iso3:VNM">越南</span>"#;
        let ok = page(
            &format!("{vn}增幅最大"),
            &format!(r#"<span data-src="fact:lead0.t.y">2006</span> 年起，{vn}增幅最大"#),
        );
        assert_eq!(check_names_drawn(&ok), Vec::<String>::new());
        // the second place's name put over the first's, bare
        let swapped = page("印度尼西亚增幅最大", &format!("{vn}增幅最大"));
        assert_eq!(
            check_names_drawn(&swapped),
            ["h1: the place name \"印度尼西亚\" is printed bare, not marked by its name row"]
        );
        // a place the page does not draw, bare and marked
        let bare = page(&format!("{vn}增幅最大"), &format!("{vn}增幅最大，巴西次之"));
        assert_eq!(
            check_names_drawn(&bare),
            ["dek: the place name \"巴西\" is printed bare, not marked by its name row"]
        );
        let marked = page(
            &format!("{vn}增幅最大"),
            &format!(r#"{vn}增幅最大，<span data-src="name:zh_names:iso3:BRA">巴西</span>次之"#),
        );
        assert_eq!(
            check_names_drawn(&marked),
            ["dek: name:zh_names:iso3:BRA is named, and no picture of the page draws it"]
        );
        // a marked name's own text and the words beside it never join into a name (几内亚 beside 比绍)
        let beside = page(&format!("{vn}比绍"), vn);
        assert_eq!(check_names_drawn(&beside), Vec::<String>::new());
        // a picture of one place's parts (a flow page of one country: its svg marks parts' rows, no place's): the h1 and the
        // dek may name that one place, not two, and a part they name is drawn as before
        let parts = r#"<svg><text><tspan data-src="name:zh_names:siec:O4000XBIO">石油</tspan></text></svg>"#;
        let de = r#"<span data-src="name:zh_names:iso2:DE">德国</span>"#;
        let fr = r#"<span data-src="name:zh_names:iso2:FR">法国</span>"#;
        let oil = r#"<span data-src="name:zh_names:siec:O4000XBIO">石油</span>"#;
        let of_one =
            |h1: &str, dek: &str| format!(r#"<h1>{h1}</h1><p class="dek">{dek}</p>{parts}"#);
        assert_eq!(
            check_names_drawn(&of_one(
                &format!("{oil}最多"),
                &format!("{de}能源的最大流量")
            )),
            Vec::<String>::new()
        );
        assert_eq!(
            check_names_drawn(&of_one(
                &format!("{de}{oil}最多"),
                &format!("{fr}能源的最大流量")
            )),
            [
                "h1: name:zh_names:iso2:DE is named, and no picture of the page draws it",
                "dek: name:zh_names:iso2:FR is named, and no picture of the page draws it"
            ]
        );
        assert_eq!(
            check_names_drawn(&of_one(&format!("{oil}最多"), "德国能源的最大流量")),
            ["dek: the place name \"德国\" is printed bare, not marked by its name row"]
        );
        // a page whose pictures draw places keeps the rule: the undrawn place stops it however few the headline names
        let undrawn = page(
            &format!("{vn}增幅最大"),
            r#"<span data-src="name:zh_names:iso3:BRA">巴西</span>"#,
        );
        assert_eq!(
            check_names_drawn(&undrawn),
            ["dek: name:zh_names:iso3:BRA is named, and no picture of the page draws it"]
        );
    }

    /// Every non-test fn of the visual group's Rust files (CHECK_FILES, which are the visual `.rs` files of groups.json) is
    /// in one registered check kind or in the helper list (an unregistered check is red), each listed fn exists, none is
    /// listed twice, each vocabulary a kind names is one its file defines, and every leaf stop node-bindings.json names is a
    /// rule of the registered leaf_stops kind.
    #[test]
    fn every_check_is_a_registered_kind() {
        let files = [
            (
                "ledger",
                "src/next_ledger.rs",
                include_str!("next_ledger.rs"),
            ),
            ("facts", "src/next_facts.rs", include_str!("next_facts.rs")),
            ("tree", "src/next_tree.rs", include_str!("next_tree.rs")),
            (
                "tree_gen",
                "src/next_tree_gen.rs",
                include_str!("next_tree_gen.rs"),
            ),
            ("leaf", "src/next_leaf.rs", include_str!("next_leaf.rs")),
            (
                "visual",
                "src/next_visual.rs",
                include_str!("next_visual.rs"),
            ),
            ("nodes", "src/next_nodes.rs", include_str!("next_nodes.rs")),
            (
                "render",
                "src/next_render.rs",
                include_str!("next_render.rs"),
            ),
            (
                "shape",
                "src/shape_registry.rs",
                include_str!("shape_registry.rs"),
            ),
        ];
        let read: Vec<(&str, &str)> = files.iter().map(|(s, p, _)| (*s, *p)).collect();
        assert_eq!(
            read, CHECK_FILES,
            "the files this test reads are CHECK_FILES"
        );
        // CHECK_FILES are the visual group's .rs files, as groups.json gives them
        let groups: Value =
            serde_json::from_str(include_str!("../runtime/pi/groups.json")).unwrap();
        let mut visual: Vec<&str> = groups["files"]
            .as_object()
            .unwrap()
            .iter()
            .filter(|(p, v)| p.ends_with(".rs") && v["group"] == "visual")
            .map(|(p, _)| p.as_str())
            .collect();
        let mut ours: Vec<&str> = CHECK_FILES.iter().map(|(_, p)| *p).collect();
        visual.sort();
        ours.sort();
        assert_eq!(
            ours, visual,
            "CHECK_FILES against the visual .rs files of runtime/pi/groups.json"
        );
        let mut have = std::collections::BTreeSet::new();
        for (short, _, src) in files {
            have.extend(
                non_test_fns(src)
                    .into_iter()
                    .map(|f| format!("{short}::{f}")),
            );
        }
        assert!(have.len() > 400, "the parse found {} fns", have.len());
        let listed: Vec<&str> = CHECK_REGISTRY
            .iter()
            .flat_map(|(_, _, fns)| fns.iter().copied())
            .chain(CHECK_HELPERS.iter().copied())
            .collect();
        let unregistered: Vec<&String> = have
            .iter()
            .filter(|f| !listed.contains(&f.as_str()))
            .collect();
        assert!(
            unregistered.is_empty(),
            "unregistered checks: {} {unregistered:?}",
            unregistered.len()
        );
        let stale: Vec<&&str> = listed.iter().filter(|f| !have.contains(**f)).collect();
        assert!(stale.is_empty(), "listed, no such fn: {stale:?}");
        let twice: Vec<&&str> = listed
            .iter()
            .enumerate()
            .filter(|(i, f)| listed[..*i].contains(f))
            .map(|(_, f)| f)
            .collect();
        assert!(twice.is_empty(), "listed twice: {twice:?}");
        let names: Vec<&str> = CHECK_REGISTRY.iter().map(|(n, _, _)| *n).collect();
        assert!(
            names
                .iter()
                .enumerate()
                .all(|(i, n)| !names[..i].contains(n)),
            "a kind named twice: {names:?}"
        );
        for (kind, vocab, fns) in CHECK_REGISTRY {
            assert!(!fns.is_empty(), "{kind}: no fn");
            if let Some((file, name)) = vocab.split_once("::") {
                let src = files
                    .iter()
                    .find(|(_, p, _)| p.ends_with(&format!("/{file}.rs")))
                    .map_or("", |(_, _, s)| *s);
                let name = name.split(' ').next().unwrap_or_default();
                let defined = ["const", "struct", "fn"]
                    .iter()
                    .any(|k| src.contains(&format!("{k} {name}")));
                assert!(
                    defined,
                    "{kind}: its vocabulary {vocab} is not defined in {file}.rs"
                );
            }
        }
        let gen = include_str!("next_tree_gen.rs");
        // every leaf stop node-bindings.json names is a rule the registered leaf_stops kind implements
        let rules = rules_of(gen, "leaf_stops");
        assert!(
            rules.len() >= 15 && rules.contains(&"zero_end_past_frame".to_string()),
            "leaf_stops rules: {rules:?}"
        );
        let bindings: Value =
            serde_json::from_str(include_str!("../runtime/page_tree/node-bindings.json")).unwrap();
        let mut named = Vec::new();
        named_leaf_stops(&bindings, &mut named);
        assert!(
            named.len() >= 20,
            "node-bindings.json leaf_stops: {named:?}"
        );
        let unregistered: Vec<&String> = named.iter().filter(|s| !rules.contains(s)).collect();
        assert!(
            unregistered.is_empty(),
            "leaf stops in node-bindings.json no registered rule implements: {unregistered:?}"
        );
        assert!(CHECK_REGISTRY.iter().any(|(k, v, f)| *k == "leaf_stops"
            && v.starts_with("next_tree_gen::leaf_stops")
            && f == &["tree_gen::leaf_stops"]));
        // every parts_of_whole stop rule node-bindings.json names is one parts_declared reads (tree_gen.parts_stops)
        let parts = rules_of(gen, "parts_declared");
        assert_eq!(
            parts,
            ["number_in_rows_read", "max_dropped", "fill_after_drop"]
        );
        let stops = stop_rules(&bindings);
        assert!(
            !stops.is_empty() && stops.iter().all(|s| parts.iter().any(|p| p == s)),
            "node-bindings.json stops: {stops:?} against {parts:?}"
        );
        // a helper or an entry refuses nothing in its own body: a refusal is a check, so it belongs to a registered kind
        let entry: &[&str] = CHECK_REGISTRY
            .iter()
            .find(|(k, _, _)| *k == "entry")
            .map_or(&[][..], |(_, _, f)| *f);
        let refusing: Vec<String> = files
            .iter()
            .flat_map(|(short, _, src)| {
                own_bodies(src)
                    .into_iter()
                    .map(move |(n, b)| (format!("{short}::{n}"), b))
            })
            .filter(|(n, b)| {
                (CHECK_HELPERS.contains(&n.as_str()) || entry.contains(&n.as_str()))
                    && b.lines().any(refuses)
            })
            .map(|(n, _)| n)
            .collect();
        assert!(
            refusing.is_empty(),
            "helpers or entries that refuse in their own body: {refusing:?}"
        );
        // the guard reads refusals as the reuse script does
        for (line, hit) in [
            ("return Err(format!(\"no\"));", true),
            ("return Err(\"no\".into());", true),
            ("Err(e) => return Err(e),", false),
            ("let x = y.ok_or_else(|| format!(\"no\"))?;", true),
            ("let x = y.ok_or(e)?;", false),
            ("let x = y.ok_or(\"no\")?;", true),
            ("Halt::Stop(w) => w,", false),
            ("return Err(stop(w));", true),
            ("let x = f(y)?;", false),
            ("let n = OkErr(e);", false),
            (
                "let Some(&c) = self.b.get(self.i) else { return self.err(\"unexpected end\") };",
                true,
            ),
            ("_ => self.err(format!(\"no {x}\")),", true),
            ("let e = r.err();", false),
            (
                "let n = s.parse().map_err(|e| format!(\"number {s}: {e}\"))?;",
                true,
            ),
            ("let n = s.parse().map_err(|e| e.to_string())?;", false),
            ("let n = s.parse().map_err(lines)?; let w = \"x\";", false),
            (
                "None => out.rejected.extend(RELATIONS.map(|relation| Rejected {",
                true,
            ),
            ("out.rejected.push(reject(why));", true),
            ("pub struct Rejected {", false),
            ("pub rejected: Vec<Rejected>,", false),
            ("rejected: Vec::new(),", false),
        ] {
            assert_eq!(refuses(&code_only(line)), hit, "{line}");
        }
        let bodies = own_bodies("fn a() -> [u8; 2] { fn b() { Err(\"x\") } ok(1) }\nfn c();\n#[cfg(test)]\nfn d() { Err(\"t\") }\n");
        assert_eq!(
            bodies
                .iter()
                .map(|(n, b)| (n.as_str(), b.lines().any(refuses)))
                .collect::<Vec<_>>(),
            [("a", false), ("b", true), ("c", false)]
        );
        // the helper test above parses as the reuse script does: a fn in a comment, a string or a test item is no fn
        assert_eq!(non_test_fns("fn a() {}\n// fn b()\nconst S: &str = \"fn c()\";\n#[cfg(test)]\nmod t { fn d() {} }\nfn e<'x>(c: char) -> bool { c == '}' }\n"), ["a", "e"]);
    }

    /// units_bound: one fact prints in one unit on a page. Its text, bare number and display part are in its format's unit,
    /// its width parts in its group's; a fact in a headline in a large-number unit and bare under a picture's unit refuses, a
    /// group in its format's unit passes in any of its forms, and a page with no width part (every page before display
    /// groups) has nothing to refuse. Periods, ticks and entries of no fact are not read.
    #[test]
    fn units_bound_holds_one_unit_a_fact() {
        let ledger: BTreeMap<String, String> = [
            ("fact:e", "1,290,450.0 吉瓦时"),
            ("fact:e.n", "1,290,450.0"),
            ("fact:e.r", "1,290,450"),
            ("fact:e.w", "129.0"),
            ("fact:e.wu", "129.0 万吉瓦时"),
            ("fact:e.t.y", "2024"),
            ("fact:a", "45,000.0 吉瓦时"),
            ("fact:a.n", "45,000.0"),
            ("fact:a.w", "45,000"),
            ("fact:a.wu", "45,000 吉瓦时"),
            ("fact:e.p", "1,290,450"),
            ("fact:e.pu", "1,290,450 吉瓦时"),
            ("fact:a.p", "45,000"),
            ("fact:a.pu", "45,000 吉瓦时"),
            ("fact:s", "12%"),
            ("fact:s.n", "12"),
            ("fact:fam.DE", "3.0 吉瓦时"),
            ("fact:fam.DE.n", "3.0"),
            ("fact:fam.DE.tick1", "1.0"),
            ("period:t:2024", "2024"),
        ]
        .into_iter()
        .map(|(k, v)| (k.to_string(), v.to_string()))
        .collect();
        let span = |src: &str| format!("<span data-src=\"{src}\">{}</span>", ledger[src]);
        let page = |srcs: &[&str]| {
            let spans: String = srcs.iter().copied().map(&span).collect();
            format!("<h1>{spans}</h1>")
        };
        // in a large-number unit in the headline and bare under the picture's unit: two units
        let off = check_units_bound(&page(&["fact:e.wu", "fact:e.n"]), &ledger, |_| None);
        assert_eq!(off.len(), 1, "{off:?}");
        assert!(
            off[0].starts_with("units: the fact e prints in 2 units on one page")
                && off[0].contains("fact:e.wu in \"万吉瓦时\"")
                && off[0].contains("fact:e.n in \"吉瓦时\""),
            "{off:?}"
        );
        assert_eq!(
            check_units_bound(&page(&["fact:e.w", "fact:e.r"]), &ledger, |_| None).len(),
            1
        );
        // a picture's width part is in its own group's unit: beside the words' wan it is a second unit
        let off = check_units_bound(&page(&["fact:e.wu", "fact:e.p"]), &ledger, |_| None);
        assert!(
            off.len() == 1 && off[0].contains("fact:e.p in \"吉瓦时\""),
            "{off:?}"
        );
        // its group's width parts alone, or a group in its format's unit in every form: one unit
        for srcs in [
            &["fact:e.w", "fact:e.wu", "fact:e.t.y"][..],
            &[
                "fact:a",
                "fact:a.n",
                "fact:a.w",
                "fact:a.wu",
                "fact:a.p",
                "fact:a.pu",
            ],
            &["fact:e", "fact:e.p", "fact:e.pu"],
            &["fact:e", "fact:e.n", "fact:e.r", "fact:s", "fact:s.n"],
            &[
                "fact:fam.DE",
                "fact:fam.DE.n",
                "fact:fam.DE.tick1",
                "period:t:2024",
            ],
        ] {
            assert_eq!(
                check_units_bound(&page(srcs), &ledger, |_| None),
                Vec::<String>::new(),
                "{srcs:?}"
            );
        }
    }

    /// units_bound over data rows (q3 11-28: a headline's mv_a_de in wan GWh over a picture's a_de in GWh, one country's
    /// value at one year): two keys of one data row (next_facts::data_row) print one number, so in two units they refuse
    /// with one line naming the row; a family's member is the row of a single value at its code; keys of two rows, or one row
    /// in one unit, pass; one key in two units is said once, by its own line.
    #[test]
    fn units_bound_holds_one_unit_a_data_row() {
        let q = |geo: Value, time: &str| json!({"table": "nrg_bal_peh", "time": time, "fmt": "gwh", "filter": {"geo": geo, "siec": "TOTAL"}});
        let mut fam = q(json!(["DE", "FR"]), "2015");
        fam["each"] = json!("geo");
        let spec = spec_of(vec![
            ("mv_a_de", q(json!("DE"), "2015")),
            ("a_de", q(json!("DE"), "2015")),
            ("b_de", q(json!("DE"), "2024")),
            ("lv", fam),
            ("sum", q(json!(["DE", "FR"]), "2015")),
        ]);
        let row = |k: &str| crate::next_facts::data_row(&spec, k);
        assert_eq!(
            row("a_de").as_deref(),
            Some("nrg_bal_peh 2015 geo=DE,siec=TOTAL")
        );
        assert_eq!(row("lv.DE"), row("a_de"));
        assert_ne!(row("lv.FR"), row("a_de"));
        assert_eq!((row("lv"), row("sum"), row("none")), (None, None, None));
        let ledger: BTreeMap<String, String> = [
            ("fact:mv_a_de", "648,308.0 吉瓦时"),
            ("fact:mv_a_de.n", "648,308.0"),
            ("fact:mv_a_de.w", "64.8"),
            ("fact:mv_a_de.wu", "64.8 万吉瓦时"),
            ("fact:a_de", "648,308.0 吉瓦时"),
            ("fact:a_de.n", "648,308.0"),
            ("fact:a_de.p", "648,308"),
            ("fact:a_de.pu", "648,308 吉瓦时"),
            ("fact:b_de", "514,009.0 吉瓦时"),
            ("fact:b_de.n", "514,009.0"),
            ("fact:lv.DE", "648,308.0 吉瓦时"),
            ("fact:lv.DE.n", "648,308.0"),
        ]
        .into_iter()
        .map(|(k, v)| (k.to_string(), v.to_string()))
        .collect();
        let page = |srcs: &[&str]| -> String {
            srcs.iter()
                .map(|s| format!("<span data-src=\"{s}\">{}</span>", ledger[*s]))
                .collect()
        };
        // a headline's key in wan and a picture's key of the same row raw: one line naming the row
        let off = check_units_bound(&page(&["fact:mv_a_de.w", "fact:a_de.p"]), &ledger, row);
        assert_eq!(
            off,
            ["units: the data row nrg_bal_peh 2015 geo=DE,siec=TOTAL prints in 2 units on one page (fact:mv_a_de.w in \"万吉瓦时\", fact:a_de.p in \"吉瓦时\"); one number takes one unit"],
            "{off:?}"
        );
        // with no row known, the two keys pass as before (the q3 page's escape)
        assert!(
            check_units_bound(&page(&["fact:mv_a_de.w", "fact:a_de.p"]), &ledger, |_| None)
                .is_empty()
        );
        // a family's member against a single value at its code: one row
        let off = check_units_bound(&page(&["fact:mv_a_de.w", "fact:lv.DE.n"]), &ledger, row);
        assert!(
            off.len() == 1 && off[0].contains("fact:lv.DE.n in \"吉瓦时\""),
            "{off:?}"
        );
        // keys of two rows in two units, and one row in one unit: nothing to refuse
        for srcs in [
            &["fact:mv_a_de.w", "fact:b_de.n"][..],
            &["fact:a_de.p", "fact:lv.DE.n", "fact:mv_a_de"],
            &["fact:mv_a_de.w", "fact:mv_a_de.wu"],
        ] {
            assert_eq!(
                check_units_bound(&page(srcs), &ledger, row),
                Vec::<String>::new(),
                "{srcs:?}"
            );
        }
        // one key in two units is its own line only
        let off = check_units_bound(
            &page(&["fact:mv_a_de.w", "fact:mv_a_de.n", "fact:a_de.p"]),
            &ledger,
            row,
        );
        assert!(
            off.len() == 1 && off[0].starts_with("units: the fact mv_a_de prints in 2 units"),
            "{off:?}"
        );
    }
}
