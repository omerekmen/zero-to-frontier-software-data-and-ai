//! How long does a thief need for one guess? One core, and each method as OWASP asks for it.

use sha2::{Digest, Sha256};
use std::hint::black_box;
use std::time::{Duration, Instant};

const SALT: &[u8; 16] = b"a salt for Clara";
/// So many passwords, a thief would like to try.
const WORDS: f64 = 1_000_000.0;
/// And so many colleagues stand in our list.
const PEOPLE: f64 = 214.0;
/// A graphics card has thousands of small cores, and all of them share this room, in KiB.
const CARD: f64 = 24.0 * 1024.0 * 1024.0;

/// How long does it take, one time? We try it for a second or two.
fn time(mut work: impl FnMut()) -> f64 {
    let (start, mut times) = (Instant::now(), 0_u32);
    while start.elapsed() < Duration::from_secs(2) {
        work();
        times += 1;
    }
    start.elapsed().as_secs_f64() / f64::from(times)
}

fn long(seconds: f64) -> String {
    const UNITS: [(f64, &str); 5] = [
        (31_557_600.0, "years"),
        (86_400.0, "days"),
        (3_600.0, "hours"),
        (60.0, "minutes"),
        (1.0, "seconds"),
    ];
    let (size, name) =
        UNITS.into_iter().find(|&(size, _)| seconds >= size).unwrap_or((1.0, "seconds"));
    format!("{:.1} {name}", seconds / size)
}

fn main() {
    let word = b"a grey hat and 14 oranges";
    let mut out = [0; 32];
    let argon = argon2::Argon2::new(
        argon2::Algorithm::Argon2id,
        argon2::Version::V0x13,
        argon2::Params::new(19 * 1024, 2, 1, None).expect("allowed"),
    );
    let much = scrypt::Params::new(17, 8, 1).expect("allowed");
    let rows: [(&str, f64, bool, f64); 5] = [
        (
            "SHA-256, no salt",
            0.0,
            false,
            time(|| {
                black_box(Sha256::digest(black_box(word)));
            }),
        ),
        (
            "PBKDF2, 600,000 times",
            0.0,
            true,
            time(|| {
                pbkdf2::pbkdf2_hmac::<Sha256>(black_box(word), SALT, 600_000, &mut out);
            }),
        ),
        (
            "bcrypt, cost 10",
            4.0,
            true,
            time(|| {
                black_box(bcrypt::hash_with_salt(black_box(word), 10, *SALT).expect("allowed"));
            }),
        ),
        (
            "scrypt, 2^17",
            128.0 * 1024.0,
            true,
            time(|| {
                scrypt::scrypt(black_box(word), SALT, &much, &mut out).expect("allowed");
            }),
        ),
        (
            "Argon2id, 19 MiB, 2 times",
            19.0 * 1024.0,
            true,
            time(|| {
                argon.hash_password_into(black_box(word), SALT, &mut out).expect("allowed");
            }),
        ),
    ];
    println!(
        "{:27}{:>12}{:>22}{:>12}{:>18}",
        "", "one guess", "a million words", "room for", "of them fit"
    );
    println!(
        "{:27}{:>12}{:>22}{:>12}{:>18}",
        "", "on one core", "against 214 people", "one guess", "into 24 GiB"
    );
    for (name, room, salted, seconds) in rows {
        // Without salt, one guess is good for all of them.
        let all = WORDS * seconds * if salted { PEOPLE } else { 1.0 };
        let one = if seconds < 1e-4 {
            format!("{:.2} µs", seconds * 1e6)
        } else {
            format!("{:.0} ms", seconds * 1e3)
        };
        let (kib, fit) = match room {
            0.0 => ("-".to_owned(), "-".to_owned()),
            room if room < 1024.0 => (format!("{room} KiB"), format!("{:.0}", CARD / room)),
            room => (format!("{} MiB", room / 1024.0), format!("{:.0}", CARD / room)),
        };
        println!("{name:27}{one:>12}{:>22}{kib:>12}{fit:>18}", long(all));
    }
}
