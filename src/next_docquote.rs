//! Numbers quoted from archived public documents: a page is stored whole as it was fetched (doc-sources/), with its URL,
//! fetch time and sha256 in doc-quotes.json, and an entry names the sentence it quotes, the words in it that carry the
//! number, the page it was read from and the archive that holds that page.
//!
//! An entry holds only when its archive's bytes hash to the recorded sha256, the sentence is in the archive's text (the
//! HTML read as text, white space squeezed as next_targets does it) and the value phrase is in the sentence. An entry read
//! from a secondary page, or from a page no archive holds, stays in the registry and is refused. A caller names an entry by
//! its id only: the value it gets back is the archive's own words, never one the caller supplies.
//!
//! Pure: the registry is compiled in (include_str) and the check is a function of the bytes it is handed, with no file or
//! network access of its own; the archived pages themselves are read by next_docsources (a folder outside the public
//! repository), and an entry whose page is not there, or whose bytes do not hash to the recorded sha256, is refused.

use serde::Deserialize;
use sha2::{Digest, Sha256};
use std::collections::BTreeSet;

const REGISTRY: &str = include_str!("../runtime/pi/assets/doc-quotes.json");

/// A page stored whole as fetched.
#[derive(Clone, Debug, PartialEq, Deserialize)]
pub struct Archive {
    pub id: String,
    /// The URL the entries cite.
    pub url: String,
    /// Where that URL led when it was fetched.
    pub final_url: String,
    pub fetched_at: String,
    pub file: String,
    pub bytes: usize,
    pub sha256: String,
}

/// Whether the page an entry was read from is the document itself or a page reporting on it.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Class {
    Primary,
    Secondary,
}

/// One quoted number.
#[derive(Clone, Debug, PartialEq, Deserialize)]
pub struct Entry {
    pub id: String,
    pub n: u32,
    pub what: String,
    pub date: String,
    pub class: Class,
    pub source_url: String,
    /// The archive that holds the source page; none when the page was not archived.
    pub archive: Option<String>,
    /// The sentence as the page has it: one unbroken piece of the page's text, no word left out.
    pub quote: String,
    /// The words of the sentence that carry the number.
    pub value_phrase: String,
}

#[derive(Clone, Debug, PartialEq, Deserialize)]
pub struct Registry {
    pub archives: Vec<Archive>,
    pub entries: Vec<Entry>,
}

/// What a caller gets for an entry that holds: the archive's own words and where they stand.
#[derive(Clone, Debug, PartialEq)]
pub struct Held {
    pub id: String,
    pub quote: String,
    pub value_phrase: String,
    pub source_url: String,
    pub archive: String,
    pub sha256: String,
}

/// The compiled registry, read and checked for unique ids once.
pub fn registry() -> Result<&'static Registry, String> {
    static R: std::sync::OnceLock<Result<Registry, String>> = std::sync::OnceLock::new();
    R.get_or_init(|| {
        let r: Registry =
            serde_json::from_str(REGISTRY).map_err(|e| format!("doc-quotes.json: {e}"))?;
        check_ids(&r)?;
        Ok(r)
    })
    .as_ref()
    .map_err(|e| e.clone())
}

fn check_ids(r: &Registry) -> Result<(), String> {
    let mut seen = BTreeSet::new();
    for id in r.archives.iter().map(|a| &a.id) {
        if !seen.insert(format!("archive:{id}")) {
            return Err(format!("archive {id} is listed twice"));
        }
    }
    for id in r.entries.iter().map(|e| &e.id) {
        if !seen.insert(format!("entry:{id}")) {
            return Err(format!("entry {id} is listed twice"));
        }
    }
    Ok(())
}

/// An entry's id with its verdict (Ok, or the reason it is refused).
pub type Verdict = (String, Result<(), String>);

/// Every entry of the compiled registry with its verdict, in registry order.
pub fn verdicts() -> Result<Vec<Verdict>, String> {
    let r = registry()?;
    Ok(r.entries
        .iter()
        .map(|e| (e.id.clone(), check_entry(e, &r.archives, &crate::next_docsources::bytes)))
        .collect())
}

