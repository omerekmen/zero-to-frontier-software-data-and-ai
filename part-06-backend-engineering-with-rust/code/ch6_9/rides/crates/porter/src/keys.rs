//! Passkeys. The work with the curves, the marks and the signs is done by `webauthn-rs`. What stands
//! here is what every house has to do itself: ask a new question each time, keep it, look up the key,
//! and write down what has changed.

use crate::badge::{bytes, letters, seal_of, word};
use crate::{Badge, No, Porter};
use rights::{Allowed, DropKey, Holder, NewKey, Proof, Visitor, Wait};
use serde_json::Value;
use sqlx::types::Json;
use sqlx::types::time::OffsetDateTime;
use sqlx::{query, query_as, query_scalar};
use std::time::Duration;
use webauthn_rs::prelude::{
    DiscoverableAuthentication, Passkey, PasskeyRegistration, PublicKeyCredential,
    RegisterPublicKeyCredential, RequestChallengeResponse, Uuid,
};

/// So long, she has time to find her glasses.
const GOOD: Duration = Duration::from_mins(5);

/// One of her keys.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Key {
    /// Its name, as her phone has chosen it.
    pub name: String,
    /// And as she has called it.
    pub label: String,
    /// Since when does it exist?
    pub made: OffsetDateTime,
    /// When has she used it for the last time?
    pub used: Option<OffsetDateTime>,
}

impl Porter {
    /// A question for somebody whom we do not know yet. Her phone shows her which keys it has for us.
    ///
    /// # Errors
    /// [`No::Down`]
    pub async fn question(&self) -> Result<(String, RequestChallengeResponse), No> {
        let (question, state) =
            self.keys.start_discoverable_authentication().map_err(|_| No::Stranger)?;
        let name = word();
        self.keep(&format!("door:question:{name}"), &state).await?;
        Ok((name, question))
    }

    /// Her key has signed the question.
    ///
    /// # Errors
    /// [`No`]
    pub async fn with_key(&self, name: &str, signed: &PublicKeyCredential) -> Result<Badge, No> {
        // Out of the drawer, before we look at anything. So every question has one single answer.
        let state: DiscoverableAuthentication =
            self.take(&format!("door:question:{name}")).await?.ok_or(No::Stranger)?;
        let (handle, key) =
            self.keys.identify_discoverable_authentication(signed).map_err(|_| No::Stranger)?;
        let whose = "SELECT person, half FROM keys JOIN people USING (person)
            WHERE keys.name = $1 AND handle = $2::uuid";
        let found: Option<(i32, Json<Passkey>)> =
            query_as(whose).bind(key).bind(handle.to_string()).fetch_optional(&self.lines).await?;
        let (person, Json(mut half)) = found.ok_or(No::Stranger)?;
        // Our question, our house, the right door, a finger, a good signature, and no copy of her key:
        // all looks of this chapter are in this line.
        let done = match self.keys.finish_discoverable_authentication_v2(signed, state, &half) {
            Ok(done) => done,
            Err(why) => {
                let why = format!("{why:?}");
                self.write_down(Some(person), None, "a key was refused", &why).await?;
                return Err(No::Stranger);
            }
        };
        half.update_credential(&done);
        let used = "UPDATE keys SET used = now(), half = $2 WHERE name = $1";
        query(used).bind(key).bind(Json(half)).execute(&self.lines).await?;
        // The right one is here. So whoever is on the long way to a new key is somebody else.
        query("DELETE FROM waits WHERE person = $1").bind(person).execute(&self.lines).await?;
        self.come_in(&Holder::Person(person), Proof::Key).await
    }

    /// How many keys does she have already, and has she gone the long way? This is what the rule for a
    /// new key wants to know.
    ///
    /// # Errors
    /// [`No::Down`]
    pub async fn wants_a_new_key(&self, who: &Visitor) -> Result<NewKey, No> {
        let Holder::Person(person) = who.holder else {
            return Ok(NewKey { keys: 0, waited: false });
        };
        let asks = "SELECT (SELECT count(*) FROM keys WHERE person = $1),
            EXISTS (SELECT FROM waits WHERE person = $1 AND now() BETWEEN opens AND opens + interval '1 day')";
        let (keys, waited): (i64, bool) =
            query_as(asks).bind(person).fetch_one(&self.lines).await?;
        Ok(NewKey { keys: usize::try_from(keys).unwrap_or(usize::MAX), waited })
    }

    /// She has lost everything. Now she has to wait, and we tell it to whoever has her phone.
    ///
    /// # Errors
    /// [`No`]
    pub async fn wait(&self, allowed: &Allowed<'_, Wait>) -> Result<(), No> {
        let person = person(allowed)?;
        let new = "INSERT INTO waits VALUES ($1, now() + interval '3 days') ON CONFLICT (person)
            DO UPDATE SET opens = excluded.opens WHERE waits.opens < now() - interval '1 day'";
        query(new).bind(person).execute(&self.lines).await?;
        self.write_down(Some(person), None, "waits for a new key", "").await?;
        let words = "Somebody says that all keys for your account are lost. In three days, there can be \
                     a new one. If this was not you, please come in with your key. Then it is over.";
        self.tell(person, words).await
    }

    /// Is somebody on the long way to a new key for this account? Then her app has to show it, as large
    /// as it can. A thief who has taken over her number reads our message, and she does not.
    ///
    /// # Errors
    /// [`No`]
    pub async fn waits(&self, who: &Visitor) -> Result<Option<OffsetDateTime>, No> {
        let Holder::Person(person) = who.holder else { return Ok(None) };
        let opens = "SELECT opens FROM waits WHERE person = $1";
        Ok(query_scalar(opens).bind(person).fetch_optional(&self.lines).await?)
    }

