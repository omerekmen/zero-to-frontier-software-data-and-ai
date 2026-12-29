// The folders of the lost things in MongoDB. `folders.py mongo` has put them there.

// Everything about one thing comes in one piece.
print(JSON.stringify(db.things.findOne({ _id: 33012 })));

// Phones in a cork case with a cat on the back. Without a list, somebody has to open every folder.
const phones = { kind: "phone", "marks.cover": "cork", "marks.sticker": "cat" };
const costs = () => {
  const { nReturned, totalDocsExamined } = db.things.find(phones).explain("executionStats").executionStats;
  print(`${nReturned} phones, and for this ${totalDocsExamined} folders were opened`);
};
costs();
db.things.createIndex({ "marks.sticker": 1, "marks.cover": 1 }, { partialFilterExpression: { kind: "phone" } });
costs();

// The new app of the drivers says "case" instead of "cover". Nobody complains.
const december = 36791; // the first thing of this month
db.things.updateMany({ _id: { $gte: december } }, { $rename: { "marks.cover": "marks.case" } });
print(`phones in a cork case: ${db.things.countDocuments({ "marks.cover": "cork" })}`);

// Unless somebody writes down what a folder may look like.
db.runCommand({
  collMod: "things",
  validator: { $jsonSchema: { properties: { marks: { properties: { cover: { enum: ["cork", "rubber"] } },
    not: { required: ["case"] } } } } },
});
const refused = (told) => {
  try {
    told();
  } catch (no) {
    print(no.message);
  }
};
refused(() => db.things.insertOne({ kind: "phone", colour: "red", marks: { case: "cork" } }));

// A folder that never stops growing is full one day.
db.talk.insertOne({ _id: 1, said: [] });
const megabyte = "x".repeat(1024 * 1024);
let pieces = 0;
refused(() => {
  for (;;) {
    db.talk.updateOne({ _id: 1 }, { $push: { said: megabyte } });
    pieces += 1;
  }
});
print(`${pieces} pieces of one megabyte are in the folder`);
