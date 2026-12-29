//! How high is the tree, and how many pages does one question need?

use small::tree::{Place, ROOM, Tree};

/// Where row number `n` stands, if 157 rows fit on a page.
fn place(n: u64) -> Place {
    Place { page: (n / 157) as u32, line: (n % 157) as u16 + 1 }
}

/// The names from 1 to `n`, in a mess. But it is always the same mess.
fn shuffled(n: u64) -> Vec<u64> {
    let mut names: Vec<u64> = (1..=n).collect();
    let mut dice: u64 = 65;
    for i in (1..names.len()).rev() {
        dice ^= dice << 13;
        dice ^= dice >> 7;
        dice ^= dice << 17;
        names.swap(i, (dice % (i as u64 + 1)) as usize);
    }
    names
}

fn build(names: impl IntoIterator<Item = u64>) -> Tree {
    let mut tree = Tree::default();
    for name in names {
        tree.put(name, place(name));
    }
    tree
}

fn main() {
    println!("up to {ROOM} entries on a page\n");
    println!(
        "{:>10}  {:<18} {:>13} {:>13}",
        "names", "pages on each step", "to find one", "to walk"
    );
    for n in [100, 1_000, 10_000, 100_000, 1_000_000, 10_000_000] {
        let tree = build(1..=n);
        let steps = tree.steps();
        tree.looks();
        tree.find(n / 3, n / 3);
        let one = tree.looks();
        let shown: Vec<String> = steps.iter().map(ToString::to_string).collect();
        println!("{n:>10}  {:<18} {one:>13} {:>13}", shown.join(" "), n.div_ceil(157));
    }

    println!("\na million names, and the order in which they came");
    for (order, tree) in
        [("one after the other", build(1..=1_000_000)), ("in a mess", build(shuffled(1_000_000)))]
    {
        let leaves = tree.steps()[tree.steps().len() - 1];
        let full = 100.0 * 1_000_000.0 / (leaves * ROOM) as f64;
        println!("{order:<20} {leaves:>6} leaves, {full:.0} of 100 places in them are used");
    }

    let tree = build(shuffled(1_000_000));
    tree.looks();
    let found = tree.find(500_000, 503_543).len();
    println!("\n{found} names that stand next to each other: {} pages", tree.looks());
}
