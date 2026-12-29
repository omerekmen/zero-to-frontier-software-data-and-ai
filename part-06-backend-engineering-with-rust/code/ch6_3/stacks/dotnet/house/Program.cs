// The house with ASP.NET Core. Kestrel reads the letters, and a minimal API finds the desk.
//
//     house server FOLDER PORT DAY [BANK]

using System.Diagnostics;
using System.Text.Json;
using System.Text.Json.Serialization;
using House;
using Microsoft.AspNetCore.Http.Metadata;
using Microsoft.AspNetCore.Mvc;

if (args is not ["server", var folder, var port, var day, .. var more])
    throw new ArgumentException("server FOLDER PORT DAY [BANK]");
var bank = TimeSpan.FromMilliseconds(more.Length > 0 ? int.Parse(more[0]) : 250);
var office = new Office(folder, int.Parse(day), bank).Open();

var house = Door.Build(office, $"http://127.0.0.1:{port}");
await house.StartAsync();
Console.WriteLine($"open at {new Uri(house.Urls.First()).Authority}");
await house.WaitForShutdownAsync();
await office.Quiet();
Console.WriteLine("everybody has gone home");

public static class Door
{
    private const int LongestPhoto = 2 * 1024 * 1024;
    private const int LongestNote = 4 * 1024;
    private static readonly TimeSpan Letter = TimeSpan.FromSeconds(10);
    private static readonly string[] Look = ["GET", "HEAD"];

    private static readonly JsonSerializerOptions Strict = new()
    {
        RespectRequiredConstructorParameters = true,
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
    };

    /// <summary>Which desk is for which wish, and how long may a letter be?</summary>
    public static WebApplication Build(Office office, string url)
    {
        var builder = WebApplication.CreateSlimBuilder();
        builder.Logging.SetMinimumLevel(LogLevel.Warning);
        builder.WebHost.UseUrls(url).ConfigureKestrel(door =>
        {
            door.AddServerHeader = false;
            door.Limits.MaxRequestBodySize = LongestPhoto;
            door.Limits.RequestHeadersTimeout = Letter;
            door.Limits.KeepAliveTimeout = TimeSpan.FromSeconds(30);
        });
        builder.Services.Configure<HostOptions>(host => host.ShutdownTimeout = TimeSpan.FromSeconds(5));
        var house = builder.Build();

        house.Use(Envelope);
        house.UseStatusCodePages(async answer => // the router has said no, without a word
            await Sorry(answer.HttpContext, answer.HttpContext.Response.StatusCode == 405 ? No.Method : No.Nothing));

        house.MapMethods("/health", Look, () => new Health(true));
        house.MapMethods("/things", Look, (HttpContext letter) =>
        {
            var (things, home) = office.Mine(Badge(letter));
            return things.Select(it => new Lost(it.Thing, it.What, home));
        });
        house.MapPost("/things/{thing}/bring", async (string thing, HttpContext letter) =>
        {
            await ReadNote(letter);
            var (status, what, home) = await office.Bring(Badge(letter), Number(thing));
            return status == 202
                ? Results.Json(new Working("still working on it"), statusCode: status)
                : Results.Json(new Coming(what, home), statusCode: status);
        }).WithMetadata(new RequestSizeLimitAttribute(LongestNote));
        house.MapMethods("/things/{thing}/photo", Look, (string thing, HttpContext letter) =>
        {
            var photo = office.One(Badge(letter), Number(thing)).Photo;
            return photo is null ? throw new Refused(No.Nothing) : Results.Bytes(photo, "image/jpeg");
        });
        house.MapPut("/things/{thing}/photo", async (string thing, HttpContext letter) =>
        {
            var lying = office.One(Badge(letter), Number(thing)); // before we read two million signs
            lying.Photo = await Rest(letter);
            return Results.NoContent();
        });
        return house;
    }

    // It lies around everything else: a clock, and our own words for every no.
    private static async Task Envelope(HttpContext letter, RequestDelegate next)
    {
        var begin = Stopwatch.GetTimestamp();
        letter.Response.OnStarting(() =>
        {
            var took = Stopwatch.GetElapsedTime(begin).TotalMilliseconds;
            letter.Response.Headers["Server-Timing"] = $"desk;dur={took:0.00}";
            return Task.CompletedTask;
        });
        try
        {
            await next(letter);
        }
        catch (Refused why)
        {
            await Sorry(letter, why.No);
        }
        catch (BadHttpRequestException why) // Kestrel cannot read the rest of the letter
        {
            await Sorry(letter, why.StatusCode == 413 ? No.TooLong : why.StatusCode == 408 ? No.Late : No.NoJson);
        }
    }

    private static Task Sorry(HttpContext letter, No no)
    {
        letter.Response.StatusCode = no.Status;
        return letter.Response.WriteAsJsonAsync(new Error(no.Words));
    }

    private static string Badge(HttpContext letter)
    {
        var field = letter.Request.Headers.Authorization.ToString();
        return field.StartsWith("Bearer ", StringComparison.Ordinal) ? field["Bearer ".Length..].Trim() : "";
    }

    private static int Number(string thing) =>
        thing.All(char.IsAsciiDigit) && int.TryParse(thing, out var number)
            ? number
            : throw new Refused(No.Nothing);

    // ASP.NET Core can do this by itself, but for a wrong field and for no JSON it says the same.
    private static async Task ReadNote(HttpContext letter)
    {
        var body = await Rest(letter);
        if (!letter.Request.HasJsonContentType())
            throw new Refused(No.Kind);
        JsonDocument json;
        try
        {
            json = JsonDocument.Parse(body);
        }
        catch (JsonException)
        {
            throw new Refused(No.NoJson);
        }
        using (json)
        {
            Note? note = null;
            try
            {
                note = json.Deserialize<Note>(Strict);
            }
            catch (JsonException)
            {
                // it is JSON, but no note
            }
            if (string.IsNullOrWhiteSpace(note?.Ring) || note.Ring.Length > 40)
                throw new Refused(No.Wrong);
        }
    }

    private static async Task<byte[]> Rest(HttpContext letter)
    {
        using var clock = CancellationTokenSource.CreateLinkedTokenSource(letter.RequestAborted);
        clock.CancelAfter(Letter);
        using var body = new MemoryStream();
        try
        {
            await letter.Request.Body.CopyToAsync(body, clock.Token);
        }
        catch (OperationCanceledException) when (!letter.RequestAborted.IsCancellationRequested)
        {
            throw new Refused(No.Late);
        }
        return body.ToArray();
    }
}

public sealed record Health([property: JsonPropertyName("ok")] bool Ok);

public sealed record Lost(int Thing, string What, string Home);

public sealed record Note(
    [property: JsonPropertyName("ring")] string Ring,
    [property: JsonPropertyName("floor")] sbyte? Floor = null);

public sealed record Coming(
    [property: JsonPropertyName("on its way")] string What,
    [property: JsonPropertyName("home")] string Home);

public sealed record Working([property: JsonPropertyName("we are")] string WeAre);

public sealed record Error([property: JsonPropertyName("error")] string Words);
