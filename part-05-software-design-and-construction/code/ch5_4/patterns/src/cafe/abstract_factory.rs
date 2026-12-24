//! Abstract factory. Free to change: a whole set of things that fit together.

/// A set is a struct of functions, one for each thing.
struct Table {
    vessel: fn() -> &'static str,
    light: fn() -> &'static str,
}

const MORNING: Table = Table { vessel: || "a cup", light: || "an open window" };
const EVENING: Table = Table { vessel: || "a glass", light: || "a candle" };

fn lay(table: &Table) -> String {
    format!("{} and {}", (table.vessel)(), (table.light)())
}

pub fn show() -> Vec<String> {
    vec![format!("in the morning: {}", lay(&MORNING)), format!("in the evening: {}", lay(&EVENING))]
}
