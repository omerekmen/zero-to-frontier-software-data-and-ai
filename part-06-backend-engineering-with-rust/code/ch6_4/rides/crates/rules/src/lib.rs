//! What may stand in a field? There is one rule for it, and every language asks the same one.
//!
//! JSON has texts and numbers, and so has gRPC. So nothing in this crate knows which of the two
//! somebody has used. And whoever writes the description of our door can read the rule, too.

use std::fmt;

/// What somebody has written into a field.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Given<'a> {
    /// A text.
    Text(&'a str),
    /// A whole number.
    Whole(i64),
    /// Something else, such as a list, or half a number.
    Strange,
}

/// What we want to have there.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Rule {
    /// A text with so many signs.
    Text {
        /// At least so many.
        shortest: usize,
        /// And no more than this.
        longest: usize,
    },
    /// A whole number between these two.
    Whole {
        /// Not less than this.
        lowest: i64,
        /// And not more than this.
        highest: i64,
    },
    /// One of these words.
    OneOf(&'static [&'static str]),
    /// A text that only we can make. Whoever has got it gives it back unchanged.
    Ours,
}

/// What is wrong with a field.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Fault {
    /// It has to be there.
    Missing,
    /// It is no text.
    NotText,
    /// It is no whole number.
    NotWhole,
    /// It is too short.
    TooShort(usize),
    /// It is too long.
    TooLong(usize),
    /// It is too small.
    TooLow(i64),
    /// It is too large.
    TooHigh(i64),
    /// It is none of the words that we know.
    NotOneOf(&'static [&'static str]),
    /// It is a bookmark, but not one of ours.
    NotOurs,
    /// It is here twice, and we do not guess which one counts.
    Twice,
    /// Nobody here knows this field.
    Unknown,
}

impl Fault {
    /// One word for programs. It never changes.
    #[must_use]
    pub fn code(self) -> &'static str {
        match self {
            Self::Missing => "missing",
            Self::NotText => "not_text",
            Self::NotWhole => "not_whole",
            Self::TooShort(_) => "too_short",
            Self::TooLong(_) => "too_long",
            Self::TooLow(_) => "too_low",
            Self::TooHigh(_) => "too_high",
            Self::NotOneOf(_) => "not_one_of",
            Self::NotOurs => "not_ours",
            Self::Twice => "twice",
            Self::Unknown => "unknown",
        }
    }
}

/// A sentence for people. It may change at any time.
impl fmt::Display for Fault {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Missing => write!(f, "we need this field"),
            Self::NotText => write!(f, "it has to be a text"),
            Self::NotWhole => write!(f, "it has to be a whole number"),
            Self::TooShort(1) => write!(f, "it cannot be empty"),
            Self::TooShort(least) => write!(f, "it needs at least {least} signs"),
            Self::TooLong(most) => write!(f, "it can have at most {most} signs"),
            Self::TooLow(least) => write!(f, "it cannot be less than {least}"),
            Self::TooHigh(most) => write!(f, "it cannot be more than {most}"),
            Self::NotOneOf(words) => write!(f, "it has to be one of these: {}", words.join(", ")),
            Self::NotOurs => write!(f, "this bookmark is not one of ours"),
            Self::Twice => write!(f, "it is here twice, and we do not guess"),
            Self::Unknown => write!(f, "nobody here knows this field"),
        }
    }
}

/// Why something does not work. Every door has its own numbers for it, but the words are the same.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Why {
    /// One word for programs. It never changes.
    pub word: &'static str,
    /// A sentence for people. It may change at any time.
    pub title: &'static str,
}

/// We can read the question, but something in it is wrong.
pub const WRONG: Why =
    Why { word: "question-is-wrong", title: "Something in your question is wrong" };

/// Something is wrong, and we know where.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Mistake {
    /// The name of the field.
    pub field: String,
    /// What is wrong with it.
    pub fault: Fault,
}

