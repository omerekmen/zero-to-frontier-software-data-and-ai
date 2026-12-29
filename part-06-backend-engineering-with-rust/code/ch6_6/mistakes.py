"""Thirteen mistakes, and four ways to ask. Who notices each of them, and when?

We write every mistake into a small program, give it to the compiler, and start it if there is a
program. First it gets a usual question, and then a rare one.

    uv run --frozen mistakes.py
"""

import os
import subprocess
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from tempfile import TemporaryDirectory

import psycopg

from homes import shelves
from shelf import HERE

WAYS = {
    "sqlx, as a text": """
        use sqlx::{query_as, query_scalar};
        type Line = sqlx::PgPool;
        async fn open() -> Line { sqlx::PgPool::connect(&address()).await.expect("open") }
    """,
    "sqlx, checked": """
        use sqlx::{query, query_scalar};
        type Line = sqlx::PgPool;
        async fn open() -> Line { sqlx::PgPool::connect(&address()).await.expect("open") }
    """,
    "Diesel": """
        use diesel::{dsl::count_star, prelude::*};
        use diesel_async::{AsyncConnection, AsyncPgConnection as Line, RunQueryDsl};
        use orms::diesel_way::tables::{deliveries, guests, rides, things};
        async fn open() -> Line { Line::establish(&address()).await.expect("open") }
    """,
    "SeaORM": """
        use orms::seaorm_way::tables::{deliveries, guests, rides, things};
        use sea_orm::{DatabaseConnection as Line, *};
        async fn open() -> Line { Database::connect(address()).await.expect("open") }
    """,
}
TEXT, CHECKED, DIESEL, SEAORM = WAYS

MAIN = """
#![allow(unused, clippy::all)]
WAY
type Found = Result<String, Box<dyn std::error::Error>>;
fn address() -> String { std::env::var("SHELF_ADDRESS").expect("an address") }
async fn ask(line: &mut Line, thing: i32) -> Found { BODY }
#[tokio::main]
async fn main() {
    let mut line = open().await;
    for thing in [USUAL, RARE] {
        match ask(&mut line, thing).await {
            Ok(found) => println!("ok {found}"),
            Err(no) => println!("no {no}"),
        }
    }
}
"""


@dataclass
class Mistake:
    """What is wrong, which things we ask for, and how it looks in each way."""

    name: str
    ways: dict[str, str]
    usual: int = 5
    rare: int = 5
    later: str = ""  # this happens to the tables after the program is built
    right: str = ""
    found: dict[str, str] = field(default_factory=dict)


HERS = 'guests::Entity::find().filter(guests::COLUMN.badge.eq("ana-17"))'
ONE = 'deliveries::Entity::find_by_id(thing).one(line).await?.expect("it is there")'
JOIN = (
    "SELECT what, cents FROM things LEFT JOIN deliveries USING (thing) WHERE thing = $1"
)
LEFT = "things::table.left_join(deliveries::table).filter(things::thing.eq(thing))"
BOTH = "things::Entity::find_by_id(thing).find_also_related(deliveries::Entity)"
WRONG = "SELECT count(*) FROM things JOIN rides ON things.thing = rides.ride WHERE guest = 9"
ALL = "SELECT count(*) FROM things JOIN rides USING (ride) WHERE thing > $1"
BADGE = (
    'let badge = if thing == 5 { "ana-17" } else { "\' OR true ORDER BY metres --" };'
)
BY_HAND = "format!(\"SELECT * FROM guests WHERE badge = '{badge}'\")"
RIGHT = "SELECT metres FROM guests WHERE badge = $1"

