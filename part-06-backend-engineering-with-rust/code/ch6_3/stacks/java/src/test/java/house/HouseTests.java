package house;

import static org.assertj.core.api.Assertions.assertThat;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.http.MediaType;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.servlet.assertj.MockMvcTester;

/** MockMvc asks the handlers without a line. The whole house is there, only Tomcat is missing. */
@SpringBootTest(properties = {"house.day=12", "house.bank=10ms"})
@AutoConfigureMockMvc
class HouseTests {
    private static final String ANA = "Bearer ana-17";

    @TempDir
    static Path folder;

    @Autowired
    MockMvcTester phone;

    @DynamicPropertySource
    static void papers(DynamicPropertyRegistry papers) throws IOException {
        Files.writeString(folder.resolve("accounts.txt"), "ana-17 1 2000\njoao-04 2 500\n");
        Files.writeString(folder.resolve("trips.txt"), "7 1\n8 2\n");
        Files.writeString(folder.resolve("day.log"),
                "found 3 7 10 black umbrella\nfound 4 8 11 a \"red\" wallet\n");
        papers.add("house.folder", folder::toString);
    }

    private MockMvcTester.MockMvcRequestBuilder note(String body) {
        return phone.post().uri("/things/3/bring").header("authorization", ANA)
                .contentType(MediaType.APPLICATION_JSON).content(body);
    }

    @Test
    void twoTapsAreOneWish() throws IOException {
        var note = "{\"ring\": \"Costa\", \"floor\": 3}";
        assertThat(note(note)).hasStatus(201).bodyJson()
                .isStrictlyEqualTo("{\"on its way\": \"black umbrella\", \"home\": \"7.20 euros\"}");
        assertThat(note(note)).hasStatus(200);
        assertThat(folder.resolve("day.log")).content().endsWith("bring 3 1 720 black umbrella\n");
    }

    @ParameterizedTest
    @CsvSource(delimiter = '|', quoteCharacter = '\'', textBlock = """
            {"floor": 3}                 | 422
            {"ring": " "}                | 422
            {"ring": 7}                  | 422
            {"ring": "Costa", "flor": 3} | 422
            {"ring": "Costa"             | 400
            """)
    void aNoteHasToBeRight(String body, int status) {
        assertThat(note(body)).hasStatus(status);
    }

    @Test
    void theWalletIsNotHers() {
        assertThat(phone.put().uri("/things/4/photo").header("authorization", ANA).content("photo"))
                .hasStatus(404);
        assertThat(phone.get().uri("/things").header("authorization", ANA)).bodyJson()
                .isStrictlyEqualTo("[{\"thing\": 3, \"what\": \"black umbrella\", \"home\": \"7.20 euros\"}]");
    }
}
