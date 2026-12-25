"""Read-only vanilla PACK resource index. Never resolve model references on disk."""
from collections import Counter, deque
import io
import lzma
import posixpath
import struct
import xml.etree.ElementTree as ET

VMD = ".variantmeshdefinition"
WS = ".wsmodel"
RMV = ".rigid_model_v2"
MODEL_SUFFIXES = (VMD, WS, RMV, ".animpack")
VMD_ROOT = "variantmeshes/variantmeshdefinitions/"
MAX_XML = 2 * 1024 * 1024
MAX_REFS = 256


def _norm(name):
    return posixpath.normpath(name.strip().replace("\\", "/").lower()).lstrip("/")


def _vmd(name, assets):
    path = _norm(name)
    if not path.endswith(VMD):
        path += VMD
    if path in assets or path.startswith(VMD_ROOT):
        return path
    return VMD_ROOT + path


def _resource(entry, mesh):
    """Only expand the RMV2 header even for compressed multi-MB meshes."""
    path, offset, size, compressed = entry
    limit = 268 if mesh else MAX_XML
    if not mesh and size > MAX_XML:
        raise ValueError("XML 超出读取上限")
    with path.open("rb") as stream:
        stream.seek(offset)
        # 1 MiB of compressed input is ample for a header, even for large blocks.
        data = stream.read(min(size, 1024 * 1024 if compressed and mesh else limit))
    if not compressed:
        return data
    if len(data) < 9:
        raise ValueError("压缩头不完整")
    expected, magic = struct.unpack_from("<II", data)
    if not mesh and expected > limit:
        raise ValueError("解压后的 XML 超出读取上限")
    if magic == 0x184D2204:
        from lz4.frame import LZ4FrameDecompressor
        raw = LZ4FrameDecompressor().decompress(data[4:], max_length=limit)
    elif magic == 0xFD2FB528:
        from zstandard import ZstdDecompressor
        with ZstdDecompressor(max_window_size=131072).stream_reader(io.BytesIO(data[4:])) as reader:
            raw = reader.read(limit)
    elif data[4] == 0x5D:
        decoder = lzma.LZMADecompressor(format=lzma.FORMAT_ALONE, memlimit=128 * 1024 * 1024)
        raw = decoder.decompress(data[4:9]+struct.pack("<Q",expected)+data[9:],max_length=limit)
    else:
        return data[:limit]
    if len(raw) != min(limit, expected):
        raise ValueError("资源长度不符")
    return raw


def _header(data):
    magic, version, lods = struct.unpack_from("<4sII", data)
    if magic != b"RMV2" or version not in (5,6,7,8) or not 1 <= lods <= 100:
        raise ValueError("未知 RMV2 文件头")
    if version == 5:
        name = struct.unpack_from("256s",data,12)[0].decode("utf-16-le")
    else:
        name = struct.unpack_from("128s",data,12)[0].split(b"\0",1)[0].decode("utf8")
    return version,lods,name.split("\0",1)[0].strip()


