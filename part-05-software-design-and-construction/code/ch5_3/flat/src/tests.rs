use crate::exam::exam;
use crate::needs::{Post, Ride};
use crate::office::{finish, tax_due, tax_in};
use crate::shelves::{MemoryShelf, TextShelf, TidyShelf};

#[derive(Default)]
struct Notebook(Vec<(String, String)>);

impl Post for Notebook {
    fn send(&mut self, to: &str, text: &str) {
        self.0.push((to.to_string(), text.to_string()));
    }
}

fn fails(marks: &[(&'static str, bool)]) -> Vec<&'static str> {
    marks.iter().filter(|(_, passed)| !passed).map(|(words, _)| *words).collect()
}

#[test]
fn both_shelves_pass_the_exam() {
    assert!(fails(&exam(|_| MemoryShelf::default())).is_empty());
    let folder = std::env::temp_dir().join(format!("flat-{}", std::process::id()));
    std::fs::create_dir_all(&folder).unwrap();
    let text = |question: &str| TextShelf { path: folder.join(question.replace(' ', "_")) };
    assert!(fails(&exam(text)).is_empty());
    std::fs::remove_dir_all(&folder).unwrap();
}

#[test]
fn the_tidy_shelf_fails_because_of_the_order() {
    assert_eq!(fails(&exam(|_| TidyShelf::default())), ["the order stays"]);
}

#[test]
fn the_office_needs_no_file() {
    let (mut shelf, mut notebook) = (MemoryShelf::default(), Notebook::default());
    let ride = Ride { number: 1, guest: "ana".into(), driver: "ben".into(), price: 990 };
    let Ok(()) = finish(ride, &mut shelf, &mut notebook);
    let Ok(()) = tax_due(&shelf, &mut notebook);
    let texts: Vec<&str> = notebook.0.iter().map(|(_, text)| text.as_str()).collect();
    assert_eq!(texts, ["Your ride: 9.90 euros, 0.56 of it tax.", "Tax of this month: 0.56 euros."]);
}

#[test]
fn the_tax_is_the_one_of_python() {
    let expected = |price: u64| price - (price as f64 * 100.0 / 106.0).round() as u64;
    assert!((0..100_000).all(|price| tax_in(price) == expected(price)));
}
