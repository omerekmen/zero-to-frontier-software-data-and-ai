//! Prototype. Free to change: the example that is copied.

#[derive(Clone)]
struct Coffee {
    size: String,
    milk: String,
}

impl Coffee {
    fn text(&self) -> String {
        format!("a {} coffee with {} milk", self.size, self.milk)
    }
}

pub fn show() -> Vec<String> {
    let first = Coffee { size: "large".into(), milk: "cow".into() };
    let second = Coffee { milk: "oat".into(), ..first.clone() };
    vec![format!("first: {}", first.text()), format!("the same again, but: {}", second.text())]
}
