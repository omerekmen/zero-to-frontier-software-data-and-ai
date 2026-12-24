//! Command. Free to change: what is done, and when, and whether it is undone.

/// Every command knows how to do it, and how to undo it.
enum Command {
    Cook(&'static str),
}

impl Command {
    fn run(&self, dishes: &mut Vec<&'static str>) {
        match self {
            Command::Cook(dish) => dishes.push(dish),
        }
    }

    fn undo(&self, dishes: &mut Vec<&'static str>) {
        match self {
            Command::Cook(_) => dishes.pop(),
        };
    }
}

pub fn show() -> Vec<String> {
    let mut dishes = Vec::new();
    let mut history = vec![Command::Cook("soup"), Command::Cook("fish")];
    history.iter().for_each(|command| command.run(&mut dishes));
    let before = format!("ordered: {}", dishes.join(", "));
    if let Some(last) = history.pop() {
        last.undo(&mut dishes);
    }
    vec![before, format!("after undo: {}", dishes.join(", "))]
}
