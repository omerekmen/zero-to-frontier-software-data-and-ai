//! A piece of work that takes itself away when it is done.
struct Work {
    lines: Vec<&'static str>,
}

impl Work {
    fn write(&mut self, line: &'static str) {
        self.lines.push(line);
    }

    /// Not `&self`, but `self`: whoever calls this gives the work away.
    fn keep(self) {
        println!("kept: {}", self.lines.join(", "));
    }
}

fn main() {
    let mut work = Work { lines: vec![] };
    work.write("the trip");
    work.keep();
    work.write("the bill");
}
