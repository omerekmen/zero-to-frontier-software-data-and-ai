//! Chapter 2.7: ownership, moves, clones and borrows.

fn total_len(names: &[String]) -> usize {
    names.iter().map(|n| n.len()).sum() // borrows: the caller keeps ownership
}

fn shout(name: &mut String) {
    name.push('!'); // a mutable borrow may change the value in place
}

fn consume(names: Vec<String>) -> usize {
    names.len() // takes ownership; the vector is freed when this function returns
}

fn main() {
    // 1. Assignment moves heap data: one owner at a time
    let a = String::from("Lisbon");
    let b = a; // `a` is moved into `b`; using `a` now is a compile error
    println!("1. b = {b}");

    // 2. Copy types (numbers, bool, char) are copied instead
    let x = 5;
    let y = x;
    println!("2. x = {x}, y = {y}");

    // 3. clone() makes an explicit deep copy
    let c = b.clone();
    println!(
        "3. b = {b}, c = {c}, different buffers: {}",
        b.as_ptr() != c.as_ptr()
    );

    // 4. Borrowing: shared references (&) for reading, one &mut for writing
    let mut cities = vec![String::from("Madrid"), String::from("Porto")];
    println!("4. total length {}", total_len(&cities));
    shout(&mut cities[0]);
    println!("   after shout: {cities:?}");

    // 5. Slices borrow part of a collection or string without copying
    let word = &cities[1][0..3];
    println!("5. first three letters of {}: {word}", cities[1]);

    // 6. Moving into a function ends our ownership
    let n = consume(cities);
    println!("6. consumed {n} names; `cities` can no longer be used");
}
