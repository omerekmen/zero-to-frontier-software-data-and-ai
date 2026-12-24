//! Chain of responsibility. Free to change: who takes care of something.

fn waiter(cents: u32) -> Option<&'static str> {
    (cents <= 500).then_some("waiter")
}

fn chef(cents: u32) -> Option<&'static str> {
    (cents <= 2000).then_some("chef")
}

fn owner(_: u32) -> Option<&'static str> {
    Some("owner")
}

fn refund(cents: u32) -> Option<String> {
    let name = [waiter, chef, owner].iter().find_map(|ask| ask(cents))?;
    Some(format!("{:.2} euros: the {name} gives them back", f64::from(cents) / 100.0))
}

pub fn show() -> Vec<String> {
    [300, 1500, 9000].into_iter().filter_map(refund).collect()
}
