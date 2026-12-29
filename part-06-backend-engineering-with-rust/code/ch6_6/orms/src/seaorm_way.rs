//! SeaORM: a row is a thing that knows its neighbours. Who writes the SQL? We do not see it.

use sea_orm::{
    ActiveModelTrait, DatabaseConnection, DbErr, EntityTrait, ModelTrait, QueryFilter, QueryOrder,
    Set, TransactionTrait,
};

/// The tables, as they are for SeaORM.
pub mod tables {
    #![allow(missing_docs)]
    pub mod guests {
        use sea_orm::entity::prelude::*;

        #[sea_orm::model]
        #[derive(Clone, Debug, PartialEq, Eq, DeriveEntityModel)]
        #[sea_orm(table_name = "guests")]
        pub struct Model {
            #[sea_orm(primary_key, auto_increment = false)]
            pub guest: i32,
            #[sea_orm(unique)]
            pub badge: String,
            pub metres: i32,
        }

        impl ActiveModelBehavior for ActiveModel {}
    }

    pub mod rides {
        use sea_orm::entity::prelude::*;

        #[sea_orm::model]
        #[derive(Clone, Debug, PartialEq, Eq, DeriveEntityModel)]
        #[sea_orm(table_name = "rides")]
        pub struct Model {
            #[sea_orm(primary_key, auto_increment = false)]
            pub ride: i32,
            pub guest: i32,
            pub day: TimeDate,
            pub district: String,
            #[sea_orm(has_many)]
            pub things: HasMany<super::things::Entity>,
        }

        impl ActiveModelBehavior for ActiveModel {}
    }

    pub mod things {
        use sea_orm::entity::prelude::*;

        #[sea_orm::model]
        #[derive(Clone, Debug, PartialEq, Eq, DeriveEntityModel)]
        #[sea_orm(table_name = "things")]
        pub struct Model {
            #[sea_orm(primary_key, auto_increment = false)]
            pub thing: i32,
            pub ride: i32,
            pub day: TimeDate,
            pub what: String,
            #[sea_orm(belongs_to, from = "ride", to = "ride")]
            pub from_ride: BelongsTo<super::rides::Entity>,
            #[sea_orm(has_one)]
            pub delivery: HasOne<super::deliveries::Entity>,
        }

        impl ActiveModelBehavior for ActiveModel {}
    }

    pub mod deliveries {
        use sea_orm::entity::prelude::*;

        #[sea_orm::model]
        #[derive(Clone, Debug, PartialEq, Eq, DeriveEntityModel)]
        #[sea_orm(table_name = "deliveries")]
        pub struct Model {
            #[sea_orm(primary_key, auto_increment = false)]
            pub thing: i32,
            pub day: TimeDate,
            pub ring: String,
            pub floor: Option<i32>,
            pub cents: i32,
            pub courier: Option<String>,
            #[sea_orm(belongs_to, from = "thing", to = "thing")]
            pub of_thing: BelongsTo<super::things::Entity>,
        }

        impl ActiveModelBehavior for ActiveModel {}
    }
}

use tables::{deliveries, guests, rides, things};

/// How far is it to her door?
pub async fn metres(db: &DatabaseConnection, badge: &str) -> Result<Option<i32>, DbErr> {
    let ana = guests::Entity::find().filter(guests::COLUMN.badge.eq(badge)).one(db).await?;
    Ok(ana.map(|ana| ana.metres))
}

/// Somebody moves. One can have the transaction in both forms.
pub async fn moves(db: &DatabaseConnection, guest: i32, metres: i32) -> Result<(), DbErr> {
    let work = db.begin().await?;
    if let Some(somebody) = guests::Entity::find_by_id(guest).one(&work).await? {
        let mut somebody: guests::ActiveModel = somebody.into();
        somebody.metres = Set(metres);
        somebody.update(&work).await?;
    }
    work.commit().await
}

type Year = Vec<(things::Model, Option<deliveries::Model>)>;

/// One question for the list, and one for each thing.
pub async fn year(db: &DatabaseConnection, guest: i32) -> Result<Year, DbErr> {
    let mine = things::Entity::find().inner_join(rides::Entity);
    let mine = mine.filter(rides::COLUMN.guest.eq(guest)).order_by_asc(things::COLUMN.thing);
    let mut year = vec![];
    for thing in mine.all(db).await? {
        let delivery = thing.find_related(deliveries::Entity).one(db).await?;
        year.push((thing, delivery));
    }
    Ok(year)
}

/// One more word, and it asks only once.
pub async fn better_year(db: &DatabaseConnection, guest: i32) -> Result<Year, DbErr> {
    let mine = things::Entity::find().inner_join(rides::Entity);
    let mine = mine.filter(rides::COLUMN.guest.eq(guest)).order_by_asc(things::COLUMN.thing);
    mine.find_also_related(deliveries::Entity).all(db).await
}

/// The same with the loader: we only say what we want to have together.
pub async fn loaded_year(
    db: &DatabaseConnection,
    guest: i32,
) -> Result<Vec<things::ModelEx>, DbErr> {
    things::Entity::load()
        .filter(rides::COLUMN.guest.eq(guest))
        .with(rides::Entity)
        .with(deliveries::Entity)
        .all(db)
        .await
}
