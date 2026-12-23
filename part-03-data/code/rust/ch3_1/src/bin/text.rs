//! Chapter 3.1: what "length" means for a string, in bytes, code points and visible characters.

use unicode_normalization::UnicodeNormalization;
use unicode_segmentation::UnicodeSegmentation;

fn main() {
    let samples = [
        ("cafe", "cafe"),
        ("café", "café"),
        ("euro sign", "€"),
        ("thumbs up", "👍"),
        ("family", "👨\u{200d}👩\u{200d}👧"),
    ];
    println!(
        "1. {:<10} {:>6} {:>12} {:>10}",
        "text", "bytes", "code points", "graphemes"
    );
    for (label, s) in samples {
        // len() counts bytes; chars() walks code points; graphemes() groups what a reader sees as one character
        println!(
            "   {:<10} {:>6} {:>12} {:>10}",
            label,
            s.len(),
            s.chars().count(),
            s.graphemes(true).count()
        );
    }

    let nfc: String = "café".nfc().collect();
    let nfd: String = "café".nfd().collect();
    println!(
        "2. NFC {} bytes, NFD {} bytes; equal: {}; equal after NFC: {}",
        nfc.len(),
        nfd.len(),
        nfc == nfd,
        nfd.nfc().collect::<String>() == nfc
    );
    let lower = "İstanbul".to_lowercase();
    println!(
        "3. \"İstanbul\".to_lowercase() has {} code points; the first two are {:?}",
        lower.chars().count(),
        lower
            .chars()
            .take(2)
            .map(|c| format!("U+{:04X}", c as u32))
            .collect::<Vec<_>>()
    );
    // Slicing a str takes byte positions; a position inside a character is an error, not a wrong answer
    let word = "café";
    println!(
        "4. \"café\".get(0..4) = {:?}, .get(0..5) = {:?}",
        word.get(0..4),
        word.get(0..5)
    );
}
