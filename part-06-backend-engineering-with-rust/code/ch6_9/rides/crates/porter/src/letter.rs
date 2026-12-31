//! A program of a hotel has no finger, and it cannot read a message. But it has a key of its own. It
//! signs a letter with it, and gets a badge for one hour.

use crate::{Badge, No, Porter};
use jsonwebtoken::jwk::Jwk;
use jsonwebtoken::{Algorithm, DecodingKey, Validation, decode, decode_header};
use rights::{Holder, Proof};
use serde::Deserialize;
use sqlx::query_as;
use sqlx::types::Json;
use std::time::{Duration, SystemTime, UNIX_EPOCH};

/// A letter that opens our door, and that is good for nothing else.
const KIND: &str = "rides-door+jwt";
/// Nobody needs a letter that is good for longer. It is only for the way from there to here.
const GOOD: u64 = 300;
/// The clock of a hotel may be a little wrong.
const WRONG: u64 = 30;

/// What stands in it. Everything else, we do not even read.
#[derive(Debug, Deserialize)]
struct Says {
    jti: String,
    exp: u64,
}

impl Porter {
    /// A program shows a letter with a seal.
    ///
    /// # Errors
    /// [`No`]
    pub async fn with_letter(&self, letter: &str) -> Result<Badge, No> {
        // We may read the head before we have looked at the seal. But we only take one thing out of it:
        // the name of the key. The key itself, and to whom it belongs, stands in our own table.
        let head = decode_header(letter).map_err(|_| No::Stranger)?;
        let whose = "SELECT program, half FROM programs WHERE key = $1";
        let key: Option<(String, Json<Jwk>)> =
            query_as(whose).bind(head.kid).fetch_optional(&self.lines).await?;
        let (program, Json(half)) = key.ok_or(No::Stranger)?;
        let key = DecodingKey::from_jwk(&half).map_err(|_| No::Stranger)?;

        let mut looks = Validation::new(Algorithm::ES256); // and never what the letter says
        looks.set_required_spec_claims(&["exp", "iss", "aud"]);
        looks.set_issuer(&[&program]);
        looks.set_audience(&[&self.site.origin]);
        looks.leeway = WRONG;
        let says = decode::<Says>(letter, &key, &looks).map_err(|_| No::Stranger)?;

        let now = SystemTime::now().duration_since(UNIX_EPOCH).map_or(0, |time| time.as_secs());
        if head.typ.as_deref() != Some(KIND) || says.claims.exp > now + GOOD + WRONG {
            return Err(No::Stranger);
        }
        // And now the look that no library can do for us: have we seen this one before?
        let seen = format!("door:letter:{program}:{}", says.claims.jti);
        if !self.slips.put(&seen, "seen", Duration::from_secs(GOOD + 2 * WRONG)).await? {
            return Err(No::Stranger);
        }
        self.come_in(&Holder::Program(program), Proof::Key).await
    }
}
