//! New route, visual group: the page's facts, computed and formatted here so a second-layer leaf only prints the text it is
//! handed. A fact is a declared query: an op over the request's rows (value, mean, peak, low, last, count, rest, n, zeros,
//! unrowed, excluded) or over two
//! other facts (share, change, times, minus, plus); nothing names a topic. Ported from the gas-1027 prototype's facts.py,
//! whose output the tests compare text for text.
//! A fact family (`each`: a dimension) is one value fact per code of that dimension, keyed `<family>.<code>`; the codes
//! are the rows', none is named here. The years a table covers and the dates of sourced records are ledger entries too
//! (`period:`, `record:`), read from the rows.
//! Every fact keeps its op and the sources of the rows it read, and `recheck` recomputes every `fact:`, `period:` and
//! `record:` entry of a page's ledger from the request rows, so no number is taken on the word of whoever built the page.

use crate::next_ledger::{Label, Num, LABEL_SRC};
use serde_json::{json, Value};
use std::collections::{BTreeMap, BTreeSet};

/// Where a fact's ledger entries are: `fact:<key>` its number with its unit, `fact:<key>.n` the number alone (for a layout
/// that states the unit once), `fact:<key>.t` its period, `fact:<key>.tick<i>` the i-th tick of an axis running to it
/// (`fact:<key>.tick0` its 0, for an axis from 0 up to a fact above 0: tick0),
/// `fact:<key>.r` a value fact's number alone at fewer places (display), `fact:<key>.w` and `fact:<key>.wu` the number
/// alone and with its unit at the width of its display group in the words, `fact:<key>.p` and `fact:<key>.pu` the same at
/// the width of its display group in the pictures (width_parts, GROUP_SIDES).
pub const FACT_SRC: &str = "fact:";

/// Where a year a table's rows cover is: `period:<table>:<year>`, its text the year; a month is two entries read from
/// one key, `period:<table>:<YYYY-MM>.y` and `.m`, so a date in words prints its year and month from the same period.
pub const PERIOD_SRC: &str = "period:";

/// Where a sourced record's cell is: `record:<table>/<i>` the row, then `:<column>` and `.y`, `.m`, `.d` a date's parts.
pub const RECORD_SRC: &str = "record:";

/// Where a row a `zeros` fact counted is kept in the ledger: `zero:<its series src>`, its text the row's value, one entry per
/// row, so each flow a picture leaves out as zero is on record with the cell it was read from (never printed).
pub const ZERO_SRC: &str = "zero:";

/// Where a pair an `unrowed` fact counted is kept in the ledger: `norow:<code>><code>`, its text "no row", one entry per pair,
/// so each pair asked for that the table holds no row of is on record (never printed).
pub const NOROW_SRC: &str = "norow:";

/// The text of a NOROW_SRC entry.
pub const NOROW_TEXT: &str = "no row";

/// Where a pair an `excluded` fact names is kept in the ledger: `excluded:<code>><code>`, its text EXCLUDED_TEXT, one entry
/// per pair, so each pair the registry leaves out of a flow is on record apart from a pair with no row and a zero flow.
pub const EXCLUDED_SRC: &str = "excluded:";

/// Where a group page's member-list year is (BASIS_YEAR_SRC, its text the year): the year the knowledge group's member list
/// holds from when it is not the page's data year (a question naming no year counts today's members, owner 11-16 08:4x
/// item 1); the flow writes it into the request's basis (spec.basis.member_year) from the group registry, never a model.
pub const BASIS_YEAR_SRC: &str = "basis:member_year";

/// The text of an EXCLUDED_SRC entry.
pub const EXCLUDED_TEXT: &str = "excluded by registry";

/// What a request constant reads (its `reads`): `question:<the span>`, the words of the question it is, never a row; so no
/// recompute from the rows takes it for a row it cannot find, and recheck recomputes it from the question it names.
pub const QUESTION_SRC: &str = "question:";

/// The comparisons a level threshold holds each member against (count_past `cmp`, hero.data.threshold `op`): more than,
/// at least, less than, at most.
pub const THRESHOLD_OPS: [&str; 4] = ["gt", "ge", "lt", "le"];

/// The magnitude words a question's number may end with and the power of ten each stands for (question_number).
const QUESTION_MAGNITUDES: [(char, usize); 2] = [('万', 4), ('亿', 8)];

/// The characters a number in Chinese numerals is written in (question_number's second form): the digits ling (zero) yi (1) er (2) liang (2) san (3) si (4)
/// wu (5) liu (6) qi (7) ba (8) jiu (9) (each its index in QUESTION_ZH_DIGITS, liang (2) 2), the place words shi (10) bai (100) qian (1000) and the group words wan (10^4) yi (10^8). A
/// question's number is the whole run of them (question_number_alone), never a part of it.
pub const QUESTION_ZH_NUMERALS: &str = "零一二两三四五六七八九十百千万亿";

/// The Chinese digits by value: index 0 to 9, liang (2) standing beside er (2) as 2 (QUESTION_ZH_TWO).
const QUESTION_ZH_DIGITS: [char; 10] = ['零', '一', '二', '三', '四', '五', '六', '七', '八', '九'];

/// liang (2), the 2 written only as the digit of bai (100), qian (1000), wan (10^4) or yi (10^8) (liang-hundred, liang-thousand, liang-wan, liang-yi(1e8)); never before shi (10) nor as a last digit.
const QUESTION_ZH_TWO: char = '两';

/// A character right before a question's number (one space skipped) that makes it an approximate or a part of another
/// number, so no threshold: "approx" word (approx-one-wan, "about" word), "near" word ("nearly wan", "nearly" word), "several" word ("several wan"), "few" word ("some tens of wan"), "up" word ("upwards of wan"), "of" (fraction) word ("fifty percent", "one third"),
/// ordinal prefix ("the 10,000th"), dian (point) ("one point five wan": a point in words), "roughly" character ("probably" word), "small" word ("a bit under wan").
pub const QUESTION_NUMBER_VAGUE_BEFORE: [char; 10] =
    ['约', '近', '数', '几', '上', '之', '第', '点', '概', '小'];

/// The words right after a question's number, within the unit words it writes (question_unit_after), that make it an
/// approximate or a fraction, so no threshold: one-wan-and-more, one-wan-and-more ("wan and more"), "about one wan", one-wan-or-so, "around one wan", "just over one wan", "over one wan",
/// "one wan and some thousand", "a wan or so", "one wan or so", "one tenth". "and above" word and "and below" word are no part of the number (a comparison, read apart).
pub const QUESTION_NUMBER_VAGUE_AFTER: [&str; 11] = [
    "多", "余", "来", "左右", "上下", "出头", "开外", "几", "把", "许", "分之",
];

/// The characters that end the unit words a question writes after its number (question_unit_after): a particle, a
/// punctuation mark, or a word that starts the rest of the question ("and above" word, "and below" word, "have" word, "is" word, "which" word, question particle ma, question particle ne, "and" word, "and also" word, "or" word).
pub const QUESTION_UNIT_STOPS: &str = "的，,。？?、；;：:！!）)以有是哪吗呢且并或";

/// The value of a number as a question writes it (a threshold's span), as plain digits with at most one point and no
/// trailing zero after it; None for anything else. The rule (12-06): Arabic digits, either all together or with a comma
/// between every group of three from the first; at most one point with digits after it; then, with or without one space,
/// at most one magnitude word, wan (10^4) (ten thousand, 10^4) or yi (10^8) (10^8), which moves the point right four or eight places.
/// `1wan (10^4)` is 10000, `1.5 wan (10^4)` 15000, `1.5yi (10^8)` 150000000, `10,000` 10000, `0.25` 0.25. Or (12-07) a whole number in Chinese
/// numerals only, read by question_zh_number (one-wan 10000, liang-wan-five-thousand 25000).
pub fn question_number(span: &str) -> Option<String> {
    if span
        .chars()
        .next()
        .is_some_and(|c| QUESTION_ZH_NUMERALS.contains(c))
    {
        return question_zh_number(span).map(|v| v.to_string());
    }
    let (num, shift) = match QUESTION_MAGNITUDES.iter().find(|(w, _)| span.ends_with(*w)) {
        Some((w, k)) => {
            let head = &span[..span.len() - w.len_utf8()];
            (head.strip_suffix(' ').unwrap_or(head), *k)
        }
        None => (span, 0),
    };
    let (int, frac) = num.split_once('.').unwrap_or((num, ""));
    if num.contains('.') && (frac.is_empty() || !frac.bytes().all(|b| b.is_ascii_digit())) {
        return None;
    }
    let groups: Vec<&str> = int.split(',').collect();
    let grouped = groups.len() > 1
        && (1..=3).contains(&groups[0].len())
        && groups[1..].iter().all(|g| g.len() == 3);
    if int.is_empty()
        || !groups
            .iter()
            .all(|g| !g.is_empty() && g.bytes().all(|b| b.is_ascii_digit()))
        || (groups.len() > 1 && !grouped)
    {
        return None;
    }
    let digits: String = groups.concat();
    let moved: String = frac
        .chars()
        .chain(std::iter::repeat('0'))
        .take(shift)
        .collect();
    let int = format!("{digits}{moved}");
    let frac = frac.get(shift.min(frac.len())..).unwrap_or("");
    let int = int.trim_start_matches('0');
    let int = if int.is_empty() { "0" } else { int };
    let frac = frac.trim_end_matches('0');
    Some(if frac.is_empty() {
        int.to_string()
    } else {
        format!("{int}.{frac}")
    })
}

/// The value of a whole number written in Chinese numerals only (12-07), or None. The grammar, strict (a reading that is
/// not certain is none, never a guess):
/// - terms: a digit (yi (1) to jiu (9), er (2); liang (2) only right before bai (100), qian (1000), wan (10^4) or yi (10^8)) with a place word shi (10) (10), bai (100) (100) or qian (1000) (1000)
///   after it, or none (the ones); shi (10) stands with no digit only as the number's first word (ten-five 15, ten-wan 100000);
/// - groups: the terms before wan (10^4) are counted in 10^4, those before yi (10^8) in 10^8; each group word at most once, yi (10^8) before wan (10^4),
///   right after a term (one-wan 10000, one-hundred-five-ten-wan 1500000, one-yi(1e8)-five-thousand-wan 150000000; wan-wan, one-wan-yi(1e8), yi (10^8) alone: none);
/// - the terms fall in place, each place once (ten-ten, one-hundred-one-hundred: none); a place skipped before a later term is written ling (zero) once
///   (one-thousand-ling-five 1005, one-wan-ling-five-hundred 10500, one-yi(1e8)-ling-three-thousand 100003000), and ling (zero) is written nowhere else (one-thousand-ling-five-hundred, ling (zero) first or last,
///   ling-ling: none); only a group that opens at its qian (1000) right after the group above may take the ling (zero) or not (three-ten-wan-five-thousand and
///   three-ten-wan-ling-five-thousand, both 305000);
/// - one shortening: a last digit right after bai (100) or qian (1000), or after wan (10^4) or yi (10^8) with a digit right before that word (no ling (zero)
///   between), counts in the place one lower (one-hundred-five 150, one-thousand-five 1500, liang-wan-five 25000, one-yi(1e8)-five 150000000; ten-wan-five and
///   one-hundred-wan-five, which may read either way, are none);
/// - at least one place or group word (yi (1) alone, wu (5): none, as yi (1) is also a word: "some" word, "unify" word).
pub fn question_zh_number(span: &str) -> Option<u128> {
    let c: Vec<char> = span.chars().collect();
    // each term: (digit, place 0..=3, its group's power 0/4/8 once known, ling (zero) written before it, a bare digit after a word)
    let mut terms: Vec<(u128, u32, Option<u32>, bool)> = Vec::new();
    let mut groups: Vec<u32> = Vec::new();
    let mut zero = false;
    let mut i = 0;
    while i < c.len() {
        let ch = c[i];
        if ch == '零' {
            if zero || terms.is_empty() {
                return None;
            }
            zero = true;
            i += 1;
            continue;
        }
        if ch == '十' && i == 0 {
            terms.push((1, 1, None, false));
            i += 1;
            continue;
        }
        if let Some(g) = match ch {
            '万' => Some(4),
            '亿' => Some(8),
            _ => None,
        } {
            // a group word closes the terms since the last one: at least one, none of them already in a group, and each
            // group word lower than the one before it
            if zero
                || terms.last().is_none_or(|t| t.2.is_some())
                || groups.last().is_some_and(|last| *last <= g)
            {
                return None;
            }
            groups.push(g);
            for t in terms.iter_mut().rev().take_while(|t| t.2.is_none()) {
                t.2 = Some(g);
            }
            i += 1;
            continue;
        }
        let d = if ch == QUESTION_ZH_TWO {
            2
        } else {
            QUESTION_ZH_DIGITS
                .iter()
                .position(|x| *x == ch)
                .filter(|d| *d > 0)? as u128
        };
        let next = c.get(i + 1).copied();
        let place = match next {
            Some('十') => 1,
            Some('百') => 2,
            Some('千') => 3,
            _ => 0,
        };
        if ch == QUESTION_ZH_TWO && !matches!(next, Some('百' | '千' | '万' | '亿')) {
            return None;
        }
        // a ones digit stands last or right before a group word (five-five, five-ling: none)
        if place == 0 && !matches!(next, None | Some('万' | '亿')) {
            return None;
        }
        terms.push((d, place, None, zero));
        zero = false;
        i += if place == 0 { 1 } else { 2 };
    }
    if zero || terms.is_empty() || !c.iter().any(|ch| "十百千万亿".contains(*ch)) {
        return None;
    }
    let mut placed: Vec<(u128, u32, bool)> = terms
        .iter()
        .map(|(d, p, g, z)| (*d, p + g.unwrap_or(0), *z))
        .collect();
    // the shortening: a last bare ones digit (no group, no ling (zero)) two or more places under the term before, right after its
    // bai (100) or qian (1000), or after the wan (10^4) or yi (10^8) of a group that ends in its ones (one-wan-five; not ten-wan-five nor one-hundred-wan-five, which may read either
    // way: none, as the ling (zero) rule then refuses them)
    if let ([.., t0, t1], [.., (_, before, _), (_, last, false)]) =
        (terms.as_slice(), placed.as_mut_slice())
    {
        let bare = t1.1 == 0 && t1.2.is_none();
        let after_word = t0.2.is_none() || t0.1 == 0;
        if bare && after_word && *before >= *last + 2 {
            *last = *before - 1;
        }
    }
    let mut value: u128 = 0;
    for (k, (d, e, z)) in placed.iter().enumerate() {
        if let Some((_, above, _)) = k.checked_sub(1).map(|j| placed[j]) {
            if above <= *e {
                return None;
            }
            // ling (zero) is written when a place is skipped; it may or may not be when the term opens the next group down at its qian (1000)
            let free = above / 4 > *e / 4 && *e + 1 == 4 * (above / 4);
            let wanted = above - e > 1;
            if !free && *z != wanted {
                return None;
            }
        }
        value += d * 10u128.pow(*e);
    }
    Some(value)
}

/// Whether the number a question writes at `at` (`len` characters) stands alone, a threshold of its own: the whole run of
/// digits it is part of, and no approximate. None of these holds: the character before it is a digit, a Chinese numeral
/// (QUESTION_ZH_NUMERALS), dian (point), or a comma or point after a digit; the character after it is a digit, a Chinese numeral, dian (point),
/// a comma or point before a digit, or, past one space, wan (10^4) or yi (10^8) (so 1 of 1 wan (10^4), one-wan of one-wan-five-thousand, 1 of 15000 are none); the
/// character before it, one space skipped, is one of QUESTION_NUMBER_VAGUE_BEFORE (approx-one-wan, "nearly wan", "several tens of wan"); the unit words
/// after it (question_unit_after) hold one of QUESTION_NUMBER_VAGUE_AFTER (one-wan-and-more, "about 10,000 US dollars", "one tenth").
pub fn question_number_alone(chars: &[char], at: usize, len: usize) -> bool {
    let end = at + len;
    if len == 0 || end > chars.len() {
        return false;
    }
    let numeral = |c: char| c.is_ascii_digit() || c == '点' || QUESTION_ZH_NUMERALS.contains(c);
    let digit_at = |i: Option<usize>| {
        i.and_then(|i| chars.get(i))
            .is_some_and(|c| c.is_ascii_digit())
    };
    let before = at.checked_sub(1).map(|i| chars[i]);
    if before.is_some_and(numeral)
        || (matches!(before, Some(',' | '.')) && digit_at(at.checked_sub(2)))
    {
        return false;
    }
    let after = chars.get(end).copied();
    if after.is_some_and(numeral)
        || (matches!(after, Some(',' | '.')) && digit_at(Some(end + 1)))
        || (after == Some(' ') && matches!(chars.get(end + 1), Some('万' | '亿')))
    {
        return false;
    }
    let near = match before {
        Some(' ') => at.checked_sub(2).map(|i| chars[i]),
        b => b,
    };
    if near.is_some_and(|c| QUESTION_NUMBER_VAGUE_BEFORE.contains(&c)) {
        return false;
    }
    let unit = question_unit_after(chars, end);
    !QUESTION_NUMBER_VAGUE_AFTER.iter().any(|w| unit.contains(w))
}

/// The unit words a question writes right after its number (one space skipped): the characters up to the first that ends
/// them (a digit, a space, or one of QUESTION_UNIT_STOPS), at most eight; empty when none is written.
pub fn question_unit_after(chars: &[char], from: usize) -> String {
    let rest = chars.get(from..).unwrap_or_default();
    let rest = rest.strip_prefix(&[' ']).unwrap_or(rest);
    rest.iter()
        .take_while(|c| {
            !c.is_ascii_digit() && !c.is_whitespace() && !QUESTION_UNIT_STOPS.contains(**c)
        })
        .take(8)
        .collect()
}

/// Whether the unit words a question writes after its number (`said`) are the table's unit, so the number is in the unit
/// the rows are in: the page format's suffix (`suffix`, less the magnitude word its `scale` prints the rows at: wan (10^4) at 1e-4,
/// yi (10^8) at 1e-8; any other scale but 1 fits nothing) must begin with them; with none written, the table's unit must not open
/// with a magnitude word of its own (MAGNITUDE_WORDS, an SI prefix such as "kilogram" apart), whose number a question writes
/// would be ambiguous. No conversion is made: a question in another unit than the table's fits nothing.
pub fn question_unit_fits(said: &str, suffix: &str, scale: f64) -> bool {
    let u = suffix.trim();
    let u = if scale == 1.0 {
        u
    } else if scale == 1e-4 {
        match u.strip_prefix('万') {
            Some(r) => r,
            None => return false,
        }
    } else if scale == 1e-8 {
        match u.strip_prefix('亿') {
            Some(r) => r,
            None => return false,
        }
    } else {
        return false;
    };
    if said.is_empty() {
        !(u.starts_with(MAGNITUDE_WORDS) && !SI_PREFIXED.iter().any(|p| u.starts_with(p)))
    } else {
        u.starts_with(said)
    }
}

/// A request constant's value (its query's `question`, `at`, `span`, `value`): the span must be the question's own
/// characters from `at` on, character for character, and stand alone there (question_number_alone: the whole number, no
/// approximate); its number (question_number) must be `value` as plain digits. Ok is
/// the value; Err says which does not hold.
pub fn request_const_value(
    key: &str,
    question: &str,
    at: usize,
    span: &str,
    value: &str,
) -> Result<f64, String> {
    let chars: Vec<char> = question.chars().collect();
    let written: String = chars
        .get(at..at + span.chars().count())
        .map(|c| c.iter().collect())
        .unwrap_or_default();
    if span.is_empty() || written != span {
        return Err(format!(
            "{key}: the question does not write {span:?} at {at} (it writes {written:?})"
        ));
    }
    if !question_number_alone(&chars, at, span.chars().count()) {
        return Err(format!(
            "{key}: {span:?} at {at} is part of a longer number or an approximate the question writes (question_number_alone)"
        ));
    }
    let plain = question_number(span)
        .ok_or_else(|| format!("{key}: {span:?} is no number the rule reads (question_number)"))?;
    if plain != value {
        return Err(format!(
            "{key}: its value {value:?} is not the number the question writes ({span:?} is {plain})"
        ));
    }
    plain
        .parse::<f64>()
        .map_err(|_| format!("{key}: {plain} does not parse"))
}

/// Each request constant of the page held to the run's question (review 12-07): its query's `question` must be, character
/// for character, `asked`, the question layer 1 keeps for the run (the flow's own copy when it bakes the page, PAGE_STATE's
/// at completion), never a text the page's facts carry; request_const_value only holds the span to the fact's own
/// `question`, which a child that declares the fact writes. A request constant whose question is no string or another
/// text is a finding, whatever op names it as its line; an empty `asked` (no question kept) fits none. One line each.
pub fn request_consts_asked(spec: &Spec, asked: &str) -> Vec<String> {
    spec.facts
        .iter()
        .filter(|(_, q)| q["op"].as_str() == Some("request_const"))
        .filter_map(|(key, q)| match q["question"].as_str() {
            Some(said) if !asked.is_empty() && said == asked => None,
            Some(said) => Some(format!(
                "{key}: the request constant reads the question {said:?}, not the run's question {asked:?}"
            )),
            None => Some(format!("{key}: the request constant names no question")),
        })
        .collect()
}

/// The span a request constant reads (its one `question:` source).
fn request_span(f: &Fact) -> Result<String, String> {
    match f.reads.as_slice() {
        [src] => src
            .strip_prefix(QUESTION_SRC)
            .map(str::to_string)
            .ok_or_else(|| format!("{}: a request constant reads no question", f.key)),
        _ => Err(format!(
            "{}: a request constant reads one question span",
            f.key
        )),
    }
}

/// A request constant's text with its unit: the span as the question writes it, then the format's suffix; a suffix that
/// opens with the magnitude word the span ends with (a page printing in wan (10^4)) does not write it twice.
pub fn request_const_text(span: &str, suffix: &str) -> String {
    let tail = suffix.trim_start();
    match span.chars().last() {
        Some(w) if QUESTION_MAGNITUDES.iter().any(|(m, _)| *m == w) && tail.starts_with(w) => {
            format!("{span}{}", &tail[w.len_utf8()..])
        }
        _ => format!("{span}{suffix}"),
    }
}

/// A request constant's plain number (`fact:<key>.v`): its span's value as plain digits (question_number), which a leaf
/// places its line by and never prints.
pub fn request_plain(f: &Fact) -> Result<String, String> {
    let span = request_span(f)?;
    question_number(&span).ok_or_else(|| format!("{}: {span:?} is no number the rule reads", f.key))
}

/// Where a series row was read (the series, its row key, period and column): what makes its table one a page dates.
pub(crate) const SERIES_SRC: &str = "series:";

/// The record columns a page prints whole, as the cell gives them (`record:<table>/<i>:<column>`): a source's name, which
/// may hold a regulation's number, and a thing's name (a pipeline's, 北溪1号), which may hold a digit. Each is rechecked
/// against its row; no other column prints whole.
const RECORD_TEXT: &[&str] = &["source_name", "name_zh"];

/// A table as a mark names it (`record:<table>/<i>`, `period:<table>:...`): its id, a letter first, then letters, digits,
/// `_` or `-`; or a World Bank table as the catalogue names it (l5geo: the indicator id, which may hold `.`, then `@2`,
/// such as EN.GHG.CO2.PC.CE.AR5@2). Never a file's path: the request's table list says where a table's file is, and no
/// path goes on a page.
pub fn table_id(t: &str) -> bool {
    let (id, dot) = match t.strip_suffix("@2") {
        Some(id) => (id, true),
        None => (t, false),
    };
    // a dot only parts a World Bank id into non-empty pieces ("X.@2" and "a..b@2" are none); the pieces' characters are
    // not ruled further (the catalogue's World Bank ids hold lower case, e.g. account.t.d.1), so "cities.csv@2" has
    // the shape of one: what keeps a file's name off a page is leaf_refs, which takes only the request's own table ids
    id.chars().next().is_some_and(|c| c.is_ascii_alphabetic())
        && id
            .chars()
            .all(|c| c.is_ascii_alphanumeric() || matches!(c, '_' | '-') || (dot && c == '.'))
        && id.split('.').all(|part| !part.is_empty())
}

/// The table ids a leaf page may name in its sources: the dataset id each table of the request was read from (`"id"` in
/// the spec's table list, which layer 1 fills), sorted, each once. The same list goes to the child and to the page check,
/// which takes a `data-ref` only when it equals one of them (no rule on the id's characters: a World Bank id such as
/// AG.LND.AGRI.K2 is one); it is never read from the page's wording. Err names each table with no id.
pub fn leaf_refs(tables: &Value) -> Result<Vec<String>, String> {
    let mut refs = Vec::new();
    let mut off = Vec::new();
    for (name, t) in tables.as_object().into_iter().flatten() {
        match t["id"].as_str() {
            Some(id) if !id.is_empty() => refs.push(id.to_string()),
            _ => off.push(format!("table {name}: the request gives no dataset id")),
        }
    }
    refs.sort();
    refs.dedup();
    if off.is_empty() {
        Ok(refs)
    } else {
        Err(off.join("\n"))
    }
}

/// The aggregate a rest or value query leaves out with the members (the code Eurostat gives the whole of a dimension).
pub(crate) const TOTAL_CODE: &str = "TOTAL";

/// The dimension a count runs over when its query names none: Eurostat's place dimension.
const PLACE_DIM: &str = "geo";

/// How many ticks an axis holds at least within its data; the step is the largest of 1, 2, 5 times a power of ten that
/// keeps to it (so at most 7).
const MIN_TICKS: f64 = 3.0;

/// One row of the request's long table: where it was read, its table, its dimension codes, its period and its value.
#[derive(Clone, Debug, PartialEq, serde::Serialize, serde::Deserialize)]
pub struct Row {
    pub src: String,
    pub table: String,
    pub dims: BTreeMap<String, String>,
    pub time: String,
    pub value: f64,
}

/// The page's declared facts, in order, with its formats (`<fmt>`: scale, dec, suffix; `time`: prefix) and the member
/// codes a count, a rest or a value outside the members reads (from the knowledge group's member list; none when the
/// page has no such query).
#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Spec {
    pub facts: Vec<(String, Value)>,
    pub fmts: Value,
    pub members: Option<Vec<String>>,
    /// The countries the question names on their own and what the page must say of them (knobs.spec.asked_places); none
    /// when the question names no country.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub asked_places: Option<AskedPlaces>,
    /// The member basis a page for a country group must say (knobs.spec.basis); none for any other page.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub basis: Option<Basis>,
}

/// What a page for a country group counts and must say (the flow writes it from the knowledge group's group_basis): the
/// line's words, none when it prints none ({year} and {n} the page's entries of `year` in `table` and of the `count` fact's
/// bare number, {missing} the name rows of the `missing` members joined by `missing_join`), the year the count is at, the
/// count's fact (none on a page with no count of its places), and, as the page's rows write the codes, the group's members
/// that year (countries only), the places the question names beside them, the members with no data, and the places left
/// out with why.
#[derive(Clone, Debug, Default, PartialEq, serde::Serialize, serde::Deserialize)]
pub struct Basis {
    pub words: Option<String>,
    pub year: String,
    pub count: Option<String>,
    pub table: String,
    pub members: Vec<String>,
    #[serde(default)]
    pub named: Vec<String>,
    #[serde(default)]
    pub missing: Vec<String>,
    #[serde(default)]
    pub missing_join: String,
    #[serde(default)]
    pub dropped: Vec<BasisDropped>,
    /// The members of `year` the run never fetched; a page with any is refused (its lack is no fact of the data).
    #[serde(default)]
    pub unfetched: Vec<String>,
    /// The year of the member list when it is not `year` (BASIS_YEAR_SRC); none: the list is `year`'s.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub member_year: Option<String>,
    /// Why a stored request's basis could not be read; a page with one never passes (no check skipped).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub unread: Option<String>,
    /// The members a page asking for the first n at one end leaves out (the flow writes them): each must be a member with
    /// one row of the basis table at `year` whose value is no better than any drawn (no higher than the lowest drawn, or
    /// for the last n no lower than the highest), which the whole-page check recomputes from the request's rows.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub cut: Option<BasisCut>,
}

/// The members a page leaves out for asking the first or the last n, and which end it asks.
#[derive(Clone, Debug, PartialEq, serde::Serialize, serde::Deserialize)]
pub struct BasisCut {
    pub codes: Vec<String>,
    pub low: bool,
}

/// A place a group's page left out, and why.
#[derive(Clone, Debug, PartialEq, serde::Serialize, serde::Deserialize)]
pub struct BasisDropped {
    pub code: String,
    pub why: String,
}

/// The countries a question names on their own (the knowledge group's places, countries only), as the page's rows write
/// them (a row is of a place when one of its `dims` holds the code: a hub page's place is its fixed geo, the places around
/// it its varying dimension), and what the page must do with each (next_leaf places_answered): print a value read from
/// its rows, or, when it has no row at the page's `year`, be in `missing` and named on the page by its name row in the
/// line `words` ({missing} the names joined by `join`, every word the knowledge group's). The flow writes it; no model does.
#[derive(Clone, Debug, Default, PartialEq, serde::Serialize, serde::Deserialize)]
pub struct AskedPlaces {
    pub asked: Vec<String>,
    #[serde(default)]
    pub missing: Vec<String>,
    #[serde(default)]
    pub words: String,
    #[serde(default)]
    pub join: String,
    pub dims: Vec<String>,
    pub year: String,
    /// Why a stored request's asked_places could not be read; a page with one never passes (no check skipped).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub unread: Option<String>,
}

/// What the program computed for one fact.
#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Fact {
    pub key: String,
    pub op: String,
    pub v: f64,
    /// The period it was read at (peak, low, last).
    pub t: Option<String>,
    /// How many values it covers (mean: the periods; rest: the codes above zero; n: the codes counted).
    pub n: Option<usize>,
    /// The member codes counted (count), sorted.
    pub who: Vec<String>,
    pub fmt: String,
    /// The sources of the rows it read in request order, or `fact:<a>`, `fact:<b>` for one computed from two facts.
    pub reads: Vec<String>,
    /// The same value worked out exactly from the rows' decimal values (`exact_values`), which `text` and `display`
    /// round once; None when it cannot be (a value with no short decimal, a sum past i128), and the text is `v`'s. Not
    /// stored: a request's facts read back print from `v`.
    #[serde(skip)]
    pub exact: Option<Exact>,
}

/// Two facts are the same fact when every stored field is: `exact` is how `v` is printed, not another value.
impl PartialEq for Fact {
    fn eq(&self, o: &Self) -> bool {
        self.key == o.key
            && self.op == o.op
            && (self.v == o.v || (self.v.is_nan() && o.v.is_nan()))
            && self.t == o.t
            && self.n == o.n
            && self.who == o.who
            && self.fmt == o.fmt
            && self.reads == o.reads
    }
}

/// A rational number, numerator over a positive denominator in lowest terms: a row's value as its decimal text writes it
/// (the shortest that reads back as the stored number, the source's own text), and what the facts' ops make of such
/// values, with no binary rounding on the way. Every step is checked; one past i128 gives none.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Exact {
    n: i128,
    d: i128,
}

impl Exact {
    fn new(n: i128, d: i128) -> Option<Exact> {
        if d == 0 {
            return None;
        }
        let g = gcd(n.unsigned_abs(), d.unsigned_abs()).max(1) as i128;
        let s = if d < 0 { -1 } else { 1 };
        Some(Exact {
            n: s * (n / g),
            d: s * (d / g),
        })
    }
    fn int(k: i128) -> Exact {
        Exact { n: k, d: 1 }
    }
    /// The value of the shortest decimal text of `x` (Rust prints an f64 that way, with no exponent); none for a value
    /// that is not finite or whose digits pass i128.
    pub fn of(x: f64) -> Option<Exact> {
        if !x.is_finite() {
            return None;
        }
        let t = format!("{x}");
        let (neg, t) = t
            .strip_prefix('-')
            .map_or((false, t.as_str()), |r| (true, r));
        let (whole, frac) = t.split_once('.').unwrap_or((t, ""));
        let digits: i128 = format!("{whole}{frac}").parse().ok()?;
        let d = 10i128.checked_pow(u32::try_from(frac.len()).ok()?)?;
        Exact::new(if neg { -digits } else { digits }, d)
    }
    fn add(self, o: Exact) -> Option<Exact> {
        Exact::new(
            self.n
                .checked_mul(o.d)?
                .checked_add(o.n.checked_mul(self.d)?)?,
            self.d.checked_mul(o.d)?,
        )
    }
    fn sub(self, o: Exact) -> Option<Exact> {
        self.add(Exact {
            n: o.n.checked_neg()?,
            d: o.d,
        })
    }
    fn mul(self, o: Exact) -> Option<Exact> {
        Exact::new(self.n.checked_mul(o.n)?, self.d.checked_mul(o.d)?)
    }
    fn div(self, o: Exact) -> Option<Exact> {
        Exact::new(self.n.checked_mul(o.d)?, self.d.checked_mul(o.n)?)
    }
    fn abs(self) -> Exact {
        Exact {
            n: self.n.abs(),
            d: self.d,
        }
    }
}

fn gcd(mut a: u128, mut b: u128) -> u128 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

/// Each fact's value worked out exactly (Exact) from what it read: the rows' decimal values summed (a value, a period's
/// total, a rest), over their count for a mean, a count as itself, and a fact of two facts from their exact values. A
/// fact whose reads or op cannot be worked out exactly keeps none, and so does every fact made from it.
fn exact_values(facts: &mut [Fact], rows: &[Row]) {
    let row: BTreeMap<&str, f64> = rows.iter().map(|r| (r.src.as_str(), r.value)).collect();
    let sum = |reads: &[String]| {
        reads.iter().try_fold(Exact::int(0), |s, src| {
            s.add(Exact::of(*row.get(src.as_str())?)?)
        })
    };
    let mut known: BTreeMap<String, Exact> = BTreeMap::new();
    // a fact of two facts may come before them in declared order: pass again until nothing more is worked out
    loop {
        let before = known.len();
        for f in facts.iter_mut().filter(|f| f.exact.is_none()) {
            let of = |k: &str| k.strip_prefix(FACT_SRC).and_then(|k| known.get(k)).copied();
            f.exact = match f.op.as_str() {
                "value" | "peak" | "low" | "last" | "rest" if !f.reads.is_empty() => sum(&f.reads),
                "mean" if !f.reads.is_empty() => {
                    sum(&f.reads).and_then(|s| s.div(Exact::int(f.reads.len() as i128)))
                }
                "per_year" | "line_at" if f.reads.len() == 2 && f.n.is_some() => {
                    let years = Exact::int(f.n.unwrap_or(1) as i128);
                    match (of(&f.reads[0]), of(&f.reads[1])) {
                        (Some(a), Some(b)) if f.op == "per_year" => {
                            a.sub(b).and_then(|d| d.div(years))
                        }
                        (Some(a), Some(b)) => b.mul(years).and_then(|d| a.add(d)),
                        _ => None,
                    }
                }
                // the year from the exact start, rate and target: the first whole number of years at or over the gap; it
                // takes the place of the float year (review 11-22: a float quotient can put a year too many)
                "reach_year" if f.reads.len() == 3 && f.n.is_some() => {
                    match (of(&f.reads[0]), of(&f.reads[1]), of(&f.reads[2])) {
                        (Some(s), Some(r), Some(t)) => {
                            let start_year = f.v as i128 - f.n.unwrap_or(0) as i128;
                            let k = t.sub(s).and_then(|gap| {
                                if gap.n <= 0 {
                                    Some(0)
                                } else if r.n > 0 {
                                    gap.div(r).map(|q| {
                                        q.n.div_euclid(q.d) + i128::from(q.n.rem_euclid(q.d) != 0)
                                    })
                                } else {
                                    None
                                }
                            });
                            k.map(|k| {
                                f.v = (start_year + k) as f64;
                                f.n = Some(k as usize);
                                Exact::int(start_year + k)
                            })
                        }
                        _ => None,
                    }
                }
                "step_max" if f.t.is_some() => {
                    let later = f.t.clone().unwrap_or_default();
                    let at = |later_side: bool| {
                        let picked: Vec<String> = f
                            .reads
                            .iter()
                            .filter(|s| {
                                rows.iter()
                                    .any(|r| &r.src == *s && (r.time == later) == later_side)
                            })
                            .cloned()
                            .collect();
                        sum(&picked)
                    };
                    match (at(true), at(false)) {
                        (Some(a), Some(b)) => a.sub(b),
                        _ => None,
                    }
                }
                "count" | "n" | "position" | "zeros" | "unrowed" | "excluded" | "count_past"
                | "count_have"
                    if f.v.fract() == 0.0 =>
                {
                    Some(Exact::int(f.v as i128))
                }
                // the question's number as its plain digits write it (question_number), which reads back as itself
                "request_const" => request_plain(f)
                    .ok()
                    .and_then(|p| Exact::of(p.parse().ok()?)),
                "share" | "times" | "change" | "minus" | "plus" if f.reads.len() == 2 => {
                    match (of(&f.reads[0]), of(&f.reads[1])) {
                        (Some(a), Some(b)) => match f.op.as_str() {
                            "share" | "times" => a.div(b),
                            "change" => a.div(b).and_then(|q| q.sub(Exact::int(1))),
                            "minus" => a.sub(b),
                            _ => a.add(b),
                        },
                        _ => None,
                    }
                }
                _ => None,
            };
            if let Some(e) = f.exact {
                known.insert(f.key.clone(), e);
            }
        }
        if known.len() == before {
            break;
        }
    }
}

/// `x` with `dec` places, rounded once on its exact value with a tie to the even digit (GB/T 8170), a minus on a
/// negative value unless it rounds to 0 (a printed "-0.0" says a sign no reader can use), and a comma between thousands
/// when `sep`: `fixed` on the exact value.
fn fixed_exact(x: Exact, dec: usize, sep: bool) -> Option<String> {
    let a = x.abs();
    let scaled =
        a.n.checked_mul(10i128.checked_pow(u32::try_from(dec).ok()?)?)?;
    let (mut q, r) = (scaled / a.d, scaled % a.d);
    // r / d against one half: 2r against d
    let twice = r.checked_mul(2)?;
    if twice > a.d || (twice == a.d && q % 2 == 1) {
        q += 1;
    }
    let sign = if x.n < 0 && q != 0 { "-" } else { "" };
    let digits = format!("{q:0>width$}", width = dec + 1);
    let (int, frac) = digits.split_at(digits.len() - dec);
    let int = if sep { thousands(int) } else { int.to_string() };
    Some(if dec == 0 {
        format!("{sign}{int}")
    } else {
        format!("{sign}{int}.{frac}")
    })
}

/// Whole digits with a comma between thousands.
fn thousands(int: &str) -> String {
    let mut grouped = String::new();
    for (i, c) in int.chars().enumerate() {
        if i > 0 && (int.len() - i).is_multiple_of(3) {
            grouped.push(',');
        }
        grouped.push(c);
    }
    grouped
}

/// A fact's number at `scale` and `dec` places: its exact value rounded once when it has one, else `v` as `fixed` prints it.
fn rounded(f: &Fact, scale: f64, dec: usize, sep: bool) -> String {
    f.exact
        .and_then(|e| e.mul(Exact::of(scale)?))
        .and_then(|e| fixed_exact(e, dec, sep))
        .unwrap_or_else(|| fixed(f.v * scale, dec, sep))
}

/// Which of a fact's ledger entries a number is.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Part {
    Text,
    Bare,
    Period,
    /// The period's year or month (`.t.y`, `.t.m`) as a whole number, or its half (`.t.h`) as its word (HALF_WORDS), for a
    /// leaf that writes the words around them.
    Year,
    Month,
    Half,
}

/// Every declared fact, in declared order. Err lists each fact that cannot be computed (one per line): a query that does
/// not read as one, a row set with no row, a zero divisor, a fact it needs that is missing or fails, or members it needs
/// that the spec does not hold. No value is guessed.
pub fn compute(spec: &Spec, rows: &[Row]) -> Result<Vec<Fact>, String> {
    let queries: BTreeMap<&str, &Value> = spec.facts.iter().map(|(k, q)| (k.as_str(), q)).collect();
    let mut done: BTreeMap<String, Result<Fact, String>> = BTreeMap::new();
    let mut out = Vec::new();
    let mut off = Vec::new();
    for (key, q) in &spec.facts {
        if !q["each"].is_null() {
            let members = match q["op"].as_str() {
                Some("minus") => minus_family(key, q, &queries, spec, rows),
                _ => family(key, q, spec, rows),
            };
            match members {
                Ok(fs) => out.extend(fs),
                Err(e) => off.push(e),
            }
            continue;
        }
        match fact(key, &queries, spec, rows, &mut done, &mut BTreeSet::new()) {
            Ok(f) => out.push(f),
            Err(e) => off.push(e),
        }
    }
    if off.is_empty() {
        exact_values(&mut out, rows);
        Ok(out)
    } else {
        Err(off.join("\n"))
    }
}

fn fact(
    key: &str,
    queries: &BTreeMap<&str, &Value>,
    spec: &Spec,
    rows: &[Row],
    done: &mut BTreeMap<String, Result<Fact, String>>,
    open: &mut BTreeSet<String>,
) -> Result<Fact, String> {
    if let Some(r) = done.get(key) {
        return r.clone();
    }
    let q = *queries
        .get(key)
        .ok_or_else(|| format!("{key}: no such fact is declared"))?;
    if !open.insert(key.to_string()) {
        return Err(format!("{key}: the fact depends on itself"));
    }
    let r = one(key, q, queries, spec, rows, done, open);
    open.remove(key);
    done.insert(key.to_string(), r.clone());
    r
}

fn one(
    key: &str,
    q: &Value,
    queries: &BTreeMap<&str, &Value>,
    spec: &Spec,
    rows: &[Row],
    done: &mut BTreeMap<String, Result<Fact, String>>,
    open: &mut BTreeSet<String>,
) -> Result<Fact, String> {
    if !q["each"].is_null() {
        return Err(format!(
            "{key}: a family gives one fact per code; name one as {key}.<code>"
        ));
    }
    let op = match &q["op"] {
        Value::Null => "value",
        Value::String(s) => s.as_str(),
        _ => return Err(format!("{key}: op is not a word")),
    };
    let mut f = Fact {
        key: key.to_string(),
        op: op.to_string(),
        v: f64::NAN,
        t: None,
        n: None,
        who: Vec::new(),
        fmt: String::new(),
        reads: Vec::new(),
        exact: None,
    };
    if matches!(op, "share" | "change" | "times" | "minus" | "plus") {
        let mut of = |side: &str| -> Result<f64, String> {
            let k = q[side]
                .as_str()
                .ok_or_else(|| format!("{key}: {op} names no fact as {side}"))?;
            let other = fact(k, queries, spec, rows, done, open)
                .map_err(|e| format!("{key}: {side} {k} fails ({e})"))?;
            Ok(other.v)
        };
        // owner 11-06: a difference or ratio is computed from the raw values, never from its operands as printed
        if q.get("of_printed").is_some() {
            return Err(format!(
                "{key}: of_printed is refused, a difference is computed from the raw values"
            ));
        }
        let (a, b) = (of("a")?, of("b")?);
        if b == 0.0 && matches!(op, "share" | "change" | "times") {
            return Err(format!("{key}: {op} divides by {}, which is 0", q["b"]));
        }
        f.v = match op {
            "share" | "times" => a / b,
            "change" => a / b - 1.0,
            "minus" => a - b,
            _ => a + b,
        };
        f.fmt = match &q["fmt"] {
            Value::Null => "pct".to_string(),
            v => word(key, v, "fmt")?,
        };
        f.reads = vec![
            format!("{FACT_SRC}{}", q["a"].as_str().unwrap_or_default()),
            format!("{FACT_SRC}{}", q["b"].as_str().unwrap_or_default()),
        ];
        return Ok(f);
    }
    if matches!(op, "per_year" | "cagr" | "line_at" | "reach_year") {
        return of_facts_over_years(key, q, op, f, queries, spec, rows, done, open);
    }
    if matches!(op, "step_max" | "first_above" | "spread" | "group_change") {
        return over_periods(key, q, op, f, spec, rows);
    }
    // a request constant (a level threshold the question gives): read from the question's words, never a row
    // (request_const_value: the span the question's own characters at `at`, its value the span's number); its unit the
    // table's (question_unit_fits over the page format's suffix and scale), so its value is in the rows' unit
    if op == "request_const" {
        let question = word(key, &q["question"], "question")?;
        let span = word(key, &q["span"], "span")?;
        let at = q["at"]
            .as_u64()
            .ok_or_else(|| format!("{key}: request_const has no whole number as at"))?
            as usize;
        f.v = request_const_value(key, &question, at, &span, &word(key, &q["value"], "value")?)?;
        f.fmt = word(key, &q["fmt"], "fmt")?;
        let (scale, _, suffix) = scaled(&f, &spec.fmts, &f.fmt)?;
        let chars: Vec<char> = question.chars().collect();
        let said = question_unit_after(&chars, at + span.chars().count());
        if !question_unit_fits(&said, &suffix, scale) {
            return Err(format!(
                "{key}: the question writes {span:?} in {said:?}, which is not the table's unit {suffix:?} at scale {scale}"
            ));
        }
        f.reads = vec![format!("{QUESTION_SRC}{span}")];
        return Ok(f);
    }
    // the members past a request constant (count_past: each code of `by` whose one row at `time` is more than, at least,
    // less than or at most the constant `thr`, by `cmp`), or the codes of a list that have a row (count_have: of `codes`,
    // those the rows hold at `time`), counted from the rows; a code read twice refuses, a code with no row is not past
    if matches!(op, "count_past" | "count_have") {
        let time = word(key, &q["time"], "time")?;
        let by = word(key, &q["by"], "by")?;
        let mut at: BTreeMap<String, f64> = BTreeMap::new();
        for r in select(key, rows, q)?.into_iter().filter(|r| r.time == time) {
            let code = r
                .dims
                .get(&by)
                .ok_or_else(|| format!("{key}: the row {} has no {by}", r.src))?;
            if at.insert(code.clone(), finite(key, r)?).is_some() {
                return Err(format!("{key}: {op} reads two rows of {code} at {time}"));
            }
            f.reads.push(r.src.clone());
        }
        if at.is_empty() {
            return Err(format!("{key}: {op} has no row at {time}"));
        }
        let mut hit: Vec<String> = if op == "count_past" {
            let cmp = word(key, &q["cmp"], "cmp")?;
            if !THRESHOLD_OPS.contains(&cmp.as_str()) {
                return Err(format!(
                    "{key}: cmp {cmp:?} is none of {}",
                    THRESHOLD_OPS.join(", ")
                ));
            }
            let t = word(key, &q["thr"], "thr")?;
            let line = fact(&t, queries, spec, rows, done, open)
                .map_err(|e| format!("{key}: thr {t} fails ({e})"))?;
            if line.op != "request_const" {
                return Err(format!(
                    "{key}: count_past holds its codes against {t}, which is no request constant"
                ));
            }
            at.iter()
                .filter(|(_, v)| match cmp.as_str() {
                    "gt" => **v > line.v,
                    "ge" => **v >= line.v,
                    "lt" => **v < line.v,
                    _ => **v <= line.v,
                })
                .map(|(c, _)| c.clone())
                .collect()
        } else {
            let codes = q["codes"]
                .as_array()
                .and_then(|a| {
                    a.iter()
                        .map(|c| c.as_str().map(str::to_string))
                        .collect::<Option<Vec<String>>>()
                })
                .ok_or_else(|| format!("{key}: count_have has no list of codes"))?;
            codes.into_iter().filter(|c| at.contains_key(c)).collect()
        };
        hit.sort();
        hit.dedup();
        f.v = hit.len() as f64;
        f.n = Some(at.len());
        f.who = hit;
        f.fmt = "n".to_string();
        return Ok(f);
    }
    if op == "count" {
        let members = members(key, spec)?;
        let time = word(key, &q["time"], "time")?;
        // a member counts when its value of a over its value of b is above `above`; or, with `below` and no b, when its own
        // value of a is under `below` (the members under a line: every member needs its row of a, none is skipped)
        let (line, under) = match (q["above"].as_f64(), q["below"].as_f64()) {
            (Some(x), None) => (x, false),
            (None, Some(x)) if q["b"].is_null() => (x, true),
            _ => {
                return Err(format!(
                    "{key}: count has no number as above (or below, with no b)"
                ))
            }
        };
        let by = match &q["by"] {
            Value::Null => PLACE_DIM.to_string(),
            v => word(key, v, "by")?,
        };
        // a later row of the same code takes the place of an earlier one, as the prototype's dict does
        let mut side = |s: &str| -> Result<BTreeMap<String, f64>, String> {
            let mut at = BTreeMap::new();
            for r in select(key, rows, &q[s])?
                .into_iter()
                .filter(|r| r.time == time)
            {
                let code = r
                    .dims
                    .get(&by)
                    .ok_or_else(|| format!("{key}: the row {} has no {by}", r.src))?;
                at.insert(code.clone(), finite(key, r)?);
                f.reads.push(r.src.clone());
            }
            Ok(at)
        };
        let num = side("a")?;
        // under a line there is no b: each member's value of a is read over 1
        let (den, side_b) = if under {
            (
                num.keys()
                    .map(|c| (c.clone(), 1.0))
                    .collect::<BTreeMap<String, f64>>(),
                "a",
            )
        } else {
            (side("b")?, "b")
        };
        if den.is_empty() {
            return Err(format!("{key}: count has no row of {side_b} at {time}"));
        }
        // a member with no row of b is not known to be under the line, so the count is not known: fail, never skip
        let gone: Vec<&str> = members
            .iter()
            .filter(|g| !den.contains_key(*g))
            .map(String::as_str)
            .collect();
        if !gone.is_empty() {
            return Err(format!(
                "{key}: count has no row of {side_b} at {time} for {}",
                gone.join(", ")
            ));
        }
        let mut hit: Vec<String> = members
            .iter()
            .filter(|g| {
                den.get(*g).is_some_and(|d| {
                    let r = num.get(*g).copied().unwrap_or(0.0) / d;
                    *d != 0.0 && (if under { r < line } else { r > line })
                })
            })
            .cloned()
            .collect();
        hit.sort();
        f.v = hit.len() as f64;
        f.who = hit;
        f.fmt = "n".to_string();
        return Ok(f);
    }
    f.fmt = word(key, &q["fmt"], "fmt")?;
    let picked = select(key, rows, q)?;
    match op {
        "mean" => {
            let within = word(key, &q["within"], "within")?;
            let at: Vec<&Row> = picked
                .into_iter()
                .filter(|r| r.time.starts_with(&within))
                .collect();
            if at.is_empty() {
                return Err(format!("{key}: mean has no row within {within}"));
            }
            f.v = sum(key, &at)? / at.len() as f64;
            f.n = Some(at.len());
            f.reads = at.iter().map(|r| r.src.clone()).collect();
        }
        "peak" | "low" | "last" => {
            let from = match &q["from"] {
                Value::Null => String::new(),
                v => word(key, v, "from")?,
            };
            // the window's last period, inclusive; none: every period from `from` on
            let to = match &q["to"] {
                Value::Null => None,
                v => Some(word(key, v, "to")?),
            };
            // each period's total over the rows, in the order the periods first appear
            let mut ser: Vec<(String, f64)> = Vec::new();
            for r in &picked {
                let v = finite(key, r)?;
                match ser.iter_mut().find(|(t, _)| *t == r.time) {
                    Some((_, s)) => *s += v,
                    None => ser.push((r.time.clone(), 0.0 + v)),
                }
            }
            ser.retain(|(t, _)| *t >= from && to.as_ref().is_none_or(|to| t <= to));
            let Some(first) = ser.first().cloned() else {
                return Err(format!("{key}: {op} has no row"));
            };
            // the first period that holds the most (least, the latest) wins a tie, as Python's max and min do
            let (t, v) = ser.iter().skip(1).fold(first, |best, (t, v)| {
                let better = match op {
                    "peak" => *v > best.1,
                    "low" => *v < best.1,
                    _ => *t > best.0,
                };
                if better {
                    (t.clone(), *v)
                } else {
                    best
                }
            });
            f.reads = picked
                .iter()
                .filter(|r| r.time == t)
                .map(|r| r.src.clone())
                .collect();
            f.v = v;
            f.t = Some(t);
        }
        "rest" => {
            let time = word(key, &q["time"], "time")?;
            let by = word(key, &q["by"], "by")?;
            let skip = q["skip"]
                .as_u64()
                .ok_or_else(|| format!("{key}: rest has no whole number as skip"))?
                as usize;
            let outside = q["not_eu"].as_bool().unwrap_or(false);
            let members = if outside {
                members(key, spec)?
            } else {
                &[][..]
            };
            let mut tot: Vec<(String, f64, Vec<String>)> = Vec::new();
            for r in picked.iter().filter(|r| r.time == time) {
                let k = r
                    .dims
                    .get(&by)
                    .ok_or_else(|| format!("{key}: the row {} has no {by}", r.src))?;
                if outside && (members.contains(k) || k == TOTAL_CODE) {
                    continue;
                }
                let v = finite(key, r)?;
                match tot.iter_mut().find(|(c, _, _)| c == k) {
                    Some((_, s, srcs)) => {
                        *s += v;
                        srcs.push(r.src.clone());
                    }
                    None => tot.push((k.clone(), 0.0 + v, vec![r.src.clone()])),
                }
            }
            if tot.is_empty() {
                return Err(format!("{key}: rest has no row at {time}"));
            }
            // largest first; a stable sort keeps codes of equal totals in the order they appear, as Python's sorted does
            tot.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal));
            let kept = tot.get(skip..).unwrap_or_default();
            f.v = kept.iter().fold(0.0, |s, (_, v, _)| s + v);
            f.n = Some(kept.iter().filter(|(_, v, _)| *v > 0.0).count());
            f.reads = kept
                .iter()
                .flat_map(|(_, _, s)| s.iter().cloned())
                .collect();
        }
        // how many of the selected rows hold 0 at `time`: the flows a picture leaves out as zero, each one read
        "zeros" => {
            let time = word(key, &q["time"], "time")?;
            let at: Vec<&Row> = picked
                .into_iter()
                .filter(|r| r.time == time && r.value == 0.0)
                .collect();
            if at.is_empty() {
                return Err(format!("{key}: zeros has no row of 0 at {time}"));
            }
            f.v = at.len() as f64;
            f.n = Some(at.len());
            f.reads = at.iter().map(|r| r.src.clone()).collect();
        }
        // how many pairs of the listed codes of two dimensions (`by`, `codes`: each the first's code with the second's) the
        // selected rows hold no row of at `time`, each pair named in `who` as <a>><b>; no row is read, so none is in `reads`
        "unrowed" => {
            let time = word(key, &q["time"], "time")?;
            let words = |v: &Value, what: &str| -> Result<Vec<String>, String> {
                v.as_array()
                    .map(|a| {
                        a.iter()
                            .filter_map(Value::as_str)
                            .map(str::to_string)
                            .collect::<Vec<_>>()
                    })
                    .filter(|w| Some(w.len()) == v.as_array().map(Vec::len))
                    .ok_or_else(|| format!("{key}: unrowed has no list of words as {what}"))
            };
            let by = words(&q["by"], "by")?;
            let codes = q["codes"]
                .as_array()
                .ok_or_else(|| format!("{key}: unrowed has no lists as codes"))?;
            let ([a, b], [ca, cb]) = (by.as_slice(), codes.as_slice()) else {
                return Err(format!(
                    "{key}: unrowed takes two dimensions and a code list for each"
                ));
            };
            let (ca, cb) = (words(ca, "codes")?, words(cb, "codes")?);
            let held = |x: &str, y: &str| {
                picked.iter().any(|r| {
                    r.time == time
                        && r.dims.get(a).map(String::as_str) == Some(x)
                        && r.dims.get(b).map(String::as_str) == Some(y)
                })
            };
            let who: Vec<String> = ca
                .iter()
                .flat_map(|x| cb.iter().map(move |y| (x, y)))
                .filter(|(x, y)| !held(x, y))
                .map(|(x, y)| format!("{x}>{y}"))
                .collect();
            if who.is_empty() {
                return Err(format!(
                    "{key}: unrowed finds a row of every pair at {time}"
                ));
            }
            f.v = who.len() as f64;
            f.n = Some(who.len());
            f.who = who;
        }
        // how many pairs of two dimensions (`by`) the registry leaves out (`pairs`, each [<code of the first>, <code of the
        // second>]), each named in `who` as <a>><b>; refused when the selected rows hold a row of one at `time` (the data
        // would contradict the registry) or when it names none
        "excluded" => {
            let time = word(key, &q["time"], "time")?;
            let by: Vec<&str> = q["by"]
                .as_array()
                .map(|a| a.iter().filter_map(Value::as_str).collect())
                .unwrap_or_default();
            let [a, b] = by.as_slice() else {
                return Err(format!("{key}: excluded takes two dimensions as by"));
            };
            let mut who = Vec::new();
            for pair in q["pairs"].as_array().into_iter().flatten() {
                let (Some(x), Some(y)) = (pair[0].as_str(), pair[1].as_str()) else {
                    return Err(format!(
                        "{key}: excluded has a pair that is no two codes: {pair}"
                    ));
                };
                let at = |r: &&&Row| {
                    r.time == time
                        && r.dims.get(*a).map(String::as_str) == Some(x)
                        && r.dims.get(*b).map(String::as_str) == Some(y)
                };
                if let Some(r) = picked.iter().find(at) {
                    return Err(format!(
                        "{key}: the registry leaves {x}>{y} out, and the row {} holds it",
                        r.src
                    ));
                }
                who.push(format!("{x}>{y}"));
            }
            if who.is_empty() {
                return Err(format!("{key}: excluded names no pair"));
            }
            f.v = who.len() as f64;
            f.n = Some(who.len());
            f.who = who;
        }
        // how many codes of `by` the selected rows hold at `time`: the places a chart draws, counted from its own rows
        "n" => {
            let time = word(key, &q["time"], "time")?;
            let by = word(key, &q["by"], "by")?;
            let mut codes: Vec<&String> = Vec::new();
            for r in picked.into_iter().filter(|r| r.time == time) {
                let code = r
                    .dims
                    .get(&by)
                    .ok_or_else(|| format!("{key}: the row {} has no {by}", r.src))?;
                if !codes.contains(&code) {
                    codes.push(code);
                }
                f.reads.push(r.src.clone());
            }
            if codes.is_empty() {
                return Err(format!("{key}: n has no row at {time}"));
            }
            f.v = codes.len() as f64;
            f.n = Some(codes.len());
        }
        // where `code` stands among the codes of `by` the selected rows hold at `time`, highest first: 1 and the number of
        // codes whose value there is above its own (a tie shares the place); refused when no row holds it
        "position" => {
            let time = word(key, &q["time"], "time")?;
            let by = word(key, &q["by"], "by")?;
            let code = word(key, &q["code"], "code")?;
            let mut at: Vec<(&String, f64)> = Vec::new();
            for r in picked.into_iter().filter(|r| r.time == time) {
                let c = r
                    .dims
                    .get(&by)
                    .ok_or_else(|| format!("{key}: the row {} has no {by}", r.src))?;
                let v = finite(key, r)?;
                match at.iter_mut().find(|(k, _)| *k == c) {
                    Some((_, s)) => *s += v,
                    None => at.push((c, 0.0 + v)),
                }
                f.reads.push(r.src.clone());
            }
            let own = at
                .iter()
                .find(|(c, _)| **c == code)
                .map(|(_, v)| *v)
                .ok_or_else(|| format!("{key}: position has no row of {code} at {time}"))?;
            f.v = (1 + at.iter().filter(|(_, v)| *v > own).count()) as f64;
            f.n = Some(at.len());
        }
        "value" => {
            let time = word(key, &q["time"], "time")?;
            let mut at: Vec<&Row> = picked.into_iter().filter(|r| r.time == time).collect();
            if let Some(dim) = q["not_eu"].as_str() {
                let members = members(key, spec)?;
                let mut kept = Vec::new();
                for r in at {
                    let code = r
                        .dims
                        .get(dim)
                        .ok_or_else(|| format!("{key}: the row {} has no {dim}", r.src))?;
                    if !members.contains(code) && code != TOTAL_CODE {
                        kept.push(r);
                    }
                }
                at = kept;
            }
            if at.is_empty() {
                return Err(format!("{key}: value has no row at {time}"));
            }
            f.v = sum(key, &at)?;
            f.reads = at.iter().map(|r| r.src.clone()).collect();
        }
        _ => return Err(format!("{key}: {op} is not an op")),
    }
    Ok(f)
}

/// The year of a fact that reads one period: its query's `time` as four digits. A fact with no such time has no year, so
/// a rate over it is refused, never assumed.
fn year_of(key: &str, k: &str, queries: &BTreeMap<&str, &Value>) -> Result<i32, String> {
    let q = queries
        .get(k)
        .ok_or_else(|| format!("{key}: {k} is not a declared fact"))?;
    let t = q["time"]
        .as_str()
        .ok_or_else(|| format!("{key}: {k} reads no one time, so it has no year"))?;
    if t.len() != 4 || !t.bytes().all(|b| b.is_ascii_digit()) {
        return Err(format!("{key}: the time of {k} ({t}) is not a year"));
    }
    t.parse::<i32>()
        .map_err(|_| format!("{key}: the time of {k} ({t}) is not a year"))
}

/// Facts over years (owner 11-22: a story is computed and simulated, each scenario named as one), each from facts the
/// page declares, their years from those facts' own times, never typed in:
/// - per_year: (a - b) over the years between them, a after b;
/// - cagr: (a / b) to the power 1 over those years, less 1, both above 0;
/// - line_at: `start` carried at the `rate` a year from its year to the year `at` (a straight line, a scenario);
/// - reach_year: the first whole year `start` carried at `rate` a year is at or above `target`; refused when the rate
///   is not above 0 or the year is past 2100.
///   Each names what it read in `reads`; `n` holds the years a rate or a line spans.
#[allow(clippy::too_many_arguments)]
fn of_facts_over_years(
    key: &str,
    q: &Value,
    op: &str,
    mut f: Fact,
    queries: &BTreeMap<&str, &Value>,
    spec: &Spec,
    rows: &[Row],
    done: &mut BTreeMap<String, Result<Fact, String>>,
    open: &mut BTreeSet<String>,
) -> Result<Fact, String> {
    let mut side = |s: &str| -> Result<(String, f64), String> {
        let k = q[s]
            .as_str()
            .ok_or_else(|| format!("{key}: {op} names no fact as {s}"))?;
        let other = fact(k, queries, spec, rows, done, open)
            .map_err(|e| format!("{key}: {s} {k} fails ({e})"))?;
        Ok((k.to_string(), other.v))
    };
    f.fmt = word(key, &q["fmt"], "fmt")?;
    match op {
        "per_year" | "cagr" => {
            let ((ka, a), (kb, b)) = (side("a")?, side("b")?);
            let (ya, yb) = (year_of(key, &ka, queries)?, year_of(key, &kb, queries)?);
            if ya <= yb {
                return Err(format!("{key}: {op} needs a ({ya}) after b ({yb})"));
            }
            let years = (ya - yb) as f64;
            f.v = if op == "per_year" {
                (a - b) / years
            } else {
                if a <= 0.0 || b <= 0.0 {
                    return Err(format!("{key}: cagr needs both values above 0"));
                }
                (a / b).powf(1.0 / years) - 1.0
            };
            f.n = Some((ya - yb) as usize);
            f.reads = vec![format!("{FACT_SRC}{ka}"), format!("{FACT_SRC}{kb}")];
        }
        "line_at" => {
            let ((ks, s), (kr, r)) = (side("start")?, side("rate")?);
            let ys = year_of(key, &ks, queries)?;
            let at = word(key, &q["at"], "at")?;
            let ya = at
                .parse::<i32>()
                .ok()
                .filter(|_| at.len() == 4)
                .ok_or_else(|| format!("{key}: at ({at}) is not a year"))?;
            if ya <= ys {
                return Err(format!(
                    "{key}: line_at needs at ({ya}) after the start ({ys})"
                ));
            }
            f.v = s + r * (ya - ys) as f64;
            f.n = Some((ya - ys) as usize);
            f.t = Some(at);
            f.reads = vec![format!("{FACT_SRC}{ks}"), format!("{FACT_SRC}{kr}")];
        }
        _ => {
            let ((ks, s), (kr, r), (kt, t)) = (side("start")?, side("rate")?, side("target")?);
            let ys = year_of(key, &ks, queries)?;
            let k = if s >= t {
                0
            } else if r > 0.0 {
                let q = (t - s) / r;
                // checked before the cast, so a huge quotient cannot wrap past the limit
                if !q.is_finite() || q > (2100 - ys) as f64 {
                    return Err(format!("{key}: the target is reached only past 2100"));
                }
                // a quotient a float puts a hair over a whole number (0.3 / 0.1) is that number; exact_values works the
                // year out again from the exact values and its year wins
                let whole = q.round();
                (if (q - whole).abs() <= 1e-9 * whole.abs().max(1.0) {
                    whole
                } else {
                    q.ceil()
                }) as i64
            } else {
                return Err(format!(
                    "{key}: at a rate of {r} a year the start never reaches the target"
                ));
            };
            let y = ys as i64 + k;
            if y > 2100 {
                return Err(format!(
                    "{key}: the target is reached only in {y}, past 2100"
                ));
            }
            f.v = y as f64;
            f.n = Some(k as usize);
            f.reads = vec![
                format!("{FACT_SRC}{ks}"),
                format!("{FACT_SRC}{kr}"),
                format!("{FACT_SRC}{kt}"),
            ];
        }
    }
    Ok(f)
}

/// Each period's total over rows, in time order (a period's string order is its time order: years, YYYY-MM, YYYY-S1).
fn period_totals(key: &str, picked: &[&Row]) -> Result<Vec<(String, f64)>, String> {
    let mut ser: BTreeMap<String, f64> = BTreeMap::new();
    for r in picked {
        *ser.entry(r.time.clone()).or_insert(0.0) += finite(key, r)?;
    }
    Ok(ser.into_iter().collect())
}

/// Facts over the periods of rows (owner 11-22), each read back from the rows it names:
/// - step_max: the largest rise from one period to the next within `from`..`to` (years only when one apart); `t` is the
///   later period;
/// - first_above: the first period within `from`..`to` where the rows of query `a` total more than those of query `b`
///   (each a table and filter); `v` is a's total there; refused when no period has both or a never passes b;
/// - spread: the population standard deviation of the members' values (codes of `by`) at `time`, every member read;
/// - group_change: the members ranked by value at `from` (highest first), the `part` ("top" or "bottom") `k` of them,
///   and the mean of each one's value at `to` less its value at `from`; `who` names them.
fn over_periods(
    key: &str,
    q: &Value,
    op: &str,
    mut f: Fact,
    spec: &Spec,
    rows: &[Row],
) -> Result<Fact, String> {
    f.fmt = word(key, &q["fmt"], "fmt")?;
    let window = |ser: Vec<(String, f64)>| -> Result<Vec<(String, f64)>, String> {
        let from = match &q["from"] {
            Value::Null => String::new(),
            v => word(key, v, "from")?,
        };
        let to = match &q["to"] {
            Value::Null => None,
            v => Some(word(key, v, "to")?),
        };
        Ok(ser
            .into_iter()
            .filter(|(t, _)| *t >= from && to.as_ref().is_none_or(|to| t <= to))
            .collect())
    };
    match op {
        "step_max" => {
            let picked = select(key, rows, q)?;
            let ser = window(period_totals(key, &picked)?)?;
            // a step is one period to the next (a year, YYYY-MM, YYYY-Qn, YYYY-Sn): a gap in the rows is no step, and a
            // period written any other way is no step either (review 11-22)
            let next_year = |a: &str, b: &str| {
                let parts = |p: &str| -> Option<(i32, char, i32)> {
                    let y = p.get(0..4)?.parse::<i32>().ok()?;
                    match p.len() {
                        4 => Some((y, 'Y', 0)),
                        7 if &p[4..5] == "-" && p[5..].bytes().all(|b| b.is_ascii_digit()) => {
                            Some((y, 'M', p[5..].parse().ok()?))
                        }
                        7 if &p[4..6] == "-Q" => Some((y, 'Q', p[6..].parse().ok()?)),
                        7 if &p[4..6] == "-S" => Some((y, 'S', p[6..].parse().ok()?)),
                        _ => None,
                    }
                };
                let per = |c: char| match c {
                    'Y' => 1,
                    'M' => 12,
                    'Q' => 4,
                    _ => 2,
                };
                match (parts(a), parts(b)) {
                    (Some((ya, ca, pa)), Some((yb, cb, pb))) if ca == cb => {
                        let n = per(ca);
                        let ia = ya * n + if ca == 'Y' { 0 } else { pa - 1 };
                        let ib = yb * n + if cb == 'Y' { 0 } else { pb - 1 };
                        ib == ia + 1
                    }
                    _ => false,
                }
            };
            let best = ser
                .windows(2)
                .filter(|w| next_year(&w[0].0, &w[1].0))
                .map(|w| (w[1].0.clone(), w[0].0.clone(), w[1].1 - w[0].1))
                .fold(None::<(String, String, f64)>, |b, s| match b {
                    Some(b) if b.2 >= s.2 => Some(b),
                    _ => Some(s),
                })
                .ok_or_else(|| format!("{key}: step_max needs two periods"))?;
            f.v = best.2;
            f.reads = picked
                .iter()
                .filter(|r| r.time == best.0 || r.time == best.1)
                .map(|r| r.src.clone())
                .collect();
            f.t = Some(best.0);
        }
        "first_above" => {
            let (qa, qb) = (&q["a"], &q["b"]);
            let (pa, pb) = (select(key, rows, qa)?, select(key, rows, qb)?);
            let sa = window(period_totals(key, &pa)?)?;
            let sb: BTreeMap<String, f64> = period_totals(key, &pb)?.into_iter().collect();
            let hit = sa
                .iter()
                .find(|(t, v)| sb.get(t).is_some_and(|w| v > w))
                .cloned()
                .ok_or_else(|| format!("{key}: a never totals more than b in the window"))?;
            f.v = hit.1;
            f.reads = pa
                .iter()
                .chain(pb.iter())
                .filter(|r| r.time == hit.0)
                .map(|r| r.src.clone())
                .collect();
            f.t = Some(hit.0);
        }
        "spread" | "group_change" => {
            let members = members(key, spec)?;
            let by = word(key, &q["by"], "by")?;
            let picked = select(key, rows, q)?;
            let at =
                |time: &str, reads: &mut Vec<String>| -> Result<BTreeMap<String, f64>, String> {
                    let mut m = BTreeMap::new();
                    for r in picked.iter().filter(|r| r.time == time) {
                        let code = r
                            .dims
                            .get(&by)
                            .ok_or_else(|| format!("{key}: the row {} has no {by}", r.src))?;
                        if members.contains(code) {
                            *m.entry(code.clone()).or_insert(0.0) += finite(key, r)?;
                            reads.push(r.src.clone());
                        }
                    }
                    let gone: Vec<&str> = members
                        .iter()
                        .filter(|g| !m.contains_key(*g))
                        .map(String::as_str)
                        .collect();
                    if gone.is_empty() {
                        Ok(m)
                    } else {
                        Err(format!("{key}: no row at {time} for {}", gone.join(", ")))
                    }
                };
            if op == "spread" {
                let time = word(key, &q["time"], "time")?;
                let m = at(&time, &mut f.reads)?;
                let n = m.len() as f64;
                let mean = m.values().sum::<f64>() / n;
                f.v = (m.values().map(|v| (v - mean).powi(2)).sum::<f64>() / n).sqrt();
                f.n = Some(m.len());
            } else {
                let (from, to) = (word(key, &q["from"], "from")?, word(key, &q["to"], "to")?);
                let part = word(key, &q["part"], "part")?;
                let k = q["k"].as_u64().filter(|k| *k > 0).ok_or_else(|| {
                    format!("{key}: group_change has no whole number above 0 as k")
                })? as usize;
                let (a, b) = (at(&from, &mut f.reads)?, at(&to, &mut f.reads)?);
                if k > a.len() {
                    return Err(format!(
                        "{key}: k ({k}) is more than the {} members",
                        a.len()
                    ));
                }
                // highest first; a tie keeps code order (BTreeMap order), stable
                let mut ranked: Vec<(&String, f64)> = a.iter().map(|(c, v)| (c, *v)).collect();
                ranked.sort_by(|x, y| y.1.partial_cmp(&x.1).unwrap_or(std::cmp::Ordering::Equal));
                let group: Vec<&String> = match part.as_str() {
                    "top" => ranked.iter().take(k).map(|(c, _)| *c).collect(),
                    "bottom" => ranked.iter().rev().take(k).map(|(c, _)| *c).collect(),
                    _ => return Err(format!("{key}: part ({part}) is not top or bottom")),
                };
                f.v = group.iter().map(|c| b[*c] - a[*c]).sum::<f64>() / k as f64;
                f.n = Some(k);
                let mut who: Vec<String> = group.into_iter().cloned().collect();
                who.sort();
                f.who = who;
            }
        }
        _ => return Err(format!("{key}: {op} is not an op")),
    }
    Ok(f)
}

/// A family member's format: the family's `fmt_each.<code>` when it names one (a printed difference's operand printed with
/// one decimal more, next_tree_gen printed_raise), else the family's own.
/// A value as a format of `scale` and `dec` decimals prints it, read back in the value's own unit (0.5678 at 100, 2: 0.57).
pub(crate) fn printed_value(x: f64, scale: f64, dec: usize) -> Option<f64> {
    if !x.is_finite() || scale == 0.0 {
        return None;
    }
    format!("{:.dec$}", x * scale)
        .parse::<f64>()
        .ok()
        .map(|p| p / scale)
}

fn member_fmt(q: &Value, code: &str, fmt: &str) -> String {
    q["fmt_each"][code].as_str().unwrap_or(fmt).to_string()
}

/// A family: one value fact per code of its `each` dimension among the rows at its time (that code's one row there),
/// keyed `<family>.<code>`, in the order the codes first appear. With `not_eu` (a dimension) the member codes and the
/// aggregate of that dimension are left out, as a value's are. Err for an op other than value, a row set with no row,
/// or a code with more than one row at that time (the filter must leave one row per code: a sum would not be the
/// line the leaf draws).
fn family(key: &str, q: &Value, spec: &Spec, rows: &[Row]) -> Result<Vec<Fact>, String> {
    if !q["op"].is_null() && q["op"].as_str() != Some("value") {
        return Err(format!("{key}: a family (each) takes op value"));
    }
    let each = word(key, &q["each"], "each")?;
    let time = word(key, &q["time"], "time")?;
    let fmt = word(key, &q["fmt"], "fmt")?;
    let outside = match &q["not_eu"] {
        Value::Null => None,
        v => Some((word(key, v, "not_eu")?, members(key, spec)?)),
    };
    let mut by: Vec<(String, Vec<&Row>)> = Vec::new();
    for r in select(key, rows, q)?.into_iter().filter(|r| r.time == time) {
        let code = r
            .dims
            .get(&each)
            .ok_or_else(|| format!("{key}: the row {} has no {each}", r.src))?;
        if let Some((dim, members)) = &outside {
            let c = r
                .dims
                .get(dim)
                .ok_or_else(|| format!("{key}: the row {} has no {dim}", r.src))?;
            if members.contains(c) || c == TOTAL_CODE {
                continue;
            }
        }
        if let Some((_, rs)) = by.iter().find(|(c, _)| c == code) {
            return Err(format!(
                "{key}: the code {code} has more than one row at {time} ({}, {}); filter to one row per code",
                rs[0].src, r.src
            ));
        }
        by.push((code.clone(), vec![r]));
    }
    if by.is_empty() {
        return Err(format!("{key}: the family has no row at {time}"));
    }
    by.into_iter()
        .map(|(code, rs)| {
            Ok(Fact {
                key: format!("{key}.{code}"),
                op: "value".to_string(),
                v: sum(key, &rs)?,
                t: None,
                n: None,
                who: Vec::new(),
                fmt: member_fmt(q, &code, &fmt),
                reads: rs.iter().map(|r| r.src.clone()).collect(),
                exact: None,
            })
        })
        .collect()
}

/// A family of differences: per code of its `each` dimension, family `a`'s member less family `b`'s (`{"op": "minus",
/// "each": dim, "a": family, "b": family, "fmt": format}`), keyed `<family>.<code>` in `a`'s order, each reading
/// `fact:<a>.<code>` and `fact:<b>.<code>`. Err when `a` or `b` is no declared value family over the same dimension, either
/// fails, or a code of either has no member in the other: no code is left out and no value guessed.
fn minus_family(
    key: &str,
    q: &Value,
    queries: &BTreeMap<&str, &Value>,
    spec: &Spec,
    rows: &[Row],
) -> Result<Vec<Fact>, String> {
    let each = word(key, &q["each"], "each")?;
    let fmt = word(key, &q["fmt"], "fmt")?;
    let side = |s: &str| -> Result<(String, Vec<(String, f64)>), String> {
        let k = word(key, &q[s], s)?;
        let of = queries
            .get(k.as_str())
            .filter(|of| of["each"].as_str() == Some(each.as_str()))
            .ok_or_else(|| format!("{key}: minus names no family over {each} as {s} ({k})"))?;
        let members =
            family(&k, of, spec, rows).map_err(|e| format!("{key}: {s} {k} fails ({e})"))?;
        // a member's key is <family>.<code>
        let codes = members
            .into_iter()
            .map(|f| (f.key[k.len() + 1..].to_string(), f.v))
            .collect();
        Ok((k, codes))
    };
    let ((a, of_a), (b, of_b)) = (side("a")?, side("b")?);
    if let Some((code, _)) = of_b.iter().find(|(c, _)| !of_a.iter().any(|(k, _)| k == c)) {
        return Err(format!("{key}: {b} has {code}, {a} has not"));
    }
    of_a.into_iter()
        .map(|(code, va)| {
            let vb = of_b
                .iter()
                .find(|(c, _)| *c == code)
                .map(|(_, v)| *v)
                .ok_or_else(|| format!("{key}: {a} has {code}, {b} has not"))?;
            Ok(Fact {
                key: format!("{key}.{code}"),
                op: "minus".to_string(),
                v: va - vb,
                t: None,
                n: None,
                who: Vec::new(),
                fmt: member_fmt(q, &code, &fmt),
                reads: vec![
                    format!("{FACT_SRC}{a}.{code}"),
                    format!("{FACT_SRC}{b}.{code}"),
                ],
                exact: None,
            })
        })
        .collect()
}

/// The rows of a query's table that its filter keeps (a dimension and one code, or a list of codes), in request order.
fn select<'r>(key: &str, rows: &'r [Row], q: &Value) -> Result<Vec<&'r Row>, String> {
    let table = word(key, &q["table"], "table")?;
    let mut want: Vec<(&str, Vec<&str>)> = Vec::new();
    if let Some(filter) = q.get("filter") {
        let filter = filter
            .as_object()
            .ok_or_else(|| format!("{key}: filter is not a map of dimensions"))?;
        for (dim, codes) in filter {
            let codes = match codes {
                Value::String(c) => vec![c.as_str()],
                Value::Array(a) => a
                    .iter()
                    .map(Value::as_str)
                    .collect::<Option<Vec<_>>>()
                    .ok_or_else(|| format!("{key}: the codes of {dim} are not words"))?,
                _ => return Err(format!("{key}: the codes of {dim} are not words")),
            };
            want.push((dim, codes));
        }
    }
    let mut out = Vec::new();
    for r in rows.iter().filter(|r| r.table == table) {
        let mut keep = true;
        for (dim, codes) in &want {
            let code = r
                .dims
                .get(*dim)
                .ok_or_else(|| format!("{key}: the row {} has no {dim}", r.src))?;
            keep &= codes.contains(&code.as_str());
        }
        if keep {
            out.push(r);
        }
    }
    Ok(out)
}

fn word(key: &str, v: &Value, field: &str) -> Result<String, String> {
    v.as_str()
        .map(str::to_string)
        .ok_or_else(|| format!("{key}: {field} is not a word"))
}

fn members<'s>(key: &str, spec: &'s Spec) -> Result<&'s [String], String> {
    spec.members
        .as_deref()
        .ok_or_else(|| format!("{key}: needs the member list, which the spec does not hold"))
}

fn finite(key: &str, r: &Row) -> Result<f64, String> {
    if r.value.is_finite() {
        Ok(r.value)
    } else {
        Err(format!("{key}: the row {} holds no number", r.src))
    }
}

/// A total added in row order from 0, as Python's sum does.
fn sum(key: &str, rows: &[&Row]) -> Result<f64, String> {
    rows.iter().try_fold(0.0, |s, r| Ok(s + finite(key, r)?))
}

/// A fact's text: `pct` a whole percent of its size (unless `bare`, with "%"), `n` a whole number, `x` one decimal, any other format its `scale`,
/// `dec` places with a comma between thousands and (unless `bare`) its `suffix`. Err for a format the spec does not hold.
pub fn text(f: &Fact, fmts: &Value, bare: bool) -> Result<String, String> {
    // a request constant prints as the question writes it, character for character (no comma, place or word added), its
    // format's suffix after it (request_const_text)
    if f.op == "request_const" {
        let span = request_span(f)?;
        return Ok(if bare {
            span
        } else {
            request_const_text(&span, &scaled(f, fmts, &f.fmt)?.2)
        });
    }
    Ok(match f.fmt.as_str() {
        "pct" => {
            let s = match f
                .exact
                .and_then(|e| e.abs().mul(Exact::int(100)))
                .and_then(|e| fixed_exact(e, 0, false))
            {
                Some(s) => s,
                None => fixed(f.v.abs() * 100.0, 0, false),
            };
            if bare {
                s
            } else {
                s + "%"
            }
        }
        "n" => rounded(f, 1.0, 0, false),
        "x" => rounded(f, 1.0, 1, false),
        k => {
            let m = scaled(f, fmts, k)?;
            let s = rounded(f, m.0, m.1, true);
            if bare {
                s
            } else {
                s + &m.2
            }
        }
    })
}

/// A format's scale, places and suffix; Err when the spec does not hold it.
fn scaled(f: &Fact, fmts: &Value, k: &str) -> Result<(f64, usize, String), String> {
    let m = fmts
        .get(k)
        .filter(|m| m.is_object())
        .ok_or_else(|| format!("{}: the format {k} is not in the spec", f.key))?;
    Ok((
        m.get("scale").and_then(Value::as_f64).unwrap_or(1.0),
        m.get("dec").and_then(Value::as_u64).unwrap_or(0) as usize,
        m.get("suffix")
            .and_then(Value::as_str)
            .unwrap_or_default()
            .to_string(),
    ))
}

/// A number with `dec` places, rounded on its exact decimal expansion with a tie to the even digit, a minus on a negative
/// value unless it rounds to 0, and a comma between thousands when `sep`: what Python's `f"{x:,.{dec}f}"` prints, but for the
/// minus of a value that rounds to 0 (a printed "-0.0" says a sign no reader can use).
fn fixed(x: f64, dec: usize, sep: bool) -> String {
    // an f64 has at most 1074 binary places, so 1100 decimal places print it exactly
    let exact = format!("{:.1100}", x.abs());
    let (whole, places) = exact.split_once('.').unwrap_or((exact.as_str(), ""));
    let mut digits: Vec<u8> = whole
        .bytes()
        .chain(places.bytes().take(dec))
        .map(|b| b - b'0')
        .collect();
    let rest = places.as_bytes().get(dec..).unwrap_or_default();
    let up = match rest.first() {
        Some(b'6'..=b'9') => true,
        Some(b'5') => {
            rest[1..].iter().any(|b| *b != b'0') || digits.last().is_some_and(|d| d % 2 == 1)
        }
        _ => false,
    };
    if up {
        let mut i = digits.len();
        loop {
            if i == 0 {
                digits.insert(0, 1);
                break;
            }
            i -= 1;
            if digits[i] == 9 {
                digits[i] = 0;
            } else {
                digits[i] += 1;
                break;
            }
        }
    }
    let sign = if x.is_sign_negative() && digits.iter().any(|d| *d != 0) {
        "-"
    } else {
        ""
    };
    let cut = digits.len() - dec;
    let mut int: String = digits[..cut].iter().map(|d| char::from(b'0' + d)).collect();
    if sep {
        let mut grouped = String::new();
        for (i, c) in int.chars().enumerate() {
            if i > 0 && (int.len() - i).is_multiple_of(3) {
                grouped.push(',');
            }
            grouped.push(c);
        }
        int = grouped;
    }
    let frac: String = digits[cut..].iter().map(|d| char::from(b'0' + d)).collect();
    if dec == 0 {
        format!("{sign}{int}")
    } else {
        format!("{sign}{int}.{frac}")
    }
}

/// The words of a half year, the first and the second, as a page prints them inside "{y} 年{h}半年" (the leaves' word table
/// runtime/leaves_py/words.zh.json, half.1 and half.2, holds the same): a half is printed as a ledger entry like a month's
/// number, so the page check reads which half it names.
pub const HALF_WORDS: [&str; 2] = ["上", "下"];

/// A period as the page names it: `2022-S1` the first half of 2022, `2022-03` its third month, `2022` the year.
pub fn tlabel(t: &str) -> Result<String, String> {
    if let Some((y, h)) = t.split_once("-S") {
        return match h {
            "1" => Ok(format!("{y} 年上半年")),
            "2" => Ok(format!("{y} 年下半年")),
            _ => Err(format!("the period {t:?} is no half year")),
        };
    }
    if let Some((y, m)) = t.split_once('-') {
        let m: u32 = m
            .parse()
            .map_err(|_| format!("the period {t:?} is no month"))?;
        return Ok(format!("{y} 年 {m} 月"));
    }
    Ok(format!("{t} 年"))
}

/// One of a fact's ledger entries as a number of the page: its text, its bare number, its period (with the spec's time
/// prefix) or one part of the period. Err when the format is not in the spec, the fact has no period, or the period has
/// no such part (a year has no month, a month no half).
pub fn num(f: &Fact, fmts: &Value, part: Part) -> Result<Num, String> {
    let src = |tail: &str| format!("{FACT_SRC}{}{tail}", f.key);
    Ok(match part {
        Part::Text => Num {
            src: src(""),
            value: f.v,
            text: text(f, fmts, false)?,
        },
        Part::Bare => Num {
            src: src(".n"),
            value: f.v,
            text: text(f, fmts, true)?,
        },
        Part::Period => {
            let t =
                f.t.as_deref()
                    .ok_or_else(|| format!("{}: the fact has no period", f.key))?;
            let prefix = fmts["time"]["prefix"].as_str().unwrap_or_default();
            Num {
                src: src(".t"),
                value: t.get(..4).and_then(|y| y.parse().ok()).unwrap_or(f64::NAN),
                text: format!("{prefix}{}", tlabel(t)?),
            }
        }
        Part::Year | Part::Month | Part::Half => {
            let t =
                f.t.as_deref()
                    .ok_or_else(|| format!("{}: the fact has no period", f.key))?;
            let (tail, piece) = match (part, t.split_once('-')) {
                (Part::Year, _) => ("y", Some(t.split('-').next().unwrap_or(t))),
                (Part::Half, Some((_, h))) => ("h", h.strip_prefix('S')),
                (Part::Month, Some((_, m))) if !m.starts_with('S') => ("m", Some(m)),
                _ => ("", None),
            };
            let v: u32 = piece
                .and_then(|p| p.parse().ok())
                .filter(|v| part != Part::Half || (1..=2).contains(v))
                .ok_or_else(|| format!("{}: the period {t:?} has no such part", f.key))?;
            Num {
                src: src(&format!(".t.{tail}")),
                value: f64::from(v),
                text: if part == Part::Half {
                    HALF_WORDS[v as usize - 1].to_string()
                } else {
                    v.to_string()
                },
            }
        }
    })
}

/// A value fact's display part (`fact:<key>.r`): its number alone at the places three significant digits need (a whole
/// number from 100 up), never more than its format's, with a comma between thousands; None when that is its format's own
/// places (the page prints `.n`) or it is no value fact in a scaled format. Err for a format the spec does not hold.
pub fn display(f: &Fact, fmts: &Value) -> Result<Option<Num>, String> {
    if f.op != "value" || matches!(f.fmt.as_str(), "pct" | "n" | "x") {
        return Ok(None);
    }
    let (scale, dec, _) = scaled(f, fmts, &f.fmt)?;
    let x = f.v * scale;
    if !x.is_finite() {
        return Ok(None);
    }
    let whole = if x.abs() >= 1.0 {
        fixed(x.abs().trunc(), 0, false).len()
    } else {
        0
    };
    let places = dec.min(3usize.saturating_sub(whole));
    Ok((places < dec).then(|| Num {
        src: format!("{FACT_SRC}{}.r", f.key),
        value: f.v,
        text: rounded(f, scale, places, true),
    }))
}

/// The large-number units a group of numbers may print in (GB/T 15835-2011 5.3: a large number may take wan (10^4) and yi (10^8) as its
/// units, the rest in Arabic digits): (word, step, from, places). A group takes a unit when every number of it is `from` or
/// more, so each keeps three significant digits at `places` (10.0 wan (10^4), 1.00 yi (10^8), as a display part keeps three); the larger
/// unit first. Vocabulary: a leaf never prints these words itself, the ledger's width parts hold them (width_parts).
pub const BIG_UNITS: [(&str, f64, f64, usize); 2] = [("亿", 1e8, 1e8, 2), ("万", 1e4, 1e5, 1)];

/// The words a unit opens with that are a magnitude of its own ("million cubic metres", "thousand tonnes of oil equivalent", "wan people", "hundred million US dollars"): such a unit takes no
/// large-number unit, as 24.2 wan-thousand-tonnes reads as no number.
pub const MAGNITUDE_WORDS: [char; 5] = ['十', '百', '千', '万', '亿'];

/// The units that open with qian (1000) as an SI prefix on a base unit (kilogram, kilometre, kilowatt, kilojoule, kilocalorie), not a
/// magnitude word: wan-kilowatt-hours and yi-kilowatt-hours are how energy statistics write them.
pub const SI_PREFIXED: [&str; 5] = ["千克", "千米", "千瓦", "千焦", "千卡"];

/// The suffix a format's `suffix` takes in a large-number unit `word` (" gigawatt-hours" in wan (10^4): " wan-gigawatt-hours"; no suffix: " wan (10^4)"); none
/// for a percent, percentage points, a suffix of signs only, or a unit with a magnitude of its own (MAGNITUDE_WORDS, but for
/// SI_PREFIXED).
fn big_suffix(suffix: &str, word: &str) -> Option<String> {
    let words = suffix.trim();
    if words.contains('%') || words.contains('\u{ff05}') || words.contains("百分点") {
        return None;
    }
    if !words.is_empty() && !words.chars().any(char::is_alphanumeric) {
        return None;
    }
    if words.starts_with(MAGNITUDE_WORDS) && !SI_PREFIXED.iter().any(|p| words.starts_with(p)) {
        return None;
    }
    Some(format!(" {word}{words}"))
}

/// How near a whole number a value must be, relative (at least 1), to print as one when it has no exact value.
const WHOLE_TOL: f64 = 1e-9;

/// Whether a fact's value times `scale` is a whole number: on its exact value when it has one, else on the float within
/// WHOLE_TOL. A value that only rounds to a whole (1,290,450.04 at one place) is none.
fn whole(f: &Fact, scale: f64) -> bool {
    match f.exact.and_then(|e| e.mul(Exact::of(scale)?)) {
        Some(e) => e.d == 1,
        None => {
            let x = f.v * scale;
            x.is_finite() && (x - x.round()).abs() <= WHOLE_TOL * x.abs().max(1.0)
        }
    }
}

/// The two sides a fact may print on, each with display groups of its own: (the query's field that names the fact's group on
/// that side, the tail of its number alone, the tail of its number with the group's unit). The words (`group`: the numbers
/// one sentence, one set of notes or the header's big numbers prints, each with its unit beside it) and the pictures
/// (`leaf_group`: the numbers one leaf prints, its labels and claims) are never one group, so a sentence's numbers are never
/// held to a picture's width; a fact both print has a width on each side, one width a group on each.
pub const GROUP_SIDES: [(&str, &str, &str); 2] =
    [("group", ".w", ".wu"), ("leaf_group", ".p", ".pu")];

/// No false precision (newspaper style: a number is given no more places than its size makes worth reading), in the words and
/// in the pictures alike: a display group whose largest number is WHOLE_FROM or more in its printed unit (its large-number
/// unit's, when it takes one) prints every number of it whole (648,308, 570,904, 129 wan (10^4)), one whose largest is under it at
/// FEW_PLACES places at most (17.0%, 4.0, 2.5 yi (10^8)); never more places than its format, or its large-number unit, gives, and
/// none when every number of it is whole. One width a group: the largest number sets it for all. An axis's ticks are not a
/// group: they print at their step's places (ticks).
pub const WHOLE_FROM: f64 = 100.0;
/// The places a display group under WHOLE_FROM prints at most.
pub const FEW_PLACES: usize = 1;

/// A fact's display group on one side (GROUP_SIDES: `"<field>": {"id": <name>, "big": <bool>}` on its query, or on its
/// family's for a family member): the numbers a leaf prints side by side (one sentence, one picture), which the leaf picks;
/// `big` says the leaf prints every one of them with its unit (never bare beside a unit printed elsewhere), so the group
/// may take a large-number unit. None when the query names none; Err for a group that is no such object.
fn group_of(spec: &Spec, key: &str, field: &str) -> Result<Option<(String, bool)>, String> {
    let def = |k: &str| spec.facts.iter().find(|(d, _)| d == k).map(|(_, q)| q);
    let q = def(key).or_else(|| {
        key.rsplit_once('.')
            .and_then(|(family, _)| def(family))
            .filter(|q| !q["each"].is_null())
    });
    let Some(g) = q.map(|q| &q[field]).filter(|g| !g.is_null()) else {
        return Ok(None);
    };
    match (g["id"].as_str(), &g["big"], g.as_object().map(|o| o.len())) {
        (Some(id), Value::Bool(big), Some(2)) if !id.is_empty() => Ok(Some((id.to_string(), *big))),
        _ => Err(format!(
            "{key}: its {field} {g} is no {{\"id\": a name, \"big\": true or false}}"
        )),
    }
}

/// A fact's query by its key: its own declaration, or a family member's (`<family>.<code>`): its family's at its code on the
/// family's `each` dimension, `each` removed. None for a key the spec declares neither way.
pub fn fact_query(spec: &Spec, key: &str) -> Option<Value> {
    let def = |k: &str| spec.facts.iter().find(|(d, _)| d == k).map(|(_, q)| q);
    if let Some(q) = def(key) {
        return Some(q.clone());
    }
    let (family, code) = key.rsplit_once('.')?;
    let mut q = def(family)?.clone();
    let dim = q["each"].as_str()?.to_string();
    q["filter"][dim.as_str()] = json!(code);
    q.as_object_mut()?.remove("each");
    Some(q)
}

/// The one data row a fact reads, written `<table> <time> <dim>=<code>,...` (the dimensions in order), or None when it reads
/// no single row: its query (fact_query) is a single value (op none or "value", no `each`, no `not_eu`) at one time with
/// every filtered dimension at one code (a word, or a list of one). Two keys of one row print one number on a page
/// (next_ledger check_units_bound); findings.data_row is its mirror on the second layer.
pub fn data_row(spec: &Spec, key: &str) -> Option<String> {
    let q = fact_query(spec, key)?;
    let single =
        (q["op"].is_null() || q["op"] == "value") && q["each"].is_null() && q["not_eu"].is_null();
    let (Some(table), Some(time)) = (q["table"].as_str(), q["time"].as_str()) else {
        return None;
    };
    if !single {
        return None;
    }
    let mut at: BTreeMap<&str, &str> = BTreeMap::new();
    if let Some(filter) = q.get("filter").filter(|f| !f.is_null()) {
        for (dim, codes) in filter.as_object()? {
            let code = match codes {
                Value::String(c) => c.as_str(),
                Value::Array(cs) if cs.len() == 1 => cs[0].as_str()?,
                _ => return None,
            };
            at.insert(dim.as_str(), code);
        }
    }
    let filter: Vec<String> = at.iter().map(|(d, c)| format!("{d}={c}")).collect();
    Some(format!("{table} {time} {}", filter.join(",")))
}

/// Whether the sums a display group prints add up when its numbers print whole (`members`, each with its scale, in the
/// group's unit `step`): each member that is a plus or a minus of two other members (its reads) has its operands rounded
/// make its value rounded (a + b; b + the difference = a), and each member that is a value over a list of codes on one
/// dimension has the members that are values over parts of that list (the same op, table, time and other codes; together
/// every code of it, none twice, two or more) sum rounded to its value rounded. A sum is declared so (compute has no op
/// sum: a total is a value over its members' codes); a part may be a family's member (`<family>.<code>`, its family's
/// query at that code). An aggregate row (TOTAL, a parts table's total, EU27_2020) is one code, not a list, so it is never
/// read as the sum of the members (it need not be their sum exactly), nor is a list holding a total row (total_row). False
/// names a group whose parts rounded do not make its rounded total (120, 130 and 251 from 120.4, 130.4 and 250.8): it keeps
/// FEW_PLACES (width_parts).
fn adds_up(spec: &Spec, members: &[(&Fact, f64, usize, String)], step: f64) -> bool {
    let query = |k: &str| fact_query(spec, k);
    let at = |key: &str| -> Option<i128> {
        let (f, scale, ..) = members.iter().find(|(f, ..)| f.key == key)?;
        let x: f64 = rounded(f, scale / step, 0, false).parse().ok()?;
        Some(x as i128)
    };
    let codes = |v: &Value| -> Option<Vec<String>> {
        match v {
            Value::String(c) => Some(vec![c.clone()]),
            Value::Array(cs) => cs.iter().map(|c| c.as_str().map(str::to_string)).collect(),
            _ => None,
        }
    };
    // a single value (a family's query stands for its members, each read at its code)
    let value = |q: &Value| (q["op"].is_null() || q["op"] == "value") && q["each"].is_null();
    for (f, ..) in members {
        // a plus or a minus of two members of the group
        if let ("plus" | "minus", [a, b]) = (f.op.as_str(), &f.reads[..]) {
            let (a, b) = (a.strip_prefix(FACT_SRC), b.strip_prefix(FACT_SRC));
            if let (Some(a), Some(b), Some(r)) = (a.and_then(at), b.and_then(at), at(&f.key)) {
                if (f.op == "plus" && a + b != r) || (f.op == "minus" && b + r != a) {
                    return false;
                }
            }
        }
        // a value over a list of codes and the members over its parts
        let Some(q) = query(&f.key).filter(|q| value(q)) else {
            continue;
        };
        let Some(fw) = q["filter"].as_object() else {
            continue;
        };
        let table = q["table"].as_str().unwrap_or_default();
        for (dim, list) in fw {
            let Some(mut all) = codes(list).filter(|c| {
                c.len() > 1
                    && !c
                        .iter()
                        .any(|c| crate::next_ledger::total_row(table, dim, c))
            }) else {
                continue;
            };
            let (mut got, mut sum, mut parts) = (Vec::new(), 0i128, 0);
            for (p, ..) in members.iter().filter(|(p, ..)| p.key != f.key) {
                let Some(pq) = query(&p.key).filter(|pq| value(pq)) else {
                    continue;
                };
                let Some(fp) = pq["filter"].as_object() else {
                    continue;
                };
                let same = pq["table"] == q["table"]
                    && pq["time"] == q["time"]
                    && fp.len() == fw.len()
                    && fw.iter().all(|(k, v)| k == dim || fp.get(k) == Some(v));
                let Some(pc) = fp.get(dim).and_then(codes).filter(|_| same) else {
                    continue;
                };
                if let (true, Some(v)) = (pc.iter().all(|c| all.contains(c)), at(&p.key)) {
                    got.extend(pc);
                    sum += v;
                    parts += 1;
                }
            }
            got.sort();
            all.sort();
            if parts >= 2 && got == all && at(&f.key).is_some_and(|r| r != sum) {
                return false;
            }
        }
    }
    true
}

/// A display group in width_parts: whether it takes a large-number unit, and its members (fact, scale, places, suffix).
type WidthGroup<'a> = (bool, Vec<(&'a Fact, f64, usize, String)>);

/// A display group's plan in width_parts: its large-number unit (a BIG_UNITS row) when it takes one, and whether it prints whole.
type WidthPlan<'a> = (Option<&'a (&'a str, f64, f64, usize)>, bool);

/// The width parts of the facts in a display group (group_of), on each side (GROUP_SIDES) apart, decided once for the group
/// over every fact of it in `facts`:
/// its unit, a large-number unit (BIG_UNITS) when the group may take one (big), every suffix of it takes one (big_suffix) and
/// every number of it is that unit's `from` or more, else its formats' own; and its places, none when every number of it is a
/// whole number in that unit (whole), else the large unit's places or each format's own, which the group takes down by its
/// largest number (WHOLE_FROM: none from 100, at most FEW_PLACES under it; FEW_PLACES when its parts printed whole would not
/// make its total, adds_up; FEW_PLACES too when a fact of it is in a group of the other side that prints at FEW_PLACES, so
/// a fact prints one way on a page). Each fact of the group printing at
/// fewer places or in another unit than its `.n` gets the side's two entries (`fact:<key>.w`, its number alone, and
/// `fact:<key>.wu`, with the group's suffix, in the words; `.p` and `.pu` in the pictures); a fact at its format's own form
/// gets none, that side prints `.n` (so a group never prints a number at two widths). Facts of `pct`, `n` and `x` (no
/// scaled format) are in no group. Err names a fact whose group is no group, or whose format the spec does not hold, and a
/// group whose facts disagree on `big` (one per line).
pub fn width_parts(spec: &Spec, facts: &[Fact]) -> Result<Vec<Num>, String> {
    let mut off = Vec::new();
    // (side, id) -> (big, members: (fact, scale, dec, suffix))
    let mut groups: BTreeMap<(usize, String), WidthGroup<'_>> = BTreeMap::new();
    for f in facts {
        if matches!(f.fmt.as_str(), "pct" | "n" | "x") {
            continue;
        }
        for (side, (field, ..)) in GROUP_SIDES.iter().enumerate() {
            let (id, big) = match group_of(spec, &f.key, field) {
                Ok(Some(g)) => g,
                Ok(None) => continue,
                Err(e) => {
                    off.push(e);
                    continue;
                }
            };
            let (scale, dec, suffix) = match scaled(f, &spec.fmts, &f.fmt) {
                Ok(m) => m,
                Err(e) => {
                    off.push(e);
                    continue;
                }
            };
            let entry = groups
                .entry((side, id.clone()))
                .or_insert((big, Vec::new()));
            if entry.0 != big {
                off.push(format!(
                    "{field} {id}: its facts disagree on big ({} is {big})",
                    f.key
                ));
            }
            entry.1.push((f, scale, dec, suffix));
        }
    }
    // each group's unit and whether it prints whole
    let mut plans: Vec<WidthPlan<'_>> = groups
        .values()
        .map(|(big, members)| {
            let unit = BIG_UNITS.iter().find(|(word, _, from, _)| {
                *big && members.iter().all(|(f, scale, _, suffix)| {
                    big_suffix(suffix, word).is_some() && (f.v * scale).abs() >= *from
                })
            });
            let step = unit.map_or(1.0, |u| u.1);
            let all_whole = members
                .iter()
                .all(|(f, scale, _, _)| whole(f, scale / step));
            // the group's largest number in its printed unit sets the group's places (WHOLE_FROM)
            let largest = members
                .iter()
                .map(|(f, scale, _, _)| (f.v * scale / step).abs())
                .fold(0.0, f64::max);
            // whole when every number is, or the largest is WHOLE_FROM or more and its parts printed whole still make its
            // totals
            (
                unit,
                all_whole || (largest >= WHOLE_FROM && adds_up(spec, members, step)),
            )
        })
        .collect();
    // one fact, one written form (a number prints one way on a page): a fact in a group on each side prints at the larger
    // of its two groups' places, and so then does every fact of both (one width a group), as far as such facts link groups
    let all: Vec<&Vec<(&Fact, f64, usize, String)>> = groups.values().map(|(_, m)| m).collect();
    loop {
        let mut changed = false;
        for i in 0..all.len() {
            for j in 0..all.len() {
                let shared = || {
                    all[i]
                        .iter()
                        .any(|(f, ..)| all[j].iter().any(|(g, ..)| g.key == f.key))
                };
                if plans[i].1 && !plans[j].1 && shared() {
                    plans[i].1 = false;
                    changed = true;
                }
            }
        }
        if !changed {
            break;
        }
    }
    let mut out = Vec::new();
    for (((side, _), (_, members)), (unit, whole_width)) in groups.iter().zip(plans) {
        let (_, bare_tail, unit_tail) = GROUP_SIDES[*side];
        let step = unit.map_or(1.0, |u| u.1);
        for (f, scale, dec, suffix) in members {
            let own = unit.map_or(*dec, |u| u.3);
            let places = if whole_width { 0 } else { own.min(FEW_PLACES) };
            if unit.is_none() && places == *dec {
                continue;
            }
            let text = rounded(f, scale / step, places, true);
            let suffix = match unit {
                Some((word, ..)) => big_suffix(suffix, word).unwrap_or_default(),
                None => suffix.clone(),
            };
            let src = |tail: &str| format!("{FACT_SRC}{}{tail}", f.key);
            out.push(Num {
                src: src(unit_tail),
                value: f.v,
                text: format!("{text}{suffix}"),
            });
            out.push(Num {
                src: src(bare_tail),
                value: f.v,
                text,
            });
        }
    }
    if off.is_empty() {
        Ok(out)
    } else {
        Err(off.join("\n"))
    }
}

/// The ticks of an axis from 0 out to a fact (0 left out), in the fact's format without its unit: steps of 1, 2, 5 or 10
/// times a power of ten in the printed unit, the largest that gives at least `MIN_TICKS` steps from 0 to the fact, and never
/// finer than the format's last printed place (with `dec` 0 a top of 2 gets 1, 2, not 0.5, 1, 1.5, 2 printed as 0, 1, 2,
/// 2; only that floor leaves fewer than `MIN_TICKS`). The last tick is the first step at or past the fact, so the axis
/// covers it (a top of 29.1 in steps of 5 ends at 30, not 25; one on a step ends there); a fact below 0 gets the same steps
/// below 0, in ascending order (tick1 the lowest), so the axis reaches down to it. Each tick prints at the places its step
/// needs, never more than the format's: a step of 1, 2, 5 or more in the printed unit none (20, 40, not 20.0, 40.0;
/// 100,000, not 100,000.0), a step of 0.1, 0.2 or 0.5 one (0.5, 1.0, 1.5), so every tick of an axis prints at one width and
/// no tick says a place the axis does not mark. Err for a fact that is 0 or not in a scaled format, an axis shorter than
/// one printed place, or a tick whose text does not read back as its value.
pub fn ticks(f: &Fact, fmts: &Value) -> Result<Vec<Num>, String> {
    let (scale, dec, _) = scaled(f, fmts, &f.fmt)?;
    let end = f.v * scale;
    if !(end.is_finite() && end != 0.0) {
        return Err(format!("{}: an axis needs a fact other than 0", f.key));
    }
    let top = end.abs();
    let place = 10f64.powi(-(dec as i32));
    if top < place * (1.0 - 1e-9) {
        return Err(format!(
            "{}: the axis is shorter than one printed place ({place})",
            f.key
        ));
    }
    // mag <= target < 10 * mag, so 1 * mag always fits; a step within float noise of the target fits too
    let target = top / MIN_TICKS;
    let exp = target.log10().floor();
    let mag = 10f64.powf(exp);
    let step = [5.0, 2.0, 1.0]
        .into_iter()
        .map(|m| m * mag)
        .find(|s| *s <= target * (1.0 + 1e-9))
        .unwrap_or(mag);
    // the places the step needs: none from a step of 1 up, else as many as its power of ten is below 1 (the format's
    // own when its last place is the step)
    let (step, places) = if step < place {
        (place, dec)
    } else {
        (step, ((-exp).max(0.0) as usize).min(dec))
    };
    // the first step at or past the fact covers it; 3 * 0.1 is a hair above 0.3, so a step within float noise of the fact is it
    let n = ((top / step) - 1e-9).ceil().max(1.0) as i64;
    let sign = if end < 0.0 { -1.0 } else { 1.0 };
    let order: Vec<i64> = if end < 0.0 {
        (1..=n).rev().collect()
    } else {
        (1..=n).collect()
    };
    let out: Vec<Num> = order
        .into_iter()
        .enumerate()
        .map(|(k, i)| {
            let v = sign * i as f64 * step;
            Num {
                src: format!("{FACT_SRC}{}.tick{}", f.key, k + 1),
                value: v / scale,
                text: fixed(v, places, true),
            }
        })
        .collect();
    match out.iter().find(|n| !reads_back(&n.text, n.value * scale)) {
        Some(n) => Err(format!("{}: {} prints {:?}", f.key, n.src, n.text)),
        None => Ok(out),
    }
}

/// The 0 of an axis from 0 up to a fact above 0 (`fact:<key>.tick0`, text "0"), which a leaf prints at the axis's base
/// when a mark stands under its lowest tick (tick1 is never 0: ticks leaves 0 out). None for an axis down to a fact below
/// 0 (its ticks run below 0 and its top is 0, no tick of it); Err when the fact has no axis (ticks). The recheck reads it
/// the same way, so a tick0 that is not "0", or one on an axis below 0, is refused.
pub fn tick0(f: &Fact, fmts: &Value) -> Result<Option<Num>, String> {
    let ts = ticks(f, fmts)?;
    match ts.first() {
        Some(t1) if t1.value > 0.0 => {
            let n = Num {
                src: format!("{FACT_SRC}{}.tick0", f.key),
                value: 0.0,
                text: "0".to_string(),
            };
            match reads_back(&n.text, 0.0) {
                true => Ok(Some(n)),
                false => Err(format!("{}: {} prints {:?}", f.key, n.src, n.text)),
            }
        }
        _ => Ok(None),
    }
}

/// The years a table's rows cover, one ledger entry each (`period:<table>:<year>`, its text the year), in the order they
/// first appear: what a calendar writes along its track. A period that does not start with a four-digit year is left out.
pub fn periods(table: &str, rows: &[Row]) -> Vec<Num> {
    let mut out: Vec<Num> = Vec::new();
    for r in rows.iter().filter(|r| r.table == table) {
        let Some(y) = r
            .time
            .get(..4)
            .filter(|y| y.bytes().all(|b| b.is_ascii_digit()))
        else {
            continue;
        };
        let src = format!("{PERIOD_SRC}{table}:{y}");
        if !out.iter().any(|n| n.src == src) {
            out.push(Num {
                src,
                value: y.parse().unwrap_or(f64::NAN),
                text: y.to_string(),
            });
        }
    }
    out
}

/// The months a table's rows cover, two ledger entries each from one key (`period:<table>:<YYYY-MM>.y` and `.m`, the year
/// and the month as whole numbers, no leading zero), in the order they first appear. A period that is no month is left
/// out.
pub fn months(table: &str, rows: &[Row]) -> Vec<Num> {
    let mut out: Vec<Num> = Vec::new();
    for r in rows.iter().filter(|r| r.table == table) {
        let t = r.time.as_str();
        let ok = t.len() == 7
            && t.bytes().enumerate().all(|(i, c)| match i {
                4 => c == b'-',
                _ => c.is_ascii_digit(),
            });
        let (Some(y), Some(m)) = (
            t.get(..4)
                .filter(|_| ok)
                .and_then(|y| y.parse::<u32>().ok()),
            t.get(5..)
                .filter(|_| ok)
                .and_then(|m| m.parse::<u32>().ok()),
        ) else {
            continue;
        };
        if !(1..=12).contains(&m)
            || out
                .iter()
                .any(|n| n.src == format!("{PERIOD_SRC}{table}:{t}.y"))
        {
            continue;
        }
        for (tail, v) in [("y", y), ("m", m)] {
            out.push(Num {
                src: format!("{PERIOD_SRC}{table}:{t}.{tail}"),
                value: f64::from(v),
                text: v.to_string(),
            });
        }
    }
    out
}

/// The half years a table's rows cover, two ledger entries each from one key (`period:<table>:<YYYY-Sn>.y` and `.h`, the
/// year as a whole number and the half as its word, HALF_WORDS), in the order they first appear. A period that is no half
/// year (YYYY-S1, YYYY-S2) is left out.
pub fn halves(table: &str, rows: &[Row]) -> Vec<Num> {
    let mut out: Vec<Num> = Vec::new();
    for r in rows.iter().filter(|r| r.table == table) {
        let t = r.time.as_str();
        let (Some(y), Some(h)) = (
            t.get(..4)
                .filter(|y| y.bytes().all(|b| b.is_ascii_digit()))
                .and_then(|y| y.parse::<u32>().ok()),
            match t.get(4..) {
                Some("-S1") => Some(1usize),
                Some("-S2") => Some(2),
                _ => None,
            },
        ) else {
            continue;
        };
        if out
            .iter()
            .any(|n| n.src == format!("{PERIOD_SRC}{table}:{t}.y"))
        {
            continue;
        }
        out.push(Num {
            src: format!("{PERIOD_SRC}{table}:{t}.y"),
            value: f64::from(y),
            text: y.to_string(),
        });
        out.push(Num {
            src: format!("{PERIOD_SRC}{table}:{t}.h"),
            value: h as f64,
            text: HALF_WORDS[h - 1].to_string(),
        });
    }
    out
}

/// A sourced record's date cell as three ledger entries, `<row src>:<column>.y`, `.m` and `.d`: the year, the month and
/// the day as whole numbers (no leading zero), for a page that writes the date in words around them. Err when the row
/// has no such column or the cell is no date (YYYY-MM-DD).
pub fn date_parts(row: &Row, column: &str) -> Result<[Num; 3], String> {
    let cell = row
        .dims
        .get(column)
        .ok_or_else(|| format!("{}: the record has no {column}", row.src))?;
    let no_date = || format!("{}:{column}: {cell:?} is no date", row.src);
    // every byte checked before any slice, so a cell of other characters cannot cut one
    let ok = cell.len() == 10
        && cell.bytes().enumerate().all(|(i, c)| match i {
            4 | 7 => c == b'-',
            _ => c.is_ascii_digit(),
        });
    if !ok {
        return Err(no_date());
    }
    let part = |at: std::ops::Range<usize>, tail: &str| -> Result<Num, String> {
        let v: u32 = cell[at].parse().map_err(|_| no_date())?;
        Ok(Num {
            src: format!("{}:{column}.{tail}", row.src),
            value: f64::from(v),
            text: v.to_string(),
        })
    };
    Ok([part(0..4, "y")?, part(5..7, "m")?, part(8..10, "d")?])
}

/// The year a value fact (op value, no period of its own) reads at: the four-digit year every row it reads holds, None when
/// it reads none, the rows hold two years, or a time that is no year.
fn value_year(f: &Fact, rows: &[Row]) -> Option<String> {
    if f.op != "value" || f.reads.is_empty() {
        return None;
    }
    let years: BTreeSet<&str> = rows
        .iter()
        .filter(|r| f.reads.contains(&r.src))
        .map(|r| r.time.get(..4).unwrap_or(""))
        .collect();
    let read = rows.iter().filter(|r| f.reads.contains(&r.src)).count();
    match years.into_iter().collect::<Vec<_>>()[..] {
        [y] if read == f.reads.len() && y.len() == 4 && y.bytes().all(|b| b.is_ascii_digit()) => {
            Some(y.to_string())
        }
        _ => None,
    }
}

/// Every entry a leaf may print, src to text: per fact its text, its bare number, its display part when it has one
/// (display), its width parts when its display group gives it some (width_parts) and its period's parts (`.t.y`, then
/// `.t.m` or `.t.h`, whichever the period has); per series table its years, months and half years; per record row its date's parts
/// when the date cell is a date, and each `RECORD_TEXT` cell whole; and the ticks of an axis running to each fact whose
/// query says `"axis": true` (ticks), the only facts a leaf draws an axis to. Err names each fact whose text, bare number
/// or axis cannot be made, and each record row whose table is not a `table_id` (one per line).
pub fn leaf_ledger(
    spec: &Spec,
    rows: &[Row],
    facts: &[Fact],
) -> Result<BTreeMap<String, String>, String> {
    let mut out = BTreeMap::new();
    let mut off = Vec::new();
    for f in facts {
        for part in [Part::Text, Part::Bare] {
            match num(f, &spec.fmts, part) {
                Ok(n) => {
                    out.insert(n.src, n.text);
                }
                Err(e) => off.push(e),
            }
        }
        if let Ok(Some(n)) = display(f, &spec.fmts) {
            out.insert(n.src, n.text);
        }
        // a request constant's plain number (`fact:<key>.v`), which a leaf places its line by and never prints
        if f.op == "request_const" {
            match request_plain(f) {
                Ok(p) => {
                    out.insert(format!("{FACT_SRC}{}.v", f.key), p);
                }
                Err(e) => off.push(e),
            }
        }
        if spec
            .facts
            .iter()
            .any(|(k, q)| *k == f.key && q["axis"] == json!(true))
        {
            match ticks(f, &spec.fmts).and_then(|ts| Ok((ts, tick0(f, &spec.fmts)?))) {
                Ok((ts, zero)) => out.extend(ts.into_iter().chain(zero).map(|n| (n.src, n.text))),
                Err(e) => off.push(e),
            }
        }
        // each pair an unrowed fact counted
        if f.op == "unrowed" {
            for pair in &f.who {
                out.insert(format!("{NOROW_SRC}{pair}"), NOROW_TEXT.to_string());
            }
        }
        // each pair an excluded fact named
        if f.op == "excluded" {
            for pair in &f.who {
                out.insert(format!("{EXCLUDED_SRC}{pair}"), EXCLUDED_TEXT.to_string());
            }
        }
        // each row a zeros fact counted, under its series src
        if f.op == "zeros" {
            for src in &f.reads {
                let v = rows.iter().find(|r| r.src == *src).map_or(0.0, |r| r.value);
                out.insert(format!("{ZERO_SRC}{src}"), v.to_string());
            }
        }
        if f.t.is_some() {
            // a period has a year and at most one of a month or a half
            for n in [Part::Year, Part::Month, Part::Half]
                .into_iter()
                .filter_map(|p| num(f, &spec.fmts, p).ok())
            {
                out.insert(n.src, n.text);
            }
        } else if let Some(y) = value_year(f, rows) {
            // a value read at one year (op value): its year is the year of the rows it reads, one year for all of them
            out.insert(format!("fact:{}.t.y", f.key), y);
        }
    }
    // the width parts of the facts in a display group: one width a group (width_parts)
    match width_parts(spec, facts) {
        Ok(ns) => out.extend(ns.into_iter().map(|n| (n.src, n.text))),
        Err(e) => off.push(e),
    }
    // a group page's member-list year, when it is not the data year (four digits, or the request is off)
    if let Some(y) = spec.basis.as_ref().and_then(|b| b.member_year.as_ref()) {
        if y.len() == 4 && y.chars().all(|c| c.is_ascii_digit()) {
            out.insert(BASIS_YEAR_SRC.to_string(), y.clone());
        } else {
            off.push(format!("basis: member_year {y:?} is no year"));
        }
    }
    let mut tables: Vec<&str> = Vec::new();
    for r in rows.iter().filter(|r| r.src.starts_with(SERIES_SRC)) {
        if !tables.contains(&r.table.as_str()) {
            tables.push(&r.table);
        }
    }
    off.extend(
        tables
            .iter()
            .filter(|t| !table_id(t))
            .map(|t| format!("series table {t}: its name must be a table id")),
    );
    for t in tables.into_iter().filter(|t| table_id(t)) {
        for n in periods(t, rows)
            .into_iter()
            .chain(months(t, rows))
            .chain(halves(t, rows))
        {
            out.insert(n.src, n.text);
        }
    }
    for r in rows.iter().filter(|r| r.src.starts_with(RECORD_SRC)) {
        if !table_id(&r.table) || !r.src.starts_with(&format!("{RECORD_SRC}{}/", r.table)) {
            off.push(format!(
                "{}: a record row's table must be its table id (not a path) and its src must name it",
                r.src
            ));
            continue;
        }
        for n in date_parts(r, "date").into_iter().flatten() {
            out.insert(n.src, n.text);
        }
        for c in RECORD_TEXT {
            if let Some(v) = r.dims.get(*c) {
                out.insert(format!("{}:{c}", r.src), v.clone());
            }
        }
    }
    if off.is_empty() {
        Ok(out)
    } else {
        Err(off.join("\n"))
    }
}

/// A drafted wording (a dek, a hero's unit) as segments for a leaf: `{"w": words}` (a `{key}` placeholder stays in the
/// words for the leaf to fill) and `{"src": entry}` for each date it writes. "YYYY 年 M 月" is the year and the month of
/// one month entry (`period:<t>:<YYYY-MM>.y`, `.m`); "YYYY 年" a year entry (`period:<t>:<YYYY>`); each of the first of
/// `tables` holding it in `ledger`. Err names each other digit run (or a date no table holds), with the years the
/// wording may write and an example, so it goes back to be reworded once; it is never cut or printed raw.
pub fn wording_segs(
    text: &str,
    ledger: &BTreeMap<String, String>,
    tables: &[String],
) -> Result<Vec<Value>, String> {
    let digit = |c: char| c.is_ascii_digit() || c.is_numeric();
    let chars: Vec<char> = text.chars().collect();
    let run_end = |from: usize| {
        (from..chars.len())
            .find(|&j| !digit(chars[j]))
            .unwrap_or(chars.len())
    };
    // the index just past `want`, a space allowed before it
    let after = |from: usize, want: char| {
        let j = if chars.get(from) == Some(&' ') {
            from + 1
        } else {
            from
        };
        (chars.get(j) == Some(&want)).then_some(j + 1)
    };
    let held = |key: &str| {
        tables
            .iter()
            .map(|t| format!("{PERIOD_SRC}{t}:{key}"))
            .find(|s| ledger.contains_key(s.as_str()) || ledger.contains_key(&format!("{s}.y")))
    };
    // a half-yearly or monthly main (its ledger holds a period with a '-': YYYY-Sn or YYYY-MM): a bare "YYYY 年" there
    // names no period of the page, so it is refused with the latest half or month the ledger holds as the example
    let sub = tables.first().map_or(String::new(), |t| {
        let pre = format!("{PERIOD_SRC}{t}:");
        let v = |k: &str| ledger.get(k).map_or("", String::as_str);
        ledger
            .keys()
            .filter_map(|k| {
                k.strip_prefix(&pre)
                    .filter(|r| r.contains('-'))
                    .and_then(|r| r.strip_suffix(".y"))
                    .map(|r| (k, r))
            })
            .next_back()
            .map_or(String::new(), |(k, r)| {
                let stem = &k[..k.len() - 2];
                if r.contains("-S") {
                    format!("{} 年{}半年", v(k), v(&format!("{stem}.h")))
                } else {
                    format!("{} 年 {} 月", v(k), v(&format!("{stem}.m")))
                }
            })
    });
    let mut segs = Vec::new();
    let mut words = String::new();
    let mut off = Vec::new();
    let mut i = 0;
    while i < chars.len() {
        if chars[i] == '{' {
            let end = (i + 1..chars.len())
                .find(|&j| !(chars[j].is_alphanumeric() || matches!(chars[j], '_' | '.')));
            if let Some(end) = end.filter(|&e| {
                chars[e] == '}' && (chars[i + 1].is_ascii_alphabetic() || chars[i + 1] == '_')
            }) {
                words.extend(&chars[i..=end]);
                i = end + 1;
                continue;
            }
        }
        if !digit(chars[i]) {
            words.push(chars[i]);
            i += 1;
            continue;
        }
        let end = run_end(i);
        let run: String = chars[i..end].iter().collect();
        let year = end - i == 4 && run.bytes().all(|b| b.is_ascii_digit());
        let month = after(end, '年').and_then(|j| {
            let j = if chars.get(j) == Some(&' ') { j + 1 } else { j };
            let m_end = run_end(j);
            let m: String = chars[j..m_end].iter().collect();
            let m = (1..=2)
                .contains(&m.len())
                .then(|| m.parse::<u32>().ok())
                .flatten()?;
            after(m_end, '月').map(|_| (j, m_end, m))
        });
        // "YYYY 年上半年" / "YYYY 年下半年": the year and the half of one half-year entry (`.y`, `.h`, the half's word)
        let half = after(end, '年').and_then(|j| {
            let j = if chars.get(j) == Some(&' ') { j + 1 } else { j };
            let n = match chars.get(j) {
                Some('上') => 1,
                Some('下') => 2,
                _ => return None,
            };
            (chars.get(j + 1) == Some(&'半') && chars.get(j + 2) == Some(&'年')).then_some((j, n))
        });
        let flush = |segs: &mut Vec<Value>, words: &mut String| {
            if !words.is_empty() {
                segs.push(json!({ "w": std::mem::take(words) }));
            }
        };
        match (year, month, after(end, '年')) {
            (true, None, Some(_)) if half.is_some() => {
                let (j, n) = half.unwrap();
                match held(&format!("{run}-S{n}")) {
                    Some(key) => {
                        flush(&mut segs, &mut words);
                        segs.push(json!({ "src": format!("{key}.y") }));
                        segs.push(json!({ "w": chars[end..j].iter().collect::<String>() }));
                        segs.push(json!({ "src": format!("{key}.h") }));
                        i = j + 1;
                        continue;
                    }
                    None => off.push(format!(
                        "\"{run} 年{}半年\" is a half year no table of the page holds",
                        if n == 1 { "上" } else { "下" }
                    )),
                }
            }
            (true, None, Some(_)) if !sub.is_empty() => off.push(format!(
                "\"{run} 年\" names no half year or month, and the page's main is at one (as \"{sub}\")"
            )),
            (true, Some((j, m_end, m)), _) => match held(&format!("{run}-{m:02}")) {
                Some(key) => {
                    flush(&mut segs, &mut words);
                    segs.push(json!({ "src": format!("{key}.y") }));
                    segs.push(json!({ "w": chars[end..j].iter().collect::<String>() }));
                    segs.push(json!({ "src": format!("{key}.m") }));
                    i = m_end;
                    continue;
                }
                None => off.push(format!(
                    "\"{run} 年 {m} 月\" is a month no table of the page holds"
                )),
            },
            (true, None, Some(_)) => match held(&run) {
                Some(key) => {
                    flush(&mut segs, &mut words);
                    segs.push(json!({ "src": key }));
                    i = end;
                    continue;
                }
                None => off.push(format!("\"{run} 年\" is a year no table of the page holds")),
            },
            _ => off.push(format!("the digits {run} are no year or month of the data")),
        }
        words.push_str(&run);
        i = end;
    }
    if !off.is_empty() {
        let years: Vec<&str> = tables
            .iter()
            .flat_map(|t| {
                let pre = format!("{PERIOD_SRC}{t}:");
                ledger
                    .iter()
                    .filter(move |(s, _)| s.strip_prefix(&pre).is_some_and(|k| !k.contains('-')))
                    .map(|(_, y)| y.as_str())
            })
            .collect::<BTreeSet<_>>()
            .into_iter()
            .collect();
        let example = if sub.is_empty() {
            years
                .last()
                .map_or(String::new(), |y| format!(", as \"{y} 年\""))
        } else {
            format!(", as \"{sub}\"")
        };
        return Err(format!(
            "{text:?}: {}; a wording writes only the years of the data ({}{example}), and any other number as a {{key}} of a fact",
            off.join("; "),
            if years.is_empty() { "none".to_string() } else { years.join(", ") }
        ));
    }
    if !words.is_empty() {
        segs.push(json!({ "w": words }));
    }
    Ok(segs)
}

/// The entry a `period:` or `record:` src names, recomputed from the rows. A record src is split at its last ':' first
/// (a table's path may hold dots), then the column from its part; a `RECORD_TEXT` column is read whole.
fn read_entry(src: &str, rows: &[Row]) -> Result<Num, String> {
    if let Some(rest) = src.strip_prefix(PERIOD_SRC) {
        let (table, at) = rest
            .rsplit_once(':')
            .ok_or_else(|| "names no table and year".to_string())?;
        let what = if at.contains("-S") {
            "half year"
        } else if at.contains('-') {
            "month"
        } else {
            "year"
        };
        return periods(table, rows)
            .into_iter()
            .chain(months(table, rows))
            .chain(halves(table, rows))
            .find(|n| n.src == src)
            .ok_or_else(|| format!("no row of {table} is in that {what}"));
    }
    let (at, cell) = src
        .rsplit_once(':')
        .ok_or_else(|| "names no column".to_string())?;
    let row = rows
        .iter()
        .find(|r| r.src == at)
        .ok_or_else(|| format!("the request has no row {at}"))?;
    if RECORD_TEXT.contains(&cell) {
        return row
            .dims
            .get(cell)
            .map(|v| Num {
                src: src.to_string(),
                value: f64::NAN,
                text: v.clone(),
            })
            .ok_or_else(|| format!("{at}: the record has no {cell}"));
    }
    let (column, _) = cell
        .split_once('.')
        .ok_or_else(|| "names no part of a date".to_string())?;
    date_parts(row, column)?
        .into_iter()
        .find(|n| n.src == src)
        .ok_or_else(|| "names no part of a date (y, m, d)".to_string())
}

/// Whether a printed number (thousands commas allowed) reads back as `v`, to within float noise.
fn reads_back(text: &str, v: f64) -> bool {
    text.replace(',', "")
        .parse::<f64>()
        .is_ok_and(|x| (x - v).abs() <= 1e-9 * v.abs().max(1.0))
}

/// The names of a count's members, each a ledger label of the knowledge group's name rows. Err names the fact and each
/// code with no name row, or a name that is not read from a name row.
pub fn who(f: &Fact, names: &BTreeMap<String, Label>) -> Result<Vec<Label>, String> {
    let mut off = Vec::new();
    let mut out = Vec::new();
    for code in &f.who {
        match names.get(code) {
            Some(l) if l.src.starts_with(LABEL_SRC) => out.push(l.clone()),
            Some(l) => off.push(format!(
                "{}: the name of {code} is not read from a name row ({})",
                f.key, l.src
            )),
            None => off.push(format!("{}: {code} has no name row", f.key)),
        }
    }
    if off.is_empty() {
        Ok(out)
    } else {
        Err(off.join("\n"))
    }
}

/// A page's facts against the request: each fact recorded for the page recomputed from the rows (its op, value, period,
/// count, members and the rows it read), and each `fact:`, `period:` and `record:` entry of the page's ledger against the
/// text recomputed for it.
/// One line per difference, an entry no declared fact gives, or a fact that cannot be recomputed; empty when all agree.
pub fn recheck(
    ledger: &BTreeMap<String, String>,
    spec: &Spec,
    rows: &[Row],
    recorded: &[Fact],
) -> Vec<String> {
    let facts = match compute(spec, rows) {
        Ok(f) => f,
        Err(e) => return e.lines().map(|l| format!("cannot recompute {l}")).collect(),
    };
    let by_key: BTreeMap<&str, &Fact> = facts.iter().map(|f| (f.key.as_str(), f)).collect();
    // the width parts of every fact in a display group, decided over all the facts again (width_parts)
    let widths = width_parts(spec, &facts);
    let mut off = Vec::new();
    for r in recorded {
        match by_key.get(r.key.as_str()) {
            Some(f) if *f == r => {}
            Some(_) => off.push(format!(
                "{}: recorded as computed otherwise than from the rows",
                r.key
            )),
            None => off.push(format!("{}: recorded but not declared", r.key)),
        }
    }
    for (src, printed) in ledger.iter().filter(|(s, _)| s.starts_with(FACT_SRC)) {
        let rest = &src[FACT_SRC.len()..];
        // a family member's key holds a dot (<family>.<code>), so the part is the last dot's tail when it names one
        let (key, tail) = match rest.rsplit_once('.') {
            Some((k, t)) if ["y", "m", "h"].contains(&t) && k.ends_with(".t") => {
                (&k[..k.len() - 2], &rest[k.len() - 1..])
            }
            Some((k, t))
                if ["n", "r", "t", "v", "w", "wu", "p", "pu"].contains(&t)
                    || t.starts_with("tick") =>
            {
                (k, t)
            }
            _ => (rest, ""),
        };
        let Some(f) = by_key.get(key) else {
            off.push(format!("{src}: no declared fact gives it"));
            continue;
        };
        let want = match tail {
            "" => num(f, &spec.fmts, Part::Text),
            "n" => num(f, &spec.fmts, Part::Bare),
            "r" => display(f, &spec.fmts)
                .and_then(|n| n.ok_or_else(|| format!("{key} has no display part"))),
            // a request constant's plain number, recomputed from the question span it reads (request_plain); no other fact has one
            "v" if f.op == "request_const" => request_plain(f).map(|text| Num {
                src: src.clone(),
                value: f.v,
                text,
            }),
            "v" => Err(format!("{key} has no plain part")),
            "w" | "wu" | "p" | "pu" => widths.as_ref().map_err(Clone::clone).and_then(|ns| {
                ns.iter()
                    .find(|n| n.src == *src)
                    .cloned()
                    .ok_or_else(|| format!("{key} has no width part"))
            }),
            "t" => num(f, &spec.fmts, Part::Period),
            "t.y" => match value_year(f, rows) {
                // a value read at one year: the year of the rows it reads (leaf_ledger)
                Some(y) if f.t.is_none() => Ok(Num {
                    src: src.clone(),
                    value: y.parse().unwrap_or(f64::NAN),
                    text: y,
                }),
                _ => num(f, &spec.fmts, Part::Year),
            },
            "t.m" => num(f, &spec.fmts, Part::Month),
            "t.h" => num(f, &spec.fmts, Part::Half),
            // an axis's 0: only an axis from 0 up to a fact above 0 has one, and it prints "0" (tick0)
            "tick0" => tick0(f, &spec.fmts).and_then(|n| {
                n.ok_or_else(|| format!("the axis to {key} has no 0 tick: its ticks run below 0"))
            }),
            t if t.starts_with("tick") => ticks(f, &spec.fmts).and_then(|ts| {
                ts.into_iter()
                    .find(|n| n.src == *src)
                    .ok_or_else(|| format!("the axis to {key} has no such tick"))
            }),
            _ => Err(format!("{tail:?} is no part of a fact")),
        };
        match want {
            Ok(n) if n.text == *printed => {}
            Ok(n) => off.push(format!(
                "{src} prints {printed:?}, the rows give {:?}",
                n.text
            )),
            Err(e) => off.push(format!("{src}: {e}")),
        }
    }
    for (src, printed) in ledger
        .iter()
        .filter(|(s, _)| s.starts_with(PERIOD_SRC) || s.starts_with(RECORD_SRC))
    {
        match read_entry(src, rows) {
            Ok(n) if n.text == *printed => {}
            Ok(n) => off.push(format!(
                "{src} prints {printed:?}, the rows give {:?}",
                n.text
            )),
            Err(e) => off.push(format!("{src}: {e}")),
        }
    }
    off
}

/// The most levels a scene column may be asked (runtime/illus_hero/lead_scene.py COL_MAX).
const SCENE_COL_MAX: u64 = 12;

/// The mark a page's opening picture stands under in the page (story.py: `<g data-layer="illus_hero">`, next_leaf held).
const HERO_LAYER_MARK: &str = "data-layer=\"illus_hero\"";

/// The opening picture's counts against the request (12-04). What the picture counts comes back from the child that drew it
/// (run_hero.py counted_of, Strip::counted) and is kept by layer 1 with the page's knobs as knobs.drawn.illus_hero {scene,
/// counted, asked} (next_visual drawn_record, the one writer, with the subject the picture was asked with); none of it is
/// taken on the child's word: the up-and-down scene's columns (scene_columns_off) are recomputed from the rows through the
/// facts they name, and a tally's, a series' and a proportion's lit k of n (scene_lit_off) are counted again here by the
/// child's own rules. A drawn picture that says nothing of what it counts, or counts nothing where the subject it was asked
/// with asks for counted units, is refused (scene_drawn_off). The subject is the record's `asked`, the one the flow sent
/// (next_run leaf_page: the first titled section's picture), never a section chosen here. A page whose `html` holds an
/// opening picture (HERO_LAYER_MARK) with no record is refused; only a page with neither drew none and is not read. One line
/// per difference; empty when all agree.
pub fn scene_recheck(html: &str, knobs: &Value, spec: &Spec, rows: &[Row]) -> Vec<String> {
    let at = "the opening picture";
    let drawn = &knobs["drawn"]["illus_hero"];
    if drawn.is_null() {
        return if html.contains(HERO_LAYER_MARK) {
            vec![format!(
                "{at}: the page holds one ({HERO_LAYER_MARK}) and no record of what it counts (knobs.drawn.illus_hero)"
            )]
        } else {
            Vec::new()
        };
    }
    let asked = &drawn["asked"];
    let mut off = scene_drawn_off(at, drawn, asked.is_object().then_some(asked));
    if !off.is_empty() {
        return off;
    }
    let counted = &drawn["counted"];
    if !counted["columns"].is_null() {
        off.extend(scene_columns_off(at, counted, spec, rows));
    }
    off.extend(scene_lit_off(at, counted));
    off
}

/// Why a drawn opening picture's record does not hold what it counts: no `counted` object at all; or the subject it was asked
/// with (`asked`) that asks for columns, drawn as the up-and-down scene (the child's
/// scene name starts with event_up_down: lead_scene draws columns only there), with no columns counted; or a subject that
/// declares lit units under a rule, a split or two groups, with no declared count counted. A subject that asks for none
/// (a name row, the lead chart, an etching of tags) needs none.
fn scene_drawn_off(at: &str, drawn: &Value, asked: Option<&Value>) -> Vec<String> {
    let counted = &drawn["counted"];
    if !counted.is_object() {
        return vec![format!(
            "{at}: it was drawn and says nothing of what it counts (no counted)"
        )];
    }
    let Some(sub) = asked else {
        return Vec::new();
    };
    let scene = drawn["scene"].as_str().unwrap_or_default();
    let mut off = Vec::new();
    if !sub["columns"].is_null()
        && scene.starts_with("event_up_down")
        && counted["columns"].is_null()
    {
        off.push(format!(
            "{at}: drawn as {scene} for a subject with columns, it counts no columns"
        ));
    }
    let units = !sub["declared"].is_null()
        && (!sub["rule"].is_null() || sub["series"].is_array() || sub["groups"].is_array());
    if units && counted["declared"].is_null() {
        off.push(format!(
            "{at}: drawn for a subject that declares its lit units, it counts none"
        ));
    }
    off
}

/// The time of a fact query as findings.py reads it (str(time)): a word as it is, a number as JSON writes it.
fn query_time(q: &Value) -> String {
    q["time"]
        .as_str()
        .map_or_else(|| q["time"].to_string(), str::to_string)
}

/// The up-and-down scene's two columns (subject.columns {max, sides: [the falling others[0], the rising lit[0]]}, each side
/// {code, end: fact:<k>, change: fact:<k>, levels, moved}) recomputed as findings.scene_columns counts them, from the facts
/// the request rows give (compute): `end` a value fact of the side's place, `change` a minus fact of `end` and an earlier
/// value fact of that place, the falling side's change below 0 and the rising side's above, both last values above 0; a
/// side's levels its last value over the larger last value times max and its moved levels its change's size in the same
/// step, each rounded half up ((x + 0.5).floor(), Python's floor(x + 0.5)). One line per side that does not hold.
fn scene_columns_off(at: &str, sub: &Value, spec: &Spec, rows: &[Row]) -> Vec<String> {
    let cols = &sub["columns"];
    let max = match cols["max"].as_u64() {
        Some(m) if (1..=SCENE_COL_MAX).contains(&m) => m,
        _ => {
            return vec![format!(
                "{at}: columns max {} is no whole number on 1..={SCENE_COL_MAX}",
                cols["max"]
            )]
        }
    };
    let sides = match cols["sides"].as_array() {
        Some(s) if s.len() == 2 => s,
        _ => {
            return vec![format!(
                "{at}: columns need two sides, the falling and the rising"
            )]
        }
    };
    let facts = match compute(spec, rows) {
        Ok(f) => f,
        Err(e) => {
            return e
                .lines()
                .map(|l| format!("{at}: columns cannot be recomputed ({l})"))
                .collect()
        }
    };
    let by_key: BTreeMap<&str, &Fact> = facts.iter().map(|f| (f.key.as_str(), f)).collect();
    let owed = [sub["others"][0].as_str(), sub["lit"][0].as_str()];
    let mut off = Vec::new();
    // (code, last value, later minus earlier) of each side that reads
    let mut read: Vec<(&str, f64, f64)> = Vec::new();
    for (k, side) in sides.iter().enumerate() {
        let code = side["code"].as_str().unwrap_or_default();
        if code.is_empty() || Some(code) != owed[k] {
            off.push(format!(
                "{at}: column {} stands where the {} ({}) is owed",
                side["code"],
                if k == 0 {
                    "falling other"
                } else {
                    "rising lit"
                },
                owed[k].unwrap_or("none")
            ));
            continue;
        }
        let key = |field: &str| side[field].as_str().and_then(|r| r.strip_prefix(FACT_SRC));
        let (Some(end), Some(change)) = (key("end"), key("change")) else {
            off.push(format!("{at}: column {code} names no fact: end and change"));
            continue;
        };
        let names_code = |q: &Value| {
            (q["op"].is_null() || q["op"] == "value")
                && q["filter"]
                    .as_object()
                    .is_some_and(|f| f.values().any(|v| v.as_str() == Some(code)))
        };
        let (Some(eq), Some(cq)) = (fact_query(spec, end), fact_query(spec, change)) else {
            off.push(format!(
                "{at}: column {code}: fact:{end} or fact:{change} is not declared"
            ));
            continue;
        };
        if !names_code(&eq) {
            off.push(format!(
                "{at}: column {code}: end fact:{end} is no value of {code}"
            ));
            continue;
        }
        let (a, b) = (cq["a"].as_str(), cq["b"].as_str());
        let earlier = match (a, b) {
            (Some(a), Some(b)) if a == end => b,
            (Some(a), Some(b)) if b == end => a,
            _ => "",
        };
        let earlier_q = fact_query(spec, earlier).filter(|_| !earlier.is_empty());
        if cq["op"] != "minus"
            || !earlier_q
                .as_ref()
                .is_some_and(|q| names_code(q) && query_time(q) < query_time(&eq))
        {
            off.push(format!(
                "{at}: column {code}: change fact:{change} is no minus of fact:{end} and an earlier value of {code}"
            ));
            continue;
        }
        let (Some(fe), Some(fc)) = (by_key.get(end), by_key.get(change)) else {
            off.push(format!(
                "{at}: column {code}: the rows give no fact:{end} or fact:{change}"
            ));
            continue;
        };
        let moved = if a == Some(end) { fc.v } else { -fc.v };
        read.push((code, fe.v, moved));
    }
    if !off.is_empty() {
        return off;
    }
    for (k, (code, v, moved)) in read.iter().enumerate() {
        let way = if k == 0 { -1.0 } else { 1.0 };
        let stands = *v > 0.0 && moved * way > 0.0;
        if !stands {
            off.push(format!(
                "{at}: column {code}: the rows give a last value of {v} and a change of {moved}, not a {} column above 0",
                if k == 0 { "falling" } else { "rising" }
            ));
        }
    }
    if !off.is_empty() {
        return off;
    }
    let step = read.iter().map(|r| r.1).fold(f64::MIN, f64::max) / max as f64;
    let count = |x: f64| (x / step + 0.5).floor();
    for ((code, v, moved), side) in read.iter().zip(sides) {
        for (field, want) in [("levels", count(*v)), ("moved", count(moved.abs()))] {
            let got = side[field].as_u64().map(|n| n as f64);
            if got != Some(want) {
                off.push(format!(
                    "{at}: column {code} draws {} {field}, the rows give {want} (over the larger last value, times {max})",
                    side[field]
                ));
            }
        }
    }
    off
}

/// A subject's lit k of n counted again by the child's own rules (runtime/illus_hero/run_hero.py lit_codes, layout_groups,
/// the series layout, proportion_flags), against what it declares: a tally (members, a rule: ge, gt, le, lt a ref, or top,
/// bottom k with no tie at the cut; a member's own flag the rule's), two groups under one rule, a series lit from its split
/// year on, and a proportion beside any of them (K of N figures, K = N x share half to even on the share's decimal). Each
/// declared count or total present is held; a proportion must declare both. A subject that declares nothing (a scene, a
/// rank or pair, whose count the child alone gives) is not read here.
fn scene_lit_off(at: &str, sub: &Value) -> Vec<String> {
    let mut off = Vec::new();
    if let Some(p) = sub.get("proportion") {
        off.extend(lit_proportion_off(at, p));
    }
    let dec = &sub["declared"];
    if dec.is_null() {
        return off;
    }
    if let Some(groups) = sub["groups"].as_array() {
        for g in groups {
            let key = g["key"].as_str().unwrap_or_default();
            off.extend(lit_tally_off(
                &format!("{at}, group {key}"),
                &g["members"],
                &sub["rule"],
                &dec["groups"][key],
            ));
        }
    } else if let Some(series) = sub["series"].as_array() {
        let Some(split) = sub["split"].as_i64() else {
            return vec![format!("{at}: a series with no whole-number split year")];
        };
        let years: Vec<Option<i64>> = series.iter().map(|y| y["t"].as_i64()).collect();
        if years.iter().any(Option::is_none) {
            return vec![format!("{at}: a series year with no whole-number t")];
        }
        let lit = years.iter().flatten().filter(|t| **t >= split).count();
        off.extend(declared_off(at, dec, lit, years.len()));
    } else if sub["members"].is_array() && !sub["rule"].is_null() {
        off.extend(lit_tally_off(at, &sub["members"], &sub["rule"], dec));
    }
    off
}

/// Each count or total a declaration holds against the lit and the units counted here.
fn declared_off(at: &str, dec: &Value, lit: usize, total: usize) -> Vec<String> {
    let mut off = Vec::new();
    for (field, want) in [("count", lit), ("total", total)] {
        if let Some(got) = dec.get(field) {
            if got.as_u64() != Some(want as u64) {
                off.push(format!(
                    "{at}: declared {field} {got} is not the {want} the units give"
                ));
            }
        }
    }
    off
}

/// A tally's lit count under its rule, counted again from its members' values (lit_codes), against its declaration.
fn lit_tally_off(at: &str, members: &Value, rule: &Value, dec: &Value) -> Vec<String> {
    let ms: Vec<(&str, f64, &Value)> = members
        .as_array()
        .into_iter()
        .flatten()
        .filter_map(|m| Some((m["code"].as_str()?, m["value"].as_f64()?, &m["flag"])))
        .collect();
    if ms.is_empty() || Some(ms.len()) != members.as_array().map(Vec::len) {
        return vec![format!("{at}: a member with no code or no number")];
    }
    let op = rule["op"].as_str().unwrap_or_default();
    let lit: Vec<&str> = match (op, rule["ref"].as_f64(), rule["k"].as_u64()) {
        ("ge" | "gt" | "le" | "lt", Some(t), _) => ms
            .iter()
            .filter(|(_, v, _)| match op {
                "ge" => *v >= t,
                "gt" => *v > t,
                "le" => *v <= t,
                _ => *v < t,
            })
            .map(|m| m.0)
            .collect(),
        ("top" | "bottom", _, Some(k)) if k >= 1 && (k as usize) < ms.len() => {
            let mut vs: Vec<f64> = ms.iter().map(|m| m.1).collect();
            vs.sort_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));
            if op == "top" {
                vs.reverse();
            }
            let (cut, next) = (vs[k as usize - 1], vs[k as usize]);
            if cut == next {
                return vec![format!("{at}: the rule's cut falls inside a tie")];
            }
            ms.iter()
                .filter(|m| if op == "top" { m.1 >= cut } else { m.1 <= cut })
                .map(|m| m.0)
                .collect()
        }
        _ => return vec![format!("{at}: the rule {rule} reads no count")],
    };
    let mut off: Vec<String> = ms
        .iter()
        .filter(|(c, _, flag)| flag.as_bool().is_some_and(|f| f != lit.contains(c)))
        .map(|(c, _, _)| format!("{at}: the flag of {c} is not the one the rule gives"))
        .collect();
    off.extend(declared_off(at, dec, lit.len(), ms.len()));
    off
}

/// A proportion's K of N ({share, figures, declared}): K = figures x share, half to even, on the share's shortest decimal
/// (Exact::of, Python's Decimal(repr(share))); the declared count must be K and the total N.
fn lit_proportion_off(at: &str, p: &Value) -> Vec<String> {
    let (Some(share), Some(n)) = (p["share"].as_f64(), p["figures"].as_u64()) else {
        return vec![format!("{at}: a proportion with no share or no figures")];
    };
    let k = Exact::of(share)
        .filter(|_| (0.0..=1.0).contains(&share))
        .and_then(|e| {
            let num = e.n.checked_mul(i128::from(n))?;
            let (q, r) = (num.div_euclid(e.d), num.rem_euclid(e.d));
            Some(match (2 * r).cmp(&e.d) {
                std::cmp::Ordering::Less => q,
                std::cmp::Ordering::Greater => q + 1,
                std::cmp::Ordering::Equal => q + q.rem_euclid(2),
            })
        });
    let Some(k) = k else {
        return vec![format!(
            "{at}: the proportion's share {share} is not on 0..1"
        )];
    };
    let dec = &p["declared"];
    if dec.get("count").is_none() || dec.get("total").is_none() {
        return vec![format!(
            "{at}: a proportion needs its declared count and total"
        )];
    }
    declared_off(at, dec, k as usize, n as usize)
}

/// A leaf request (the visual group's LeafFill; for the gates, `LEAF_REQ` as the gate scripts dump it) as its spec, its rows
/// (the stand-in's ledger lines, which have no table, left out) and its tables in the order the spec gives them.
pub(crate) fn stored_request(req: &Value) -> (Spec, Vec<Row>, Vec<String>) {
    let s = &req["knobs"]["spec"];
    let facts = s["facts"]
        .as_object()
        .map(|o| o.iter().map(|(k, q)| (k.clone(), q.clone())).collect())
        .unwrap_or_default();
    let members = req["knobs"]["members"].as_array().map(|m| {
        m.iter()
            .filter_map(|c| c.as_str().map(str::to_string))
            .collect()
    });
    let rows = req["rows"]
        .as_array()
        .into_iter()
        .flatten()
        .filter(|r| r["table"].is_string())
        .map(|r| Row {
            src: r["src"].as_str().unwrap_or_default().to_string(),
            table: r["table"].as_str().unwrap_or_default().to_string(),
            dims: r["dims"]
                .as_object()
                .into_iter()
                .flatten()
                .map(|(k, v)| (k.clone(), v.as_str().unwrap_or_default().to_string()))
                .collect(),
            time: r["time"].as_str().unwrap_or_default().to_string(),
            value: r["value"]
                .as_str()
                .and_then(|v| v.parse().ok())
                .unwrap_or(f64::NAN),
        })
        .collect();
    let tables = s["tables"]
        .as_object()
        .map(|o| o.keys().cloned().collect())
        .unwrap_or_default();
    let spec = Spec {
        facts,
        fmts: s["fmts"].clone(),
        members,
        // none when the request has none; one that does not read keeps why, so the page check refuses the page instead
        // of passing it unchecked
        asked_places: (!s["asked_places"].is_null()).then(|| {
            serde_json::from_value(s["asked_places"].clone()).unwrap_or_else(|e| AskedPlaces {
                unread: Some(e.to_string()),
                ..Default::default()
            })
        }),
        // none when the request has none; one that does not read keeps why, so the page check refuses the page instead
        // of passing it unchecked
        basis: (!s["basis"].is_null()).then(|| {
            serde_json::from_value(s["basis"].clone()).unwrap_or_else(|e| Basis {
                unread: Some(e.to_string()),
                ..Default::default()
            })
        }),
    };
    (spec, rows, tables)
}

/// What a ranked table's concentration facts are built over (concentration_facts): the table, its place dimension, the year
/// and the year before (none: the table has one year), the page's value format, the pool's codes with their values at the
/// year (and at the year before, none where a code has no row there), the registered total row's code and values when the
/// table has one, the ladder of top-n sizes tried and the least share the top n must hold, and the code sets the page's
/// selects hold (each select's result, in its order): a fact filter's code set is one of them or the page tree refuses it
/// (next_tree_gen as_refs), so a top n no select holds is never declared.
pub(crate) struct Ranked<'a> {
    pub table: &'a str,
    pub by: &'a str,
    pub time: &'a str,
    pub prev: Option<&'a str>,
    pub fmt: &'a str,
    pub at: &'a [(String, f64, Option<f64>)],
    pub total: Option<(&'a str, f64, Option<f64>)>,
    pub ladder: &'a [usize],
    pub at_least: f64,
    pub held: &'a [Vec<String>],
}

/// The concentration of a ranked table as fact specs, each one the ledger recomputes from the rows (no number is written
/// here): the top n's sum (conc_top) and its count (conc_n), the whole (conc_whole: the registered total row, or with none
/// the pool's sum and its count conc_pool), the top n's share of it (conc_share), the rest (conc_rest) and the top n as a
/// multiple of the rest (conc_x_rest, only when the top holds more); with a year before, the whole then (conc_whole0) and
/// its rise or fall (conc_rise_by and its share conc_rise, or conc_fall_by and conc_fall). n is the smallest of the ladder
/// whose top n holds `at_least` of the whole, with at least as many members left as it takes, and whose codes, highest
/// first, are just one of `held` (a select of the page), as the whole's are (the pool's codes, or the total row's one code
/// alone: a page with a total row but no select of just its code has no concentration); none holds: no fact. Every
/// value must be above 0 (a member at 0 is never counted into a share) and the members must not sum above the total.
pub(crate) fn concentration_facts(r: &Ranked) -> Vec<(String, Value)> {
    let mut at: Vec<&(String, f64, Option<f64>)> = r.at.iter().collect();
    // highest first; a stable sort keeps the pool's order on a tie
    at.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal));
    if at.len() < 4 || at.iter().any(|(_, v, _)| !(v.is_finite() && *v > 0.0)) {
        return Vec::new();
    }
    let sum: f64 = at.iter().map(|(_, v, _)| v).sum();
    let whole = match r.total {
        Some((_, t, _)) if t.is_finite() && sum <= t * (1.0 + 1e-9) => t,
        Some(_) => return Vec::new(),
        None => sum,
    };
    let held = |codes: &[&str]| {
        r.held
            .iter()
            .any(|h| h.len() == codes.len() && h.iter().zip(codes).all(|(a, b)| a == b))
    };
    let pool: Vec<&str> = r.at.iter().map(|(c, _, _)| c.as_str()).collect();
    // the whole's filter is a literal code set the page tree holds only as a select whose result is just it (as_refs): the
    // pool's codes, or the total row's one code
    let whole_held = match r.total {
        Some((code, _, _)) => held(&[code]),
        None => held(&pool),
    };
    if !whole_held {
        return Vec::new();
    }
    let Some(k) = r.ladder.iter().copied().find(|k| {
        *k >= 2
            && 2 * k <= at.len()
            && at.iter().take(*k).map(|(_, v, _)| v).sum::<f64>() / whole >= r.at_least
            && held(
                &at.iter()
                    .take(*k)
                    .map(|(c, _, _)| c.as_str())
                    .collect::<Vec<_>>(),
            )
    }) else {
        return Vec::new();
    };
    let top: Vec<&str> = at.iter().take(k).map(|(c, _, _)| c.as_str()).collect();
    let top_sum: f64 = at.iter().take(k).map(|(_, v, _)| v).sum();
    let read = |filter: Value, time: &str| json!({"table": r.table, "filter": {r.by: filter}, "time": time, "fmt": r.fmt});
    let count = |codes: &[&str]| json!({"op": "n", "by": r.by, "table": r.table, "filter": {r.by: codes}, "time": r.time, "fmt": "n"});
    // the whole at a year as an op last over that one year, so its period prints with it ({conc_whole.t})
    let whole_at = |time: &str| {
        let filter = match r.total {
            Some((code, _, _)) => json!(code),
            None => json!(pool),
        };
        json!({"op": "last", "table": r.table, "filter": {r.by: filter}, "from": time, "to": time, "fmt": r.fmt})
    };
    let mut out = vec![
        ("conc_top".to_string(), read(json!(top), r.time)),
        ("conc_n".to_string(), count(&top)),
        ("conc_whole".to_string(), whole_at(r.time)),
        (
            "conc_share".to_string(),
            json!({"op": "share", "a": "conc_top", "b": "conc_whole", "fmt": "pct"}),
        ),
    ];
    if r.total.is_none() {
        out.push(("conc_pool".to_string(), count(&pool)));
    }
    let rest = whole - top_sum;
    if rest > 0.0 {
        out.push((
            "conc_rest".to_string(),
            json!({"op": "minus", "a": "conc_whole", "b": "conc_top", "fmt": r.fmt}),
        ));
        if top_sum > rest {
            out.push((
                "conc_x_rest".to_string(),
                json!({"op": "times", "a": "conc_top", "b": "conc_rest", "fmt": "times"}),
            ));
        }
    }
    // the whole the year before: the total row's then, or the pool's sum where every member has its row then
    let before = r.prev.and_then(|p| {
        let w0 = match r.total {
            Some((_, _, t0)) => t0,
            None => at.iter().map(|(_, _, b)| *b).sum::<Option<f64>>(),
        };
        w0.filter(|w| w.is_finite() && *w > 0.0).map(|w| (p, w))
    });
    if let Some((p, w0)) = before {
        if whole != w0 {
            out.push(("conc_whole0".to_string(), whole_at(p)));
            let (word, a, b) = if whole > w0 {
                ("rise", "conc_whole", "conc_whole0")
            } else {
                ("fall", "conc_whole0", "conc_whole")
            };
            out.push((
                format!("conc_{word}_by"),
                json!({"op": "minus", "a": a, "b": b, "fmt": r.fmt}),
            ));
            out.push((
                format!("conc_{word}"),
                json!({"op": "share", "a": format!("conc_{word}_by"), "b": "conc_whole0", "fmt": "pct"}),
            ));
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    /// Generated by running the prototype's facts.py on the two ring pages (base merged): the rows its queries read, the
    /// member list, the sha256 of each input file, and what it computed. Not typed by hand.
    const GAS: &str = include_str!("../fixtures/next_facts/gas-ring.json");
    const ASY: &str = include_str!("../fixtures/next_facts/asy-ring.json");

    fn fixture(page: &str) -> (Spec, Vec<Row>, Value) {
        let d: Value = serde_json::from_str(page).unwrap();
        let facts = d["facts"]
            .as_array()
            .unwrap()
            .iter()
            .map(|p| (p[0].as_str().unwrap().to_string(), p[1].clone()))
            .collect();
        let members = d["members"]
            .as_array()
            .unwrap()
            .iter()
            .map(|m| m.as_str().unwrap().to_string())
            .collect();
        let rows = d["rows"]
            .as_array()
            .unwrap()
            .iter()
            .map(|r| Row {
                src: r["src"].as_str().unwrap().to_string(),
                table: r["table"].as_str().unwrap().to_string(),
                dims: r["dims"]
                    .as_object()
                    .unwrap()
                    .iter()
                    .map(|(k, v)| (k.clone(), v.as_str().unwrap().to_string()))
                    .collect(),
                time: r["time"].as_str().unwrap().to_string(),
                value: r["value"].as_str().unwrap().parse().unwrap(),
            })
            .collect();
        let spec = Spec {
            facts,
            fmts: d["fmts"].clone(),
            members: Some(members),
            asked_places: None,
            basis: None,
        };
        (spec, rows, d["golden"].clone())
    }

    fn against_golden(page: &str, expect: usize) {
        let (spec, rows, golden) = fixture(page);
        let facts = compute(&spec, &rows).unwrap();
        let golden = golden.as_array().unwrap();
        assert_eq!(golden.len(), expect);
        assert_eq!(facts.len(), golden.len());
        for (f, g) in facts.iter().zip(golden) {
            let (k, g) = (g[0].as_str().unwrap(), &g[1]);
            assert_eq!(f.key, k);
            // serde_json may read the golden float a unit off in the last place; the text is the exact check
            let gv = g["v"].as_f64().unwrap();
            assert!(
                (f.v - gv).abs() <= 1e-12 * gv.abs().max(1.0),
                "{k} value {} against {gv}",
                f.v
            );
            assert_eq!(text(f, &spec.fmts, false).unwrap(), g["text"], "{k} text");
            // the prototype's bare share kept its "%"; here a bare number is digits only and the leaf writes the "%"
            let bare = g["bare"].as_str().unwrap();
            let bare = if f.fmt == "pct" {
                bare.trim_end_matches('%')
            } else {
                bare
            };
            assert_eq!(text(f, &spec.fmts, true).unwrap(), bare, "{k} bare");
            assert_eq!(f.t.as_deref(), g["t"].as_str(), "{k} period");
            match g["tlabel"].as_str() {
                Some(l) => assert_eq!(
                    num(f, &spec.fmts, Part::Period).unwrap().text,
                    l,
                    "{k} period label"
                ),
                None => assert!(
                    num(f, &spec.fmts, Part::Period).is_err(),
                    "{k} has no period"
                ),
            }
            assert_eq!(f.n.map(|n| n as u64), g["n"].as_u64(), "{k} n");
            let who: Vec<&str> = g["who"]
                .as_array()
                .into_iter()
                .flatten()
                .filter_map(Value::as_str)
                .collect();
            assert_eq!(f.who, who, "{k} who");
            assert!(!f.reads.is_empty(), "{k} reads no row");
        }
    }

    #[test]
    fn gas_ring_facts_print_as_the_prototype_does() {
        against_golden(GAS, 52);
    }

    #[test]
    fn asylum_ring_facts_print_as_the_prototype_does() {
        against_golden(ASY, 55);
    }

    #[test]
    fn fixtures_name_the_input_files_they_were_made_from() {
        for page in [GAS, ASY] {
            let d: Value = serde_json::from_str(page).unwrap();
            let inputs = d["inputs"].as_array().unwrap();
            assert!(!inputs.is_empty());
            for i in inputs {
                assert_eq!(i["sha256"].as_str().unwrap().len(), 64, "{i}");
            }
        }
    }

    fn row(table: &str, geo: &str, time: &str, value: f64) -> Row {
        Row {
            src: format!("series:{table}/{geo}:{time}:v"),
            table: table.into(),
            dims: [("geo".to_string(), geo.to_string())].into(),
            time: time.into(),
            value,
        }
    }

    fn spec(facts: Value, members: Option<&[&str]>) -> Spec {
        Spec {
            facts: facts
                .as_object()
                .unwrap()
                .iter()
                .map(|(k, q)| (k.clone(), q.clone()))
                .collect(),
            fmts: json!({"m": {"scale": 0.01, "dec": 0, "suffix": " 亿"}, "time": {}}),
            members: members.map(|m| m.iter().map(|s| s.to_string()).collect()),
            asked_places: None,
            basis: None,
        }
    }

    fn by_key(s: &Spec, rows: &[Row]) -> BTreeMap<String, Fact> {
        compute(s, rows)
            .unwrap()
            .into_iter()
            .map(|f| (f.key.clone(), f))
            .collect()
    }

    /// 12-02 (q6's storyline): the concentration facts of a ranked table, on two shapes, each recomputed from the rows here.
    /// One year with a registered total (asylum applicants by citizenship, test values shaped as q6's): the top two hold
    /// 25.3% and the top three 30.7%, under a third, so n is 5 (39.2%), the whole the total row, no year before. Two years
    /// with no total: the top two hold 80% of the pool's sum, the whole is the pool's (its count said), and it rose from 90.
    /// A member at 0, or a ladder none of whose top n holds the least share, gives no fact; so does a top n (or, with no
    /// total, a pool; with one, the total's code alone) no select of the page holds just, which the page tree would refuse
    /// as a fact filter code set.
    #[test]
    fn concentration_takes_the_smallest_top_n_that_holds_a_third() {
        let codes = ["AF", "VE", "SY", "BD", "TR", "CO", "PK", "GN", "ML", "SO"];
        let vals = [
            112310.0, 90950.0, 43290.0, 37350.0, 31010.0, 30000.0, 25000.0, 20000.0, 15000.0,
            14000.0,
        ];
        let at: Vec<(String, f64, Option<f64>)> = codes
            .iter()
            .zip(vals)
            .map(|(c, v)| (c.to_string(), v, None))
            .collect();
        let sets = |s: &[&[&str]]| -> Vec<Vec<String>> {
            s.iter()
                .map(|c| c.iter().map(|x| x.to_string()).collect())
                .collect()
        };
        let held = sets(&[&codes, &codes[..5], &["TOTAL"]]);
        let one = Ranked {
            table: "asy",
            by: "geo",
            time: "2025",
            prev: None,
            fmt: "m",
            at: &at,
            total: Some(("TOTAL", 802910.0, None)),
            ladder: &[2, 3, 5, 10],
            at_least: 0.3333,
            held: &held,
        };
        // the page's selects hold the pool but not its top five: no fact, not a code set the page tree would refuse
        let pool_only = sets(&[&codes, &["TOTAL"]]);
        assert!(concentration_facts(&Ranked {
            held: &pool_only,
            ..one
        })
        .is_empty());
        // the top five held but no select of just the total row's code: its whole would be a filter the page tree
        // refuses, so no fact either
        let no_total = sets(&[&codes, &codes[..5]]);
        assert!(concentration_facts(&Ranked {
            held: &no_total,
            ..one
        })
        .is_empty());
        let facts = concentration_facts(&one);
        let keys: Vec<&str> = facts.iter().map(|(k, _)| k.as_str()).collect();
        assert_eq!(
            keys,
            [
                "conc_top",
                "conc_n",
                "conc_whole",
                "conc_share",
                "conc_rest"
            ]
        );
        assert_eq!(
            facts[0].1,
            json!({"table": "asy", "filter": {"geo": ["AF", "VE", "SY", "BD", "TR"]}, "time": "2025", "fmt": "m"})
        );
        let mut rows: Vec<Row> = codes
            .iter()
            .zip(vals)
            .map(|(c, v)| row("asy", c, "2025", v))
            .collect();
        rows.push(row("asy", "TOTAL", "2025", 802910.0));
        let s = spec(Value::Object(facts.into_iter().collect()), None);
        let got = by_key(&s, &rows);
        assert!((got["conc_share"].v - 314910.0 / 802910.0).abs() < 1e-12);
        assert_eq!(got["conc_n"].v, 5.0);
        assert_eq!(got["conc_rest"].v, 802910.0 - 314910.0);

        // two years, no total: the pool's sum, its count, the top over the rest and the rise
        let two: Vec<(String, f64, Option<f64>)> = [
            ("A", 50.0, 40.0),
            ("B", 30.0, 30.0),
            ("C", 10.0, 10.0),
            ("D", 5.0, 5.0),
            ("E", 3.0, 3.0),
            ("F", 2.0, 2.0),
        ]
        .iter()
        .map(|(c, v, b)| (c.to_string(), *v, Some(*b)))
        .collect();
        let held_two = sets(&[&["A", "B", "C", "D", "E", "F"], &["A", "B"]]);
        let years = Ranked {
            time: "2024",
            prev: Some("2023"),
            at: &two,
            total: None,
            held: &held_two,
            ..one
        };
        // with no total the whole is the pool's: a pool no select holds just gives no fact
        let top_only = sets(&[&["A", "B"]]);
        assert!(concentration_facts(&Ranked {
            held: &top_only,
            ..years
        })
        .is_empty());
        let facts = concentration_facts(&years);
        let keys: Vec<&str> = facts.iter().map(|(k, _)| k.as_str()).collect();
        assert_eq!(
            keys,
            [
                "conc_top",
                "conc_n",
                "conc_whole",
                "conc_share",
                "conc_pool",
                "conc_rest",
                "conc_x_rest",
                "conc_whole0",
                "conc_rise_by",
                "conc_rise"
            ]
        );
        let rows: Vec<Row> = two
            .iter()
            .flat_map(|(c, v, b)| [row("asy", c, "2024", *v), row("asy", c, "2023", b.unwrap())])
            .collect();
        let s = spec(Value::Object(facts.into_iter().collect()), None);
        let got = by_key(&s, &rows);
        assert_eq!(got["conc_n"].v, 2.0);
        assert_eq!(got["conc_pool"].v, 6.0);
        assert!((got["conc_share"].v - 0.8).abs() < 1e-12);
        assert!((got["conc_x_rest"].v - 4.0).abs() < 1e-12);
        assert_eq!(got["conc_whole0"].v, 90.0);
        assert_eq!(got["conc_whole0"].t.as_deref(), Some("2023"));
        assert!((got["conc_rise"].v - 10.0 / 90.0).abs() < 1e-12);

        // a member at 0, or no top n of the ladder holding the least share: no fact
        let mut zero = two.clone();
        zero[5].1 = 0.0;
        assert!(concentration_facts(&Ranked { at: &zero, ..years }).is_empty());
        assert!(concentration_facts(&Ranked {
            at_least: 0.99,
            ..years
        })
        .is_empty());
    }

    /// Owner 11-22 (a story is computed and simulated): a rate a year takes its years from its operands' own times, a
    /// straight line carries a start at a rate to a year, the year a target is reached is the first whole year at or
    /// above it, and the largest one-year rise names its year. Each is worked out from the rows and refused when a year
    /// is missing, the order is wrong or the target is never reached.
    #[test]
    fn rates_lines_and_target_years_take_their_years_from_the_facts() {
        let rows = [
            row("r", "EU", "2005", 10.2),
            row("r", "EU", "2019", 19.9),
            row("r", "EU", "2020", 22.0),
            row("r", "EU", "2024", 25.2),
            row("t", "EU", "2030", 42.5),
        ];
        let base = json!({
            "now": {"table": "r", "time": "2024", "fmt": "x"},
            "was": {"table": "r", "time": "2005", "fmt": "x"},
            "goal": {"table": "t", "time": "2030", "fmt": "x"},
            "past": {"op": "per_year", "a": "now", "b": "was", "fmt": "x"},
            "line": {"op": "line_at", "start": "now", "rate": "past", "at": "2030", "fmt": "x"},
            "best": {"op": "step_max", "table": "r", "fmt": "x"},
            "when": {"op": "reach_year", "start": "now", "rate": "best", "target": "goal", "fmt": "n"},
            "grow": {"op": "cagr", "a": "now", "b": "was", "fmt": "pct"},
        });
        let f = by_key(&spec(base.clone(), None), &rows);
        assert_eq!(f["past"].n, Some(19));
        assert!((f["past"].v - 15.0 / 19.0).abs() < 1e-12);
        assert_eq!(text(&f["past"], &json!({}), false).unwrap(), "0.8");
        assert_eq!(text(&f["line"], &json!({}), false).unwrap(), "29.9");
        assert_eq!(f["line"].t.as_deref(), Some("2030"));
        assert_eq!(f["line"].reads, ["fact:now", "fact:past"]);
        assert_eq!(f["best"].t.as_deref(), Some("2020"));
        assert_eq!(text(&f["best"], &json!({}), false).unwrap(), "2.1");
        assert_eq!(
            f["best"].reads,
            ["series:r/EU:2019:v", "series:r/EU:2020:v"]
        );
        assert_eq!((f["when"].v, f["when"].n), (2033.0, Some(9)));
        assert_eq!(f["when"].exact, Some(Exact::int(2033)));
        assert_eq!(f["best"].exact, Exact::new(21, 10));
        // a gap the rate covers exactly is that many years, not one more (review 11-22: 0.3 / 0.1 is 3.0000000000000004)
        let edge = [
            row("r", "EU", "2020", 0.6),
            row("r", "EU", "2021", 0.7),
            row("t", "EU", "2030", 1.0),
        ];
        let e = by_key(
            &spec(
                json!({
                    "now": {"table": "r", "time": "2021", "fmt": "x"},
                    "goal": {"table": "t", "time": "2030", "fmt": "x"},
                    "step": {"op": "step_max", "table": "r", "fmt": "x"},
                    "when": {"op": "reach_year", "start": "now", "rate": "step", "target": "goal", "fmt": "n"},
                }),
                None,
            ),
            &edge,
        );
        assert_eq!((e["when"].v, e["when"].n), (2024.0, Some(3)));
        // a month missing between two rows is no step
        let months = [
            row("m", "EU", "2024-01", 1.0),
            row("m", "EU", "2024-03", 9.0),
            row("m", "EU", "2024-04", 10.0),
        ];
        let m = by_key(
            &spec(
                json!({"s": {"op": "step_max", "table": "m", "fmt": "x"}}),
                None,
            ),
            &months,
        );
        assert_eq!((m["s"].t.as_deref(), m["s"].v), (Some("2024-04"), 1.0));
        assert_eq!(text(&f["grow"], &json!({}), false).unwrap(), "5%");
        let refused = |patch: Value, why: &str| {
            let mut q = base.clone();
            for (k, v) in patch.as_object().unwrap() {
                q[k] = v.clone();
            }
            let e = compute(&spec(q, None), &rows).unwrap_err();
            assert!(e.contains(why), "{e}");
        };
        refused(
            json!({"past": {"op": "per_year", "a": "was", "b": "now", "fmt": "x"}}),
            "after b",
        );
        refused(
            json!({"past": {"op": "per_year", "a": "best", "b": "was", "fmt": "x"}}),
            "no one time",
        );
        refused(
            json!({"line": {"op": "line_at", "start": "now", "rate": "past", "at": "2020", "fmt": "x"}}),
            "after the start",
        );
        refused(
            json!({"best": {"op": "minus", "a": "was", "b": "now", "fmt": "x"}}),
            "never reaches",
        );
    }

    /// Owner 11-22: the first period one series passes another, how far the members spread at a time, and the mean change
    /// of the members that stood highest (or lowest) at the start, every member read and none skipped.
    #[test]
    fn crossings_spreads_and_group_changes_read_every_member() {
        let mut rows = vec![];
        for (g, a, b) in [
            ("A", 40.0, 60.0),
            ("B", 30.0, 35.0),
            ("C", 10.0, 30.0),
            ("D", 2.0, 6.0),
        ] {
            rows.push(row("r", g, "2005", a));
            rows.push(row("r", g, "2024", b));
        }
        for (t, w, c) in [
            ("2018", 10.0, 20.0),
            ("2019", 12.0, 15.0),
            ("2020", 14.0, 12.0),
            ("2021", 13.0, 14.0),
        ] {
            rows.push(row("w", "EU", t, w));
            rows.push(row("c", "EU", t, c));
        }
        let members: &[&str] = &["A", "B", "C", "D"];
        let s = spec(
            json!({
                "cross": {"op": "first_above", "a": {"table": "w"}, "b": {"table": "c"}, "fmt": "x"},
                "sd": {"op": "spread", "table": "r", "by": "geo", "time": "2024", "fmt": "x"},
                "lo": {"op": "group_change", "table": "r", "by": "geo", "from": "2005", "to": "2024", "part": "bottom", "k": 2, "fmt": "x"},
                "hi": {"op": "group_change", "table": "r", "by": "geo", "from": "2005", "to": "2024", "part": "top", "k": 2, "fmt": "x"},
            }),
            Some(members),
        );
        let f = by_key(&s, &rows);
        assert_eq!(
            (f["cross"].t.as_deref(), f["cross"].v),
            (Some("2020"), 14.0)
        );
        assert_eq!(
            f["cross"].reads,
            ["series:w/EU:2020:v", "series:c/EU:2020:v"]
        );
        let mean = (60.0 + 35.0 + 30.0 + 6.0) / 4.0;
        let sd = ([60.0, 35.0, 30.0, 6.0f64]
            .iter()
            .map(|v| (v - mean).powi(2))
            .sum::<f64>()
            / 4.0)
            .sqrt();
        assert!((f["sd"].v - sd).abs() < 1e-12);
        assert_eq!(f["sd"].reads.len(), 4);
        assert_eq!(
            (f["lo"].v, f["lo"].who.clone()),
            (12.0, vec!["C".to_string(), "D".to_string()])
        );
        assert_eq!(
            (f["hi"].v, f["hi"].who.clone()),
            (12.5, vec!["A".to_string(), "B".to_string()])
        );
        // a member with no row is not skipped
        rows.retain(|r| !(r.dims["geo"] == "D" && r.time == "2024"));
        let e = compute(&s, &rows).unwrap_err();
        assert!(e.contains("no row at 2024 for D"), "{e}");
    }

    #[test]
    fn low_peak_and_last_take_the_first_period_on_a_tie() {
        let rows = [
            row("a", "X", "2020", 5.0),
            row("a", "X", "2021", 3.0),
            row("a", "X", "2022", 3.0),
            row("a", "X", "2023", 5.0),
        ];
        let s = spec(
            json!({
                "lo": {"op": "low", "table": "a", "fmt": "m"},
                "hi": {"op": "peak", "table": "a", "fmt": "m"},
                "la": {"op": "last", "table": "a", "fmt": "m"},
                "hi22": {"op": "peak", "table": "a", "fmt": "m", "from": "2022"},
            }),
            None,
        );
        let f: BTreeMap<String, Fact> = compute(&s, &rows)
            .unwrap()
            .into_iter()
            .map(|f| (f.key.clone(), f))
            .collect();
        assert_eq!((f["lo"].t.as_deref(), f["lo"].v), (Some("2021"), 3.0));
        assert_eq!((f["hi"].t.as_deref(), f["hi"].v), (Some("2020"), 5.0));
        assert_eq!(f["la"].t.as_deref(), Some("2023"));
        assert_eq!(f["hi22"].t.as_deref(), Some("2023"));
        assert_eq!(f["lo"].reads, ["series:a/X:2021:v"]);
    }

    /// Plan v4 item 6 (GB/T 8170, rounded once on the exact decimal value): a row value of exactly .5 at the last place
    /// kept goes to the even digit on its decimal text, not on the binary number (54.635 prints 54.64, which the float
    /// 54.634999... printed 54.63); a difference and a mean are worked out from the rows' decimals (113.5 less the mean of
    /// four rows, 10.45, prints 10.4, which the float 10.450000000000003 printed 10.5); a tie that the even digit already
    /// rounded down stays (12,422.5 prints 12,422; 45 less 34.5 prints 10); a share prints its exact percent; and a fact
    /// read back from a stored request (no exact value) prints from its float as before.
    #[test]
    fn a_number_is_rounded_once_on_its_exact_decimal_value() {
        let rows = [
            row("a", "NGA", "2024", 54.635),
            row("a", "IND", "2024", 72.235),
            row("a", "NER", "2024", 113.5),
            row("a", "TCD", "2024", 100.6),
            row("a", "SLE", "2024", 93.8),
            row("a", "SOM", "2024", 104.3),
            row("b", "X", "2024", 12422.5),
            row("b", "Y", "2024", 45.0),
            row("b", "Z", "2024", 34.5),
        ];
        let four = ["NER", "TCD", "SLE", "SOM"];
        let mut s = spec(
            json!({
                "lo": {"table": "a", "filter": {"geo": "NGA"}, "time": "2024", "fmt": "yr"},
                "ind": {"table": "a", "filter": {"geo": "IND"}, "time": "2024", "fmt": "yr"},
                "hi": {"table": "a", "filter": {"geo": "NER"}, "time": "2024", "fmt": "p"},
                "mean_sum": {"table": "a", "filter": {"geo": four}, "time": "2024", "fmt": "p"},
                "mean_n": {"op": "n", "by": "geo", "table": "a", "filter": {"geo": four}, "time": "2024", "fmt": "n"},
                "mean": {"op": "times", "a": "mean_sum", "b": "mean_n", "fmt": "p"},
                "vs_mean": {"op": "minus", "a": "hi", "b": "mean", "fmt": "p"},
                "x": {"table": "b", "filter": {"geo": "X"}, "time": "2024", "fmt": "w"},
                "y": {"table": "b", "filter": {"geo": "Y"}, "time": "2024", "fmt": "w"},
                "z": {"table": "b", "filter": {"geo": "Z"}, "time": "2024", "fmt": "w"},
                "gap": {"op": "minus", "a": "y", "b": "z", "fmt": "w"},
                "part": {"op": "share", "a": "z", "b": "y"},
            }),
            None,
        );
        s.fmts = json!({"yr": {"scale": 1, "dec": 2, "suffix": " 年"}, "p": {"scale": 1, "dec": 1, "suffix": ""},
            "w": {"scale": 1, "dec": 0, "suffix": ""}, "time": {}});
        let f: BTreeMap<String, Fact> = compute(&s, &rows)
            .unwrap()
            .into_iter()
            .map(|f| (f.key.clone(), f))
            .collect();
        let t = |k: &str| text(&f[k], &s.fmts, true).unwrap();
        assert_eq!(
            (t("lo"), t("ind")),
            ("54.64".to_string(), "72.24".to_string())
        );
        assert_eq!(
            fixed(f["lo"].v, 2, false),
            "54.63",
            "the float alone rounds the other way"
        );
        assert_eq!(f["vs_mean"].v, 10.450000000000003);
        assert_eq!(
            (t("mean"), t("vs_mean")),
            ("103.0".to_string(), "10.4".to_string())
        );
        assert_eq!((t("x"), t("gap")), ("12,422".to_string(), "10".to_string()));
        // 34.5 / 45 = 76.666...%
        assert_eq!(t("part"), "77");
        // a negative value keeps its minus; a stored fact has no exact value and prints its float
        let mut neg = f["gap"].clone();
        neg.exact = Some(Exact::of(-0.25).unwrap());
        assert_eq!(
            text(&neg, &json!({"w": {"scale": 1, "dec": 1}}), true).unwrap(),
            "-0.2"
        );
        let stored: Fact = serde_json::from_value(serde_json::to_value(&f["lo"]).unwrap()).unwrap();
        assert_eq!(
            (stored.exact, text(&stored, &s.fmts, true).unwrap()),
            (None, "54.63".to_string())
        );
        assert_eq!(stored, f["lo"], "the stored fields are the same fact");
        // the display part rounds the exact value too
        assert_eq!(
            display(&f["lo"], &s.fmts).unwrap().map(|n| n.text),
            Some("54.6".to_string())
        );
    }

    /// Two shares of one whole added (a composition note's "the two largest together"): the sum is computed from the
    /// rows' exact values and rounded once, so a third plus a third prints 67, not the printed 33 plus 33.
    #[test]
    fn two_shares_of_one_whole_add_on_their_exact_values() {
        let rows = [
            row("a", "X", "2024", 1.0),
            row("a", "Y", "2024", 1.0),
            row("a", "Z", "2024", 1.0),
            row("a", "ALL", "2024", 3.0),
        ];
        let mut s = spec(
            json!({
                "x": {"table": "a", "filter": {"geo": "X"}, "time": "2024", "fmt": "w"},
                "y": {"table": "a", "filter": {"geo": "Y"}, "time": "2024", "fmt": "w"},
                "all": {"table": "a", "filter": {"geo": "ALL"}, "time": "2024", "fmt": "w"},
                "sx": {"op": "share", "a": "x", "b": "all"},
                "sy": {"op": "share", "a": "y", "b": "all"},
                "two": {"op": "plus", "a": "sx", "b": "sy", "fmt": "pct"},
            }),
            None,
        );
        s.fmts = json!({"w": {"scale": 1, "dec": 0, "suffix": ""}, "time": {}});
        let f: BTreeMap<String, Fact> = compute(&s, &rows)
            .unwrap()
            .into_iter()
            .map(|f| (f.key.clone(), f))
            .collect();
        let t = |k: &str| text(&f[k], &s.fmts, true).unwrap();
        assert_eq!((t("sx"), t("sy")), ("33".to_string(), "33".to_string()));
        assert_eq!(t("two"), "67");
        assert_eq!(f["two"].exact, Exact::int(2).div(Exact::int(3)));
        assert_eq!(
            f["two"].reads,
            vec![format!("{FACT_SRC}sx"), format!("{FACT_SRC}sy")]
        );
    }

    /// Owner 11-06: a difference asked of its operands as printed (of_printed) is refused, never computed.
    #[test]
    fn a_difference_of_printed_operands_is_refused() {
        let rows = [row("a", "X", "2020", 6.31), row("a", "Y", "2020", 3.53)];
        let facts = |of: bool| {
            let mut gap = json!({"op": "minus", "a": "x", "b": "y", "fmt": "m"});
            if of {
                gap["of_printed"] = json!([{"scale": 1, "dec": 0}, {"scale": 1, "dec": 0}]);
            }
            json!({"x": {"table": "a", "filter": {"geo": "X"}, "time": "2020", "fmt": "m"},
                   "y": {"table": "a", "filter": {"geo": "Y"}, "time": "2020", "fmt": "m"}, "gap": gap})
        };
        let e = compute(&spec(facts(true), None), &rows).unwrap_err();
        assert!(e.contains("gap: of_printed is refused"), "{e}");
        let f = compute(&spec(facts(false), None), &rows).unwrap();
        assert!((f.iter().find(|f| f.key == "gap").unwrap().v - 2.78).abs() < 1e-9);
    }

    #[test]
    fn nothing_is_guessed() {
        let rows = [row("a", "X", "2020", 0.0), row("a", "Y", "2020", 4.0)];
        let refused = |facts: Value, members: Option<&[&str]>, why: &str| {
            let e = compute(&spec(facts, members), &rows).unwrap_err();
            assert!(e.contains(why), "{e}");
        };
        refused(
            json!({"z": {"table": "a", "filter": {"geo": "X"}, "time": "2020", "fmt": "m"},
                   "y": {"table": "a", "filter": {"geo": "Y"}, "time": "2020", "fmt": "m"},
                   "s": {"op": "share", "a": "y", "b": "z"}}),
            None,
            "s: share divides by",
        );
        refused(
            json!({"s": {"op": "share", "a": "q", "b": "q"}}),
            None,
            "q: no such fact is declared",
        );
        refused(
            json!({"s": {"op": "plus", "a": "s", "b": "s"}}),
            None,
            "depends on itself",
        );
        refused(
            json!({"v": {"table": "a", "time": "1999", "fmt": "m"}}),
            None,
            "v: value has no row at 1999",
        );
        refused(
            json!({"v": {"table": "a", "time": "2020", "fmt": "m", "not_eu": "geo"}}),
            None,
            "v: needs the member list",
        );
        refused(
            json!({"c": {"op": "count", "a": {"table": "a"}, "b": {"table": "a"}, "time": "2020", "above": 0.5}}),
            None,
            "c: needs the member list",
        );
        refused(
            json!({"v": {"table": "a", "filter": {"sex": "T"}, "time": "2020", "fmt": "m"}}),
            None,
            "has no sex",
        );
        refused(
            json!({"v": {"op": "median", "table": "a", "fmt": "m"}}),
            None,
            "median is not an op",
        );
        let f = compute(
            &spec(
                json!({"v": {"table": "a", "time": "2020", "fmt": "bcm"}}),
                None,
            ),
            &rows,
        )
        .unwrap();
        assert!(text(&f[0], &json!({}), false)
            .unwrap_err()
            .contains("bcm is not in the spec"));
        let nan = [row("a", "X", "2020", f64::NAN)];
        assert!(compute(
            &spec(
                json!({"v": {"table": "a", "time": "2020", "fmt": "m"}}),
                None
            ),
            &nan
        )
        .unwrap_err()
        .contains("holds no number"));
    }

    #[test]
    fn count_and_rest_read_the_member_list() {
        let rows = [
            row("ru", "AA", "2020", 6.0),
            row("ru", "BB", "2020", 1.0),
            row("all", "AA", "2020", 10.0),
            row("all", "BB", "2020", 10.0),
            row("all", "ZZ", "2020", 10.0),
        ];
        let f = compute(
            &spec(
                json!({"c": {"op": "count", "a": {"table": "ru"}, "b": {"table": "all"}, "time": "2020", "above": 0.5}}),
                Some(&["BB", "AA"]),
            ),
            &rows,
        )
        .unwrap();
        assert_eq!((f[0].v, f[0].who.clone()), (1.0, vec!["AA".to_string()]));
        // under a line: no b, each member's own value of a under `below`; a member with no row of a fails, never skipped
        let under = |q: Value| compute(&spec(json!({"c": q}), Some(&["BB", "AA"])), &rows);
        let fu = under(json!({"op": "count", "a": {"table": "ru"}, "time": "2020", "below": 5.0}))
            .unwrap();
        assert_eq!((fu[0].v, fu[0].who.clone()), (1.0, vec!["BB".to_string()]));
        let eu = compute(
            &spec(
                json!({"c": {"op": "count", "a": {"table": "ru"}, "time": "2020", "below": 5.0}}),
                Some(&["BB", "AA", "CC"]),
            ),
            &rows,
        )
        .unwrap_err();
        assert!(
            eu.contains("c: count has no row of a at 2020 for CC"),
            "{eu}"
        );
        assert!(under(json!({"op": "count", "a": {"table": "ru"}, "b": {"table": "all"}, "time": "2020", "below": 5.0}))
            .unwrap_err()
            .contains("count has no number as above"));
        // drop BB's row of b: the count fails and names BB, it does not come out 1 of 1
        let e = compute(
            &spec(
                json!({"c": {"op": "count", "a": {"table": "ru"}, "b": {"table": "all"}, "time": "2020", "above": 0.5}}),
                Some(&["BB", "AA"]),
            ),
            &[rows[0].clone(), rows[1].clone(), rows[2].clone(), rows[4].clone()],
        )
        .unwrap_err();
        assert!(e.contains("c: count has no row of b at 2020 for BB"), "{e}");
        let counted = spec(
            json!({"c": {"op": "count", "a": {"table": "ru"}, "b": {"table": "all"}, "time": "2020", "above": 0.5}}),
            Some(&["BB", "AA"]),
        );
        assert_eq!(
            recheck(
                &BTreeMap::new(),
                &counted,
                &[rows[0].clone(), rows[2].clone(), rows[4].clone()],
                &f
            ),
            ["cannot recompute c: count has no row of b at 2020 for BB"]
        );
        let by = |p: &str, v: f64| Row {
            src: format!("series:imp/{p}:2024:v"),
            table: "imp".into(),
            dims: [("partner".to_string(), p.to_string())].into(),
            time: "2024".into(),
            value: v,
        };
        let rows = [
            by("TOTAL", 100.0),
            by("AA", 50.0),
            by("NO", 40.0),
            by("US", 30.0),
            by("QA", 30.0),
            by("XX", 0.0),
        ];
        let f = compute(
            &spec(
                json!({"r": {"op": "rest", "table": "imp", "by": "partner", "not_eu": true, "time": "2024", "skip": 1, "fmt": "m"}}),
                Some(&["AA"]),
            ),
            &rows,
        )
        .unwrap();
        assert_eq!((f[0].v, f[0].n), (60.0, Some(2)));
        assert_eq!(
            f[0].reads,
            [
                "series:imp/US:2024:v",
                "series:imp/QA:2024:v",
                "series:imp/XX:2024:v"
            ]
        );
    }

    #[test]
    fn numbers_round_as_python_formats_them() {
        for (x, dec, sep, want) in [
            (0.5, 0, false, "0"),
            (1.5, 0, false, "2"),
            (2.5, 0, false, "2"),
            (0.125, 2, false, "0.12"),
            (0.375, 2, false, "0.38"),
            (2.675, 2, false, "2.67"),
            (-0.4, 0, false, "0"),
            (-0.04, 1, false, "0.0"),
            (-0.05, 1, false, "-0.1"),
            (999.5, 0, true, "1,000"),
            (1234567.891, 0, true, "1,234,568"),
            (-1234.5, 1, true, "-1,234.5"),
            (12.0, 0, true, "12"),
        ] {
            assert_eq!(fixed(x, dec, sep), want, "{x} at {dec}");
        }
    }

    #[test]
    fn periods_are_named_in_chinese() {
        assert_eq!(tlabel("2022-S1").unwrap(), "2022 年上半年");
        assert_eq!(tlabel("2022-S2").unwrap(), "2022 年下半年");
        assert_eq!(tlabel("2022-03").unwrap(), "2022 年 3 月");
        assert_eq!(tlabel("2022").unwrap(), "2022 年");
        assert!(tlabel("2022-S3").is_err());
        assert!(tlabel("2022-Q1").is_err());
    }

    #[test]
    fn ticks_step_in_the_printed_unit() {
        let f = Fact {
            key: "top".into(),
            op: "value".into(),
            v: 347_812.0,
            t: None,
            n: None,
            who: vec![],
            fmt: "m".into(),
            reads: vec!["x".into()],
            exact: None,
        };
        let fmts = json!({"m": {"scale": 0.01, "dec": 0, "suffix": " 亿"}});
        let t = ticks(&f, &fmts).unwrap();
        let texts: Vec<&str> = t.iter().map(|n| n.text.as_str()).collect();
        assert_eq!(texts, ["1,000", "2,000", "3,000", "4,000"]);
        assert_eq!(t[1].src, "fact:top.tick2");
        assert!((t[1].value - 200_000.0).abs() < 1e-6);
        assert!(ticks(
            &Fact {
                v: 0.0,
                ..f.clone()
            },
            &fmts
        )
        .is_err());
        assert!(ticks(
            &Fact {
                fmt: "pct".into(),
                ..f.clone()
            },
            &fmts
        )
        .is_err());
        // a whole-number format never gets a half step: every tick's text reads back as its value
        let whole = json!({"m": {"scale": 1, "dec": 0}});
        for v in [1.6, 2.0, 3.0, 7.5, 19.0] {
            let t = ticks(&Fact { v, ..f.clone() }, &whole).unwrap();
            assert!(
                t.iter().all(|n| n.text.parse::<f64>().unwrap() == n.value),
                "{v}: {t:?}"
            );
        }
        let two: Vec<String> = ticks(
            &Fact {
                v: 2.0,
                ..f.clone()
            },
            &whole,
        )
        .unwrap()
        .into_iter()
        .map(|n| n.text)
        .collect();
        assert_eq!(two, ["1", "2"]);
        // at least three steps up to the top and the first at or past it, eight at most: a top of 9,500 once got the one tick 5,000
        let texts = |v: f64| -> Vec<String> {
            ticks(&Fact { v, ..f.clone() }, &whole)
                .unwrap()
                .into_iter()
                .map(|n| n.text)
                .collect()
        };
        assert_eq!(
            texts(9_500.0),
            ["2,000", "4,000", "6,000", "8,000", "10,000"]
        );
        assert_eq!(texts(3.0), ["1", "2", "3"]);
        for v in [3.0, 4.9, 7.4, 9.9, 15.0, 29.9, 99.0, 9_500.0, 123_456.0] {
            let n = texts(v).len();
            assert!((3..=8).contains(&n), "{v}: {n} ticks");
        }
        let tenth = json!({"m": {"scale": 1, "dec": 1}});
        let t = ticks(
            &Fact {
                v: 0.3,
                ..f.clone()
            },
            &tenth,
        )
        .unwrap();
        assert_eq!(
            t.iter().map(|n| n.text.as_str()).collect::<Vec<_>>(),
            ["0.1", "0.2", "0.3"]
        );
        // the places a tick prints are its step's, not the format's: a format of one place steps by 20 or 5 with none, by
        // 0.5 with one (every tick of the axis at one width), and by its own last place at that place
        let one = json!({"m": {"scale": 1, "dec": 1}});
        let at = |v: f64, fmts: &Value| -> Vec<String> {
            ticks(&Fact { v, ..f.clone() }, fmts)
                .unwrap()
                .into_iter()
                .map(|n| n.text)
                .collect()
        };
        assert_eq!(at(65.8, &one), ["20", "40", "60", "80"]);
        assert_eq!(at(27.2, &one), ["5", "10", "15", "20", "25", "30"]);
        assert_eq!(at(2.6, &one), ["0.5", "1.0", "1.5", "2.0", "2.5", "3.0"]);
        assert_eq!(at(0.3, &one), ["0.1", "0.2", "0.3"]);
        assert_eq!(
            at(347_812.0, &one),
            ["100,000", "200,000", "300,000", "400,000"]
        );
        // a scale moves the step into the printed unit: 0.658 as 65.8 at one place
        assert_eq!(
            at(0.658, &json!({"m": {"scale": 100, "dec": 1}})),
            ["20", "40", "60", "80"]
        );
        // two places: a step of 0.05 prints two, of 0.2 one, of 1 none
        let two_places = json!({"m": {"scale": 1, "dec": 2}});
        assert_eq!(at(0.16, &two_places), ["0.05", "0.10", "0.15", "0.20"]);
        assert_eq!(at(0.9, &two_places), ["0.2", "0.4", "0.6", "0.8", "1.0"]);
        assert_eq!(at(4.0, &two_places), ["1", "2", "3", "4"]);
        // the axis covers its fact (12-05 tick scan: 8 of 11 value axes ended under their data): the last tick is the first
        // step at or past it, and a fact on a step ends there. sm2's line (264.6M to 285.7M in millions, steps of 50) reaches
        // 300, not 250; a pair whose larger bar is just above a round tick (25.3, steps of 5) reaches 30, one at 25.0 ends at 25
        let millions = json!({"m": {"scale": 1e-6, "dec": 1}});
        let sm2 = at(285.7e6, &millions);
        assert_eq!(sm2, ["50", "100", "150", "200", "250", "300"]);
        assert!(
            ticks(
                &Fact {
                    v: 285.7e6,
                    ..f.clone()
                },
                &millions
            )
            .unwrap()
            .last()
            .unwrap()
            .value
                >= 285.7e6
        );
        assert_eq!(at(25.3, &one).last().map(String::as_str), Some("30"));
        assert_eq!(at(25.0, &one).last().map(String::as_str), Some("25"));
        for v in [3.0, 9.9, 29.1, 120.9, 312_500.0, 9_200.0] {
            let t = ticks(&Fact { v, ..f.clone() }, &whole).unwrap();
            assert!(
                t.last().unwrap().value >= v * (1.0 - 1e-9) || v < 1.0,
                "{v}: {t:?}"
            );
        }
        // a fact below 0 (a series' lowest that falls under 0): the same steps below 0, ascending, the first at or past it
        let low = ticks(
            &Fact {
                v: -37.5,
                ..f.clone()
            },
            &whole,
        )
        .unwrap();
        assert_eq!(
            low.iter().map(|n| n.text.as_str()).collect::<Vec<_>>(),
            ["-40", "-30", "-20", "-10"]
        );
        assert_eq!(low[0].src, "fact:top.tick1");
        assert!(low[0].value <= -37.5 && low.windows(2).all(|w| w[0].value < w[1].value));
        assert_eq!(
            at(-2.6, &one),
            ["-3.0", "-2.5", "-2.0", "-1.5", "-1.0", "-0.5"]
        );
        // the recheck reads the same ticks: a tick at the format's places is refused
        assert!(ticks(&Fact { v: 0.4, ..f }, &whole).is_err());
        assert!(reads_back("1,000", 1000.0) && reads_back("0.3", 0.1 + 0.2));
        assert!(!reads_back("2", 1.5) && !reads_back("0", 0.5) && !reads_back("x", 1.0));
    }

    #[test]
    fn member_names_come_from_name_rows_only() {
        let f = Fact {
            key: "dep".into(),
            op: "count".into(),
            v: 2.0,
            t: None,
            n: None,
            who: vec!["AT".into(), "HU".into()],
            fmt: "n".into(),
            reads: vec![],
            exact: None,
        };
        let label = |src: &str, text: &str| Label {
            src: src.into(),
            text: text.into(),
        };
        let names: BTreeMap<String, Label> =
            [("AT".to_string(), label("name:zh:iso2:AT", "奥地利"))].into();
        let e = who(&f, &names).unwrap_err();
        assert_eq!(e, "dep: HU has no name row");
        let mut names = names;
        names.insert("HU".into(), label("places.json:HU", "匈牙利"));
        assert!(who(&f, &names)
            .unwrap_err()
            .contains("not read from a name row"));
        names.insert("HU".into(), label("name:zh:iso2:HU", "匈牙利"));
        assert_eq!(who(&f, &names).unwrap().len(), 2);
    }

    /// A leaf that writes the words gets bare numbers only: a share without "%", a period as its year and month (or half),
    /// st1 11-23: a value read at one year has the year of the rows it reads as its .t.y entry (a series row, a target row
    /// of the legal-targets registry); a value over rows of two years, a row it names that is not there, or a half-year
    /// period's own years elsewhere give none.
    #[test]
    fn a_value_read_at_a_year_has_that_year_as_an_entry() {
        let row = |src: &str, time: &str| Row {
            src: src.into(),
            table: "t".into(),
            dims: BTreeMap::new(),
            time: time.into(),
            value: 1.0,
        };
        let rows = [
            row("series:t/EU:2024:OBS_VALUE", "2024"),
            row("target:eu-2030", "2030"),
            row("series:t/DE:2023:OBS_VALUE", "2023"),
        ];
        let value = |reads: &[&str]| Fact {
            key: "now".into(),
            op: "value".into(),
            v: 1.0,
            t: None,
            n: None,
            who: Vec::new(),
            fmt: "pc".into(),
            reads: reads.iter().map(|r| r.to_string()).collect(),
            exact: None,
        };
        assert_eq!(
            value_year(&value(&["series:t/EU:2024:OBS_VALUE"]), &rows).as_deref(),
            Some("2024")
        );
        assert_eq!(
            value_year(&value(&["target:eu-2030"]), &rows).as_deref(),
            Some("2030")
        );
        assert_eq!(
            value_year(
                &value(&["series:t/EU:2024:OBS_VALUE", "series:t/DE:2023:OBS_VALUE"]),
                &rows
            ),
            None
        );
        assert_eq!(
            value_year(&value(&["series:t/FR:2024:OBS_VALUE"]), &rows),
            None
        );
        assert_eq!(
            value_year(
                &Fact {
                    op: "minus".into(),
                    ..value(&["series:t/EU:2024:OBS_VALUE"])
                },
                &rows
            ),
            None
        );
    }

    /// each rechecked from the rows; a part the period lacks is no entry.
    #[test]
    fn bare_shares_and_period_parts_are_entries_rechecked_from_the_rows() {
        let (spec, rows, _) = fixture(GAS);
        let facts = compute(&spec, &rows).unwrap();
        let mut ledger: BTreeMap<String, String> = BTreeMap::new();
        let (mut pct, mut months) = (0, 0);
        for f in &facts {
            let bare = num(f, &spec.fmts, Part::Bare).unwrap();
            assert!(
                bare.text
                    .bytes()
                    .all(|b| b.is_ascii_digit() || b".,-".contains(&b)),
                "{}",
                bare.text
            );
            pct += usize::from(f.fmt == "pct");
            ledger.insert(bare.src, bare.text);
            let Some(t) = f.t.as_deref() else { continue };
            let y = num(f, &spec.fmts, Part::Year).unwrap();
            assert_eq!(
                (y.src.clone(), y.text.clone()),
                (format!("fact:{}.t.y", f.key), t[..4].to_string())
            );
            ledger.insert(y.src, y.text);
            for part in [Part::Month, Part::Half] {
                if let Ok(n) = num(f, &spec.fmts, part) {
                    months += 1;
                    ledger.insert(n.src, n.text);
                }
            }
        }
        assert!(
            pct > 0 && months > 0,
            "the gas fixture has shares {pct} and month periods {months}"
        );
        assert_eq!(recheck(&ledger, &spec, &rows, &facts), Vec::<String>::new());
        let (k, _) = ledger.iter().find(|(s, _)| s.ends_with(".t.m")).unwrap();
        let mut wrong = ledger.clone();
        wrong.insert(k.clone(), "13".into());
        assert_eq!(recheck(&wrong, &spec, &rows, &facts).len(), 1);
        let year_only = Fact {
            t: Some("2024".into()),
            ..facts[0].clone()
        };
        assert!(
            num(&year_only, &spec.fmts, Part::Month).is_err()
                && num(&year_only, &spec.fmts, Part::Half).is_err()
        );
        let half = Fact {
            t: Some("2022-S2".into()),
            ..facts[0].clone()
        };
        assert_eq!(num(&half, &spec.fmts, Part::Half).unwrap().text, "下");
        assert!(num(&half, &spec.fmts, Part::Month).is_err());
    }

    #[test]
    fn recheck_recomputes_every_fact_entry_from_the_rows() {
        let (spec, rows, _) = fixture(GAS);
        let facts = compute(&spec, &rows).unwrap();
        let mut ledger: BTreeMap<String, String> = BTreeMap::new();
        for f in &facts {
            let n = num(f, &spec.fmts, Part::Text).unwrap();
            ledger.insert(n.src, n.text);
            if f.t.is_some() {
                let n = num(f, &spec.fmts, Part::Period).unwrap();
                ledger.insert(n.src, n.text);
            }
        }
        ledger.insert("series:x:y:z".into(), "12".into());
        assert_eq!(recheck(&ledger, &spec, &rows, &facts), Vec::<String>::new());

        // an axis's ticks are rechecked too: a tick printed otherwise than the rows give is caught
        let axis = facts.iter().find(|f| ticks(f, &spec.fmts).is_ok()).unwrap();
        let mut ticked = ledger.clone();
        for n in ticks(axis, &spec.fmts).unwrap() {
            ticked.insert(n.src, n.text);
        }
        assert_eq!(recheck(&ticked, &spec, &rows, &facts), Vec::<String>::new());
        ticked.insert(format!("fact:{}.tick1", axis.key), "0".into());
        assert_eq!(recheck(&ticked, &spec, &rows, &facts).len(), 1);
        // the axis's 0 (tick0) is rechecked like its other ticks: "0" passes, any other text is refused
        ticked.remove(&format!("fact:{}.tick1", axis.key));
        for n in ticks(axis, &spec.fmts).unwrap() {
            ticked.insert(n.src, n.text);
        }
        let zero = tick0(axis, &spec.fmts).unwrap().unwrap();
        assert_eq!(
            (zero.src.as_str(), zero.text.as_str()),
            (format!("fact:{}.tick0", axis.key).as_str(), "0")
        );
        ticked.insert(zero.src.clone(), "0".into());
        assert_eq!(recheck(&ticked, &spec, &rows, &facts), Vec::<String>::new());
        for bad in ["0.0", "1", "-0"] {
            ticked.insert(zero.src.clone(), bad.into());
            assert_eq!(recheck(&ticked, &spec, &rows, &facts).len(), 1, "{bad}");
        }
        ticked.insert(zero.src.clone(), "0".into());
        // an axis below 0 has no tick0: one in the ledger is refused
        let below = Fact {
            v: -axis.v,
            ..axis.clone()
        };
        assert_eq!(tick0(&below, &spec.fmts), Ok(None));

        let k = facts[0].key.clone();
        let mut bent = ledger.clone();
        bent.insert(format!("fact:{k}"), "9,999 亿立方米".into());
        let off = recheck(&bent, &spec, &rows, &facts);
        assert_eq!(off.len(), 1, "{off:?}");
        assert!(
            off[0].starts_with(&format!("fact:{k} prints \"9,999 亿立方米\"")),
            "{off:?}"
        );

        let mut extra = ledger.clone();
        extra.insert("fact:made_up".into(), "42%".into());
        assert_eq!(
            recheck(&extra, &spec, &rows, &facts),
            ["fact:made_up: no declared fact gives it"]
        );

        let mut told = facts.clone();
        told[0].reads.pop();
        assert_eq!(recheck(&ledger, &spec, &rows, &told).len(), 1);
        told = facts.clone();
        told[0].v += 1.0;
        assert_eq!(recheck(&ledger, &spec, &rows, &told).len(), 1);

        // a row changed after the page was built: the entries that read it no longer agree
        let mut moved = rows.clone();
        let read = facts[0].reads[0].clone();
        moved.iter_mut().find(|r| r.src == read).unwrap().value += 1e6;
        assert!(!recheck(&ledger, &spec, &moved, &facts).is_empty());
    }

    /// The line recheck gives a fact recorded otherwise than compute gives it (recheck's recorded loop: `Some(f) if *f == r`
    /// fails, so `Some(_)` pushes this line; Fact's eq compares op, v, t, n, who, fmt and reads). The values it is held
    /// against come from compute's arms: share and minus (`a / b`, `a - b`), n, position and value, each over select's
    /// code-list filter (a list of codes keeps a row whose code is in it).
    fn recorded_otherwise(key: &str) -> String {
        format!("{key}: recorded as computed otherwise than from the rows")
    }

    /// The line recheck gives a `fact:` entry printed otherwise than num gives it (recheck's fact-entry loop: `Ok(n) if
    /// n.text == *printed` fails, so `Ok(n)` pushes this line).
    fn printed_otherwise(src: &str, printed: &str, want: &str) -> String {
        format!("{src} prints {printed:?}, the rows give {want:?}")
    }

    fn slot(facts: &[Fact], key: &str) -> usize {
        facts.iter().position(|f| f.key == key).unwrap()
    }

    /// 12-04: a small page whose facts read a code-list subset (SE, BE, DE) of one table of five places at 2025 (and BE at
    /// 2024): `sub` the subset's total (a value over the list of codes), `de` and `be` one place each, `sh` de over sub (a
    /// share), `gap` de less be (a minus), `pos` BE's place in the subset (a position) and `cnt` the places of the subset (an
    /// n). Its ledger holds each fact's text and bare number as num prints them; the recheck tests below bend it.
    fn subset_page() -> (Spec, Vec<Row>, Vec<Fact>, BTreeMap<String, String>) {
        let row = |geo: &str, time: &str, v: f64| Row {
            src: format!("series:t/A.{geo}:{time}:OBS_VALUE"),
            table: "t".into(),
            dims: BTreeMap::from([
                ("geo".to_string(), geo.to_string()),
                ("freq".to_string(), "A".to_string()),
            ]),
            time: time.into(),
            value: v,
        };
        let rows = vec![
            row("SE", "2025", 65.4),
            row("BE", "2025", 14.9),
            row("DE", "2025", 16.0),
            row("FI", "2025", 20.0),
            row("PL", "2025", 30.0),
            row("BE", "2024", 12.0),
        ];
        let list = json!({"geo": ["SE", "BE", "DE"]});
        let facts = vec![
            (
                "sub".to_string(),
                json!({"op": "value", "table": "t", "filter": list, "time": "2025", "fmt": "x"}),
            ),
            (
                "de".to_string(),
                json!({"op": "value", "table": "t", "filter": {"geo": "DE"}, "time": "2025", "fmt": "x"}),
            ),
            (
                "be".to_string(),
                json!({"op": "value", "table": "t", "filter": {"geo": "BE"}, "time": "2025", "fmt": "x"}),
            ),
            (
                "sh".to_string(),
                json!({"op": "share", "a": "de", "b": "sub"}),
            ),
            (
                "gap".to_string(),
                json!({"op": "minus", "a": "de", "b": "be", "fmt": "x"}),
            ),
            (
                "pos".to_string(),
                json!({"op": "position", "table": "t", "filter": list, "by": "geo", "code": "BE", "time": "2025", "fmt": "n"}),
            ),
            (
                "cnt".to_string(),
                json!({"op": "n", "table": "t", "filter": list, "by": "geo", "time": "2025", "fmt": "n"}),
            ),
        ];
        let spec = Spec {
            facts,
            fmts: json!({}),
            members: None,
            asked_places: None,
            basis: None,
        };
        let computed = compute(&spec, &rows).unwrap();
        let mut ledger = BTreeMap::new();
        for f in &computed {
            for part in [Part::Text, Part::Bare] {
                let n = num(f, &spec.fmts, part).unwrap();
                ledger.insert(n.src, n.text);
            }
        }
        (spec, rows, computed, ledger)
    }

    /// The fact `key` of `spec` computed with its query's code-list filter left out: the same op over the whole table.
    fn unfiltered(spec: &Spec, rows: &[Row], key: &str) -> Fact {
        let mut s = spec.clone();
        for (k, q) in s.facts.iter_mut() {
            if k.as_str() == key {
                q.as_object_mut().unwrap().remove("filter");
            }
        }
        compute(&s, rows)
            .unwrap()
            .into_iter()
            .find(|f| f.key == key)
            .unwrap()
    }

    /// A share (de over sub, 16 of 96.3) recorded or printed otherwise than the rows give is refused: recorded at another
    /// value, or as the inverse ratio with its operands swapped (Fact's eq on v and reads, recheck's recorded loop), and its
    /// text or bare number printed otherwise (recheck's fact-entry loop, `num` Part::Text and Part::Bare).
    #[test]
    fn recheck_refuses_a_share_that_does_not_recompute() {
        let (spec, rows, facts, ledger) = subset_page();
        let i = slot(&facts, "sh");
        assert_eq!(facts[i].reads, ["fact:de", "fact:sub"]);
        assert_eq!(
            (ledger["fact:sh"].as_str(), ledger["fact:sh.n"].as_str()),
            ("17%", "17")
        );
        // positive control: the share as compute gives it, recorded and printed, passes
        assert_eq!(recheck(&ledger, &spec, &rows, &facts), Vec::<String>::new());

        let mut told = facts.clone();
        told[i].v = 0.5;
        assert_eq!(
            recheck(&ledger, &spec, &rows, &told),
            [recorded_otherwise("sh")]
        );
        let mut told = facts.clone();
        told[i].v = 1.0 / facts[i].v;
        told[i].reads.reverse();
        assert_eq!(
            recheck(&ledger, &spec, &rows, &told),
            [recorded_otherwise("sh")]
        );

        for (src, wrong) in [("fact:sh", "16%"), ("fact:sh.n", "16")] {
            let mut bent = ledger.clone();
            bent.insert(src.to_string(), wrong.to_string());
            assert_eq!(
                recheck(&bent, &spec, &rows, &facts),
                [printed_otherwise(src, wrong, &ledger[src])]
            );
        }
    }

    /// A minus (de less be, 16 less 14.9) recorded or printed otherwise is refused: recorded off by a tenth, or the wrong way
    /// round (be less de, its reads swapped), and printed as that wrong-way difference or off by a tenth.
    #[test]
    fn recheck_refuses_a_minus_that_does_not_recompute() {
        let (spec, rows, facts, ledger) = subset_page();
        let i = slot(&facts, "gap");
        assert_eq!(facts[i].reads, ["fact:de", "fact:be"]);
        assert_eq!(
            (ledger["fact:gap"].as_str(), ledger["fact:gap.n"].as_str()),
            ("1.1", "1.1")
        );
        assert_eq!(recheck(&ledger, &spec, &rows, &facts), Vec::<String>::new());

        let mut told = facts.clone();
        told[i].v += 0.1;
        assert_eq!(
            recheck(&ledger, &spec, &rows, &told),
            [recorded_otherwise("gap")]
        );
        let mut told = facts.clone();
        told[i].v = -facts[i].v;
        told[i].reads.reverse();
        assert_eq!(
            recheck(&ledger, &spec, &rows, &told),
            [recorded_otherwise("gap")]
        );

        for (src, wrong) in [("fact:gap", "-1.1"), ("fact:gap.n", "1.2")] {
            let mut bent = ledger.clone();
            bent.insert(src.to_string(), wrong.to_string());
            assert_eq!(
                recheck(&bent, &spec, &rows, &facts),
                [printed_otherwise(src, wrong, &ledger[src])]
            );
        }
    }

    /// BE's position in the subset SE, BE, DE is 3 of 3 (compute's position arm over select's code-list filter); over the
    /// whole table it would be 5 of 5. That whole-table place recorded (v, n, reads), only its n, or a row outside the list
    /// among its reads, is refused; so is it printed as text or bare number. A row outside the list moving leaves the place
    /// standing (select keeps only the listed codes); a row in the list moving refuses the place recorded and printed.
    #[test]
    fn recheck_refuses_a_position_in_a_code_list_subset_that_does_not_recompute() {
        let (spec, rows, facts, ledger) = subset_page();
        let i = slot(&facts, "pos");
        assert_eq!(
            (facts[i].v, facts[i].n, facts[i].reads.len()),
            (3.0, Some(3), 3)
        );
        assert_eq!(recheck(&ledger, &spec, &rows, &facts), Vec::<String>::new());
        let whole = unfiltered(&spec, &rows, "pos");
        assert_eq!((whole.v, whole.n, whole.reads.len()), (5.0, Some(5), 5));

        let mut told = facts.clone();
        told[i] = whole.clone();
        assert_eq!(
            recheck(&ledger, &spec, &rows, &told),
            [recorded_otherwise("pos")]
        );
        let mut told = facts.clone();
        told[i].n = Some(5);
        assert_eq!(
            recheck(&ledger, &spec, &rows, &told),
            [recorded_otherwise("pos")]
        );
        let mut told = facts.clone();
        told[i].reads.push("series:t/A.FI:2025:OBS_VALUE".into());
        assert_eq!(
            recheck(&ledger, &spec, &rows, &told),
            [recorded_otherwise("pos")]
        );

        let wrong = num(&whole, &spec.fmts, Part::Text).unwrap().text;
        assert_eq!(wrong, "5");
        for src in ["fact:pos", "fact:pos.n"] {
            let mut bent = ledger.clone();
            bent.insert(src.to_string(), wrong.clone());
            assert_eq!(
                recheck(&bent, &spec, &rows, &facts),
                [printed_otherwise(src, &wrong, "3")]
            );
        }

        let moved = |src: &str, v: f64| {
            let mut m = rows.clone();
            m.iter_mut().find(|r| r.src == src).unwrap().value = v;
            m
        };
        assert_eq!(
            recheck(
                &ledger,
                &spec,
                &moved("series:t/A.FI:2025:OBS_VALUE", 100.0),
                &facts
            ),
            Vec::<String>::new()
        );
        let off = recheck(
            &ledger,
            &spec,
            &moved("series:t/A.BE:2025:OBS_VALUE", 70.0),
            &facts,
        );
        assert!(off.contains(&recorded_otherwise("pos")), "{off:?}");
        assert!(
            off.contains(&printed_otherwise("fact:pos", "3", "1")),
            "{off:?}"
        );
    }

    /// The subset SE, BE, DE holds 3 places at 2025 (compute's n arm over select's code-list filter); the whole table 5.
    /// That whole-table count recorded (v, n, reads), or only its v, is refused, and so is it printed. A row of a code outside
    /// the list leaves the count standing; another row of a listed code leaves the printed count (a code counts once) but
    /// refuses the recorded one, whose reads lack the row.
    #[test]
    fn recheck_refuses_an_n_of_a_code_list_subset_that_does_not_recompute() {
        let (spec, rows, facts, ledger) = subset_page();
        let i = slot(&facts, "cnt");
        assert_eq!(
            (facts[i].v, facts[i].n, facts[i].reads.len()),
            (3.0, Some(3), 3)
        );
        assert_eq!(recheck(&ledger, &spec, &rows, &facts), Vec::<String>::new());
        let whole = unfiltered(&spec, &rows, "cnt");
        assert_eq!((whole.v, whole.n, whole.reads.len()), (5.0, Some(5), 5));

        let mut told = facts.clone();
        told[i] = whole.clone();
        assert_eq!(
            recheck(&ledger, &spec, &rows, &told),
            [recorded_otherwise("cnt")]
        );
        let mut told = facts.clone();
        told[i].v = 5.0;
        assert_eq!(
            recheck(&ledger, &spec, &rows, &told),
            [recorded_otherwise("cnt")]
        );

        let wrong = num(&whole, &spec.fmts, Part::Text).unwrap().text;
        assert_eq!(wrong, "5");
        for src in ["fact:cnt", "fact:cnt.n"] {
            let mut bent = ledger.clone();
            bent.insert(src.to_string(), wrong.clone());
            assert_eq!(
                recheck(&bent, &spec, &rows, &facts),
                [printed_otherwise(src, &wrong, "3")]
            );
        }

        let mut more = rows.clone();
        more.push(Row {
            src: "series:t/A.IT:2025:OBS_VALUE".into(),
            dims: BTreeMap::from([
                ("geo".to_string(), "IT".to_string()),
                ("freq".to_string(), "A".to_string()),
            ]),
            ..rows[0].clone()
        });
        assert_eq!(recheck(&ledger, &spec, &more, &facts), Vec::<String>::new());
        let mut more = rows.clone();
        more.push(Row {
            src: "series:t/A.SE:2025:OBS_VALUE#2".into(),
            ..rows[0].clone()
        });
        let off = recheck(&ledger, &spec, &more, &facts);
        assert!(off.contains(&recorded_otherwise("cnt")), "{off:?}");
        assert!(!off.iter().any(|l| l.starts_with("fact:cnt")), "{off:?}");
    }

    /// The subset's total (a value over the codes SE, BE, DE: 96.3) is refused recorded or printed as the whole table's
    /// (146.3), or recorded with a listed row left out of its reads. A row outside the list moving leaves it standing; a
    /// listed row moving refuses it recorded and printed.
    #[test]
    fn recheck_refuses_a_subset_total_that_does_not_recompute() {
        let (spec, rows, facts, ledger) = subset_page();
        let i = slot(&facts, "sub");
        assert_eq!(facts[i].reads.len(), 3);
        assert_eq!(ledger["fact:sub"], "96.3");
        assert_eq!(recheck(&ledger, &spec, &rows, &facts), Vec::<String>::new());
        let whole = unfiltered(&spec, &rows, "sub");
        assert_eq!(whole.reads.len(), 5);

        let mut told = facts.clone();
        told[i] = whole.clone();
        assert_eq!(
            recheck(&ledger, &spec, &rows, &told),
            [recorded_otherwise("sub")]
        );
        let mut told = facts.clone();
        told[i].reads.pop();
        assert_eq!(
            recheck(&ledger, &spec, &rows, &told),
            [recorded_otherwise("sub")]
        );

        let wrong = num(&whole, &spec.fmts, Part::Text).unwrap().text;
        assert_eq!(wrong, "146.3");
        for src in ["fact:sub", "fact:sub.n"] {
            let mut bent = ledger.clone();
            bent.insert(src.to_string(), wrong.clone());
            assert_eq!(
                recheck(&bent, &spec, &rows, &facts),
                [printed_otherwise(src, &wrong, "96.3")]
            );
        }

        let moved = |src: &str, v: f64| {
            let mut m = rows.clone();
            m.iter_mut().find(|r| r.src == src).unwrap().value = v;
            m
        };
        assert_eq!(
            recheck(
                &ledger,
                &spec,
                &moved("series:t/A.PL:2025:OBS_VALUE", 31.0),
                &facts
            ),
            Vec::<String>::new()
        );
        let off = recheck(
            &ledger,
            &spec,
            &moved("series:t/A.DE:2025:OBS_VALUE", 17.0),
            &facts,
        );
        assert!(off.contains(&recorded_otherwise("sub")), "{off:?}");
        assert!(
            off.contains(&printed_otherwise("fact:sub", "96.3", "97.3")),
            "{off:?}"
        );
    }

    /// Each fact's text and bare number, of each kind (share, minus, position, n, the subset total) and of every fact of the
    /// gas ring (11 shares, 4 minus facts among them), printed as another value would print is refused, one line each; and
    /// each fact recorded at another value is refused, one line each.
    #[test]
    fn recheck_refuses_an_altered_fact_text_of_each_kind() {
        let (spec, rows, facts, ledger) = subset_page();
        let (gspec, grows, _) = fixture(GAS);
        let gfacts = compute(&gspec, &grows).unwrap();
        let mut gledger = BTreeMap::new();
        for f in &gfacts {
            let n = num(f, &gspec.fmts, Part::Text).unwrap();
            gledger.insert(n.src, n.text);
        }
        let ops: Vec<&str> = gfacts.iter().map(|f| f.op.as_str()).collect();
        assert!(ops.contains(&"share") && ops.contains(&"minus"), "{ops:?}");
        let kinds: Vec<&str> = facts.iter().map(|f| f.op.as_str()).collect();
        assert_eq!(
            kinds,
            ["value", "value", "value", "share", "minus", "position", "n"]
        );
        for (spec, rows, facts, ledger, parts) in [
            (&spec, &rows, &facts, &ledger, &[Part::Text, Part::Bare][..]),
            (&gspec, &grows, &gfacts, &gledger, &[Part::Text][..]),
        ] {
            assert_eq!(recheck(ledger, spec, rows, facts), Vec::<String>::new());
            for (i, f) in facts.iter().enumerate() {
                let other = Fact {
                    v: f.v * 3.0 + 7.0,
                    exact: None,
                    ..f.clone()
                };
                for part in parts {
                    let right = num(f, &spec.fmts, *part).unwrap();
                    let wrong = num(&other, &spec.fmts, *part).unwrap().text;
                    assert_ne!(wrong, right.text, "{}", right.src);
                    let mut bent = ledger.clone();
                    bent.insert(right.src.clone(), wrong.clone());
                    assert_eq!(
                        recheck(&bent, spec, rows, facts),
                        [printed_otherwise(&right.src, &wrong, &right.text)]
                    );
                }
                let mut told = facts.clone();
                told[i].v = other.v;
                assert_eq!(
                    recheck(ledger, spec, rows, &told),
                    [recorded_otherwise(&f.key)]
                );
            }
        }
    }

    fn cell(src: &str, table: &str, dims: &[(&str, &str)], time: &str, value: f64) -> Row {
        Row {
            src: src.into(),
            table: table.into(),
            dims: dims
                .iter()
                .map(|(k, v)| (k.to_string(), v.to_string()))
                .collect(),
            time: time.into(),
            value,
        }
    }

    fn partners() -> Vec<Row> {
        let r = |p: &str, s: &str, t: &str, v: f64| {
            cell(
                &format!("series:imp/{p}.{s}:{t}:OBS_VALUE"),
                "imp",
                &[("partner", p), ("siec", s)],
                t,
                v,
            )
        };
        vec![
            r("NO", "a", "2024", 900.0),
            r("RU", "a", "2024", 300.0),
            r("NO", "b", "2024", 49.0),
            r("DE", "a", "2024", 70.0),
            r("TOTAL", "a", "2024", 1319.0),
            r("RU", "a", "2021", 1500.0),
            cell(
                "record:events/0",
                "events",
                &[("date", "2022-09-26"), ("label", "x")],
                "",
                f64::NAN,
            ),
        ]
    }

    #[test]
    fn a_minus_family_is_each_code_s_later_value_less_its_earlier_and_reads_both() {
        let rows = partners();
        let q = |t: &str| json!({"each": "partner", "table": "imp", "time": t, "fmt": "m", "filter": {"siec": "a"}});
        let sp = spec(
            json!({"v0": q("2021"), "v1": q("2024"), "ch": {"op": "minus", "each": "partner", "a": "v1", "b": "v0", "fmt": "m"}}),
            None,
        );
        // RU is the one code at both years: 300 - 1500 by hand; the others have no 2021 row, so the family refuses them
        let both = |rows: &[Row]| -> Vec<Row> {
            rows.iter()
                .filter(|r| r.dims.get("partner").is_some_and(|p| p == "RU"))
                .cloned()
                .collect()
        };
        let ru = both(&rows);
        let facts = compute(&sp, &ru).unwrap();
        let ch = facts.iter().find(|f| f.key == "ch.RU").unwrap();
        assert_eq!(
            (ch.op.as_str(), ch.v, ch.fmt.as_str()),
            ("minus", 300.0 - 1500.0, "m")
        );
        assert_eq!(ch.reads, ["fact:v1.RU", "fact:v0.RU"]);
        assert_eq!(text(ch, &sp.fmts, false).unwrap(), "-12 亿");
        let ledger: BTreeMap<String, String> = facts
            .iter()
            .flat_map(|f| {
                [
                    num(f, &sp.fmts, Part::Text).unwrap(),
                    num(f, &sp.fmts, Part::Bare).unwrap(),
                ]
            })
            .map(|n| (n.src, n.text))
            .collect();
        assert_eq!(ledger["fact:ch.RU"], "-12 亿");
        assert_eq!(recheck(&ledger, &sp, &ru, &facts), Vec::<String>::new());
        // a code one end holds and the other not is refused, never left out
        let kept: Vec<Row> = rows
            .iter()
            .filter(|r| r.dims.get("siec").is_some_and(|s| s == "a"))
            .cloned()
            .collect();
        let err = compute(&sp, &kept).unwrap_err();
        assert!(err.contains("ch: v1 has NO, v0 has not"), "{err}");
        // a side that is no family over the same dimension
        let off = spec(
            json!({"v1": q("2024"), "ch": {"op": "minus", "each": "siec", "a": "v1", "b": "v1", "fmt": "m"}}),
            None,
        );
        assert!(compute(&off, &ru)
            .unwrap_err()
            .contains("ch: minus names no family over siec as a (v1)"));
    }

    /// A change family's facts as the flow writes them to a page's request (serde_json) and the completion gate reads them
    /// back: each f64 comes back bit for bit, so the exact recheck finds every change computed from the rows. The four pairs
    /// are the q1 page's whose differences print 17 digits (44.2 - 33.37 is 10.830000000000005).
    #[test]
    fn a_change_family_read_back_from_its_json_is_rechecked_bit_for_bit() {
        let pairs = [
            ("AT", 33.37, 44.2),
            ("DE", 14.885, 23.9),
            ("LU", 5.364, 20.2),
            ("LV", 37.138, 46.3),
        ];
        let mut rows = Vec::new();
        for (geo, v0, v1) in pairs {
            for (t, v) in [("2016", v0), ("2025", v1)] {
                rows.push(cell(
                    &format!("series:sdg_07_40/A.REN.PC.{geo}:{t}:OBS_VALUE"),
                    "sdg_07_40",
                    &[("geo", geo)],
                    t,
                    v,
                ));
            }
        }
        let q = |t: &str| json!({"each": "geo", "table": "sdg_07_40", "time": t, "fmt": "pc"});
        let mut sp = spec(
            json!({"val0": q("2016"), "val1": q("2025"), "chg": {"op": "minus", "each": "geo", "a": "val1", "b": "val0", "fmt": "pp"}}),
            None,
        );
        sp.fmts = json!({"pc": {"scale": 1, "dec": 1, "suffix": "%"}, "pp": {"scale": 1, "dec": 2, "suffix": " 个百分点"}, "time": {}});
        let facts = compute(&sp, &rows).unwrap();
        // the later end less the earlier, each read from its two value facts
        for (geo, v0, v1) in pairs {
            let ch = facts
                .iter()
                .find(|f| f.key == format!("chg.{geo}"))
                .unwrap();
            assert_eq!(
                (ch.v, &ch.reads[..]),
                (
                    v1 - v0,
                    &[format!("fact:val1.{geo}"), format!("fact:val0.{geo}")][..]
                )
            );
        }
        let ledger = leaf_ledger(&sp, &rows, &facts).unwrap();
        let text = serde_json::to_string_pretty(
            &json!({"spec": sp, "rows": rows, "facts": facts, "ledger": ledger}),
        )
        .unwrap();
        // read back as the gate reads a page's request: the text to a value, then each part from it
        let mut back: Value = serde_json::from_str(&text).unwrap();
        let read: Vec<Fact> = serde_json::from_value(back["facts"].take()).unwrap();
        let read_rows: Vec<Row> = serde_json::from_value(back["rows"].take()).unwrap();
        let read_spec: Spec = serde_json::from_value(back["spec"].take()).unwrap();
        let read_ledger: BTreeMap<String, String> =
            serde_json::from_value(back["ledger"].take()).unwrap();
        let bits: Vec<(String, u64, u64)> = facts
            .iter()
            .zip(&read)
            .filter(|(f, r)| f.v.to_bits() != r.v.to_bits())
            .map(|(f, r)| (f.key.clone(), f.v.to_bits(), r.v.to_bits()))
            .collect();
        // the facts whose f64 came back with other bits, and what the recheck finds on what was read back
        let off = recheck(&read_ledger, &read_spec, &read_rows, &read);
        assert_eq!((bits, off), (Vec::new(), Vec::<String>::new()));
    }

    #[test]
    fn a_family_is_one_fact_per_code_of_its_dimension() {
        let rows = partners();
        let sp = spec(
            json!({"lab": {"op": "value", "each": "partner", "table": "imp", "time": "2024", "not_eu": "partner", "fmt": "m", "filter": {"siec": "a"}}}),
            Some(&["DE"]),
        );
        let facts = compute(&sp, &rows).unwrap();
        let got: Vec<(&str, f64)> = facts.iter().map(|f| (f.key.as_str(), f.v)).collect();
        assert_eq!(got, [("lab.NO", 900.0), ("lab.RU", 300.0)]);
        assert_eq!(facts[0].reads, ["series:imp/NO.a:2024:OBS_VALUE"]);
        // without the filter NO has two rows at 2024: refused, not summed
        let two_rows = spec(
            json!({"lab": {"op": "value", "each": "partner", "table": "imp", "time": "2024", "not_eu": "partner", "fmt": "m"}}),
            Some(&["DE"]),
        );
        assert_eq!(
            compute(&two_rows, &rows).unwrap_err(),
            "lab: the code NO has more than one row at 2024 (series:imp/NO.a:2024:OBS_VALUE, series:imp/NO.b:2024:OBS_VALUE); filter to one row per code"
        );
        let n = num(&facts[0], &sp.fmts, Part::Bare).unwrap();
        assert_eq!((n.src.as_str(), n.text.as_str()), ("fact:lab.NO.n", "9"));

        let ledger: BTreeMap<String, String> = facts
            .iter()
            .map(|f| num(f, &sp.fmts, Part::Bare).unwrap())
            .map(|n| (n.src, n.text))
            .collect();
        assert_eq!(recheck(&ledger, &sp, &rows, &facts), Vec::<String>::new());
        // the entry of one code printed with another code's text, and a code the family does not give
        let mut wrong = ledger.clone();
        wrong.insert("fact:lab.RU.n".into(), "9".into());
        assert_eq!(
            recheck(&wrong, &sp, &rows, &facts),
            ["fact:lab.RU.n prints \"9\", the rows give \"3\""]
        );
        let mut extra = ledger.clone();
        extra.insert("fact:lab.DE.n".into(), "1".into());
        assert_eq!(
            recheck(&extra, &sp, &rows, &facts),
            ["fact:lab.DE.n: no declared fact gives it"]
        );
        // a family is not one fact another fact can read
        let two = super::Spec {
            facts: vec![
                sp.facts[0].clone(),
                ("s".into(), json!({"op": "share", "a": "lab", "b": "lab"})),
            ],
            ..sp.clone()
        };
        assert!(compute(&two, &rows)
            .unwrap_err()
            .contains("a family gives one fact per code"));
        let bad = spec(
            json!({"lab": {"op": "peak", "each": "partner", "table": "imp", "fmt": "m"}}),
            None,
        );
        assert_eq!(
            compute(&bad, &rows).unwrap_err(),
            "lab: a family (each) takes op value"
        );
    }

    /// A half-yearly table's periods (nrg_pc_204's 2025-S2, 2026-S1) are two ledger entries each, the year and the half's
    /// word (HALF_WORDS, the leaves' half.1 and half.2), beside the year entry every period gives; each is read back from
    /// the rows, and a half the rows do not give is refused by the recheck.
    #[test]
    fn half_years_are_a_year_and_a_half_word_read_back_from_the_rows() {
        let rows = [
            row("nrg_pc_204", "DE", "2025-S2", 0.38),
            row("nrg_pc_204", "DE", "2026-S1", 0.39),
            row("nrg_pc_204", "SE", "2026-S1", 0.21),
        ];
        let got: Vec<(String, String)> = halves("nrg_pc_204", &rows)
            .into_iter()
            .map(|n| (n.src, n.text))
            .collect();
        let want: Vec<(String, String)> = [
            ("2025-S2.y", "2025"),
            ("2025-S2.h", "下"),
            ("2026-S1.y", "2026"),
            ("2026-S1.h", "上"),
        ]
        .iter()
        .map(|(k, t)| (format!("period:nrg_pc_204:{k}"), t.to_string()))
        .collect();
        assert_eq!(got, want);
        assert!(
            months("nrg_pc_204", &rows).is_empty()
                && halves("une_rt_m", &[row("une_rt_m", "DE", "2026-08", 1.0)]).is_empty()
        );
        let words: Value =
            serde_json::from_str(include_str!("../runtime/leaves_py/words.zh.json")).unwrap();
        assert_eq!(
            (words["half.1"].as_str(), words["half.2"].as_str()),
            (Some(HALF_WORDS[0]), Some(HALF_WORDS[1])),
            "the leaves' half words"
        );
        let s = spec(json!({}), None);
        let facts: Vec<Fact> = Vec::new();
        let ledger = leaf_ledger(&s, &rows, &facts).unwrap();
        for (k, t) in [
            ("period:nrg_pc_204:2026-S1.y", "2026"),
            ("period:nrg_pc_204:2026-S1.h", "上"),
            ("period:nrg_pc_204:2026", "2026"),
        ] {
            assert_eq!(ledger.get(k).map(String::as_str), Some(t), "{k}");
        }
        assert_eq!(recheck(&ledger, &s, &rows, &facts), Vec::<String>::new());
        let mut wrong = ledger.clone();
        wrong.insert("period:nrg_pc_204:2026-S1.h".into(), "下".into());
        wrong.insert("period:nrg_pc_204:2026-S2.y".into(), "2026".into());
        let off = recheck(&wrong, &s, &rows, &facts);
        assert!(
            off.len() == 2
                && off[0].contains("the rows give \"上\"")
                && off[1].contains("no row of nrg_pc_204 is in that half year"),
            "{off:?}"
        );
        // a wording on this half-yearly main: "YYYY 年上半年" is the year and the half of one entry the rows hold; a half
        // no row is in, and a bare "YYYY 年", go back to be reworded with the latest half held as the example
        let tables = ["nrg_pc_204".to_string()];
        assert_eq!(
            Value::from(wording_segs("2026 年上半年德国最高", &ledger, &tables).unwrap()),
            json!([{"src": "period:nrg_pc_204:2026-S1.y"}, {"w": " 年"}, {"src": "period:nrg_pc_204:2026-S1.h"}, {"w": "半年德国最高"}])
        );
        for (text, why) in [
            (
                "2026 年下半年德国最高",
                "\"2026 年下半年\" is a half year no table of the page holds",
            ),
            ("2026 年德国最高", "\"2026 年\" names no half year or month"),
        ] {
            let e = wording_segs(text, &ledger, &tables).unwrap_err();
            assert!(
                e.contains(why) && e.contains("as \"2026 年上半年\""),
                "{text}: {e}"
            );
        }
    }

    #[test]
    fn years_and_record_dates_are_read_back_from_the_rows() {
        let rows = partners();
        let ys = periods("imp", &rows);
        let got: Vec<(&str, &str)> = ys
            .iter()
            .map(|n| (n.src.as_str(), n.text.as_str()))
            .collect();
        assert_eq!(
            got,
            [("period:imp:2024", "2024"), ("period:imp:2021", "2021")]
        );
        let d = date_parts(&rows[6], "date").unwrap();
        let got: Vec<(&str, &str)> = d
            .iter()
            .map(|n| (n.src.as_str(), n.text.as_str()))
            .collect();
        assert_eq!(
            got,
            [
                ("record:events/0:date.y", "2022"),
                ("record:events/0:date.m", "9"),
                ("record:events/0:date.d", "26")
            ]
        );
        assert!(date_parts(&rows[6], "label")
            .unwrap_err()
            .contains("is no date"));
        assert!(date_parts(&rows[6], "when")
            .unwrap_err()
            .contains("has no when"));

        let sp = spec(json!({}), None);
        let ledger: BTreeMap<String, String> =
            ys.into_iter().chain(d).map(|n| (n.src, n.text)).collect();
        assert_eq!(recheck(&ledger, &sp, &rows, &[]), Vec::<String>::new());
        // each src pointing at a wrong year, row, column or part, or printed otherwise, is refused
        for (src, text, why) in [
            (
                "period:imp:2019",
                "2019",
                "period:imp:2019: no row of imp is in that year",
            ),
            (
                "period:imp:2024",
                "2023",
                "period:imp:2024 prints \"2023\", the rows give \"2024\"",
            ),
            (
                "period:gas:2024",
                "2024",
                "period:gas:2024: no row of gas is in that year",
            ),
            (
                "record:events/0:date.m",
                "10",
                "record:events/0:date.m prints \"10\", the rows give \"9\"",
            ),
            (
                "record:events/1:date.y",
                "2022",
                "record:events/1:date.y: the request has no row record:events/1",
            ),
            (
                "record:events/0:label.y",
                "2022",
                "record:events/0:label.y: record:events/0:label: \"x\" is no date",
            ),
            (
                "record:events/0:date.w",
                "1",
                "record:events/0:date.w: names no part of a date (y, m, d)",
            ),
        ] {
            let mut bent = ledger.clone();
            bent.insert(src.into(), text.into());
            assert_eq!(recheck(&bent, &sp, &rows, &[]), [why], "{src}");
        }
    }

    fn dated() -> (Spec, Vec<Row>) {
        let mut rows = partners();
        rows.extend([
            row("mo", "X", "2021-01", 700.0),
            row("mo", "X", "2021-02", 900.0),
        ]);
        rows.push(cell(
            "record:notes/0",
            "notes",
            &[
                ("date", "2022-09-26"),
                ("source_name", "EUR-Lex (Regulation 2022/1369)"),
            ],
            "",
            f64::NAN,
        ));
        let s = spec(
            json!({"hi": {"op": "peak", "table": "mo", "fmt": "m"}}),
            None,
        );
        (s, rows)
    }

    #[test]
    fn a_leaf_ledger_holds_what_a_leaf_prints_and_rechecks_from_the_rows() {
        let (s, rows) = dated();
        let facts = compute(&s, &rows).unwrap();
        let l = leaf_ledger(&s, &rows, &facts).unwrap();
        for (src, text) in [
            ("fact:hi", "9 亿"),
            ("fact:hi.n", "9"),
            ("fact:hi.t.y", "2021"),
            ("fact:hi.t.m", "2"),
            ("period:imp:2024", "2024"),
            ("period:mo:2021", "2021"),
            ("period:mo:2021-01.y", "2021"),
            ("period:mo:2021-01.m", "1"),
            ("record:events/0:date.d", "26"),
            // a second record table, and the source name prints whole
            ("record:notes/0:date.m", "9"),
            (
                "record:notes/0:source_name",
                "EUR-Lex (Regulation 2022/1369)",
            ),
        ] {
            assert_eq!(l.get(src).map(String::as_str), Some(text), "{src}");
        }
        assert!(
            !l.keys()
                .any(|k| k.contains("tick") || k.ends_with(":label")),
            "{l:?}"
        );
        assert_eq!(recheck(&l, &s, &rows, &facts), Vec::<String>::new());
        // C4: a record table named by its file's path, or a src naming another table, is no ledger
        for (src, table) in [
            ("record:../a.b/ev.csv/0", "../a.b/ev.csv"),
            ("record:notes/0", "events"),
        ] {
            let mut bad = rows.clone();
            bad.push(cell(src, table, &[("date", "2022-09-26")], "", f64::NAN));
            let why = leaf_ledger(&s, &bad, &facts).err().unwrap();
            assert_eq!(why, format!("{src}: a record row's table must be its table id (not a path) and its src must name it"));
        }
        assert!(
            table_id("MIGR_ASYAPPCTZM")
                && table_id("nrg-pc")
                && !table_id("2022")
                && !table_id("data/cities.csv")
        );
        // a World Bank table by its catalogue name; a dot only with the World Bank's mark, never a path
        assert!(table_id("EN.GHG.CO2.PC.CE.AR5@2") && table_id("SP.POP.65UP.TO.ZS@2"));
        assert!(
            !table_id("cities.csv")
                && !table_id("data/cities.csv@2")
                && !table_id("@2")
                && !table_id("EN.X@3")
        );
        assert!(!table_id("X.@2") && !table_id("a..b@2") && !table_id("EN.@2"));
        // shaped as a World Bank id with lower case, as the catalogue's are; only leaf_refs decides what a page may name
        assert!(table_id("account.t.d.1@2") && table_id("cities.csv@2"));
        let mut path = rows.clone();
        path.push(row("data/mo.csv", "X", "2021-01", 1.0));
        assert_eq!(
            leaf_ledger(&s, &path, &facts).err().unwrap(),
            "series table data/mo.csv: its name must be a table id"
        );
        for (src, text, why) in [
            // a month the table lacks
            ("period:mo:2021-03.m", "3", "period:mo:2021-03.m: no row of mo is in that month"),
            // a month read as a year, and a year as a month (bus111 c)
            ("period:mo:2021-01.m", "2021", "period:mo:2021-01.m prints \"2021\", the rows give \"1\""),
            ("fact:hi.t.m", "2021", "fact:hi.t.m prints \"2021\", the rows give \"2\""),
            ("period:mo:2021-01.y", "1", "period:mo:2021-01.y prints \"1\", the rows give \"2021\""),
            // a source name that is not its row's
            (
                "record:notes/0:source_name",
                "EUR-Lex (Regulation 2022/1370)",
                "record:notes/0:source_name prints \"EUR-Lex (Regulation 2022/1370)\", the rows give \"EUR-Lex (Regulation 2022/1369)\"",
            ),
            ("record:events/0:source_name", "x", "record:events/0:source_name: record:events/0: the record has no source_name"),
            ("record:notes/0:label_en", "x", "record:notes/0:label_en: names no part of a date"),
        ] {
            let mut bent = l.clone();
            bent.insert(src.into(), text.into());
            assert_eq!(recheck(&bent, &s, &rows, &facts), [why], "{src}");
        }
    }

    #[test]
    fn a_wording_writes_its_dates_as_entries_and_no_other_number() {
        let (s, rows) = dated();
        let l = leaf_ledger(&s, &rows, &compute(&s, &rows).unwrap()).unwrap();
        let tables = ["imp".to_string(), "mo".to_string()];
        let segs = wording_segs(
            "从 2021 年 1 月起，2024 年剩{ru24_share}，{k.n}",
            &l,
            &tables,
        )
        .unwrap();
        assert_eq!(
            Value::from(segs),
            json!([
                {"w": "从 "},
                {"src": "period:mo:2021-01.y"}, {"w": " 年 "}, {"src": "period:mo:2021-01.m"},
                {"w": " 月起，"},
                {"src": "period:imp:2024"},
                {"w": " 年剩{ru24_share}，{k.n}"},
            ])
        );
        // the year alone is the first table's that holds it
        assert_eq!(
            wording_segs("2021 年", &l, &tables).unwrap(),
            [json!({"src": "period:imp:2021"}), json!({"w": " 年"})]
        );
        for (text, why) in [
            (
                "2019 年少了",
                "\"2019 年\" is a year no table of the page holds",
            ),
            (
                "从 2021 年 3 月起",
                "\"2021 年 3 月\" is a month no table of the page holds",
            ),
            ("少了 12%", "the digits 12 are no year or month of the data"),
            (
                "前一年（2021）",
                "the digits 2021 are no year or month of the data",
            ),
            (
                "２０２４ 年",
                "the digits ２０２４ are no year or month of the data",
            ),
        ] {
            let e = wording_segs(text, &l, &tables).unwrap_err();
            assert!(e.contains(why), "{text}: {e}");
            assert!(e.contains("(2021, 2024, as \"2024 年\")"), "{text}: {e}");
        }
    }

    #[test]
    fn a_leaf_page_names_only_the_dataset_ids_of_its_tables() {
        let tables = json!({"m": {"csv": "a/m.csv", "id": "MIGR_ASYAPPCTZM"}, "a": {"id": "MIGR_ASYAPPCTZA"}, "g": {"id": "MIGR_ASYAPPCTZA"}});
        assert_eq!(
            leaf_refs(&tables).unwrap(),
            ["MIGR_ASYAPPCTZA", "MIGR_ASYAPPCTZM"]
        );
        let wb = json!({"land": {"id": "AG.LND.AGRI.K2"}, "gdp": {"id": "NY.GDP.MKTP.CD"}});
        assert_eq!(
            leaf_refs(&wb).unwrap(),
            ["AG.LND.AGRI.K2", "NY.GDP.MKTP.CD"]
        );
        let bad = json!({"b": {"csv": "b.csv"}, "c": {"id": ""}});
        assert_eq!(
            leaf_refs(&bad).err().unwrap(),
            "table b: the request gives no dataset id\ntable c: the request gives no dataset id"
        );
    }

    /// Prints the ledger layer 1 gives one stored leaf request and the segments of its dek, hero unit and notes (LEAF_REQ; run
    /// with --ignored), for the gate that compares it with the stand-in's and hands both to the child.
    #[test]
    #[ignore]
    fn leaf_ledger_for_a_stored_request() {
        let req: Value = serde_json::from_str(
            &std::fs::read_to_string(std::env::var("LEAF_REQ").unwrap()).unwrap(),
        )
        .unwrap();
        let (s, rows, tables) = stored_request(&req);
        let facts = compute(&s, &rows).unwrap();
        let ledger = leaf_ledger(&s, &rows, &facts).unwrap();
        let segs = |at: &Value| match at.as_str().map(|t| wording_segs(t, &ledger, &tables)) {
            None => Value::Null,
            Some(Ok(segs)) => Value::from(segs),
            Some(Err(e)) => json!({ "error": e }),
        };
        let spec = &req["knobs"]["spec"];
        let out = json!({
            "refs": leaf_refs(&spec["tables"]).unwrap(),
            "ledger": ledger,
            "segs": spec["hero"]["notes"].as_array().into_iter().flatten().enumerate()
                .filter(|(_, n)| n["t"].is_string())
                .map(|(i, n)| (format!("notes.{i}"), segs(&n["t"])))
                .chain([("dek".to_string(), segs(&spec["dek"])), ("unit".to_string(), segs(&spec["hero"]["unit"]))])
                .collect::<serde_json::Map<_, _>>(),
        });
        println!("leaf {}", serde_json::to_string(&out).unwrap());
    }

    /// n counts the codes of `by` the selected rows hold at its time, each once (a code with two rows there is one place),
    /// printed bare as a whole number; no row at that time fails, and recheck recomputes it from the same rows.
    #[test]
    fn n_counts_the_places_the_rows_hold_at_one_time() {
        let row = |geo: &str, time: &str, v: f64| Row {
            src: format!("series:t/A.{geo}:{time}:OBS_VALUE"),
            table: "t".into(),
            dims: BTreeMap::from([
                ("geo".to_string(), geo.to_string()),
                ("freq".to_string(), "A".to_string()),
            ]),
            time: time.into(),
            value: v,
        };
        let rows = vec![
            row("SE", "2025", 65.4),
            row("BE", "2025", 14.9),
            row("SE", "2025", 1.0),
            row("DE", "2024", 20.0),
        ];
        let spec = Spec {
            facts: vec![(
                "drawn".into(),
                json!({"op": "n", "by": "geo", "table": "t", "time": "2025", "fmt": "n"}),
            )],
            fmts: json!({}),
            members: None,
            asked_places: None,
            basis: None,
        };
        let facts = compute(&spec, &rows).unwrap();
        assert_eq!((facts[0].v, facts[0].n), (2.0, Some(2)));
        assert_eq!(facts[0].reads.len(), 3);
        let ledger = leaf_ledger(&spec, &rows, &facts).unwrap();
        assert_eq!(ledger.get("fact:drawn.n").map(String::as_str), Some("2"));
        assert_eq!(recheck(&ledger, &spec, &rows, &facts), Vec::<String>::new());
        let none = Spec {
            facts: vec![(
                "drawn".into(),
                json!({"op": "n", "by": "geo", "table": "t", "time": "2023", "fmt": "n"}),
            )],
            ..spec
        };
        assert!(compute(&none, &rows)
            .unwrap_err()
            .contains("n has no row at 2023"));
    }

    /// position is where a code stands among the codes of `by` at its time, highest first: 1 and the codes above it, a tie
    /// sharing the place, a code with two rows there summed as n counts it once; printed bare as a whole number and
    /// rechecked from the same rows; a code with no row at that time fails.
    #[test]
    fn position_is_one_and_the_codes_above_the_code() {
        let row = |geo: &str, time: &str, v: f64| Row {
            src: format!("series:t/A.{geo}:{time}:OBS_VALUE"),
            table: "t".into(),
            dims: BTreeMap::from([
                ("geo".to_string(), geo.to_string()),
                ("freq".to_string(), "A".to_string()),
            ]),
            time: time.into(),
            value: v,
        };
        let rows = vec![
            row("SE", "2025", 65.4),
            row("BE", "2025", 14.9),
            row("FI", "2025", 14.9),
            row("DE", "2025", 10.0),
            row("DE", "2025", 6.0),
            row("PL", "2024", 99.0),
        ];
        let q = |code: &str| json!({"op": "position", "by": "geo", "table": "t", "time": "2025", "code": code, "fmt": "n"});
        let at = |code: &str| {
            let spec = Spec {
                facts: vec![("pos".into(), q(code))],
                fmts: json!({}),
                members: None,
                asked_places: None,
                basis: None,
            };
            compute(&spec, &rows).map(|f| (f[0].v, spec, f))
        };
        assert_eq!(at("SE").unwrap().0, 1.0);
        // DE's two rows are 16, so it is second; BE and FI tie at 14.9 and share the third place
        assert_eq!(
            (
                at("DE").unwrap().0,
                at("BE").unwrap().0,
                at("FI").unwrap().0
            ),
            (2.0, 3.0, 3.0)
        );
        let (_, spec, facts) = at("BE").unwrap();
        let ledger = leaf_ledger(&spec, &rows, &facts).unwrap();
        assert_eq!(ledger.get("fact:pos.n").map(String::as_str), Some("3"));
        assert_eq!(recheck(&ledger, &spec, &rows, &facts), Vec::<String>::new());
        assert!(at("PL")
            .unwrap_err()
            .contains("position has no row of PL at 2025"));
    }

    /// excluded names each pair the registry leaves out of a flow, keeps each in the ledger as excluded by registry (apart from
    /// a pair with no row), and refuses a pair the rows hold (the data would contradict the registry) and an empty list.
    #[test]
    fn excluded_names_the_registry_s_pairs_and_refuses_one_the_rows_hold() {
        let row = |a: &str, b: &str, v: f64| Row {
            src: format!("series:t/A.{a}.{b}:2024:OBS_VALUE"),
            table: "t".into(),
            dims: BTreeMap::from([
                ("s".to_string(), a.to_string()),
                ("d".to_string(), b.to_string()),
            ]),
            time: "2024".into(),
            value: v,
        };
        let rows = vec![row("G", "IND", 5.0), row("G", "TRA", 0.0)];
        let q = |pairs: Value| json!({"op": "excluded", "table": "t", "time": "2024", "by": ["s", "d"], "pairs": pairs, "fmt": "n"});
        let spec = Spec {
            facts: vec![("x".into(), q(json!([["N", "IND"], ["N", "TRA"]])))],
            fmts: json!({}),
            members: None,
            asked_places: None,
            basis: None,
        };
        let facts = compute(&spec, &rows).unwrap();
        assert_eq!(
            (facts[0].v, facts[0].who.as_slice()),
            (2.0, &["N>IND".to_string(), "N>TRA".to_string()][..])
        );
        assert!(facts[0].reads.is_empty());
        let ledger = leaf_ledger(&spec, &rows, &facts).unwrap();
        assert_eq!(
            ledger.get("excluded:N>IND").map(String::as_str),
            Some(EXCLUDED_TEXT)
        );
        assert_eq!(
            ledger
                .keys()
                .filter(|k| k.starts_with(EXCLUDED_SRC))
                .count(),
            2
        );
        assert!(!ledger.keys().any(|k| k.starts_with(NOROW_SRC)));
        assert_eq!(recheck(&ledger, &spec, &rows, &facts), Vec::<String>::new());
        let held = Spec {
            facts: vec![("x".into(), q(json!([["G", "TRA"]])))],
            ..spec.clone()
        };
        assert!(compute(&held, &rows).unwrap_err().contains(
            "the registry leaves G>TRA out, and the row series:t/A.G.TRA:2024:OBS_VALUE holds it"
        ));
        let none = Spec {
            facts: vec![("x".into(), q(json!([])))],
            ..spec
        };
        assert!(compute(&none, &rows)
            .unwrap_err()
            .contains("excluded names no pair"));
    }

    /// B11: a value fact's display part (`.r`) holds three significant digits, never more places than its format's, and is
    /// in the ledger only when that is fewer places; the recheck recomputes it, a made-up one refused, one where the fact
    /// has none too. Other formats and ops have none.
    #[test]
    fn the_display_part_rounds_to_three_significant_digits_and_is_rechecked() {
        let f = |key: &str, op: &str, v: f64, fmt: &str| Fact {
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
        let fmts = json!({"k2": {"dec": 2, "scale": 1, "suffix": " u"}, "k0": {"dec": 0}, "m": {"dec": 2, "scale": 0.001}});
        let shown = |v: f64, fmt: &str| {
            display(&f("a", "value", v, fmt), &fmts)
                .unwrap()
                .map(|n| (n.src, n.text))
        };
        assert_eq!(
            shown(60699.059, "k2"),
            Some(("fact:a.r".into(), "60,699".into()))
        );
        assert_eq!(shown(45.67, "k2").unwrap().1, "45.7");
        assert_eq!(
            shown(5.678, "k2"),
            None,
            "three significant digits are the format's two places"
        );
        assert_eq!(shown(0.631, "k2"), None, "under 1: the format's two places");
        assert_eq!(
            shown(-1234.5, "k2").unwrap().1,
            "-1,234",
            "a minus kept, half to even"
        );
        assert_eq!(
            shown(15000.0, "m").unwrap().1,
            "15.0",
            "the format's scale first"
        );
        assert_eq!(shown(60699.0, "k0"), None, "no places: no display part");
        for fmt in ["pct", "n", "x"] {
            assert_eq!(shown(1234.56, fmt), None, "{fmt}");
        }
        assert_eq!(
            display(&f("a", "sum", 1234.56, "k2"), &fmts).unwrap(),
            None,
            "a value fact's only"
        );
        assert!(display(&f("a", "value", 1.0, "nope"), &fmts).is_err());
        // in the ledger and rechecked, from a request's rows
        let row = |code: &str, v: f64| Row {
            src: format!("series:t/{code}:2024:OBS_VALUE"),
            table: "t".into(),
            dims: BTreeMap::from([("s".to_string(), code.to_string())]),
            time: "2024".into(),
            value: v,
        };
        let rows = vec![row("A", 60699.059), row("B", 0.631)];
        let q = |code: &str| json!({"op": "value", "table": "t", "time": "2024", "fmt": "k2", "filter": {"s": code}});
        let spec = Spec {
            facts: vec![("a".into(), q("A")), ("b".into(), q("B"))],
            fmts,
            members: None,
            asked_places: None,
            basis: None,
        };
        let facts = compute(&spec, &rows).unwrap();
        let ledger = leaf_ledger(&spec, &rows, &facts).unwrap();
        assert_eq!(
            (ledger["fact:a.n"].as_str(), ledger["fact:a.r"].as_str()),
            ("60,699.06", "60,699")
        );
        assert!(ledger.contains_key("fact:b.n") && !ledger.contains_key("fact:b.r"));
        assert_eq!(recheck(&ledger, &spec, &rows, &facts), Vec::<String>::new());
        let mut bent = ledger.clone();
        bent.insert("fact:a.r".into(), "60,700".into());
        assert_eq!(
            recheck(&bent, &spec, &rows, &facts),
            ["fact:a.r prints \"60,700\", the rows give \"60,699\""]
        );
        let mut extra = ledger.clone();
        extra.insert("fact:b.r".into(), "0.6".into());
        assert_eq!(
            recheck(&extra, &spec, &rows, &facts),
            ["fact:b.r: b has no display part"]
        );
    }

    /// A display group (the leaf's pick: the numbers it prints side by side) prints at one width, decided once for the
    /// group: whole numbers with no places (1,290,450, not 1,290,450.0) when every number of the group is whole or its
    /// largest is 100 or more (WHOLE_FROM), a
    /// large-number unit (BIG_UNITS) only when the group says big, every suffix takes one and every number is that unit's
    /// `from` or more; a fact at its format's own form gets no width part; the recheck recomputes each part and refuses a
    /// bent one or one a fact has none of. A fact in no group, or of an unscaled format, is untouched.
    #[test]
    fn a_display_group_prints_at_one_width() {
        let row = |code: &str, v: f64| Row {
            src: format!("series:t/{code}:2024:OBS_VALUE"),
            table: "t".into(),
            dims: BTreeMap::from([("s".to_string(), code.to_string())]),
            time: "2024".into(),
            value: v,
        };
        let values = [
            ("A", 1290450.0),
            ("B", 45000.0),
            ("C", 1290450.3),
            ("D", 450000.0),
            ("E", 12.0),
            ("F", 250000000.0),
            ("G", 10.0),
            ("H", 20.0),
        ];
        let rows: Vec<Row> = values.iter().map(|(c, v)| row(c, *v)).collect();
        let q = |code: &str, group: Option<(&str, bool)>| {
            let mut q = json!({"op": "value", "table": "t", "time": "2024", "fmt": "v1", "filter": {"s": code}});
            if let Some((id, big)) = group {
                q["group"] = json!({"id": id, "big": big});
            }
            q
        };
        let picture = |mut q: Value, id: &str| {
            q["leaf_group"] = json!({"id": id, "big": false});
            q
        };
        let facts = vec![
            // a whole group, no large unit asked: no places
            ("a".to_string(), q("A", Some(("g1", false)))),
            ("b".to_string(), q("B", Some(("g1", false)))),
            // in a picture, one number of the group not whole: whole all the same, as the largest is 100 or more (WHOLE_FROM)
            ("c".to_string(), picture(q("A", None), "g2")),
            ("d".to_string(), picture(q("C", None), "g2")),
            // big, every number 100,000 or more: wan (10^4), whole as the largest is 129.0 wan (10^4) (WHOLE_FROM)
            ("e".to_string(), q("A", Some(("g3", true)))),
            ("f".to_string(), q("D", Some(("g3", true)))),
            // big, one number under 100,000: no large unit; both whole, so no places
            ("g".to_string(), q("A", Some(("g4", true)))),
            ("h".to_string(), q("E", Some(("g4", true)))),
            // yi (10^8), under 100 of it: one place (FEW_PLACES), not yi (10^8)'s two
            ("i".to_string(), q("F", Some(("g5", true)))),
            // in no group: as before
            ("j".to_string(), q("A", None)),
            // a family's group is its members'
            (
                "fam".to_string(),
                json!({"op": "value", "table": "t", "time": "2024", "fmt": "v1", "each": "s",
                       "filter": {"s": ["G", "H"]}, "group": {"id": "g6", "big": false}}),
            ),
        ];
        let spec = Spec {
            facts,
            fmts: json!({"v1": {"scale": 1, "dec": 1, "suffix": " 吉瓦时"}, "time": {}}),
            members: None,
            asked_places: None,
            basis: None,
        };
        let computed = compute(&spec, &rows).unwrap();
        let ledger = leaf_ledger(&spec, &rows, &computed).unwrap();
        let at = |src: &str| ledger.get(src).map(String::as_str);
        assert_eq!(
            (at("fact:a.w"), at("fact:a.wu"), at("fact:b.w")),
            (Some("1,290,450"), Some("1,290,450 吉瓦时"), Some("45,000"))
        );
        assert_eq!(
            at("fact:a.n"),
            Some("1,290,450.0"),
            "the bare number is as before"
        );
        assert_eq!(
            (at("fact:c.p"), at("fact:d.p"), at("fact:d.pu")),
            (
                Some("1,290,450"),
                Some("1,290,450"),
                Some("1,290,450 吉瓦时")
            )
        );
        assert_eq!(
            (at("fact:e.w"), at("fact:e.wu"), at("fact:f.wu")),
            (Some("129"), Some("129 万吉瓦时"), Some("45 万吉瓦时"))
        );
        assert_eq!(
            (at("fact:g.wu"), at("fact:h.wu")),
            (Some("1,290,450 吉瓦时"), Some("12 吉瓦时"))
        );
        assert_eq!(at("fact:i.wu"), Some("2.5 亿吉瓦时"));
        assert_eq!((at("fact:j.w"), at("fact:j.wu")), (None, None));
        assert_eq!(
            (at("fact:fam.G.w"), at("fact:fam.H.wu")),
            (Some("10"), Some("20 吉瓦时"))
        );
        assert_eq!(
            recheck(&ledger, &spec, &rows, &computed),
            Vec::<String>::new()
        );
        let mut bent = ledger.clone();
        bent.insert("fact:e.wu".into(), "129.0 万吉瓦时".into());
        assert_eq!(
            recheck(&bent, &spec, &rows, &computed),
            ["fact:e.wu prints \"129.0 万吉瓦时\", the rows give \"129 万吉瓦时\""]
        );
        let mut extra = ledger.clone();
        extra.insert("fact:j.p".into(), "1,290,450".into());
        assert_eq!(
            recheck(&extra, &spec, &rows, &computed),
            ["fact:j.p: j has no width part"]
        );
        // a group that is no {id, big}, and two facts of one group that disagree on big
        let mut odd = spec.clone();
        odd.facts[0].1["group"] = json!("g1");
        assert!(leaf_ledger(&odd, &rows, &computed)
            .unwrap_err()
            .contains("a: its group \"g1\" is no"));
        let mut split = spec.clone();
        split.facts[1].1["group"] = json!({"id": "g1", "big": true});
        assert!(leaf_ledger(&split, &rows, &computed)
            .unwrap_err()
            .contains("group g1: its facts disagree on big"));
    }

    /// A fact the words and a picture both print has a display group on each side (GROUP_SIDES): the words' group (`group`,
    /// `.w` and `.wu`) and the picture's (`leaf_group`, `.p` and `.pu`) are two groups (one id on the two sides names two),
    /// but the fact prints one way on the page: a sentence that sets 12.4 beside 648,308 would print it whole, the picture
    /// that sets it beside 3.3 keeps its place, so the sentence keeps it too (the larger places), and with it every number
    /// of the sentence's group. A fact the words alone print is held to its words' group alone (d, 64.8 beside 1,250 in a
    /// second sentence: whole). The recheck recomputes the parts and refuses a bent one or one a fact has none of.
    #[test]
    fn the_words_and_the_pictures_are_grouped_apart() {
        let row = |code: &str, v: f64| Row {
            src: format!("series:t/{code}:2024:OBS_VALUE"),
            table: "t".into(),
            dims: BTreeMap::from([("s".to_string(), code.to_string())]),
            time: "2024".into(),
            value: v,
        };
        let rows = vec![
            row("A", 12.4),
            row("B", 648308.0),
            row("C", 3.27),
            row("D", 64.8),
            row("E", 1250.0),
        ];
        let q = |code: &str, words: Option<&str>, picture: Option<&str>| {
            let mut q = json!({"op": "value", "table": "t", "time": "2024", "fmt": "v1", "filter": {"s": code}});
            if let Some(id) = words {
                q["group"] = json!({"id": id, "big": false});
            }
            if let Some(id) = picture {
                q["leaf_group"] = json!({"id": id, "big": false});
            }
            q
        };
        let spec = Spec {
            facts: vec![
                // the headline says a and b; the picture draws a and c; a second sentence says d and e
                ("a".to_string(), q("A", Some("g1"), Some("g1"))),
                ("b".to_string(), q("B", Some("g1"), None)),
                ("c".to_string(), q("C", None, Some("g1"))),
                ("d".to_string(), q("D", Some("g2"), None)),
                ("e".to_string(), q("E", Some("g2"), None)),
            ],
            fmts: json!({"v1": {"scale": 1, "dec": 1, "suffix": " 吨"}, "time": {}}),
            members: None,
            asked_places: None,
            basis: None,
        };
        let computed = compute(&spec, &rows).unwrap();
        let ledger = leaf_ledger(&spec, &rows, &computed).unwrap();
        let at = |src: &str| ledger.get(src).map(String::as_str);
        // the picture's group is under 100: at the format's one place, so no picture part; the headline's group, which holds
        // a too, keeps that place (12.4 both ways) and so no part either
        assert_eq!(
            (at("fact:a.p"), at("fact:a.pu"), at("fact:c.p")),
            (None, None, None)
        );
        assert_eq!(
            (at("fact:a.w"), at("fact:a.wu"), at("fact:b.w")),
            (None, None, None)
        );
        assert_eq!(at("fact:a.n"), Some("12.4"));
        // the second sentence shares no fact with a picture: whole by its largest
        assert_eq!(
            (at("fact:d.wu"), at("fact:e.w")),
            (Some("65 吨"), Some("1,250"))
        );
        // with b in the picture too its group is whole: its own parts, the words' unchanged
        let mut two = spec.clone();
        two.facts[1].1["leaf_group"] = json!({"id": "g1", "big": false});
        let computed2 = compute(&two, &rows).unwrap();
        let ledger2 = leaf_ledger(&two, &rows, &computed2).unwrap();
        let at2 = |src: &str| ledger2.get(src).map(String::as_str);
        assert_eq!(
            (
                at2("fact:a.p"),
                at2("fact:a.pu"),
                at2("fact:b.p"),
                at2("fact:c.p")
            ),
            (Some("12"), Some("12 吨"), Some("648,308"), Some("3"))
        );
        assert_eq!(at2("fact:a.w"), Some("12"));
        assert_eq!(
            recheck(&ledger2, &two, &rows, &computed2),
            Vec::<String>::new()
        );
        let mut bent = ledger2.clone();
        bent.insert("fact:b.p".into(), "648,308.0".into());
        assert_eq!(
            recheck(&bent, &two, &rows, &computed2),
            ["fact:b.p prints \"648,308.0\", the rows give \"648,308\""]
        );
        let mut extra = ledger.clone();
        extra.insert("fact:c.pu".into(), "3 吨".into());
        assert_eq!(
            recheck(&extra, &spec, &rows, &computed),
            ["fact:c.pu: c has no width part"]
        );
        let mut odd = spec.clone();
        odd.facts[2].1["leaf_group"] = json!({"id": "g1"});
        assert!(leaf_ledger(&odd, &rows, &computed)
            .unwrap_err()
            .contains("c: its leaf_group {\"id\":\"g1\"} is no"));
    }

    /// No false precision (WHOLE_FROM, FEW_PLACES): a display group prints whole when its largest number is 100 or more
    /// (648,308 and 65,299 beside it, -134,299 and 50 beside it), at one place at most under 100 (17.0 and 4.0 at their
    /// format's one place, so no part; 12.3 and 3.2 from a format of two), never more places than its format's (a format of
    /// none prints none), and none when every number is whole (53% and 41% of a one-place percent format); a picture's group
    /// alike (648,308 and 65,299 as the words print them). The recheck recomputes each part and refuses one printed at the
    /// format's places.
    #[test]
    fn text_prints_no_false_precision() {
        let row = |code: &str, v: f64| Row {
            src: format!("series:t/{code}:2024:OBS_VALUE"),
            table: "t".into(),
            dims: BTreeMap::from([("s".to_string(), code.to_string())]),
            time: "2024".into(),
            value: v,
        };
        let values = [
            ("A", 648308.0),
            ("B", 65299.423),
            ("C", -134299.04),
            ("D", 50.4),
            ("E", 17.015),
            ("F", 4.03),
            ("G", 12.345),
            ("H", 3.2),
            ("I", 3.4),
            ("J", 53.0),
            ("K", 41.0),
        ];
        let rows: Vec<Row> = values.iter().map(|(c, v)| row(c, *v)).collect();
        let q = |code: &str, fmt: &str, field: &str, id: &str| {
            let mut q = json!({"op": "value", "table": "t", "time": "2024", "fmt": fmt, "filter": {"s": code}});
            q[field] = json!({"id": id, "big": false});
            q
        };
        let facts = vec![
            ("a".to_string(), q("A", "v1", "group", "g1")),
            ("b".to_string(), q("B", "v1", "group", "g1")),
            ("c".to_string(), q("C", "v1", "group", "g2")),
            ("d".to_string(), q("D", "v1", "group", "g2")),
            ("e".to_string(), q("E", "pc", "group", "g3")),
            ("f".to_string(), q("F", "pc", "group", "g3")),
            ("g".to_string(), q("G", "v2", "group", "g4")),
            ("h".to_string(), q("H", "v2", "group", "g4")),
            ("i".to_string(), q("I", "v0", "group", "g5")),
            // whole percents of a one-place format: no places (53%, not 53.0%)
            ("j".to_string(), q("J", "pc", "group", "g6")),
            ("k".to_string(), q("K", "pc", "group", "g6")),
            // the same numbers as a and b in a picture
            ("pa".to_string(), q("A", "v1", "leaf_group", "g1")),
            ("pb".to_string(), q("B", "v1", "leaf_group", "g1")),
        ];
        let spec = Spec {
            facts,
            fmts: json!({"v1": {"scale": 1, "dec": 1, "suffix": " 吨"}, "pc": {"scale": 1, "dec": 1, "suffix": "%"},
                         "v2": {"scale": 1, "dec": 2, "suffix": " 吨"}, "v0": {"scale": 1, "dec": 0, "suffix": " 吨"},
                         "time": {}}),
            members: None,
            asked_places: None,
            basis: None,
        };
        let computed = compute(&spec, &rows).unwrap();
        let ledger = leaf_ledger(&spec, &rows, &computed).unwrap();
        let at = |src: &str| ledger.get(src).map(String::as_str);
        assert_eq!(
            (at("fact:a.wu"), at("fact:b.wu"), at("fact:b.n")),
            (Some("648,308 吨"), Some("65,299 吨"), Some("65,299.4"))
        );
        assert_eq!(
            (at("fact:c.w"), at("fact:d.w")),
            (Some("-134,299"), Some("50"))
        );
        assert_eq!((at("fact:e.w"), at("fact:f.w")), (None, None));
        assert_eq!((at("fact:e"), at("fact:f")), (Some("17.0%"), Some("4.0%")));
        assert_eq!(
            (at("fact:g.wu"), at("fact:h.wu")),
            (Some("12.3 吨"), Some("3.2 吨"))
        );
        assert_eq!(at("fact:i.w"), None);
        assert_eq!(
            (at("fact:j.wu"), at("fact:k.wu"), at("fact:j")),
            (Some("53%"), Some("41%"), Some("53.0%"))
        );
        assert_eq!(
            (at("fact:pa.pu"), at("fact:pb.p"), at("fact:pb.n")),
            (Some("648,308 吨"), Some("65,299"), Some("65,299.4"))
        );
        assert_eq!(
            recheck(&ledger, &spec, &rows, &computed),
            Vec::<String>::new()
        );
        let mut bent = ledger.clone();
        bent.insert("fact:b.wu".into(), "65,299.4 吨".into());
        assert_eq!(
            recheck(&bent, &spec, &rows, &computed),
            ["fact:b.wu prints \"65,299.4 吨\", the rows give \"65,299 吨\""]
        );
        assert_eq!((WHOLE_FROM, FEW_PLACES), (100.0, 1));
    }

    /// A group whose parts printed whole would not make its total keeps its place (adds_up): 120.4 and 130.4 beside their
    /// sum 250.8 (a value over both codes) would print 120, 130 and 251, so the group prints 120.4, 130.4 and 250.8; the
    /// same with 120.2 and 130.2 (120 + 130 = 250) prints whole. A difference does too: the whole 987.2 less its top 776.6
    /// leaves 210.6, and 777 + 211 is not 987, so that group keeps its place, on the pictures' side as well. The recheck
    /// recomputes the same decision.
    #[test]
    fn a_group_whose_parts_do_not_make_its_total_keeps_a_place() {
        let row = |code: &str, v: f64| Row {
            src: format!("series:t/{code}:2024:OBS_VALUE"),
            table: "t".into(),
            dims: BTreeMap::from([("s".to_string(), code.to_string())]),
            time: "2024".into(),
            value: v,
        };
        let spec_of = |a: f64, b: f64| {
            let rows = vec![row("A", a), row("B", b), row("C", 776.6), row("D", 210.6)];
            let v = |codes: Value, field: &str, id: &str| {
                let mut q = json!({"op": "value", "table": "t", "time": "2024", "fmt": "v1", "filter": {"s": codes}});
                q[field] = json!({"id": id, "big": false});
                q
            };
            let spec = Spec {
                facts: vec![
                    ("a".to_string(), v(json!("A"), "group", "g1")),
                    ("b".to_string(), v(json!("B"), "group", "g1")),
                    ("ab".to_string(), v(json!(["A", "B"]), "group", "g1")),
                    ("top".to_string(), v(json!("C"), "leaf_group", "g2")),
                    ("all".to_string(), v(json!(["C", "D"]), "leaf_group", "g2")),
                    (
                        "rest".to_string(),
                        json!({"op": "minus", "a": "all", "b": "top", "fmt": "v1",
                               "leaf_group": {"id": "g2", "big": false}}),
                    ),
                ],
                fmts: json!({"v1": {"scale": 1, "dec": 1, "suffix": " 吨"}, "time": {}}),
                members: None,
                asked_places: None,
                basis: None,
            };
            (spec, rows)
        };
        let (spec, rows) = spec_of(120.4, 130.4);
        let computed = compute(&spec, &rows).unwrap();
        let ledger = leaf_ledger(&spec, &rows, &computed).unwrap();
        let at = |src: &str| ledger.get(src).map(String::as_str);
        // 120 + 130 is not 251: the format's one place, so no width part
        assert_eq!(
            (at("fact:a.w"), at("fact:ab.w"), at("fact:ab.n")),
            (None, None, Some("250.8"))
        );
        // 777 + 211 is not 987: the picture's group keeps its place too
        assert_eq!(
            (at("fact:top.p"), at("fact:rest.p"), at("fact:all.p")),
            (None, None, None)
        );
        assert_eq!(
            recheck(&ledger, &spec, &rows, &computed),
            Vec::<String>::new()
        );
        let mut whole = ledger.clone();
        whole.insert("fact:ab.w".into(), "251".into());
        assert_eq!(
            recheck(&whole, &spec, &rows, &computed),
            ["fact:ab.w: ab has no width part"]
        );
        // parts that add up print whole
        let (spec, rows) = spec_of(120.2, 130.2);
        let computed = compute(&spec, &rows).unwrap();
        let ledger = leaf_ledger(&spec, &rows, &computed).unwrap();
        let at = |src: &str| ledger.get(src).map(String::as_str);
        assert_eq!(
            (at("fact:a.w"), at("fact:b.w"), at("fact:ab.wu")),
            (Some("120"), Some("130"), Some("250 吨"))
        );
        assert_eq!(
            recheck(&ledger, &spec, &rows, &computed),
            Vec::<String>::new()
        );
    }

    /// A family's members are parts too (adds_up): members over A and B of 120.4 and 130.4 beside a value over both, 250.8,
    /// keep their place; 120.2 and 130.2 print whole. An aggregate row is no sum of the members: a single code's total (an
    /// EU27_2020 row of 251.0 beside 120.4 and 130.4) is not held to them, so that group prints whole (120, 130, 251).
    #[test]
    fn a_family_s_members_are_parts_and_an_aggregate_row_is_no_sum() {
        let row = |code: &str, v: f64| Row {
            src: format!("series:t/{code}:2024:OBS_VALUE"),
            table: "t".into(),
            dims: BTreeMap::from([("s".to_string(), code.to_string())]),
            time: "2024".into(),
            value: v,
        };
        let g = json!({"id": "g1", "big": false});
        let spec_of = |total: Value| Spec {
            facts: vec![
                (
                    "fam".to_string(),
                    json!({"op": "value", "table": "t", "time": "2024", "fmt": "v1", "each": "s",
                           "filter": {"s": ["A", "B"]}, "group": g}),
                ),
                (
                    "tot".to_string(),
                    json!({"op": "value", "table": "t", "time": "2024", "fmt": "v1",
                           "filter": {"s": total}, "group": g}),
                ),
            ],
            fmts: json!({"v1": {"scale": 1, "dec": 1, "suffix": " 吨"}, "time": {}}),
            members: None,
            asked_places: None,
            basis: None,
        };
        let run = |a: f64, b: f64, total: Value, eu: f64| {
            let rows = vec![row("A", a), row("B", b), row("EU27_2020", eu)];
            let spec = spec_of(total);
            let computed = compute(&spec, &rows).unwrap();
            let ledger = leaf_ledger(&spec, &rows, &computed).unwrap();
            assert_eq!(
                recheck(&ledger, &spec, &rows, &computed),
                Vec::<String>::new()
            );
            ledger
        };
        let both = json!(["A", "B"]);
        let l = run(120.4, 130.4, both.clone(), 0.0);
        assert_eq!((l.get("fact:fam.A.w"), l.get("fact:tot.w")), (None, None));
        let l = run(120.2, 130.2, both, 0.0);
        assert_eq!(
            (
                l.get("fact:fam.A.w").map(String::as_str),
                l.get("fact:tot.wu").map(String::as_str)
            ),
            (Some("120"), Some("250 吨"))
        );
        let l = run(120.4, 130.4, json!("EU27_2020"), 251.0);
        assert_eq!(
            (
                l.get("fact:fam.A.w").map(String::as_str),
                l.get("fact:fam.B.w").map(String::as_str),
                l.get("fact:tot.w").map(String::as_str)
            ),
            (Some("120"), Some("130"), Some("251"))
        );
    }

    /// GB/T 15835-2011 5.3: a unit of words, or none, takes wan (10^4) and yi (10^8); a percent, percentage points, signs or a unit with a
    /// magnitude of its own takes none, but for a unit whose qian (1000) is an SI prefix.
    #[test]
    fn big_units_go_before_a_units_words() {
        assert_eq!(big_suffix(" 吉瓦时", "万").as_deref(), Some(" 万吉瓦时"));
        assert_eq!(big_suffix(" 吉瓦时", "亿").as_deref(), Some(" 亿吉瓦时"));
        assert_eq!(big_suffix("", "万").as_deref(), Some(" 万"));
        assert_eq!(big_suffix(" 千瓦时", "亿").as_deref(), Some(" 亿千瓦时"));
        for end in [
            "%",
            " 个百分点",
            " 千吨油当量",
            " 百万立方米",
            " 万人",
            " 亿美元",
            " /",
        ] {
            assert_eq!(big_suffix(end, "万"), None, "{end}");
        }
        // the larger unit is tried first, each from three significant digits
        assert_eq!(
            BIG_UNITS.map(|u| (u.0, u.2, u.3)),
            [("亿", 1e8, 2), ("万", 1e5, 1)]
        );
    }

    /// 12-04: the up-and-down scene of two places, as findings.scene_columns builds it: the US falling from 15.0 (2015) to
    /// 13.6 (2023), China rising from 5.0 to 9.3; `us1`, `cn1` the last values, `us_ch`, `cn_ch` the changes (later minus
    /// earlier). Counted by hand at max 7: the step is 13.6 / 7; the US 7 levels, moved 1.4 / step = 0.72, so 1; China 9.3 /
    /// step = 4.79, so 5, moved 4.3 / step = 2.21, so 2.
    fn scene_page(cn_last: f64, us_last: f64) -> (Spec, Vec<Row>) {
        let row = |geo: &str, time: &str, v: f64| Row {
            src: format!("series:t/A.{geo}:{time}:OBS_VALUE"),
            table: "t".into(),
            dims: BTreeMap::from([("geo".to_string(), geo.to_string())]),
            time: time.into(),
            value: v,
        };
        let rows = vec![
            row("US", "2015", 15.0),
            row("US", "2023", us_last),
            row("CN", "2015", 5.0),
            row("CN", "2023", cn_last),
        ];
        let value = |geo: &str, time: &str| json!({"op": "value", "table": "t", "filter": {"geo": geo}, "time": time, "fmt": "x"});
        let facts = vec![
            ("us0".to_string(), value("US", "2015")),
            ("us1".to_string(), value("US", "2023")),
            ("cn0".to_string(), value("CN", "2015")),
            ("cn1".to_string(), value("CN", "2023")),
            (
                "us_ch".to_string(),
                json!({"op": "minus", "a": "us1", "b": "us0", "fmt": "x"}),
            ),
            (
                "cn_ch".to_string(),
                json!({"op": "minus", "a": "cn1", "b": "cn0", "fmt": "x"}),
            ),
        ];
        let spec = Spec {
            facts,
            fmts: json!({}),
            members: None,
            asked_places: None,
            basis: None,
        };
        (spec, rows)
    }

    /// The picture subjects of a page's sections (knobs.spec.sections[i].picture.subject), each with the words its lines open with.
    fn scene_subjects(sections: &Value) -> Vec<(String, &Value)> {
        sections
            .as_array()
            .into_iter()
            .flatten()
            .enumerate()
            .filter(|(_, s)| s["picture"]["subject"].is_object())
            .map(|(i, s)| {
                let at = format!(
                    "picture of section {}",
                    s["id"]
                        .as_str()
                        .map_or_else(|| i.to_string(), str::to_string)
                );
                (at, &s["picture"]["subject"])
            })
            .collect()
    }

    /// A page's knobs whose lead section asks for this picture subject and whose opening picture was drawn counting the same
    /// (knobs.drawn.illus_hero, as next_visual drawn_record keeps it; `counted` the subject itself, its counted parts read).
    fn one_section(sub: Value) -> Value {
        json!({"spec": {"sections": [{"id": "lead", "title": "t", "picture": {"subject": sub}}]},
            "drawn": {"illus_hero": {"scene": "event_up_down/plant", "counted": sub, "asked": sub}}})
    }

    /// The scene subject scene_page's rows give, its columns as findings.scene_columns counts them.
    fn scene_subject() -> Value {
        json!({"look": "scene", "template": "event_up_down", "lit": ["CN"], "others": ["US"], "direction": "up",
            "columns": {"max": 7, "sides": [
                {"code": "US", "end": "fact:us1", "change": "fact:us_ch", "levels": 7, "moved": 1},
                {"code": "CN", "end": "fact:cn1", "change": "fact:cn_ch", "levels": 5, "moved": 2}]}})
    }

    /// 12-04: the subjects the opening is drawn from, as four stand-in runs of the day hold them (q1, q3 the lead chart; q4,
    /// q6 the up-and-down scene; copied from their request.json knobs.spec.sections). scene_subjects finds each, and none asks
    /// for counted units (no `columns`, no `declared`: measured when the fixture was made), so a page with no drawn record
    /// and whose page holds no opening picture is not read, a drawn record that counts nothing ({}) asked with that subject
    /// passes for each, and the same page holding an opening picture (data-layer="illus_hero") with no record is refused. The
    /// drawn records are written by this test, not captured; a real one is owed after the compile (works/factgap-1204.md).
    #[test]
    fn scene_recheck_finds_the_picture_subjects_of_real_pages() {
        let fixture: Value =
            serde_json::from_str(include_str!("../scripts/fixtures/scene_sections_1204.json"))
                .unwrap();
        let (spec, rows) = scene_page(9.3, 13.6);
        for q in ["q1", "q3", "q4", "q6"] {
            let subjects = scene_subjects(&fixture[q]);
            assert!(!subjects.is_empty(), "{q}: no picture subject found");
            assert!(
                subjects.iter().all(|(_, s)| s["look"] == "scene"
                    && s["columns"].is_null()
                    && s["declared"].is_null()),
                "{q}"
            );
            let mut page = json!({"spec": {"sections": fixture[q].clone()}});
            assert_eq!(
                scene_recheck("<g data-layer=\"rank\"></g>", &page, &spec, &rows),
                Vec::<String>::new(),
                "{q}"
            );
            assert_eq!(
                scene_recheck("<g data-layer=\"illus_hero\"></g>", &page, &spec, &rows),
                ["the opening picture: the page holds one (data-layer=\"illus_hero\") and no record of what it counts (knobs.drawn.illus_hero)"],
                "{q}"
            );
            let scene = subjects[0].1["template"]
                .as_str()
                .unwrap_or_default()
                .to_string();
            page["drawn"] =
                json!({"illus_hero": {"scene": scene, "counted": {}, "asked": subjects[0].1}});
            assert_eq!(
                scene_recheck("<g data-layer=\"illus_hero\"></g>", &page, &spec, &rows),
                Vec::<String>::new(),
                "{q}"
            );
        }
    }

    /// 12-04, on SYNTHETIC records (scripts/fixtures/scene_drawn_1204_synthetic.json: hand-written before a compiled run wrote
    /// knobs.drawn; to be replaced by captured ones): scene_recheck reads what the drawn picture counts, not what was asked.
    /// Its columns as the rows give them pass and one level off is refused; a drawn picture with no `counted`, an up-and-down
    /// scene drawn for columns that counts none, and a tally drawn for declared units that counts none are refused; a tally
    /// counted right passes and one counted wrong is refused; a name row standing in for the scene counts nothing and passes,
    /// and a page with no record whose html holds no opening picture is not read, wrong columns asked or not.
    #[test]
    fn scene_recheck_reads_the_drawn_record() {
        let fx: Value = serde_json::from_str(include_str!(
            "../scripts/fixtures/scene_drawn_1204_synthetic.json"
        ))
        .unwrap();
        assert!(fx["_synthetic"]
            .as_str()
            .is_some_and(|n| n.starts_with("SYNTHETIC")));
        let (spec, rows) = scene_page(9.3, 13.6);
        let at = "the opening picture";
        let run = |case: &str| scene_recheck("", &fx[case], &spec, &rows);
        assert_eq!(run("columns_counted"), Vec::<String>::new());
        assert_eq!(
            run("columns_bent"),
            [format!("{at}: column CN draws 6 levels, the rows give 5 (over the larger last value, times 7)")]
        );
        assert_eq!(run("no_record"), Vec::<String>::new());
        assert_eq!(
            run("no_counted"),
            [format!(
                "{at}: it was drawn and says nothing of what it counts (no counted)"
            )]
        );
        assert_eq!(
            run("columns_uncounted"),
            [format!("{at}: drawn as event_up_down/plant for a subject with columns, it counts no columns")]
        );
        assert_eq!(run("name_row_fallback"), Vec::<String>::new());
        assert_eq!(
            run("tally_uncounted"),
            [format!(
                "{at}: drawn for a subject that declares its lit units, it counts none"
            )]
        );
        assert_eq!(run("tally_counted"), Vec::<String>::new());
        // the subject is the one the picture was asked with (the record's `asked`, next_run's first titled section), not the
        // first section: a page whose untitled first section holds a tally that declares units, its titled lead the scene
        // drawn, passes; asked with that tally, the same page is refused
        assert_eq!(run("untitled_first"), Vec::<String>::new());
        assert_eq!(
            run("untitled_first_tally_asked"),
            [format!(
                "{at}: drawn for a subject that declares its lit units, it counts none"
            )]
        );
        assert_eq!(
            run("tally_miscounted"),
            [format!(
                "{at}: declared count 4 is not the 3 the units give"
            )]
        );
    }

    /// 12-04: the scene's column levels are recomputed from the rows through the facts each side names, never read off the
    /// drawn record (before, no check of layer 1 read what the picture counts, so each record below passed). A level or a
    /// moved count that is not the rows', an end fact of another place, a change that is no minus of the end and an earlier
    /// value, the sides out of their order, a row that moves under the subject, and a falling side that rose are each refused.
    #[test]
    fn scene_recheck_refuses_columns_that_do_not_recompute() {
        let (spec, rows) = scene_page(9.3, 13.6);
        let at = "the opening picture";
        // positive control: the columns as findings.scene_columns counts them
        assert_eq!(
            scene_recheck("", &one_section(scene_subject()), &spec, &rows),
            Vec::<String>::new()
        );
        let bent = |side: usize, field: &str, v: Value| {
            let mut sub = scene_subject();
            sub["columns"]["sides"][side][field] = v;
            scene_recheck("", &one_section(sub), &spec, &rows)
        };
        assert_eq!(
            bent(1, "levels", json!(6)),
            [format!("{at}: column CN draws 6 levels, the rows give 5 (over the larger last value, times 7)")]
        );
        assert_eq!(
            bent(0, "moved", json!(2)),
            [format!("{at}: column US draws 2 moved, the rows give 1 (over the larger last value, times 7)")]
        );
        assert_eq!(
            bent(1, "end", json!("fact:us1")),
            [format!("{at}: column CN: end fact:us1 is no value of CN")]
        );
        assert_eq!(
            bent(1, "change", json!("fact:us_ch")),
            [format!("{at}: column CN: change fact:us_ch is no minus of fact:cn1 and an earlier value of CN")]
        );
        // the end the earlier value: the change's other side is no earlier value
        assert_eq!(
            bent(1, "end", json!("fact:cn0")),
            [format!("{at}: column CN: change fact:cn_ch is no minus of fact:cn0 and an earlier value of CN")]
        );
        // the sides out of their order (the falling other first, then the rising lit)
        let mut swapped = scene_subject();
        let sides = swapped["columns"]["sides"].as_array_mut().unwrap();
        sides.swap(0, 1);
        let off = scene_recheck("", &one_section(swapped), &spec, &rows);
        assert_eq!(off.len(), 2, "{off:?}");
        assert!(
            off[0].contains("stands where the falling other (US) is owed"),
            "{off:?}"
        );
        // a row moves under the same subject: China 12.0 is 6 levels and moved 7.0 / step = 3.6, so 4
        let (spec_moved, rows_moved) = scene_page(12.0, 13.6);
        assert_eq!(
            scene_recheck("", &one_section(scene_subject()), &spec_moved, &rows_moved),
            [
                format!("{at}: column CN draws 5 levels, the rows give 6 (over the larger last value, times 7)"),
                format!("{at}: column CN draws 2 moved, the rows give 4 (over the larger last value, times 7)"),
            ]
        );
        // the falling side rose (15.0 to 16.0): no falling column
        let (spec_rose, rows_rose) = scene_page(9.3, 16.0);
        let off = scene_recheck("", &one_section(scene_subject()), &spec_rose, &rows_rose);
        assert_eq!(
            off,
            [format!("{at}: column US: the rows give a last value of 16 and a change of 1, not a falling column above 0")]
        );
        // a max past the scene's most levels
        let off = scene_recheck(
            "",
            &one_section({
                let mut s = scene_subject();
                s["columns"]["max"] = json!(13);
                s
            }),
            &spec,
            &rows,
        );
        assert_eq!(off.len(), 1, "{off:?}");
    }

    /// 12-04: a picture's lit k of n is counted again here by the child's rules, so the page passes on layer 1's count, not on
    /// the child's: a tally's declared count or total, a member's flag, a cut inside a tie, a series' count from its split
    /// year, each group's count, and a proportion's K (half to even: 0.15 of 30 is 4, not 5) are each refused when they do not
    /// hold, and pass when they do.
    #[test]
    fn scene_recheck_recounts_the_lit_units() {
        let (spec, rows) = scene_page(9.3, 13.6);
        let at = "the opening picture";
        let check = |sub: Value| scene_recheck("", &one_section(sub), &spec, &rows);
        let members = json!([{"code": "A", "value": 1.0}, {"code": "B", "value": 2.0}, {"code": "C", "value": 3.0},
            {"code": "D", "value": 4.0}, {"code": "E", "value": 5.0}]);
        let tally = |count: u64, total: u64| {
            json!({"look": "etch", "members": members, "rule": {"op": "ge", "ref": 3.0},
                "declared": {"count": count, "total": total}})
        };
        assert_eq!(check(tally(3, 5)), Vec::<String>::new());
        assert_eq!(
            check(tally(4, 5)),
            [format!(
                "{at}: declared count 4 is not the 3 the units give"
            )]
        );
        assert_eq!(
            check(tally(3, 4)),
            [format!(
                "{at}: declared total 4 is not the 5 the units give"
            )]
        );
        // a member's own flag that is not the rule's
        let mut flagged = tally(3, 5);
        flagged["members"][2]["flag"] = json!(false);
        assert_eq!(
            check(flagged),
            [format!("{at}: the flag of C is not the one the rule gives")]
        );
        // the k highest: one lit; a cut inside a tie reads no count
        let top = |ms: Value| json!({"members": ms, "rule": {"op": "top", "k": 1}, "declared": {"count": 1, "total": 5}});
        assert_eq!(check(top(members.clone())), Vec::<String>::new());
        let mut tied = members.clone();
        tied[3]["value"] = json!(5.0);
        assert_eq!(
            check(top(tied)),
            [format!("{at}: the rule's cut falls inside a tie")]
        );
        // a series lit from its split year on: 2018, 2019, 2020 of six years
        let years: Vec<Value> = (2015..=2020)
            .map(|t| json!({"t": t, "value": 1.0}))
            .collect();
        let series = |count: u64| json!({"series": years, "split": 2018, "declared": {"count": count, "total": 6}});
        assert_eq!(check(series(3)), Vec::<String>::new());
        assert_eq!(
            check(series(4)),
            [format!(
                "{at}: declared count 4 is not the 3 the units give"
            )]
        );
        // two groups under one rule (below 3): g1 lights 2 of 3, g2 1 of 2
        let groups = |g2: u64| {
            json!({"groups": [
                {"key": "g1", "members": [{"code": "A", "value": 1.0}, {"code": "B", "value": 2.0}, {"code": "C", "value": 5.0}]},
                {"key": "g2", "members": [{"code": "D", "value": 4.0}, {"code": "E", "value": 1.0}]}],
                "rule": {"op": "lt", "ref": 3.0},
                "declared": {"groups": {"g1": {"count": 2, "total": 3}, "g2": {"count": g2, "total": 2}}}})
        };
        assert_eq!(check(groups(1)), Vec::<String>::new());
        assert_eq!(
            check(groups(2)),
            [format!(
                "{at}, group g2: declared count 2 is not the 1 the units give"
            )]
        );
        // a proportion: 0.284 of 30 is 8.52, so 9; 0.15 of 30 is 4.5, half to even 4
        let share = |share: f64, count: u64| json!({"look": "etch", "proportion": {"share": share, "figures": 30, "declared": {"count": count, "total": 30}}});
        assert_eq!(check(share(0.284, 9)), Vec::<String>::new());
        assert_eq!(
            check(share(0.284, 8)),
            [format!(
                "{at}: declared count 8 is not the 9 the units give"
            )]
        );
        assert_eq!(check(share(0.15, 4)), Vec::<String>::new());
        assert_eq!(
            check(share(0.15, 5)),
            [format!(
                "{at}: declared count 5 is not the 4 the units give"
            )]
        );
        assert_eq!(
            check(json!({"proportion": {"share": 0.284, "figures": 30, "declared": {"count": 9}}})),
            [format!(
                "{at}: a proportion needs its declared count and total"
            )]
        );
    }

    /// A threshold page's spec (next_run threshold_answered writes it): the request constant `thr` read from `question`
    /// at `at` as `span` (value `value`), N past it by `cmp` over `ranked`, M of `asked` with a row; the table in US
    /// dollars at scale 1.
    fn threshold_spec(
        question: &str,
        span: &str,
        value: &str,
        cmp: &str,
        ranked: &[&str],
        asked: &[&str],
    ) -> Spec {
        let at = question
            .char_indices()
            .position(|(i, _)| question[i..].starts_with(span))
            .unwrap_or(0);
        Spec {
            facts: vec![
                (
                    "thr".into(),
                    json!({"op": "request_const", "question": question, "at": at, "span": span, "value": value, "fmt": "usd"}),
                ),
                (
                    "thr_n".into(),
                    json!({"op": "count_past", "table": "t", "time": "2024", "by": "geo", "filter": {"geo": ranked},
                        "thr": "thr", "cmp": cmp, "fmt": "n"}),
                ),
                (
                    "thr_m".into(),
                    json!({"op": "count_have", "table": "t", "time": "2024", "by": "geo", "filter": {"geo": ranked},
                        "codes": asked, "fmt": "n"}),
                ),
            ],
            fmts: json!({"usd": {"scale": 1, "dec": 2, "suffix": " 美元"}, "time": {}}),
            members: None,
            asked_places: None,
            basis: None,
        }
    }

    fn threshold_rows(values: &[(&str, f64)]) -> Vec<Row> {
        values
            .iter()
            .map(|(g, v)| row("t", g, "2024", *v))
            .collect()
    }

    const THR_Q: &str = "2024 年东盟哪些国家的人均 GDP 超过 10,000 美元？";

    /// The rule a question's number is read by (question_number): Arabic digits, a comma only between groups of three, one
    /// point, then wan (10^4) (10^4) or yi (10^8) (10^8) with or without a space; or (12-07) a whole number in Chinese numerals
    /// (question_zh_number), one-wan 10000; Arabic digits mixed with Chinese ones other than wan (10^4) and yi (10^8) are none.
    #[test]
    fn a_question_number_is_read_by_its_rule() {
        for (span, want) in [
            ("10,000", Some("10000")),
            ("10000", Some("10000")),
            ("1万", Some("10000")),
            ("1 万", Some("10000")),
            ("1.5万", Some("15000")),
            ("1.5亿", Some("150000000")),
            ("2.345万", Some("23450")),
            ("3亿", Some("300000000")),
            ("0.25", Some("0.25")),
            ("12,345.60", Some("12345.6")),
            ("1,0", None),
            ("10,0000", None),
            (",100", None),
            ("1.", None),
            ("一万", Some("10000")),
            ("1万万", None),
            ("1万五千", None),
            ("5千", None),
            ("一万5", None),
            ("", None),
        ] {
            assert_eq!(question_number(span).as_deref(), want, "{span:?}");
        }
    }

    /// The grammar of a number in Chinese numerals (question_zh_number): digits with their place words, groups of wan (10^4) and
    /// yi (10^8), ling (zero) for skipped places, liang (2) only before bai (100) qian (1000) wan (10^4) yi (10^8), shi (10) bare only first, one shortening of a last digit; anything
    /// malformed or that may read two ways is none.
    #[test]
    fn a_number_in_chinese_numerals_is_read_by_its_grammar() {
        for (span, want) in [
            ("一万", 10_000),
            ("两万五千", 25_000),
            ("三千", 3_000),
            ("十万", 100_000),
            ("一百五十", 150),
            ("十", 10),
            ("十五", 15),
            ("一十五", 15),
            ("二十", 20),
            ("一百一十", 110),
            ("一千零五", 1_005),
            ("一千零五十", 1_050),
            ("一万零五百", 10_500),
            ("十万零五", 100_005),
            ("三十万五千", 305_000),
            ("三十万零五千", 305_000),
            ("三十万零五百", 300_500),
            ("十五万", 150_000),
            ("一百万", 1_000_000),
            ("一百零五万", 1_050_000),
            ("一千万", 10_000_000),
            ("一亿", 100_000_000),
            ("十亿", 1_000_000_000),
            ("一亿五千万", 150_000_000),
            ("一亿零五千万", 150_000_000),
            ("一亿零五万", 100_050_000),
            ("一亿零三千", 100_003_000),
            ("两千", 2_000),
            ("两百", 200),
            ("两亿", 200_000_000),
            ("一千两百", 1_200),
            ("九千九百九十九亿", 999_900_000_000),
            // the shortening: a last digit counts in the place one lower
            ("一百五", 150),
            ("一千五", 1_500),
            ("一万五", 15_000),
            ("两万五", 25_000),
            ("一万五千五", 15_500),
            ("十五万五", 155_000),
            ("一亿五", 150_000_000),
        ] {
            assert_eq!(question_zh_number(span), Some(want), "{span:?}");
            assert_eq!(question_number(span), Some(want.to_string()), "{span:?}");
        }
        for span in [
            "一",
            "五",
            "两",
            "零",
            "万",
            "亿",
            "百",
            "千",
            "百万",
            "千万",
            "万万",
            "一万万",
            "一万亿",
            "亿万",
            "十十",
            "一百一百",
            "五五",
            "两三万",
            "三四千",
            "两十",
            "一百两",
            "一万两",
            "一千零五百",
            "一万五百",
            "一亿三千",
            "一万十",
            "一百十",
            "零五",
            "一万零",
            "一千零零五",
            "十万五",
            "一百万五",
            "一万零五百零",
            "二〇二四",
            "一点五万",
        ] {
            assert_eq!(question_zh_number(span), None, "{span:?}");
            assert_eq!(question_number(span), None, "{span:?}");
        }
    }

    /// A question's number stands alone (question_number_alone): the whole run of digits, no approximate before or after
    /// it. Each vague form below is refused, with the span placed on the number's own characters; "and above" word after one-wan is a
    /// comparison, not a part of the number, which stands.
    #[test]
    fn a_vague_or_partial_question_number_is_no_threshold() {
        let alone = |q: &str, span: &str| {
            let chars: Vec<char> = q.chars().collect();
            let at = q
                .char_indices()
                .position(|(i, _)| q[i..].starts_with(span))
                .unwrap();
            question_number_alone(&chars, at, span.chars().count())
        };
        for (q, span) in [
            ("人均GDP一万多美元的国家有哪些？", "一万"),
            ("人均GDP上万美元的国家有哪些？", "万"),
            ("人均GDP数万美元的国家有哪些？", "万"),
            ("人口数十万的国家有哪些？", "十万"),
            ("人均GDP近万美元的国家有哪些？", "万"),
            ("人均GDP近一万美元的国家有哪些？", "一万"),
            ("人均GDP万余美元的国家有哪些？", "万"),
            ("人均GDP一万余美元的国家有哪些？", "一万"),
            ("人均GDP几万美元的国家有哪些？", "万"),
            ("人均GDP几十万美元的国家有哪些？", "十万"),
            ("人均GDP约一万美元的国家有哪些？", "一万"),
            ("人均GDP大约一万美元的国家有哪些？", "一万"),
            ("人均GDP大约 1 万美元的国家有哪些？", "1 万"),
            ("人均GDP一万左右的国家有哪些？", "一万"),
            ("人均GDP一万美元左右的国家有哪些？", "一万"),
            ("人均GDP一万上下的国家有哪些？", "一万"),
            ("人均GDP一万出头的国家有哪些？", "一万"),
            ("人均GDP 1万多美元的国家有哪些？", "1万"),
            ("占比超过百分之五十的国家有哪些？", "五十"),
            ("占比超过十分之一的国家有哪些？", "十"),
            // a part of a longer number
            ("人均GDP超过一万五千美元的国家有哪些？", "一万"),
            ("人均GDP超过一万五千美元的国家有哪些？", "五千"),
            ("人均GDP超过15000美元的国家有哪些？", "1"),
            ("人均GDP超过15000美元的国家有哪些？", "5000"),
            ("人均GDP超过 1 万美元的国家有哪些？", "1"),
            ("人均GDP超过 10,000 美元的国家有哪些？", "000"),
            ("人均GDP超过 1.5 万美元的国家有哪些？", "5 万"),
            ("人均GDP超过1万五千美元的国家有哪些？", "1万"),
            ("人均GDP超过一点五万美元的国家有哪些？", "五万"),
        ] {
            assert!(!alone(q, span), "{q} {span:?}");
        }
        for (q, span) in [
            (SM6_Q, "一万"),
            ("人均GDP在一万美元以上的东盟国家有哪些？", "一万"),
            ("人均GDP在一万以上的东盟国家有哪些？", "一万"),
            ("人均GDP超过两万五千美元的国家有哪些？", "两万五千"),
            (THR_Q, "10,000"),
            ("人均 GDP 在 1.5 万美元以上的东盟国家有哪些？", "1.5 万"),
            ("欧盟哪些国家失业率低于 5% ？", "5"),
            ("12345", "12345"),
        ] {
            assert!(alone(q, span), "{q} {span:?}");
        }
    }

    /// A request constant prints as the question writes it: its bare number (`.n`) the span character for character, its
    /// text the span and the table's unit, its plain number (`.v`) the span's value in digits; it reads the question, no row,
    /// and recheck recomputes all three from the question (Arabic digits, and the wan (10^4) rule: 1wan (10^4) prints 1wan (10^4), .v 10000).
    #[test]
    fn a_request_constant_prints_as_the_question_writes_it() {
        let rows = threshold_rows(&[("SG", 90000.0), ("MY", 12000.0), ("TH", 7000.0)]);
        for (q, span, n_text, text, plain) in [
            (THR_Q, "10,000", "10,000", "10,000 美元", "10000"),
            (
                "东盟哪些国家人均 GDP 超过 1万美元？",
                "1万",
                "1万",
                "1万 美元",
                "10000",
            ),
        ] {
            let s = threshold_spec(
                q,
                span,
                plain,
                "gt",
                &["SG", "MY", "TH"],
                &["SG", "MY", "TH"],
            );
            let facts = compute(&s, &rows).unwrap();
            let thr = facts.iter().find(|f| f.key == "thr").unwrap();
            assert_eq!(thr.v, 10000.0, "{q}");
            assert_eq!(thr.reads, vec![format!("{QUESTION_SRC}{span}")], "{q}");
            let ledger = leaf_ledger(&s, &rows, &facts).unwrap();
            assert_eq!(ledger["fact:thr.n"], n_text, "{q}");
            assert_eq!(ledger["fact:thr"], text, "{q}");
            assert_eq!(ledger["fact:thr.v"], plain, "{q}");
            assert_eq!(ledger["fact:thr_n.n"], "2", "{q}");
            assert_eq!(
                recheck(&ledger, &s, &rows, &facts),
                Vec::<String>::new(),
                "{q}"
            );
        }
    }

    /// A request constant that is not the question's own words refuses: a span the question does not write at its place, a
    /// value that is not the span's number, a unit that is not the table's; and a ledger whose threshold prints otherwise
    /// than the question writes it (10000 for 10,000), or whose plain number differs, is caught by recheck.
    #[test]
    fn a_request_constant_not_the_questions_words_refuses() {
        let rows = threshold_rows(&[("SG", 90000.0), ("MY", 12000.0), ("TH", 7000.0)]);
        let all = ["SG", "MY", "TH"];
        let mut s = threshold_spec(THR_Q, "10,000", "10000", "gt", &all, &all);
        s.facts[0].1["at"] = json!(3);
        assert!(compute(&s, &rows).unwrap_err().contains("does not write"));
        let s = threshold_spec(THR_Q, "10,000", "10001", "gt", &all, &all);
        assert!(compute(&s, &rows)
            .unwrap_err()
            .contains("not the number the question writes"));
        let s = threshold_spec(
            "东盟哪些国家人均 GDP 超过 10,000 欧元？",
            "10,000",
            "10000",
            "gt",
            &all,
            &all,
        );
        assert!(compute(&s, &rows)
            .unwrap_err()
            .contains("not the table's unit"));
        let s = threshold_spec(THR_Q, "10,000", "10000", "gt", &all, &all);
        let facts = compute(&s, &rows).unwrap();
        let ledger = leaf_ledger(&s, &rows, &facts).unwrap();
        for (src, bent) in [
            ("fact:thr.n", "10000"),
            ("fact:thr", "10,000.00 美元"),
            ("fact:thr.v", "10000.0"),
        ] {
            let mut l = ledger.clone();
            l.insert(src.into(), bent.into());
            let off = recheck(&l, &s, &rows, &facts);
            assert!(
                off.len() == 1 && off[0].starts_with(&format!("{src} prints")),
                "{src}: {off:?}"
            );
        }
    }

    /// N and M are recounted from the rows: a ledger that prints another N or M than the rows give is refused by recheck;
    /// an asked member with no row is not counted in M (and is no member past the line); nobody past the line is N 0; a
    /// value on the line is past it only for ge and le.
    #[test]
    fn the_threshold_counts_are_recounted_from_the_rows() {
        let rows = threshold_rows(&[
            ("SG", 90000.0),
            ("MY", 10000.0),
            ("TH", 7000.0),
            ("VN", 4300.0),
        ]);
        let drawn = ["SG", "MY", "TH", "VN"];
        let asked = ["SG", "MY", "TH", "VN", "MM"];
        let count = |cmp: &str, value: &str, span: &str| {
            let q = THR_Q.replace("10,000", span);
            let s = threshold_spec(&q, span, value, cmp, &drawn, &asked);
            let facts = compute(&s, &rows).unwrap();
            let get = |k: &str| facts.iter().find(|f| f.key == k).unwrap().clone();
            (s, facts.clone(), get("thr_n"), get("thr_m"))
        };
        // ties on the line: MY holds exactly 10,000
        for (cmp, want) in [
            ("gt", vec!["SG"]),
            ("ge", vec!["MY", "SG"]),
            ("lt", vec!["TH", "VN"]),
            ("le", vec!["MY", "TH", "VN"]),
        ] {
            let (_, _, n, m) = count(cmp, "10000", "10,000");
            assert_eq!(n.who, want, "{cmp}");
            assert_eq!(n.v, want.len() as f64, "{cmp}");
            // the missing member (MM, asked, no row) is not one of M
            assert_eq!(m.v, 4.0, "{cmp}");
            assert_eq!(m.who, vec!["MY", "SG", "TH", "VN"], "{cmp}");
        }
        // nobody past the line
        let (s, facts, n, _) = count("gt", "200000", "200,000");
        assert_eq!((n.v, n.who.len()), (0.0, 0));
        let ledger = leaf_ledger(&s, &rows, &facts).unwrap();
        assert_eq!(ledger["fact:thr_n.n"], "0");
        assert_eq!(ledger["fact:thr_m.n"], "4");
        // a page printing its own count in place of the rows' refuses
        let (s, facts, _, _) = count("gt", "10000", "10,000");
        let ledger = leaf_ledger(&s, &rows, &facts).unwrap();
        for (src, bent) in [
            ("fact:thr_n.n", "2"),
            ("fact:thr_n", "2"),
            ("fact:thr_m.n", "5"),
        ] {
            let mut l = ledger.clone();
            l.insert(src.into(), bent.into());
            let off = recheck(&l, &s, &rows, &facts);
            assert!(
                off.len() == 1 && off[0].starts_with(&format!("{src} prints")),
                "{src}: {off:?}"
            );
        }
        // a count against a fact that is no request constant refuses
        let (mut s, _, _, _) = count("gt", "10000", "10,000");
        s.facts[1].1["thr"] = json!("thr_m");
        assert!(compute(&s, &rows)
            .unwrap_err()
            .contains("no request constant"));
    }

    /// The unit a question writes after its number fits the table's unit only as the table writes it (no conversion): the
    /// same unit, at most its prefix; none written over a unit that opens with no magnitude word; a page printing at wan (10^4) or
    /// yi (10^8) compares the unit after that word.
    #[test]
    fn a_question_unit_fits_only_the_tables_own() {
        let chars: Vec<char> = "超过 10,000 美元/人的国家有哪些".chars().collect();
        assert_eq!(question_unit_after(&chars, 9), "美元/人");
        let chars: Vec<char> = "失业率高于 10% 的国家有哪些".chars().collect();
        assert_eq!(question_unit_after(&chars, 8), "%");
        let chars: Vec<char> = "超过 10000 的有哪些".chars().collect();
        assert_eq!(question_unit_after(&chars, 8), "");
        assert!(question_unit_fits("美元", " 美元", 1.0));
        assert!(question_unit_fits("美元", " 美元/人", 1.0));
        assert!(question_unit_fits("%", "%", 1.0));
        assert!(question_unit_fits("", " 美元", 1.0));
        assert!(question_unit_fits("美元", " 亿美元", 1e-8));
        assert!(!question_unit_fits("欧元", " 美元", 1.0));
        assert!(!question_unit_fits("", " 千吨", 1.0));
        assert!(question_unit_fits("", " 千克", 1.0));
        assert!(!question_unit_fits("美元", " 美元", 1e-3));
    }

    /// The sm6 question as the ladder asks it (ASEAN members with GDP per head above ten thousand US dollars), character
    /// for character the question text of the 12-07 stand-in run (compared by hand, 12-07).
    const SM6_Q: &str = "东盟国家中，哪些国家的人均GDP超过一万美元？";

    /// Open point 2 of the threshold answer (75b3c29e: the unit rule is a prefix match, the sm6 table's suffix unchecked),
    /// pinned on the real table: World Bank NY.GDP.PCAP.CD registers USD_HAB (wb-units.tsv), which a page prints at scale 1
    /// (the unit table has no magnitude row for it) with the number suffix "US dollar"/inhabitant (unit-short-zh.tsv, after a space
    /// as next_run's suffix writes a form holding a letter) and the format key the page input names (shape.fmt, the code in
    /// lower case). A threshold in US dollars, written with or without the per-head part, with wan (10^4), or with no unit, fits it;
    /// another currency, a share, or dollars per something else refuses. The real sm6 wording writes its number in Chinese
    /// numerals (one-wan), which the number rule reads since 12-07 (question_zh_number): a threshold of 10000 whose span is
    /// one-wan as written, in the table's unit, printed one-wan "US dollar"/"person".
    #[test]
    fn a_threshold_in_us_dollars_fits_the_real_gdp_per_head_tables_unit() {
        let unit = crate::l5geo::wb_unit("NY.GDP.PCAP.CD@2").unwrap();
        assert_eq!(unit.code, "USD_HAB");
        assert_eq!(
            crate::next_pack::unit_at_magnitude(&unit.code, 9.0e4),
            (unit.code.clone(), None)
        );
        let short = crate::next_pack::unit_number_suffix(&unit.code).unwrap();
        assert_eq!(short, "美元/人");
        let real = format!(" {short}");
        let fmt = unit.code.to_lowercase();
        let rows = threshold_rows(&[("SG", 90000.0), ("MY", 12000.0), ("TH", 7000.0)]);
        let all = ["SG", "MY", "TH"];
        let spec_in = |q: &str, span: &str, value: &str, suffix: &str| {
            let mut s = threshold_spec(q, span, value, "gt", &all, &all);
            s.facts[0].1["fmt"] = json!(fmt);
            s.fmts = json!({fmt.as_str(): {"scale": 1, "dec": 0, "suffix": suffix}, "time": {}});
            s
        };
        for (q, span, value, text) in [
            (THR_Q, "10,000", "10000", "10,000 美元/人"),
            (
                "东盟哪些国家人均 GDP 超过 10,000 美元/人？",
                "10,000",
                "10000",
                "10,000 美元/人",
            ),
            (
                "东盟哪些国家人均 GDP 超过 1万美元？",
                "1万",
                "10000",
                "1万 美元/人",
            ),
            (
                "东盟哪些国家人均 GDP 超过 10000？",
                "10000",
                "10000",
                "10000 美元/人",
            ),
        ] {
            let s = spec_in(q, span, value, &real);
            let facts = compute(&s, &rows).unwrap_or_else(|e| panic!("{q}: {e}"));
            let ledger = leaf_ledger(&s, &rows, &facts).unwrap();
            assert_eq!(ledger["fact:thr"], text, "{q}");
            assert_eq!(
                recheck(&ledger, &s, &rows, &facts),
                Vec::<String>::new(),
                "{q}"
            );
        }
        // refused: another currency, dollars per something else, a share against the dollar table, dollars against a share
        let pc = crate::next_pack::unit_number_suffix("PC").unwrap();
        for (q, span, suffix) in [
            (
                "东盟哪些国家人均 GDP 超过 10,000 欧元？",
                "10,000",
                real.as_str(),
            ),
            (
                "东盟哪些国家人均 GDP 超过 10,000 人民币？",
                "10,000",
                real.as_str(),
            ),
            (
                "东盟哪些国家人均 GDP 超过 10,000 美元/年？",
                "10,000",
                real.as_str(),
            ),
            ("东盟哪些国家人均 GDP 超过 10%？", "10", real.as_str()),
            (THR_Q, "10,000", pc),
        ] {
            let value = question_number(span).unwrap();
            let s = spec_in(q, span, &value, suffix);
            let e = compute(&s, &rows).unwrap_err();
            assert!(
                e.contains("not the table's unit"),
                "{q} over {suffix:?}: {e}"
            );
        }
        // the real sm6 wording (12-07): one-wan is read by the Chinese numeral rule, its span as written, its value 10000, in
        // the table's unit ("US dollar" is the prefix of "US dollar"/"person"), and the page prints it as written
        let line = crate::answer_plan::level_line(SM6_Q).expect("sm6 asks a level threshold");
        assert_eq!(
            (line.op, line.at, line.span.as_str(), line.value.as_str()),
            ("gt", 18, "一万", "10000")
        );
        assert_eq!(question_number("一万").as_deref(), Some("10000"));
        let s = spec_in(SM6_Q, &line.span, &line.value, &real);
        assert_eq!(s.facts[0].1["at"], json!(line.at));
        let facts = compute(&s, &rows).unwrap();
        let ledger = leaf_ledger(&s, &rows, &facts).unwrap();
        assert_eq!(ledger["fact:thr"], "一万 美元/人");
        assert_eq!(ledger["fact:thr.n"], "一万");
        assert_eq!(ledger["fact:thr.v"], "10000");
        assert_eq!(recheck(&ledger, &s, &rows, &facts), Vec::<String>::new());
        // in another unit than the table's, one-wan refuses as 10,000 does
        let s = spec_in("东盟哪些国家人均GDP超过一万欧元？", "一万", "10000", &real);
        assert!(compute(&s, &rows)
            .unwrap_err()
            .contains("not the table's unit"));
    }

    /// A threshold the question writes in Chinese numerals (one-wan) prints and recounts as one in Arabic digits: `.n` the span
    /// as written, `.v` 10000; N and M recounted from the rows (ties on the line past it only for ge, le); a page printing
    /// another count, another span or another plain number is refused by recheck; a request constant whose span is a part
    /// of the number, an approximate, or a value the program does not compute from the span refuses.
    #[test]
    fn a_threshold_in_chinese_numerals_prints_and_recounts() {
        let rows = threshold_rows(&[
            ("SG", 90000.0),
            ("MY", 10000.0),
            ("TH", 7000.0),
            ("VN", 4300.0),
        ]);
        let drawn = ["SG", "MY", "TH", "VN"];
        let asked = ["SG", "MY", "TH", "VN", "MM"];
        for (cmp, want) in [
            ("gt", vec!["SG"]),
            ("ge", vec!["MY", "SG"]),
            ("lt", vec!["TH", "VN"]),
            ("le", vec!["MY", "TH", "VN"]),
        ] {
            let s = threshold_spec(SM6_Q, "一万", "10000", cmp, &drawn, &asked);
            let facts = compute(&s, &rows).unwrap();
            let get = |k: &str| facts.iter().find(|f| f.key == k).unwrap().clone();
            assert_eq!(get("thr").v, 10000.0, "{cmp}");
            assert_eq!(get("thr").reads, vec![format!("{QUESTION_SRC}一万")]);
            assert_eq!(get("thr_n").who, want, "{cmp}");
            assert_eq!(get("thr_m").v, 4.0, "{cmp}");
            let ledger = leaf_ledger(&s, &rows, &facts).unwrap();
            assert_eq!(ledger["fact:thr.n"], "一万");
            assert_eq!(ledger["fact:thr"], "一万 美元");
            assert_eq!(ledger["fact:thr.v"], "10000");
            assert_eq!(ledger["fact:thr_n.n"], want.len().to_string());
            assert_eq!(
                recheck(&ledger, &s, &rows, &facts),
                Vec::<String>::new(),
                "{cmp}"
            );
            let more = (want.len() + 1).to_string();
            for (src, bent) in [
                ("fact:thr.n", "10,000"),
                ("fact:thr.n", "1万"),
                ("fact:thr", "10,000 美元"),
                ("fact:thr.v", "10000.0"),
                ("fact:thr_n.n", more.as_str()),
                ("fact:thr_m.n", "5"),
            ] {
                let mut l = ledger.clone();
                l.insert(src.into(), bent.into());
                let off = recheck(&l, &s, &rows, &facts);
                assert!(
                    off.len() == 1 && off[0].starts_with(&format!("{src} prints")),
                    "{cmp} {src}: {off:?}"
                );
            }
        }
        let refused = |q: &str, span: &str, value: &str| {
            compute(&threshold_spec(q, span, value, "gt", &drawn, &asked), &rows).unwrap_err()
        };
        // a value typed for the span, not the one the program computes from it
        assert!(refused(SM6_Q, "一万", "1000").contains("not the number the question writes"));
        assert!(refused(SM6_Q, "一万", "10,000").contains("not the number the question writes"));
        // a part of the number or an approximate
        for (q, span) in [
            ("东盟哪些国家人均GDP超过一万五千美元？", "一万"),
            ("东盟哪些国家人均GDP超过一万多美元？", "一万"),
            ("东盟哪些国家人均GDP约一万美元以上？", "一万"),
            ("东盟哪些国家人均GDP超过一万美元左右？", "一万"),
            ("东盟哪些国家人均GDP超过 1 万美元？", "1"),
        ] {
            let value = question_number(span).unwrap();
            assert!(
                refused(q, span, &value).contains("question_number_alone"),
                "{q} {span:?}"
            );
        }
        // a span the question does not write at its place, or no number the rule reads
        let mut s = threshold_spec(SM6_Q, "一万", "10000", "gt", &drawn, &asked);
        s.facts[0].1["at"] = json!(16);
        assert!(compute(&s, &rows).unwrap_err().contains("does not write"));
        let s = threshold_spec(
            "东盟哪些国家人均GDP超过万万美元？",
            "万万",
            "100000000",
            "gt",
            &drawn,
            &asked,
        );
        assert!(compute(&s, &rows)
            .unwrap_err()
            .contains("no number the rule reads"));
    }

    /// The page as a threshold page's leaf prints its head: the headline (h1) and the dek, each fact and name a marked
    /// ledger entry, the words between them the registry's threshold words (shape_registry THRESHOLD_*), no data-cmp.
    fn threshold_head(ledger: &BTreeMap<String, String>, past: &[&str]) -> String {
        let e = |src: &str| format!("<span data-src=\"{src}\">{}</span>", ledger[src]);
        let name = |c: &str| format!("<span data-src=\"name:economy_names:iso2:{c}\">{c}</span>");
        let names: Vec<String> = past.iter().map(|c| name(c)).collect();
        format!(
            "<h1>{}个中{}个超过{}</h1><p class=\"dek\">{}超过{}</p>",
            e("fact:thr_m.n"),
            e("fact:thr_n.n"),
            e("fact:thr"),
            names.join("、"),
            e("fact:thr")
        )
    }

    /// Open point 3 of the threshold answer (75b3c29e: check_relations on a dek like "{name.SG}exceed{thr}" unchecked): the
    /// page's comparison check (next_ledger::check_relations) accepts a threshold page's head, the true dek (SG and MY past
    /// 10,000) and equally one naming TH (7,000, under the line): its words hold no relation word of RELATIONS (exceed is
    /// none) and nothing carries data-cmp, so the check reads neither the headline nor the dek. Their words are held only
    /// by the finding node's threshold_recheck (tree_gen, the dek equal to its declaration over the rows).
    #[test]
    fn check_relations_passes_a_threshold_head_without_judging_it() {
        let rows = threshold_rows(&[("SG", 90000.0), ("MY", 12000.0), ("TH", 7000.0)]);
        let all = ["SG", "MY", "TH"];
        let s = threshold_spec(THR_Q, "10,000", "10000", "gt", &all, &all);
        let facts = compute(&s, &rows).unwrap();
        let ledger = leaf_ledger(&s, &rows, &facts).unwrap();
        assert_eq!(ledger["fact:thr_n.n"], "2");
        for past in [&["SG", "MY"][..], &["TH"][..]] {
            let html = threshold_head(&ledger, past);
            assert_eq!(
                crate::next_ledger::check_relations(&html, &ledger, &s, &facts, &rows),
                Vec::<String>::new(),
                "{past:?}"
            );
        }
    }

    /// The desired page check for open point 3: a threshold dek naming a member that is not past the line (TH at 7,000 under
    /// 10,000) is refused by the page's own checks, not only by tree_gen's threshold_recheck before the leaf runs.
    #[test]
    #[ignore = "open: check_relations does not judge a threshold dek (no data-cmp, 超过 is no RELATIONS word); only tree_gen threshold_recheck holds its words"]
    fn check_relations_refuses_a_threshold_dek_naming_a_member_under_the_line() {
        let rows = threshold_rows(&[("SG", 90000.0), ("MY", 12000.0), ("TH", 7000.0)]);
        let all = ["SG", "MY", "TH"];
        let s = threshold_spec(THR_Q, "10,000", "10000", "gt", &all, &all);
        let facts = compute(&s, &rows).unwrap();
        let ledger = leaf_ledger(&s, &rows, &facts).unwrap();
        let html = threshold_head(&ledger, &["TH"]);
        assert!(!crate::next_ledger::check_relations(&html, &ledger, &s, &facts, &rows).is_empty());
    }

    /// Review 12-07: a request constant is held to the run's question as layer 1 keeps it, not to the text its own fact
    /// carries. A child's reply may declare facts (knobs.spec.facts, next_run story_page), so a fact reading its own
    /// question "12345" at 0 recomputes, prints 12345 and passed the whole-page check; check_leaf_page now refuses it
    /// against the run's question (THR_Q), while the threshold page layer 1 declares from that question still passes.
    #[test]
    fn a_request_constant_over_a_question_the_run_did_not_ask_refuses() {
        let rows = threshold_rows(&[("SG", 90000.0), ("MY", 12000.0), ("TH", 7000.0)]);
        let all = ["SG", "MY", "TH"];
        let page = |s: &Spec, asked: &str| -> Vec<String> {
            let facts = compute(s, &rows).unwrap();
            let ledger = leaf_ledger(s, &rows, &facts).unwrap();
            // the headline alone (the dek's names need a picture drawing them, which this page has none of)
            let e = |src: &str| format!("<span data-src=\"{src}\">{}</span>", ledger[src]);
            let html = format!(
                "<!doctype html><html><body><h1>{}个中{}个超过{}</h1></body></html>",
                e("fact:thr_m.n"),
                e("fact:thr_n.n"),
                e("fact:thr")
            );
            crate::next_leaf::check_leaf_page(&html, &ledger, &[], asked, s, &rows, &facts)
        };
        // the threshold page as layer 1 declares it from the run's question passes the whole-page check
        let held = threshold_spec(THR_Q, "10,000", "10000", "gt", &all, &all);
        assert_eq!(page(&held, THR_Q), Vec::<String>::new());
        // the forged constant: the child's own question text, whose span recomputes from itself
        let mut forged = held.clone();
        forged.facts[0].1 = json!({"op": "request_const", "question": "12345", "at": 0, "span": "12345",
            "value": "12345", "fmt": "usd"});
        let facts = compute(&forged, &rows).unwrap();
        assert_eq!(
            recheck(
                &leaf_ledger(&forged, &rows, &facts).unwrap(),
                &forged,
                &rows,
                &facts
            ),
            Vec::<String>::new(),
            "recheck alone holds the span to the fact's own question"
        );
        assert_eq!(
            page(&forged, THR_Q),
            [format!(
                "thr: the request constant reads the question \"12345\", not the run's question {THR_Q:?}"
            )]
        );
        // a question one character off the run's (the full stop for the question mark) refuses as well
        let off_by_one = THR_Q.replace('？', "。");
        assert_ne!(off_by_one, THR_Q);
        let near = threshold_spec(&off_by_one, "10,000", "10000", "gt", &all, &all);
        assert_eq!(
            page(&near, THR_Q),
            [format!(
                "thr: the request constant reads the question {off_by_one:?}, not the run's question {THR_Q:?}"
            )]
        );
        // with no question kept, or a constant naming none, nothing fits
        assert_eq!(request_consts_asked(&held, "").len(), 1);
        let mut unnamed = held.clone();
        unnamed.facts[0]
            .1
            .as_object_mut()
            .unwrap()
            .remove("question");
        assert_eq!(
            request_consts_asked(&unnamed, THR_Q),
            ["thr: the request constant names no question"]
        );
        assert_eq!(request_consts_asked(&held, THR_Q), Vec::<String>::new());
    }
}
