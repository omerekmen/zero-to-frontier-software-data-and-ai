//! Visitor. Free to change: what one wants to know about a fixed set of things.

enum Room {
    Kitchen { extinguishers: u32, fridge: i32 },
    Bar { exits: u32, ice: &'static str },
}

fn fire(room: &Room) -> String {
    match room {
        Room::Kitchen { extinguishers, .. } => format!("{extinguishers} extinguishers"),
        Room::Bar { exits, .. } => format!("{exits} exits"),
    }
}

fn health(room: &Room) -> String {
    match room {
        Room::Kitchen { fridge, .. } => format!("{fridge} degrees in the fridge"),
        Room::Bar { ice, .. } => format!("{ice} ice"),
    }
}

pub fn show() -> Vec<String> {
    let rooms =
        [Room::Kitchen { extinguishers: 2, fridge: 4 }, Room::Bar { exits: 3, ice: "clean" }];
    let ask = |question: fn(&Room) -> String| rooms.iter().map(question).collect::<Vec<_>>();
    vec![format!("fire: {}", ask(fire).join(", ")), format!("health: {}", ask(health).join(", "))]
}
