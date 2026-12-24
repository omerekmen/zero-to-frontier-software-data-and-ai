//! Mediator. Free to change: the rules between people who do not talk to each other.

use std::collections::VecDeque;

/// There is one table at the window. The first guest in the row sits there.
#[derive(Default)]
struct HeadWaiter {
    row: VecDeque<&'static str>,
    news: Vec<String>,
}

impl HeadWaiter {
    fn comes(&mut self, guest: &'static str) {
        let place = if self.row.is_empty() { "sits at the window" } else { "has to wait" };
        self.news.push(format!("{guest} {place}"));
        self.row.push_back(guest);
    }

    fn leaves(&mut self, guest: &str) {
        let was_first = self.row.front() == Some(&guest);
        self.row.retain(|other| *other != guest);
        if let (true, Some(next)) = (was_first, self.row.front()) {
            self.news.push(format!("{next} sits at the window"));
        }
    }
}

pub fn show() -> Vec<String> {
    let mut waiter = HeadWaiter::default();
    waiter.comes("ana");
    waiter.comes("ben");
    waiter.leaves("ana");
    waiter.news
}
