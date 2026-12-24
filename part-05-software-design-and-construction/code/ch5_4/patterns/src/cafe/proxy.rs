//! Proxy. Free to change: when, and for whom, the real thing begins to work.

use std::cell::OnceCell;

#[derive(Default)]
struct SleepingOven {
    real: OnceCell<()>,
}

impl SleepingOven {
    fn bake(&self, dish: &str, news: &mut Vec<String>) {
        self.real.get_or_init(|| news.push("the oven is hot".into()));
        news.push(format!("one {dish}"));
    }
}

pub fn show() -> Vec<String> {
    let mut news = vec!["the oven is cold".to_string()];
    let oven = SleepingOven::default();
    oven.bake("pizza", &mut news);
    oven.bake("pizza", &mut news);
    news
}
