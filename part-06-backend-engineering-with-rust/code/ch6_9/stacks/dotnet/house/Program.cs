// The small door with ASP.NET Core Identity. People, passwords, sessions and passkeys are in the box.
//
//     dotnet run -- PORT
//
// With AS_IT_COMES=1, we leave out what we have added to its settings.

using System.Collections.Concurrent;
using System.Security.Claims;
using System.Security.Cryptography;
using System.Text.Json;
using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.Authentication.Cookies;
using Microsoft.AspNetCore.Identity;
using Microsoft.AspNetCore.Identity.EntityFrameworkCore;
using Microsoft.Data.Sqlite;
using Microsoft.EntityFrameworkCore;

const string Site = "https://rides.example";
var ours = Environment.GetEnvironmentVariable("AS_IT_COMES") is null;

var builder = WebApplication.CreateBuilder();
builder.Logging.ClearProviders().AddConsole().SetMinimumLevel(LogLevel.Error);
builder.WebHost.UseUrls($"http://127.0.0.1:{args[0]}");
using var memory = new SqliteConnection("Data Source=:memory:"); // it lives as long as this line is open
memory.Open();
builder.Services.AddDbContext<Shelf>(shelf => shelf.UseSqlite(memory));
builder.Services
    .AddIdentity<Person, IdentityRole>(box =>
    {
        box.Stores.SchemaVersion = IdentitySchemaVersions.Version3; // the first one that knows passkeys
        if (!ours) return;
        box.Password = new() // long, and no rules about signs
        {
            RequiredLength = 15, RequireDigit = false, RequireLowercase = false,
            RequireUppercase = false, RequireNonAlphanumeric = false,
        };
    })
    .AddEntityFrameworkStores<Shelf>();
builder.Services.Configure<IdentityPasskeyOptions>(box =>
{
    box.ServerDomain = "rides.example";
    if (!ours) return;
    box.UserVerificationRequirement = "required";
    box.ResidentKeyRequirement = "required";
});
if (ours)
{
    builder.Services.Configure<PasswordHasherOptions>(box => box.IterationCount = 220_000);
    builder.Services.ConfigureApplicationCookie(box =>
    {
        box.Cookie.Name = "__Host-badge";
        box.Cookie.SecurePolicy = CookieSecurePolicy.Always;
        box.ExpireTimeSpan = TimeSpan.FromHours(12);
        box.SlidingExpiration = false;
        box.SessionStore = new Drawer();
    });
}
builder.Services.AddAuthorization();

var app = builder.Build();
using (var first = app.Services.CreateScope())
    first.ServiceProvider.GetRequiredService<Shelf>().Database.EnsureCreated();

app.Use((letter, next) =>
{
    var strange = letter.Request.Headers.Origin is [{ } origin] && origin != Site;
    var changes = !HttpMethods.IsGet(letter.Request.Method) && !HttpMethods.IsHead(letter.Request.Method);
    if (!ours || !strange || !changes) return next(letter);
    letter.Response.StatusCode = StatusCodes.Status403Forbidden;
    return Task.CompletedTask;
});
app.UseAuthentication();
app.UseAuthorization();

app.MapPost("/register", async (Shows who, UserManager<Person> people, RoleManager<IdentityRole> roles) =>
{
    var role = people.Users.Any() ? "reception" : "manager"; // the first one is the manager
    var person = new Person { UserName = who.Name };
    if (await people.CreateAsync(person, who.Password) is { Succeeded: false } why)
        return Results.UnprocessableEntity(why.Errors.Select(error => error.Code));
    await roles.CreateAsync(new IdentityRole(role));
    await people.AddToRoleAsync(person, role);
    return Results.NoContent();
});

app.MapPost("/login", async (Shows who, UserManager<Person> people, SignInManager<Person> door) =>
{
    if (ours && await people.FindByNameAsync(who.Name) is null)
        people.PasswordHasher.HashPassword(new Person(), who.Password); // as long as for somebody we know
    var done = await door.PasswordSignInAsync(who.Name, who.Password, false, lockoutOnFailure: true);
    return done.Succeeded ? Results.NoContent() : Results.Unauthorized();
});

