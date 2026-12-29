package door;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.MapsId;
import jakarta.persistence.OneToOne;
import jakarta.persistence.Table;
import java.time.LocalDate;

/** The rows are objects, and they know their neighbours. */
final class Tables {
    private Tables() {}
}

@Entity
@Table(name = "guests")
class Guest {
    @Id @Column(name = "guest") Integer number;
    String badge;
    int metres;
}

@Entity
@Table(name = "rides")
class Ride {
    @Id @Column(name = "ride") Integer number;
    @Column(name = "guest") int guest;
}

@Entity
@Table(name = "things")
class Thing {
    @Id @Column(name = "thing") Integer number;
    LocalDate day;
    String what;
    @ManyToOne(fetch = FetchType.LAZY) @JoinColumn(name = "ride") Ride ride;
    /** We say LAZY: please fetch it only if somebody asks for it. */
    @OneToOne(mappedBy = "thing", fetch = FetchType.LAZY) Delivery delivery;
}

@Entity
@Table(name = "deliveries")
class Delivery {
    @Id Integer number;
    String ring;
    @OneToOne(fetch = FetchType.LAZY) @MapsId @JoinColumn(name = "thing") Thing thing;
}
