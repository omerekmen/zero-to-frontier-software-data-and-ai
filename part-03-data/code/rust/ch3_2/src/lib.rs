//! Chapter 3.2: reading Parquet selectively: some columns, some row groups.

use arrow::array::AsArray;
use arrow::compute::cast;
use arrow::datatypes::{DataType, Float64Type};
use parquet::arrow::ProjectionMask;
use parquet::arrow::arrow_reader::ParquetRecordBatchReaderBuilder;
use parquet::file::metadata::ParquetMetaData;
use parquet::file::reader::ChunkReader;
use parquet::file::statistics::Statistics;
use std::collections::BTreeMap;
use std::error::Error;

/// Sum of fares and number of rides, per city.
pub type Totals = BTreeMap<String, (f64, u64)>;

/// Sum and count of `fare_eur` per `city`, decoding only `columns` and, if given, only `row_groups`.
pub fn fares_by_city<R: ChunkReader + 'static>(
    reader: R,
    columns: &[&str],
    row_groups: Option<Vec<usize>>,
) -> Result<Totals, Box<dyn Error>> {
    let builder = ParquetRecordBatchReaderBuilder::try_new(reader)?;
    let mask = ProjectionMask::columns(builder.parquet_schema(), columns.iter().copied());
    let mut builder = builder.with_projection(mask);
    if let Some(groups) = row_groups {
        builder = builder.with_row_groups(groups);
    }
    let mut totals = Totals::new();
    for batch in builder.build()? {
        let batch = batch?;
        // Files differ in how they store text (Utf8, LargeUtf8, Utf8View); cast to one type
        let city = cast(
            batch.column_by_name("city").ok_or("no city")?,
            &DataType::Utf8,
        )?;
        let city = city.as_string::<i32>();
        let fare = batch
            .column_by_name("fare_eur")
            .ok_or("no fare_eur")?
            .as_primitive::<Float64Type>();
        for (c, f) in city.iter().zip(fare.iter()) {
            let (Some(c), Some(f)) = (c, f) else { continue };
            match totals.get_mut(c) {
                Some(t) => *t = (t.0 + f, t.1 + 1),
                None => {
                    totals.insert(c.to_string(), (f, 1));
                }
            }
        }
    }
    Ok(totals)
}

/// Row groups whose min and max for a text column could contain `value`; groups without statistics are kept.
pub fn row_groups_containing(meta: &ParquetMetaData, column: &str, value: &str) -> Vec<usize> {
    let Some(col) = meta
        .file_metadata()
        .schema_descr()
        .columns()
        .iter()
        .position(|c| c.name() == column)
    else {
        return (0..meta.num_row_groups()).collect();
    };
    let v = value.as_bytes();
    (0..meta.num_row_groups())
        .filter(|&i| match meta.row_group(i).column(col).statistics() {
            Some(Statistics::ByteArray(s)) => match (s.min_opt(), s.max_opt()) {
                (Some(lo), Some(hi)) => lo.data() <= v && v <= hi.data(),
                _ => true,
            },
            _ => true,
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    use arrow::array::{Float64Array, RecordBatch, StringArray};
    use arrow::datatypes::{Field, Schema};
    use bytes::Bytes;
    use parquet::arrow::ArrowWriter;
    use parquet::file::properties::WriterProperties;
    use std::sync::Arc;

    /// Six rides sorted by city, written two rows to a row group.
    fn small_file() -> Bytes {
        let schema = Arc::new(Schema::new(vec![
            Field::new("city", DataType::Utf8, false),
            Field::new("fare_eur", DataType::Float64, false),
        ]));
        let batch = RecordBatch::try_new(
            schema.clone(),
            vec![
                Arc::new(StringArray::from(vec![
                    "Lisbon", "Lisbon", "Porto", "Porto", "Seville", "Seville",
                ])),
                Arc::new(Float64Array::from(vec![5.0, 7.0, 4.0, 6.0, 3.0, 9.0])),
            ],
        )
        .unwrap();
        let props = WriterProperties::builder()
            .set_max_row_group_row_count(Some(2))
            .build();
        let mut buf = Vec::new();
        let mut writer = ArrowWriter::try_new(&mut buf, schema, Some(props)).unwrap();
        writer.write(&batch).unwrap();
        writer.close().unwrap();
        Bytes::from(buf)
    }

    #[test]
    fn totals_per_city() {
        let t = fares_by_city(small_file(), &["city", "fare_eur"], None).unwrap();
        assert_eq!(t["Lisbon"], (12.0, 2));
        assert_eq!(t["Seville"], (12.0, 2));
    }

    #[test]
    fn statistics_pick_the_right_row_group() {
        let file = small_file();
        let meta = ParquetRecordBatchReaderBuilder::try_new(file.clone())
            .unwrap()
            .metadata()
            .clone();
        assert_eq!(meta.num_row_groups(), 3);
        let groups = row_groups_containing(&meta, "city", "Porto");
        assert_eq!(groups, vec![1]);
        let t = fares_by_city(file, &["city", "fare_eur"], Some(groups)).unwrap();
        assert_eq!(t.len(), 1);
        assert_eq!(t["Porto"], (10.0, 2));
    }
}
