//! A visitor sends one byte after the other. How much work has our server, only to listen?

use server::talk::{Question, Reply, Step, Talk};
use std::time::Instant;

fn main() {
    let head = format!("GET / HTTP/1.1\r\nHost: a\r\nName: {}\r\n\r\n", "a".repeat(16_000));
    let post = "POST / HTTP/1.1\r\nHost: a\r\nContent-Length: 1000000\r\n\r\n";
    let body = post.to_string() + &"a".repeat(1_000_000);
    for (name, letter) in [("a long head", head), ("a long body", body)] {
        let (mut talk, mut out) = (Talk::default(), Vec::new());
        let begin = Instant::now();
        let steps: Vec<Step> = letter
            .bytes()
            .map(|byte| {
                talk.hear(&[byte]);
                talk.next(&|_: &Question| Reply::text(200, "9.33\n"), &mut out)
            })
            .collect();
        let ms = begin.elapsed().as_secs_f64() * 1e3;
        assert!(steps.iter().filter(|step| **step == Step::Send).count() == 1);
        println!("{name}: {:9} bytes one by one, {ms:6.1} ms", letter.len());
    }
}
