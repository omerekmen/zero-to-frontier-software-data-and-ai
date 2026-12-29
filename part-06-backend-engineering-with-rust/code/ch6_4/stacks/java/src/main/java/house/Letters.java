package house;

import com.fasterxml.jackson.annotation.JsonProperty;
import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.time.LocalDate;
import java.util.List;

/** What comes in, and what goes out. The annotations are the rules, and they also go to the paper. */
final class Letters {
    private Letters() {}

    @Schema(description = "Where shall the courier ring?", additionalProperties = Schema.AdditionalPropertiesValue.FALSE)
    record Order(
            @Schema(description = "The name at the bell") @NotNull @Size(min = 1, max = 40) String ring,
            @Schema(description = "The floor. 0 is the ground floor", nullable = true) @Min(-3) @Max(40)
                    Integer floor) {}

    record Search(
            @Schema(description = "Only this kind",
                    allowableValues = {"umbrella", "wallet", "phone", "keys", "clothes", "other"}) String kind,
            @Schema(description = "Do not build this yourself. It is a part of `next`", format = "ours") String after,
            @Schema(description = "How many on one page? Without it, 20") @Min(1) @Max(100) Integer limit) {}

    @Schema(description = "In the smallest unit, so 720 are 7.20 euros")
    record Price(@NotNull Integer amount, @NotNull String currency) {
        static Price of(int cents) {
            return new Price(cents, "EUR");
        }
    }

    @Schema(description = "Something that was left in a car")
    record Thing(
            @NotNull String number,
            @Schema(description = "One day, there will be more kinds than today") @NotNull String kind,
            @NotNull String what,
            @JsonProperty("found_on") @NotNull LocalDate foundOn,
            @NotNull Price price) {
        static Thing of(Office.Item it) {
            return new Thing("" + it.number(), it.kind(), it.what(), it.foundOn(), Price.of(it.cents()));
        }
    }

    @Schema(description = "One page of things")
    record Things(
            @NotNull List<Thing> things,
            @Schema(description = "On the last page, it is `null`", nullable = true) String next,
            @NotNull String news) {}

    @Schema(description = "Something that is going home")
    record Delivery(
            @NotNull String thing,
            @Schema(description = "First `asked`, and then `on_its_way`") @NotNull String state,
            @NotNull Price price,
            @Schema(nullable = true) String ring,
            @Schema(nullable = true) Integer floor) {
        static Delivery of(Office.Going it) {
            var order = it.order() == null ? new Office.Order(null, null) : it.order();
            var state = it.done() ? "on_its_way" : "asked";
            return new Delivery("" + it.number(), state, Price.of(it.cents()), order.ring(), order.floor());
        }
    }

    @Schema(description = "Something is wrong with one field")
    record FieldProblem(@NotNull String field, @NotNull String code, @NotNull String problem) {}

    @Schema(description = "It did not work")
    record Problem(
            @NotNull String type,
            @NotNull String title,
            @NotNull Integer status,
            @NotNull List<FieldProblem> errors) {}
}
