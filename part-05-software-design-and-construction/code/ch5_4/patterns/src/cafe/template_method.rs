//! Template method. Free to change: one step in the middle of a fixed plan.

trait Evening {
    fn extra(&self) -> &'static str;

    /// The plan is written once. Every evening only fills in its own step.
    fn close(&self) -> String {
        format!("lock the door, {}, lights off", self.extra())
    }
}

struct Monday;

impl Evening for Monday {
    fn extra(&self) -> &'static str {
        "water the flowers"
    }
}

struct Friday;

impl Evening for Friday {
    fn extra(&self) -> &'static str {
        "count the money"
    }
}

pub fn show() -> Vec<String> {
    vec![format!("Monday: {}", Monday.close()), format!("Friday: {}", Friday.close())]
}
