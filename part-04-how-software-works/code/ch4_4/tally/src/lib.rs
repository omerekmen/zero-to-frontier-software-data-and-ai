//! Counts how often each line comes, and finds the most frequent ones.

use std::collections::HashMap;
use std::io::{self, BufRead};

pub type Counts = HashMap<Vec<u8>, u64>;

/// Adds the lines of `input` to `counts`. A line is a row of bytes: nobody promises good text.
pub fn count(mut input: impl BufRead, counts: &mut Counts) -> io::Result<()> {
    let mut line = Vec::new();
    while input.read_until(b'\n', &mut line)? > 0 {
        let text = line.strip_suffix(b"\n").unwrap_or(&line);
        match counts.get_mut(text) {
            Some(count) => *count += 1,
            None => _ = counts.insert(text.to_vec(), 1),
        }
        line.clear();
    }
    Ok(())
}

/// The `n` most frequent lines. If two come equally often, the alphabet decides.
pub fn top(counts: &Counts, n: usize) -> Vec<(u64, &[u8])> {
    let mut lines: Vec<_> = counts.iter().map(|(line, count)| (*count, line.as_slice())).collect();
    lines.sort_unstable_by(|a, b| b.0.cmp(&a.0).then(a.1.cmp(b.1)));
    lines.truncate(n);
    lines
}

#[cfg(test)]
mod tests {
    use super::*;

    fn counted(text: &[u8]) -> Counts {
        let mut counts = Counts::new();
        count(text, &mut counts).unwrap();
        counts
    }

    #[test]
    fn counts_and_orders() {
        let counts = counted(b"b\na\nb\nc\n");
        assert_eq!(top(&counts, 2), [(2, &b"b"[..]), (1, &b"a"[..])]);
    }

    #[test]
    fn the_last_line_may_have_no_end() {
        assert_eq!(top(&counted(b"a\na"), 9), [(2, &b"a"[..])]);
        assert!(counted(b"").is_empty());
        assert_eq!(top(&counted(b"\n\n"), 9), [(2, &b""[..])]);
    }

    #[test]
    fn a_line_need_not_be_good_text() {
        assert_eq!(top(&counted(b"\xff\n\xff\nok\n"), 1), [(2, &b"\xff"[..])]);
    }
}
