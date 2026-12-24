//! Memento. Free to change: how one gets back to an earlier moment.

pub fn show() -> Vec<String> {
    let mut board = vec!["e4", "e5"];
    let photo = board.clone();
    let mut lines = vec![format!("before lunch: {}", board.join(" "))];
    board.push("cat");
    lines.push(format!("after the cat: {}", board.join(" ")));
    board = photo;
    lines.push(format!("from the photo: {}", board.join(" ")));
    lines
}
