package house;

/** Why somebody does not get what he wants: a number for the machine, and words for people. */
enum No {
    NO_JSON(400, "this is no JSON"),
    STRANGER(401, "who are you?"),
    NOTHING(404, "nothing here"),
    METHOD(405, "this is not possible here"),
    LATE(408, "this takes too long"),
    TOO_LONG(413, "this is too long"),
    KIND(415, "please send JSON"),
    WRONG(422, "where shall we ring?");

    final int status;
    final String words;

    No(int status, String words) {
        this.status = status;
        this.words = words;
    }

    /** The office, or the door, says no. */
    static final class Refused extends RuntimeException {
        final No no;

        Refused(No no) {
            super(no.words);
            this.no = no;
        }
    }

    Refused refused() {
        return new Refused(this);
    }
}
