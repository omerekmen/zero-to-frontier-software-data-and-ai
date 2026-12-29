package house;

import house.Letters.FieldProblem;
import house.Letters.Problem;
import java.beans.PropertyEditorSupport;
import java.util.List;
import java.util.Map;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.validation.BindException;
import org.springframework.validation.FieldError;
import org.springframework.web.HttpMediaTypeNotSupportedException;
import org.springframework.web.HttpRequestMethodNotSupportedException;
import org.springframework.web.bind.WebDataBinder;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.InitBinder;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.servlet.resource.NoResourceFoundException;
import tools.jackson.core.exc.StreamReadException;
import tools.jackson.databind.DatabindException;
import tools.jackson.databind.exc.UnrecognizedPropertyException;

/** The framework finds the mistakes. We only say them in our own words. */
@RestControllerAdvice
class Refusals {
    private static final Map<String, String> CODES = Map.of(
            "Min", "too_low", "Max", "too_high", "NotNull", "missing", "typeMismatch", "not_whole");

    /** For Spring, a number that consists of one space is no number at all, and it says nothing. */
    @InitBinder
    void exact(WebDataBinder reader) {
        reader.registerCustomEditor(Integer.class, new PropertyEditorSupport() {
            @Override
            public void setAsText(String text) {
                setValue(Integer.valueOf(text));
            }
        });
    }

    @ExceptionHandler
    ResponseEntity<Problem> refused(Reason.Refused no) {
        return no.reason.answer(no.wrong);
    }

    @ExceptionHandler(NoResourceFoundException.class)
    ResponseEntity<Problem> nothing() {
        return Reason.NOTHING_HERE.answer(List.of());
    }

    @ExceptionHandler
    ResponseEntity<Problem> notPossible(HttpRequestMethodNotSupportedException why) {
        return Reason.NOT_POSSIBLE.answer(List.of());
    }

    @ExceptionHandler(HttpMediaTypeNotSupportedException.class)
    ResponseEntity<Problem> notJson() {
        return Reason.NOT_JSON.answer(List.of());
    }

    /** The rules on our records have found something. */
    @ExceptionHandler
    ResponseEntity<Problem> wrong(BindException why) {
        return Reason.QUESTION_IS_WRONG.answer(why.getFieldErrors().stream().map(Refusals::problem).toList());
    }

    static FieldProblem problem(FieldError error) {
        var code = "Size".equals(error.getCode())
                ? "".equals(error.getRejectedValue()) ? "too_short" : "too_long"
                : CODES.getOrDefault(error.getCode(), "wrong");
        return new FieldProblem(error.getField(), code, String.valueOf(error.getDefaultMessage()));
    }

    /** It could not even put the letter into our records. */
    @ExceptionHandler
    ResponseEntity<Problem> unreadable(HttpMessageNotReadableException why) {
        return switch (why.getCause()) {
            case UnrecognizedPropertyException unknown -> wrong(unknown.getPropertyName(), "unknown", unknown);
            case StreamReadException twice when twice.getOriginalMessage().startsWith("Duplicate") ->
                wrong(twice.getOriginalMessage().split("\"")[1], "twice", twice);
            case DatabindException kind when !kind.getPath().isEmpty() -> {
                var field = kind.getPath().getLast().getPropertyName();
                yield wrong(field, "floor".equals(field) ? "not_whole" : "not_text", kind);
            }
            case DatabindException _ -> Reason.QUESTION_IS_WRONG.answer(List.of()); // it is no object at all
            case null, default -> Reason.UNREADABLE.answer(List.of());
        };
    }

    private static ResponseEntity<Problem> wrong(String field, String code, DatabindException why) {
        return wrong(field, code, why.getOriginalMessage());
    }

    private static ResponseEntity<Problem> wrong(String field, String code, StreamReadException why) {
        return wrong(field, code, why.getOriginalMessage());
    }

    private static ResponseEntity<Problem> wrong(String field, String code, String sentence) {
        return Reason.QUESTION_IS_WRONG.answer(List.of(new FieldProblem(field, code, sentence)));
    }
}
