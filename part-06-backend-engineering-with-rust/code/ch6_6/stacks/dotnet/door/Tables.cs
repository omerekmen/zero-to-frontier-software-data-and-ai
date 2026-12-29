using System.ComponentModel.DataAnnotations.Schema;
using Microsoft.EntityFrameworkCore;

namespace Door;

// Lazy loading puts a class of its own on top of each of these. So the neighbours are virtual.

[Table("guests")]
[PrimaryKey(nameof(Number))]
public class Guest
{
    [Column("guest")] public int Number { get; set; }
    [Column("badge")] public required string Badge { get; set; }
    [Column("metres")] public int Metres { get; set; }
}

[Table("rides")]
[PrimaryKey(nameof(Number))]
public class Ride
{
    [Column("ride")] public int Number { get; set; }
    [Column("guest")] public int GuestNumber { get; set; }
}

[Table("things")]
[PrimaryKey(nameof(Number))]
public class Thing
{
    [Column("thing")] public int Number { get; set; }
    [Column("ride")] public int RideNumber { get; set; }
    [Column("day")] public DateOnly Day { get; set; }
    [Column("what")] public required string What { get; set; }
    [ForeignKey(nameof(RideNumber))] public virtual Ride? Ride { get; set; }
    public virtual Delivery? Delivery { get; set; }
}

[Table("deliveries")]
[PrimaryKey(nameof(ThingNumber))]
public class Delivery
{
    [Column("thing")] public int ThingNumber { get; set; }
    [Column("ring")] public required string Ring { get; set; }
    [ForeignKey(nameof(ThingNumber))] public virtual Thing? Thing { get; set; }
}

public class Shelf(DbContextOptions<Shelf> options) : DbContext(options)
{
    public DbSet<Guest> Guests => Set<Guest>();
    public DbSet<Thing> Things => Set<Thing>();
}
