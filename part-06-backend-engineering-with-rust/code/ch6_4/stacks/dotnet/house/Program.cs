// The house with ASP.NET Core.
//
//     house server FOLDER PORT DAY [BANK]

using House;

if (args is not ["server", var folder, var port, var day, .. var more])
    throw new ArgumentException("server FOLDER PORT DAY [BANK]");
var bank = TimeSpan.FromMilliseconds(more.Length > 0 ? int.Parse(more[0]) : 250);
var office = new Office(folder, int.Parse(day), bank).Open();
var lax = Environment.GetEnvironmentVariable("LAX") is not null;

var house = Door.Build(office, int.Parse(port), lax);
await house.StartAsync();
var urls = house.Urls.ToArray();
Console.WriteLine($"gRPC at {new Uri(urls[1]).Authority}");
Console.WriteLine($"open at {new Uri(urls[0]).Authority}");
_ = Task.Run(async () => // Ben calls, and somebody types it in
{
    while (Console.ReadLine() is { } line)
        await office.Find(int.Parse(line.Split(' ', 2)[0]), line.Split(' ', 2)[1]);
});
await house.WaitForShutdownAsync();
await office.Quiet();
Console.WriteLine("everybody has gone home");
