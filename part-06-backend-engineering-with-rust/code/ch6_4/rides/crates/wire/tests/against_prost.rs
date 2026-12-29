//! Do we read the same as prost? Two hundred thousand letters say so, and most of them are broken.

use prost::Message as _;
use proto::{Price, Thing};
use std::str::from_utf8;
use wire::{Broken, Fields, Is, Message, open, zigzag};

fn read_price(signs: &[u8], price: &mut Price) -> Result<(), Broken> {
    for field in Fields(signs) {
        match field? {
            (1, Is::Number(n)) => price.amount = n as u32, // too large ones are cut, as in prost
            (2, Is::Signs(text)) => price.currency = from_utf8(text).map_err(|_| Broken)?.into(),
            (1 | 2, _) => return Err(Broken),
            _ => {} // a field that we do not know
        }
    }
    Ok(())
}

fn read(signs: &[u8]) -> Result<Thing, Broken> {
    let mut thing = Thing::default();
    let text = |signs| from_utf8(signs).map(str::to_owned).map_err(|_| Broken);
    for field in Fields(signs) {
        match field? {
            (1, Is::Signs(signs)) => thing.number = text(signs)?,
            (2, Is::Number(n)) => thing.kind = n as i32,
            (3, Is::Signs(signs)) => thing.what = text(signs)?,
            (4, Is::Signs(signs)) => thing.found_on = text(signs)?,
            // If a message comes twice, the second one does not replace the first one. They are
            // put together, field by field.
            (5, Is::Signs(signs)) => read_price(signs, thing.price.get_or_insert_default())?,
            (1..=5, _) => return Err(Broken),
            _ => {}
        }
    }
    Ok(thing)
}

fn write(thing: &Thing) -> Vec<u8> {
    let mut message = Message::default()
        .text(1, &thing.number)
        .number(2, thing.kind as u64)
        .text(3, &thing.what)
        .text(4, &thing.found_on);
    if let Some(Price { amount, currency }) = &thing.price {
        let price = Message::default().number(1, (*amount).into()).text(2, currency);
        message = message.message(5, &price);
    }
    message.done()
}

fn hat() -> Thing {
    Thing {
        number: "5".into(),
        kind: 5,
        what: "grey hat, size é".into(),
        found_on: "2026-12-11".into(),
        price: Some(Price { amount: 830, currency: "EUR".into() }),
    }
}

/// Numbers that look like accidents, but they are the same every time.
struct Dice(u64);

impl Dice {
    fn below(&mut self, limit: usize) -> usize {
        self.0 = self.0.wrapping_mul(6_364_136_223_846_793_005).wrapping_add(1_442_695_040_888_963);
        (self.0 >> 33) as usize % limit
    }
}

#[test]
fn we_write_the_same_as_prost() {
    assert_eq!(write(&hat()), hat().encode_to_vec());
    assert_eq!(write(&Thing::default()), b"");
    let free = Thing { price: Some(Price::default()), ..Default::default() };
    assert_eq!(write(&free), free.encode_to_vec()); // it is there, and it is empty
}

#[test]
fn we_read_the_same_as_prost() {
    let mut dice = Dice(64);
    let (mut good, mut broken) = (0, 0);
    for _ in 0..200_000 {
        let mut letter = hat().encode_to_vec();
        for _ in 0..=dice.below(3) {
            let place = dice.below(letter.len());
            match dice.below(4) {
                0 => letter[place] = dice.below(256) as u8,
                1 => letter.truncate(place + 1),
                2 => letter.insert(place, dice.below(256) as u8),
                _ => letter.extend_from_within(place..),
            }
        }
        let (ours, theirs) = (read(&letter), Thing::decode(&letter[..]));
        match (ours, theirs) {
            (Ok(ours), Ok(theirs)) => {
                assert_eq!(ours, theirs, "{letter:?}");
                good += 1;
            }
            (Err(Broken), Err(_)) => broken += 1,
            (ours, theirs) => panic!("{letter:?}: we say {ours:?}, and prost says {theirs:?}"),
        }
    }
    println!("{good} good letters, and {broken} broken ones");
    assert!(good > 10_000 && broken > 100_000);
}

#[test]
fn a_length_is_only_a_claim() {
    let four_gigabytes = [0, 0xff, 0xff, 0xff, 0xff, 1, 2, 3];
    assert_eq!(open(&mut &four_gigabytes[..], 4_096), Err(Broken));
    let mut inside = vec![0x0a, 0xff, 0xff, 0xff, 0xff, 0x0f]; // field 1 has four gigabytes
    inside.push(b'5');
    assert_eq!(Fields(&inside).next(), Some(Err(Broken)));
}

#[test]
fn letters_can_arrive_in_pieces() {
    let line = [write(&hat()), vec![]].map(|m| {
        let length = u32::try_from(m.len()).expect("short");
        [&[0], &length.to_be_bytes()[..], &m].concat()
    });
    let line = line.concat();
    for cut in 0..line.len() {
        let (mut arrived, mut heard) = (&line[..cut], 0);
        while let Ok(Some(_)) = open(&mut arrived, 4_096) {
            heard += 1;
        }
        assert_eq!(heard, usize::from(cut >= line.len() - 5));
    }
    let mut all = &line[..];
    assert_eq!(open(&mut all, 4_096).map(|m| m.map(read)), Ok(Some(Ok(hat()))));
    assert_eq!(open(&mut all, 4_096), Ok(Some(&[][..]))); // an empty message is a message
    assert_eq!(open(&mut all, 4_096), Ok(None));
}

#[test]
fn small_numbers_stay_small() {
    assert_eq!([0, -1, 1, -2, 2, i32::MIN].map(zigzag), [0, 1, 2, 3, 4, u64::from(u32::MAX)]);
}