MISTAKES = [
    Mistake(
        "no mistake at all",
        {
            TEXT: f'let n: i32 = query_scalar("{RIGHT}").bind("ana-17").fetch_one(&*line).await?; Ok(n.to_string())',
            CHECKED: f'let n: i32 = query_scalar!("{RIGHT}", "ana-17").fetch_one(&*line).await?; Ok(n.to_string())',
            DIESEL: 'let n: i32 = guests::table.filter(guests::badge.eq("ana-17")).select(guests::metres).first(line).await?; Ok(n.to_string())',
            SEAORM: f'let ana = {HERS}.one(line).await?.expect("Ana"); Ok(ana.metres.to_string())',
        },
        right="ok 2000",
    ),
    Mistake(
        "a letter is missing in the name of a column",
        {
            TEXT: 'let n: i32 = query_scalar("SELECT metre FROM guests WHERE badge = $1").bind("ana-17").fetch_one(&*line).await?; Ok(n.to_string())',
            CHECKED: 'let n: i32 = query_scalar!("SELECT metre FROM guests WHERE badge = $1", "ana-17").fetch_one(&*line).await?; Ok(n.to_string())',
            DIESEL: 'let n: i32 = guests::table.filter(guests::badge.eq("ana-17")).select(guests::metre).first(line).await?; Ok(n.to_string())',
            SEAORM: f'let ana = {HERS}.one(line).await?.expect("Ana"); Ok(ana.metre.to_string())',
        },
    ),
    Mistake(
        "a badge is compared with a number",
        {
            TEXT: f'let n: i32 = query_scalar("{RIGHT}").bind(17).fetch_one(&*line).await?; Ok(n.to_string())',
            CHECKED: f'let n: i32 = query_scalar!("{RIGHT}", 17).fetch_one(&*line).await?; Ok(n.to_string())',
            DIESEL: "let n: i32 = guests::table.filter(guests::badge.eq(17)).select(guests::metres).first(line).await?; Ok(n.to_string())",
            SEAORM: 'let ana = guests::Entity::find().filter(guests::COLUMN.badge.eq(17)).one(line).await?.expect("Ana"); Ok(ana.metres.to_string())',
        },
    ),
    Mistake(
        "a word is read as a number",
        {
            TEXT: 'let n: i32 = query_scalar("SELECT what FROM things WHERE thing = $1").bind(thing).fetch_one(&*line).await?; Ok(n.to_string())',
            CHECKED: 'let n: i32 = query_scalar!("SELECT what FROM things WHERE thing = $1", thing).fetch_one(&*line).await?; Ok(n.to_string())',
            DIESEL: "let n: i32 = things::table.find(thing).select(things::what).first(line).await?; Ok(n.to_string())",
            SEAORM: 'let n: i32 = things::Entity::find_by_id(thing).one(line).await?.expect("a thing").what; Ok(n.to_string())',
        },
    ),
    Mistake(
        "nobody thinks of the empty floor",
        {
            TEXT: 'let n: i32 = query_scalar("SELECT floor FROM deliveries WHERE thing = $1").bind(thing).fetch_one(&*line).await?; Ok(n.to_string())',
            CHECKED: 'let n: i32 = query_scalar!("SELECT floor FROM deliveries WHERE thing = $1", thing).fetch_one(&*line).await?; Ok(n.to_string())',
            DIESEL: "let n: i32 = deliveries::table.find(thing).select(deliveries::floor).first(line).await?; Ok(n.to_string())",
            SEAORM: f"let n: i32 = {ONE}.floor; Ok(n.to_string())",
        },
        rare=6,
    ),
    Mistake(
        "nobody thinks of things without a wish",
        {
            TEXT: f'let both: (String, i32) = query_as("{JOIN}").bind(thing).fetch_one(&*line).await?; Ok(both.1.to_string())',
            CHECKED: f'let n: i32 = query!("{JOIN}", thing).fetch_one(&*line).await?.cents; Ok(n.to_string())',
            DIESEL: f"let both: (String, i32) = {LEFT}.select((things::what, deliveries::cents)).first(line).await?; Ok(both.1.to_string())",
            SEAORM: f'let (_, delivery) = {BOTH}.one(line).await?.expect("a thing"); Ok(delivery.cents.to_string())',
        },
        rare=7,
    ),
    Mistake(
        "... and the question ends with LIMIT",
        {
            TEXT: f'let both: (String, i32) = query_as("{JOIN} LIMIT 1").bind(thing).fetch_one(&*line).await?; Ok(both.1.to_string())',
            CHECKED: f'let n: i32 = query!("{JOIN} LIMIT 1", thing).fetch_one(&*line).await?.cents; Ok(n.to_string())',
            DIESEL: f"let both: (String, i32) = {LEFT}.select((things::what, deliveries::cents)).limit(1).first(line).await?; Ok(both.1.to_string())",
            SEAORM: f'let (_, delivery) = {BOTH}.limit(1).one(line).await?.expect("a thing"); Ok(delivery.cents.to_string())',
        },
        rare=7,
    ),
    Mistake(
        "one of two values is forgotten",
        {
            TEXT: 'let what: String = query_scalar("SELECT what FROM things WHERE thing = $1 AND ride > $2").bind(thing).fetch_one(&*line).await?; Ok(what)',
            CHECKED: 'let what: String = query_scalar!("SELECT what FROM things WHERE thing = $1 AND ride > $2", thing).fetch_one(&*line).await?; Ok(what)',
        },
    ),
    Mistake(
        "GROUP BY is forgotten",
        {
            TEXT: 'let rows: Vec<(i32, i64)> = query_as("SELECT guest, count(*) FROM rides").fetch_all(&*line).await?; Ok(format!("{rows:?}"))',
            CHECKED: 'let rows = query!("SELECT guest, count(*) FROM rides").fetch_all(&*line).await?; Ok(format!("{rows:?}"))',
            DIESEL: 'let rows: Vec<(i32, i64)> = rides::table.select((rides::guest, count_star())).load(line).await?; Ok(format!("{rows:?}"))',
            SEAORM: 'let rows: Vec<(i32, i64)> = rides::Entity::find().select_only().column(rides::Column::Guest).column_as(rides::Column::Ride.count(), "n").into_tuple().all(line).await?; Ok(format!("{rows:?}"))',
        },
    ),
    Mistake(
        "the column has got another name since",
        {
            TEXT: f'let n: i32 = query_scalar("{RIGHT}").bind("ana-17").fetch_one(&*line).await?; Ok(n.to_string())',
            CHECKED: f'let n: i32 = query_scalar!("{RIGHT}", "ana-17").fetch_one(&*line).await?; Ok(n.to_string())',
            DIESEL: 'let n: i32 = guests::table.filter(guests::badge.eq("ana-17")).select(guests::metres).first(line).await?; Ok(n.to_string())',
            SEAORM: f'let ana = {HERS}.one(line).await?.expect("Ana"); Ok(ana.metres.to_string())',
        },
        later="ALTER TABLE guests RENAME COLUMN metres TO way",
    ),
    Mistake(
        "a guest writes a part of the question",
        {
            TEXT: f"{BADGE} let row: (i32, String, i32) = query_as(&{BY_HAND}).fetch_one(&*line).await?; Ok(row.1)",
            CHECKED: f"{BADGE} let row = query!({BY_HAND}).fetch_one(&*line).await?; Ok(row.badge)",
            DIESEL: "#[derive(QueryableByName)] #[diesel(table_name = guests)] struct Guest { badge: String }"
            f" {BADGE} let row: Guest = diesel::sql_query({BY_HAND}).get_result(line).await?; Ok(row.badge)",
            SEAORM: f'{BADGE} let sql = Statement::from_string(DbBackend::Postgres, {BY_HAND}); let row = guests::Entity::find().from_raw_sql(sql).one(line).await?.expect("somebody"); Ok(row.badge)',
        },
        rare=6,
        right="ok nobody",
    ),
    Mistake(
        "two numbers that do not belong together",
        {
            TEXT: f'let n: i64 = query_scalar("{WRONG}").fetch_one(&*line).await?; Ok(n.to_string())',
            CHECKED: f'let n = query_scalar!("{WRONG}").fetch_one(&*line).await?; Ok(n.unwrap_or_default().to_string())',
            DIESEL: "let n: i64 = things::table.inner_join(rides::table.on(things::thing.eq(rides::ride))).filter(rides::guest.eq(9)).count().get_result(line).await?; Ok(n.to_string())",
            SEAORM: "let on = things::Entity::belongs_to(rides::Entity).from(things::Column::Thing).to(rides::Column::Ride).into(); let n = things::Entity::find().join(JoinType::InnerJoin, on).filter(rides::Column::Guest.eq(9)).count(line).await?; Ok(n.to_string())",
        },
        right="ok 10",
    ),
    Mistake(
        "nobody asks whose things these are",
        {
            TEXT: f'let n: i64 = query_scalar("{ALL}").bind(0).fetch_one(&*line).await?; Ok(n.to_string())',
            CHECKED: f'let n = query_scalar!("{ALL}", 0).fetch_one(&*line).await?; Ok(n.unwrap_or_default().to_string())',
            DIESEL: "let n: i64 = things::table.inner_join(rides::table).count().get_result(line).await?; Ok(n.to_string())",
            SEAORM: "let n = things::Entity::find().inner_join(rides::Entity).count(line).await?; Ok(n.to_string())",
        },
        right="ok 10",
    ),
]


