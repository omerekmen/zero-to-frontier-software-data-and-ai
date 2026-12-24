//! Flyweight. Free to change: how many things share the same heavy part.

use std::collections::{HashMap, HashSet};
use std::rc::Rc;

/// The heavy part: a whole page of text. A copy of an `Rc` copies only an address.
#[derive(Default)]
struct Menu(HashMap<u32, Rc<str>>);

impl Menu {
    fn get(&mut self, number: u32) -> Rc<str> {
        let page = || format!("number {number}: {}", "first cut the onions, ".repeat(50)).into();
        self.0.entry(number).or_insert_with(page).clone()
    }
}

pub fn show() -> Vec<String> {
    let mut menu = Menu::default();
    let slips: Vec<(u32, Rc<str>)> =
        (0..100).map(|table| (table, menu.get(if table % 2 == 1 { 14 } else { 7 }))).collect();
    let recipes: HashSet<_> = slips.iter().map(|(_, recipe)| Rc::as_ptr(recipe)).collect();
    vec![format!("{} slips, and {} recipes", slips.len(), recipes.len())]
}
