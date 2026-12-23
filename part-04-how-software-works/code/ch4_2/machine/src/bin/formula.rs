//! Shows every step from the text of a formula to the price.

use machine::{orders, parse, run, simplify, words};

fn main() -> Result<(), String> {
    let mut arguments = std::env::args().skip(1);
    let text = arguments.next().unwrap_or("300 + 25 + 95 * km".into());
    let km = arguments.next().map_or(4, |km| km.parse().expect("a number"));

    let words = words(&text);
    println!("Text:    {text}");
    println!("Words:   {words:?}");
    let tree = parse(&words)?;
    println!("Tree:    {tree:?}");
    let tree = simplify(tree);
    println!("Simpler: {tree:?}");
    let orders = orders(&tree);
    println!("Orders:  {orders:?}");
    println!("Price for {km} km: {}", run(&orders, km));
    Ok(())
}