@contextmanager
def workshop() -> Iterator[Path]:
    """A small package of its own, with the same packages from outside as `orms`."""
    orms = HERE / "orms"
    _, _, rest = (orms / "Cargo.toml").read_text().partition("[dependencies]\n")
    packages = rest.partition("\n\n")[0].replace('"derive"', '"macros"').splitlines()
    packages = [f'orms = {{ path = "{orms}" }}', *packages]
    packages = [row for row in packages if not row.startswith("tower")]
    head = ["[package]", 'name = "mistake"', 'edition = "2024"', "[workspace]"]
    with TemporaryDirectory(prefix="mistakes-") as name:
        folder = Path(name)
        (folder / "src").mkdir()
        text = "\n".join([*head, "[dependencies]", *packages, ""])
        (folder / "Cargo.toml").write_text(text)
        (folder / "Cargo.lock").write_bytes((orms / "Cargo.lock").read_bytes())
        yield folder


def cargo(folder: Path, *words: str, **env: str) -> subprocess.CompletedProcess[str]:
    """Nothing comes from the network, and nothing for a debugger is written down."""
    call = ["cargo", *words, "-q", "--offline"]
    env = (
        os.environ | {"CARGO_PROFILE_DEV_DEBUG": "0", "CARGO_TERM_COLOR": "never"} | env
    )
    return subprocess.run(
        call, cwd=folder, env=env, check=False, capture_output=True, text=True
    )


