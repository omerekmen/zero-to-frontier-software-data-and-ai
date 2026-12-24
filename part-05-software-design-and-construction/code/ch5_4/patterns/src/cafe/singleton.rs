//! Singleton. There is only one, and everybody can reach it.

use std::sync::atomic::{AtomicU32, Ordering};

static TILL: AtomicU32 = AtomicU32::new(0);

fn take(cents: u32) {
    TILL.fetch_add(cents, Ordering::Relaxed);
}

pub fn show() -> Vec<String> {
    let before = TILL.load(Ordering::Relaxed);
    take(300);
    take(250);
    let cents = TILL.load(Ordering::Relaxed) - before;
    vec![format!("in the till: {:.2} euros", f64::from(cents) / 100.0)]
}
