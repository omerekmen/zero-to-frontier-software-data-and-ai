// The paper makes itself out of the signatures. Here stands what it cannot know, and where it is wrong.

using System.ComponentModel;
using System.Reflection;
using System.Text.Json.Nodes;
using Microsoft.AspNetCore.OpenApi;
using Microsoft.OpenApi;

namespace House;

public static class Paper
{
    public static void Correct(OpenApiOptions options)
    {
        options.AddDocumentTransformer((paper, _, _) =>
        {
            (paper.Info.Title, paper.Info.Version) = ("Rides, lost and found", "1.0.0");
            return Task.CompletedTask;
        });
        options.AddOperationTransformer((page, context, _) =>
        {
            // It draws the class that we use inside. On the line, there is a text with three rows.
            if (context.Description.ActionDescriptor.EndpointMetadata.OfType<EndpointNameMetadata>()
                .Any(name => name.EndpointName == "watchThings"))
                page.Responses!["200"].Content!["text/event-stream"].Schema =
                    new OpenApiSchema { Type = JsonSchemaType.String, Description = "Events: id, event, data" };
            return Task.CompletedTask;
        });
        options.AddSchemaTransformer((shape, context, _) =>
        {
            var property = context.JsonPropertyInfo;
            var asked = property is null ? context.ParameterDescription?.Type : null;
            var given = asked ?? context.JsonTypeInfo.Type;
            var type = Nullable.GetUnderlyingType(given) ?? given;
            if (type == typeof(int))
                Number(shape, type != given && property is not null, property?.AttributeProvider);
            if (type == typeof(Word) || type == typeof(Mark)) // it draws the inside of our types
                (shape.Type, shape.Properties) = (JsonSchemaType.String, null);
            if (type == typeof(Word))
                shape.Enum = [.. Office.Kinds.Select(kind => (JsonNode)kind)];
            if (type == typeof(Mark))
                shape.Format = "ours"; // nobody else can make such a text
            // We only want exact questions. In our answers, there may be new fields at any time.
            if (type != typeof(Order))
                shape.AdditionalPropertiesAllowed = true;
            return Task.CompletedTask;
        });
    }

    // Our own reader for whole numbers is a hole in the paper: nobody knows any more what it reads.
    private static void Number(OpenApiSchema shape, bool maybe, ICustomAttributeProvider? property)
    {
        shape.Type = maybe ? JsonSchemaType.Integer | JsonSchemaType.Null : JsonSchemaType.Integer;
        foreach (var rule in property?.GetCustomAttributes(inherit: true) ?? [])
        {
            if (rule is BetweenAttribute { Minimum: var lowest, Maximum: var highest })
                (shape.Minimum, shape.Maximum) = ($"{lowest}", $"{highest}");
            if (rule is DescriptionAttribute { Description: var words })
                shape.Description = words;
        }
    }
}
