// The house opens inside the test, at any free port. Nothing has to be started before.

using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using House;
using Microsoft.AspNetCore.Builder;
using Xunit;

public sealed class HouseTests : IAsyncLifetime
{
    private readonly string folder = Directory.CreateTempSubdirectory("house-").FullName;
    private readonly HttpClient phone = new();
    private WebApplication? house;

    public async ValueTask InitializeAsync()
    {
        await File.WriteAllTextAsync(Path.Combine(folder, "accounts.txt"), "ana-17 1 2000\njoao-04 2 500\n");
        await File.WriteAllTextAsync(Path.Combine(folder, "trips.txt"), "7 1\n8 2\n");
        await File.WriteAllTextAsync(
            Path.Combine(folder, "day.log"),
            "found 3 7 10 black umbrella\nfound 4 8 11 a \"red\" wallet\n");
        var office = new Office(folder, 12, TimeSpan.FromMilliseconds(10)).Open();
        house = Door.Build(office, "http://127.0.0.1:0");
        await house.StartAsync();
        phone.BaseAddress = new Uri(house.Urls.First());
        phone.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", "ana-17");
    }

    public async ValueTask DisposeAsync()
    {
        phone.Dispose();
        if (house is not null)
            await house.DisposeAsync();
        Directory.Delete(folder, recursive: true);
    }

    [Fact]
    public async Task Two_taps_are_one_wish()
    {
        var first = await phone.PostAsJsonAsync("/things/3/bring", new { ring = "Costa", floor = 3 });
        var second = await phone.PostAsJsonAsync("/things/3/bring", new { ring = "Costa", floor = 3 });
        Assert.Equal(HttpStatusCode.Created, first.StatusCode);
        Assert.Equal(HttpStatusCode.OK, second.StatusCode);
        Assert.Equal(new Coming("black umbrella", "7.20 euros"), await first.Content.ReadFromJsonAsync<Coming>());
        Assert.EndsWith("bring 3 1 720 black umbrella\n", await File.ReadAllTextAsync(Path.Combine(folder, "day.log")));
    }

    [Theory]
    [InlineData("""{"floor": 3}""", 422)]
    [InlineData("""{"ring": " "}""", 422)]
    [InlineData("""{"ring": "Costa", "flor": 3}""", 422)]
    [InlineData("""{"ring": "Costa" """, 400)]
    public async Task A_note_has_to_be_right(string note, int status)
    {
        using var body = new StringContent(note, new MediaTypeHeaderValue("application/json"));
        var answer = await phone.PostAsync("/things/3/bring", body);
        Assert.Equal(status, (int)answer.StatusCode);
    }

    [Fact]
    public async Task The_wallet_is_not_hers()
    {
        using var photo = new ByteArrayContent("photo"u8.ToArray());
        Assert.Equal(HttpStatusCode.NotFound, (await phone.PutAsync("/things/4/photo", photo)).StatusCode);
        var things = await phone.GetFromJsonAsync<List<Lost>>("/things");
        Assert.Equal([new Lost(3, "black umbrella", "7.20 euros")], things ?? []);
    }
}
