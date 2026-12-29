package house;

import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.time.Duration;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

/**
 * The office of chapter 6.2, in Java: who may have what, and one piece of work for every wish.
 *
 * <p>Every letter has a virtual thread of its own. So nobody needs an {@code await} here: whoever has
 * to wait simply waits.
 */
final class Office implements AutoCloseable {
    private static final int KEEP = 90;
    private static final Duration BUDGET = Duration.ofMillis(500);

    private record Account(int guest, int cents) {}

    /** Something on the shelf. Perhaps somebody is already bringing it home. */
    static final class Lying {
        final int thing;
        final int ride;
        final int day;
        final String what;
        volatile byte[] photo;
        private Future<String> wish;

        Lying(int thing, int ride, int day, String what) {
            this.thing = thing;
            this.ride = ride;
            this.day = day;
            this.what = what;
        }
    }

    record Mine(List<Lying> things, String home) {}

    record Said(int status, String what, String home) {}

    private final Map<String, Account> accounts = new HashMap<>();
    private final Map<Integer, Integer> guests = new HashMap<>();
    private final Map<Integer, Lying> shelf = new TreeMap<>();
    private final ExecutorService hands = Executors.newVirtualThreadPerTaskExecutor();
    private final Object pen = new Object();
    private final Path folder;
    private final int today;
    private final Duration bank;

    Office(Path folder, int today, Duration bank) throws IOException {
        this.folder = folder;
        this.today = today;
        this.bank = bank;
        for (var line : Files.readAllLines(folder.resolve("accounts.txt"))) {
            var words = line.split(" ");
            var cents = 500 + 110 * Integer.parseInt(words[2]) / 1_000;
            accounts.put(words[0], new Account(Integer.parseInt(words[1]), cents));
        }
        for (var line : Files.readAllLines(folder.resolve("trips.txt"))) {
            var words = line.split(" ");
            guests.put(Integer.valueOf(words[0]), Integer.valueOf(words[1]));
        }
        for (var line : Files.readAllLines(folder.resolve("day.log"))) {
            var words = line.split(" ", 5);
            int thing = Integer.parseInt(words[1]);
            int second = Integer.parseInt(words[2]);
            int third = Integer.parseInt(words[3]);
            if (words[0].equals("found")) {
                shelf.put(thing, new Lying(thing, second, third, words[4]));
            } else {
                shelf.get(thing).wish = CompletableFuture.completedFuture(euros(third));
            }
        }
    }

    /** Everything of this guest that we have found, and what it costs to bring it home. */
    synchronized Mine mine(String badge) {
        var account = accounts.get(badge);
        if (account == null) {
            throw No.STRANGER.refused();
        }
        var things = shelf.values().stream()
                .filter(it -> guests.getOrDefault(it.ride, -1) == account.guest)
                .filter(it -> it.wish != null || today - it.day < KEEP)
                .toList();
        return new Mine(things, euros(account.cents));
    }

    /** One of her things. */
    Lying one(String badge, int thing) {
        return mine(badge).things.stream()
                .filter(it -> it.thing == thing)
                .findFirst()
                .orElseThrow(No.NOTHING::refused);
    }

    /** The first tap begins the work, and all others only wait for it. */
    Said bring(String badge, int thing) throws InterruptedException, ExecutionException {
        var lying = one(badge, thing);
        boolean first;
        Future<String> wish;
        synchronized (this) {
            first = lying.wish == null;
            if (first) {
                var account = accounts.get(badge);
                lying.wish = hands.submit(() -> work(account, lying));
            }
            wish = lying.wish;
        }
        try {
            var home = wish.get(BUDGET.toMillis(), TimeUnit.MILLISECONDS);
            return new Said(first ? 201 : 200, lying.what, home);
        } catch (TimeoutException late) {
            return new Said(202, lying.what, "");
        }
    }

    /** Asks the bank and a courier at the same time, and writes it down. Nobody can stop this. */
    private String work(Account account, Lying lying) throws Exception {
        var asked = List.of(bank, Duration.ofMillis(90)).stream()
                .map(time -> hands.submit(() -> {
                    Thread.sleep(time);
                    return time;
                }))
                .toList();
        for (var answer : asked) {
            answer.get();
        }
        var line = "bring %d %d %d %s%n".formatted(lying.thing, account.guest, account.cents, lying.what);
        synchronized (pen) {
            try (var day = FileChannel.open(folder.resolve("day.log"), StandardOpenOption.APPEND)) {
                day.write(ByteBuffer.wrap(line.getBytes(StandardCharsets.UTF_8)));
                day.force(true); // it has not happened before it is on the disk
            }
        }
        return euros(account.cents);
    }

    /** Waits until nobody works on a wish any more. Spring calls this when the door is closed. */
    @Override
    public void close() {
        hands.close();
    }

    private static String euros(int cents) {
        return "%d.%02d euros".formatted(cents / 100, cents % 100);
    }
}
