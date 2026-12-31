//! What somebody gets who has proved who he is: a badge. It is a word, as before. But now nobody can
//! guess it, it gets too old, we can take it back, and our own table does not know it.

use crate::{Fault, No, Porter};
use accounts::Account;
use rights::{Allowed, Holder, Leave, Proof, Role, Visitor};
use sha2::{Digest, Sha256};
use sqlx::types::time::OffsetDateTime;
use sqlx::{query, query_as, query_scalar};
use std::time::{Duration, SystemTime};
use words::Guest;

/// What we keep of a badge.
pub(crate) type Seal = [u8; 32];

/// So we recognise our own badges, and so do the programs that look for lost secrets in public code.
const OURS: &str = "rides_";
const HOUR: u64 = 3_600;

/// A new badge. We show it once, and then we have forgotten it.
#[derive(Clone)]
pub struct Badge {
    /// The word.
    pub word: String,
    /// So long, it is good.
    pub good_for: Duration,
}

impl std::fmt::Debug for Badge {
    /// A badge must not get into a log.
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "a badge for {:?}", self.good_for)
    }
}

/// How long is a badge good, at most, and how long if nobody uses it?
const fn good_for(role: Role) -> (u64, u64) {
    match role {
        Role::Guest => (30 * 24 * HOUR, 30 * 24 * HOUR), // she looks for one umbrella a year
        Role::Reception | Role::Manager => (12 * HOUR, HOUR), // one shift, at a desk where many people pass
        Role::Courier => (14 * HOUR, 2 * HOUR),
        Role::Program => (HOUR, HOUR), // it can come back at any time, and nobody has to tap anything
    }
}

/// 32 random bytes, in letters that fit everywhere. Nobody guesses them, not even in a billion years.
pub(crate) fn word() -> String {
    let mut bytes = [0; 32];
    getrandom::fill(&mut bytes).expect("the operating system gives us random numbers");
    letters(&bytes)
}

const LETTERS: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";

/// Six bits for each letter.
pub(crate) fn letters(bytes: &[u8]) -> String {
    let mut text = String::with_capacity(bytes.len() * 4 / 3 + 1);
    for three in bytes.chunks(3) {
        let number = three.iter().fold(0_u32, |all, &byte| all << 8 | u32::from(byte));
        let bits = three.len() * 8;
        for place in 0..bits.div_ceil(6) {
            let six = (u64::from(number) << 6 >> (bits - 6 * place)) & 63;
            text.push(char::from(LETTERS[usize::try_from(six).unwrap_or(0)]));
        }
    }
    text
}

/// The other way round. What cannot be read is empty, and an empty name belongs to nobody.
pub(crate) fn bytes(text: &str) -> Vec<u8> {
    let six = |sign: u8| LETTERS.iter().position(|&letter| letter == sign);
    let Some(six) = text.bytes().map(six).collect::<Option<Vec<usize>>>() else {
        return Vec::new();
    };
    let bits = |four: &[usize]| {
        let number = four.iter().fold(0, |all, six| all << 6 | six) << (6 * (4 - four.len()));
        let bytes = u32::try_from(number).unwrap_or(0).to_be_bytes();
        bytes[1..].iter().copied().take(four.len() * 6 / 8).collect::<Vec<u8>>()
    };
    six.chunks(4).flat_map(bits).collect()
}

/// A badge has 256 random bits. So a quick hash is enough: nobody has a list of such words.
pub(crate) fn seal_of(word: &str) -> Seal {
    Sha256::digest(word).into()
}

type Row = (
    Option<i32>,
    Option<String>,
    Option<i32>,
    String,
    OffsetDateTime,
    OffsetDateTime,
    Option<String>,
    Option<i32>,
    Option<String>,
);

/// Whose badge is this? In the same step, we write down that he was here.
const WHO: &str = "
    UPDATE badges SET seen = now()
    WHERE seal = $1 AND until > now() AND seen + idle > now()
    RETURNING person, program, guest, proof, proved, until,
        (SELECT role FROM belongs WHERE (belongs.person, belongs.guest) = (badges.person, badges.guest)),
        (SELECT metres FROM guests WHERE guests.guest = badges.guest),
        (SELECT courier FROM people WHERE people.person = badges.person)";

impl Porter {
    /// Who is this? A badge that we do not know gets no note, or a thief could fill our desk.
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn who(&self, badge: &str) -> Result<Option<Visitor>, Fault> {
        let seal = seal_of(badge);
        if let Some(visitor) = self.notes.get(&seal) {
            return Ok((SystemTime::now() < visitor.until).then_some(visitor));
        }
        let heard = self.notes.heard();
        let row: Option<Row> = query_as(WHO).bind(&seal[..]).fetch_optional(&self.lines).await?;
        let visitor = row.and_then(visitor);
        if let Some(visitor) = &visitor {
            self.notes.keep(heard, seal, visitor.clone());
        }
        Ok(visitor)
    }

