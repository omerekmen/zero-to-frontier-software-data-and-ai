"""The onion of a web server: every layer sees the question first, and the answer last."""

from collections.abc import Callable

type Answer = tuple[int, str]
type App = Callable[[str, str], Answer]


def rides(who: str, path: str) -> Answer:
    if path == "/crash":
        raise ZeroDivisionError("a mistake in our program")
    return 200, f"the rides of {who}"


def only_friends(app: App) -> App:
    def layer(who: str, path: str) -> Answer:
        if who not in {"ana", "ben"}:
            return 401, "who are you?"
        return app(who, path)

    return layer


def no_crash(app: App) -> App:
    def layer(who: str, path: str) -> Answer:
        try:
            return app(who, path)
        except Exception:  # noqa: BLE001 - this is the last net
            return 500, "sorry, this was our mistake"

    return layer


def logged(app: App, log: list[str]) -> App:
    def layer(who: str, path: str) -> Answer:
        status, text = app(who, path)
        log.append(f"{who} {path} {status}")
        return status, text

    return layer


REQUESTS = [("ana", "/rides"), ("eve", "/rides"), ("ana", "/crash")]


if __name__ == "__main__":
    log: list[str] = []
    server = logged(no_crash(only_friends(rides)), log)
    for request in REQUESTS:
        print(*request, "->", *server(*request))
    print("logged(no_crash(only_friends(rides)))")
    print("  in the log:", "; ".join(log))

    log = []
    server = no_crash(logged(only_friends(rides), log))
    for request in REQUESTS:
        server(*request)
    print("no_crash(logged(only_friends(rides)))")
    print("  in the log:", "; ".join(log))
