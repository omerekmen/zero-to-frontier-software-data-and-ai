package house;

import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.time.Duration;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.TreeMap;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionException;
import java.util.concurrent.TimeUnit;

/**
 * The office and the counter of this chapter, in Java. Nothing here knows JSON or gRPC.
 *
 * <p>Every letter has a virtual thread of its own. So whoever has to wait simply waits.
 */
final class Office {
    static final List<String> KINDS = List.of("umbrella", "wallet", "phone", "keys", "clothes", "other");

    private static final int KEEP = 90;
    private static final long BUDGET = 500;
    private static final Set<String> CLOTHES = Set.of("coat", "glove", "gloves", "hat", "jacket", "scarf");

    /** Somebody whose badge we know. */
    record Caller(int guest, int cents) {}

    /** Something that was left in a car. */
    record Item(int number, String kind, String what, LocalDate foundOn, int cents) {}

    /** One page of things. Whoever goes on from {@code seen} misses nothing. */
    record Page(List<Item> items, int seen, boolean more) {}

    /** Where shall we ring? If nobody has said a floor, it is {@code null}. */
    record Order(String ring, Integer floor) {}

    /** Something that is going home. */
    record Going(int number, boolean done, int cents, Order order) {}

    /** The answer to a wish: was it the first one, and what has become of it? */
    record Brought(boolean first, Going going) {}

    /** Whoever listens to our news. */
    interface Listener {
        void hear(Item item) throws InterruptedException;
    }

    /** Something on the shelf. */
    private static final class Lying {
        final int ride;
        final int day;
        final String what;
        CompletableFuture<Void> wish;
        Order order;

        Lying(int ride, int day, String what) {
            this.ride = ride;
            this.day = day;
            this.what = what;
        }
    }

    private final Map<String, Caller> accounts = new HashMap<>();
    private final Map<Integer, Integer> guests = new HashMap<>();
    private final TreeMap<Integer, Lying> shelf = new TreeMap<>();
    private final Object pen = new Object();
    private final Path folder;
    private final int today;
    private final Duration bank;
    private int whole;
    private int last;
    private boolean closing;

    Office(Path folder, int today, Duration bank) throws IOException {
        this.folder = folder;
        this.today = today;
        this.bank = bank;
        for (var line : Files.readAllLines(folder.resolve("accounts.txt"))) {
            var words = line.split(" ");
            var cents = 500 + 110 * Integer.parseInt(words[2]) / 1_000;
            accounts.put(words[0], new Caller(Integer.parseInt(words[1]), cents));
        }
        for (var line : Files.readAllLines(folder.resolve("trips.txt"))) {
            var words = line.split(" ");
            guests.put(Integer.valueOf(words[0]), Integer.valueOf(words[1]));
        }
        for (var line : Files.readAllLines(folder.resolve("day.log"))) {
            var words = line.split(" ", 5);
            var number = Integer.parseInt(words[1]);
            if (words[0].equals("found")) {
                shelf.put(number, new Lying(Integer.parseInt(words[2]), Integer.parseInt(words[3]), words[4]));
            } else {
                shelf.get(number).wish = CompletableFuture.completedFuture(null);
            }
        }
        whole = last = shelf.isEmpty() ? 0 : shelf.lastKey();
    }

    /** Whose badge is this? */
    Optional<Caller> who(String badge) {
        return Optional.ofNullable(accounts.get(badge));
    }

    private Optional<Lying> hers(Caller caller, int number) {
        return Optional.ofNullable(shelf.get(number))
                .filter(it -> guests.getOrDefault(it.ride, -1) == caller.guest)
                .filter(it -> it.wish != null || today - it.day < KEEP);
    }

    /** One thing, or nothing. */
    synchronized Optional<Item> one(Caller caller, int number) {
        return hers(caller, number).map(it -> {
            var word = it.what.substring(it.what.lastIndexOf(' ') + 1);
            var kind = CLOTHES.contains(word) ? "clothes" : KINDS.contains(word) ? word : "other";
            return new Item(number, kind, it.what, LocalDate.of(2026, 11, 30).plusDays(it.day), caller.cents);
        });
    }

    /** What she has left behind, one after the other, and no more than {@code most}. */
    synchronized Page mine(Caller caller, int after, int most, String kind) {
        var items = new ArrayList<Item>();
        for (var number = after + 1; number <= whole; number++) {
            var item = one(caller, number);
            if (item.isEmpty() || (kind != null && !kind.equals(item.get().kind))) {
                continue;
            }
            if (items.size() == most) {
                return new Page(items, items.getLast().number, true);
            }
            items.add(item.get());
        }
        return new Page(items, Math.max(after, whole), false);
    }

    /** The first wish begins the work, and all others only wait for it. */
    Optional<Brought> bring(Caller caller, int number, Order order) {
        boolean first;
        CompletableFuture<Void> wish;
        synchronized (this) {
            var it = hers(caller, number).orElse(null);
            if (it == null) {
                return Optional.empty();
            }
            first = it.wish == null;
            if (first) {
                it.wish = CompletableFuture.runAsync(() -> work(caller, number, it.what), Thread::startVirtualThread);
            }
            it.order = order;
            wish = it.wish;
        }
        try { // the copy may run out of time, and the wish itself goes on
            wish.copy().completeOnTimeout(null, BUDGET, TimeUnit.MILLISECONDS).join();
        } catch (CompletionException broken) {
            throw new IllegalStateException("not stored", broken);
        }
        return delivery(caller, number).map(going -> new Brought(first, going));
    }

    /** What has become of it? */
    synchronized Optional<Going> delivery(Caller caller, int number) {
        return hers(caller, number)
                .filter(it -> it.wish != null)
                .map(it -> new Going(number, it.wish.isDone(), caller.cents, it.order));
    }

    /** Asks the bank and a courier at the same time, and writes it down. Nobody can stop this. */
    private void work(Caller caller, int number, String what) {
        try {
            Thread.sleep(Math.max(bank.toMillis(), 90));
            write("bring %d %d %d %s".formatted(number, caller.guest, caller.cents, what));
        } catch (InterruptedException | IOException why) {
            throw new CompletionException(why);
        }
    }

    /** Ben has found something. First it is stored, and then everybody hears of it. */
    void find(int ride, String what) throws IOException {
        int number;
        synchronized (this) {
            number = ++last;
        }
        write("found %d %d %d %s".formatted(number, ride, today, what));
        synchronized (this) {
            shelf.put(number, new Lying(ride, today, what));
            while (shelf.containsKey(whole + 1)) {
                whole++;
            }
            notifyAll();
        }
    }

    /** First what she has missed, and then everything new, until we close. */
    void watch(Caller caller, int after, Listener listener) throws InterruptedException {
        while (true) {
            Page page;
            synchronized (this) {
                while ((page = mine(caller, after, 20, null)).items.isEmpty() && !closing) {
                    after = page.seen;
                    wait();
                }
                if (closing) {
                    return;
                }
            }
            for (var item : page.items) {
                listener.hear(item); // it may take a while, and here, nobody holds the shelf
            }
            after = page.seen;
        }
    }

    /** Whoever listens goes home. */
    synchronized void close() {
        closing = true;
        notifyAll();
    }

    private void write(String line) throws IOException {
        synchronized (pen) {
            try (var day = FileChannel.open(folder.resolve("day.log"), StandardOpenOption.APPEND)) {
                day.write(ByteBuffer.wrap((line + "\n").getBytes(StandardCharsets.UTF_8)));
                day.force(true); // it has not happened before it is on the disk
            }
        }
    }
}
