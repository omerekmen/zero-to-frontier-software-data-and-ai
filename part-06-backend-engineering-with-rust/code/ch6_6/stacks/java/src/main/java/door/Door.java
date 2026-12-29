package door;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.util.List;
import java.util.Optional;
import java.util.function.Supplier;
import org.springframework.boot.CommandLineRunner;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.jdbc.core.simple.JdbcClient;

interface Guests extends JpaRepository<Guest, Integer> {
    Optional<Guest> findByBadge(String badge);
}

interface Things extends JpaRepository<Thing, Integer> {
    @Query("select t from Thing t where t.ride.guest = :guest order by t.number")
    List<Thing> of(int guest);

    @Query("select t from Thing t left join fetch t.delivery where t.ride.guest = :guest order by t.number")
    List<Thing> withDeliveriesOf(int guest);
}

/**
 * The same questions with JdbcClient, and with Spring Data JPA and Hibernate.
 *
 * <p>{@code java -jar door.jar --spring.datasource.url=ADDRESS}. Before every question the program says {@code ready},
 * and waits for a key. So somebody else can count.
 */
@SpringBootApplication
class Door implements CommandLineRunner {
    private static final int HOTEL = 9;
    private final BufferedReader keys = new BufferedReader(new InputStreamReader(System.in));
    private final JdbcClient jdbc;
    private final Guests guests;
    private final Things things;

    Door(JdbcClient jdbc, Guests guests, Things things) {
        this.jdbc = jdbc;
        this.guests = guests;
        this.things = things;
    }

    public static void main(String[] words) {
        SpringApplication.run(Door.class, words);
    }

    @Override
    public void run(String... words) throws IOException {
        count("one: JdbcClient", () -> jdbc.sql("SELECT metres FROM guests WHERE badge = :badge")
                .param("badge", "ana-17").query(Integer.class).single());
        count("year: JdbcClient, one question", () -> jdbc.sql("""
                SELECT ring FROM rides
                JOIN things USING (ride) LEFT JOIN deliveries USING (thing)
                WHERE guest = :guest ORDER BY thing""")
                .param("guest", HOTEL).query(String.class).list().stream().filter(ring -> ring != null).count());
        count("one: JPA", () -> guests.findByBadge("ana-17").orElseThrow().metres);
        count("year: JPA, and nobody looks at a delivery", () -> things.of(HOTEL).size());
        count("year: JPA, join fetch", () -> things.withDeliveriesOf(HOTEL).stream()
                .filter(thing -> thing.delivery != null).count());
    }

    /** Once to learn it, and then ten times for whoever counts. */
    private void count(String name, Supplier<Object> ask) throws IOException {
        for (var n = 0; n < 10; n++) ask.get();
        System.out.println("ready " + name);
        keys.readLine();
        Object found = null;
        for (var n = 0; n < 10; n++) found = ask.get();
        System.out.println("done " + found);
    }
}
