// What comes in, and what goes out. The attributes are the rules, and they also go to the paper.

using System.ComponentModel;
using System.ComponentModel.DataAnnotations;
using System.Diagnostics.CodeAnalysis;
using System.Text.Json;
using System.Text.Json.Serialization;
using Microsoft.AspNetCore.Mvc;

namespace House;

/// <summary>Where shall the courier ring?</summary>
public sealed record Order(
    [property: Description("The name at the bell"), Signs(1, 40)] string Ring,
    [property: Description("The floor. 0 is the ground floor"), Between(-3, 40)] int? Floor = null);

/// <summary>Which things do you want to see?</summary>
public sealed record Search(
    [property: FromQuery(Name = "kind"), Description("Only this kind")] Word? Kind,
    [property: FromQuery(Name = "after"), Description("Do not build this yourself. It is a part of `next`")] Mark? After,
    [property: FromQuery(Name = "limit"), Description("How many on one page? Without it, 20"), Between(1, 100)]
    int? Limit);

/// <summary>In the smallest unit, so 720 are 7.20 euros.</summary>
public sealed record Price(int Amount, string Currency = "EUR");

/// <summary>Something that was left in a car.</summary>
public sealed record Thing(
    string Number,
    [property: Description("One day, there will be more kinds than today")] string Kind,
    string What,
    DateOnly FoundOn,
    Price Price)
{
    public static Thing Of(Item it) => new($"{it.Number}", it.Kind, it.What, it.FoundOn, new Price(it.Cents));
}

/// <summary>One page of things.</summary>
public sealed record Things(IReadOnlyList<Thing> List, string? Next, string News)
{
    [JsonPropertyName("things")]
    public IReadOnlyList<Thing> List { get; init; } = List;
}

/// <summary>Something that is going home.</summary>
public sealed record Delivery(
    string Thing,
    [property: Description("First `asked`, and then `on_its_way`")] string State,
    Price Price,
    string? Ring,
    int? Floor)
{
    public static Delivery Of(Going it) =>
        new($"{it.Number}", it.Done ? "on_its_way" : "asked", new Price(it.Cents), it.Ring, it.Floor);
}

/// <summary>Something is wrong with one field.</summary>
public sealed record FieldProblem(string Field, string Code, string Problem);

/// <summary>It did not work.</summary>
public sealed record Problem(string Type, string Title, int Status, IReadOnlyList<FieldProblem> Errors);

/// <summary>A kind in a question. An `enum` would also take UMBRELLA, and even 3.</summary>
public readonly record struct Word(string Text) : IParsable<Word>
{
    public static bool TryParse([NotNullWhen(true)] string? s, IFormatProvider? provider, out Word result)
    {
        result = new Word(s ?? "");
        return Office.Kinds.Contains(s);
    }

    public static Word Parse(string s, IFormatProvider? provider) =>
        TryParse(s, provider, out var word) ? word : throw new FormatException();
}

/// <summary>A bookmark in a question.</summary>
public readonly record struct Mark(int Number) : IParsable<Mark>
{
    public static bool TryParse([NotNullWhen(true)] string? s, IFormatProvider? provider, out Mark result)
    {
        var number = Bookmark.Read(s ?? "");
        result = new Mark(number ?? 0);
        return number is not null;
    }

    public static Mark Parse(string s, IFormatProvider? provider) =>
        TryParse(s, provider, out var mark) ? mark : throw new FormatException();
}

/// <summary>So many signs. In front of the sentence for people stands our word for programs.</summary>
public sealed class SignsAttribute(int shortest, int longest) : LengthAttribute(shortest, longest)
{
    protected override ValidationResult? IsValid(object? value, ValidationContext context) => value switch
    {
        string text when text.Length < MinimumLength =>
            new($"too_short: it needs at least {MinimumLength} signs", [context.MemberName!]),
        string text when text.Length > MaximumLength =>
            new($"too_long: it can have at most {MaximumLength} signs", [context.MemberName!]),
        _ => ValidationResult.Success,
    };
}

/// <summary>A number between these two.</summary>
public sealed class BetweenAttribute(int lowest, int highest) : RangeAttribute(lowest, highest)
{
    protected override ValidationResult? IsValid(object? value, ValidationContext context) => value switch
    {
        int number when number < (int)Minimum =>
            new($"too_low: it cannot be less than {Minimum}", [context.MemberName!]),
        int number when number > (int)Maximum =>
            new($"too_high: it cannot be more than {Maximum}", [context.MemberName!]),
        _ => ValidationResult.Success,
    };
}

/// <summary>For JSON, 3.0 is a whole number. The reader of .NET does not think so.</summary>
public sealed class Whole : JsonConverter<int>
{
    public override int Read(ref Utf8JsonReader reader, Type type, JsonSerializerOptions options)
    {
        if (reader.TokenType != JsonTokenType.Number)
            throw new JsonException();
        if (reader.TryGetInt32(out var number))
            return number;
        return reader.TryGetDouble(out var half) && double.IsInteger(half) && Math.Abs(half) <= int.MaxValue
            ? (int)half
            : throw new JsonException();
    }

    public override void Write(Utf8JsonWriter writer, int value, JsonSerializerOptions options) =>
        writer.WriteNumberValue(value);
}
