//! The second language by hand: numbers instead of names, and a length in front of everything.
//!
//! In chapter 5.10, we have done this in Python. Here, the signs come from a stranger. So a length
//! is only a claim, and nobody gets room for something that is not there.

/// It is not what it says it is.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Broken;

/// What stands in a field?
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Is<'a> {
    /// Kind 0: a number.
    Number(u64),
    /// Kind 2: so many signs. They are a text, or another message.
    Signs(&'a [u8]),
    /// Kinds 1 and 5: always eight signs, or always four. We only have to step over them.
    Fixed(&'a [u8]),
}

/// Reads one field after the other. Whoever does not know a number can step over it.
#[derive(Debug, Clone)]
pub struct Fields<'a>(pub &'a [u8]);

impl<'a> Fields<'a> {
    /// Seven bits in every sign. The eighth one says that there is more.
    fn number(&mut self) -> Result<u64, Broken> {
        let mut number = 0;
        for place in (0..64).step_by(7) {
            let (&sign, rest) = self.0.split_first().ok_or(Broken)?;
            self.0 = rest;
            let bits = u64::from(sign & 127);
            if place == 63 && bits > 1 {
                return Err(Broken); // there is no room for them any more
            }
            number |= bits << place;
            if sign < 128 {
                return Ok(number);
            }
        }
        Err(Broken) // ten signs, and still no end
    }

    /// Are so many signs really there? We only point to them, so a lie costs us nothing.
    fn signs(&mut self, length: u64) -> Result<&'a [u8], Broken> {
        let length = usize::try_from(length).map_err(|_| Broken)?;
        let (signs, rest) = self.0.split_at_checked(length).ok_or(Broken)?;
        self.0 = rest;
        Ok(signs)
    }

    fn field(&mut self) -> Result<(u64, Is<'a>), Broken> {
        let head = self.number()?;
        let is = match head & 7 {
            0 => Is::Number(self.number()?),
            1 => Is::Fixed(self.signs(8)?),
            2 => {
                let length = self.number()?;
                Is::Signs(self.signs(length)?)
            }
            5 => Is::Fixed(self.signs(4)?),
            _ => return Err(Broken),
        };
        match head >> 3 {
            0 => Err(Broken), // the numbers begin with 1
            number => Ok((number, is)),
        }
    }
}

impl<'a> Iterator for Fields<'a> {
    type Item = Result<(u64, Is<'a>), Broken>;

    fn next(&mut self) -> Option<Self::Item> {
        if self.0.is_empty() {
            return None;
        }
        let field = self.field();
        if field.is_err() {
            self.0 = &[]; // after a mistake, nobody knows any more where he is
        }
        Some(field)
    }
}

/// A message, while we write it. 0 and an empty text are not written. Whoever reads it finds
/// nothing, and takes 0 or an empty text for it.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct Message(Vec<u8>);

impl Message {
    fn varint(&mut self, mut number: u64) {
        while number > 127 {
            self.0.push((number & 127) as u8 | 128);
            number >>= 7;
        }
        self.0.push(number as u8);
    }

    /// A number, if it is not 0.
    #[must_use]
    pub fn number(self, field: u64, number: u64) -> Self {
        if number == 0 { self } else { self.said(field, number) }
    }

    /// A number that somebody has really said, even if it is 0.
    #[must_use]
    pub fn said(mut self, field: u64, number: u64) -> Self {
        self.varint(field << 3);
        self.varint(number);
        self
    }

    /// A text, if it is not empty.
    #[must_use]
    pub fn text(self, field: u64, text: &str) -> Self {
        if text.is_empty() { self } else { self.signs(field, text.as_bytes()) }
    }

    /// A message inside of a message.
    #[must_use]
    pub fn message(self, field: u64, Self(inner): &Self) -> Self {
        self.signs(field, inner)
    }

    fn signs(mut self, field: u64, signs: &[u8]) -> Self {
        self.varint(field << 3 | 2);
        self.varint(signs.len() as u64);
        self.0.extend_from_slice(signs);
        self
    }

    /// Everything that is written.
    #[must_use]
    pub fn done(self) -> Vec<u8> {
        self.0
    }

    /// Around every message, gRPC puts five more signs: is it packed, and how long is it?
    #[must_use]
    pub fn envelope(self) -> Vec<u8> {
        let length = u32::try_from(self.0.len()).unwrap_or(u32::MAX);
        [&[0], length.to_be_bytes().as_slice(), &self.0].concat()
    }
}

/// Small numbers are short, but `-1` is a very large number for a computer. So the numbers change
/// their places: 0, -1, 1, -2, 2, and so on.
#[must_use]
pub fn zigzag(number: i32) -> u64 {
    u64::from(((number << 1) ^ (number >> 31)).cast_unsigned())
}

/// Takes the next message out of its envelope. `None` means that it is not all here yet.
///
/// # Errors
/// [`Broken`], if it is packed, or if it says that it is longer than `longest`. We know this
/// after five signs. So nobody has to wait for the rest.
pub fn open<'a>(arrived: &mut &'a [u8], longest: usize) -> Result<Option<&'a [u8]>, Broken> {
    let Some((&[packed, ref length @ ..], rest)) = arrived.split_first_chunk::<5>() else {
        return Ok(None);
    };
    let length = usize::try_from(u32::from_be_bytes(*length)).map_err(|_| Broken)?;
    if packed != 0 || length > longest {
        return Err(Broken);
    }
    let Some((message, rest)) = rest.split_at_checked(length) else { return Ok(None) };
    *arrived = rest;
    Ok(Some(message))
}
