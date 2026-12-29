// The same questions with Dapper and with Entity Framework Core.
//
//     dotnet run --project door -- PORT
//
// Before every question the program says "ready", and waits for a key. So somebody else can count.

using Dapper;
using Door;
using Microsoft.EntityFrameworkCore;
using Npgsql;

const int hotel = 9;
var address = $"Host=127.0.0.1;Port={args[0]};Username=rides;Database=postgres;Maximum Pool Size=1";

void Count(string name, Func<object?> ask)
{
    for (var n = 0; n < 10; n++) ask(); // once to learn it, and then ten times for whoever counts
    Console.WriteLine($"ready {name}");
    Console.ReadLine();
    object? found = null;
    for (var n = 0; n < 10; n++) found = ask();
    Console.WriteLine($"done {found}");
}

// Dapper: plain SQL, and the box of lines belongs to Npgsql.
Count("one: Dapper", () =>
{
    using var line = new NpgsqlConnection(address);
    return line.QuerySingle<int>("SELECT metres FROM guests WHERE badge = @badge", new { badge = "ana-17" });
});
Count("year: Dapper, one question", () =>
{
    using var line = new NpgsqlConnection(address);
    const string sql = """
        SELECT ring FROM rides
        JOIN things USING (ride) LEFT JOIN deliveries USING (thing)
        WHERE guest = @hotel ORDER BY thing
        """;
    return line.Query<string?>(sql, new { hotel }).Count(ring => ring is not null);
});

// Entity Framework Core: the rows are objects, and they know their neighbours.
var usual = new DbContextOptionsBuilder<Shelf>().UseNpgsql(address).Options;
var lazy = new DbContextOptionsBuilder<Shelf>().UseNpgsql(address).UseLazyLoadingProxies().Options;

int Bells(DbContextOptions<Shelf> options, Func<IQueryable<Thing>, IQueryable<Thing>> more)
{
    using var shelf = new Shelf(options);
    var his = shelf.Things.Where(thing => thing.Ride!.GuestNumber == hotel).OrderBy(thing => thing.Number);
    return more(his).ToList().Count(thing => thing.Delivery is not null);
}

Count("one: EF Core", () =>
{
    using var shelf = new Shelf(usual);
    return shelf.Guests.Single(guest => guest.Badge == "ana-17").Metres;
});
Count("year: EF Core, and nobody thinks of it", () => Bells(usual, his => his));
Count("year: EF Core, lazy loading is switched on", () => Bells(lazy, his => his));
Count("year: EF Core, Include", () => Bells(usual, his => his.Include(thing => thing.Delivery)));
