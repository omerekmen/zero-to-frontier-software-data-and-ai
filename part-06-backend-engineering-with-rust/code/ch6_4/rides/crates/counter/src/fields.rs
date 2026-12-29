//! What somebody may write into a question. Each of these can only be made right.

use rules::{Fault, Field, Given, Rule};
use std::fmt;

/// Reads a text that keeps to the rule of this field.
fn text<F: Field>(given: Given<'_>) -> Result<&str, Fault> {
    F::RULE.check(given)?;
    if let Given::Text(text) = given { Ok(text) } else { Err(Fault::NotText) }
}

/// Reads a number that keeps to the rule of this field.
fn whole<F: Field>(given: Given<'_>) -> Result<i64, Fault> {
    F::RULE.check(given)?;
    if let Given::Whole(number) = given { Ok(number) } else { Err(Fault::NotWhole) }
}

/// The name at the bell.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Bell(String);

impl Bell {
    /// The name.
    #[must_use]
    pub fn name(&self) -> &str {
        &self.0
    }
}

impl Field for Bell {
    const RULE: Rule = Rule::Text { shortest: 1, longest: 40 };

    fn read(given: Given<'_>) -> Result<Self, Fault> {
        text::<Self>(given).map(|name| Self(name.to_owned()))
    }
}

/// The floor. 0 is the ground floor, and below it, there may be a garage.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Floor(i8);

impl Floor {
    /// Its number.
    #[must_use]
    pub fn number(self) -> i8 {
        self.0
    }
}

impl Field for Floor {
    const RULE: Rule = Rule::Whole { lowest: -3, highest: 40 };

    fn read(given: Given<'_>) -> Result<Self, Fault> {
        whole::<Self>(given).and_then(|n| n.try_into().map(Self).map_err(|_| Fault::NotWhole))
    }
}

/// So many things on one page.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Limit(pub(crate) usize);

impl Default for Limit {
    fn default() -> Self {
        Self(20)
    }
}

impl fmt::Display for Limit {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        self.0.fmt(f)
    }
}

impl Field for Limit {
    const RULE: Rule = Rule::Whole { lowest: 1, highest: 100 };

    fn read(given: Given<'_>) -> Result<Self, Fault> {
        whole::<Self>(given).and_then(|n| n.try_into().map(Self).map_err(|_| Fault::NotWhole))
    }
}

/// So far, somebody has read.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Bookmark(pub(crate) u32);

/// It looks strange on purpose. What is inside is our business (chapter 5.10).
const STRANGE: u32 = 0x5EA_BA99;
/// The last four signs are the rest of a division. So nobody can invent a bookmark by accident.
const CHECK: u32 = 65_521;

impl Bookmark {
    /// A bookmark at this thing.
    #[must_use]
    pub fn at(item: &crate::Item) -> Self {
        Self(item.thing.0)
    }
}

impl fmt::Display for Bookmark {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let strange = self.0.rotate_left(11) ^ STRANGE;
        write!(f, "{strange:08x}{:04x}", strange % CHECK)
    }
}

impl Field for Bookmark {
    const RULE: Rule = Rule::Ours;

    fn read(given: Given<'_>) -> Result<Self, Fault> {
        let text = text::<Self>(given)?;
        let strange = text.get(..8).and_then(|digits| u32::from_str_radix(digits, 16).ok());
        let mark = Self((strange.ok_or(Fault::NotOurs)? ^ STRANGE).rotate_right(11));
        if mark.to_string() == text { Ok(mark) } else { Err(Fault::NotOurs) }
    }
}

/// What kind of thing? There may be more of them one day.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Kind {
    /// An umbrella.
    Umbrella,
    /// A wallet.
    Wallet,
    /// A phone.
    Phone,
    /// Keys.
    Keys,
    /// Everything that one can wear.
    Clothes,
    /// Something else.
    Other,
}

impl Kind {
    /// All words, in the same order as the kinds.
    pub const WORDS: &'static [&'static str] =
        &["umbrella", "wallet", "phone", "keys", "clothes", "other"];
    /// All kinds.
    pub const ALL: [Self; 6] =
        [Self::Umbrella, Self::Wallet, Self::Phone, Self::Keys, Self::Clothes, Self::Other];

    /// Its word.
    #[must_use]
    pub fn word(self) -> &'static str {
        Self::WORDS[self as usize]
    }

    /// Ben writes *black umbrella*. The last word says what it is.
    #[must_use]
    pub fn of(what: &str) -> Self {
        match what.split_whitespace().last().unwrap_or_default() {
            "umbrella" => Self::Umbrella,
            "wallet" => Self::Wallet,
            "phone" => Self::Phone,
            "key" | "keys" => Self::Keys,
            "coat" | "glove" | "gloves" | "hat" | "jacket" | "scarf" => Self::Clothes,
            _ => Self::Other,
        }
    }
}

impl Field for Kind {
    const RULE: Rule = Rule::OneOf(Self::WORDS);

    fn read(given: Given<'_>) -> Result<Self, Fault> {
        let word = text::<Self>(given)?;
        let kind = Self::ALL.into_iter().find(|kind| kind.word() == word);
        kind.ok_or(Fault::NotOneOf(Self::WORDS))
    }
}

#[cfg(test)]
mod tests {
    use super::{Bookmark, Kind};
    use rules::{Fault, Field, Given};

    #[test]
    fn a_bookmark_comes_back_as_it_was() {
        for n in [0, 1, 5, 1_000, u32::MAX] {
            let text = Bookmark(n).to_string();
            assert_eq!(Bookmark::read(Given::Text(&text)), Ok(Bookmark(n)));
        }
        for invented in ["page two", "5", "", "05eafa99", "05eafa990000", "ééééééé"] {
            assert_eq!(Bookmark::read(Given::Text(invented)), Err(Fault::NotOurs));
        }
    }

    #[test]
    fn every_kind_has_its_word() {
        for (kind, &word) in Kind::ALL.into_iter().zip(Kind::WORDS) {
            assert_eq!(kind.word(), word);
            assert_eq!(Kind::read(Given::Text(word)), Ok(kind));
        }
        assert_eq!(Kind::of("black umbrella"), Kind::Umbrella);
        assert_eq!(Kind::of("umbrella stand"), Kind::Other);
    }
}
