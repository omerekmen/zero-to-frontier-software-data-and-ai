// The office of chapter 6.2, in C#: who may have what, and one piece of work for every wish.

using System.Collections.Concurrent;

namespace House;

/// <summary>Why somebody does not get what he wants: a number for the machine, and words for people.</summary>
public sealed record No(int Status, string Words)
{
    public static readonly No NoJson = new(400, "this is no JSON");
    public static readonly No Stranger = new(401, "who are you?");
    public static readonly No Nothing = new(404, "nothing here");
    public static readonly No Method = new(405, "this is not possible here");
    public static readonly No Late = new(408, "this takes too long");
    public static readonly No TooLong = new(413, "this is too long");
    public static readonly No Kind = new(415, "please send JSON");
    public static readonly No Wrong = new(422, "where shall we ring?");
}

/// <summary>The office, or the door, says no.</summary>
public sealed class Refused(No no) : Exception(no.Words)
{
    public No No { get; } = no;
}

/// <summary>Something on the shelf. Perhaps somebody is already bringing it home.</summary>
public sealed record Lying(int Thing, int Ride, int Day, string What)
{
    public Lazy<Task<string>>? Wish { get; set; }
    public byte[]? Photo { get; set; }
}

/// <summary>Everything that is needed to give an answer.</summary>
public sealed class Office(string folder, int today, TimeSpan bank)
{
    private const int Keep = 90;
    private static readonly TimeSpan Budget = TimeSpan.FromMilliseconds(500);

    private readonly Dictionary<string, (int Guest, int Cents)> accounts = [];
    private readonly Dictionary<int, int> guests = [];
    private readonly ConcurrentDictionary<int, Lying> shelf = [];
    private readonly SemaphoreSlim pen = new(1);
    private readonly Lock tap = new();

    /// <summary>Reads everything that stands in the folder.</summary>
    public Office Open()
    {
        foreach (var line in File.ReadLines(Path.Combine(folder, "accounts.txt")))
        {
            var words = line.Split(' ');
            accounts[words[0]] = (int.Parse(words[1]), 500 + 110 * int.Parse(words[2]) / 1_000);
        }
        foreach (var line in File.ReadLines(Path.Combine(folder, "trips.txt")))
        {
            var words = line.Split(' ');
            guests[int.Parse(words[0])] = int.Parse(words[1]);
        }
        foreach (var line in File.ReadLines(Path.Combine(folder, "day.log")))
        {
            var words = line.Split(' ', 5);
            var (thing, second, third) = (int.Parse(words[1]), int.Parse(words[2]), int.Parse(words[3]));
            if (words[0] == "found")
                shelf[thing] = new Lying(thing, second, third, words[4]);
            else
                shelf[thing].Wish = new(Task.FromResult(Euros(third)));
        }
        return this;
    }

    /// <summary>Everything of this guest that we have found, and what it costs to bring it home.</summary>
    public (List<Lying> Things, string Home) Mine(string badge)
    {
        if (!accounts.TryGetValue(badge, out var account))
            throw new Refused(No.Stranger);
        var things = shelf.Values
            .Where(it => guests.GetValueOrDefault(it.Ride, -1) == account.Guest)
            .Where(it => it.Wish is not null || today - it.Day < Keep)
            .OrderBy(it => it.Thing)
            .ToList();
        return (things, Euros(account.Cents));
    }

    /// <summary>One of her things.</summary>
    public Lying One(string badge, int thing) =>
        Mine(badge).Things.Find(it => it.Thing == thing) ?? throw new Refused(No.Nothing);

    /// <summary>The first tap begins the work, and all others only wait for it.</summary>
    public async Task<(int Status, string What, string Home)> Bring(string badge, int thing)
    {
        var lying = One(badge, thing);
        bool first;
        lock (tap)
        {
            first = lying.Wish is null;
            lying.Wish ??= new(() => Task.Run(() => Work(badge, lying)));
        }
        try
        {
            var home = await lying.Wish.Value.WaitAsync(Budget);
            return (first ? 201 : 200, lying.What, home);
        }
        catch (TimeoutException)
        {
            return (202, lying.What, "");
        }
    }

    /// <summary>Waits until nobody works on a wish any more.</summary>
    public Task Quiet() => Task.WhenAll(shelf.Values.Select(it => it.Wish?.Value).OfType<Task>());

    // Asks the bank and a courier at the same time, and writes it down. Nobody can stop this.
    private async Task<string> Work(string badge, Lying lying)
    {
        var (guest, cents) = accounts[badge];
        await Task.WhenAll(Task.Delay(bank), Task.Delay(90));
        await pen.WaitAsync();
        try
        {
            await using var day = new FileStream(Path.Combine(folder, "day.log"), FileMode.Append);
            await using var writer = new StreamWriter(day);
            await writer.WriteAsync($"bring {lying.Thing} {guest} {cents} {lying.What}\n");
            await writer.FlushAsync();
            day.Flush(flushToDisk: true); // it has not happened before it is on the disk
        }
        finally
        {
            pen.Release();
        }
        return Euros(cents);
    }

    private static string Euros(int cents) => $"{cents / 100}.{cents % 100:00} euros";
}
