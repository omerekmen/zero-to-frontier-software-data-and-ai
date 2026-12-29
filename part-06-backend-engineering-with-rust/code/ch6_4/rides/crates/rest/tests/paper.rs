//! The paper that we have handed out. If this fails, somebody has changed a promise.

use std::fs;
use std::path::Path;

#[test]
fn the_paper_says_what_we_have_handed_out() {
    let file = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../../promise/openapi.json");
    let there = fs::read_to_string(file).expect("we have handed out a paper");
    let here = format!("{:#}\n", rest::pages().1);
    assert!(here == there, "ask guard.py whether we may do this, and then write the paper again");
}
