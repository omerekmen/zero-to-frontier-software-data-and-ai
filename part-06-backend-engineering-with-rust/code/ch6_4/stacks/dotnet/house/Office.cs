// The office and the counter of this chapter, in C#. Nothing here knows JSON or gRPC.

using System.Collections.Concurrent;
using System.Globalization;
using System.Runtime.CompilerServices;

namespace House;

/// <summary>Somebody whose badge we know.</summary>
public sealed record Caller(int Guest, int Cents);

/// <summary>Something that was left in a car.</summary>
public sealed record Item(int Number, string Kind, string What, DateOnly FoundOn, int Cents);

/// <summary>One page of things. Whoever goes on from <c>Seen</c> misses nothing.</summary>
public sealed record Shelfful(List<Item> Items, int Seen, bool More);

/// <summary>Something that is going home, and where we shall ring.</summary>
public sealed record Going(int Number, bool Done, int Cents, string? Ring, int? Floor);

/// <summary>A bookmark. It looks strange on purpose, and the last four signs are a check.</summary>
public static class Bookmark
{
    private const uint Strange = 0x5EABA99, Check = 65_521;

    public static string At(int number)
    {
        var strange = uint.RotateLeft((uint)number, 11) ^ Strange;
        return $"{strange:x8}{strange % Check:x4}";
    }

    /// <summary>The number in one of our bookmarks. Nobody else can make one.</summary>
    public static int? Read(string mark)
    {
        if (mark.Length != 12 || !uint.TryParse(mark[..8], NumberStyles.HexNumber, null, out var strange))
            return null;
        var number = (int)uint.RotateRight(strange ^ Strange, 11);
        return At(number) == mark ? number : null;
    }
}

/// <summary>Everything that is needed to give an answer.</summary>
public sealed class Office(string folder, int today, TimeSpan bank)
{
    public static readonly string[] Kinds = ["umbrella", "wallet", "phone", "keys", "clothes", "other"];

    private const int Keep = 90;
    private static readonly TimeSpan Budget = TimeSpan.FromMilliseconds(500);
    private static readonly HashSet<string> Clothes = ["coat", "glove", "gloves", "hat", "jacket", "scarf"];

    private readonly Dictionary<string, Caller> accounts = [];
    private readonly Dictionary<int, int> guests = [];
    private readonly ConcurrentDictionary<int, Lying> shelf = [];
    private readonly SemaphoreSlim pen = new(1);
    private readonly Lock door = new();
    private TaskCompletionSource bell = new(TaskCreationOptions.RunContinuationsAsynchronously);
    private int whole, last;
    private bool closing;

    /// <summary>Something on the shelf. Perhaps somebody is already bringing it home.</summary>
    private sealed record Lying(int Ride, int Day, string What)
    {
        public Task? Wish { get; set; }
        public (string Ring, int? Floor)? Order { get; set; }
    }

    /// <summary>Reads everything that stands in the folder.</summary>
    public Office Open()
    {
        foreach (var words in Lines("accounts.txt", 3))
            accounts[words[0]] = new Caller(int.Parse(words[1]), 500 + 110 * int.Parse(words[2]) / 1_000);
        foreach (var words in Lines("trips.txt", 2))
            guests[int.Parse(words[0])] = int.Parse(words[1]);
        foreach (var words in Lines("day.log", 5))
        {
            var number = int.Parse(words[1]);
            if (words[0] == "found")
                shelf[number] = new Lying(int.Parse(words[2]), int.Parse(words[3]), words[4]);
            else
                shelf[number].Wish = Task.CompletedTask;
        }
        whole = last = shelf.Keys.DefaultIfEmpty().Max();
        return this;
    }

    private IEnumerable<string[]> Lines(string file, int words) =>
        File.ReadLines(Path.Combine(folder, file)).Select(line => line.Split(' ', words));

    /// <summary>Whose badge is this?</summary>
    public Caller? Who(string badge) => accounts.GetValueOrDefault(badge);

    private Lying? Hers(Caller caller, int number) =>
        shelf.TryGetValue(number, out var it)
        && guests.GetValueOrDefault(it.Ride, -1) == caller.Guest
        && (it.Wish is not null || today - it.Day < Keep)
            ? it
            : null;

