//! The old program, word for word in Rust: one function for everything, and an error that is silent.

use std::fmt::Write;

pub fn calc(l: &str) -> String {
    let mut t = 0;
    let mut n = 0;
    let mut s = String::new();
    for d in l.lines().skip(1) {
        let x: Vec<&str> = d.split(',').collect();
        if x[3] == "done" {
            let mut x2 =
                if x[1] == "airport" { 2000 } else { 325 + x[2].parse::<u64>().unwrap_or(0) * 95 };
            let h: u8 = x[0][11..13].parse().unwrap_or(0);
            if !(6..22).contains(&h) {
                x2 = x2 * 125 / 100;
            }
            n += 1;
            t += x2;
            let _ = writeln!(s, "{} {:8.2}", x[0], x2 as f64 / 100.0);
        } else if x[4].parse::<u64>().unwrap_or(0) > 300 {
            let x2 = 300;
            t += x2;
            let _ = writeln!(s, "{} {:8.2}", x[0], x2 as f64 / 100.0);
        }
    }
    if n >= 20 {
        t = t * 90 / 100;
    }
    let _ = writeln!(s, "to pay {:18.2}", t as f64 / 100.0);
    s
}
