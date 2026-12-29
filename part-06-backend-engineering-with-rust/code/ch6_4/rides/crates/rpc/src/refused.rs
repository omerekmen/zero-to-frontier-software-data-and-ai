//! Every *no*, with the numbers of gRPC. There are only sixteen of them, and nobody can add one.
//! So the word goes along, too.

use counter::{NotBrought, Nothing, Stranger};
use rules::{Mistake, WRONG, Why};
use tonic::{Code, Status};
use tonic_types::{ErrorDetails, FieldViolation, StatusExt};

const HOUSE: &str = "rides.example";

pub fn stranger(no: Stranger) -> Status {
    refused(Code::Unauthenticated, no.why(), vec![])
}

pub fn nothing(no: Nothing) -> Status {
    refused(Code::NotFound, no.why(), vec![])
}

pub fn not_brought(no: NotBrought) -> Status {
    let code = match no {
        NotBrought::Nothing => Code::NotFound,
        NotBrought::Courier => Code::Unavailable, // try it again a little later
        NotBrought::NotStored => Code::Internal,
        NotBrought::Full => Code::ResourceExhausted,
    };
    refused(code, no.why(), vec![])
}

pub fn wrong(mistakes: &[Mistake]) -> Status {
    let violations = mistakes.iter().map(|Mistake { field, fault }| FieldViolation {
        reason: capitals(fault.code()),
        ..FieldViolation::new(field, fault.to_string())
    });
    refused(Code::InvalidArgument, WRONG, violations.collect())
}

fn refused(code: Code, Why { word, title }: Why, violations: Vec<FieldViolation>) -> Status {
    let mut details = ErrorDetails::with_error_info(capitals(word), HOUSE, []);
    if !violations.is_empty() {
        details.set_bad_request(violations);
    }
    Status::with_error_details(code, title, details)
}

/// In gRPC, such words are written in capitals.
fn capitals(word: &str) -> String {
    word.replace('-', "_").to_ascii_uppercase()
}
