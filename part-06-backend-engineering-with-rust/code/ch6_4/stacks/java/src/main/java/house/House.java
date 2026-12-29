package house;

import java.io.IOException;
import java.nio.file.Path;
import java.time.Duration;
import java.util.HashMap;
import java.util.List;
import java.util.Scanner;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.jackson.autoconfigure.JsonMapperBuilderCustomizer;
import org.springframework.boot.web.server.context.WebServerInitializedEvent;
import org.springframework.context.ApplicationListener;
import org.springframework.context.annotation.Bean;
import org.springframework.context.event.ContextClosedEvent;
import org.springframework.context.event.EventListener;
import org.springframework.core.MethodParameter;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.grpc.server.lifecycle.GrpcServerStartedEvent;
import org.springframework.web.bind.support.WebDataBinderFactory;
import org.springframework.web.context.request.NativeWebRequest;
import org.springframework.web.method.support.HandlerMethodArgumentResolver;
import org.springframework.web.method.support.ModelAndViewContainer;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;
import tools.jackson.core.JsonParser;
import tools.jackson.core.StreamReadFeature;
import tools.jackson.databind.DeserializationContext;
import tools.jackson.databind.DeserializationFeature;
import tools.jackson.databind.cfg.CoercionAction;
import tools.jackson.databind.cfg.CoercionInputShape;
import tools.jackson.databind.deser.std.StdDeserializer;
import tools.jackson.databind.module.SimpleModule;
import tools.jackson.databind.type.LogicalType;

/**
 * The house with Spring Boot. Tomcat opens the first door, and Netty the second one.
 *
 * <pre>java -jar house.jar server FOLDER PORT DAY [BANK]</pre>
 */
@SpringBootApplication
public class House implements WebMvcConfigurer {
    private final org.springframework.beans.factory.ObjectProvider<Office> office;

    House(org.springframework.beans.factory.ObjectProvider<Office> office) {
        this.office = office;
    }

    public static void main(String... args) {
        if (args.length < 4 || !args[0].equals("server")) {
            throw new IllegalArgumentException("server FOLDER PORT DAY [BANK]");
        }
        var house = new SpringApplication(House.class);
        var words = new HashMap<String, Object>();
        words.put("house.folder", args[1]);
        words.put("server.port", args[2]);
        words.put("house.day", args[3]);
        words.put("house.bank", (args.length > 4 ? args[4] : "250") + "ms");
        house.setDefaultProperties(words);
        var office = house.run().getBean(Office.class);
        Thread.ofVirtual().start(() -> listenToTheKeys(office));
    }

    /** Ben calls, and somebody types it in. */
    private static void listenToTheKeys(Office office) {
        var keys = new Scanner(System.in);
        while (keys.hasNextInt()) {
            try {
                office.find(keys.nextInt(), keys.nextLine().strip());
            } catch (IOException why) {
                System.out.println("not stored: " + why);
            }
        }
    }

    @Bean
    Office office(
            @Value("${house.folder}") Path folder,
            @Value("${house.day}") int today,
            @Value("${house.bank}") Duration bank)
            throws IOException {
        return new Office(folder, today, bank);
    }

    @EventListener
    void open(WebServerInitializedEvent event) {
        System.out.println("open at 127.0.0.1:" + event.getWebServer().getPort());
    }

    @EventListener
    void open(GrpcServerStartedEvent event) {
        System.out.println("gRPC at 127.0.0.1:" + event.getPort());
    }

    /** First, everybody who listens goes home. Otherwise we would wait for him. */
    @Bean
    @Order(Ordered.HIGHEST_PRECEDENCE)
    ApplicationListener<ContextClosedEvent> close(Office office) {
        return _ -> office.close();
    }

    /** What Jackson takes out of the box is more than our paper says. */
    @Bean
    JsonMapperBuilderCustomizer exact() {
        if (System.getenv("LAX") != null) {
            return _ -> {};
        }
        return json -> json.enable(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES)
                .enable(StreamReadFeature.STRICT_DUPLICATE_DETECTION)
                .addModule(new SimpleModule().addDeserializer(Integer.class, new Whole()))
                .withCoercionConfig(LogicalType.Textual, text -> { // `true` is no name at a bell
                    for (var shape : List.of(
                            CoercionInputShape.Integer, CoercionInputShape.Float, CoercionInputShape.Boolean)) {
                        text.setCoercion(shape, CoercionAction.Fail);
                    }
                });
    }

    /** For JSON, 3.0 is a whole number, and 3.7 is none. Jackson makes 3 out of both. */
    static class Whole extends StdDeserializer<Integer> {
        Whole() {
            super(Integer.class);
        }

        @Override
        public Integer deserialize(JsonParser json, DeserializationContext context) {
            if (json.currentToken().isNumeric()) {
                var number = json.getDoubleValue();
                if (number == Math.rint(number) && Math.abs(number) <= Integer.MAX_VALUE) {
                    return (int) number;
                }
            }
            return (Integer) context.handleUnexpectedToken(Integer.class, json);
        }
    }

    /** Whoever has {@code Caller} as his first argument only sees people whose badge we know. */
    @Override
    public void addArgumentResolvers(List<HandlerMethodArgumentResolver> resolvers) {
        resolvers.add(new HandlerMethodArgumentResolver() {
            @Override
            public boolean supportsParameter(MethodParameter parameter) {
                return parameter.getParameterType() == Office.Caller.class;
            }

            @Override
            public Object resolveArgument(
                    MethodParameter parameter,
                    ModelAndViewContainer container,
                    NativeWebRequest letter,
                    WebDataBinderFactory binder) {
                var field = letter.getHeader("Authorization");
                var badge = field == null ? "" : field.replaceFirst("^Bearer ", "");
                return office.getObject().who(badge).orElseThrow(Reason.WHO_ARE_YOU::refused);
            }
        });
    }
}
