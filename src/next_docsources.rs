//! Where the archived third-party pages that `next_docquote` checks quotes against are read from at run time.
//!
//! The pages (a few whole web pages, each hashed in doc-quotes.json) are not part of the public repository: a folder named by
//! the environment variable `PJ004_DOC_SOURCES` holds them (else `runtime/pi/assets/doc-sources/` of the source tree, which
//! exists in a local checkout only). A page the folder does not hold gives no bytes, and `next_docquote::check_entry` then
//! refuses every entry quoted from it; a page whose bytes do not hash to the recorded sha256 is refused the same way. Nothing
//! is read from anywhere else, and a file name that steps out of the folder gives no bytes.

use std::collections::BTreeMap;
use std::path::PathBuf;
use std::sync::{Mutex, OnceLock};

/// The environment variable that names the folder of archived pages.
pub const DIR_ENV: &str = "PJ004_DOC_SOURCES";

/// The folder of archived pages: the variable's value, else the source tree's own folder when it is there; none otherwise.
pub fn dir() -> Option<PathBuf> {
    if let Some(v) = std::env::var_os(DIR_ENV).filter(|v| !v.is_empty()) {
        return Some(PathBuf::from(v));
    }
    let tree = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("runtime/pi/assets/doc-sources");
    tree.is_dir().then_some(tree)
}

/// A plain file name: no separator, no leading dot, not empty.
fn plain(file: &str) -> bool {
    !file.is_empty() && !file.starts_with('.') && !file.contains(['/', '\\', '\0'])
}

/// The bytes of the archived page `file` (read once, kept for the run); none when no folder is given, the name is not a plain
/// file name or the folder holds no such file.
pub fn bytes(file: &str) -> Option<&'static [u8]> {
    static KEPT: OnceLock<Mutex<BTreeMap<String, Option<&'static [u8]>>>> = OnceLock::new();
    if !plain(file) {
        return None;
    }
    let mut kept = KEPT.get_or_init(Default::default).lock().ok()?;
    *kept.entry(file.to_string()).or_insert_with(|| {
        let raw = std::fs::read(dir()?.join(file)).ok()?;
        Some(&*Box::leak(raw.into_boxed_slice()))
    })
}

/// Whether the folder holds every page the registry names (the tests that read real pages are skipped, saying so, when not).
#[cfg(test)]
pub fn holds_all(files: &[&str]) -> bool {
    files.iter().all(|f| bytes(f).is_some())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_name_that_steps_out_of_the_folder_gives_no_bytes() {
        for name in ["", ".", "..", "../Cargo.toml", "a/b.html", "a\\b.html", ".hidden", "x\0y"] {
            assert!(bytes(name).is_none(), "{name:?}");
        }
    }

    #[test]
    fn a_page_the_folder_does_not_hold_gives_no_bytes() {
        assert!(bytes("no-such-archive-page.html").is_none());
    }
}
