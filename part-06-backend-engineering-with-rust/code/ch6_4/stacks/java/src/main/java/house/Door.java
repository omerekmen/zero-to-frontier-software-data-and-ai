package house;

import house.Letters.Delivery;
import house.Letters.FieldProblem;
import house.Letters.Order;
import house.Letters.Problem;
import house.Letters.Search;
import house.Letters.Thing;
import house.Letters.Things;
import house.Office.Caller;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.Parameter;
import io.swagger.v3.oas.annotations.media.Content;
import io.swagger.v3.oas.annotations.media.Schema;
import io.swagger.v3.oas.annotations.responses.ApiResponse;
import jakarta.validation.Valid;
import java.io.IOException;
import java.lang.annotation.ElementType;
import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.annotation.Target;
import org.springdoc.core.annotations.ParameterObject;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;

/** The first door, for programs that speak HTTP and JSON. */
@RestController
@RequestMapping("/v1")
class Door {
    private static final String NO = MediaType.APPLICATION_PROBLEM_JSON_VALUE;
    private final Office office;

    Door(Office office) {
        this.office = office;
    }

    // What can go wrong is not in the types here. So somebody has to write it next to every handler.

    @Target({ElementType.METHOD, ElementType.ANNOTATION_TYPE})
    @Retention(RetentionPolicy.RUNTIME)
    @ApiResponse(responseCode = "401", description = "Please show a badge that we know",
            content = @Content(mediaType = NO, schema = @Schema(implementation = Problem.class)))
    @interface ForGuests {}

    @Target(ElementType.METHOD)
    @Retention(RetentionPolicy.RUNTIME)
    @ApiResponse(responseCode = "404", description = "There is nothing here, or it is not yours",
            content = @Content(mediaType = NO, schema = @Schema(implementation = Problem.class)))
    @interface PerhapsNothing {}

    @Target(ElementType.METHOD)
    @Retention(RetentionPolicy.RUNTIME)
    @ApiResponse(responseCode = "422", description = "Something in your question is wrong",
            content = @Content(mediaType = NO, schema = @Schema(implementation = Problem.class)))
    @interface PerhapsWrong {}

    @GetMapping("/things")
    @Operation(operationId = "listThings", summary = "What you have left behind")
    @ApiResponse(responseCode = "200")
    @ForGuests
    @PerhapsWrong
    Things list(@Parameter(hidden = true) Caller caller, @ParameterObject @Valid Search search) {
        if (search.kind() != null && !Office.KINDS.contains(search.kind())) {
            throw Reason.QUESTION_IS_WRONG.refused(
                    new FieldProblem("kind", "not_one_of", "it has to be one of these: " + Office.KINDS));
        }
        var limit = search.limit() == null ? 20 : search.limit();
        var page = office.mine(caller, place(search.after()), limit, search.kind());
        var after = "after=" + Bookmark.at(page.seen());
        var kind = search.kind() == null ? "" : "&kind=" + search.kind();
        var next = page.more() ? "/v1/things?" + after + kind + "&limit=" + limit : null;
        return new Things(page.items().stream().map(Thing::of).toList(), next, "/v1/news?" + after);
    }

    @GetMapping("/things/{thing}")
    @Operation(operationId = "getThing", summary = "One thing")
    @ApiResponse(responseCode = "200")
    @ForGuests
    @PerhapsNothing
    Thing one(@Parameter(hidden = true) Caller caller, @PathVariable String thing) {
        return office.one(caller, number(thing)).map(Thing::of).orElseThrow(Reason.NOTHING_HERE::refused);
    }

    @PutMapping(path = "/things/{thing}/delivery", consumes = MediaType.APPLICATION_JSON_VALUE)
    @Operation(operationId = "bringThing", summary = "Please bring it home. Twice is the same as once")
    @ApiResponse(responseCode = "200", description = "You have asked before")
    @ApiResponse(responseCode = "201", description = "You are the first one who asks")
    @ApiResponse(responseCode = "202", description = "We are still working on it")
    @ApiResponse(responseCode = "400", description = "We cannot read your JSON",
            content = @Content(mediaType = NO, schema = @Schema(implementation = Problem.class)))
    @ApiResponse(responseCode = "415", description = "Please send JSON, and say so",
            content = @Content(mediaType = NO, schema = @Schema(implementation = Problem.class)))
    @ForGuests
    @PerhapsNothing
    @PerhapsWrong
    ResponseEntity<Delivery> bring(
            @Parameter(hidden = true) Caller caller, @PathVariable String thing, @RequestBody @Valid Order order) {
        var wish = new Office.Order(order.ring(), order.floor());
        var brought = office.bring(caller, number(thing), wish).orElseThrow(Reason.NOTHING_HERE::refused);
        var status = brought.going().done() ? brought.first() ? 201 : 200 : 202;
        return ResponseEntity.status(status).body(Delivery.of(brought.going()));
    }

    @GetMapping("/things/{thing}/delivery")
    @Operation(operationId = "getDelivery", summary = "What has become of it?")
    @ApiResponse(responseCode = "200")
    @ForGuests
    @PerhapsNothing
    Delivery delivery(@Parameter(hidden = true) Caller caller, @PathVariable String thing) {
        return office.delivery(caller, number(thing)).map(Delivery::of).orElseThrow(Reason.NOTHING_HERE::refused);
    }

    @GetMapping(path = "/news", produces = MediaType.TEXT_EVENT_STREAM_VALUE)
    @Operation(operationId = "watchThings", summary = "Everything new, as soon as it is there")
    @ApiResponse(responseCode = "200", description = "Events: id, event, data",
            content = @Content(mediaType = MediaType.TEXT_EVENT_STREAM_VALUE, schema = @Schema(type = "string")))
    @ForGuests
    @PerhapsWrong
    SseEmitter news(
            @Parameter(hidden = true) Caller caller,
            @Parameter(schema = @Schema(type = "string", format = "ours")) @RequestParam(required = false) String after,
            @Parameter(schema = @Schema(type = "string", format = "ours"))
                    @RequestHeader(name = "Last-Event-ID", required = false) String last) {
        var since = place(last == null ? after : last);
        var line = new SseEmitter(0L); // it never ends by itself
        var listener = Thread.ofVirtual().unstarted(() -> {
            try {
                office.watch(caller, since, item -> send(line, item));
                line.complete();
            } catch (InterruptedException | RuntimeException gone) {
                line.completeWithError(gone);
            }
        });
        line.onError(_ -> listener.interrupt());
        line.onCompletion(listener::interrupt);
        listener.start();
        return line;
    }

    private static void send(SseEmitter line, Office.Item item) {
        try {
            line.send(SseEmitter.event().id(Bookmark.at(item.number())).name("thing").data(Thing.of(item)));
        } catch (IOException gone) {
            throw new IllegalStateException("nobody listens any more", gone);
        }
    }

    private static int place(String mark) {
        return mark == null
                ? 0
                : Bookmark.read(mark).orElseThrow(() -> Reason.QUESTION_IS_WRONG.refused(
                        new FieldProblem("after", "not_ours", "this bookmark is not one of ours")));
    }

    /** {@code 3}, {@code 03} and {@code +3} are the same number, but one thing has only one address. */
    static int number(String text) {
        try {
            var number = Integer.parseInt(text);
            if (("" + number).equals(text)) {
                return number;
            }
        } catch (NumberFormatException why) {
            // then there is nothing here
        }
        throw Reason.NOTHING_HERE.refused();
    }
}
