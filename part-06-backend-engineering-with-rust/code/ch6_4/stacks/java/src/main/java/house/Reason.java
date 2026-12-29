package house;

import house.Letters.FieldProblem;
import house.Letters.Problem;
import java.util.List;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;

/** Why something does not work: a number for the envelope, one word for programs, and a sentence. */
enum Reason {
    UNREADABLE(400, "We cannot read your JSON"),
    WHO_ARE_YOU(401, "Please show a badge that we know"),
    NOTHING_HERE(404, "There is nothing here, or it is not yours"),
    NOT_POSSIBLE(405, "This is not possible here"),
    NOT_JSON(415, "Please send JSON, and say so"),
    QUESTION_IS_WRONG(422, "Something in your question is wrong");

    final int status;
    final String title;

    Reason(int status, String title) {
        this.status = status;
        this.title = title;
    }

    /** Somebody inside of the house says no. */
    static final class Refused extends RuntimeException {
        final Reason reason;
        final transient List<FieldProblem> wrong;

        Refused(Reason reason, FieldProblem... wrong) {
            super(reason.title);
            this.reason = reason;
            this.wrong = List.of(wrong);
        }
    }

    Refused refused(FieldProblem... wrong) {
        return new Refused(this, wrong);
    }

    /** Every no has the same form (RFC 9457). */
    ResponseEntity<Problem> answer(List<FieldProblem> wrong) {
        var type = "https://rides.example/problems/" + name().toLowerCase().replace('_', '-');
        var answer = ResponseEntity.status(status).contentType(MediaType.APPLICATION_PROBLEM_JSON);
        if (this == WHO_ARE_YOU) {
            answer.header("WWW-Authenticate", "Bearer");
        }
        return answer.body(new Problem(type, title, status, wrong));
    }
}
