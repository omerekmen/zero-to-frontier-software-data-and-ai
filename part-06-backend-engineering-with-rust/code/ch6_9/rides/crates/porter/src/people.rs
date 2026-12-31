//! Who works for a hotel? The hotel knows it, and not we. So its manager says who comes, and who goes.

use crate::badge::{seal_of, word};
use crate::{Badge, No, Phone, Porter};
use rights::{
    Allowed, Dismiss, Holder, Invite, NewKey, Proof, Refused, Role, SeeColleagues, SeeJournal,
    Visitor,
};
use sqlx::types::time::OffsetDateTime;
use sqlx::{query, query_as, query_scalar};
use std::time::{Duration, SystemTime};

/// Tomorrow at the same time, an invitation is only paper.
const GOOD: Duration = Duration::from_hours(24);
/// So many spare codes stand on one sheet of paper.
const SPARES: usize = 10;

/// Somebody who works for the same hotel.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Colleague {
    /// Her number.
    pub person: i32,
    /// Her name.
    pub name: String,
    /// What is she?
    pub role: Role,
    /// So many keys she has.
    pub keys: i64,
}

/// One line of the journal.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Line {
    /// When was it?
    pub at: OffsetDateTime,
    /// Who was it?
    pub person: Option<i32>,
    /// What has happened?
    pub what: String,
    /// And with what?
    pub about: String,
}

/// For which account does she stand here?
fn account(who: &Visitor) -> Result<i32, No> {
    who.account.map(|account| account.guest.0.cast_signed()).ok_or(No::Stranger)
}

fn person(who: &Visitor) -> Result<i32, No> {
    match who.holder {
        Holder::Person(person) => Ok(person),
        Holder::Program(_) => Err(No::Stranger),
    }
}

impl Porter {
    /// Everybody who works for this hotel.
    ///
    /// # Errors
    /// [`No`]
    pub async fn colleagues(
        &self,
        allowed: &Allowed<'_, SeeColleagues>,
    ) -> Result<Vec<Colleague>, No> {
        let all = "SELECT person, name, role, (SELECT count(*) FROM keys WHERE keys.person = people.person)
            FROM belongs JOIN people USING (person) WHERE guest = $1 ORDER BY person";
        let all: Vec<(i32, String, String, i64)> =
            query_as(all).bind(account(allowed.who())?).fetch_all(&self.lines).await?;
        let colleague = |(person, name, role, keys): (i32, String, String, i64)| {
            Role::read(&role).map(|role| Colleague { person, name, role, keys })
        };
        Ok(all.into_iter().filter_map(colleague).collect())
    }

    /// Somebody new comes to the hotel. She gets a word that is good for one day and for one visit,
    /// and with it she makes her first key. So there is never a password that somebody could write
    /// down, and nobody of us ever sees anything that belongs to her.
    ///
    /// # Errors
    /// [`No`]
    pub async fn invite(&self, allowed: &Allowed<'_, Invite>, name: &str) -> Result<String, No> {
        let (guest, role) = (account(allowed.who())?, allowed.wish().role);
        let new = "WITH new AS (INSERT INTO people (name) VALUES ($1) RETURNING person)
            INSERT INTO belongs (person, guest, role) SELECT person, $2, $3 FROM new RETURNING person";
        let new = query_scalar(new).bind(name).bind(guest).bind(role.name());
        let new: i32 = new.fetch_one(&self.lines).await?;
        let word = word();
        self.slips.put(&format!("door:invitation:{word}"), &new.to_string(), GOOD).await?;
        let by = Some(person(allowed.who())?);
        self.write_down(by, Some(guest), "invited", &format!("{name} as {}", role.name())).await?;
        Ok(word)
    }

    /// She comes with her invitation.
    ///
    /// # Errors
    /// [`No`]
    pub async fn with_invitation(&self, word: &str) -> Result<Badge, No> {
        let person = self.slips.take(&format!("door:invitation:{word}")).await?;
        let person = person.and_then(|person| person.parse().ok()).ok_or(No::Stranger)?;
        self.come_in(&Holder::Person(person), Proof::Digits).await
    }

    /// She does not work here any more. In the same moment, all her badges for this hotel are gone.
    ///
    /// The rule wants to know how many managers stay. If two of them dismiss each other in the same
    /// moment, both would still see the other one, and in the end there would be none. So we close the
    /// door of this hotel first, then we look and ask the rule, and then we do it.
    ///
    /// # Errors
    /// `None` means that nobody with this number works here. Or see [`Refused`] and [`No`].
    pub async fn dismiss(
        &self,
        who: &Visitor,
        colleague: i32,
        now: SystemTime,
    ) -> Result<Option<Result<(), Refused>>, No> {
        let (guest, by) = (account(who)?, person(who)?);
        let mut steps = self.lines.begin().await?;
        let close = "SELECT guest FROM guests WHERE guest = $1 FOR UPDATE";
        query(close).bind(guest).execute(&mut *steps).await?;
        let left = "SELECT count(*) FILTER (WHERE role = 'manager' AND person <> $2)
            FROM belongs WHERE guest = $1 HAVING bool_or(person = $2)";
        let left = query_scalar(left).bind(guest).bind(colleague);
        let Some(managers_left) = left.fetch_optional(&mut *steps).await? else { return Ok(None) };
        if let Err(why) = who.may(Dismiss { managers_left }, now) {
            return Ok(Some(Err(why)));
        }
        for gone in [
            "DELETE FROM belongs WHERE person = $1 AND guest = $2",
            "DELETE FROM badges WHERE person = $1 AND guest = $2",
        ] {
            query(gone).bind(colleague).bind(guest).execute(&mut *steps).await?;
        }
        steps.commit().await?;
        self.notes.wipe_where(|_, who| who.holder == Holder::Person(colleague));
        self.write_down(Some(by), Some(guest), "dismissed", &colleague.to_string()).await?;
        Ok(Some(Ok(())))
    }

