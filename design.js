"use strict";
function matcher(draft,weights) {
  const counts = new Map(), conditions = Object.keys(draft.criteria).map(key=>{
    const group = weights.get(key);
    counts.set(group,(counts.get(group)||0)+1);
    return {key,group,required:draft.criteria[key]===2};
  });
  for (const rule of conditions) rule.value = rule.group / counts.get(rule.group);
  if (draft.race) conditions.push({key:"race",required:draft.strict,value:5});
  const total = conditions.reduce((sum,r)=>sum+r.value,0);
  return entry=>{
    const hit=[], miss=[], failed=[];
    let score=0;
    for (const rule of conditions) {
      const ok = rule.key==="race" ? entry.races.has(draft.race) : entry.tags.has(rule.key);
      if (ok) { score+=rule.value; hit.push(rule.key); }
      else { miss.push(rule.key); if (rule.required) failed.push(rule.key); }
    }
    return {unit:entry.unit,score:total ? Math.round(100*score/total) : null,hit,miss,failed};
  };
}

function rankedTemplates(indexed,evaluate,q,filtered) {
  const list = [];
  for (const entry of indexed.values()) {
    if (q && !entry.search.includes(q)) continue;
    const result = evaluate(entry);
    if (q || !filtered || (!result.failed.length && result.hit.length)) list.push(result);
  }
  return list.sort((a,b)=> (b.score-a.score) || b.hit.length-a.hit.length || a.unit.id.localeCompare(b.unit.id));
}

if (typeof module !== "undefined") module.exports = {matcher, rankedTemplates};