/// The entry `id` when it holds; Err names why it is refused, or that no entry has that id.
pub fn held(id: &str) -> Result<Held, String> {
    let r = registry()?;
    let e = r
        .entries
        .iter()
        .find(|e| e.id == id)
        .ok_or_else(|| format!("no entry {id}"))?;
    check_entry(e, &r.archives, &crate::next_docsources::bytes)?;
    let a = r
        .archives
        .iter()
        .find(|a| Some(&a.id) == e.archive.as_ref())
        .ok_or_else(|| format!("entry {id}: no archive"))?;
    Ok(Held {
        id: e.id.clone(),
        quote: e.quote.clone(),
        value_phrase: e.value_phrase.clone(),
        source_url: e.source_url.clone(),
        archive: a.id.clone(),
        sha256: a.sha256.clone(),
    })
}

/// The text of an HTML page as a reader sees it: script, style and comments dropped, a tag that breaks a line read as a
/// space and an inline tag as nothing, except that a superscript opens with `^` and a subscript with `_` (10<sup>25</sup>
/// reads 10^25, not 1025), entities decoded, every run of white space one space.
pub fn html_text(html: &str) -> String {
    html_blocks(html).join(" ")
}

/// The page's text cut at every tag that breaks a line (and at script and style), each piece decoded and squeezed, empty
/// pieces dropped: the blocks a quoted sentence must stay inside. scripts/doc_quote_cut.py cuts its sentences inside the
/// same blocks. Joined by spaces they are `html_text`.
pub fn html_blocks(html: &str) -> Vec<String> {
    const INLINE: [&str; 13] = [
        "a", "abbr", "b", "code", "em", "i", "mark", "small", "span", "strong", "sub", "sup",
        "time",
    ];
    let lower = html.to_ascii_lowercase();
    let mut blocks = Vec::new();
    let mut out = String::new();
    let mut flush = |out: &mut String| {
        let block = crate::next_targets::squeeze(&decode_entities(out));
        if !block.is_empty() {
            blocks.push(block);
        }
        out.clear();
    };
    let mut i = 0;
    while i < html.len() {
        let rest = &html[i..];
        if rest.starts_with("<!--") {
            i += rest.find("-->").map_or(rest.len(), |e| e + 3);
            continue;
        }
        if !rest.starts_with('<') {
            let end = rest.find('<').unwrap_or(rest.len());
            out.push_str(&rest[..end]);
            i += end;
            continue;
        }
        let end = tag_end(rest);
        let name: String = rest[1..end]
            .trim_start_matches('/')
            .chars()
            .take_while(|c| c.is_ascii_alphanumeric())
            .collect::<String>()
            .to_ascii_lowercase();
        i += end;
        if (name == "script" || name == "style") && !rest.starts_with("</") {
            let close = format!("</{name}");
            i = lower[i..]
                .find(&close)
                .map_or(html.len(), |c| i + c + close.len());
            i += html[i..].find('>').map_or(html.len() - i, |e| e + 1);
            flush(&mut out);
            continue;
        }
        let opening = !rest.starts_with("</");
        if opening && name == "sup" {
            out.push('^');
        } else if opening && name == "sub" {
            out.push('_');
        } else if !INLINE.contains(&name.as_str()) {
            flush(&mut out);
        }
    }
    flush(&mut out);
    blocks
}

/// Where the tag that starts `rest` ends, just past its `>`: a `>` inside a quoted attribute value (a quote right after
/// `=`) does not end it, so an attribute's words never read as the page's text.
fn tag_end(rest: &str) -> usize {
    let mut quote: Option<char> = None;
    let mut after_eq = false;
    for (k, c) in rest.char_indices().skip(1) {
        match quote {
            Some(q) if c == q => quote = None,
            Some(_) => continue,
            None if c == '>' => return k + 1,
            None if after_eq && (c == '"' || c == '\'') => {
                quote = Some(c);
                continue;
            }
            None => {}
        }
        if !c.is_whitespace() {
            after_eq = c == '=';
        }
    }
    rest.len()
}

