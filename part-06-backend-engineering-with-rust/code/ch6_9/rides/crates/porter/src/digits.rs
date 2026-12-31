//! Six digits in a message. Everybody has a phone, so this is how a guest comes in for the first time.
//! It is also our weakest door: who can read her messages can read the digits.

use crate::badge::seal_of;
use crate::people::as_on_paper;
use crate::{Badge, No, Porter};
use hmac::{Hmac, KeyInit, Mac};
use rights::{Holder, Proof};
use sha2::Sha256;
use sqlx::query_scalar;
use std::fmt::Write;
use std::time::Duration;

/// So long, the digits are good.
const GOOD: Duration = Duration::from_mins(5);
/// So many messages, we send to one number in one day.
const MESSAGES: u64 = 10;
const DAY: Duration = Duration::from_hours(24);

/// The number of a phone, as the whole world writes it.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct Phone(String);

impl Phone {
    /// `+351 912 345 678` is a number, and `912 345 678` is not: in which country would we call?
    #[must_use]
    pub fn read(text: &str) -> Option<Self> {
        let digits: String = text.chars().filter(|sign| !" -().".contains(*sign)).collect();
        let number = digits.strip_prefix('+')?;
        let fine = (8..=15).contains(&number.len())
            && !number.starts_with('0')
            && number.bytes().all(|sign| sign.is_ascii_digit());
        fine.then_some(Self(digits))
    }

    /// The number.
    #[must_use]
    pub fn number(&self) -> &str {
        &self.0
    }
}

/// A number between 000000 and 999999, and all of them equally often.
fn six_digits() -> String {
    const MANY: u32 = u32::MAX / 1_000_000 * 1_000_000;
    loop {
        let mut bytes = [0; 4];
        getrandom::fill(&mut bytes).expect("the operating system gives us random numbers");
        let number = u32::from_ne_bytes(bytes);
        if number < MANY {
            return format!("{:06}", number % 1_000_000);
        }
    }
}

/// The first line is for her. The last one is for her phone: it only offers the digits on a page of this
/// house.
fn message(house: &str, digits: &str) -> String {
    format!(
        "{digits} opens the door of Rides, for five minutes. Nobody from Rides will ever ask you for \
         it.\n@{house} #{digits}\n"
    )
}

impl Porter {
    /// There are only a million numbers of six digits. A quick hash of them would hide nothing, so
    /// we stir them with our pepper, and with the number of her phone.
    fn seal_of_digits(&self, phone: &Phone, digits: &str) -> String {
        let mut stirrer = Hmac::<Sha256>::new_from_slice(&self.pepper).expect("any length is fine");
        stirrer.update(phone.0.as_bytes());
        stirrer.update(b" ");
        stirrer.update(digits.as_bytes());
        stirrer.finalize().into_bytes().iter().fold(String::new(), |mut text, byte| {
            let _ = write!(text, "{byte:02x}");
            text
        })
    }

    /// Sends six digits to this phone. Whether we know the number or not, whether we have sent too
    /// many or not: whoever asks hears the same.
    ///
    /// # Errors
    /// [`No::Down`]
    pub async fn send_digits(&self, phone: &Phone) -> Result<(), No> {
        if self.slips.count(&format!("door:messages:{}", phone.0), DAY).await? > MESSAGES {
            return Ok(());
        }
        let digits = six_digits();
        let seal = self.seal_of_digits(phone, &digits);
        self.slips.riddle(&format!("door:digits:{}", phone.0), &seal, GOOD).await?;
        let words = message(&self.site.name, &digits);
        self.post.send(phone, &words);
        Ok(())
    }

    /// She has read them. If we do not know her number yet, she is a new guest.
    ///
    /// # Errors
    /// [`No`]
    pub async fn with_digits(&self, phone: &Phone, said: &str) -> Result<Badge, No> {
        let seal = self.seal_of_digits(phone, said.trim());
        if !self.slips.guess(&format!("door:digits:{}", phone.0), &seal).await? {
            return Err(No::Stranger);
        }
        let whose = "SELECT person FROM people WHERE phone = $1";
        let person: Option<i32> =
            query_scalar(whose).bind(&phone.0).fetch_optional(&self.lines).await?;
        let person = match person {
            Some(person) => person,
            None => self.new_guest(phone).await?,
        };
        self.come_in(&Holder::Person(person), Proof::Digits).await
    }

    /// Her account is as far away as our own office, until she tells us where she lives.
    async fn new_guest(&self, phone: &Phone) -> Result<i32, No> {
        let new = "
            WITH number AS (SELECT coalesce(max(guest), 0) + 1 AS guest FROM guests),
                 account AS (INSERT INTO guests (guest, badge, metres)
                             SELECT guest, 'gone-' || guest, 0 FROM number RETURNING guest),
                 person AS (INSERT INTO people (name, phone) VALUES ('guest', $1) RETURNING person)
            INSERT INTO belongs (person, guest, role)
            SELECT person, guest, 'guest' FROM person, account RETURNING person";
        Ok(query_scalar(new).bind(&phone.0).fetch_one(&self.lines).await?)
    }

    /// Her phone is in the river. She has a sheet of paper with ten codes, and her number.
    ///
    /// # Errors
    /// [`No`]
    pub async fn with_spare(&self, phone: &Phone, code: &str) -> Result<Badge, No> {
        let seal = seal_of(&as_on_paper(code));
        // Whoever deletes the line has used the code. So nobody can use it twice.
        let used = "DELETE FROM spares USING people
            WHERE spares.person = people.person AND phone = $1 AND seal = $2 RETURNING people.person";
        let person = query_scalar(used).bind(&phone.0).bind(&seal[..]);
        let person: Option<i32> = person.fetch_optional(&self.lines).await?;
        let person = person.ok_or(No::Stranger)?;
        self.tell(person, "Somebody has used one of your spare codes.").await?;
        self.come_in(&Holder::Person(person), Proof::Paper).await
    }
}

#[cfg(test)]
mod tests {
    use super::{Phone, message, six_digits};

    #[test]
    fn numbers_of_phones() {
        let read = |text| Phone::read(text).map(|phone| phone.0);
        assert_eq!(read("+351 912 345 678").as_deref(), Some("+351912345678"));
        assert_eq!(read("+351 (912) 345-678").as_deref(), Some("+351912345678"));
        for wrong in ["912 345 678", "+0912345678", "+351", "+351 912 34X 678", "", "+"] {
            assert_eq!(read(wrong), None, "{wrong}");
        }
    }

    #[test]
    fn what_she_reads() {
        assert_eq!(message("rides.example", "482913"), include_str!("message.txt"));
    }

    #[test]
    fn always_six() {
        assert!((0..10_000).all(|_| six_digits().len() == 6));
    }
}
