// The second door, for programs that speak gRPC. The base class comes from the promise.

using System.ComponentModel.DataAnnotations;
using Google.Protobuf.WellKnownTypes;
using Google.Rpc;
using Grpc.Core;
using Rides.Lost.V1;
using Say = Rides.Lost.V1;

namespace House;

public sealed class SecondDoor(Office office) : LostThings.LostThingsBase
{
    public override Task<ListThingsResponse> ListThings(ListThingsRequest request, ServerCallContext context)
    {
        var caller = Who(context);
        var wrong = new List<FieldProblem>();
        var kind = request.HasKind && request.Kind != Say.Kind.Unspecified ? WordOf(request.Kind) : null;
        if (kind == "?")
            wrong.Add(new("kind", "not_one_of", "nobody here knows this number"));
        var after = request.HasAfter ? Bookmark.Read(request.After) : 0;
        if (after is null)
            wrong.Add(new("after", "not_ours", "this bookmark is not one of ours"));
        var search = new Search(null, null, request.HasLimit ? request.Limit : null);
        wrong.AddRange(Broken(search));
        if (wrong.Count > 0)
            throw No(Code.InvalidArgument, Reason.Wrong, wrong);
        var page = office.Mine(caller, after!.Value, search.Limit ?? 20, kind);
        return Task.FromResult(new ListThingsResponse
        {
            Things = { page.Items.Select(ThingOf) },
            Bookmark = Bookmark.At(page.Seen),
            More = page.More,
        });
    }

    public override Task<GetThingResponse> GetThing(GetThingRequest request, ServerCallContext context)
    {
        var item = office.One(Who(context), Number(request.Thing)) ?? throw Nothing();
        return Task.FromResult(new GetThingResponse { Thing = ThingOf(item) });
    }

    public override async Task<BringThingResponse> BringThing(BringThingRequest request, ServerCallContext context)
    {
        var (caller, number) = (Who(context), Number(request.Thing));
        var order = new Order(request.Ring, request.HasFloor ? request.Floor : null);
        if (Broken(order) is { Count: > 0 } wrong)
            throw No(Code.InvalidArgument, Reason.Wrong, wrong);
        var (first, going) = await office.Bring(caller, number, order.Ring, order.Floor) ?? throw Nothing();
        return new BringThingResponse { Delivery = DeliveryOf(going), First = first };
    }

    public override Task<GetDeliveryResponse> GetDelivery(GetDeliveryRequest request, ServerCallContext context)
    {
        var going = office.Delivery(Who(context), Number(request.Thing)) ?? throw Nothing();
        return Task.FromResult(new GetDeliveryResponse { Delivery = DeliveryOf(going) });
    }

    public override async Task WatchThings(
        WatchThingsRequest request, IServerStreamWriter<WatchThingsResponse> responseStream, ServerCallContext context)
    {
        var caller = Who(context);
        var after = request.HasAfter ? Bookmark.Read(request.After) : 0;
        if (after is null)
            throw No(Code.InvalidArgument, Reason.Wrong, [new("after", "not_ours", "it is not one of ours")]);
        await foreach (var item in office.Watch(caller, after.Value, context.CancellationToken))
            await responseStream.WriteAsync(new() { Thing = ThingOf(item), Bookmark = Bookmark.At(item.Number) });
        throw new RpcException(new(StatusCode.Unavailable, "we close now, please come back with your bookmark"));
    }

    private Caller Who(ServerCallContext context)
    {
        var badge = context.RequestHeaders.GetValue("authorization") ?? "";
        return office.Who(badge.Replace("Bearer ", "")) ?? throw No(Code.Unauthenticated, Reason.Stranger);
    }

    private static int Number(string text) => Door.Number(text) ?? throw Nothing();

    private static RpcException Nothing() => No(Code.NotFound, Reason.Nothing);

    // The same rules as in the first door. Only here, nobody asks them for us.
    private static List<FieldProblem> Broken(object question)
    {
        var results = new List<ValidationResult>();
        Validator.TryValidateObject(question, new ValidationContext(question), results, validateAllProperties: true);
        return [.. results.Select(result =>
        {
            var (field, words) = (result.MemberNames.FirstOrDefault() ?? "", result.ErrorMessage!.Split(": "));
            return new FieldProblem(field.ToLowerInvariant(), words[0], words[^1]);
        })];
    }

    private static RpcException No(Code code, Reason why, params IReadOnlyList<FieldProblem> wrong)
    {
        var info = new ErrorInfo { Domain = "rides.example", Reason = why.Word.Replace('-', '_').ToUpperInvariant() };
        var bad = new BadRequest
        {
            FieldViolations =
            {
                wrong.Select(one => new BadRequest.Types.FieldViolation
                {
                    Field = one.Field, Description = one.Problem, Reason = one.Code.ToUpperInvariant(),
                }),
            },
        };
        var status = new Google.Rpc.Status { Code = (int)code, Message = why.Title, Details = { Any.Pack(info) } };
        if (wrong.Count > 0)
            status.Details.Add(Any.Pack(bad));
        return status.ToRpcException();
    }

    private static string WordOf(Say.Kind kind) =>
        System.Enum.IsDefined(kind) ? kind.ToString().ToLowerInvariant() : "?";

    private static Say.Price PriceOf(int cents) => new() { Amount = (uint)cents, Currency = "EUR" };

    private static Say.Thing ThingOf(Item it) => new()
    {
        Number = $"{it.Number}",
        Kind = System.Enum.Parse<Say.Kind>(it.Kind, ignoreCase: true),
        What = it.What,
        FoundOn = it.FoundOn.ToString("O"),
        Price = PriceOf(it.Cents),
    };

    private static Say.Delivery DeliveryOf(Going it)
    {
        var state = it.Done ? State.OnItsWay : State.Asked;
        var delivery = new Say.Delivery { Thing = $"{it.Number}", State = state, Price = PriceOf(it.Cents) };
        if (it.Ring is not null)
            delivery.Ring = it.Ring;
        if (it.Floor is { } floor) // if nobody has said a floor, we do not say one either
            delivery.Floor = floor;
        return delivery;
    }
}
