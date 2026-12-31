//! Which passwords do we not take? No rules about capitals and signs: they only lead to `Sunshine1!`.
//! A password has to be long enough, and no thief may have it in his list already.

/// Whoever has only a password needs a long one. This is what NIST asks for (SP 800-63B, 2025).
const ALONE: usize = 15;
/// With a second proof, a shorter one is enough.
const WITH_ANOTHER: usize = 8;
/// We take long ones, too. But stirring a whole book would only help somebody who wants to tire us.
const MOST: usize = 256;

/// A few of those that every thief tries first. A real list has millions of lines.
const KNOWN: [&str; 24] = [
    "password",
    "12345678",
    "123456789",
    "1234567890",
    "qwertyuiop",
    "qwerty123",
    "1q2w3e4r",
    "sunshine",
    "princess",
    "football",
    "baseball",
    "superman",
    "iloveyou",
    "trustno1",
    "letmein123",
    "welcome1",
    "whatever",
    "starwars",
    "computer",
    "michelle",
    "passw0rd",
    "password1",
    "11111111",
    "abcd1234",
];
/// And words that lie near, because of the house at whose door he stands.
const OURS: [&str; 3] = ["rides", "hotel", "harbour"];

/// Why we do not take it. We say it, because otherwise nobody can do it better.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Bad {
    /// Please take a longer one. It has to have so many signs.
    Short(usize),
    /// Nobody can type this.
    Long,
    /// Every thief tries this one first.
    Known,
}

/// May somebody take this password? `alone` says that there is no second proof.
///
/// # Errors
/// See [`Bad`].
pub fn look_at(password: &str, alone: bool) -> Result<(), Bad> {
    let (signs, least) = (password.chars().count(), if alone { ALONE } else { WITH_ANOTHER });
    if signs < least {
        return Err(Bad::Short(least));
    }
    if signs > MOST {
        return Err(Bad::Long);
    }
    let small = password.to_lowercase();
    let letters = small.trim_end_matches(|sign: char| !sign.is_alphabetic());
    let known = KNOWN.contains(&small.as_str()) || KNOWN.contains(&letters);
    if known || OURS.contains(&letters) { Err(Bad::Known) } else { Ok(()) }
}

#[cfg(test)]
mod tests {
    use super::{Bad, look_at};

    #[test]
    fn long_ones_are_good_and_known_ones_are_not() {
        assert_eq!(look_at("a grey hat and 14 oranges", true), Ok(()));
        assert_eq!(look_at("grey hat 14", true), Err(Bad::Short(15)));
        assert_eq!(look_at("grey hat 14", false), Ok(()));
        assert_eq!(look_at("Sunshine1!", false), Err(Bad::Known));
        assert_eq!(look_at("Harbour2027!!", false), Err(Bad::Known));
        assert_eq!(look_at("ключ под ковриком", true), Ok(())); // every language is fine
        assert_eq!(look_at(&"a".repeat(300), true), Err(Bad::Long));
    }
}
