//! Can we rely on the tower? Here, the database is only somebody who says every sign once more.

use std::io::{Read, Write};
use std::net::TcpStream;
use std::os::unix::net::UnixListener;
use std::time::{Duration, Instant};
use std::{env, fs, io, process, thread};
use tower::{Count, Tower};

fn echo(name: &str) -> io::Result<std::path::PathBuf> {
    let folder = env::temp_dir().join(format!("tower-{}-{name}", process::id()));
    fs::create_dir_all(&folder)?;
    let door = UnixListener::bind(folder.join(".s.PGSQL.5432"))?;
    thread::spawn(move || {
        for mut line in door.incoming().flatten() {
            thread::spawn(move || {
                let mut sign = [0];
                while line.read_exact(&mut sign).is_ok() && line.write_all(&sign).is_ok() {}
            });
        }
    });
    Ok(folder)
}

#[test]
fn it_counts_flights_and_not_letters() -> io::Result<()> {
    let folder = echo("counts")?;
    let tower = Tower::open(&folder, Duration::ZERO)?;
    let mut line = TcpStream::connect(("127.0.0.1", tower.port()))?;
    let mut back = [0; 3];
    for _ in 0..3 {
        line.write_all(b"a")?;
        line.read_exact(&mut back[..1])?;
    }
    assert_eq!(tower.count(), Count { lines: 1, flights: 3, there: 3, back: 3 });
    line.write_all(b"abc")?;
    line.read_exact(&mut back)?;
    let count = tower.count();
    assert_eq!((count.lines, count.there, count.back), (0, 3, 3));
    assert_eq!(count.flights, 1);
    fs::remove_dir_all(folder)
}

#[test]
fn it_makes_the_way_longer() -> io::Result<()> {
    let folder = echo("far")?;
    let tower = Tower::open(&folder, Duration::from_millis(20))?;
    let mut line = TcpStream::connect(("127.0.0.1", tower.port()))?;
    let begin = Instant::now();
    line.write_all(b"a")?;
    line.read_exact(&mut [0])?;
    assert!(begin.elapsed() >= Duration::from_millis(20));
    fs::remove_dir_all(folder)
}
