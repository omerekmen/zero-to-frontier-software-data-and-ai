// Every no, in the form of RFC 9457, and in our own words.

using System.Reflection;
using System.Text.Json;
using System.Text.RegularExpressions;
using Microsoft.AspNetCore.Http.Metadata;
using Microsoft.AspNetCore.Mvc;

namespace House;

/// <summary>A reason: a number for the envelope, one word for programs, and a sentence for people.</summary>
public sealed record Reason(int Status, string Word, string Title)
{
    public static readonly Reason Unreadable = new(400, "unreadable", "We cannot read your JSON");
    public static readonly Reason Stranger = new(401, "who-are-you", "Please show a badge that we know");
    public static readonly Reason Nothing = new(404, "nothing-here", "There is nothing here, or it is not yours");
    public static readonly Reason NotPossible = new(405, "not-possible", "This is not possible here");
    public static readonly Reason Late = new(408, "too-slow", "Your question takes too long to arrive");
    public static readonly Reason TooLong = new(413, "too-long", "Your question is longer than 4 KiB");
    public static readonly Reason NotJson = new(415, "not-json", "Please send JSON, and say so");
    public static readonly Reason Wrong = new(422, "question-is-wrong", "Something in your question is wrong");

    /// <summary>Writes the answer.</summary>
    public Task Write(HttpContext letter, params IReadOnlyList<FieldProblem> errors)
    {
        letter.Response.StatusCode = Status;
        var problem = new Problem($"https://rides.example/problems/{Word}", Title, Status, errors);
        return letter.Response.WriteAsJsonAsync(problem, options: null, "application/problem+json");
    }

    /// <summary>The same for the paper.</summary>
    public ProducesResponseTypeMetadata Paper => new(Status, typeof(Problem), ["application/problem+json"]);
}

/// <summary>There is nothing here. If it stands in the signature of a handler, it also stands on the paper.</summary>
public sealed class Nothing : IResult, IEndpointMetadataProvider
{
    public static readonly Nothing Here = new();

    public Task ExecuteAsync(HttpContext httpContext) => Reason.Nothing.Write(httpContext);

    public static void PopulateMetadata(MethodInfo method, EndpointBuilder builder) =>
        builder.Metadata.Add(Reason.Nothing.Paper);
}

/// <summary>Whoever asks. Without a badge that we know, nobody comes to the handler.</summary>
public sealed record Badge(Caller Caller) : IEndpointParameterMetadataProvider
{
    public static ValueTask<Badge?> BindAsync(HttpContext letter)
    {
        var field = letter.Request.Headers.Authorization.ToString();
        var badge = field.StartsWith("Bearer ", StringComparison.Ordinal) ? field["Bearer ".Length..] : "";
        var caller = letter.RequestServices.GetRequiredService<Office>().Who(badge);
        return caller is null ? throw new Refused(Reason.Stranger) : ValueTask.FromResult<Badge?>(new Badge(caller));
    }

    public static void PopulateMetadata(ParameterInfo parameter, EndpointBuilder builder) =>
        builder.Metadata.Add(Reason.Stranger.Paper);
}

/// <summary>Somebody inside of the house says no.</summary>
public sealed class Refused(Reason reason, params IReadOnlyList<FieldProblem> errors) : Exception(reason.Title)
{
    public Reason Reason { get; } = reason;
    public IReadOnlyList<FieldProblem> Errors { get; } = errors;
}

/// <summary>The framework finds the mistakes. We only say them in our own words.</summary>
public sealed partial class OurWords : IProblemDetailsService
{
    /// <summary>The rules on our records have found something.</summary>
    public async ValueTask WriteAsync(ProblemDetailsContext context) => await TryWriteAsync(context);

    public async ValueTask<bool> TryWriteAsync(ProblemDetailsContext context)
    {
        if (context.ProblemDetails is not HttpValidationProblemDetails wrong)
            return false;
        var errors = wrong.Errors.SelectMany(field => field.Value, (field, text) =>
        {
            var (code, sentence) = text.Split(": ") is [var word, var rest] ? (word, rest) : ("wrong", text);
            return new FieldProblem(JsonNamingPolicy.SnakeCaseLower.ConvertName(field.Key), code, sentence);
        });
        await Reason.Wrong.Write(context.HttpContext, [.. errors]);
        return true;
    }

    /// <summary>It could not even put the question into our records.</summary>
    public static Refused Of(BadHttpRequestException why) => (why.StatusCode, why.InnerException) switch
    {
        (408, _) => new Refused(Reason.Late),
        (413, _) => new Refused(Reason.TooLong),
        (415, _) => new Refused(Reason.NotJson),
        (_, JsonException { InnerException: JsonException }) => new Refused(Reason.Unreadable),
        (_, JsonException json) => new Refused(Reason.Wrong, Wrong(json)),
        _ when InAddress().Match(why.Message) is { Success: true } found => new Refused(Reason.Wrong, Wrong(found)),
        _ => new Refused(Reason.Unreadable), // there is no letter at all
    };

    // It says more only in a sentence for people. If a new version has other sentences, our tests say so.
    private static FieldProblem Wrong(JsonException why)
    {
        var field = Name().Match(why.Message).Groups[1].Value;
        if (why.Message.Contains("missing required"))
            return new FieldProblem(field, "missing", "we need this field");
        if (why.Message.Contains("could not be mapped"))
            return new FieldProblem(field, "unknown", "nobody here knows this field");
        if (why.Message.Contains("Duplicate property"))
            return new FieldProblem(field, "twice", "it is here twice, and we do not guess");
        field = (why.Path ?? "").TrimStart('$', '.');
        return field == "floor"
            ? new FieldProblem(field, "not_whole", "it has to be a whole number")
            : new FieldProblem(field, "not_text", "it has to be a text");
    }

    private static FieldProblem Wrong(Match found) => found.Groups["type"].Value switch
    {
        "Word" => new("kind", "not_one_of", $"it has to be one of these: {string.Join(", ", Office.Kinds)}"),
        "Mark" => new("after", "not_ours", "this bookmark is not one of ours"),
        _ => new(found.Groups["name"].Value.ToLowerInvariant(), "not_whole", "it has to be a whole number"),
    };

    [GeneratedRegex("parameter \"(?:Nullable<)?(?<type>\\w+)[>?]? (?<name>\\w+)\"")]
    private static partial Regex InAddress();

    [GeneratedRegex("(?:property|including:) '([^']+)'")]
    private static partial Regex Name();
}
