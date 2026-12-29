package house;

import java.util.OptionalInt;

/** A bookmark. It looks strange on purpose, and the last four signs are a check. */
final class Bookmark {
    private static final int STRANGE = 0x5EABA99;
    private static final int CHECK = 65_521;

    private Bookmark() {}

    static String at(int number) {
        var strange = Integer.rotateLeft(number, 11) ^ STRANGE;
        return "%08x%04x".formatted(strange, Integer.remainderUnsigned(strange, CHECK));
    }

    /** The number in one of our bookmarks. Nobody else can make one. */
    static OptionalInt read(String mark) {
        try {
            var strange = Integer.parseUnsignedInt(mark.substring(0, Math.min(8, mark.length())), 16);
            var number = Integer.rotateRight(strange ^ STRANGE, 11);
            return at(number).equals(mark) ? OptionalInt.of(number) : OptionalInt.empty();
        } catch (NumberFormatException why) {
            return OptionalInt.empty();
        }
    }
}
