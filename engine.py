"""Local Warhammer III pack reader and mod record compiler."""
import json
import lzma
import math
import re
import struct
from collections import defaultdict
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from model_index import MODEL_SUFFIXES
from rules import EFFECTS, FIELDS, RANGED, RANGED_EFFECTS

SCHEMA = json.loads(Path(__file__).with_name("schema.json").read_text(encoding="utf-8"))
GUID = bytes.fromhex("fdfefcff")
VERSION = bytes.fromhex("fcfdfeff")
TYPES = {"Boolean":"B","I32":"i","I64":"q","F32":"f","F64":"d","ColourRGB":"I"}
LOC_PREFIX = ("land_units_onscreen_name_", "main_units_onscreen_name_", "factions_screen_name_",
              "factions_screen_adjective_", "factions_onscreen_name_", "cultures_", "cultures_subcultures_",
              "unit_variants_", "unit_armour_types_", "agent_subtypes_")
CATALOG_TABLES = {"land_units","main_units","melee_weapons","missile_weapons","projectiles","battle_entities",
                  "factions","units_to_groupings_military_permissions","units_to_exclusive_faction_permissions",
                  "start_pos_factions","start_pos_land_units","building_units_allowed","agent_subtypes",
                  "unit_variants","cultures","cultures_subcultures","unit_armour_types"}
CARD_SUFFIXES = (".png",".webp",".jpg",".jpeg",".tga",".dds")
MODEL_METADATA = {"variants", "mounts", "battle_animations_table"}


class Reader:
    def __init__(self, data):
        self.data, self.pos = data, 0

    def take(self, size):
        end = self.pos + size
        if end > len(self.data):
            raise ValueError("资源数据不完整。")
        result = self.data[self.pos:end]
        self.pos = end
        return result

    def number(self, kind):
        return struct.unpack("<"+kind,self.take(struct.calcsize("<"+kind)))[0]

    def string(self, wide=False):
        size = self.number("H")
        return self.take(size*(2 if wide else 1)).decode("utf-16-le" if wide else "utf-8")

    def maybe(self, marker):
        if self.data[self.pos:self.pos+len(marker)] == marker:
            self.pos += len(marker)
            return True
        return False

