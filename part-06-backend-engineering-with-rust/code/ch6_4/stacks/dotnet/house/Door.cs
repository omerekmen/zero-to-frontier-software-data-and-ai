// The first door, for programs that speak HTTP and JSON. The signature of a handler says what can happen.

using System.Net;
using System.Net.ServerSentEvents;
using System.Runtime.CompilerServices;
using System.Text.Json;
using System.Text.Json.Serialization;
using Microsoft.AspNetCore.Http.HttpResults;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Server.Kestrel.Core;
using BadHttpRequestException = Microsoft.AspNetCore.Http.BadHttpRequestException;

namespace House;

public static class Door
{
    /// <summary>One house and two doors. Without a certificate, Kestrel needs a port for each of them.</summary>
    public static WebApplication Build(Office office, int port, bool lax = false)
    {
        var builder = WebApplication.CreateSlimBuilder();
        builder.Logging.SetMinimumLevel(LogLevel.Critical);
        builder.WebHost.ConfigureKestrel(house =>
        {
            house.AddServerHeader = false;
            house.Limits.MaxRequestBodySize = 4 * 1024;
            house.Listen(IPAddress.Loopback, port, door => door.Protocols = HttpProtocols.Http1);
            house.Listen(IPAddress.Loopback, 0, door => door.Protocols = HttpProtocols.Http2);
        });
        builder.Services.Configure<HostOptions>(host => host.ShutdownTimeout = TimeSpan.FromSeconds(5));
        builder.Services.AddSingleton(office);
        builder.Services.AddSingleton<IProblemDetailsService, OurWords>();
        builder.Services.AddValidation();
        builder.Services.AddOpenApi(Paper.Correct);
        builder.Services.AddGrpc(door => door.MaxReceiveMessageSize = 4 * 1024);
        builder.Services.Configure<RouteHandlerOptions>(routes => routes.ThrowOnBadRequest = true);
        builder.Services.ConfigureHttpJsonOptions(options =>
        {
            var json = options.SerializerOptions;
            json.PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower;
            if (lax)
                return; // as it comes out of the box
            json.AllowDuplicateProperties = false;
            json.NumberHandling = JsonNumberHandling.Strict;
            json.PropertyNameCaseInsensitive = false;
            json.RespectNullableAnnotations = true;
            json.RespectRequiredConstructorParameters = true;
            json.UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow;
            json.Converters.Add(new Whole());
        });

        var house = builder.Build();
        house.Use(Envelope);
        house.UseStatusCodePages(answer => // the router has said no, without a word
            (answer.HttpContext.Response.StatusCode == 405 ? Reason.NotPossible : Reason.Nothing)
                .Write(answer.HttpContext));
        house.MapOpenApi("/v1/openapi.json");
        house.MapGrpcService<SecondDoor>();
        Pages(house.MapGroup("/v1"));
        house.Lifetime.ApplicationStopping.Register(office.Close);
        return house;
    }

    private static void Pages(RouteGroupBuilder v1)
    {
        v1.MapGet("/things", (Badge badge, [AsParameters] Search search, Office office) =>
        {
            var kind = search.Kind?.Text;
            var page = office.Mine(badge.Caller, search.After?.Number ?? 0, search.Limit ?? 20, kind);
            var after = $"after={Bookmark.At(page.Seen)}";
            var more = $"/v1/things?{after}{(kind is null ? "" : $"&kind={kind}")}&limit={search.Limit ?? 20}";
            return new Things([.. page.Items.Select(Thing.Of)], page.More ? more : null, $"/v1/news?{after}");
        }).WithName("listThings").WithMetadata(Reason.Wrong.Paper);

        v1.MapGet("/things/{thing}", Results<Ok<Thing>, Nothing> (string thing, Badge badge, Office office) =>
            Number(thing) is { } number && office.One(badge.Caller, number) is { } item
                ? TypedResults.Ok(Thing.Of(item))
                : Nothing.Here).WithName("getThing");

        v1.MapPut("/things/{thing}/delivery",
            async Task<Results<Created<Delivery>, Ok<Delivery>, Accepted<Delivery>, Nothing>>
                (string thing, Badge badge, Order order, Office office) =>
            {
                if (Number(thing) is not { } number
                    || await office.Bring(badge.Caller, number, order.Ring, order.Floor) is not var (first, going))
                    return Nothing.Here;
                var delivery = Delivery.Of(going);
                return (going.Done, first) switch
                {
                    (false, _) => TypedResults.Accepted((string?)null, delivery),
                    (true, true) => TypedResults.Created((string?)null, delivery),
                    (true, false) => TypedResults.Ok(delivery),
                };
            }).WithName("bringThing")
            .WithMetadata(Reason.Unreadable.Paper, Reason.TooLong.Paper, Reason.NotJson.Paper, Reason.Wrong.Paper);

        v1.MapGet("/things/{thing}/delivery",
            Results<Ok<Delivery>, Nothing> (string thing, Badge badge, Office office) =>
                Number(thing) is { } number && office.Delivery(badge.Caller, number) is { } going
                    ? TypedResults.Ok(Delivery.Of(going))
                    : Nothing.Here).WithName("getDelivery");

        v1.MapGet("/news", ServerSentEventsResult<Thing> (
            Badge badge, Mark? after, [FromHeader(Name = "Last-Event-ID")] Mark? last,
            Office office, CancellationToken gone) =>
                TypedResults.ServerSentEvents(News(office, badge.Caller, (last ?? after)?.Number ?? 0, gone)))
            .WithName("watchThings").WithMetadata(Reason.Wrong.Paper);
    }

    private static async IAsyncEnumerable<SseItem<Thing>> News(
        Office office, Caller caller, int after, [EnumeratorCancellation] CancellationToken gone)
    {
        await foreach (var item in office.Watch(caller, after, gone))
            yield return new SseItem<Thing>(Thing.Of(item), "thing") { EventId = Bookmark.At(item.Number) };
    }

    // `3`, `03` and `+3` are the same number, but one thing has only one address.
    public static int? Number(string text) => int.TryParse(text, out var number) && $"{number}" == text ? number : null;

    // It lies around everything else, and gives every no our own form.
    private static async Task Envelope(HttpContext letter, RequestDelegate next)
    {
        try
        {
            try
            {
                await next(letter);
            }
            catch (BadHttpRequestException why)
            {
                throw OurWords.Of(why);
            }
        }
        catch (Refused why)
        {
            if (why.Reason == Reason.Stranger)
                letter.Response.Headers.WWWAuthenticate = "Bearer";
            await why.Reason.Write(letter, why.Errors);
        }
    }
}
