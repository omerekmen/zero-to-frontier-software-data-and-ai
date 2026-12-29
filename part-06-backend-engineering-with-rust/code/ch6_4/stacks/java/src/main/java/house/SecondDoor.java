package house;

import com.google.protobuf.Any;
import com.google.rpc.BadRequest;
import com.google.rpc.Code;
import com.google.rpc.ErrorInfo;
import com.google.rpc.Status;
import house.Letters.FieldProblem;
import house.Office.Caller;
import io.grpc.Context;
import io.grpc.Contexts;
import io.grpc.Metadata;
import io.grpc.ServerCall;
import io.grpc.ServerCallHandler;
import io.grpc.ServerInterceptor;
import io.grpc.StatusRuntimeException;
import io.grpc.protobuf.StatusProto;
import io.grpc.stub.ServerCallStreamObserver;
import io.grpc.stub.StreamObserver;
import jakarta.validation.Validator;
import java.util.List;
import java.util.function.Supplier;
import org.springframework.grpc.server.GlobalServerInterceptor;
import org.springframework.stereotype.Component;
import org.springframework.stereotype.Service;
import rides.lost.v1.Lost;
import rides.lost.v1.Lost.Kind;
import rides.lost.v1.Lost.State;
import rides.lost.v1.LostThingsGrpc;

/** The second door, for programs that speak gRPC. The class above comes from the promise. */
@Service
class SecondDoor extends LostThingsGrpc.LostThingsImplBase {
    private static final Context.Key<String> BADGE = Context.key("badge");
    private final Office office;
    private final Validator rules;

    SecondDoor(Office office, Validator rules) {
        this.office = office;
        this.rules = rules;
    }

    /** A handler does not see the head of a letter. So somebody has to carry the badge to it. */
    @Component
    @GlobalServerInterceptor
    static class Porter implements ServerInterceptor {
        private static final Metadata.Key<String> FIELD =
                Metadata.Key.of("authorization", Metadata.ASCII_STRING_MARSHALLER);

        @Override
        public <Q, A> ServerCall.Listener<Q> interceptCall(
                ServerCall<Q, A> call, Metadata head, ServerCallHandler<Q, A> next) {
            var field = head.get(FIELD);
            var badge = field == null ? "" : field.replaceFirst("^Bearer ", "");
            return Contexts.interceptCall(Context.current().withValue(BADGE, badge), call, head, next);
        }
    }

    private Caller who() {
        return office.who(BADGE.get()).orElseThrow(Reason.WHO_ARE_YOU::refused);
    }

    /** Whatever happens in a handler becomes an answer. */
    private static <A> void answer(StreamObserver<A> line, Supplier<A> work) {
        try {
            line.onNext(work.get());
            line.onCompleted();
        } catch (Reason.Refused no) {
            line.onError(refused(no));
        }
    }

    @Override
    public void listThings(Lost.ListThingsRequest question, StreamObserver<Lost.ListThingsResponse> line) {
        answer(line, () -> {
            var caller = who();
            var kind = question.hasKind() && question.getKindValue() != 0 ? word(question.getKind()) : null;
            var limit = question.hasLimit() ? question.getLimit() : 20;
            check(new Letters.Search(kind, null, limit));
            var page = office.mine(caller, place(question.hasAfter(), question.getAfter()), limit, kind);
            return Lost.ListThingsResponse.newBuilder()
                    .addAllThings(page.items().stream().map(SecondDoor::thing).toList())
                    .setBookmark(Bookmark.at(page.seen()))
                    .setMore(page.more())
                    .build();
        });
    }

    @Override
    public void getThing(Lost.GetThingRequest question, StreamObserver<Lost.GetThingResponse> line) {
        answer(line, () -> {
            var item = office.one(who(), Door.number(question.getThing()));
            var thing = thing(item.orElseThrow(Reason.NOTHING_HERE::refused));
            return Lost.GetThingResponse.newBuilder().setThing(thing).build();
        });
    }

    @Override
    public void bringThing(Lost.BringThingRequest question, StreamObserver<Lost.BringThingResponse> line) {
        answer(line, () -> {
            var caller = who();
            var number = Door.number(question.getThing());
            var order = new Letters.Order(question.getRing(), question.hasFloor() ? question.getFloor() : null);
            check(order);
            var brought = office.bring(caller, number, new Office.Order(order.ring(), order.floor()))
                    .orElseThrow(Reason.NOTHING_HERE::refused);
            return Lost.BringThingResponse.newBuilder()
                    .setDelivery(delivery(brought.going()))
                    .setFirst(brought.first())
                    .build();
        });
    }

    @Override
    public void getDelivery(Lost.GetDeliveryRequest question, StreamObserver<Lost.GetDeliveryResponse> line) {
        answer(line, () -> {
            var going = office.delivery(who(), Door.number(question.getThing()));
            var delivery = delivery(going.orElseThrow(Reason.NOTHING_HERE::refused));
            return Lost.GetDeliveryResponse.newBuilder().setDelivery(delivery).build();
        });
    }