    /// Ten codes on a sheet of paper, for the day on which her phone is gone. The old sheet is good
    /// for nothing from now on. We ask for the same proof as for a new key.
    ///
    /// # Errors
    /// [`No`]
    pub async fn spares(&self, allowed: &Allowed<'_, NewKey>) -> Result<Vec<String>, No> {
        let person = person(allowed.who())?;
        let codes: Vec<String> = (0..SPARES).map(|_| code()).collect();
        let seals: Vec<Vec<u8>> =
            codes.iter().map(|code| seal_of(&code.replace('-', "")).to_vec()).collect();
        let mut steps = self.lines.begin().await?;
        let old = "DELETE FROM spares WHERE person = $1";
        query(old).bind(person).execute(&mut *steps).await?;
        let new = "INSERT INTO spares (person, seal) SELECT $1, unnest($2::bytea[])";
        query(new).bind(person).bind(&seals).execute(&mut *steps).await?;
        steps.commit().await?;
        self.write_down(Some(person), None, "new spare codes", "").await?;
        Ok(codes)
    }

    /// What has happened at our door for this account?
    ///
    /// # Errors
    /// [`No`]
    pub async fn journal(&self, allowed: &Allowed<'_, SeeJournal>) -> Result<Vec<Line>, No> {
        let lines = "SELECT at, person, what, about FROM journal
            WHERE guest = $1 OR person IN (SELECT person FROM belongs WHERE guest = $1)
            ORDER BY at DESC LIMIT 100";
        let lines: Vec<(OffsetDateTime, Option<i32>, String, String)> =
            query_as(lines).bind(account(allowed.who())?).fetch_all(&self.lines).await?;
        let line = |(at, person, what, about)| Line { at, person, what, about };
        Ok(lines.into_iter().map(line).collect())
    }

    /// Something important has happened to her account. If it was not she, she should know it.
    pub(crate) async fn tell(&self, person: i32, words: &str) -> Result<(), No> {
        let phone = "SELECT phone FROM people WHERE person = $1";
        let phone: Option<String> = query_scalar(phone).bind(person).fetch_one(&self.lines).await?;
        if let Some(phone) = phone.as_deref().and_then(Phone::read) {
            self.post.send(&phone, words);
        }
        Ok(())
    }

    /// One more line in the journal.
    pub(crate) async fn write_down(
        &self,
        person: Option<i32>,
        guest: Option<i32>,
        what: &str,
        about: &str,
    ) -> Result<(), sqlx::Error> {
        let line = "INSERT INTO journal (person, guest, what, about) VALUES ($1, $2, $3, $4)";
        let line = query(line).bind(person).bind(guest).bind(what).bind(about);
        line.execute(&self.lines).await.map(drop)
    }
}

/// Sixteen signs, such as `k3fd-9wzt-mhr2-7xpq`: 80 random bits. There is no i, l, o and u among them,
/// because on paper, they look like others. Whoever types an o means a zero.
fn code() -> String {
    const SIGNS: &[u8; 32] = b"0123456789abcdefghjkmnpqrstvwxyz";
    let mut bytes = [0; 16];
    getrandom::fill(&mut bytes).expect("the operating system gives us random numbers");
    let signs: Vec<char> =
        bytes.iter().map(|byte| char::from(SIGNS[usize::from(byte % 32)])).collect();
    let fours: Vec<String> = signs.chunks(4).map(|four| four.iter().collect()).collect();
    fours.join("-")
}

/// What she has typed, as it stood on the paper.
pub(crate) fn as_on_paper(code: &str) -> String {
    let signs =
        code.chars().filter(char::is_ascii_alphanumeric).map(|sign| sign.to_ascii_lowercase());
    let sign = |sign| match sign {
        'o' => '0',
        'i' | 'l' => '1',
        other => other,
    };
    signs.map(sign).collect()
}

#[cfg(test)]
mod tests {
    use super::{as_on_paper, code};

    #[test]
    fn nobody_mixes_up_the_signs() {
        assert_eq!(as_on_paper(" O1Lk 9wzt-MHR2-7xpq"), "011k9wztmhr27xpq");
        assert!((0..1_000).map(|_| code()).all(|code| as_on_paper(&code) == code.replace('-', "")));
    }
}