def _references(data, assets, slots):
    text = data.decode("utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
    if "<!DOCTYPE" in text or "<!ENTITY" in text:
        raise ValueError("不支持 DTD")
    for elem in ET.fromstring(text).iter():
        tag = elem.tag.rsplit("}",1)[-1].lower()
        if tag == "slot" and elem.get("name"):
            slots.add(elem.get("name")[:80])
        if tag == "geometry" and elem.text:
            yield _norm(elem.text)
        if elem.get("model"):
            yield _norm(elem.get("model"))
        if elem.get("definition"):
            yield _vmd(elem.get("definition"),assets)


def _animation(catalog,key):
    if "battle_animations_table" in catalog.blocked:
        return ""
    return catalog.row("battle_animations_table",key).get("skeleton","")


def _variants(catalog, unit):
    ids = (unit["id"], unit.get("land"))
    if hasattr(catalog,"variant_cards"):
        rows = (r for key in ids for r in catalog.variant_cards.get(key,{}).values())
    else:
        rows = (r for r in catalog.rows("unit_variants") if r["unit"] in ids)
    return sorted({r["variant"] for r in rows if r.get("variant")})


def _entry(catalog,key):
    row = catalog.row("variants",key) if "variants" not in catalog.blocked else {}
    return _vmd(row.get("variant_filename") or key, catalog.model_assets)


def describe_unit(catalog,unit):
    """Inspect only the selected template. Includes faction-specific variants."""
    assets = catalog.model_assets
    main = catalog.row("main_units",unit["id"])
    land = catalog.row("land_units",unit.get("land") or main.get("land_unit"))
    animation = land.get("man_animation") or ""
    expected = _animation(catalog,animation)
    variants = _variants(catalog,unit)
    lines = ["外观变体 · "+("、".join(variants[:8]) or "未找到"),
             "动画引用 · "+(animation or "未找到")+" · 动画骨骼 "+(expected or "未验证")]
    mount = land.get("mount") or main.get("mount")
    if mount:
        row = catalog.row("mounts",mount) if "mounts" not in catalog.blocked else {}
        lines.append("坐骑 · "+mount+" · 动画 "+(row.get("animation") or "未验证")+
                     " · 外观 "+(row.get("variant") or "未验证"))
    pending, seen, slots, skeletons = deque(), set(), set(), set()
    models, warnings = [], []
    for key in variants:
        pending.append(_entry(catalog,key))
    if not variants:
        warnings.append("未找到单位外观引用，模型未验证。")
    while pending and len(seen) < MAX_REFS:
        path = pending.popleft()
        if path in seen:
            continue
        seen.add(path)
        if path not in assets:
            warnings.append("未定位 · "+path[:250])
            continue
        try:
            if path.endswith(RMV):
                version,lods,skeleton = _header(_resource(assets[path],True))
                models.append(path)
                if skeleton:
                    skeletons.add(skeleton)
                if len(models) <= 8:
                    lines.append(f"{posixpath.basename(path)} · RMV2 v{version} · {lods} 级 LOD · {skeleton or '无骨骼名'}")
            elif path.endswith((VMD,WS)):
                for ref in _references(_resource(assets[path],False),assets,slots):
                    if len(pending) >= MAX_REFS:
                        warnings.append("引用数量超出预检上限，仅检查部分资源。")
                        break
                    if ref not in seen and ref not in pending:
                        pending.append(ref)
        except Exception as error:
            # Optional codecs raise platform-specific exceptions. Keep DB editing available.
            warnings.append(f"读取失败 · {path[:200]} · {type(error).__name__}")
    if pending:
        warnings.append("存在未检查的外观引用。")
    if slots:
        lines.append("外观槽位 · "+"、".join(sorted(slots)[:32]))
    lines.append(f"读取模型头 {len(models)} 个 · 骨骼 "+("、".join(sorted(skeletons)) or "未验证"))
    if expected and skeletons and expected.lower() not in {s.lower() for s in skeletons}:
        warnings.append("网格骨骼名与动画表未匹配，请复核主体、装备及骑乘形态。")
    if not models and variants:
        warnings.append("未读取到网格文件头，无法验证模型骨骼。")
    lines.append("仅核对引用及文件头，未验证动画播放。")
    return {"id":unit["id"], "animation":animation, "animationSkeleton":expected,
            "variants":variants,"models":models,"skeletons":sorted(skeletons),
            "lines":lines,"warnings":warnings[:10]}


def summary(catalog):
    """Report DB coverage without reading every XML resource or mesh."""
    counts = Counter(posixpath.splitext(k)[1] for k in catalog.model_assets)
    animations = {r["key"]:r["skeleton"] for r in catalog.rows("battle_animations_table")}
    units = [u for u in catalog.describe()["units"] if not u.get("character")]
    refs = Counter(catalog.row("land_units",u["land"]).get("man_animation","") for u in units)
    skeletons = Counter()
    for key,count in refs.items():
        if animations.get(key):
            skeletons[animations[key]] += count
    linked, unresolved = 0, []
    for unit in units:
        variants = _variants(catalog,unit)
        if variants:
            linked += 1
            if not any(_entry(catalog,k) in catalog.model_assets for k in variants):
                unresolved.append(unit["id"])
    return ["原版模型索引（仅统计路径，选中时读取网格头）",
            f"VMD {counts[VMD]} · WSMODEL {counts[WS]} · RMV2 {counts[RMV]} · 动画包 {counts['.animpack']}",
            f"普通单位 {len(units)} · 有外观引用 {linked} · 无外观引用 {len(units)-linked}",
            f"有外观引用但未定位 VMD {len(unresolved)} 个单位 " + "、".join(unresolved[:12]),
            f"已解析动画表 {len(animations)} 行 · 关联动画骨骼 {sum(skeletons.values())} 个单位 · 未验证 {len(units)-sum(skeletons.values())}",
            "动画骨骼统计（按单位） · "+("、".join(f"{k} × {n}" for k,n in skeletons.most_common()) or "未验证")]
