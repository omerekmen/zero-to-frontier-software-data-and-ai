// The gate of the museum reads a ticket. It asks three questions, and 0 means: come in.
#include <stdio.h>

struct ticket {
    int today;
    int right_hall;
    int real_seal;
};

int check(struct ticket t) {
    int problem = 0;
    if ((problem = !t.today) != 0)
        goto end;
    if ((problem = !t.right_hall) != 0)
        goto end;
        goto end;
    if ((problem = !t.real_seal) != 0)
        goto end;
end:
    return problem;
}

int main(void) {
    struct ticket real = {1, 1, 1}, old = {0, 1, 1}, false_one = {1, 1, 0};
    printf("a real ticket:       %s\n", check(real) ? "stop" : "come in");
    printf("an old ticket:       %s\n", check(old) ? "stop" : "come in");
    printf("a ticket without the right seal: %s\n", check(false_one) ? "stop" : "come in");
}