app.MapGet("/me", (ClaimsPrincipal me) =>
    new { name = me.Identity!.Name, role = me.FindFirstValue(ClaimTypes.Role) }).RequireAuthorization();

app.MapGet("/colleagues", (UserManager<Person> people) =>
    people.Users.Select(person => person.UserName).AsEnumerable().Order())
    .RequireAuthorization(may => may.RequireRole("manager"));

app.MapPost("/logout", async (SignInManager<Person> door) =>
{
    await door.SignOutAsync();
    return Results.NoContent();
});

app.MapPost("/passkey/new/question", async (
    ClaimsPrincipal me, UserManager<Person> people, SignInManager<Person> door) =>
{
    var person = (await people.GetUserAsync(me))!;
    var asks = new PasskeyUserEntity { Id = person.Id, Name = person.UserName!, DisplayName = person.UserName! };
    return Results.Content(await door.MakePasskeyCreationOptionsAsync(asks), "application/json");
}).RequireAuthorization();

app.MapPost("/passkey/new", async (
    JsonElement made, ClaimsPrincipal me, UserManager<Person> people, SignInManager<Person> door) =>
{
    var looks = await door.PerformPasskeyAttestationAsync(made.GetRawText());
    if (!looks.Succeeded) return Results.Unauthorized();
    var done = await people.AddOrUpdatePasskeyAsync((await people.GetUserAsync(me))!, looks.Passkey);
    return done.Succeeded ? Results.NoContent() : Results.Unauthorized();
}).RequireAuthorization();

app.MapPost("/passkey/question", async (SignInManager<Person> door) =>
    Results.Content(await door.MakePasskeyRequestOptionsAsync(null), "application/json"));

app.MapPost("/passkey", async (JsonElement signed, UserManager<Person> people, SignInManager<Person> door) =>
{
    if (!ours)
    {
        var both = await door.PasskeySignInAsync(signed.GetRawText());
        return both.Succeeded ? Results.NoContent() : Results.Unauthorized();
    }
    // The short way says no to somebody whose password is locked. Then everybody who knows her name could
    // keep her outside. So we take the two steps ourselves.
    var looks = await door.PerformPasskeyAssertionAsync(signed.GetRawText());
    if (!looks.Succeeded) return Results.Unauthorized();
    await people.AddOrUpdatePasskeyAsync(looks.User, looks.Passkey); // it has been used once more
    await door.SignInAsync(looks.User, isPersistent: false);
    return Results.NoContent();
});

// Only for our experiment: what does this house keep of a password?
app.MapGet("/kept", (UserManager<Person> people) =>
    people.Users.AsEnumerable().ToDictionary(person => person.UserName!, person => person.PasswordHash));

app.Run();

/// <summary>What somebody types.</summary>
record Shows(string Name, string Password);

/// <summary>Somebody who works for the hotel.</summary>
class Person : IdentityUser;

/// <summary>
/// As it comes, the whole ticket stands in the cookie, with a seal. Then a copy of it is good until its
/// end, even if she has gone home. So we keep the ticket here, and the cookie only has a number.
/// </summary>
class Drawer : ITicketStore
{
    private readonly ConcurrentDictionary<string, AuthenticationTicket> tickets = new();

    public Task<string> StoreAsync(AuthenticationTicket ticket)
    {
        var number = Convert.ToHexString(RandomNumberGenerator.GetBytes(32));
        tickets[number] = ticket;
        return Task.FromResult(number);
    }

    public Task RenewAsync(string number, AuthenticationTicket ticket)
    {
        tickets[number] = ticket;
        return Task.CompletedTask;
    }

    public Task<AuthenticationTicket?> RetrieveAsync(string number) =>
        Task.FromResult(tickets.GetValueOrDefault(number));

    public Task RemoveAsync(string number)
    {
        tickets.TryRemove(number, out _);
        return Task.CompletedTask;
    }
}

/// <summary>All tables that Identity needs.</summary>
class Shelf(DbContextOptions<Shelf> options) : IdentityDbContext<Person>(options);
