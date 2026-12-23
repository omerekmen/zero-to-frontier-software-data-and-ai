//! A compiler in miniature: it turns the text of a formula into orders for a small machine.

use std::iter::Peekable;

/// A formula as a tree: what is computed first stands deepest.
#[derive(Debug, Clone, PartialEq)]
pub enum Tree {
    Number(i64),
    Km,
    Add(Box<Tree>, Box<Tree>),
    Multiply(Box<Tree>, Box<Tree>),
}

/// One order for a machine that keeps its numbers on a pile.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Order {
    Push(i64),
    PushKm,
    Add,
    Multiply,
}

/// Step 1: cuts the text into words. "95*km" becomes "95", "*" and "km".
pub fn words(text: &str) -> Vec<String> {
    let mut spaced = String::new();
    for c in text.chars() {
        match c {
            '+' | '*' | '(' | ')' => spaced.extend([' ', c, ' ']),
            _ => spaced.push(c),
        }
    }
    spaced.split_whitespace().map(String::from).collect()
}

/// Step 2: finds out what belongs together, and builds the tree.
pub fn parse(words: &[String]) -> Result<Tree, String> {
    let mut rest = words.iter().map(String::as_str).peekable();
    let tree = sum(&mut rest)?;
    match rest.next() {
        None => Ok(tree),
        Some(word) => Err(format!("{word:?} is not expected here")),
    }
}

/// A sum of products: `*` binds more tightly than `+`, because it is handled deeper.
fn sum<'a>(rest: &mut Peekable<impl Iterator<Item = &'a str>>) -> Result<Tree, String> {
    let mut left = product(rest)?;
    while rest.next_if_eq(&"+").is_some() {
        left = Tree::Add(Box::new(left), Box::new(product(rest)?));
    }
    Ok(left)
}

fn product<'a>(rest: &mut Peekable<impl Iterator<Item = &'a str>>) -> Result<Tree, String> {
    let mut left = value(rest)?;
    while rest.next_if_eq(&"*").is_some() {
        left = Tree::Multiply(Box::new(left), Box::new(value(rest)?));
    }
    Ok(left)
}

fn value<'a>(rest: &mut Peekable<impl Iterator<Item = &'a str>>) -> Result<Tree, String> {
    match rest.next() {
        Some("km") => Ok(Tree::Km),
        Some("(") => {
            let inside = sum(rest)?;
            rest.next_if_eq(&")").ok_or("a bracket is still open")?;
            Ok(inside)
        }
        Some(word) => match word.parse() {
            Ok(number) => Ok(Tree::Number(number)),
            Err(_) => Err(format!("{word:?} is unknown")),
        },
        None => Err("the formula ends too early".into()),
    }
}

/// Step 3: computes now what does not depend on `km`, so that nobody has to do it later.
pub fn simplify(tree: Tree) -> Tree {
    match tree {
        Tree::Add(a, b) => match (simplify(*a), simplify(*b)) {
            (Tree::Number(a), Tree::Number(b)) => Tree::Number(a + b),
            (a, b) => Tree::Add(Box::new(a), Box::new(b)),
        },
        Tree::Multiply(a, b) => match (simplify(*a), simplify(*b)) {
            (Tree::Number(a), Tree::Number(b)) => Tree::Number(a * b),
            (a, b) => Tree::Multiply(Box::new(a), Box::new(b)),
        },
        leaf => leaf,
    }
}

/// Step 4: writes the orders, the deepest part of the tree first.
pub fn orders(tree: &Tree) -> Vec<Order> {
    let two = |a, b, last| [orders(a), orders(b), vec![last]].concat();
    match tree {
        Tree::Number(n) => vec![Order::Push(*n)],
        Tree::Km => vec![Order::PushKm],
        Tree::Add(a, b) => two(a, b, Order::Add),
        Tree::Multiply(a, b) => two(a, b, Order::Multiply),
    }
}

/// All four steps.
pub fn compile(text: &str) -> Result<Vec<Order>, String> {
    Ok(orders(&simplify(parse(&words(text))?)))
}

/// The machine. It takes one order after the other, and keeps the numbers on a pile.
pub fn run(orders: &[Order], km: i64) -> i64 {
    let mut pile = [0; 16];
    let mut height = 0;
    for order in orders {
        match order {
            Order::Push(n) => {
                pile[height] = *n;
                height += 1;
            }
            Order::PushKm => {
                pile[height] = km;
                height += 1;
            }
            Order::Add => {
                height -= 1;
                pile[height - 1] += pile[height];
            }
            Order::Multiply => {
                height -= 1;
                pile[height - 1] *= pile[height];
            }
        }
    }
    pile[0]
}

/// Without a machine: walks through the whole tree for every new `km`.
pub fn walk(tree: &Tree, km: i64) -> i64 {
    match tree {
        Tree::Number(n) => *n,
        Tree::Km => km,
        Tree::Add(a, b) => walk(a, km) + walk(b, km),
        Tree::Multiply(a, b) => walk(a, km) * walk(b, km),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn price(text: &str, km: i64) -> Result<i64, String> {
        Ok(run(&compile(text)?, km))
    }

    #[test]
    fn multiplication_comes_first() {
        assert_eq!(price("325 + 95 * km", 4), Ok(705));
        assert_eq!(price("(325 + 95) * km", 4), Ok(1680));
        assert_eq!(price("2*3+4*(5+km)", 1), Ok(30));
    }

    #[test]
    fn what_is_known_is_computed_only_once() {
        let short = compile("325 + 95 * km").unwrap();
        assert_eq!(compile("300 + 5 * 5 + 95 * km").unwrap(), short);
        assert_eq!(short.len(), 5);
    }

    #[test]
    fn both_ways_give_the_same_price() {
        let tree = parse(&words("7 * km + km * (km + 2) + 1")).unwrap();
        for km in -3..50 {
            assert_eq!(walk(&tree, km), run(&orders(&tree), km));
        }
    }

    #[test]
    fn mistakes_are_explained() {
        assert_eq!(price("325 +", 1), Err("the formula ends too early".into()));
        assert_eq!(price("(1 + km", 1), Err("a bracket is still open".into()));
        assert_eq!(price("95 km", 1), Err("\"km\" is not expected here".into()));
        assert_eq!(price("95 * miles", 1), Err("\"miles\" is unknown".into()));
    }
}