/// The common named entities and every numeric one; an entity it does not know stays as written.
fn decode_entities(text: &str) -> String {
    const NAMED: [(&str, char); 14] = [
        ("amp", '&'),
        ("lt", '<'),
        ("gt", '>'),
        ("quot", '"'),
        ("apos", '\''),
        ("nbsp", '\u{a0}'),
        ("ndash", '\u{2013}'),
        ("mdash", '\u{2014}'),
        ("lsquo", '\u{2018}'),
        ("rsquo", '\u{2019}'),
        ("ldquo", '\u{201c}'),
        ("rdquo", '\u{201d}'),
        ("hellip", '\u{2026}'),
        ("times", '\u{d7}'),
    ];
    let mut out = String::with_capacity(text.len());
    let mut rest = text;
    while let Some(at) = rest.find('&') {
        out.push_str(&rest[..at]);
        rest = &rest[at..];
        let semi = rest[1..].find(';').map(|s| s + 1).filter(|s| *s <= 10);
        let decoded = semi.and_then(|s| {
            let body = &rest[1..s];
            let num = if let Some(h) = body.strip_prefix("#x").or_else(|| body.strip_prefix("#X")) {
                u32::from_str_radix(h, 16).ok()
            } else if let Some(d) = body.strip_prefix('#') {
                d.parse().ok()
            } else {
                None
            };
            num.and_then(char::from_u32)
                .or_else(|| NAMED.iter().find(|(n, _)| *n == body).map(|(_, c)| *c))
                .map(|c| (c, s + 1))
        });
        match decoded {
            Some((c, len)) => {
                out.push(c);
                rest = &rest[len..];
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

/// Checks one entry against the archives and their stored bytes (by file name).
pub fn check_entry<'a>(
    e: &Entry,
    archives: &[Archive],
    bytes: &dyn Fn(&str) -> Option<&'a [u8]>,
) -> Result<(), String> {
    let at = |why: &str| format!("entry {}: {why}", e.id);
    if e.class == Class::Secondary {
        return Err(at(
            "the source is a secondary page, not the document itself",
        ));
    }
    let Some(archive_id) = &e.archive else {
        return Err(at("the source page is not archived"));
    };
    let Some(a) = archives.iter().find(|a| a.id == *archive_id) else {
        return Err(at(&format!("no archive {archive_id}")));
    };
    if a.url != e.source_url {
        return Err(at("the source URL is not the archive's URL"));
    }
    let Some(raw) = bytes(&a.file) else {
        return Err(at(&format!(
            "the archive file {} is not in the doc sources folder (PJ004_DOC_SOURCES)",
            a.file
        )));
    };
    if raw.len() != a.bytes || format!("{:x}", Sha256::digest(raw)) != a.sha256 {
        return Err(at("the archive's bytes do not hash to its recorded sha256"));
    }
    let html = std::str::from_utf8(raw).map_err(|_| at("the archive is not UTF-8 text"))?;
    let blocks = html_blocks(html);
    // One contiguous piece of the text, as verify_entry asks of an act's sentence (an ellipsis is two pieces, not one),
    // and inside one block: a sentence does not run on past a paragraph, heading, cell or line break.
    let quote = crate::next_targets::squeeze(&e.quote);
    if quote.is_empty() || !blocks.iter().any(|b| b.contains(&quote)) {
        return Err(at("the quoted sentence is not in the archived text"));
    }
    let phrase = crate::next_targets::squeeze(&e.value_phrase);
    if phrase.is_empty() || !quote.contains(&phrase) {
        return Err(at("the value phrase is not in the quoted sentence"));
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    const PAGE: &str = "<html><head><title>T</title><script>var s = \"in just 70 hours of work\";</script>\
        <style>p { color: red }</style></head><body><!-- in just 80 hours --><p>Despite two rounds of review, \
        Mythos was able to improve the best-known attack on it in <em>just</em> 60&nbsp;hours\n of work&mdash;cutting \
        its strength.</p><p>FIPS 203, FIPS 204, and FIPS 205, which specify algorithms derived from A &amp; B, were \
        published August 13, 2024.</p></body></html>";

    fn archive(bytes: &[u8]) -> Archive {
        Archive {
            id: "a".into(),
            url: "https://example.org/p".into(),
            final_url: "https://example.org/p".into(),
            fetched_at: "f".into(),
            file: "a.html".into(),
            bytes: bytes.len(),
            sha256: format!("{:x}", Sha256::digest(bytes)),
        }
    }

    fn entry(quote: &str, phrase: &str) -> Entry {
        Entry {
            id: "e".into(),
            n: 1,
            what: "w".into(),
            date: "d".into(),
            class: Class::Primary,
            source_url: "https://example.org/p".into(),
            archive: Some("a".into()),
            quote: quote.into(),
            value_phrase: phrase.into(),
        }
    }

    fn check(e: &Entry, stored: &[u8], recorded: &[u8]) -> Result<(), String> {
        check_entry(e, &[archive(recorded)], &|f| {
            (f == "a.html").then_some(stored)
        })
    }

    const HAWK: &str =
        "Mythos was able to improve the best-known attack on it in just 60 hours of work";

    #[test]
    fn the_page_reads_as_its_visible_text() {
        let text = html_text(PAGE);
        assert!(text.contains(HAWK), "{text}");
        assert!(text.contains("work—cutting"), "an entity decodes: {text}");
        assert!(
            !text.contains("70 hours") && !text.contains("80 hours") && !text.contains("color")
        );
        assert!(text.contains("from A & B,"));
        assert!(!text.contains("strength.FIPS"), "a block tag is a space");
    }

    #[test]
    fn a_sentence_the_page_says_holds_across_tags_entities_and_line_breaks() {
        let p = PAGE.as_bytes();
        assert_eq!(check(&entry(HAWK, "60 hours"), p, p), Ok(()));
        let fips = "FIPS 203, FIPS 204, and FIPS 205, which specify algorithms derived from A & B, were published August 13, 2024.";
        assert_eq!(check(&entry(fips, "August 13, 2024"), p, p), Ok(()));
    }

    #[test]
    fn a_sentence_not_in_the_original_is_refused() {
        let p = PAGE.as_bytes();
        let changed = HAWK.replace("60", "6");
        for quote in [
            changed.as_str(),
            // Words only a script or a comment holds are not the page's text.
            "in just 70 hours of work",
            "in just 80 hours",
            // The page prints "60 hours" with tags and entities around it, not other words.
            "Claude broke post-quantum cryptography in 60 hours",
        ] {
            let why = check(&entry(quote, "hours"), p, p).unwrap_err();
            assert!(why.contains("not in the archived text"), "{quote}: {why}");
        }
    }

    #[test]
    fn a_quote_spliced_with_an_ellipsis_is_refused() {
        let p = PAGE.as_bytes();
        // Each part is on the page, in order; together they are no piece of it.
        for fips in [
            "FIPS 203, FIPS 204, and FIPS 205 ... were published August 13, 2024.",
            "FIPS 203, FIPS 204, and FIPS 205 \u{2026} were published August 13, 2024.",
            "Mythos was able to improve the best-known attack ... were published August 13, 2024.",
        ] {
            let why = check(&entry(fips, "August 13, 2024"), p, p).unwrap_err();
            assert!(why.contains("not in the archived text"), "{fips}: {why}");
        }
    }

    #[test]
    fn a_superscript_reads_as_a_power_not_as_more_digits() {
        let page = "<p>one of today\u{2019}s fastest supercomputers 10<sup>25</sup> or 10 septillion years; H<sub>2</sub>O.</p>";
        let text = html_text(page);
        assert!(
            text.contains("supercomputers 10^25 or 10 septillion years"),
            "{text}"
        );
        assert!(text.contains("H_2O"), "{text}");
        // The shipped Willow page: "1025" is no number it prints.
        if !pages_here() {
            return skipped("the shipped Willow page");
        }
        let r = registry().unwrap();
        let mut e = r.entries.iter().find(|e| e.id == "pq02").unwrap().clone();
        assert!(e.quote.contains("10^25"), "{}", e.quote);
        assert_eq!(check_entry(&e, &r.archives, &crate::next_docsources::bytes), Ok(()));
        e.value_phrase = "1025".into();
        let why = check_entry(&e, &r.archives, &crate::next_docsources::bytes).unwrap_err();
        assert!(why.contains("value phrase"), "{why}");
        e.quote = e.quote.replace("10^25", "1025");
        let why = check_entry(&e, &r.archives, &crate::next_docsources::bytes).unwrap_err();
        assert!(why.contains("not in the archived text"), "{why}");
    }

    #[test]
    fn an_attribute_value_holding_a_close_bracket_is_not_text() {
        let page = "<p><a title=\"a > b means more\" data-x='5 > 4' href=x>60 hours</a> of work.</p><img alt=\"x>y\">";
        assert_eq!(html_text(page), "60 hours of work.");
        assert_eq!(tag_end("<a title=\"a > b\">x"), "<a title=\"a > b\">".len());
        // A quote that follows no `=` opens nothing; a tag left open runs to the end.
        assert_eq!(tag_end("<p it's>x"), "<p it's>".len());
        assert_eq!(
            tag_end("<a title=\"never closed>x"),
            "<a title=\"never closed>x".len()
        );
    }

    #[test]
    fn a_sentence_spliced_across_two_paragraphs_is_refused() {
        let p = PAGE.as_bytes();
        // The words run on in the page's text, but a paragraph ends between them.
        let spliced = "cutting its strength. FIPS 203, FIPS 204, and FIPS 205";
        assert!(html_text(PAGE).contains(spliced));
        let why = check(&entry(spliced, "FIPS 203"), p, p).unwrap_err();
        assert!(why.contains("not in the archived text"), "{why}");
        let page = "<h2>A 98-qubit computer</h2>was built<br>in 2025.";
        assert_eq!(
            html_blocks(page),
            vec!["A 98-qubit computer", "was built", "in 2025."]
        );
        let a = page.as_bytes();
        let why = check(&entry("A 98-qubit computer was built", "98-qubit"), a, a).unwrap_err();
        assert!(why.contains("not in the archived text"), "{why}");
        assert_eq!(
            check(&entry("A 98-qubit computer", "98-qubit"), a, a),
            Ok(())
        );
    }

    #[test]
    fn a_number_not_in_the_sentence_is_refused() {
        let p = PAGE.as_bytes();
        for phrase in ["70 hours", "200-800x", ""] {
            let why = check(&entry(HAWK, phrase), p, p).unwrap_err();
            assert!(why.contains("value phrase"), "{phrase}: {why}");
        }
        // The phrase is on the page but not in the quoted sentence.
        let why = check(&entry(HAWK, "August 13, 2024"), p, p).unwrap_err();
        assert!(why.contains("value phrase"), "{why}");
    }

    #[test]
    fn a_tampered_byte_is_refused() {
        let p = PAGE.as_bytes();
        let mut tampered = p.to_vec();
        let at = PAGE.find("60&nbsp;").unwrap();
        tampered[at] = b'9';
        let why = check(&entry(HAWK, "60 hours"), &tampered, p).unwrap_err();
        assert!(why.contains("sha256"), "{why}");
        // A record of the tampered bytes does not make the original pass either.
        assert!(check(&entry(HAWK, "60 hours"), p, &tampered).is_err());
    }

    #[test]
    fn an_entry_without_an_archived_primary_page_is_refused() {
        let p = PAGE.as_bytes();
        let mut e = entry(HAWK, "60 hours");
        e.class = Class::Secondary;
        assert!(check(&e, p, p).unwrap_err().contains("secondary"));
        let mut e = entry(HAWK, "60 hours");
        e.archive = None;
        assert!(check(&e, p, p).unwrap_err().contains("not archived"));
        let mut e = entry(HAWK, "60 hours");
        e.source_url = "https://example.org/other".into();
        assert!(check(&e, p, p).unwrap_err().contains("URL"));
        let e = entry(HAWK, "60 hours");
        assert!(check_entry(&e, &[archive(p)], &|_| None)
            .unwrap_err()
            .contains("not in the doc sources folder"));
    }

    #[test]
    fn the_check_needs_no_network_or_file() {
        // The check is a function of the bytes it is handed: the same answer from a copy in memory as from the compiled
        // archive, and the module's code (before its tests) names no network, file, process or clock access.
        let r = registry().unwrap();
        let e = r.entries.iter().find(|e| e.id == "pq12").unwrap();
        if let Some(page) = crate::next_docsources::bytes("anthropic-crypto-weaknesses.html") {
            let copy: Vec<u8> = page.to_vec();
            assert_eq!(
                check_entry(e, &r.archives, &|_| Some(copy.as_slice())),
                Ok(())
            );
        } else {
            skipped("the same answer from a copy in memory");
        }
        let src = include_str!("next_docquote.rs");
        let code = &src[..src.find("#[cfg(test)]").unwrap()];
        for word in [
            "std::net",
            "TcpStream",
            "reqwest",
            "ureq",
            "hyper",
            "curl",
            "std::fs",
            "File::",
            "read_to_string",
            "Command",
            "std::env",
            "SystemTime",
            "Instant",
        ] {
            assert!(!code.contains(word), "{word}");
        }
    }

    // ---- The shipped registry ----

    /// The archived pages are not in the public repository: a test that reads the real ones is skipped, saying so, when the
    /// doc sources folder (PJ004_DOC_SOURCES) does not hold them all.
    fn pages_here() -> bool {
        let r = registry().unwrap();
        let files: Vec<&str> = r.archives.iter().map(|a| a.file.as_str()).collect();
        crate::next_docsources::holds_all(&files)
    }

    fn skipped(what: &str) {
        eprintln!("skipped ({what}): the archived pages are not in the doc sources folder (set PJ004_DOC_SOURCES)");
    }

    #[test]
    fn every_archive_is_pinned_and_without_its_page_every_entry_is_refused() {
        let r = registry().unwrap();
        assert_eq!(r.archives.len(), 7);
        for a in &r.archives {
            assert_eq!(a.sha256.len(), 64, "{}", a.id);
            assert!(a.sha256.chars().all(|c| c.is_ascii_hexdigit()), "{}", a.id);
            assert!(a.bytes > 0, "{}", a.id);
        }
        // no folder, or a folder without the pages: no entry holds (none is let through unchecked), whichever it is
        for e in r.entries.iter().filter(|e| e.archive.is_some() && e.class == Class::Primary) {
            let why = check_entry(e, &r.archives, &|_| None).unwrap_err();
            assert!(why.contains("not in the doc sources folder"), "{why}");
        }
        // a page that is there but is not the recorded one is refused too
        let e = r.entries.iter().find(|e| e.id == "pq12").unwrap();
        let other = b"<html><body><p>not the page</p></body></html>".to_vec();
        let why = check_entry(e, &r.archives, &|_| Some(other.as_slice())).unwrap_err();
        assert!(why.contains("hash"), "{why}");
    }

    #[test]
    fn the_archived_pages_hash_to_their_records() {
        let r = registry().unwrap();
        assert_eq!(r.archives.len(), 7);
        if !pages_here() {
            return skipped("the pages hash to their records");
        }
        for a in &r.archives {
            let raw = crate::next_docsources::bytes(&a.file).expect("in the doc sources folder");
            assert_eq!(raw.len(), a.bytes, "{}", a.id);
            assert_eq!(format!("{:x}", Sha256::digest(raw)), a.sha256, "{}", a.id);
            assert!(a.fetched_at.starts_with("2026-12-01T"), "{}", a.id);
            assert!(a.final_url.starts_with("https://"), "{}", a.id);
        }
    }

    #[test]
    fn the_13_real_entries_hold_or_are_refused_with_their_reason() {
        if !pages_here() {
            return skipped("the 13 real entries");
        }
        let got = verdicts().unwrap();
        assert_eq!(got.len(), 13);
        let r = registry().unwrap();
        let ns: Vec<u32> = r.entries.iter().map(|e| e.n).collect();
        assert_eq!(
            ns,
            (1..=13).collect::<Vec<u32>>(),
            "the premise's rows, in order"
        );
        assert!(r
            .entries
            .iter()
            .all(|e| !e.what.is_empty() && !e.date.is_empty()));
        let pass: Vec<&str> = got
            .iter()
            .filter(|(_, v)| v.is_ok())
            .map(|(id, _)| id.as_str())
            .collect();
        // Every entry with an archived primary page holds; its sentence was cut from the page by scripts/doc_quote_cut.py.
        let all: Vec<String> = (1..=13).map(|n| format!("pq{n:02}")).collect();
        let want: Vec<&str> = all
            .iter()
            .map(String::as_str)
            .filter(|id| *id != "pq09")
            .collect();
        assert_eq!(pass, want);
        let pq09 = &got.iter().find(|(i, _)| i == "pq09").unwrap().1;
        assert!(pq09.as_ref().unwrap_err().contains("secondary"), "{pq09:?}");
    }

    #[test]
    fn a_caller_gets_the_archive_s_words_by_id_only() {
        if !pages_here() {
            return skipped("a caller gets the archive's words");
        }
        let h = held("pq12").unwrap();
        assert_eq!(h.id, "pq12");
        assert_eq!(h.value_phrase, "60 hours");
        assert!(h.quote.contains(&h.value_phrase));
        assert_eq!(
            h.source_url,
            "https://www.anthropic.com/news/discovering-cryptographic-weaknesses"
        );
        assert_eq!(h.archive, "anthropic-crypto-weaknesses");
        assert_eq!(h.sha256.len(), 64);
        // The page's multiplication sign is the registered phrase; a letter x would not be.
        assert_eq!(held("pq13").unwrap().value_phrase, "200-800\u{d7}");
        // The page's curly apostrophe is in the registered sentence, as the page prints it.
        assert!(held("pq02").unwrap().quote.contains("today\u{2019}s"));
        assert!(held("pq09").unwrap_err().contains("secondary"));
        assert!(held("pq99").unwrap_err().contains("no entry"));
    }
}
