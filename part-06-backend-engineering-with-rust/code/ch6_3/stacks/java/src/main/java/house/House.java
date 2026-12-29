package house;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.ServletOutputStream;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpServletResponseWrapper;
import java.io.IOException;
import java.nio.file.Path;
import java.time.Duration;
import java.util.HashSet;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.tomcat.servlet.TomcatServletWebServerFactory;
import org.springframework.boot.web.server.WebServerFactoryCustomizer;
import org.springframework.boot.web.server.context.WebServerInitializedEvent;
import org.springframework.context.annotation.Bean;
import org.springframework.context.event.EventListener;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpMethod;
import org.springframework.http.ResponseEntity;
import org.springframework.web.HttpRequestMethodNotSupportedException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.filter.OncePerRequestFilter;
import org.springframework.web.servlet.resource.NoResourceFoundException;

/**
 * The house with Spring Boot. Tomcat reads the letters, Spring MVC finds the desk.
 *
 * <pre>java -jar house.jar server FOLDER PORT DAY [BANK]</pre>
 */
@SpringBootApplication
public class House {
    public static void main(String... args) {
        if (args.length < 4 || !args[0].equals("server")) {
            throw new IllegalArgumentException("server FOLDER PORT DAY [BANK]");
        }
        var house = new SpringApplication(House.class);
        house.setDefaultProperties(Map.of(
                "house.folder", args[1],
                "server.port", args[2],
                "house.day", args[3],
                "house.bank", (args.length > 4 ? args[4] : "250") + "ms"));
        house.run();
    }

    @Bean
    Office office(
            @Value("${house.folder}") Path folder,
            @Value("${house.day}") int today,
            @Value("${house.bank}") Duration bank)
            throws IOException {
        return new Office(folder, today, bank);
    }

    @EventListener
    void open(WebServerInitializedEvent event) {
        System.out.println("open at 127.0.0.1:" + event.getWebServer().getPort());
    }

    /** Tomcat says "go on" to everybody at once, unless somebody tells it to wait for us. */
    @Bean
    WebServerFactoryCustomizer<TomcatServletWebServerFactory> goOnOnlyIfWeRead() {
        return tomcat -> tomcat.addConnectorCustomizers(
                door -> door.setProperty("continueResponseTiming", "onRead"));
    }

    /** It lies around everything else, and writes on the envelope how long we have needed. */
    @Bean
    OncePerRequestFilter envelope() {
        return new OncePerRequestFilter() {
            @Override
            protected void doFilterInternal(
                    HttpServletRequest letter, HttpServletResponse answer, FilterChain next)
                    throws ServletException, IOException {
                var begin = System.nanoTime();
                Runnable stamp = () -> answer.setHeader(
                        "server-timing", "desk;dur=%.2f".formatted((System.nanoTime() - begin) / 1e6));
                next.doFilter(letter, new HttpServletResponseWrapper(answer) {
                    @Override
                    public ServletOutputStream getOutputStream() throws IOException {
                        stamp.run(); // after the first sign of the body it would be too late
                        return super.getOutputStream();
                    }
                });
                if (!answer.isCommitted()) {
                    stamp.run();
                }
            }
        };
    }

    /** The router has found no desk, so none of them can say no in our words. */
    @RestControllerAdvice
    static class Nowhere {
        @ExceptionHandler
        ResponseEntity<Door.Sorry> nothing(NoResourceFoundException why) {
            return Door.sorry(No.NOTHING, new HttpHeaders());
        }

        @ExceptionHandler
        ResponseEntity<Door.Sorry> notHere(HttpRequestMethodNotSupportedException why) {
            var possible = new HashSet<>(Objects.requireNonNullElse(why.getSupportedHttpMethods(), Set.of()));
            if (possible.contains(HttpMethod.GET)) {
                possible.add(HttpMethod.HEAD); // Spring answers it, but does not say so
            }
            var headers = new HttpHeaders();
            headers.setAllow(possible);
            return Door.sorry(No.METHOD, headers);
        }
    }
}
