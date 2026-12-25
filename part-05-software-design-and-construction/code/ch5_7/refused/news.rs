//! Somebody has added a new kind of news. Who has to do something about it?

enum News {
    GuestGotOut,
    LateNo,
    GuestForgotUmbrella,
}

fn billing(news: News) -> u32 {
    match news {
        News::GuestGotOut => 724,
        News::LateNo => 400,
    }
}

fn main() {
    let day = [News::GuestGotOut, News::LateNo, News::GuestForgotUmbrella];
    println!("{}", day.map(billing).iter().sum::<u32>());
}
