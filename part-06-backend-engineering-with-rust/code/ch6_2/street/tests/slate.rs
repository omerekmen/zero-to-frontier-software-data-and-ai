//! This test looks at the slate, and all tests of one file share it. So it has a file of its own.

use std::future::poll_fn;
use std::task::Poll;
use std::time::Duration;
use street::{Sleeper, nap, on_the_slate, run};

#[test]
fn whoever_moves_away_wipes_his_line_off_the_slate() {
    let mut sleeper: Sleeper = Box::pin(nap(Duration::from_secs(3_600)));
    assert_eq!(on_the_slate(), 0); // nobody has looked at him yet, so nothing has happened
    run(poll_fn(|context| {
        assert!(sleeper.as_mut().poll(context).is_pending());
        Poll::Ready(())
    }));
    assert_eq!(on_the_slate(), 1);
    drop(sleeper);
    assert_eq!(on_the_slate(), 0);
}
