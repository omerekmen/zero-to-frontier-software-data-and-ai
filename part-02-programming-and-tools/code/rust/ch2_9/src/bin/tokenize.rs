//! Chapter 2.9, layer 6: train and use a byte-level BPE tokenizer with the tokenizers crate,
//! the Rust library underneath Hugging Face's Python `tokenizers` package.

use ch2_9::timed_ms;
use tokenizers::decoders::DecoderWrapper;
use tokenizers::models::bpe::{BPE, BpeTrainerBuilder};
use tokenizers::normalizers::NormalizerWrapper;
use tokenizers::pre_tokenizers::byte_level::ByteLevel;
use tokenizers::processors::PostProcessorWrapper;
use tokenizers::{AddedToken, Tokenizer, TokenizerBuilder, TokenizerImpl};

type Bpe = TokenizerImpl<BPE, NormalizerWrapper, ByteLevel, PostProcessorWrapper, DecoderWrapper>;

fn main() -> tokenizers::Result<()> {
    let list = std::fs::read_to_string("../../python/data/corpus_files.txt")?;
    let files: Vec<String> = list.split_whitespace().map(String::from).collect();
    let texts: Vec<String> = files
        .iter()
        .map(std::fs::read_to_string)
        .collect::<Result<_, _>>()?;
    let mb = texts.iter().map(|t| t.len()).sum::<usize>() as f64 / 1e6;

    let mut trainer = BpeTrainerBuilder::new()
        .vocab_size(8000)
        .min_frequency(2)
        .show_progress(false)
        .special_tokens(vec![AddedToken::from("<|end|>", true)])
        .initial_alphabet(ByteLevel::alphabet().into_iter().collect())
        .build();
    let mut tok: Bpe = TokenizerBuilder::new()
        .with_model(BPE::default())
        .with_normalizer(None)
        .with_pre_tokenizer(Some(ByteLevel::default()))
        .with_post_processor(None)
        .with_decoder(Some(ByteLevel::default().into()))
        .build()?;
    let (ms, trained) = timed_ms(|| {
        tok.train_from_files(&mut trainer, files.clone())
            .map(|_| ())
    });
    trained?;
    println!(
        "1. trained on {} files ({mb:.1} MB) in {:.2} s, vocabulary {}",
        files.len(),
        ms / 1e3,
        tok.get_vocab_size(true)
    );

    let line = "def fare(distance_km: float) -> float:";
    let enc = tok.encode(line, true)?;
    println!(
        "2. {line:?} -> {} tokens: {:?}",
        enc.get_ids().len(),
        enc.get_tokens()
    );
    println!(
        "   ids {:?}, decoded back: {:?}",
        enc.get_ids(),
        tok.decode(enc.get_ids(), true)?
    );

    let inputs: Vec<&str> = texts.iter().map(String::as_str).collect();
    let mut best = f64::INFINITY;
    let mut n_tokens = 0;
    for _ in 0..3 {
        let (ms, encs) = timed_ms(|| tok.encode_batch(inputs.clone(), true));
        n_tokens = encs?.iter().map(|e| e.get_ids().len()).sum::<usize>();
        best = best.min(ms);
    }
    println!(
        "3. encode_batch: {n_tokens} tokens in {best:.0} ms, {:.1} MB/s, {:.2} bytes per token",
        mb / (best / 1e3),
        mb * 1e6 / n_tokens as f64
    );

    // The tokenizer the Python script trained on the same files, loaded from its JSON file.
    let py = Tokenizer::from_file("../../python/models/tokenizer_python.json")?;
    let same_vocab = py.get_vocab(true) == tok.get_vocab(true);
    let same_ids = py.encode(line, true)?.get_ids() == enc.get_ids();
    println!(
        "4. Python's tokenizer: same vocabulary {same_vocab}, same ids for the line {same_ids}"
    );
    Ok(())
}
