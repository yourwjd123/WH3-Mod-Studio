// Run with node tests/test_vocabulary.js. No DOM, game files or network required.
"use strict";
const assert = require("node:assert/strict");
global.window = {};
require("../vocabulary.js");
const { fields, generate, hidden } = window.DesignWords;

function outputs(options) {
  const result = generate(options);
  assert.equal(result.length, 6);
  for (const text of result) {
    assert.ok(typeof text === "string" && text.trim());
    assert.doesNotMatch(text, /undefined|\[object Object\]|NaN/);
  }
  return result;
}

assert.equal(new Set(fields.map(f => f.id)).size, fields.length);
let count = 0;
for (const field of fields) {
  assert.ok(field.id && field.label && field.group && field.options.length);
  assert.equal(new Set(field.options.map(row => row[0])).size, field.options.length);
  for (const [key, zh, en] of field.options) {
    assert.ok(key && zh && en);
    outputs({values: {[field.id]: field.multi ? [key] : key}});
    count++;
  }
}

const example = {
  title: "银叶弓手", race: "高等精灵", tags: ["infantry", "bow", "shield"],
  labels: {infantry:["步兵","infantry"], bow:["长弓","longbow"]},
  values: {hair:"bald", hairColor:"silver", primaryHex:"#10bc43", secondary:"gold"},
  inherit: ["weapon","quiver","shield"]
};
const [zh, en, cardZh, cardEn, exclusions, brief] = outputs(example);
assert.deepEqual(generate(example), [zh, en, cardZh, cardEn, exclusions, brief]);
assert.match(zh, /高等精灵/);
assert.doesNotMatch(en, /[\u4e00-\u9fff]/);
assert.doesNotMatch(zh, /长弓|银白/);
assert.doesNotMatch(en, /longbow|silver-white/);
assert.match(cardZh, /长弓/);
assert.match(cardEn, /longbow/);
assert.match(exclusions, /盾牌/);
assert.match(exclusions, /quiver/);
assert.match(brief, /未验证/);
assert.match(outputs({...example, inherit:[]})[1], /longbow/);
for (const text of [zh, en, cardZh, cardEn]) assert.match(text, /#10bc43/);
assert.match(en, /gold/);
assert.match(outputs({values:{primaryHex:"#invalid", primary:"blue"}})[0], /宝蓝/);

assert.ok(hidden({hair:"bald"}).includes("hairColor"));
assert.ok(hidden({helmet:"full"}).includes("face"));
for (const body of ["monster","chariot","swarm","artillery","quadruped"]) {
  assert.ok(hidden({}, [body]).includes("pose"));
  const out = outputs({tags:[body], values:{pose:"t"}});
  assert.doesNotMatch(out[1], /[AT]-pose/);
  assert.doesNotMatch(out[5], /[AT] 型站姿/);
}

const reference = outputs({
  template: {id:"test_archer", name:"弓手", design:{facts:{"动画":"test_anim"}}},
  resources: {skeletons:["test_skeleton"], warnings:["检查挂点"]},
  notes: "测试备注"
});
for (const term of ["test_archer","test_anim","test_skeleton","检查挂点"]) {
  assert.ok(reference[5].includes(term));
}
assert.ok(reference.slice(0,4).every(text => text.includes("测试备注")));
console.log("词库测试通过 " + fields.length + " 个字段、" + count + " 个双语选项及 6 种输出");
