//! A strip of paper, and a pen that never rests. Every point has a moment and a value, and nobody
//! ever goes back to change one.
//!
//! The next moment is nearly always ten seconds later, and the next value is nearly the same. So it
//! is enough to write down what is different. [`Strip`] does this as Gorilla does it, the database in
//! memory that Facebook has described in 2015. [`Whole`] does it for whole numbers.

/// Room for single bits, one after the other.
#[derive(Debug, Clone, Default)]
pub struct Bits {
    words: Vec<u64>,
    len: usize,
}

impl Bits {
    /// Writes the last `count` bits of a number.
    pub fn push(&mut self, number: u64, count: u32) {
        for bit in (0..count).rev() {
            if self.len.is_multiple_of(64) {
                self.words.push(0);
            }
            self.words[self.len / 64] |= (number >> bit & 1) << (63 - self.len % 64);
            self.len += 1;
        }
    }

    /// Writes a small number with few bits. In front of it stand the signs that say how many.
    fn push_change(&mut self, change: i64, sizes: [u32; 3]) {
        if change == 0 {
            return self.push(0, 1);
        }
        for (n, size) in sizes.into_iter().enumerate() {
            let half = 1i64 << (size - 1);
            if (-half..half).contains(&change) {
                self.push((1 << (n + 2)) - 2, n as u32 + 2); // 10, 110 or 1110
                return self.push(change as u64, size);
            }
        }
        self.push(0b1111, 4);
        self.push(change as u64, 64);
    }

    /// How many bytes is this?
    #[must_use]
    pub const fn bytes(&self) -> usize {
        self.len.div_ceil(8)
    }
}

/// Somebody who reads the bits again, from the beginning.
#[derive(Debug, Clone)]
struct Reader<'a> {
    bits: &'a Bits,
    at: usize,
}

impl Reader<'_> {
    fn read(&mut self, count: u32) -> u64 {
        (0..count).fold(0, |number, _| {
            let bit = self.bits.words[self.at / 64] >> (63 - self.at % 64) & 1;
            self.at += 1;
            number << 1 | bit
        })
    }

    fn read_change(&mut self, sizes: [u32; 3]) -> i64 {
        if self.read(1) == 0 {
            return 0;
        }
        let size = sizes.into_iter().find(|_| self.read(1) == 0).unwrap_or(64);
        (self.read(size) << (64 - size)) as i64 >> (64 - size) // also the sign comes back
    }
}

/// The sizes of the paper: a moment comes up to 63, 255 or 2047 seconds too early or too late.
const MOMENTS: [u32; 3] = [7, 9, 12];
/// Whole numbers change by a few steps only.
const STEPS: [u32; 3] = [4, 8, 16];

/// Moments and values with a point in them, as in the paper about Gorilla.
#[derive(Debug, Clone, Default)]
pub struct Strip {
    bits: Bits,
    points: usize,
    at: i64,
    step: i64,
    value: u64,
    same: (u32, u32), // so many zeros stood in front of the last change, and so many behind it
}

impl Strip {
    /// Writes down one point. It has to be later than the last one.
    pub fn push(&mut self, at: i64, value: f64) {
        let value = value.to_bits();
        if self.points == 0 {
            self.bits.push(at as u64, 64);
            self.bits.push(value, 64);
            self.same = (64, 0);
        } else {
            let step = at - self.at;
            self.bits.push_change(step - self.step, MOMENTS);
            self.step = step;
            self.push_value(value ^ self.value);
        }
        (self.at, self.value, self.points) = (at, value, self.points + 1);
    }

    /// Two values lie on each other. Only where they are not the same, there is something to write.
    fn push_value(&mut self, other: u64) {
        if other == 0 {
            return self.bits.push(0, 1);
        }
        let (front, back) = (other.leading_zeros().min(31), other.trailing_zeros());
        if front >= self.same.0 && back >= self.same.1 {
            self.bits.push(0b10, 2); // it fits between the same zeros as the last time
        } else {
            self.same = (front, back);
            self.bits.push(0b11, 2);
            self.bits.push(u64::from(front), 5);
            self.bits.push(u64::from(64 - front - back - 1), 6);
        }
        self.bits.push(other >> self.same.1, 64 - self.same.0 - self.same.1);
    }

