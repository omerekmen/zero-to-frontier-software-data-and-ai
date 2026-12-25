//! Tests from outside: they only see what is `pub`, like every other user of the crate.

use fair::{is_fair, split};

#[test]
fn the_bill_of_the_last_chapter() {
    let parts = split(11_180, 6);
    assert_eq!(parts, [1864, 1864, 1863, 1863, 1863, 1863]);
    assert!(is_fair(&parts, 11_180));
}
