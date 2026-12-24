//! Decorator. Free to change: what is wrapped around a thing.

trait Cake {
    fn text(&self) -> String;
}

struct Nata;

impl Cake for Nata {
    fn text(&self) -> String {
        "a pastel de nata".into()
    }
}

struct InBox<C>(C);

impl<C: Cake> Cake for InBox<C> {
    fn text(&self) -> String {
        format!("a box with {}", self.0.text())
    }
}

struct InBag<C>(C);

impl<C: Cake> Cake for InBag<C> {
    fn text(&self) -> String {
        format!("a bag with {}", self.0.text())
    }
}

pub fn show() -> Vec<String> {
    vec![Nata.text(), InBag(InBox(Nata)).text()]
}
