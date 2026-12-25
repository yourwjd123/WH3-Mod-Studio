// Local bilingual glossary. Stable IDs are stored in projects. Keep each label
// usable both as a field choice and as a phrase in the generated brief.
(() => {
  "use strict";

  const fields = [];
  function field(group, id, label, options, multi = false) {
    fields.push({ group, id, label, options, multi });
  }
  const shape = "种族与体型", head = "头部与发型", kit = "服装与装备";
  const detail = "配色与细节", output = "建模与兵牌";
  field(shape, "species", "种族或物种", [
    ["human","人类","human"], ["high_elf","高等精灵","High Elf"],
    ["wood_elf","木精灵","Wood Elf"], ["dark_elf","黑暗精灵","Dark Elf"],
    ["dwarf","矮人","dwarf"], ["orc","兽人","orc"], ["goblin","地精","goblin"],
    ["ogre","食人魔","ogre"], ["troll","巨魔","troll"], ["giant","巨人","giant"],
    ["beastman","野兽人","beastman"], ["skaven","鼠人","ratfolk"],
    ["lizard","蜥蜴人","lizardfolk"], ["daemon","恶魔","daemon"],
    ["undead","亡灵","undead"], ["vampire","吸血鬼","vampire"],
    ["spirit","灵体","spirit"], ["construct","构造体","construct"],
    ["dragon","龙族","dragon"], ["wolf","狼类","wolf"], ["insect","昆虫","insect"]
  ]);
  field(shape, "gender", "性别特征", [
    ["female","成年女性","adult female"], ["male","成年男性","adult male"],
    ["neutral","中性外观","androgynous features"], ["none","无明显性别","no distinct sex characteristics"]
  ]);
  field(shape, "build", "体型", [
    ["slim","纤细","slender frame"], ["lean","精瘦","lean build"],
    ["balanced","匀称","balanced proportions"], ["athletic","健美","athletic build"],
    ["muscular","肌肉发达","muscular build"], ["stocky","敦实","stocky build"],
    ["broad","魁梧","broad heavy frame"], ["skeletal","骨架外露","exposed skeletal frame"]
  ]);
  field(shape, "height", "相对身高", [
    ["low","矮小","short stature"], ["regular","中等身高","medium height"],
    ["tall","高挑","tall stature"], ["towering","高大","towering stature"]
  ]);
  field(shape, "skin", "肤色或表面色", [
    ["ivory","象牙白","ivory"], ["fair","白皙","fair"], ["tan","小麦色","tan"],
    ["bronze","古铜色","bronze"], ["brown","深棕色","dark brown"], ["ebony","乌黑","ebony"],
    ["ash","灰白","ashen grey"], ["green","苔绿","moss green"], ["red","暗红","dark red"],
    ["blue","冰蓝","ice blue"], ["violet","灰紫","muted violet"]
  ]);
  field(shape, "traits", "特殊部件", [
    ["ears","尖耳","pointed ears"], ["tusks","獠牙","tusks"], ["horns","角","horns"],
    ["antlers","枝状角","branched antlers"], ["tail","尾巴","tail"], ["wings","翅膀","wings"],
    ["spines","背刺","dorsal spines"], ["scales","鳞片","scales"], ["fur","毛皮","fur"],
    ["shell","甲壳","chitinous shell"], ["hooves","蹄足","hooves"], ["claws","利爪","claws"]
  ], true);

  field(head, "face", "面部特征", [
    ["soft","柔和","soft facial features"], ["bold","英气","bold facial features"],
    ["stern","冷峻","stern expression"], ["regal","威严","regal expression"],
    ["rugged","饱经风霜","weathered face"], ["scar","面部伤疤","facial scar"],
    ["feral","凶悍","ferocious expression"], ["skull","骷髅面容","skeletal face"]
  ]);
  field(head, "eyes", "眼睛", [
    ["brown","棕色眼睛","brown eyes"], ["blue","蓝色眼睛","blue eyes"],
    ["green","绿色眼睛","green eyes"], ["amber","琥珀色眼睛","amber eyes"],
    ["glow","发光双眼","glowing eyes"], ["empty","空眼眶","empty eye sockets"]
  ]);
  field(head, "hair", "发型", [
    ["bald","无发","bald head"], ["crop","短发","short hair"], ["bob","齐耳短发","bob cut"],
    ["mid","齐肩发","shoulder-length hair"], ["long","长直发","long straight hair"],
    ["wavy","长卷发","long wavy hair"], ["braid","编发","braided hair"],
    ["pony","高马尾","high ponytail"], ["bun","发髻","hair in a bun"], ["crest","鬃毛","mane"]
  ]);
  field(head, "hairColor", "发色", [
    ["black","乌黑","black"], ["brown","栗棕","chestnut"], ["gold","金黄","golden"],
    ["red","火红","fiery red"], ["silver","银白","silver-white"], ["grey","灰色","grey"],
    ["white","纯白","white"], ["purple","紫色","purple"], ["blue","深蓝","deep blue"]
  ]);
  field(kit, "style", "整体风格", [
    ["empire","帝国文艺复兴","Imperial Renaissance"], ["elven","精灵风格","elven craftsmanship"],
    ["dwarf","矮人锻造","dwarven forging"], ["gothic","哥特风格","Gothic"],
    ["east","东方古典","classical East Asian"], ["north","北欧风格","Norse"],
    ["steppe","草原游牧","steppe nomad"], ["ancient","古典重装","classical antiquity"],
    ["desert","沙漠王朝","ancient desert kingdom"], ["forest","森林部族","woodland tribal"],
    ["chaos","混沌风格","chaotic dark fantasy"], ["industrial","蒸汽工业","steam industrial"]
  ]);
  field(kit, "clothing", "服装", [
    ["tunic","束腰短衣","belted tunic"], ["robe","长袍","long robe"],
    ["coat","长外套","long coat"], ["uniform","军服","military uniform"],
    ["leather","皮制战衣","leather battle dress"], ["skirt","分片战裙","segmented battle skirt"],
    ["padded","绗缝衬衣","quilted gambeson"], ["wrap","缠布","cloth wraps"]
  ]);
  field(kit, "armour", "护甲", [
    ["none","无甲","unarmoured"], ["cloth","布甲","cloth armour"],
    ["leather","皮甲","leather armour"], ["mail","锁甲","chain mail"],
    ["scale","鳞甲","scale armour"], ["lamellar","札甲","lamellar armour"],
    ["light","轻型板甲","light plate armour"], ["plate","重型板甲","heavy plate armour"],
    ["bone","骨甲","bone armour"], ["natural","天然甲壳","natural carapace"]
  ]);
  field(kit, "helmet", "头部装备", [
    ["bare","不戴头盔","bare head"], ["open","开放式头盔","open-faced helm"],
    ["full","全封闭头盔","closed helm"], ["hood","兜帽","hood"],
    ["circlet","额冠","circlet"], ["mask","面具","face mask"]
  ]);
  field(kit, "weaponStyle", "武器外观", [
    ["plain","朴素实用","plain and functional"], ["ornate","精雕镂刻","ornate engravings"],
    ["worn","带有磨损","battle-worn finish"], ["runic","刻有符文","rune-carved"],
    ["crystal","水晶镶嵌","crystal inlays"], ["bone","骨质武器","carved bone"]
  ]);

  const colours = [
    ["black","黑色","black"], ["white","白色","white"], ["silver","银色","silver"],
    ["gold","金色","gold"], ["bronze","青铜色","bronze"], ["grey","钢灰色","steel grey"],
    ["crimson","绯红","crimson"], ["red","深红","dark red"], ["orange","琥珀橙","amber orange"],
    ["yellow","明黄","yellow"], ["green","森林绿","forest green"], ["jade","翠绿","jade green"],
    ["teal","青绿","teal"], ["blue","宝蓝","royal blue"], ["navy","藏蓝","navy blue"],
    ["purple","紫色","purple"], ["brown","棕色","brown"], ["sand","沙色","sand"]
  ];
  field(detail, "primary", "主色", colours);
  field(detail, "secondary", "辅助色", colours);
  field(detail, "materials", "材质", [
    ["steel","钢铁","steel"], ["brass","黄铜","brass"], ["gold","黄金","gold"],
    ["silver","白银","silver"], ["wood","木材","wood"], ["leather","皮革","leather"],
    ["silk","丝绸","silk"], ["linen","亚麻","linen"], ["fur","毛皮","fur"],
    ["stone","岩石","stone"], ["bone","骨质","bone"], ["obsidian","黑曜石","obsidian"]
  ], true);
  field(detail, "ornaments", "装饰", [
    ["gem","宝石","gems"], ["rune","符文","runes"], ["feather","羽饰","feathers"],
    ["emblem","纹章","heraldry"], ["filigree","金属花丝","metal filigree"],
    ["braid","流苏","tassels"], ["cape","披风","cape"], ["chain","锁链","chains"],
    ["skull","骷髅装饰","skull motifs"], ["paint","战纹","war paint"]
  ], true);
  field(output, "pose", "人形建模姿态", [
    ["a","A 型站姿","A-pose"], ["t","T 型站姿","T-pose"],
    ["bind","沿用原始绑定姿态","original bind pose"]
  ]);
  field(output, "rig", "计划交付的网格", [
    ["static","静态网格","static mesh"], ["skinned","带骨骼和蒙皮","rigged and skinned mesh"]
  ]);
  field(output, "cardStyle", "兵牌画风", [
    ["paint","奇幻战争厚涂","painterly fantasy battle art"],
    ["oil","古典油画","classical oil painting"], ["ink","线描与水彩","ink and watercolour"],
    ["realistic","写实奇幻插画","realistic fantasy illustration"], ["print","复古版画","vintage engraving"]
  ]);
  field(output, "light", "兵牌光照", [
    ["rim","金色轮廓光","golden rim light"], ["soft","柔和侧光","soft side light"],
    ["torch","火炬暖光","warm torchlight"], ["moon","冷色月光","cool moonlight"],
    ["storm","风暴逆光","stormy backlighting"]
  ]);

  function form(tags) {
    if (tags.includes("artillery")) return "machine";
    if (tags.includes("chariot")) return "chariot";
    if (tags.includes("cavalry")) return "rider";
    if (tags.includes("swarm")) return "swarm";
    if (tags.includes("quadruped")) return "beast";
    if (tags.includes("humanoid") || tags.includes("large_humanoid")) return "person";
    if (tags.includes("monster")) return "beast";
    return "person";
  }

  function hidden(values = {}, tags = []) {
    const kind = form(tags);
    if (kind === "machine" || kind === "chariot")
      return ["species","gender","build","height","skin","traits","face","eyes","hair","hairColor","clothing","armour","helmet","pose"];
    const omit = [];
    if (kind === "beast" || kind === "swarm") omit.push("pose","gender");
    if (values.helmet === "full") omit.push("face","eyes","hair","hairColor");
    else {
      if (values.helmet === "mask") omit.push("face");
      if (values.hair === "bald") omit.push("hairColor");
    }
    return omit;
  }

  const bodies = ["infantry","cavalry","chariot","monstrous_infantry","monster","artillery","swarm"];
  const weapons = ["sword","greatsword","dual","spear","halberd","axe","hammer","bow","crossbow",
    "gun","pistol","javelin","throwing_axe","cannon","catapult"];
  const parts = {
    weapon:["手持武器","handheld weapons"], shield:["盾牌","shield"], quiver:["箭袋","quiver"],
    mount:["坐骑","mount"], wings:["翅膀","wings"], cape:["披风","cape"]
  };
  const poses = {
    person:["双脚分开站稳，双手放松，手指分开，腋下留出活动空间","Feet apart, relaxed hands with separated fingers and clearance under the arms"],
    rider:["骑手双腿适度分开，保留髋部活动空间，双手便于握缰","Separate the rider’s legs slightly, leaving room for hip motion and a clear grip on the reins"],
    beast:["自然中立姿态，分清各肢体轮廓，关节处保留弯曲空间","Neutral stance with separated limbs and room to bend at each joint"],
    swarm:["只制作一个群体成员，附肢自然展开，各部件轮廓清晰","Model a single swarm member with appendages spread and a distinct silhouette"],
    machine:["保持机械部件的装配关系，分离转动件并标明转轴，预留操作位置","Keep the assembly intact, separate moving parts, mark pivots and leave operator clearance"],
    chariot:["分离车身、车轮与牵引组件，保留轮轴中心和乘员位置","Separate chassis, wheels and harness, preserving axle centres and crew positions"]
  };
  const framing = {
    person:["上半身近景，突出头部轮廓与代表装备","Upper-body close-up with a clear head silhouette and signature gear"],
    rider:["骑手为主体，坐骑头颈入画，突出骑乘关系","Frame the rider with the mount’s head and neck visible"],
    beast:["四分之三视角，突出头部与标志性肢体","Three-quarter view emphasising the head and characteristic limbs"],
    swarm:["一只居前，同类组成远处的群体剪影","One foreground specimen framed by distant swarm silhouettes"],
    machine:["斜前方视角，完整展示机械结构与主要武器","Three-quarter front view showing the full machine and main weapon"],
    chariot:["低角度斜前方构图，呈现战车、乘员和牵引关系","Low three-quarter view of the chariot, crew and team"]
  };

  function generate({values = {}, tags = [], labels = {}, title = "", notes = "",
                     template = null, resources = null, inherit = [], race = ""} = {}) {
    const active = new Set(tags);
    const inferred = template?.design?.tags || [];
    // A user-selected body takes priority over a provisional reference.
    if (![...bodies,"humanoid","large_humanoid","quadruped"].some(t => active.has(t)))
      inferred.filter(t => bodies.includes(t) || ["humanoid","large_humanoid","quadruped"].includes(t))
        .forEach(t => active.add(t));
    if (!weapons.some(t => active.has(t)))
      inferred.filter(t => weapons.includes(t)).forEach(t => active.add(t));
    const kind = form([...active]);
    const ignored = new Set(hidden(values,[...active]));
    const selected = Object.create(null);
    for (const field of fields) {
      const {id,options,multi} = field;
      const raw = values[id];
      const ids = multi && Array.isArray(raw) ? raw : [raw];
      selected[id] = ignored.has(id) ? [] : options.filter(([key]) => ids.includes(key));
    }
    const is = (id,key) => selected[id].some(o => o[0] === key);
    const mounted = kind === "rider" || kind === "chariot";
    const machine = kind === "machine" || kind === "chariot";
    const winged = active.has("winged") || is("traits","wings");
    const originals = new Set(inherit.filter(id => Object.hasOwn(parts,id)));
    if (!mounted) originals.delete("mount");
    if (!winged) originals.delete("wings");
    if (!is("ornaments","cape")) originals.delete("cape");
    if (!active.has("shield") && !inferred.includes("shield")) originals.delete("shield");
    if (!active.has("bow") && !active.has("crossbow")) originals.delete("quiver");
    if (machine || (active.has("claw") && !weapons.some(t => active.has(t)))) originals.delete("weapon");
    const excluded = [["展示底座","display base"],["背景场景","scenery"],["文字和水印","lettering and watermarks"]];
    if (!machine) excluded.push(["额外角色","extra characters"]);
    if (selected.rig.length && is("rig","static")) excluded.push(["多余骨架","unused rigs"]);
    const skipped = [...originals].map(id => parts[id]);
    const originalNames = skipped.map(pair => pair[0]).join("、");
    function prompt(lang, card) {
      const en = lang === 1;
      const txt = (zh,english) => en ? english : zh;
      const join = (choices,sep = txt("、",", ")) => [...new Set(choices.filter(Boolean))].join(sep);
      const value = (id,skip = "") => join(selected[id].filter(o => o[0] !== skip).map(o => o[1+lang]));
      const colour = id => /^#[0-9a-f]{6}$/i.test(values[id+"Hex"]) ? values[id+"Hex"] : value(id);
      const label = tag => labels[tag]?.[lang];
      const lines = [];
      const push = sentence => { if (sentence) lines.push(sentence); };
      const list = (zh,english,items) => {
        const text = join(items);
        if (text) push(txt(zh,english)+text);
      };
      const unit = [...active].find(t => bodies.includes(t));
      const body = label(unit) || txt("奇幻兵种","fantasy unit");
      const anatomy = ["humanoid","large_humanoid","quadruped","claw"].filter(t => active.has(t)).map(label);
      const features = value("traits",!card && originals.has("wings") ? "wings" : "");
      if (winged && !is("traits","wings") && (card || !originals.has("wings")))
        anatomy.push(txt("翅膀","wings"));
      const goals = [...active].filter(t => ![...bodies,...weapons,"winged","shield","large_humanoid","humanoid","quadruped","claw"].includes(t));
      const identity = join([value("species"),value("gender"),body, ...anatomy,features]);
      const subject = card ? txt("奇幻战争兵牌插画","Fantasy unit card illustration") : txt("游戏用完整三维模型","Full game-ready 3D model");
      push(join([subject,identity],txt("，",", ")));
      if (title.trim() && (!en || /^[ -~]+$/.test(title))) push(txt("设计名称「","Design name “")+title.trim()+txt("」","”"));
      list("作战定位为","Combat role — ", goals.filter(t => !(active.has("hybrid") && ["melee","ranged"].includes(t))).map(label));
      if (race && race !== value("species") && (!en || /^[ -~]+$/.test(race))) push(txt("文化参考为","Cultural reference — ")+race);
      list("外貌特征为","Appearance — ",[value("height"),value("build"),value("skin") && value("skin")+txt(kind==="beast" || kind==="swarm" ? "体表" : "肤色"," surface"),value("face"),value("eyes"),
        join([value("hairColor"),value("hair") || (value("hairColor") && txt("头发","hair"))],txt(""," "))]);
      list("造型采用","Visual design — ",[value("style"),value("clothing"),value("armour") ||
        (active.has("heavy_armour") && txt("重甲","heavy armour")),value("helmet"),value("ornaments",!card && originals.has("cape") ? "cape" : "")]);
      list("主要材质为","Materials — ",[value("materials")]);
      list("","",[colour("primary") && txt("主色为","Primary colour ")+colour("primary"),
        colour("secondary") && txt("辅助色为","accent colour ")+colour("secondary")]);
      const gear = weapons.filter(t => active.has(t)).map(label);
      const extras = ["shield","quiver"].filter(t => (originals.has(t) || active.has(t)) &&
        (card || !originals.has(t))).map(t => parts[t][lang]);
      list("装备采用","Equipment — ",[...(card || !originals.has("weapon") ? [...gear,value("weaponStyle")] : []),...extras]);
      if (card) {
        list("","",[value("cardStyle"),value("light")]);
        push(framing[kind][lang]);
        push(txt("竖向构图，主体居中，边缘留出裁切空间，背景简洁明暗分明，缩小后轮廓仍清晰。无文字、边框与水印",
          "Portrait layout, centred subject, safe crop margins and a simple contrasting background for a readable silhouette at small sizes. No lettering, border or watermark"));
      } else {
        if (!ignored.has("pose")) push(value("pose") || txt("自然 A 型站姿或 T 型站姿","Neutral A-pose or T-pose"));
        push(poses[kind][lang]);
        if (mounted && !originals.has("mount"))
          push(txt("乘员与坐骑保持独立网格","Keep crew and mount meshes separate"));
        if (winged && !originals.has("wings")) push(txt("双翼自然展开，翼根与躯干连接清晰","Spread the wings naturally with clearly defined attachment points"));
        if (skipped.length) push(txt("计划沿用参考兵种装备，建模时省略","Omit gear supplied by the reference unit — ")+
          join(skipped.map(pair => pair[lang])));
        push(txt("轮廓清晰，无展示底座和背景。保留 UV 与材质分区，使用 GLB 2.0，贴图内嵌",
          "Clean silhouette without scenery or a display base. Preserve UVs and material boundaries. Deliver GLB 2.0 with embedded textures"));
        if (is("rig","static")) push(txt("独立静态网格，保留便于绑定的拓扑","Static mesh with topology suitable for rigging"));
        if (is("rig","skinned")) push(txt("保留绑定姿态、骨骼层级及归一化蒙皮权重","Preserve the bind pose, skeleton hierarchy and normalised skin weights"));
      }
      const text = lines.join(txt("。",". "))+txt("。",".");
      return notes.trim() ? text+"\n"+notes.trim() : text;
    }
    const facts = template?.design?.facts || {};
    const technical = [
      title.trim() && "设计名称　"+title.trim(),
      "参考兵种　"+(template ? [template.name,template.id].filter(Boolean).join(" · ") : "待选择"),
      "骨骼名称　"+(resources?.skeletons?.length ? resources.skeletons.join("、") : "未验证"),
      "动画引用　"+(resources?.animation || facts["动画"] || "未验证"),
      ...["骨骼","战斗实体","近战武器","远程武器","坐骑","坐骑动画","语音"].filter(k => facts[k]).map(k => "模板"+k+"字段　"+facts[k]),
      resources?.variants?.length && "外观变体　"+resources.variants.slice(0,6).join("、"),
      "模型交付　GLB 2.0，"+(selected.rig[0]?.[1] || "可带蒙皮或提交静态网格")+"。保留 UV、法线、材质分区及贴图。",
      "结构要求　"+(ignored.has("pose") ? "" : (selected.pose[0]?.[1] || "A 型或 T 型站姿")+"。")+poses[kind][0]+"。",
      originalNames && "计划复用　"+originalNames+"。核对参考兵种的装备槽和挂点，避免模型重复携带。",
      "兵牌交付　PNG、JPG 或 WebP，竖向构图。预留裁切边缘，沿用模板兵牌比例，导入后长边为 256 像素。",
      "检查项目　检查网格比例与朝向、贴图依赖、关节活动空间及远距离轮廓。带蒙皮时核对节点层级、逆绑定矩阵及顶点权重。",
      "当前阶段　仅输出制作要求。骨骼名称或动画引用相同仍需验证动作和装备兼容性。",
      ...(resources?.warnings || []).slice(0,6).map(w => "待核对　"+w)
    ].filter(Boolean).join("\n");
    const negative = [...excluded,...skipped];
    return [prompt(0,false),prompt(1,false),prompt(0,true),prompt(1,true),
      negative.map(p => p[0]).join("、")+"\n"+negative.map(p => p[1]).join(", "),technical];
  }

  window.DesignWords = {fields,generate,hidden};
})();
