"use strict";
// Run with node tests/test_ranking.js. The desktop app itself does not need Node.
const assert = require("node:assert/strict");
const {matcher,rankedTemplates} = require("../design.js");
const weights = new Map([["infantry",30],["humanoid",30],["bow",25],["ranged",20],["shield",15]]);
const indexed = new Map();
function add(id,tags,race) {
  indexed.set(id,{unit:{id},tags:new Set(tags.split(" ")),races:new Set([race]),search:id});
}
add("guard","infantry humanoid shield","a");
add("mounted","bow ranged","b");
add("archers","infantry humanoid bow ranged","b");
add("unknown","","a");
const make = (criteria,race="",strict=false) => matcher({criteria,race,strict},weights);
const match = make({infantry:1,humanoid:1,bow:2,ranged:1});
const rank = (m,q="")=>rankedTemplates(indexed,m,q,true).map(r=>r.unit.id);
assert.deepEqual(rank(match),["archers","mounted"]);
assert.equal(match(indexed.get("archers")).score,100);
assert.equal(match(indexed.get("mounted")).score,60);
assert.deepEqual(match(indexed.get("guard")).failed,["bow"]);
assert.deepEqual(rank(match,"guard"),["guard"]);
assert.deepEqual(rank(make({bow:2},"a",true)),[]);
assert.deepEqual(rank(make({bow:2},"a",false)),["archers","mounted"]);
assert.deepEqual(rank(make({bow:2,shield:2})),[]);
assert.deepEqual(rank(make({shield:1})),["guard"]);
assert.equal(rankedTemplates(indexed,make({}),"",false).length,4);
console.log("推荐测试通过，覆盖权重分配、必须条件、种族、无匹配和手动搜索");
