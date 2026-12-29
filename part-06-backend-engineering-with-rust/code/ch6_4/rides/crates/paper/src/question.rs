//! Reading a question, no matter whether it stands in the address or in the letter.

use crate::page::{Asks, Page};
use crate::problem::{Refusal, Wrong};
use crate::promise::{Question, Wanted, drawn, or_null, with};
use crate::refusals;
use axum::body::to_bytes;
use axum::extract::{FromRequest, FromRequestParts, Request};
use axum::http::header::CONTENT_TYPE;
use axum::http::request::Parts;
use axum::response::{IntoResponse, Response};
use rules::{Fault, Given, Reader, Rule, Why};
use serde::de::{Deserialize, Deserializer, MapAccess, Visitor};
use serde_json::{Map, Number, Value, json};
use std::fmt;
use std::time::Duration;
use tokio::time::timeout;

/// No question is longer than this.
const LONGEST: usize = 4 * 1024;
/// And nobody may need longer than this to send it.
const PATIENCE: Duration = Duration::from_secs(10);

/// Names and values, exactly as they have come. If a name comes twice, it is here twice.
#[derive(Debug, Default)]
pub struct Fields(Vec<(String, Value)>);

impl Fields {
    /// What stands in this field? Nothing and `null` are the same.
    #[must_use]
    pub fn get(&self, name: &str) -> Option<Given<'_>> {
        let (_, value) = self.0.iter().find(|(field, _)| field == name)?;
        match value {
            Value::Null => None,
            Value::String(text) => Some(Given::Text(text)),
            Value::Number(number) => Some(whole(number).map_or(Given::Strange, Given::Whole)),
            _ => Some(Given::Strange),
        }
    }

    /// Reads a question. Either all of it is right, or we say everything that is wrong.
    ///
    /// # Errors
    /// [`Wrong`]
    pub fn read<Q: Question>(&self) -> Result<Q::Is, Wrong> {
        let mut reader = Reader::default();
        for (n, (name, _)) in self.0.iter().enumerate() {
            if self.0.iter().take(n).any(|(before, _)| before == name) {
                reader.wrong(name, Fault::Twice);
            } else if Q::FIELDS.iter().all(|wanted| wanted.name != name) {
                reader.wrong(name, Fault::Unknown);
            }
        }
        let read = Q::read(self, &mut reader);
        reader.done(read).map_err(Wrong)
    }
}

/// For JSON, `3`, `3.0` and `0.3e1` are the same whole number.
fn whole(number: &Number) -> Option<i64> {
    const LARGEST: f64 = 9_007_199_254_740_992.0; // above this, there are holes between them
    let float = || number.as_f64().filter(|n| n.fract() == 0.0 && n.abs() < LARGEST);
    #[expect(clippy::cast_possible_truncation, reason = "we have just looked")]
    number.as_i64().or_else(|| float().map(|n| n as i64))
}

/// Everybody else puts the fields into a map, and there, the second one overwrites the first one.
impl<'de> Deserialize<'de> for Fields {
    fn deserialize<D: Deserializer<'de>>(deserializer: D) -> Result<Self, D::Error> {
        struct Pairs;
        impl<'de> Visitor<'de> for Pairs {
            type Value = Fields;

            fn expecting(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
                f.write_str("an object")
            }

            fn visit_map<A: MapAccess<'de>>(self, mut map: A) -> Result<Fields, A::Error> {
                let mut pairs = vec![];
                while let Some(pair) = map.next_entry()? {
                    pairs.push(pair);
                }
                Ok(Fields(pairs))
            }
        }
        deserializer.deserialize_map(Pairs)
    }
}

/// A question that stands in the address, behind the `?`.
#[derive(Debug)]
pub struct Asked<Q: Question>(pub Q::Is);

impl<S: Sync, Q: Question<Is: Send>> FromRequestParts<S> for Asked<Q> {
    type Rejection = Response;

    async fn from_request_parts(parts: &mut Parts, _: &S) -> Result<Self, Response> {
        let query = parts.uri.query().unwrap_or_default();
        let pairs = form_urlencoded::parse(query.as_bytes()).into_owned();
        let fields = Fields(pairs.map(number_or_text::<Q>).collect());
        fields.read::<Q>().map(Self).map_err(IntoResponse::into_response)
    }
}

/// In an address, everything is a text. So we look in the rules which fields should be numbers.
fn number_or_text<Q: Question>((name, text): (String, String)) -> (String, Value) {
    let wanted = Q::FIELDS.iter().find(|wanted| wanted.name == name);
    let number = wanted.filter(|wanted| matches!(wanted.rule, Rule::Whole { .. }));
    let number = number.and_then(|_| text.parse::<i64>().ok());
    let number = number.filter(|number| number.to_string() == text); // `+5` and `05` are not `5`
    (name, number.map_or(Value::String(text), Value::from))
}

impl<Q: Question> Asks for Asked<Q> {
    fn asks(page: &mut Page<'_>) {
        for Wanted { name, about, must, rule } in Q::FIELDS {
            page.parameter("query", name, about, *must, &drawn(*rule));
        }
        page.refusals(Wrong::REASONS);
    }
}

/// A question that stands in the letter.
#[derive(Debug)]
pub struct Body<Q: Question>(pub Q::Is);

impl<S: Sync, Q: Question<Is: Send>> FromRequest<S> for Body<Q> {
    type Rejection = Response;

    async fn from_request(request: Request, _: &S) -> Result<Self, Response> {
        let letter = letter(request).await.map_err(|no| Unreadable(no).into_response())?;
        letter.read::<Q>().map(Self).map_err(IntoResponse::into_response)
    }
}

