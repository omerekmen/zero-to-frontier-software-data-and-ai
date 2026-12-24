//! Ten million broken messages. None of them may stop the program or keep it busy for ever.

use names::dice::Dice;
use names::message::{Message, Value};
use std::collections::BTreeMap;
use std::time::Instant;

const SAMPLES: [&[u8]; 4] = [
    include_bytes!("../../samples/address.bin"),
    include_bytes!("../../samples/sign.bin"),
    include_bytes!("../../samples/mail.bin"),
    include_bytes!("../../samples/start.bin"),
];
const ROUNDS: usize = 10_000_000;

fn main() {
    let mut dice = Dice(47);
    let mut results = BTreeMap::new();
    let mut letters = 0;
    let start = Instant::now();
    for _ in 0..ROUNDS {
        let mut data = SAMPLES[dice.below(4)].to_vec();
        if dice.below(4) == 0 {
            data.truncate(dice.below(data.len()));
        }
        for _ in 0..data.len().min(1 + dice.below(4)) {
            let place = dice.below(data.len());
            data[place] = dice.below(256) as u8;
        }
        let result = Message::read(&data).map(|message| {
            // It has passed the door, so now we really use it.
            letters += message.name.labels().map(<[u8]>::len).sum::<usize>();
            for record in message.records() {
                if let Value::Name(name) | Value::Mail(_, name) = record.value {
                    letters += name.labels().map(<[u8]>::len).sum::<usize>();
                }
            }
        });
        *results.entry(result.err()).or_insert(0) += 1;
    }
    let seconds = start.elapsed().as_secs_f64();
    println!("{ROUNDS} damaged messages:");
    for (result, count) in results {
        let title = result.map_or("can still be read".into(), |broken| format!("{broken:?}"));
        println!("{count:10}  {title}");
    }
    println!("{letters} letters in the names that we have read");
    eprintln!("{seconds:.1} seconds");
}
