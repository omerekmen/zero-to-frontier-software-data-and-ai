//! A message is checked once, when it arrives. Whoever holds a `Message` can trust its form.

use std::fmt;
use std::net::{Ipv4Addr, Ipv6Addr};

/// Why a message was refused.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub enum Broken {
    /// It ends in the middle of something.
    TooShort,
    /// A byte that is neither the length of a part nor a pointer.
    BadLength,
    /// A pointer that does not lead backwards.
    BadPointer,
    /// A name with more than 255 bytes.
    NameTooLong,
    /// Not exactly one question.
    BadQuestion,
}

/// Goes through the bytes from left to right, and never beyond their end.
#[derive(Clone, Copy)]
struct Reader<'a> {
    message: &'a [u8],
    place: usize,
}

impl<'a> Reader<'a> {
    fn take(&mut self, length: usize) -> Result<&'a [u8], Broken> {
        let rest = self.message.get(self.place..).ok_or(Broken::TooShort)?;
        let part = rest.get(..length).ok_or(Broken::TooShort)?;
        self.place += length;
        Ok(part)
    }

    fn byte(&mut self) -> Result<u8, Broken> {
        Ok(self.take(1)?[0])
    }

    fn number(&mut self) -> Result<u16, Broken> {
        Ok(u16::from_be_bytes([self.byte()?, self.byte()?]))
    }

    /// Checks a name, and goes to the place behind it.
    fn name(&mut self) -> Result<Name<'a>, Broken> {
        let name = Name { message: self.message, place: self.place };
        let mut lowest = self.place;
        let mut behind = None;
        let mut size = 1;
        loop {
            match self.byte()? {
                0 => break,
                length @ 1..=63 => {
                    self.take(length.into())?;
                    size += 1 + usize::from(length);
                    if size > 255 {
                        return Err(Broken::NameTooLong);
                    }
                }
                64..=191 => return Err(Broken::BadLength),
                high @ 192.. => {
                    let place = pointer(high, self.byte()?);
                    if place >= lowest {
                        return Err(Broken::BadPointer);
                    }
                    behind.get_or_insert(self.place);
                    lowest = place;
                    self.place = place;
                }
            }
        }
        self.place = behind.unwrap_or(self.place);
        Ok(name)
    }

    fn record(&mut self) -> Result<Record<'a>, Broken> {
        let name = self.name()?;
        let kind = self.number()?;
        let _group = self.number()?;
        let ttl = u32::from(self.number()?) << 16 | u32::from(self.number()?);
        let length = self.number()?;
        let mut inside = *self;
        let raw = self.take(length.into())?;
        let value = match kind {
            1 => Value::V4(Ipv4Addr::from(<[u8; 4]>::try_from(raw).or(Err(Broken::TooShort))?)),
            28 => Value::V6(Ipv6Addr::from(<[u8; 16]>::try_from(raw).or(Err(Broken::TooShort))?)),
            2 | 5 => Value::Name(inside.name()?),
            15 => Value::Mail(inside.number()?, inside.name()?),
            _ => Value::Other(raw),
        };
        Ok(Record { name, kind, ttl, value })
    }
}

fn pointer(high: u8, low: u8) -> usize {
    u16::from_be_bytes([high & 0x3f, low]).into()
}

/// A name in a message. It copies nothing: it only knows where to look.
#[derive(Clone, Copy)]
pub struct Name<'a> {
    message: &'a [u8],
    place: usize,
}

impl<'a> Name<'a> {
    /// The parts of the name, from left to right.
    pub fn labels(self) -> impl Iterator<Item = &'a [u8]> {
        let mut place = self.place;
        std::iter::from_fn(move || {
            loop {
                let length = usize::from(*self.message.get(place)?);
                match length {
                    0 => return None,
                    1..=63 => {
                        let label = self.message.get(place + 1..place + 1 + length);
                        place += 1 + length;
                        return label;
                    }
                    _ => place = pointer(length as u8, *self.message.get(place + 1)?),
                }
            }
        })
    }
}

impl fmt::Display for Name<'_> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        if self.labels().next().is_none() {
            return f.write_str(".");
        }
        for label in self.labels() {
            write!(f, "{}.", label.escape_ascii())?;
        }
        Ok(())
    }
}

pub enum Value<'a> {
    V4(Ipv4Addr),
    V6(Ipv6Addr),
    Name(Name<'a>),
    Mail(u16, Name<'a>),
    Other(&'a [u8]),
}

pub struct Record<'a> {
    pub name: Name<'a>,
    pub kind: u16,
    pub ttl: u32,
    pub value: Value<'a>,
}

/// A question or an answer, still in the bytes in which it arrived.
pub struct Message<'a> {
    pub number: u16,
    pub flags: u16,
    pub name: Name<'a>,
    pub kind: u16,
    records: Reader<'a>,
    count: usize,
}

impl<'a> Message<'a> {
    /// Checks everything. After this, nothing in the message can surprise us.
    pub fn read(message: &'a [u8]) -> Result<Self, Broken> {
        let mut reader = Reader { message, place: 0 };
        let number = reader.number()?;
        let flags = reader.number()?;
        if reader.number()? != 1 {
            return Err(Broken::BadQuestion);
        }
        let mut count = 0;
        for _ in 0..3 {
            count += usize::from(reader.number()?);
        }
        let name = reader.name()?;
        let kind = reader.number()?;
        let _group = reader.number()?;
        let records = reader;
        for _ in 0..count {
            reader.record()?;
        }
        Ok(Self { number, flags, name, kind, records, count })
    }

    /// The place behind the question, where the records begin.
    pub fn question_end(&self) -> usize {
        self.records.place
    }

    /// All records, one after the other.
    pub fn records(&self) -> impl Iterator<Item = Record<'a>> {
        let mut reader = self.records;
        (0..self.count).map_while(move |_| reader.record().ok())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const HEAD: [u8; 12] = [0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0];

    fn read(tail: &[u8]) -> Option<Broken> {
        Message::read(&[&HEAD, tail].concat()).err()
    }

    #[test]
    fn a_name_that_points_to_itself() {
        assert_eq!(read(&[0xc0, 12, 0, 1, 0, 1]), Some(Broken::BadPointer));
    }

    #[test]
    fn a_name_that_promises_more_than_it_has() {
        assert_eq!(read(&[63, b'a', b'b']), Some(Broken::TooShort));
        assert_eq!(read(&[100, b'a', b'b']), Some(Broken::BadLength));
    }

    #[test]
    fn a_name_of_exactly_255_bytes() {
        let part = [&[63][..], &[b'a'; 63]].concat();
        let long = [part.repeat(3), vec![61], vec![b'b'; 61], vec![0, 0, 1, 0, 1]].concat();
        assert_eq!(read(&long), None);
        let longer = [part.repeat(4), vec![0, 0, 1, 0, 1]].concat();
        assert_eq!(read(&longer), Some(Broken::NameTooLong));
    }

    #[test]
    fn an_answer_with_a_pointer() {
        let answer = include_bytes!("../samples/address.bin");
        let message = Message::read(answer).unwrap();
        assert_eq!(message.name.to_string(), "rides.example.");
        let record = message.records().next().unwrap();
        assert_eq!((record.name.to_string().as_str(), record.ttl), ("rides.example.", 3600));
        assert!(
            matches!(record.value, Value::V4(address) if address.octets() == [198, 51, 100, 10])
        );
    }
}
