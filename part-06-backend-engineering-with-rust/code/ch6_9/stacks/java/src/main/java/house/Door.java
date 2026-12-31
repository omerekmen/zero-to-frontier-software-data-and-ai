package house;

import java.util.Set;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpStatus;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.crypto.factory.PasswordEncoderFactories;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.provisioning.InMemoryUserDetailsManager;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.authentication.HttpStatusEntryPoint;
import org.springframework.security.web.authentication.logout.HttpStatusReturningLogoutSuccessHandler;
import org.springframework.security.web.webauthn.api.AuthenticatorSelectionCriteria;
import org.springframework.security.web.webauthn.api.PublicKeyCredentialRpEntity;
import org.springframework.security.web.webauthn.api.ResidentKeyRequirement;
import org.springframework.security.web.webauthn.api.UserVerificationRequirement;
import org.springframework.security.web.webauthn.management.MapPublicKeyCredentialUserEntityRepository;
import org.springframework.security.web.webauthn.management.MapUserCredentialRepository;
import org.springframework.security.web.webauthn.management.WebAuthnRelyingPartyOperations;
import org.springframework.security.web.webauthn.management.Webauthn4JRelyingPartyOperations;

/** Everything that Spring Security has to know about our door. */
@Configuration
class Door {

    private static final String SITE = "https://rides.example";
    private static final String NAME = "rides.example";

    @Bean
    PasswordEncoder stirrer() {
        return PasswordEncoderFactories.createDelegatingPasswordEncoder(); // bcrypt, with cost 10
    }

    @Bean
    InMemoryUserDetailsManager people() {
        return new InMemoryUserDetailsManager();
    }

    /** A key without a finger is only something that somebody has. The box would take it. */
    @Bean
    WebAuthnRelyingPartyOperations keys() {
        var rides = PublicKeyCredentialRpEntity.builder().id(NAME).name("Rides").build();
        var keys = new Webauthn4JRelyingPartyOperations(
                new MapPublicKeyCredentialUserEntityRepository(), new MapUserCredentialRepository(),
                rides, Set.of(SITE));
        if (House.OURS) {
            var finger = AuthenticatorSelectionCriteria.builder()
                    .userVerification(UserVerificationRequirement.REQUIRED)
                    .residentKey(ResidentKeyRequirement.REQUIRED)
                    .build();
            keys.setCustomizeCreationOptions(asks -> asks.authenticatorSelection(finger));
            keys.setCustomizeRequestOptions(asks -> asks.userVerification(UserVerificationRequirement.REQUIRED));
        }
        return keys;
    }

    @Bean
    SecurityFilterChain rules(HttpSecurity http) throws Exception {
        http.authorizeHttpRequests(may -> may
                        .requestMatchers("/register", "/kept").permitAll()
                        .requestMatchers("/colleagues").hasRole("MANAGER")
                        .anyRequest().authenticated())
                .csrf(lock -> lock.spa().ignoringRequestMatchers("/register"))
                .formLogin(form -> form.loginProcessingUrl("/login")
                        .usernameParameter("name")
                        .successHandler((asks, answer, who) -> answer.setStatus(204))
                        .failureHandler((asks, answer, why) -> answer.setStatus(401)))
                .webAuthn(keys -> keys.rpName("Rides").rpId(NAME).allowedOrigins(SITE))
                .exceptionHandling(no -> no.authenticationEntryPoint(new HttpStatusEntryPoint(HttpStatus.UNAUTHORIZED)))
                .logout(home -> home.logoutSuccessHandler(
                        new HttpStatusReturningLogoutSuccessHandler(HttpStatus.NO_CONTENT)));
        return http.build();
    }
}
