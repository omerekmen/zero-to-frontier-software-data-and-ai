package house;

import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.userdetails.User;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.provisioning.InMemoryUserDetailsManager;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;

/**
 * The small door with Spring Security. People, passwords, sessions, passkeys, and a lock against letters
 * from other pages are in the box. {@link Door} says who may do what.
 *
 * <p>{@code java -jar house.jar --server.port=PORT}. With {@code AS_IT_COMES=1}, we leave out what we have
 * added to its settings.
 */
@SpringBootApplication
@RestController
public class House {

    static final boolean OURS = System.getenv("AS_IT_COMES") == null;

    private final InMemoryUserDetailsManager people;
    private final PasswordEncoder stirrer;
    private final Map<String, String> kept = new TreeMap<>();

    House(InMemoryUserDetailsManager people, PasswordEncoder stirrer) {
        this.people = people;
        this.stirrer = stirrer;
    }

    record Shows(String name, String password) {}

    record Me(String name, String role) {}

    @PostMapping("/register")
    synchronized ResponseEntity<Void> register(@RequestBody Shows who) {
        var known = kept.containsKey(who.name());
        if (known || (OURS && who.password().length() < 15)) {
            return ResponseEntity.status(HttpStatus.UNPROCESSABLE_CONTENT).build();
        }
        String stirred;
        try {
            stirred = stirrer.encode(who.password());
        } catch (IllegalArgumentException tooLong) { // bcrypt would only look at the first 72 bytes
            return ResponseEntity.status(HttpStatus.UNPROCESSABLE_CONTENT).build();
        }
        var role = kept.isEmpty() ? "MANAGER" : "RECEPTION"; // the first one is the manager
        people.createUser(User.withUsername(who.name()).password(stirred).roles(role).build());
        kept.put(who.name(), stirred);
        return ResponseEntity.noContent().build();
    }

    @GetMapping("/me")
    Me me(Authentication me) {
        var role = me.getAuthorities().stream()
                .map(right -> right.getAuthority())
                .filter(right -> right.startsWith("ROLE_"))
                .findFirst();
        return new Me(me.getName(), role.orElse("").replace("ROLE_", "").toLowerCase());
    }

    @GetMapping("/colleagues")
    List<String> colleagues() {
        return List.copyOf(kept.keySet());
    }

    /** Only for our experiment: what does this house keep of a password? */
    @GetMapping("/kept")
    Map<String, String> kept() {
        return kept;
    }

    public static void main(String[] args) {
        var house = new SpringApplication(House.class);
        if (OURS) {
            var cookie = "server.servlet.session.cookie.";
            house.setDefaultProperties(Map.of(
                    cookie + "name", "__Host-badge",
                    cookie + "secure", "true",
                    cookie + "same-site", "lax",
                    "server.servlet.session.timeout", "1h"));
        }
        house.run(args);
    }
}
