//! The fourth door. actix-web brings everything along: the loop at the door, the limits, and the
//! way home. Every worker has a house of its own, with a thread of its own.

mod slips;

use actix_web::body::MessageBody;
use actix_web::dev::{ServiceRequest, ServiceResponse};
use actix_web::http::header::{HeaderName, HeaderValue};
use actix_web::middleware::{Next, from_fn};
use actix_web::{App, HttpResponse, HttpServer, web};
use desk::{Desk, Health, LETTER, LONGEST_NOTE, LONGEST_PHOTO, Lost, Note, Refused, SILENCE, Said};
use slips::{Badge, Hers, No, Number};
use std::io;
use std::sync::Arc;
use std::time::Instant;
use tokio::net::TcpStream;
use tokio::time::timeout;

type Office = web::Data<Desk>;

#[actix_web::main]
async fn main() -> io::Result<()> {
    let (desk, door) = desk::open()?;
    let office = Office::from(Arc::clone(&desk));
    HttpServer::new(move || {
        App::new().app_data(office.clone()).configure(house).wrap(from_fn(envelope))
    })
    .client_request_timeout(LETTER)
    .keep_alive(SILENCE)
    .shutdown_timeout(desk::GOODBYE.as_secs())
    .on_connect(|phone, _| {
        if let Some(phone) = phone.downcast_ref::<TcpStream>() {
            desk::manners(phone);
        }
    })
    .listen(door.into_std()?)?
    .run()
    .await?;
    desk.quiet().await;
    println!("everybody has gone home");
    Ok(())
}

/// Which desk is for which wish, and how long may a letter be?
fn house(house: &mut web::ServiceConfig) {
    let note =
        web::JsonConfig::default().limit(LONGEST_NOTE).error_handler(|why, _| No::from(why).into());
    house
        .app_data(note)
        .app_data(web::PayloadConfig::new(LONGEST_PHOTO))
        .service(
            web::resource("/health")
                .route(web::get().to(health))
                .route(web::head().to(health))
                .default_service(web::to(async || not_here("GET, HEAD"))),
        )
        .service(
            web::resource("/things")
                .route(web::get().to(things))
                .route(web::head().to(things))
                .default_service(web::to(async || not_here("GET, HEAD"))),
        )
        .service(
            web::resource("/things/{thing}/bring")
                .route(web::post().to(bring))
                .default_service(web::to(async || not_here("POST"))),
        )
        .service(
            web::resource("/things/{thing}/photo")
                .route(web::get().to(photo))
                .route(web::head().to(photo))
                .route(web::put().to(keep_photo))
                .default_service(web::to(async || not_here("GET, HEAD, PUT"))),
        )
        .default_service(web::to(async || Err::<HttpResponse, _>(No(Refused::Nothing))));
}

async fn health() -> web::Json<Health> {
    web::Json(Health { ok: true })
}

async fn things(desk: Office, Badge(badge): Badge) -> Result<web::Json<Vec<Lost>>, No> {
    Ok(web::Json(desk.things(&badge)?))
}

async fn bring(
    desk: Office,
    Badge(badge): Badge,
    Number(thing): Number,
    web::Json(note): web::Json<Note>,
) -> Result<HttpResponse, No> {
    Ok(match desk.bring(&badge, thing, note).await? {
        Said::Now(coming) => HttpResponse::Created().json(coming),
        Said::Before(coming) => HttpResponse::Ok().json(coming),
        Said::Working => HttpResponse::Accepted().json(desk::STILL_WORKING),
    })
}

/// If the thing is not hers, nobody waits for the photo.
async fn keep_photo(
    desk: Office,
    Hers { badge, thing }: Hers,
    photo: Result<web::Bytes, actix_web::Error>,
) -> Result<HttpResponse, No> {
    desk.keep_photo(&badge, thing, photo.map_err(No::from)?)?;
    Ok(HttpResponse::NoContent().finish())
}

async fn photo(desk: Office, Hers { badge, thing }: Hers) -> Result<HttpResponse, No> {
    let photo = desk.photo(&badge, thing)?;
    Ok(HttpResponse::Ok().content_type("image/jpeg").body(photo))
}

fn not_here(allow: &'static str) -> HttpResponse {
    let no = Refused::Method;
    HttpResponse::MethodNotAllowed().insert_header(("allow", allow)).json(no.sorry())
}

/// It lies around everything else, and writes on the envelope how long we have needed. If a letter
/// takes too long, it ends here.
async fn envelope(
    letter: ServiceRequest,
    next: Next<impl MessageBody>,
) -> Result<ServiceResponse<impl MessageBody>, actix_web::Error> {
    let begin = Instant::now();
    let mut answer = timeout(LETTER, next.call(letter)).await.map_err(|_| No(Refused::Late))??;
    let took = format!("desk;dur={:.2}", begin.elapsed().as_secs_f64() * 1e3);
    if let Ok(took) = HeaderValue::from_str(&took) {
        answer.headers_mut().insert(HeaderName::from_static("server-timing"), took);
    }
    Ok(answer)
}