    /// He has proved who he is. For whom does he come?
    pub(crate) async fn come_in(&self, holder: &Holder, proof: Proof) -> Result<Badge, No> {
        let (guest, role) = self.place_of(holder).await?.ok_or(No::Stranger)?;
        let (word, (hours, idle)) = (format!("{OURS}{}", word()), good_for(role));
        let (person, program) = match holder {
            Holder::Person(person) => (Some(*person), None),
            Holder::Program(program) => (None, Some(program)),
        };
        let new = "INSERT INTO badges (seal, person, program, guest, proof, until, idle)
            VALUES ($1, $2, $3, $4, $5, now() + $6 * interval '1 s', $7 * interval '1 s')";
        query(new)
            .bind(&seal_of(&word)[..])
            .bind(person)
            .bind(program)
            .bind(guest)
            .bind(proof.name())
            .bind(f64::from(u32::try_from(hours).unwrap_or(u32::MAX)))
            .bind(f64::from(u32::try_from(idle).unwrap_or(u32::MAX)))
            .execute(&self.lines)
            .await?;
        // Whoever brings a new one takes ten away that are too old. So nobody has to clean up.
        let old = "DELETE FROM badges WHERE seal IN
            (SELECT seal FROM badges WHERE until < now() LIMIT 10 FOR UPDATE SKIP LOCKED)";
        query(old).execute(&self.lines).await?;
        self.write_down(person, guest, "came in", proof.name()).await?;
        Ok(Badge { word, good_for: Duration::from_secs(hours) })
    }

    /// Somebody may work for two hotels. Then we take the first one, and he can choose again.
    async fn place_of(&self, holder: &Holder) -> Result<Option<(Option<i32>, Role)>, Fault> {
        let person = match holder {
            Holder::Person(person) => *person,
            Holder::Program(program) => {
                let whose = "SELECT guest FROM programs WHERE program = $1";
                let guest = query_scalar(whose).bind(program).fetch_optional(&self.lines).await?;
                return Ok(guest.map(|guest| (Some(guest), Role::Program)));
            }
        };
        let place = "SELECT guest, role FROM belongs WHERE person = $1 ORDER BY guest LIMIT 1";
        let place: Option<(i32, String)> =
            query_as(place).bind(person).fetch_optional(&self.lines).await?;
        if let Some((guest, role)) = place {
            return Ok(Role::read(&role).map(|role| (Some(guest), role)));
        }
        let drives = "SELECT person FROM people WHERE person = $1 AND courier IS NOT NULL";
        let drives: Option<i32> =
            query_scalar(drives).bind(person).fetch_optional(&self.lines).await?;
        Ok(drives.map(|_| (None, Role::Courier)))
    }

    /// He goes home. From now on, this badge opens nothing, in no house.
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn leave(&self, badge: &str) -> Result<(), Fault> {
        let seal = seal_of(badge);
        query("DELETE FROM badges WHERE seal = $1").bind(&seal[..]).execute(&self.lines).await?;
        self.notes.wipe(&seal); // our own note at once. The others hear the bell
        Ok(())
    }

    /// She goes home everywhere: on all phones, and on the computer that she has forgotten.
    ///
    /// # Errors
    /// If the database does not answer.
    pub async fn leave_everywhere(&self, allowed: &Allowed<'_, Leave>) -> Result<u64, Fault> {
        let Holder::Person(person) = &allowed.who().holder else { return Ok(0) };
        let gone = query("DELETE FROM badges WHERE person = $1").bind(person);
        let gone = gone.execute(&self.lines).await?.rows_affected();
        self.notes.wipe_where(|_, who| who.holder == Holder::Person(*person));
        let guest = allowed.who().account.map(|account| account.guest.0.cast_signed());
        self.write_down(Some(*person), guest, "left everywhere", "").await?;
        Ok(gone)
    }
}

/// A row of our table becomes somebody. If anything in it is strange, it is nobody.
fn visitor(row: Row) -> Option<Visitor> {
    let (person, program, guest, proof, proved, until, role, metres, courier) = row;
    let account = guest.zip(metres).map(|(guest, metres)| Account {
        guest: Guest(guest.cast_unsigned()),
        metres: metres.cast_unsigned(),
    });
    let (holder, role) = match (person, program) {
        (Some(person), None) if guest.is_some() => {
            (Holder::Person(person), role.as_deref().and_then(Role::read)?)
        }
        (Some(person), None) if courier.is_some() => (Holder::Person(person), Role::Courier),
        (None, Some(program)) => (Holder::Program(program), Role::Program),
        _ => return None,
    };
    let courier = courier.filter(|_| role == Role::Courier);
    let (proved, until) = (proved.into(), until.into());
    Some(Visitor { holder, role, account, courier, proof: Proof::read(&proof)?, proved, until })
}

#[cfg(test)]
mod tests {
    use super::{bytes, letters, word};
    use std::collections::HashSet;

    #[test]
    fn bytes_become_letters() {
        assert_eq!(letters(b""), "");
        assert_eq!(letters(b"f"), "Zg");
        assert_eq!(letters(b"fo"), "Zm8");
        assert_eq!(letters(b"foobar"), "Zm9vYmFy"); // the examples of RFC 4648
        assert_eq!(letters(&[0xfb, 0xff]), "-_8");
        for text in ["", "f", "fo", "foo", "foob", "fooba", "foobar"] {
            assert_eq!(bytes(&letters(text.as_bytes())), text.as_bytes());
        }
        assert_eq!(bytes("no blanks"), b"");
    }

    #[test]
    fn no_badge_twice() {
        let many: HashSet<String> = (0..10_000).map(|_| word()).collect();
        assert_eq!(many.len(), 10_000);
        assert!(many.iter().all(|word| word.len() == 43));
    }
}