    @Override
    public void watchThings(Lost.WatchThingsRequest question, StreamObserver<Lost.WatchThingsResponse> answer) {
        var line = (ServerCallStreamObserver<Lost.WatchThingsResponse>) answer;
        try {
            var caller = who();
            var since = place(question.hasAfter(), question.getAfter());
            // This thread has to go back, because it also tells us when the caller has gone away.
            var listener = Thread.ofVirtual().unstarted(() -> listen(line, caller, since));
            line.setOnReadyHandler(() -> ring(line));
            line.setOnCancelHandler(listener::interrupt);
            listener.start();
        } catch (Reason.Refused no) {
            line.onError(refused(no));
        }
    }

    private void listen(ServerCallStreamObserver<Lost.WatchThingsResponse> line, Caller caller, int since) {
        try {
            office.watch(caller, since, item -> {
                waitForRoom(line);
                line.onNext(Lost.WatchThingsResponse.newBuilder()
                        .setThing(thing(item))
                        .setBookmark(Bookmark.at(item.number()))
                        .build());
            });
            line.onError(io.grpc.Status.UNAVAILABLE.withDescription("we close now").asException());
        } catch (InterruptedException | StatusRuntimeException gone) {
            // nobody listens any more
        }
    }

    /** {@code onNext} never waits. If somebody does not read, everything would stay in our memory. */
    private static void waitForRoom(ServerCallStreamObserver<?> line) throws InterruptedException {
        synchronized (line) {
            while (!line.isReady()) {
                line.wait();
            }
        }
    }

    private static void ring(Object line) {
        synchronized (line) {
            line.notifyAll();
        }
    }

    /** The same rules as in the first door. Only here, nobody asks them for us. */
    private void check(Object question) {
        var wrong = rules.validate(question).stream()
                .map(it -> {
                    var rule = it.getConstraintDescriptor().getAnnotation().annotationType().getSimpleName();
                    var field = it.getPropertyPath().toString();
                    var error = new org.springframework.validation.FieldError(
                            "", field, it.getInvalidValue(), false, new String[] {rule}, null, it.getMessage());
                    return Refusals.problem(error);
                })
                .toArray(FieldProblem[]::new);
        if (wrong.length > 0) {
            throw Reason.QUESTION_IS_WRONG.refused(wrong);
        }
    }

    private static int place(boolean said, String mark) {
        return said
                ? Bookmark.read(mark).orElseThrow(() -> Reason.QUESTION_IS_WRONG.refused(
                        new FieldProblem("after", "not_ours", "this bookmark is not one of ours")))
                : 0;
    }

    /** A number that we do not know is not the same as no number. */
    private static String word(Kind kind) {
        if (kind == Kind.UNRECOGNIZED) {
            throw Reason.QUESTION_IS_WRONG.refused(
                    new FieldProblem("kind", "not_one_of", "nobody here knows this number"));
        }
        return kind.name().substring("KIND_".length()).toLowerCase();
    }

    private static StatusRuntimeException refused(Reason.Refused no) {
        var code = switch (no.reason) {
            case WHO_ARE_YOU -> Code.UNAUTHENTICATED;
            case NOTHING_HERE -> Code.NOT_FOUND;
            case NOT_POSSIBLE -> Code.UNIMPLEMENTED;
            case UNREADABLE, NOT_JSON, QUESTION_IS_WRONG -> Code.INVALID_ARGUMENT;
        };
        var info = ErrorInfo.newBuilder().setReason(no.reason.name()).setDomain("rides.example").build();
        var status = Status.newBuilder().setCode(code.getNumber()).setMessage(no.reason.title);
        status.addDetails(Any.pack(info));
        if (!no.wrong.isEmpty()) {
            status.addDetails(Any.pack(bad(no.wrong)));
        }
        return StatusProto.toStatusRuntimeException(status.build());
    }

    private static BadRequest bad(List<FieldProblem> wrong) {
        var bad = BadRequest.newBuilder();
        for (var one : wrong) {
            bad.addFieldViolationsBuilder()
                    .setField(one.field())
                    .setDescription(one.problem())
                    .setReason(one.code().toUpperCase());
        }
        return bad.build();
    }

    private static Lost.Price price(int cents) {
        return Lost.Price.newBuilder().setAmount(cents).setCurrency("EUR").build();
    }

    private static Lost.Thing thing(Office.Item it) {
        return Lost.Thing.newBuilder()
                .setNumber("" + it.number())
                .setKind(Kind.valueOf("KIND_" + it.kind().toUpperCase()))
                .setWhat(it.what())
                .setFoundOn(it.foundOn().toString())
                .setPrice(price(it.cents()))
                .build();
    }

    private static Lost.Delivery delivery(Office.Going it) {
        var delivery = Lost.Delivery.newBuilder()
                .setThing("" + it.number())
                .setState(it.done() ? State.STATE_ON_ITS_WAY : State.STATE_ASKED)
                .setPrice(price(it.cents()));
        if (it.order() != null) {
            delivery.setRing(it.order().ring());
            if (it.order().floor() != null) { // if nobody has said a floor, we do not say one either
                delivery.setFloor(it.order().floor());
            }
        }
        return delivery.build();
    }
}
