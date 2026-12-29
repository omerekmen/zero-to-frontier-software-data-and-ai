package house;

import com.fasterxml.jackson.annotation.JsonProperty;
import jakarta.servlet.http.HttpServletRequest;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.net.SocketTimeoutException;
import java.time.Duration;
import java.util.List;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RestController;
import tools.jackson.core.JacksonException;
import tools.jackson.databind.DeserializationFeature;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.cfg.CoercionAction;
import tools.jackson.databind.cfg.CoercionInputShape;
import tools.jackson.databind.json.JsonMapper;
import tools.jackson.databind.type.LogicalType;

/** Which desk is for which wish? */
@RestController
class Door {
    private static final int LONGEST_PHOTO = 2 * 1024 * 1024;
    private static final int LONGEST_NOTE = 4 * 1024;
    private static final Duration LETTER = Duration.ofSeconds(10);
    private static final JsonMapper STRICT = JsonMapper.builder()
            .enable(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES)
            .withCoercionConfig(LogicalType.Textual, numbers ->
                    numbers.setCoercion(CoercionInputShape.Integer, CoercionAction.Fail))
            .build();

    record Health(boolean ok) {}

    record Lost(int thing, String what, String home) {}

    record Note(String ring, Byte floor) {}

    record Coming(@JsonProperty("on its way") String what, String home) {}

    record Working(@JsonProperty("we are") String weAre) {}

    record Sorry(String error) {}

    private final Office office;

    Door(Office office) {
        this.office = office;
    }

    @GetMapping("/health")
    Health health() {
        return new Health(true);
    }

    @GetMapping("/things")
    List<Lost> things(@RequestHeader(defaultValue = "") String authorization) {
        var mine = office.mine(badge(authorization));
        return mine.things().stream().map(it -> new Lost(it.thing, it.what, mine.home())).toList();
    }

    @PostMapping("/things/{thing}/bring")
    ResponseEntity<Record> bring(
            @RequestHeader(defaultValue = "") String authorization,
            @PathVariable String thing,
            HttpServletRequest letter)
            throws Exception {
        readNote(letter);
        var said = office.bring(badge(authorization), number(thing));
        return ResponseEntity.status(said.status()).body(said.status() == 202
                ? new Working("still working on it")
                : new Coming(said.what(), said.home()));
    }

    @GetMapping("/things/{thing}/photo")
    ResponseEntity<byte[]> photo(
            @RequestHeader(defaultValue = "") String authorization, @PathVariable String thing) {
        var photo = office.one(badge(authorization), number(thing)).photo;
        if (photo == null) {
            throw No.NOTHING.refused();
        }
        return ResponseEntity.ok().contentType(MediaType.IMAGE_JPEG).body(photo);
    }

    @PutMapping("/things/{thing}/photo")
    ResponseEntity<Void> keepPhoto(
            @RequestHeader(defaultValue = "") String authorization,
            @PathVariable String thing,
            HttpServletRequest letter)
            throws IOException {
        var lying = office.one(badge(authorization), number(thing)); // before we read two million signs
        lying.photo = rest(letter, LONGEST_PHOTO);
        return ResponseEntity.noContent().build();
    }

    @ExceptionHandler
    ResponseEntity<Sorry> refused(No.Refused why) {
        return sorry(why.no, new HttpHeaders());
    }

    static ResponseEntity<Sorry> sorry(No no, HttpHeaders headers) {
        return ResponseEntity.status(no.status).headers(headers).body(new Sorry(no.words));
    }

    private static String badge(String field) {
        return field.startsWith("Bearer ") ? field.substring("Bearer ".length()).strip() : "";
    }

    private static int number(String thing) {
        if (!thing.matches("[0-9]{1,9}")) {
            throw No.NOTHING.refused();
        }
        return Integer.parseInt(thing);
    }

    /** Spring can do this by itself, but for a wrong field and for no JSON it says the same. */
    private static void readNote(HttpServletRequest letter) throws IOException {
        var body = rest(letter, LONGEST_NOTE);
        var kind = letter.getContentType();
        if (kind == null || !kind.split(";")[0].strip().equalsIgnoreCase("application/json")) {
            throw No.KIND.refused();
        }
        JsonNode json;
        try {
            json = STRICT.readTree(body);
        } catch (JacksonException why) {
            throw No.NO_JSON.refused();
        }
        if (json.isMissingNode()) {
            throw No.NO_JSON.refused();
        }
        try {
            var note = STRICT.treeToValue(json, Note.class);
            if (note != null && note.ring() != null && !note.ring().isBlank() && note.ring().length() <= 40) {
                return;
            }
        } catch (JacksonException why) {
            // it is JSON, but no note
        }
        throw No.WRONG.refused();
    }

    private static byte[] rest(HttpServletRequest letter, int longest) throws IOException {
        if (letter.getContentLengthLong() > longest) {
            throw No.TOO_LONG.refused();
        }
        var until = System.nanoTime() + LETTER.toNanos();
        var body = new ByteArrayOutputStream();
        var piece = new byte[8_192];
        try {
            var signs = letter.getInputStream();
            for (int count; (count = signs.read(piece)) >= 0; ) {
                body.write(piece, 0, count);
                if (body.size() > longest) {
                    throw No.TOO_LONG.refused();
                }
                if (System.nanoTime() > until) {
                    throw No.LATE.refused();
                }
            }
        } catch (SocketTimeoutException silent) {
            throw No.LATE.refused();
        }
        return body.toByteArray();
    }
}