// The design and the template editor exchange snapshots only on explicit adoption.
function createDesigner({saveBlob, localApi, apply, refreshEditor}) {
  const $ = id => document.getElementById(id);
  const words = window.DesignWords;
  const labels = {
    infantry:["步兵","infantry"], cavalry:["骑兵","cavalry"], chariot:["战车","chariot"],
    monstrous_infantry:["怪兽步兵","monstrous infantry"], monster:["怪兽","monster"],
    artillery:["战争机器","war machine"], swarm:["虫群","swarm"],
    humanoid:["人形","humanoid"], large_humanoid:["大型人形","large humanoid"],
    quadruped:["四足","quadruped"], winged:["有翼","winged"],
    melee:["近战","melee"], ranged:["远程","ranged"], hybrid:["远近兼备","hybrid ranged and melee"],
    magic:["魔法攻击","magical attacks"], fire:["火焰攻击","flaming attacks"], ap:["破甲","armour piercing"],
    anti_large:["反大型","anti-large"], anti_infantry:["反步兵","anti-infantry"], charge:["冲锋","charge"],
    flying:["飞行","flying"], siege:["攻城","siege"],
    sword:["单手剑","one-handed sword"], greatsword:["双手剑","greatsword"], dual:["双持","dual wielding"],
    spear:["矛 / 枪","spear or lance"], halberd:["戟","halberd"], axe:["斧","axe"], hammer:["锤","hammer"],
    claw:["爪牙 / 徒手","claws, fangs or fists"], bow:["弓","bow"], crossbow:["弩","crossbow"],
    gun:["火枪","firearm"], pistol:["手枪","pistol"], javelin:["标枪","javelin"],
    throwing_axe:["投斧","throwing axe"], magic_missile:["魔法投射","magic projectile"],
    cannon:["火炮","cannon"], catapult:["投石机","catapult"], shield:["持盾","shield"],
    heavy_armour:["重甲","heavy armour"], frontline:["前线坚守","front line defence"],
    assault:["突击","assault"], skirmish:["游击","skirmishing"], support:["支援","support"], elite:["精锐","elite"]
  };
  const rows = [
    ["兵种类别",30,"infantry cavalry chariot monstrous_infantry monster artillery swarm"],
    ["身体结构",30,"humanoid large_humanoid quadruped winged"],
    ["作战方式",20,"melee ranged hybrid flying siege magic fire ap anti_large anti_infantry charge"],
    ["近战武器",25,"sword greatsword dual spear halberd axe hammer claw"],
    ["远程武器",25,"bow crossbow gun pistol javelin throwing_axe magic_missile cannon catapult"],
    ["防护装备",15,"shield heavy_armour"],
    ["战术定位",5,"frontline assault skirmish support elite"]
  ];
  const weights = new Map(), buttons = new Map(), controls = new Map(), sections = new Map();
  // Categories sharing a weight share one budget. Race is scored separately.
  const exclusive = [rows[0][2].split(" "),["humanoid","large_humanoid","quadruped"]];
  const presets = [
    ["剑盾步兵","infantry humanoid melee sword shield frontline","M12 2 21 6v6q-1 6-9 10-8-4-9-10V6Z M12 5v13 M7 10h10"],
    ["双手重步兵","infantry humanoid melee greatsword heavy_armour assault","M3 3l5 1 11 12-3 3L4 8Z M12 20l8-8 M18 18l4 4 M3 20l5-5"],
    ["弓箭手","infantry humanoid ranged bow","M3 21Q1 2 21 3L3 21ZM3 3l18 18m-5-1 5 1-1-5"],
    ["远近兼备","infantry humanoid hybrid sword bow","M3 3l4 1 10 12-2 2L4 7Z M12 19l7-7 M17 17l4 4 M3 21 21 3m-6 1 6-1-1 6"],
    ["冲锋骑兵","cavalry melee spear charge","M5 21q0-7 4-9l-5 2-2-3 8-7V1l5 3q7 5 6 17ZM8 8h1m6-4 2-2m0 15q-2-6-3-7"],
    ["飞行怪兽","monster flying winged claw","M12 21Q9 11 2 11V3q8 1 10 9 2-8 10-9v8q-7 0-10 10ZM2 7q6 1 8 6m12-6q-6 1-8 6"]
  ];
  const parts = {weapon:"手持武器",shield:"盾牌",quiver:"箭袋",mount:"坐骑",wings:"翅膀",cape:"披风"};
  const formats = ["模型 · 中文","模型 · EN","兵牌 · 中文","兵牌 · EN","排除项 · 双语","技术说明"];
  const tabs = ["position","appearance","text"];
  const fresh = () => ({title:"",criteria:{},race:"",strict:false,raceName:"",values:{},
    inherit:["weapon","shield","quiver","mount"],notes:"",reference:"",overrides:formats.map(()=>null)});
  let draft = fresh(), baseline = JSON.stringify(draft), current = 0, format = 0;
  let catalog, indexed = new Map(), cache = new Map(), limit = 5;
  const reference = () => indexed.get(draft.reference)?.unit;
  const tags = () => Object.keys(draft.criteria);
  const names = keys => keys.map(k=>labels[k]?.[0] || draft.raceName || draft.race).join("、");
  const dirty = () => JSON.stringify(draft) !== baseline;
  const canReplace = () => !dirty() || confirm("当前设计尚未保存。确定放弃这份改动吗？");
  const notice = text => { $("notice").textContent = text; };
  const error = msg => { if (!$("designer").hidden) notice(msg); };
  const stem = () => draft.title.trim().replace(/[\\/:*?"<>|\x00-\x1f]/g,"_").slice(0,60) || "兵种设计";
  function el(tag, text="", cls="") {
    const node = document.createElement(tag);
    node.textContent = text;
    if (cls) node.className = cls;
    return node;
  }
  function btn(label, click, cls="") {
    const node = el("button",label,cls);
    node.onclick = click;
    return node;
  }
  function pressed(node, state) { node.setAttribute("aria-pressed",String(state)); }
  function toggle(arr,key) { return arr.includes(key) ? arr.filter(k=>k!==key) : [...arr,key]; }

  // Whitelist data read from local project files. Never execute embedded markup.
  function validate(raw) {
    const check = ok => { if (!ok) throw new Error("设计数据无效，或选项与本版不兼容。"); };
    const object = v => v && typeof v === "object" && !Array.isArray(v);
    const out = fresh();
    check(object(raw) && object(raw.criteria) && object(raw.values) && typeof raw.strict === "boolean");
    for (const [key,len] of Object.entries({title:120,notes:2000,race:512,raceName:512,reference:512})) {
      check(typeof raw[key] === "string" && raw[key].length<=len);
      out[key] = raw[key];
    }
    out.strict = !!out.race && raw.strict;
    for (const [key,value] of Object.entries(raw.criteria)) {
      check(Object.hasOwn(labels,key) && [1,2].includes(value));
      out.criteria[key] = value;
    }
    for (const group of exclusive) check(group.filter(k=>out.criteria[k]).length <= 1);
    const validList = (arr,ids) => Array.isArray(arr) && arr.length<=ids.length &&
      new Set(arr).size===arr.length && arr.every(x=>ids.includes(x));
    for (const [id,value] of Object.entries(raw.values)) {
      if (["primaryHex","secondaryHex"].includes(id)) check(typeof value==="string" && /^#[0-9a-f]{6}$/i.test(value));
      else {
        const field = words.fields.find(f=>f.id===id);
        check(field);
        const ids = field.options.map(o=>o[0]);
        check(field.multi ? validList(value,ids) : ids.includes(value));
      }
      out.values[id] = value;
    }
    check(validList(raw.inherit,Object.keys(parts)));
    out.inherit = raw.inherit;
    check(Array.isArray(raw.overrides) && raw.overrides.length===formats.length &&
      raw.overrides.every(v=>v===null || (typeof v==="string" && v.length<=16000)));
    out.overrides = raw.overrides;
    return structuredClone(out);
  }
  function switchStage(designing) {
    $("designer").hidden = $("design-footer").hidden = !designing;
    $("unit-workspace").hidden = $("editor-footer").hidden = designing;
    pressed($("stage-design"),designing);
    pressed($("stage-editor"),!designing);
    if (!designing) refreshEditor();
  }
  function showTab(i) {
    current = i;
    document.querySelectorAll("[data-design-page]").forEach((b,j)=>{
      pressed(b,i===j);
      $(b.dataset.designPage).hidden = i!==j;
    });
    $("next-section").textContent = ["设计外观 →","生成描述 →","返回定位"][i];
    $("draft").scrollTop = 0;
    if (i===2) renderText();
    if (window.matchMedia("(max-width:730px)").matches && !$("designer").hidden && $("draft").getBoundingClientRect().top<0)
      $("draft").scrollIntoView({block:"start"});
  }
  function openDesign(value,fromFull=false) {
    const next = validate(value);
    if (!fromFull && !canReplace()) return;
    draft = next;
    baseline = JSON.stringify(next);
    $("design-title").value = draft.title;
    $("design-notes").value = draft.notes;
    $("reference-search").value = "";
    format = 0;
    fillRaces();
    showTab(0);
    refresh();
    if (!fromFull) switchStage(true);
  }
  function review(value) {
    if (JSON.stringify(value)!==JSON.stringify(draft)) {
      if (!canReplace()) return;
      openDesign(value,true);
    }
    switchStage(true);
    showTab(2);
  }
  function markSaved(value) {
    if (JSON.stringify(value)===JSON.stringify(draft)) baseline = JSON.stringify(draft);
    status();
  }
  function status() {
    $("design-status").textContent = (dirty() ? "设计有改动" : "兵种设计") + "  ·  " +
      (reference() ? "已选模板" : catalog ? "请选择参考兵种" : "离线设计");
  }
  function clearRole() {
    draft.criteria = {};
    draft.race = draft.raceName = "";
    draft.strict = false;
    $("reference-search").value = "";
  }
  function buildCriteria() {
    for (const [name,keys,path] of presets) {
      const button = btn("",()=>{
        clearRole();
        for (const key of keys.split(" ")) draft.criteria[key] = 1;
        showTab(0);
        refresh();
      });
      button.innerHTML = '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="'+path+'"/></svg>';
      button.append(name,el("small","›"));
      $("presets").append(button);
    }
    for (const [name,weight,keys] of rows) {
      const line = el("div"), group = el("div","","chips");
      line.append(el("h3",name),group);
      $("criteria").append(line);
      for (const key of keys.split(" ")) {
        weights.set(key,weight);
        const button = btn(labels[key][0],()=>{
          const next = ((draft.criteria[key] || 0)+1)%3;
          for (const group of exclusive) if (group.includes(key)) for (const k of group) delete draft.criteria[k];
          if (next) draft.criteria[key] = next;
          else delete draft.criteria[key];
          refresh();
        });
        button.dataset.tag = key;
        buttons.set(key,button);
        group.append(button);
      }
    }
  }
  function fillRaces() {
    const list = catalog?.races || [];
    const options = list.map(r=>new Option(r.name || r.id,r.id));
    if (draft.race && !list.some(r=>r.id===draft.race))
      options.push(new Option((draft.raceName || draft.race)+"（待核对）",draft.race));
    $("race-pref").replaceChildren(new Option(catalog || draft.race ? "不限" : "读取原版后可选",""),...options);
    $("race-pref").disabled = !options.length;
  }
  function buildAppearance() {
    let group, section, grid;
    for (const field of words.fields) {
      const {group:name,id,label,multi,options} = field;
      if (name!==group) {
        group = name;
        section = el("section");
        sections.set(section,[]);
        section.append(el("h3",name));
        $("looks").append(section);
        grid = null;
      }
      const box = el("div");
      sections.get(section).push(box);
      let sync;
      if (multi) {
        grid = null;
        section.append(box);
        const chips = el("div","","chips");
        box.append(el("p",label,"hint"),chips);
        for (const [key,zh] of options) chips.append(btn(zh,()=>{
          const list = toggle(draft.values[id] || [],key);
          if (list.length) draft.values[id]=list;
          else delete draft.values[id];
          changed();
        }));
        sync = ()=>Array.from(chips.children).forEach((b,i)=>pressed(b,!!draft.values[id]?.includes(options[i][0])));
      } else {
        if (!grid) {
          grid = el("div","","pair");
          section.append(grid);
        }
        grid.append(box);
        const select = el("select"), line = el("label",label,"field");
        select.id = "look-"+id;
        select.append(new Option("不指定",""),...options.map(([key,zh])=>new Option(zh,key)));
        line.append(select);
        box.append(line);
        const custom = ["primary","secondary"].includes(id);
        const hex = id+"Hex", picker = el("input"), hue = el("label","","custom-hue");
        if (custom) {
          picker.type = "color";
          select.append(new Option("自选颜色","custom"));
          hue.append(picker,"自选"+label);
          box.append(hue);
          picker.oninput = ()=>{draft.values[hex]=picker.value; changed();};
        }
        select.onchange = ()=>{
          if (custom) delete draft.values[hex];
          delete draft.values[id];
          if (select.value==="custom" && custom) draft.values[hex] = picker.value;
          else if (select.value) draft.values[id] = select.value;
          changed();
        };
        sync = ()=>{
          select.value = draft.values[hex] ? "custom" : draft.values[id] || "";
          hue.hidden = !draft.values[hex];
          if (draft.values[hex]) picker.value = draft.values[hex];
        };
      }
      controls.set(id,{box,sync});
    }
    for (const [key,name] of Object.entries(parts)) {
      const b = btn(name,()=>{draft.inherit=toggle(draft.inherit,key); changed();});
      b.dataset.part = key;
      $("inherit").append(b);
    }
    formats.forEach((name,i)=>$("formats").append(btn(name,()=>{format=i;renderText();})));
  }
  function syncLooks() {
    const body = tags().some(t=>exclusive.some(group=>group.includes(t))) ? tags() :
      tags().concat(reference()?.design.tags || []);
    const hidden = words.hidden(draft.values, body);
    for (const [key,{box,sync}] of controls) { box.hidden = hidden.includes(key); sync(); }
    for (const [section,items] of sections) section.hidden = items.every(x=>x.hidden);
    for (const b of $("inherit").children) pressed(b,draft.inherit.includes(b.dataset.part));
  }
  function describe() {
    const generated = words.generate({values:draft.values,tags:tags(),labels,title:draft.title,
      notes:draft.notes,inherit:draft.inherit,template:reference(),race:draft.raceName,
      resources:cache.get(draft.reference)?.data});
    return generated.map((text,i)=>draft.overrides[i] ?? text);
  }
  function renderText(editing=false) {
    if (!editing) $("prompt").value = describe()[format];
    Array.from($("formats").children).forEach((button,i)=>{
      pressed(button,format===i);
      button.textContent = formats[i]+(draft.overrides[i]===null ? "" : " ✎");
    });
    const auto = draft.overrides[format]===null;
    $("restore-auto").disabled = auto;
    $("text-state").textContent = auto ? "随设计自动更新。编辑后本项将保留手写内容。" :
      "已手动编辑，后续调整不会覆盖本项。恢复自动生成会清除本项手写内容。";
  }
  function changed() {
    status();
    syncLooks();
    syncSummary();
    if (current===2) renderText();
    notice(reference() ? "采用模板后可编辑属性、兵牌和招募。设计改动需再次采用才能同步。" :
      "可先保存设计，也可直接进入顶部的「兵种设定」。");
  }
  function syncSummary() {
    const chosen = tags(), required = chosen.filter(k=>draft.criteria[k]===2);
    const summary = $("design-summary");
    summary.replaceChildren(el("strong",chosen.length || draft.race ? "已选定位" : "尚未选择定位"));
    if (required.length || draft.strict) summary.append(el("div","必须 · "+names(required.concat(draft.strict?["race"]:[]))));
    const prefs = chosen.filter(k=>draft.criteria[k]===1);
    if (draft.race && !draft.strict) prefs.push("race");
    if (prefs.length) summary.append(el("div","优先 · "+names(prefs)));
    const visibleCount = Object.keys(draft.values).filter(k=>!controls.get(k)?.box.hidden).length;
    summary.append(el("div","外观 "+visibleCount+" 项 · 手写 "+draft.overrides.filter(t=>t!==null).length+" 项","hint"));
  }
  const matches = () => matcher(draft,weights);
  function conflicts(evaluate) {
    const issues = [], has = key=>!!draft.criteria[key];
    if (has("shield") && (has("dual") || has("greatsword"))) issues.push("持盾与双手持械可能冲突，请确认切换动作。");
    if (has("quadruped") && has("infantry")) issues.push("四足与步兵组合较少见，请核对身体结构。");
    if (has("artillery") && (has("humanoid") || has("large_humanoid"))) issues.push("战争机器与操作员需要分别核对。");
    if (draft.reference && catalog && !reference()) issues.push("当前原版库未找到已选模板，请重新选择。");
    if (reference()) {
      const result = evaluate(indexed.get(draft.reference));
      if (result.failed.length) issues.push("所选模板未满足必须条件 · "+names(result.failed));
      else if (result.miss.length) issues.push("所选模板未确认 · "+names(result.miss));
    }
    $("conflicts").hidden = !issues.length;
    $("conflicts").textContent = issues.join(" ");
  }
  function renderResults() {
    const evaluate = matches();
    conflicts(evaluate);
    if (!catalog) return;
    const q = $("reference-search").value.trim().toLowerCase();
    const filtered = !!(draft.race || tags().length);
    const list = rankedTemplates(indexed,evaluate,q,filtered);
    let caption = q ? "手动搜索 · 不限条件" : filtered ? "按匹配度推荐" : "可选模板 · 选择定位后按匹配度推荐";
    $("rank-caption").textContent = list.length ? caption+" · "+list.length+" 个" :
      !indexed.size ? "当前没有具备外观记录的普通兵种，请检查数据读取报告。" :
      q ? "未找到兵种，请检查名称或 ID。" : "暂无匹配。可将部分必须条件改为优先，或直接搜索。";
    $("results").replaceChildren();
    $("more-results").hidden = list.length<=limit;
    list.slice(0,limit).forEach(({unit,score,hit,miss},i)=>{
      const article = el("article","","result"), head = el("header"), body = el("div");
      const portrait = el("div","","portrait"), image = el("img");
      image.alt = "";
      image.loading = "lazy";
      image.onerror = ()=>{portrait.textContent=String(i+1).padStart(2,"0");};
      image.src = "/api/card?"+new URLSearchParams({token:catalog.token,unit:unit.id,faction:""});
      portrait.append(image);
      body.append(el("strong",unit.name || unit.id));
      if (unit.name) body.append(el("small",unit.id));
      body.append(el("span",score===null ? "可选原版模板" : "条件匹配 "+score+"%","score"));
      head.append(portrait,body);
      article.append(head);
      if (hit.length) article.append(el("p","符合 · "+names(hit),"hint"));
      if (miss.length) article.append(el("p","未确认 · "+names(miss),"hint"));
      if (!filtered) article.append(el("p",names(unit.design.tags) || "暂无分类信息","hint"));
      const actions = el("div","","d-row");
      const pick = btn("选为参考",()=>choose(unit.id),"pick");
      if (unit.id===draft.reference) { pick.textContent="已选择"; pick.disabled=true; }
      actions.append(btn("资源详情",()=>inspect(unit)),pick);
      article.append(actions);
      $("results").append(article);
    });
  }
  function choose(id) {
    draft.reference = id;
    refresh();
    $("chosen-reference").closest(".panel").scrollTop = 0;
  }
  // Keep resource requests local to the catalog generation that created them.
  function resources(unit) {
    let item = cache.get(unit.id);
    if (!item) {
      item = {};
      cache.set(unit.id,item);
      item.pending = localApi("reference",{token:catalog.token,unit:unit.id})
        .catch(err=>({lines:[],warnings:["资源信息读取失败 · "+err.message]}))
        .then(data=>{
          item.data = data;
          if (cache.get(unit.id)===item && draft.reference===unit.id && current===2 && draft.overrides[format]===null) renderText();
          return data;
        });
    }
    return item.pending;
  }
  function infoLines(unit,res) {
    return [unit.id, "定位 · "+(names(unit.design.tags) || "未分类"),
      ...Object.entries(unit.design.facts).map(([k,v])=>k+" · "+v),
      ...res.lines,...res.warnings.map(w=>"待核对 · "+w)];
  }
  async function inspect(unit) {
    const modal=$("ref-dialog"), body=$("ref-body"), details=el("dl"), more=el("div");
    $("ref-heading").textContent=unit.name || unit.id;
    const facts = {"原版 ID":unit.id,"定位推断":names(unit.design.tags) || "未分类",...unit.design.facts};
    for (const [key,value] of Object.entries(facts)) details.append(el("dt",key),el("dd",value));
    more.textContent="正在查找原版网格…";
    body.replaceChildren(details,el("h3","外观与动作资源"),more);
    $("ref-use").onclick=()=>{modal.close();choose(unit.id);};
    modal.showModal();
    modal.scrollTop=0;
    const res = await resources(unit);
    more.replaceChildren(...res.lines.map(line=>el("p",line,"hint")),
      ...res.warnings.map(line=>el("p",line,"hint error")));
  }
  function refresh() {
    for (const [key,b] of buttons) {
      const level = draft.criteria[key] || 0;
      b.dataset.level = String(level);
      pressed(b,level===1 ? "mixed" : level===2);
      b.title = labels[key][0]+" · "+["不限","优先","必须"][level]+"，点击改为"+["优先","必须","不限"][level];
    }
    Array.from($("presets").children).forEach((b,i)=>{
      const keys=presets[i][1].split(" ");
      pressed(b,!draft.race && keys.length===tags().length && keys.every(k=>draft.criteria[k]===1));
    });
    $("race-pref").value=draft.race;
    $("race-strict").hidden=!draft.race;
    $("race-strict").textContent=draft.strict ? "◆ 必须" : "✓ 优先";
    $("race-strict").title="点击切换种族的优先或必须条件";
    const unit=reference(), chosen=$("chosen-reference");
    chosen.replaceChildren();
    if (draft.reference) {
      chosen.append(el("b",unit?.name || draft.reference),el("p",unit?"已选参考 · 不随条件自动更换":catalog?"当前原版库中不可用":"等待读取并核对原版","hint"),
        btn("移除参考",()=>choose(""),"link"));
    }
    if (unit) resources(unit);
    $("inspect-reference").hidden = $("apply-design").disabled = !unit;
    $("apply-design").title = unit ? "将当前设计带入兵种设定" : "读取游戏数据并选定参考兵种后可用";
    limit=5;
    renderResults();
    changed();
  }
  function loadCatalog(data) {
    catalog=data;
    cache=new Map();
    indexed=new Map();
    const races = new Map(data.factions.map(f=>[f.id,f.race]));
    for (const unit of data.units) if (unit.design?.hasVariant && !unit.character && !unit.lord) {
      indexed.set(unit.id,{unit,tags:new Set(unit.design.tags),
        races:new Set(unit.factions.map(f=>races.get(f))),
        search:((unit.name||"")+" "+unit.id+" "+unit.land).toLowerCase()});
    }
    $("ranked").hidden = $("design-report").hidden = false;
    $("no-game").hidden = true;
    fillRaces();
    refresh();
  }
  function downloadText(lines,file) {
    saveBlob(new Blob(["\uFEFF"+lines.join("\n").replace(/\r?\n/g,"\r\n")],{type:"text/plain;charset=utf-8"}),file);
  }
  $("design-report").onclick = async ()=>{
    const data=catalog, unit=reference();
    const required=tags().filter(t=>draft.criteria[t]===2), preferred=tags().filter(t=>draft.criteria[t]===1);
    if (draft.race) (draft.strict ? required : preferred).push("race");
    const ranked = required.length || preferred.length ?
      rankedTemplates(indexed,matches(),"",true).slice(0,5).map(r=>r.unit.id+" · "+r.score+"% · "+names(r.hit)) : [];
    const lines=["战锤 3 自定义兵种工作台 · 原版资源分析",new Date().toISOString(),
      "必须 · "+(names(required)||"无"),"优先 · "+(names(preferred)||"无"),
      "按条件推荐（前五项）",...(ranked.length ? ranked : ["无"]),"",...data.designReport,
      "读取警告 "+data.warnings.length+" 项",...data.warnings];
    if (unit) lines.push("","所选模板 · "+(unit.name||unit.id),...infoLines(unit,await resources(unit)));
    downloadText(lines,"WH3-资源分析.txt");
  };
  $("export-all").onclick = async ()=>{
    const unit=reference();
    if (unit) await resources(unit);
    if (unit!==reference()) return notice("模板已更换，请重新导出。");
    downloadText(describe().map((t,i)=>"【"+formats[i]+"】\n"+t+"\n"),stem()+"-制作说明.txt");
  };
  $("copy-text").onclick = async ()=>{
    const input=$("prompt");
    try {
      await navigator.clipboard.writeText(input.value);
      notice("已复制当前描述。");
    } catch {
      input.focus();
      input.select();
      notice(document.execCommand("copy") ? "已复制当前描述。" : "已选中内容，请按 Ctrl+C 复制。");
    }
  };
  $("prompt").oninput=()=>{
    draft.overrides[format]=$("prompt").value;
    status();
    renderText(true);
    syncSummary();
  };
  $("restore-auto").onclick=()=>{draft.overrides[format]=null;changed();};
  $("design-title").oninput=()=>{draft.title=$("design-title").value;changed();};
  $("design-notes").oninput=()=>{draft.notes=$("design-notes").value;changed();};
  $("race-pref").onchange=()=>{
    draft.race=$("race-pref").value;
    draft.raceName=draft.race ? $("race-pref").selectedOptions[0].text : "";
    draft.strict=false;
    refresh();
  };
  $("race-strict").onclick=()=>{draft.strict=!draft.strict;refresh();};
  $("reference-search").oninput=()=>{limit=5;renderResults();};
  $("more-results").onclick=()=>{limit+=10;renderResults();};
  $("ref-close").onclick=()=>$("ref-dialog").close();
  $("new-design").onclick=()=>openDesign(fresh());
  $("clear-role").onclick=()=>{clearRole();refresh();};
  $("design-open").onclick=()=>$("project-file").click();
  $("design-save").onclick=()=>{
    saveBlob(new Blob([JSON.stringify({type:"wh3-design",version:1,design:draft},null,2)],{type:"application/json"}),stem()+".wh3design.json");
    markSaved(draft);
    notice("已请求下载设计文件。兵种属性和招募设置请在第 3 步保存工程。");
  };
  $("apply-design").onclick=()=>{
    if (!reference()) return;
    const failed=matches()(indexed.get(draft.reference)).failed;
    if (failed.length && !confirm("所选模板未满足必须条件（"+names(failed)+"），仍采用此模板吗？")) return;
    if (apply(structuredClone(draft))) {
      markSaved(draft);
      switchStage(false);
    }
  };
  $("setup-shortcut").onclick=()=>{
    $("game-panel").hidden=false;
    $("game-path").focus();
  };
  $("stage-design").onclick=()=>switchStage(true);
  $("stage-editor").onclick=()=>switchStage(false);
  $("next-section").onclick=()=>showTab((current+1)%tabs.length);
  document.querySelectorAll("[data-design-page]").forEach((b,i)=>{b.onclick=()=>showTab(i);});
  buildCriteria();
  buildAppearance();
  fillRaces();
  showTab(0);
  refresh();
  return {error,validate,openDesign,switchStage,canReplace,review,markSaved,dirty,loadCatalog};
}
