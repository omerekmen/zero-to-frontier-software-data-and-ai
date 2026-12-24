//! Bridge. Free to change: two things that have nothing to do with each other.

pub fn show() -> Vec<String> {
    let on_the_board = |text: &str| format!("on the board: {}", text.to_uppercase());
    let out_loud = |text: &str| format!("out loud: {text}!");
    let media: [&dyn Fn(&str) -> String; 2] = [&on_the_board, &out_loud];
    let news = ["today fish", "closed at 8"];
    media.iter().flat_map(|say| news.iter().map(move |text| say(text))).collect()
}