    /// All her keys, with the names that she has given them.
    ///
    /// # Errors
    /// [`No`]
    pub async fn keys(&self, who: &Visitor) -> Result<Vec<Key>, No> {
        let Holder::Person(person) = who.holder else { return Ok(Vec::new()) };
        let all = "SELECT name, label, made, used FROM keys WHERE person = $1 ORDER BY made";
        let all: Vec<(Vec<u8>, String, OffsetDateTime, Option<OffsetDateTime>)> =
            query_as(all).bind(person).fetch_all(&self.lines).await?;
        let key = |(name, label, made, used): (Vec<u8>, _, _, _)| Key {
            name: letters(&name),
            label,
            made,
            used,
        };
        Ok(all.into_iter().map(key).collect())
    }

    /// Her old phone lies in the river. Its key is gone, and with it everybody who is inside with an
    /// older badge. Only whoever says it stays.
    ///
    /// # Errors
    /// [`No`]
    pub async fn drop_key(
        &self,
        allowed: &Allowed<'_, DropKey>,
        badge: &str,
        key: &str,
    ) -> Result<bool, No> {
        let person = person(allowed)?;
        let ours = self.keys(allowed.who()).await?.into_iter().find(|ours| ours.name == key);
        let Some(Key { label, .. }) = ours else { return Ok(false) };
        let mut steps = self.lines.begin().await?;
        let gone = "DELETE FROM keys WHERE person = $1 AND label = $2 AND name = $3";
        query(gone).bind(person).bind(&label).bind(bytes(key)).execute(&mut *steps).await?;
        let gone = "DELETE FROM badges WHERE person = $1 AND seal <> $2";
        query(gone).bind(person).bind(&seal_of(badge)[..]).execute(&mut *steps).await?;
        steps.commit().await?;
        self.notes.wipe_where(|_, who| who.holder == Holder::Person(person));
        self.write_down(Some(person), None, "a key is gone", &label).await?;
        self.tell(person, &format!("The key {label} does not open your account any more.")).await?;
        Ok(true)
    }

    /// Please make a new key for our house.
    ///
    /// # Errors
    /// [`No`]
    pub async fn question_for_a_new_key(
        &self,
        allowed: &Allowed<'_, NewKey>,
    ) -> Result<(String, Value), No> {
        let person = person(allowed)?;
        let who = "SELECT handle::text, name, array(SELECT name FROM keys WHERE person = $1)
            FROM people WHERE person = $1";
        let (handle, name, keys): (String, String, Vec<Vec<u8>>) =
            query_as(who).bind(person).fetch_one(&self.lines).await?;
        let handle = Uuid::parse_str(&handle).map_err(|_| No::Stranger)?;
        // Her phone does not make a second key if one of these lies in it already.
        let known = keys;
        let (question, state) = self
            .keys
            .start_passkey_registration(handle, &name, &name, Some(known))
            .map_err(|_| No::Stranger)?;
        let mut question = serde_json::to_value(question).map_err(|_| No::Down)?;
        // The key has to lie in the phone itself, with her name. Then she never has to type it.
        question["publicKey"]["authenticatorSelection"]["residentKey"] = "required".into();
        question["publicKey"]["authenticatorSelection"]["requireResidentKey"] = true.into();
        let name = word();
        self.keep(&format!("door:new-key:{person}:{name}"), &state).await?;
        Ok((name, question))
    }

    /// Her phone has made one.
    ///
    /// # Errors
    /// [`No`]
    pub async fn new_key(
        &self,
        allowed: &Allowed<'_, NewKey>,
        name: &str,
        made: &RegisterPublicKeyCredential,
        label: &str,
    ) -> Result<(), No> {
        let person = person(allowed)?;
        // Her number stands in the name of the slip. So nobody can answer the question of another one.
        let state: PasskeyRegistration =
            self.take(&format!("door:new-key:{person}:{name}")).await?.ok_or(No::Stranger)?;
        let key = self.keys.finish_passkey_registration(made, &state).map_err(|_| No::Stranger)?;
        let new = "INSERT INTO keys (name, person, half, label) VALUES ($1, $2, $3, $4)
            ON CONFLICT DO NOTHING";
        let label: String = label.chars().take(40).collect();
        let id: &[u8] = key.cred_id().as_ref();
        let row = query(new).bind(id).bind(person).bind(Json(&key)).bind(&label);
        if row.execute(&self.lines).await?.rows_affected() == 0 {
            return Err(No::Stranger); // this key belongs to somebody already
        }
        query("DELETE FROM waits WHERE person = $1").bind(person).execute(&self.lines).await?;
        self.write_down(Some(person), None, "a new key", &label).await?;
        self.tell(person, &format!("There is a new key for your account: {label}.")).await
    }

    async fn keep<T: serde::Serialize>(&self, name: &str, state: &T) -> Result<(), No> {
        let text = serde_json::to_string(state).map_err(|_| No::Down)?;
        self.slips.put(name, &text, GOOD).await?;
        Ok(())
    }

    async fn take<T: serde::de::DeserializeOwned>(&self, name: &str) -> Result<Option<T>, No> {
        let text = self.slips.take(name).await?;
        Ok(text.and_then(|text| serde_json::from_str(&text).ok()))
    }
}

fn person<W>(allowed: &Allowed<'_, W>) -> Result<i32, No> {
    match allowed.who().holder {
        Holder::Person(person) => Ok(person),
        Holder::Program(_) => Err(No::Stranger),
    }
}
