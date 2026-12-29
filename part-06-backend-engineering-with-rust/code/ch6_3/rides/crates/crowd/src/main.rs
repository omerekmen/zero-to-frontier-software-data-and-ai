//! `crowd PORT LETTER [name=value …]`: LETTER is a file, and `{n}` in it becomes a number.

use crowd::{Plan, run};
use std::error::Error;
use std::net::{Ipv4Addr, SocketAddr};
use std::time::Duration;
use std::{env, fs};

fn main() -> Result<(), Box<dyn Error>> {
    let args: Vec<String> = env::args().skip(1).collect();
    let [port, letter, more @ ..] = args.as_slice() else {
        return Err("crowd PORT LETTER [lines=64] [seconds=5] [warm=1] [rate=0] [ahead=1] \
                    [from=0] [to=1] [late=50]"
            .into());
    };
    let value = |name: &str, otherwise: u64| {
        let words = more.iter().filter_map(|word| word.split_once('='));
        words
            .filter(|word| word.0 == name)
            .map(|word| word.1.parse())
            .next()
            .unwrap_or(Ok(otherwise))
    };
    let plan = Plan {
        door: SocketAddr::from((Ipv4Addr::LOCALHOST, port.parse()?)),
        letter: fs::read_to_string(letter)?,
        numbers: (value("from", 0)?, value("to", 1)?.saturating_sub(value("from", 0)?)),
        lines: usize::try_from(value("lines", 64)?)?,
        ahead: usize::try_from(value("ahead", 1)?)?,
        rate: value("rate", 0)?,
        warm: Duration::from_secs(value("warm", 1)?),
        time: Duration::from_secs(value("seconds", 5)?),
        late: Duration::from_millis(value("late", 50)?),
    };
    println!("{}", serde_json::to_string(&run(&plan)?)?);
    Ok(())
}