def encode_string(value, wide=False):
    data = value.encode("utf-16-le" if wide else "utf-8")
    return struct.pack("<H",len(data)//(2 if wide else 1)) + data

def read_cell(reader,kind):
    if kind == "StringU8":
        return reader.string()
    if kind == "OptionalStringU8":
        return reader.string() if reader.number("B") else ""
    value = reader.number(TYPES[kind])
    return bool(value) if kind == "Boolean" else value

def encode_cell(value,kind):
    if kind == "StringU8":
        return encode_string(value)
    if kind == "OptionalStringU8":
        return b"\1"+encode_string(value) if value else b"\0"
    return struct.pack("<"+TYPES[kind],value)

def decode_table(table,data):
    reader = Reader(data)
    if reader.maybe(GUID):
        reader.string(wide=True)
    version = reader.number("i") if reader.maybe(VERSION) else 0
    try:
        return version,read_rows(table,version,reader)
    except (ValueError,KeyError,struct.error) as error:
        raise ValueError(f"{table} v{version} · 偏移 {reader.pos}/{len(data)} · {error}") from error


def read_rows(table,version,reader):
    fields = SCHEMA[table].get(str(version))
    if fields is None:
        raise ValueError(f"{table} v{version} 超出当前支持的数据表版本。")
    reader.number("B")
    count = reader.number("I")
    if count > 2_000_000:
        raise ValueError(f"{table} 行数异常。")
    rows = [{name:read_cell(reader,kind) for name,kind,_ in fields} for _ in range(count)]
    if reader.pos != len(reader.data):
        raise ValueError(f"{table} v{version} 与数据表结构不匹配。")
    return rows

def encode_table(table,version,rows,namespace):
    fields = SCHEMA[table][str(version)]
    header = GUID + encode_string(str(uuid5(NAMESPACE_URL,namespace+"/"+table+"/"+str(version))),wide=True)
    if version:
        header += VERSION + struct.pack("<i",version)
    return header+struct.pack("<BI",1,len(rows))+b"".join(
        encode_cell(row[name],kind) for row in rows for name,kind,_ in fields
    )

def read_loc(data):
    reader = Reader(data)
    if reader.take(6) != b"\xff\xfeLOC\0":
        raise ValueError("无效本地化文件。")
    reader.number("i")
    result = {}
    for _ in range(reader.number("I")):
        key,text = reader.string(True),reader.string(True)
        reader.number("B")
        if text and key.startswith(LOC_PREFIX):
            result[key] = text
    return result

def unpack_member(raw):
    size,magic = struct.unpack_from("<II",raw)
    if size > 256_000_000:
        raise ValueError("压缩数据库文件过大。")
    if magic == 0x184D2204:
        from lz4.frame import decompress
        data = decompress(raw[4:])
    elif magic == 0xfd2fb528:
        from zstandard import ZstdDecompressor
        data = ZstdDecompressor().decompress(raw[4:],max_output_size=size)
    elif raw[4] == 0x5d:
        data = lzma.decompress(raw[4:9]+struct.pack("<Q",size)+raw[9:],format=lzma.FORMAT_ALONE)
    else:
        return raw
    if len(data) != size:
        raise ValueError("解压后的资源长度不一致。")
    return data

def members(path,card_assets=None,model_assets=None,optional_error=None):
    """Read DB and LOC, retaining index offsets for cards and models."""
    with path.open("rb") as stream:
        header = stream.read(28)
        if len(header) != 28:
            raise ValueError("PACK 文件头不完整。")
        signature,flags,_,deps_size,count,index_size,_ = struct.unpack("<4s6I",header)
        if flags & 15 not in (0,1,2):
            return
        if signature != b"PFH5" or flags & 0x190:
            raise ValueError("此安装使用未支持的原版 PACK 头或标记。")
        if deps_size+index_size+28 > path.stat().st_size or index_size > 100_000_000:
            raise ValueError("PACK 索引长度异常。")
        stream.seek(deps_size,1)
        index = Reader(stream.read(index_size))
        offset = 28 + deps_size + index_size
        for _ in range(count):
            size = index.number("I")
            if flags & 0x40:
                index.number("I")
            compressed = index.number("B")
            end = index.data.index(0,index.pos)
            name = index.take(end-index.pos+1)[:-1].decode("utf8").replace("\\","/").lower()
            table = name.split("/")[1].removesuffix("_tables") if name.startswith("db/") and name.count("/") >= 2 else ""
            if table in SCHEMA or name.endswith(".loc"):
                stream.seek(offset)
                raw = stream.read(size)
                if len(raw) != size:
                    raise ValueError("PACK 资源不完整。")
                if compressed:
                    try:
                        raw = unpack_member(raw)
                    except Exception as error:
                        # Codec exceptions vary by platform. Isolate only the
                        # optional model metadata; keep PACK validation strict.
                        if table not in MODEL_METADATA or optional_error is None:
                            raise
                        optional_error(table, f"{path.name}/{name} · 解压失败 · {type(error).__name__} · {error}")
                        offset += size
                        continue
                yield name,table,raw
            elif model_assets is not None and name.endswith(MODEL_SUFFIXES):
                model_assets[name] = (path,offset,size,compressed)
            elif card_assets is not None and name.startswith("ui/") and name.endswith(CARD_SUFFIXES):
                if any(label in name for label in ("/units/","/unit_cards/","/unitcards/","/unit cards/")):
                    card_assets[name] = (path,offset,size,compressed)
            offset += size
        if index.pos != index_size or offset != path.stat().st_size:
            raise ValueError("PACK 索引与文件大小不一致。")

def pack_order(path):
    bits = re.split(r"(\d+)",path.name.lower())
    return (path.name.startswith("local_"),[(part.isdigit(),int(part) if part.isdigit() else part) for part in bits])

def find_data(folder):
    root = Path(folder).expanduser().resolve()
    for candidate in (root/"data",root/"share/data/data",root):
        if (candidate/"data.pack").is_file():
            return candidate
    raise ValueError("请选择含 data/data.pack 的《战锤 3》目录，或直接输入其 data 目录。")

def vanilla_packs(directory):
    manifest = directory/"manifest.txt"
    if manifest.is_file():
        files = []
        for line in manifest.read_text(encoding="utf-8-sig",errors="replace").splitlines():
            relative = line.split("\t",1)[0].replace("\\","/")
            if relative.lower().endswith(".pack"):
                path = (directory/relative).resolve()
                if path.is_relative_to(directory) and path.is_file():
                    files.append(path)
        if directory/"data.pack" in files:
            return sorted(set(files),key=pack_order)
    return sorted(set(directory.glob("*.pack"))|set((directory/"localisation").rglob("*.pack")),key=pack_order)

def load_game(folder,language):
    directory = find_data(folder)
    tables = defaultdict(dict)
    names, english, neutral = {}, {}, {}
    card_assets = {}
    model_assets = {}
    found_language = False
    diagnostics = []
    failures = []
    primary_errors = []
    def record_error(table, message):
        failures.append(message)
        primary_errors.append(table)

    packs = vanilla_packs(directory)
    languages = ("local_cn", "local_zh-cn") if language == "zh" else ("local_en",)
    for pack in packs:
        filename = pack.name.lower()
        # Steam's audio packs can use different flags and contain no unit data.
        if filename.startswith("audio_"):
            continue
        localized = filename.startswith("local_")
        chosen_loc = any(filename == prefix+".pack" or filename.startswith((prefix+"_",prefix+"-")) for prefix in languages)
        english_loc = filename == "local_en.pack" or filename.startswith(("local_en_","local_en-"))
        if localized and not (chosen_loc or english_loc):
            continue
        try:
            for name,table,raw in members(pack,card_assets,model_assets,record_error):
                if name.endswith(".loc"):
                    dest = names if chosen_loc else english if english_loc else neutral
                    localized_names = read_loc(raw)
                    dest.update(localized_names)
                    found_language |= chosen_loc and bool(localized_names)
                    continue
                if table not in SCHEMA:
                    continue
                source = f"{pack.name}/{name}"
                try:
                    version,records = decode_table(table,raw)
                except (ValueError,KeyError,struct.error) as error:
                    record_error(table, f"{source} · {error}")
                    continue
                diagnostics.append(f"成功 · {source} · v{version} · {len(records)} 行")
                keys = [col for col,_,is_key in SCHEMA[table][str(version)] if is_key]
                for record in records:
                    key = tuple(record[col] for col in keys)
                    tables[table][key[0] if len(key)==1 else key] = (version,record)
        except (OSError,ValueError,struct.error,lzma.LZMAError,ImportError) as error:
            raise ValueError(f"无法读取原版 {pack.name}。{error}") from error
    for table in ("land_units","main_units"):
        if not tables[table] or table in primary_errors:
            raise ValueError(f"原版 {table} 数据不完整。"+(failures[0] if failures else "请核对游戏目录和游戏版本。"))
    catalog = Catalog(tables, neutral|english, names, failures, set(primary_errors), str(directory), card_assets, found_language)
    catalog.diagnostics = diagnostics
    catalog.model_assets = model_assets
    return catalog

class Catalog:
    def __init__(self,tables,fallback,names,warnings,blocked,directory,card_assets,found_language):
        self.tables,self.names,self.fallback = tables,names,fallback
        self.warnings,self.blocked,self.directory = warnings,blocked,directory
        self.found_language = found_language
        self.diagnostics = []
        self.model_assets = {}
        self.cards = card_assets
        self.card_keys = defaultdict(list)
        for path in card_assets:
            self.card_keys[Path(path).stem].append(path)

    def row(self,table,key):
        return self.tables.get(table,{}).get(key,(None,{}))[1]

    def rows(self,table):
        if table in self.blocked:
            return ()
        return (row for _,row in self.tables.get(table,{}).values())

    def label(self,keys):
        for source in (self.names,self.fallback):
            for key in keys:
                if source.get(key):
                    return source[key]
        return ""

    def title(self,table,key,columns):
        return self.label([f"{table}_{column}_{key}" for column in columns])

    def build_rosters(self):
        roster, groups = defaultdict(set),defaultdict(set)
        starts = {row["faction"] for row in self.rows("start_pos_factions")}
        for item in self.rows("units_to_groupings_military_permissions"):
            groups[item["military_group"]].add(item["unit"])
        factions = {}
        for faction in self.rows("factions"):
            key = faction["key"]
            if key not in starts and (starts or re.search(r"_qb\d*(?:_|$)",key)):
                continue
            if starts or faction["military_group"] in groups:
                factions[key] = faction
                roster[key].update(groups[faction["military_group"]])
        for item in self.rows("building_units_allowed"):
            if item["enabled"] and item["faction"] in factions:
                roster[item["faction"]].add(item["unit"])
        for item in self.rows("units_to_exclusive_faction_permissions"):
            if item["faction"] in factions:
                select = roster[item["faction"]]
                (select.add if item["allowed"] else select.discard)(item["key"])
        return factions,roster

    def links(self,unit):
        land = self.row("main_units",unit).get("land_unit")
        row = self.row("land_units",land)
        missile = row.get("primary_missile_weapon")
        return {"main_units":unit,"land_units":land,"battle_entities":row.get("man_entity"),
            "melee_weapons":row.get("primary_melee_weapon"),"missile_weapons":missile,
            "projectiles":self.row("missile_weapons",missile).get("default_projectile")}

    def values(self,unit):
        refs = self.links(unit)
        land = self.row("land_units",refs["land_units"])
        ranged = bool(land.get("primary_missile_weapon"))
        result = {}
        for field,(_,table,column,*_) in FIELDS.items():
            if table in self.blocked or (field in RANGED and not ranged):
                continue
            if field == "run_speed" and (land.get("mount") or land.get("engine") or self.row("main_units",unit).get("mount")):
                continue
            value = self.row(table,refs[table]).get(column)
            if field == "armour" and isinstance(value,str):
                value = self.row("unit_armour_types",value).get("armour_value")
            if isinstance(value,(int,float)) and math.isfinite(value):
                result[field] = round(value * (10 if field=="run_speed" else 1),4)
        return result

    def unit_cards(self,unit,land):
        return {faction:row["unit_card"] for record in (land,unit)
                for faction,row in getattr(self,"variant_cards",{}).get(record,{}).items() if row["unit_card"]}

    def card(self,unit,faction):
        refs = self.links(unit)
        if not refs["land_units"]:
            return None
        cards = self.unit_cards(unit,refs["land_units"])
        variants = self.variant_cards.get(unit,{}) or self.variant_cards.get(refs["land_units"],{})
        fallback = [variants[tag].get("variant") for tag in dict.fromkeys((faction,"")) if tag in variants]
        for key in (cards.get(faction),cards.get(""),*fallback,unit,refs["land_units"]):
            if not key:
                continue
            key = key.replace("\\","/").lower()
            candidates = [key] if key in self.cards else self.card_keys.get(Path(key).stem,())
            for entry in sorted(candidates,key=lambda path: ("/units/icons/" not in path,
                                    CARD_SUFFIXES.index(Path(path).suffix),path)):
                path,offset,size,compressed = self.cards[entry]
                if size > 8_000_000:
                    continue
                with path.open("rb") as stream:
                    stream.seek(offset)
                    raw = stream.read(size)
                raw = unpack_member(raw) if compressed else raw
                suffix = Path(entry).suffix
                if suffix in (".dds",".tga"):
                    import io
                    from PIL import Image
                    with Image.open(io.BytesIO(raw)) as image:
                        image.thumbnail((640,640))
                        result = io.BytesIO()
                        image.convert("RGBA").save(result,"PNG")
                    return result.getvalue(),"image/png"
                return raw,{".png":"image/png",".jpg":"image/jpeg",".jpeg":"image/jpeg",".webp":"image/webp"}[suffix]
        return None

    def describe(self):
        from campaign import ATTRIBUTES, BUNDLES, Campaign
        from game_data import DATA_EFFECTS, GameData
        if hasattr(self,"view"):
            return self.view
        self.variant_cards = defaultdict(dict)
        for item in self.rows("unit_variants"):
            self.variant_cards[item["unit"]][item["faction"]] = item
        faction_rows,faction_roster = self.build_rosters()
        roster, factions, races = defaultdict(set), [], {}
        generic = defaultdict(list)
        for item in self.rows("factions"):
            if re.search(r"_qb\d*(?:_|$)",item["key"]):
                generic[item.get("subculture","")].append(item["key"])
        for key,faction in sorted(faction_rows.items()):
            subculture = faction.get("subculture","")
            race = self.row("cultures_subcultures",subculture).get("culture") or subculture
            race_label = self.label(
                [f"{table}_{column}_{record}" for table,record in (("cultures",race),("cultures_subcultures",subculture))
                 for column in ("name","onscreen_name","screen_name")] +
                [f"factions_{column}_{candidate}"
                 for candidate in (race,subculture,subculture.replace("_sc_","_"),*sorted(generic[subculture]))
                 for column in ("screen_name","onscreen_name")])
            races[race] = {"id":race,"name":race_label}
            factions.append({"id":key,"name":self.title("factions",key,("screen_name","onscreen_name")),"race":race})
            for unit in faction_roster[key]:
                roster[unit].add(key)
        campaign_units = set(roster)
        campaign_units.update(item["unit_type"] for item in self.rows("start_pos_land_units"))
        campaign_units.update(item["unit"] for item in self.rows("building_units_allowed") if item["enabled"])
        actor_units = {item.get("associated_unit_override") or item["key"] for item in self.rows("agent_subtypes")}
        campaign_units.update(actor_units)
        campaign_units.update(item["unit"] for item in self.rows("units_custom_battle_permissions")
                              if item.get("campaign_exclusive"))
        custom = {item["unit"] for item in self.rows("units_custom_battle_permissions")
                  if not item.get("campaign_exclusive")}
        capabilities = Campaign(self,"catalog")
        direct = GameData(self,"catalog")
        units = {}
        for unit,main in self.tables["main_units"].items():
            main = main[1]
            land_key = main["land_unit"]
            land = self.row("land_units",land_key)
            if not land or main.get("is_naval"):
                continue
            hero = main.get("caste") in ("hero","lord")
            hidden = not main.get("in_encyclopedia",True) and unit not in campaign_units
            if hidden and not hero:
                continue
            name = self.label(["main_units_onscreen_name_"+unit,"land_units_onscreen_name_"+land_key])
            values = self.values(unit)
            campaign_effects = [key for key in EFFECTS if capabilities.effect_available(key,unit)]
            data_field_issues = {key:issue for key in values if (issue:=direct.field_issue(key,unit))}
            data_effect_issues = {key:issue for key in sorted(DATA_EFFECTS) if (issue:=direct.data_effect_issue(key,unit))}
            campaign_effect_issues = {}
            if "penetration" not in campaign_effects:
                campaign_effect_issues["penetration"] = capabilities.penetration_issue(unit)
            for key in ("vigour","braced"):
                if key not in campaign_effects:
                    campaign_effect_issues[key] = capabilities.table_issue(ATTRIBUTES|BUNDLES) or "当前版本缺少原版特性效果。"
            units[unit] = {"id":unit,"name":name,"land":land_key,"factions":sorted(roster[unit]),
                           "character":hero,"lord":main.get("caste")=="lord",
                           "mounted":bool(main.get("mount") or land.get("mount") or land.get("engine")),
                           "renown":main.get("is_renown",False),"values":values,
                           "editable":[key for key,value in values.items() if capabilities.field_available(key,value)],
                           "effects":campaign_effects, "effect_issues":campaign_effect_issues,
                           "data_editable":[key for key in values if key not in data_field_issues],
                           "data_field_issues":data_field_issues,"data_effect_issues":data_effect_issues,
                           "data_effects":[key for key in EFFECTS if
                                           (key not in data_effect_issues if key in DATA_EFFECTS else key in campaign_effects)],
                           "hidden":hidden,
                           "custom_only":unit in custom and unit not in campaign_units and land_key not in campaign_units}
        # One character entry can select multiple battle records. Require an ID
        # relationship and a mount, then keep the variant's own ID for export.
        for unit,item in units.items():
            item["family"] = unit
            if not item["character"] or not item["mounted"]:
                continue
            parent = unit
            while "_" in parent:
                parent = parent.rsplit("_",1)[0]
                base = units.get(parent)
                if (base and base["character"] and not base["mounted"] and base["lord"]==item["lord"] and
                    (not base["name"] or not item["name"] or base["name"]==item["name"] or parent in actor_units)):
                    if not base["custom_only"] and not base["hidden"]:
                        item["custom_only"] = False
                        item["hidden"] = False
                    item["family"] = parent
                    # Mount variants can be absent from the same roster junction.
                    item["factions"] = sorted(set(item["factions"])|set(base["factions"]))
                    break
        hidden_custom = sum(item["custom_only"] for item in units.values())
        visible = [row for row in units.values() if not row.pop("custom_only") and not row.pop("hidden")]
        self.view = {"directory":self.directory,"units":visible,"factions":factions,"races":list(races.values()),
                     "warnings":self.warnings,"diagnostics":self.diagnostics,"found_language":self.found_language,
                     "campaign_roster":bool(faction_roster),"hidden_custom":hidden_custom}
        return self.view


def compile_edits(catalog,stem,attributes,effects,mode="campaign"):
    from campaign import Campaign
    from game_data import GameData
    if mode not in ("campaign","data"):
        raise ValueError("无效的单位导出模式。")
    if type(stem) is not str or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,69}",stem):
        raise ValueError("Mod 文件名请使用英文、数字、下划线或连字符。")
    if not isinstance(attributes,dict) or not isinstance(effects,dict) or len(attributes)+len(effects)>1000:
        raise ValueError("修改列表格式有误或单位过多。")
    available = {row["id"]:row for row in catalog.describe()["units"]}
    compiler = (GameData if mode=="data" else Campaign)(catalog,stem)
    for unit in sorted(set(attributes)|set(effects)):
        if unit not in available:
            raise ValueError(f"存在无法编辑的单位：{unit}。")
        compiler.compile_unit(available[unit],attributes.get(unit,{}),effects.get(unit,{}))
    return compiler.build()