def who_notices(
    folder: Path, mistake: Mistake, way: str, address: str
) -> tuple[str, str]:
    """Builds the program with this mistake, and asks it."""
    program = MAIN.replace("WAY", WAYS[way]).replace("BODY", mistake.ways[way])
    program = program.replace("USUAL", str(mistake.usual))
    (folder / "src/main.rs").write_text(program.replace("RARE", str(mistake.rare)))
    built = cargo(folder, "build", DATABASE_URL=address)
    if built.returncode:
        first = [row for row in built.stderr.splitlines() if row.startswith("error")]
        if not first or "-->" not in built.stderr:
            raise SystemExit(
                built.stderr
            )  # it is not our mistake that he does not like
        return "compiler", first[0]
    with psycopg.connect(address, autocommit=True) as line:
        if mistake.later:
            line.execute(mistake.later.encode())
    ran = cargo(folder, "run", SHELF_ADDRESS=address, DATABASE_URL=address)
    usual, rare = ran.stdout.splitlines()
    if usual.startswith("no"):
        return "first question", usual
    if rare.startswith("no"):
        return "first time", rare
    return ("fine" if rare == mistake.right else "nobody"), rare


def main() -> None:
    """Every mistake in every way."""
    print(f"{'':44}" + "".join(f"{way:17}" for way in WAYS))
    counted = {way: Counter[str]() for way in WAYS}
    told = []
    with shelves() as new, workshop() as folder:
        for mistake in MISTAKES:
            row = f"{mistake.name:44}"
            for way in WAYS:
                if way not in mistake.ways:
                    row += f"{'cannot happen':17}"
                    continue
                address = new()
                with psycopg.connect(address, autocommit=True) as line:
                    wish = "INSERT INTO deliveries VALUES (%s, '2026-12-12', 'Reception', %s, 830)"
                    line.execute(wish, (5, 2))
                    line.execute(wish, (6, None))
                who, words = who_notices(folder, mistake, way, address)
                counted[way][who] += 1
                told.append(f"{mistake.name} | {way} | {words}")
                row += f"{who:17}"
            print(row.rstrip(), flush=True)
    print()
    for who in ("compiler", "first question", "first time", "nobody", "fine"):
        print(
            f"{who:44}" + "".join(f"{counted[way][who]:<17}" for way in WAYS).rstrip()
        )
    print("\nwhat one can read then:")
    print("\n".join(told))


if __name__ == "__main__":
    main()
