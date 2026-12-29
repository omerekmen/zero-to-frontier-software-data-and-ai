package house;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import io.grpc.CallCredentials;
import io.grpc.ManagedChannelBuilder;
import io.grpc.Metadata;
import io.grpc.StatusRuntimeException;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.concurrent.Executor;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.context.event.EventListener;
import org.springframework.grpc.server.lifecycle.GrpcServerStartedEvent;
import org.springframework.http.MediaType;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.servlet.assertj.MockMvcTester;
import org.springframework.stereotype.Component;
import org.springframework.context.annotation.Import;
import rides.lost.v1.Lost;
import rides.lost.v1.LostThingsGrpc;

/** MockMvc asks the first door without a line. The second one has a port, and tells us which one. */
@SpringBootTest(properties = {"house.day=12", "house.bank=10ms"})
@AutoConfigureMockMvc
@Import(HouseTests.Ear.class)
class HouseTests {
    private static final String HOTEL = "Bearer hotel-harbour";

    @TempDir
    static Path folder;

    @Autowired
    MockMvcTester phone;

    @Autowired
    Ear ear;

    /** It hears where the second door is. */
    @Component
    static class Ear {
        int port;

        @EventListener
        void open(GrpcServerStartedEvent event) {
            port = event.getPort();
        }
    }

    @DynamicPropertySource
    static void papers(DynamicPropertyRegistry papers) throws IOException {
        Files.writeString(folder.resolve("accounts.txt"), "hotel-harbour 9 3000\nana-17 1 2000\n");
        Files.writeString(folder.resolve("trips.txt"), "21 9\n7 1\n");
        Files.writeString(folder.resolve("day.log"),
                "found 5 21 11 grey hat\nfound 6 7 11 blue scarf\nfound 7 21 11 green phone\n");
        papers.add("house.folder", folder::toString);
    }

    private MockMvcTester.MockMvcRequestBuilder bring(int thing, String letter) {
        return phone.put().uri("/v1/things/" + thing + "/delivery").header("authorization", HOTEL)
                .contentType(MediaType.APPLICATION_JSON).content(letter);
    }

    @Test
    void twiceIsTheSameAsOnce() throws IOException {
        var letter = "{\"ring\": \"Costa\"}";
        assertThat(bring(5, letter)).hasStatus(201).bodyJson().extractingPath("$.floor").isNull();
        assertThat(bring(5, letter)).hasStatus(200);
        assertThat(folder.resolve("day.log")).content().containsOnlyOnce("bring 5 9 830 grey hat\n");
    }

    @ParameterizedTest
    @CsvSource(delimiter = '|', quoteCharacter = '\'', textBlock = """
            {"floor": 3}                          | 422 | ring  | missing
            {"ring": ""}                          | 422 | ring  | too_short
            {"ring": "Costa", "floor": 41}        | 422 | floor | too_high
            {"ring": "Costa", "flor": 3}          | 422 | flor  | unknown
            {"ring": "Costa", "floor": "3"}       | 422 | floor | not_whole
            {"ring": "Costa", "floor": 3.5}       | 422 | floor | not_whole
            {"ring": "Costa", "floor": 1, "floor": 2} | 422 | floor | twice
            {"ring": 7}                           | 422 | ring  | not_text
            """)
    void everyMistakeHasAName(String letter, int status, String field, String code) {
        assertThat(bring(7, letter)).hasStatus(status).bodyJson().extractingPath("$.errors[0]")
                .hasFieldOrPropertyWithValue("field", field)
                .hasFieldOrPropertyWithValue("code", code);
    }

    @Test
    void bothDoorsKnowTheSameOffice() {
        var line = ManagedChannelBuilder.forAddress("127.0.0.1", ear.port).usePlaintext().build();
        try {
            var lost = LostThingsGrpc.newBlockingStub(line).withCallCredentials(new Badge());
            var wish = Lost.BringThingRequest.newBuilder().setThing("7").setRing("Reception").setFloor(0).build();
            var answer = lost.bringThing(wish);
            assertThat(answer.getFirst() && answer.getDelivery().hasFloor()).isTrue();
            assertThat(phone.get().uri("/v1/things/7/delivery").header("authorization", HOTEL))
                    .hasStatusOk().bodyJson().extractingPath("$.floor").isEqualTo(0);
            var hers = Lost.GetThingRequest.newBuilder().setThing("6").build();
            assertThatThrownBy(() -> lost.getThing(hers))
                    .isInstanceOf(StatusRuntimeException.class).hasMessageStartingWith("NOT_FOUND");
        } finally {
            line.shutdownNow();
        }
    }

    /** Shows the badge with every question. */
    static final class Badge extends CallCredentials {
        @Override
        public void applyRequestMetadata(RequestInfo info, Executor executor, MetadataApplier applier) {
            var head = new Metadata();
            head.put(Metadata.Key.of("authorization", Metadata.ASCII_STRING_MARSHALLER), HOTEL);
            applier.apply(head);
        }
    }

    @ParameterizedTest
    @ValueSource(ints = {0, 5, 1_000_000})
    void aBookmarkComesBack(int number) {
        assertThat(Bookmark.read(Bookmark.at(number))).hasValue(number);
    }
}