    /// Reads everything again.
    pub fn iter(&self) -> impl Iterator<Item = (i64, f64)> + '_ {
        let mut reader = Reader { bits: &self.bits, at: 0 };
        let (mut at, mut step, mut value, mut same) = (0, 0, 0, (0, 0));
        (0..self.points).map(move |n| {
            if n == 0 {
                (at, value) = (reader.read(64) as i64, reader.read(64));
                return (at, f64::from_bits(value));
            }
            step += reader.read_change(MOMENTS);
            at += step;
            if reader.read(1) == 1 {
                if reader.read(1) == 1 {
                    let (front, long) = (reader.read(5) as u32, reader.read(6) as u32 + 1);
                    same = (front, 64 - front - long);
                }
                value ^= reader.read(64 - same.0 - same.1) << same.1;
            }
            (at, f64::from_bits(value))
        })
    }

    /// How long is the strip?
    #[must_use]
    pub const fn bytes(&self) -> usize {
        self.bits.bytes()
    }
}

/// Moments and whole numbers. Whoever writes 213 instead of 21.3 needs much less room.
#[derive(Debug, Clone, Default)]
pub struct Whole {
    bits: Bits,
    points: usize,
    at: i64,
    step: i64,
    value: i64,
}

impl Whole {
    /// Writes down one point. It has to be later than the last one.
    pub fn push(&mut self, at: i64, value: i64) {
        if self.points == 0 {
            self.bits.push(at as u64, 64);
            self.bits.push(value as u64, 64);
        } else {
            let step = at - self.at;
            self.bits.push_change(step - self.step, MOMENTS);
            self.bits.push_change(value - self.value, STEPS);
            self.step = step;
        }
        (self.at, self.value, self.points) = (at, value, self.points + 1);
    }

    /// Reads everything again.
    pub fn iter(&self) -> impl Iterator<Item = (i64, i64)> + '_ {
        let mut reader = Reader { bits: &self.bits, at: 0 };
        let (mut at, mut step, mut value) = (0, 0, 0);
        (0..self.points).map(move |n| {
            if n == 0 {
                (at, value) = (reader.read(64) as i64, reader.read(64) as i64);
            } else {
                step += reader.read_change(MOMENTS);
                at += step;
                value += reader.read_change(STEPS);
            }
            (at, value)
        })
    }

    /// How long is the strip?
    #[must_use]
    pub const fn bytes(&self) -> usize {
        self.bits.bytes()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn points() -> Vec<(i64, f64)> {
        let mut dice = 3u64;
        let mut at = 1_798_500_000;
        (0..5_000)
            .map(|n| {
                dice = dice.wrapping_mul(6_364_136_223_846_793_005).wrapping_add(1);
                at += if dice >> 60 == 0 { 1 + (dice >> 44 & 0xFFFF) as i64 } else { 10 };
                let odd = [0.0, -0.0, f64::MAX, f64::MIN_POSITIVE, f64::INFINITY, f64::NAN];
                let value = if n % 97 == 0 { odd[n / 97 % 6] } else { (dice >> 50) as f64 / 10.0 };
                (at, value)
            })
            .collect()
    }

    #[test]
    fn whatever_was_written_can_be_read_again_to_the_last_bit() {
        let mut strip = Strip::default();
        points().iter().for_each(|(at, value)| strip.push(*at, *value));
        let bits = |(at, value): (i64, f64)| (at, value.to_bits());
        assert!(strip.iter().map(bits).eq(points().into_iter().map(bits)));
        assert!(Strip::default().iter().next().is_none());
    }

    #[test]
    fn whole_numbers_come_back_too() {
        let mut strip = Whole::default();
        let points =
            points().into_iter().map(|(at, value)| (at, value as i64 / 7)).collect::<Vec<_>>();
        points.iter().for_each(|(at, value)| strip.push(*at, *value));
        assert!(strip.iter().eq(points));
    }

    #[test]
    fn five_points_need_twenty_bytes() {
        let mut strip = Strip::default();
        [0, 10, 20, 31, 41].into_iter().for_each(|at| strip.push(at, 21.5));
        assert_eq!(strip.bytes(), (128 + 10 + 2 + 10 + 10) / 8);
    }

    #[test]
    fn if_nothing_changes_a_point_needs_two_bits() {
        let mut strip = Strip::default();
        (0..8_001).for_each(|n| strip.push(n * 10, 21.5));
        // 128 bits for the first point, 10 and then 2 bits for each of the others
        assert_eq!(strip.bytes(), (128 + 10 + 7_999 * 2usize).div_ceil(8));
    }
}
