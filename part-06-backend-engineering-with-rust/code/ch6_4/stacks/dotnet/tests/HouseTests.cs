// The house opens inside of the test, at two free ports. Nothing has to be started before.

using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Text.Json;
using Grpc.Core;
using Grpc.Net.Client;
using House;
using Microsoft.AspNetCore.Builder;
using Rides.Lost.V1;
using Xunit;

public sealed class HouseTests : IAsyncLifetime
{
    private readonly string folder = Directory.CreateTempSubdirectory("house-").FullName;
    private readonly HttpClient phone = new();
    private WebApplication? house;
    private GrpcChannel? line;

    public async ValueTask InitializeAsync()
    {
        await File.WriteAllTextAsync(Path.Combine(folder, "accounts.txt"), "hotel-harbour 9 3000\nana-17 1 2000\n");
        await File.WriteAllTextAsync(Path.Combine(folder, "trips.txt"), "21 9\n7 1\n");
        await File.WriteAllTextAsync(
            Path.Combine(folder, "day.log"), "found 5 21 11 grey hat\nfound 6 7 11 blue scarf\n");
        house = Door.Build(new Office(folder, 12, TimeSpan.FromMilliseconds(10)).Open(), 0);
        await house.StartAsync();
        var urls = house.Urls.ToArray();
        phone.BaseAddress = new Uri(urls[0]);
        phone.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", "hotel-harbour");
        line = GrpcChannel.ForAddress(urls[1]);
    }

    public async ValueTask DisposeAsync()
    {
        phone.Dispose();
        line?.Dispose();
        if (house is not null)
            await house.DisposeAsync();
        Directory.Delete(folder, recursive: true);
    }

    private Task<HttpResponseMessage> Bring(string letter) =>
        phone.PutAsync("/v1/things/5/delivery", new StringContent(letter, new MediaTypeHeaderValue("application/json")));

    [Fact]
    public async Task Twice_is_the_same_as_once()
    {
        var (first, second) = (await Bring("""{"ring": "Costa"}"""), await Bring("""{"ring": "Costa"}"""));
        Assert.Equal(HttpStatusCode.Created, first.StatusCode);
        Assert.Equal(HttpStatusCode.OK, second.StatusCode);
        Assert.Equal(await first.Content.ReadAsStringAsync(), await second.Content.ReadAsStringAsync());
        Assert.EndsWith("bring 5 9 830 grey hat\n", await File.ReadAllTextAsync(Path.Combine(folder, "day.log")));
    }

    [Theory]
    [InlineData("""{"floor": 3}""", 422, "ring missing")]
    [InlineData("""{"ring": "", "floor": 41}""", 422, "floor too_high, ring too_short")]
    [InlineData("""{"ring": "Costa", "flor": 3}""", 422, "flor unknown")]
    [InlineData("""{"ring": "Costa", "floor": "3"}""", 422, "floor not_whole")]
    [InlineData("""{"ring": "Costa", "floor": 1, "floor": 2}""", 422, "floor twice")]
    [InlineData("""{"ring": 7}""", 422, "ring not_text")]
    [InlineData("""{"ring": "Costa" """, 400, "")]
    public async Task Every_mistake_has_a_name(string letter, int status, string wrong)
    {
        var answer = await Bring(letter);
        Assert.Equal(status, (int)answer.StatusCode);
        var problem = await answer.Content.ReadFromJsonAsync<JsonElement>();
        var errors = problem.GetProperty("errors").EnumerateArray()
            .Select(one => $"{one.GetProperty("field")} {one.GetProperty("code")}").Order();
        Assert.Equal(wrong, string.Join(", ", errors));
    }

    [Fact]
    public async Task Both_doors_know_the_same_office()
    {
        var lost = new LostThings.LostThingsClient(line);
        var badge = new Metadata { { "authorization", "Bearer hotel-harbour" } };
        var wish = new BringThingRequest { Thing = "5", Ring = "Reception", Floor = 0 };
        var answer = await lost.BringThingAsync(wish, badge);
        Assert.True(answer.First && answer.Delivery.HasFloor);
        var there = await phone.GetFromJsonAsync<JsonElement>("/v1/things/5/delivery");
        Assert.Equal(0, there.GetProperty("floor").GetInt32());
        var no = await Assert.ThrowsAsync<RpcException>(async () =>
            await lost.GetThingAsync(new GetThingRequest { Thing = "6" }, badge));
        Assert.Equal(StatusCode.NotFound, no.StatusCode);
    }

    [Theory]
    [InlineData(0)]
    [InlineData(5)]
    [InlineData(1_000_000)]
    public void A_bookmark_comes_back(int number) => Assert.Equal(number, Bookmark.Read(Bookmark.At(number)));
}
