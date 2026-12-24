//! Builder. Free to change: what is put together, step by step.

#[derive(Default)]
struct Sandwich {
    parts: Vec<&'static str>,
    cents: u32,
}

impl Sandwich {
    /// Takes the sandwich, puts something on it, and gives it back.
    fn with(mut self, part: &'static str, cents: u32) -> Self {
        self.parts.push(part);
        self.cents += cents;
        self
    }
}

pub fn show() -> Vec<String> {
    let lunch = Sandwich::default().with("rye bread", 150).with("cheese", 200).with("tomato", 80);
    vec![
        format!("on the plate: {}", lunch.parts.join(", ")),
        format!("on the bill: {:.2} euros", f64::from(lunch.cents) / 100.0),
    ]
}
