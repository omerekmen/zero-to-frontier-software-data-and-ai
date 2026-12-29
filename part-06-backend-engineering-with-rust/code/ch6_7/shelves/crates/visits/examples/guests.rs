//! 300 guests are on the phone. How many of them have their own thing among the first ten?
//!
//!     cargo run --release --example guests FOLDER
//!
//! `notes.py FOLDER` has written the notes of the drivers and the words of the guests.

use std::collections::HashMap;
use std::env;
use std::error::Error;
use std::fs;
use std::path::Path;
use visits::{each, middle};
use words::{Cards, is_small, stem, words};

/// Somebody who has lost this thing. It was found between the second and the third number.
struct Call {
    thing: u32,
    first: u32,
    last: u32,
    words: String,
}

fn main() -> Result<(), Box<dyn Error>> {
    let folder = env::args().nth(1).ok_or("a folder with notes.txt, please")?;
    let read = |name: &str| fs::read_to_string(Path::new(&folder).join(name));
    let notes = read("notes.txt")?;
    let notes = notes.lines().filter_map(|line| line.split_once('\t'));
    let notes =
        notes.map(|(thing, note)| Ok((thing.parse()?, note))).collect::<Result<Vec<_>, _>>();
    let notes: Vec<(u32, &str)> = notes.map_err(|why: std::num::ParseIntError| why)?;
    let calls =
        read("calls.txt")?.lines().map(call).collect::<Option<Vec<_>>>().ok_or("calls.txt")?;
    // Every word that has others beside it, and all of them. Only the beginnings of the words count.
    let same: HashMap<String, Vec<String>> = read("same.txt")?
        .lines()
        .map(|line| line.split('\t').map(stem).collect())
        .flat_map(|group: Vec<_>| group.clone().into_iter().map(move |word| (word, group.clone())))
        .collect();

    let (mut plain, mut short) = (Cards::default(), Cards::default());
    for (thing, note) in &notes {
        plain.add(*thing, words(note));
        short.add(*thing, words(note).map(|word| stem(&word)));
    }
    let text: usize = notes.iter().map(|(_, note)| note.len()).sum();
    println!("{} notes, {text} bytes", notes.len());
    println!(
        "{} cards, {} bytes. Without the ends of the words {} cards",
        plain.len(),
        plain.bytes(),
        short.len()
    );
    println!();

    // One question after the other, and each one understands a little more.
    let all = |call: &Call| words(&call.words).map(|word| vec![word]).collect::<Vec<_>>();
    let said = |call: &Call| words(&call.words).filter(|word| !is_small(word)).collect::<Vec<_>>();
    let large = |call: &Call| said(call).into_iter().map(|word| vec![word]).collect::<Vec<_>>();
    let ends = |call: &Call| said(call).iter().map(|word| vec![stem(word)]).collect::<Vec<_>>();
    let group = |word: &str| same.get(word).cloned().unwrap_or_else(|| vec![word.to_owned()]);
    let others = |call: &Call| said(call).iter().map(|word| group(&stem(word))).collect::<Vec<_>>();
    let forgive = |word: String| {
        let word = stem(&word);
        let mut meant: Vec<_> = short.meant(&word).into_iter().flat_map(group).collect();
        if meant.is_empty() {
            meant = group(&word); // he has made no slip
        }
        let slips: Vec<_> =
            meant.iter().flat_map(|word| short.slips(word)).map(str::to_owned).collect();
        meant.extend(slips); // but perhaps the driver has
        meant
    };
    let slips = |call: &Call| said(call).into_iter().map(forgive).collect::<Vec<_>>();

    println!("{:44}{:>12}{:>16}", "", "found", "microseconds");
    let show = |name: &str, find: &dyn Fn(&Call) -> Vec<(u32, f64)>| {
        let found =
            calls.iter().filter(|call| find(call).iter().any(|(thing, _)| *thing == call.thing));
        let found = found.count();
        let time =
            middle(21, || calls.iter().for_each(|call| drop(std::hint::black_box(find(call)))));
        println!(
            "{name:44}{:>12}{:>16.0}",
            format!("{found} of {}", calls.len()),
            each(time, calls.len())
        );
    };
    let days = |call: &Call| call.first..call.last + 1;
    show("every word gives a point", &|call| plain.count(&all(call), days(call), 10));
    show("small words give nothing", &|call| plain.count(&large(call), days(call), 10));
    show("a rare word gives more (BM25)", &|call| plain.find(&large(call), days(call), 10));
    show("the ends of the words do not matter", &|call| short.find(&ends(call), days(call), 10));
    show("other words for the same count, too", &|call| short.find(&others(call), days(call), 10));
    show("a slip is forgiven", &|call| short.find(&slips(call), days(call), 10));
    Ok(())
}

fn call(line: &str) -> Option<Call> {
    let mut parts = line.splitn(4, '\t');
    let mut number = || parts.next()?.parse().ok();
    let (thing, first, last) = (number()?, number()?, number()?);
    Some(Call { thing, first, last, words: parts.next()?.to_owned() })
}
