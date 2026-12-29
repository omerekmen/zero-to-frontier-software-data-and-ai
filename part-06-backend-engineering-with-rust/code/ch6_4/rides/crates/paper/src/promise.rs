//! One line for every field, and everything else is made out of it: the type, the reader, and the
//! paper.

use crate::question::Fields;
use rules::{Reader, Rule};
use serde_json::{Map, Value, json};
use std::collections::BTreeMap;

/// Something that can be drawn on the paper.
pub trait Shape {
    /// What does it look like?
    fn shape(names: &mut Names) -> Value;
}

impl Shape for String {
    fn shape(_: &mut Names) -> Value {
        json!({"type": "string"})
    }
}

impl Shape for u32 {
    fn shape(_: &mut Names) -> Value {
        json!({"type": "integer", "minimum": 0})
    }
}

impl Shape for i32 {
    fn shape(_: &mut Names) -> Value {
        json!({"type": "integer"})
    }
}

impl<T: Shape> Shape for Vec<T> {
    fn shape(names: &mut Names) -> Value {
        json!({"type": "array", "items": T::shape(names)})
    }
}

/// Everything on the paper that has a name. All others only point to it.
#[derive(Debug, Default)]
pub struct Names(pub(crate) BTreeMap<&'static str, Value>);

impl Names {
    /// Points to this name. If nobody has drawn it yet, we do it now.
    pub fn point_to(&mut self, name: &'static str, draw: impl FnOnce(&mut Self) -> Value) -> Value {
        if !self.0.contains_key(name) {
            self.0.insert(name, Value::Null); // whoever points to himself would never be done
            let drawn = draw(self);
            self.0.insert(name, drawn);
        }
        json!({"$ref": format!("#/components/schemas/{name}")})
    }
}

/// An object, while we draw it.
#[derive(Debug)]
pub struct Drawing {
    about: &'static str,
    must: Vec<&'static str>,
    fields: Map<String, Value>,
}

impl Drawing {
    /// An empty object.
    #[must_use]
    pub fn new(about: &'static str) -> Self {
        Self { about, must: vec![], fields: Map::new() }
    }

    /// This field is always there, and there is always something in it.
    pub fn must(&mut self, name: &'static str, about: &'static str, shape: Value) {
        let name = name.trim_start_matches("r#");
        self.must.push(name);
        self.fields.insert(name.to_owned(), with(shape, about));
    }

    /// This field is always there, but it can be `null`.
    pub fn may(&mut self, name: &'static str, about: &'static str, shape: Value) {
        self.must(name, about, or_null(shape));
    }

    /// The finished object. We say nothing about other fields. So one day, there may be more.
    #[must_use]
    pub fn done(self) -> Value {
        let Self { about, must, fields } = self;
        json!({"type": "object", "description": about.trim(), "required": must,
               "properties": fields})
    }
}

/// Writes a sentence for people next to a shape.
pub(crate) fn with(shape: Value, about: &str) -> Value {
    let mut told = Map::from_iter([("description".to_owned(), about.trim().into())]);
    if let Value::Object(shape) = shape {
        told.extend(shape);
    }
    Value::Object(told)
}

/// The same shape, or nothing.
pub(crate) fn or_null(mut shape: Value) -> Value {
    match shape.get("type").cloned() {
        Some(kind @ Value::String(_)) => {
            shape["type"] = json!([kind, "null"]);
            shape
        }
        _ => json!({"anyOf": [shape, {"type": "null"}]}),
    }
}

/// A rule, as it looks on the paper. The reader asks the same rule.
#[must_use]
pub fn drawn(rule: Rule) -> Value {
    match rule {
        Rule::Text { shortest, longest } => {
            json!({"type": "string", "minLength": shortest, "maxLength": longest})
        }
        Rule::Whole { lowest, highest } => {
            json!({"type": "integer", "minimum": lowest, "maximum": highest})
        }
        Rule::OneOf(words) => json!({"type": "string", "enum": words}),
        Rule::Ours => json!({"type": "string", "format": "ours"}),
    }
}

/// One field of a question.
#[derive(Debug, Clone, Copy)]
pub struct Wanted {
    /// Its name.
    pub name: &'static str,
    /// What is it for?
    pub about: &'static str,
    /// Does it have to be there?
    pub must: bool,
    /// What may stand in it?
    pub rule: Rule,
}

/// Something that somebody else sends to us.
pub trait Question {
    /// What we have in our hands after reading it.
    type Is;
    /// Its name on the paper.
    const NAME: &'static str;
    /// What is it for?
    const ABOUT: &'static str;
    /// Its fields.
    const FIELDS: &'static [Wanted];

    /// Reads all fields. The reader keeps everything that is wrong.
    fn read(fields: &Fields, reader: &mut Reader) -> Option<Self::Is>;
}

/// Makes a promise out of one line for every field.
///
/// `must` means that the field is always there. In a question, `may` means that somebody can leave
/// it out. In an answer, it means that there can be `null` in it.
#[macro_export]
macro_rules! promise {
    (
        $(#[doc = $about:literal])+
        $vis:vis question $name:ident for $is:path {
            $($(#[doc = $told:literal])+ $word:ident $field:ident: $type:ty,)+
        }
    ) => {
        $(#[doc = $about])+
        #[derive(Debug)]
        $vis struct $name;

        impl $crate::Question for $name {
            type Is = $is;
            const NAME: &'static str = stringify!($name);
            const ABOUT: &'static str = concat!($($about),+);
            const FIELDS: &'static [$crate::Wanted] = &[$($crate::Wanted {
                name: stringify!($field),
                about: concat!($($told),+),
                must: $crate::promise!(@is $word),
                rule: <$type as $crate::Field>::RULE,
            }),+];

            fn read(fields: &$crate::Fields, reader: &mut $crate::Reader) -> Option<Self::Is> {
                $(let $field = reader.$word::<$type>(
                    stringify!($field),
                    fields.get(stringify!($field)),
                );)+
                type Is = $is;
                Some(Is { $($field: $crate::promise!(@open $word $field)),+ })
            }
        }
    };
    (
        $(#[doc = $about:literal])+
        $vis:vis answer $name:ident {
            $($(#[doc = $told:literal])+ $word:ident $field:ident: $type:ty,)+
        }
    ) => {
        $(#[doc = $about])+
        #[derive(Debug, Clone, PartialEq, Eq, serde::Serialize)]
        $vis struct $name {
            $($(#[doc = $told])+ pub $field: $crate::promise!(@type $word $type),)+
        }

        impl $crate::Shape for $name {
            fn shape(names: &mut $crate::Names) -> $crate::Value {
                names.point_to(stringify!($name), |names| {
                    let mut drawing = $crate::Drawing::new(concat!($($about),+));
                    $(drawing.$word(
                        stringify!($field),
                        concat!($($told),+),
                        <$type as $crate::Shape>::shape(names),
                    );)+
                    drawing.done()
                })
            }
        }
    };
    (@is must) => { true };
    (@is may) => { false };
    (@open must $field:ident) => { $field? };
    (@open may $field:ident) => { $field };
    (@type must $type:ty) => { $type };
    (@type may $type:ty) => { Option<$type> };
}
