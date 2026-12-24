//! Iterator. Free to change: how one walks through many things.

const INSIDE: [u32; 3] = [1, 2, 3];
const TERRACE: [u32; 2] = [21, 22];

fn walk() -> impl Iterator<Item = u32> {
    INSIDE.into_iter().chain(TERRACE)
}

pub fn show() -> Vec<String> {
    let tables: Vec<String> = walk().map(|table| table.to_string()).collect();
    vec![format!("tables {}", tables.join(", "))]
}