impl Rule {
    /// Does it keep to the rule?
    ///
    /// # Errors
    /// The first fault that we find.
    pub fn check(self, given: Given<'_>) -> Result<(), Fault> {
        match (self, given) {
            (Self::Text { shortest, longest }, Given::Text(text)) => match text.chars().count() {
                signs if signs < shortest => Err(Fault::TooShort(shortest)),
                signs if signs > longest => Err(Fault::TooLong(longest)),
                _ => Ok(()),
            },
            (Self::Whole { lowest, .. }, Given::Whole(n)) if n < lowest => {
                Err(Fault::TooLow(lowest))
            }
            (Self::Whole { highest, .. }, Given::Whole(n)) if n > highest => {
                Err(Fault::TooHigh(highest))
            }
            (Self::Whole { .. }, Given::Whole(_)) => Ok(()),
            (Self::OneOf(words), Given::Text(text)) if words.contains(&text) => Ok(()),
            (Self::Ours, Given::Text(_)) => Ok(()), // whoever reads it finds out
            (Self::OneOf(words), Given::Text(_)) => Err(Fault::NotOneOf(words)),
            (Self::Whole { .. }, _) => Err(Fault::NotWhole),
            (Self::Text { .. } | Self::OneOf(_) | Self::Ours, _) => Err(Fault::NotText),
        }
    }
}

/// Something that can only be made right. Whoever holds one never has to look again.
pub trait Field: Sized {
    /// What we want to have.
    const RULE: Rule;

    /// Makes one, if it keeps to the rule.
    ///
    /// # Errors
    /// What is wrong with it.
    fn read(given: Given<'_>) -> Result<Self, Fault>;
}

/// Nobody needs a longer list than this. And nobody shall get a long answer for a short question.
const MOST: usize = 20;

/// Reads one field after the other, and remembers everything that is wrong.
#[derive(Debug, Default)]
pub struct Reader {
    mistakes: Vec<Mistake>,
}

impl Reader {
    /// A field that may be missing.
    pub fn may<F: Field>(&mut self, field: &str, given: Option<Given<'_>>) -> Option<F> {
        match given.map(F::read) {
            None => None,
            Some(Ok(value)) => Some(value),
            Some(Err(fault)) => {
                self.wrong(field, fault);
                None
            }
        }
    }

    /// A field that has to be there.
    pub fn must<F: Field>(&mut self, field: &str, given: Option<Given<'_>>) -> Option<F> {
        if given.is_none() {
            self.wrong(field, Fault::Missing);
        }
        self.may(field, given)
    }

    /// Writes down that something is wrong.
    pub fn wrong(&mut self, field: &str, fault: Fault) {
        if self.mistakes.len() < MOST {
            self.mistakes.push(Mistake { field: field.to_owned(), fault });
        }
    }

    /// If nothing is wrong, here is what we have read. If something is wrong, all of it comes at
    /// once, and not only the first mistake.
    ///
    /// # Errors
    /// All mistakes.
    pub fn done<T>(self, read: Option<T>) -> Result<T, Vec<Mistake>> {
        match read {
            Some(value) if self.mistakes.is_empty() => Ok(value),
            _ => Err(self.mistakes),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::{Fault, Given, Rule};

    #[test]
    fn a_text_is_counted_as_people_count_it() {
        let rule = Rule::Text { shortest: 1, longest: 5 };
        assert_eq!(rule.check(Given::Text("Inês")), Ok(()));
        assert_eq!(rule.check(Given::Text("ééééé")), Ok(())); // ten signs on the line
        assert_eq!(rule.check(Given::Text("")), Err(Fault::TooShort(1)));
        assert_eq!(rule.check(Given::Text("reception")), Err(Fault::TooLong(5)));
        assert_eq!(rule.check(Given::Whole(3)), Err(Fault::NotText));
    }

    #[test]
    fn a_number_has_two_ends() {
        let rule = Rule::Whole { lowest: -3, highest: 40 };
        assert_eq!(rule.check(Given::Whole(-3)), Ok(()));
        assert_eq!(rule.check(Given::Whole(-4)), Err(Fault::TooLow(-3)));
        assert_eq!(rule.check(Given::Whole(41)), Err(Fault::TooHigh(40)));
        assert_eq!(rule.check(Given::Text("3")), Err(Fault::NotWhole));
    }
}
