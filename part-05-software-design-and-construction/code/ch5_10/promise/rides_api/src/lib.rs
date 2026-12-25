//! What Rides promises to other programs: the types, and how they travel.

/// Where a ride is. There may be more states in the next version.
#[non_exhaustive]
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum State {
    Waiting,
    OnTheWay,
    Arrived,
    Cancelled,
}

/// A ride as strangers see it. There may be more fields in the next version.
#[non_exhaustive]
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Ride {
    pub number: u64,
    /// A state that we know, or a number that nobody had thought of when this was built.
    pub state: Result<State, u64>,
    pub cents: u64,
}

/// This is not a ride.
#[derive(Debug, PartialEq, Eq)]
pub struct Broken;

impl From<u64> for Ride {
    /// A ride that has just been ordered.
    fn from(number: u64) -> Self {
        Self {
            number,
            state: Ok(State::Waiting),
            cents: 0,
        }
    }
}

impl TryFrom<u64> for State {
    type Error = u64;

    fn try_from(number: u64) -> Result<Self, u64> {
        match number {
            0 => Ok(Self::Waiting),
            1 => Ok(Self::OnTheWay),
            2 => Ok(Self::Arrived),
            3 => Ok(Self::Cancelled),
            unknown => Err(unknown),
        }
    }
}

impl Ride {
    /// Reads the fields 1, 2 and 3, and steps over everything else.
    ///
    /// # Errors
    /// If the bytes end too early.
    pub fn read(mut bytes: &[u8]) -> Result<Self, Broken> {
        let mut ride = Self::from(0);
        while !bytes.is_empty() {
            let tag = varint(&mut bytes)?;
            match (tag >> 3, tag & 7) {
                (1, 0) => ride.number = varint(&mut bytes)?,
                (2, 0) => ride.state = varint(&mut bytes)?.try_into(),
                (3, 0) => ride.cents = varint(&mut bytes)?,
                (_, 0) => _ = varint(&mut bytes)?,
                (_, 2) => {
                    let size = varint(&mut bytes)?.try_into().map_err(|_| Broken)?;
                    bytes = bytes.get(size..).ok_or(Broken)?;
                }
                _ => return Err(Broken),
            }
        }
        Ok(ride)
    }
}

/// Seven bits in every byte. The eighth one says that there is more.
fn varint(bytes: &mut &[u8]) -> Result<u64, Broken> {
    let mut found = 0;
    for shift in (0..64).step_by(7) {
        let (&first, rest) = bytes.split_first().ok_or(Broken)?;
        *bytes = rest;
        found |= u64::from(first & 127) << shift;
        if first < 128 {
            return Ok(found);
        }
    }
    Err(Broken)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_ride_is_seven_bytes_long() {
        let ride = Ride::read(&[0x08, 17, 0x10, 1, 0x18, 0x8d, 0x04]);
        let state = Ok(State::OnTheWay);
        assert_eq!(
            ride,
            Ok(Ride {
                number: 17,
                state,
                cents: 525
            })
        );
    }

    #[test]
    fn unknown_fields_are_stepped_over() {
        // field 4 is a number, and field 5 is a text
        let ride = Ride::read(&[0x20, 2, 0x08, 17, 0x2a, 3, b'B', b'e', b'n', 0x18, 1]);
        assert_eq!(ride.map(|ride| (ride.number, ride.cents)), Ok((17, 1)));
    }

    #[test]
    fn an_unknown_state_is_not_an_error() {
        let ride = Ride::read(&[0x10, 9]);
        assert_eq!(ride.map(|ride| ride.state), Ok(Err(9)));
    }

    #[test]
    fn a_ride_that_ends_too_early_is_broken() {
        for bytes in [&[0x08][..], &[0x08, 0x80], &[0x2a, 3, b'B'], &[0x0b]] {
            assert_eq!(Ride::read(bytes), Err(Broken));
        }
        assert_eq!(Ride::read(&[0x80; 11]), Err(Broken));
    }
}