    /// <summary>One thing, or nothing.</summary>
    public Item? One(Caller caller, int number)
    {
        if (Hers(caller, number) is not { } it)
            return null;
        var word = it.What.Split(' ')[^1];
        var kind = Clothes.Contains(word) ? "clothes" : Kinds.Contains(word) ? word : "other";
        return new Item(number, kind, it.What, new DateOnly(2026, 11, 30).AddDays(it.Day), caller.Cents);
    }

    /// <summary>What she has left behind, one after the other, and no more than <c>most</c>.</summary>
    public Shelfful Mine(Caller caller, int after, int most, string? kind = null)
    {
        var (items, end) = (new List<Item>(), Volatile.Read(ref whole));
        for (var number = after + 1; number <= end; number++)
        {
            if (One(caller, number) is not { } item || (kind ?? item.Kind) != item.Kind)
                continue;
            if (items.Count == most)
                return new Shelfful(items, items[^1].Number, More: true);
            items.Add(item);
        }
        return new Shelfful(items, Math.Max(after, end), More: false);
    }

    /// <summary>The first wish begins the work, and all others only wait for it.</summary>
    public async Task<(bool First, Going Going)?> Bring(Caller caller, int number, string ring, int? floor)
    {
        if (Hers(caller, number) is not { } it)
            return null;
        bool first;
        lock (door)
        {
            first = it.Wish is null;
            it.Wish ??= Task.Run(() => Work(caller, number, it));
            it.Order = (ring, floor);
        }
        await Task.WhenAny(it.Wish, Task.Delay(Budget)); // this stops waiting, but not the work
        return (first, Delivery(caller, number)!);
    }

    /// <summary>What has become of it?</summary>
    public Going? Delivery(Caller caller, int number) =>
        Hers(caller, number) is { Wish: { } wish } it
            ? new Going(number, wish.IsCompletedSuccessfully, caller.Cents, it.Order?.Ring, it.Order?.Floor)
            : null;

    // Asks the bank and a courier at the same time, and writes it down. Nobody can stop this.
    private async Task Work(Caller caller, int number, Lying it)
    {
        await Task.WhenAll(Task.Delay(bank), Task.Delay(90));
        await Write($"bring {number} {caller.Guest} {caller.Cents} {it.What}");
    }

    /// <summary>Ben has found something. First it is stored, and then everybody hears of it.</summary>
    public async Task Find(int ride, string what)
    {
        var number = Interlocked.Increment(ref last);
        await Write($"found {number} {ride} {today} {what}");
        lock (door)
        {
            shelf[number] = new Lying(ride, today, what);
            while (shelf.ContainsKey(whole + 1))
                whole++;
        }
        Ring();
    }

    /// <summary>First what she has missed, and then everything new, until we close.</summary>
    public async IAsyncEnumerable<Item> Watch(
        Caller caller, int after, [EnumeratorCancellation] CancellationToken gone = default)
    {
        while (!Volatile.Read(ref closing))
        {
            var next = Volatile.Read(ref bell).Task; // first we take the bell, and then we look
            var (items, seen, _) = Mine(caller, after, 20);
            after = seen;
            foreach (var item in items)
                yield return item;
            if (items.Count == 0)
                await next.WaitAsync(gone);
        }
    }

    /// <summary>Whoever listens goes home.</summary>
    public void Close()
    {
        Volatile.Write(ref closing, true);
        Ring();
    }

    // Everybody who listens looks again. For the next news, there is a new bell.
    private void Ring() =>
        Interlocked.Exchange(ref bell, new(TaskCreationOptions.RunContinuationsAsynchronously)).SetResult();

    private async Task Write(string line)
    {
        await pen.WaitAsync();
        try
        {
            await using var day = new FileStream(Path.Combine(folder, "day.log"), FileMode.Append);
            await using var writer = new StreamWriter(day);
            await writer.WriteAsync(line + "\n");
            await writer.FlushAsync();
            day.Flush(flushToDisk: true); // it has not happened before it is on the disk
        }
        finally
        {
            pen.Release();
        }
    }

    /// <summary>Waits until nobody works on a wish any more.</summary>
    public Task Quiet() => Task.WhenAll(shelf.Values.Select(it => it.Wish).OfType<Task>());
}