/// Reads a letter, but not longer than we want, and not for ever.
async fn letter(request: Request) -> Result<Fields, Unread> {
    let kind = request.headers().get(CONTENT_TYPE).and_then(|kind| kind.to_str().ok());
    let kind = kind.and_then(|kind| kind.split(';').next()).unwrap_or_default().trim();
    if !kind.eq_ignore_ascii_case("application/json") {
        return Err(Unread::NotJson);
    }
    let letter = timeout(PATIENCE, to_bytes(request.into_body(), LONGEST)).await;
    let letter = letter.map_err(|_| Unread::Late)?.map_err(|_| Unread::TooLong)?;
    serde_json::from_slice(&letter).map_err(|_| Unread::Broken)
}

impl<Q: Question> Asks for Body<Q> {
    fn asks(page: &mut Page<'_>) {
        let shape = page.names().point_to(Q::NAME, |_| {
            let mut fields = Map::new();
            for Wanted { name, about, must, rule } in Q::FIELDS {
                let shape = drawn(*rule);
                let shape = if *must { shape } else { or_null(shape) };
                fields.insert((*name).to_owned(), with(shape, about));
            }
            let must = Q::FIELDS.iter().filter(|wanted| wanted.must).map(|wanted| wanted.name);
            json!({"type": "object", "description": Q::ABOUT.trim(),
                   "required": must.collect::<Vec<_>>(), "properties": fields,
                   "additionalProperties": false})
        });
        page.letter(&shape);
        page.refusals(Unreadable::REASONS);
        page.refusals(Wrong::REASONS);
    }
}

/// Why we cannot even read it.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Unread {
    Broken,
    Late,
    TooLong,
    NotJson,
}

impl Unread {
    const fn why(self) -> Why {
        match self {
            Self::Broken => Why { word: "unreadable", title: "We cannot read your JSON" },
            Self::Late => Why { word: "too-slow", title: "Your question takes too long to arrive" },
            Self::TooLong => Why { word: "too-long", title: "Your question is longer than 4 KiB" },
            Self::NotJson => Why { word: "not-json", title: "Please send JSON, and say so" },
        }
    }
}

refusals! {
    /// We cannot even read it.
    Unreadable for Unread {
        Unread::Broken => 400,
        Unread::Late => 408,
        Unread::TooLong => 413,
        Unread::NotJson => 415,
    }
}

#[cfg(test)]
mod tests {
    use super::{Fields, number_or_text};
    use crate::{Field, Wanted, promise};
    use rules::{Fault, Given, Mistake, Rule};
    use serde_json::json;

    struct Floor(i64);

    impl Field for Floor {
        const RULE: Rule = Rule::Whole { lowest: -3, highest: 40 };

        fn read(given: Given<'_>) -> Result<Self, Fault> {
            Self::RULE.check(given)?;
            if let Given::Whole(n) = given { Ok(Self(n)) } else { Err(Fault::NotWhole) }
        }
    }

    struct Where {
        floor: Option<Floor>,
    }

    promise! {
        /// Where shall we ring?
        question Order for Where {
            /// The floor.
            may floor: Floor,
        }
    }

    fn read(letter: &str) -> Result<Option<i64>, Vec<Mistake>> {
        let fields: Fields = serde_json::from_str(letter).expect("JSON");
        let read = fields.read::<Order>();
        read.map(|here| here.floor.map(|floor| floor.0)).map_err(|wrong| wrong.0)
    }

    fn no(field: &str, fault: Fault) -> Result<Option<i64>, Vec<Mistake>> {
        Err(vec![Mistake { field: field.to_owned(), fault }])
    }

    #[test]
    fn a_letter_has_only_one_meaning() {
        assert_eq!(read(r"{}"), Ok(None));
        assert_eq!(read(r#"{"floor": null}"#), Ok(None));
        assert_eq!(read(r#"{"floor": 3.0}"#), Ok(Some(3)));
        assert_eq!(read(r#"{"floor": -0.3e1}"#), Ok(Some(-3)));
        assert_eq!(read(r#"{"floor": 3.5}"#), no("floor", Fault::NotWhole));
        assert_eq!(read(r#"{"floor": "3"}"#), no("floor", Fault::NotWhole));
        assert_eq!(read(r#"{"floor": 1, "floor": 2}"#), no("floor", Fault::Twice));
        assert_eq!(read(r#"{"flor": 3}"#), no("flor", Fault::Unknown));
    }

    #[test]
    fn nobody_gets_a_long_answer_for_a_short_question() {
        let letter: Vec<_> = (0..500).map(|n| format!(r#""{n}":0"#)).collect();
        let wrong = read(&format!("{{{}}}", letter.join(","))).expect_err("nobody knows them");
        assert_eq!(wrong.len(), 20);
    }

    #[test]
    fn a_number_in_an_address_has_one_form() {
        let one = |text: &str| number_or_text::<Order>(("floor".to_owned(), text.to_owned())).1;
        assert_eq!(one("-3"), json!(-3));
        for text in ["+3", "03", " 3", "3.0", "", "three"] {
            assert_eq!(one(text), json!(text));
        }
    }

    #[test]
    fn the_paper_asks_the_same_rule() {
        let [Wanted { name, must, rule, .. }] = <Order as crate::Question>::FIELDS else {
            panic!("there is one field")
        };
        assert_eq!((*name, *must, *rule), ("floor", false, Floor::RULE));
    }
}
