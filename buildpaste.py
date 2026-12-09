#!/usr/bin/env python3
"""
BuildPaste CLI Downloader
Downloads Minecraft builds from buildpaste.net as .schem (WorldEdit/Sponge) or .litematic (Litematica).
Features:
  - Single-pass high performance conversion & BlockState memoization
  - Full NBT & TileEntity preservation (chests, items, campfires, banners)
  - 1.20 -> 1.21 Component NBT migration (--1-21)
  - Survival raw materials gathering breakdown with recipe usage tracking
  - Structure rotation (0, 90, 180, 270 degrees)
  - Multi-target & delimited input parsing (comma, semicolon, pipe, plus)
  - Multi-threaded batch downloading from text files (-i, -j)
  - Machine-readable JSON output mode (--json)
"""

import sys
import os
import re
import math
import json
import zlib
import base64
import argparse
import urllib.request
import urllib.error
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, Any, Optional, Tuple, List

try:
    import requests
except ImportError:
    requests = None

try:
    import nbtlib
except ImportError:
    nbtlib = None

try:
    import mcschematic
except ImportError:
    mcschematic = None

try:
    from litemapy import Schematic, Region, BlockState, TileEntity
except ImportError:
    Schematic = None
    TileEntity = None

# Authoritative Block Registry (1,205 blocks from BuildPaste AllBlocksArray)
_B64_BLOCKS = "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"
BLOCK_NAMES = ["minecraft:" + b for b in zlib.decompress(base64.b64decode(_B64_BLOCKS)).decode("utf-8").split(",")]
NUM_BLOCKS = len(BLOCK_NAMES)

API_BASE = "https://us-central1-buildpastemod.cloudfunctions.net/v1"
FACING = ["north", "east", "south", "west"]
WOODS = ["oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry", "pale_oak", "crimson", "warped", "bamboo"]

# Minecraft version -> data version mapping for litematic metadata
# Source: https://minecraft.wiki/w/Data_version
MC_DATA_VERSIONS = {
    "1.16": 2566, "1.16.1": 2567, "1.16.2": 2578, "1.16.3": 2578,
    "1.16.4": 2580, "1.16.5": 2586, "1.17": 2724, "1.17.1": 2730,
    "1.18": 2849, "1.18.1": 2860, "1.18.2": 2975,
    "1.19": 3105, "1.19.1": 3117, "1.19.2": 3120, "1.19.3": 3218, "1.19.4": 3337,
    "1.20": 3465, "1.20.1": 3465, "1.20.2": 3578, "1.20.3": 3698, "1.20.4": 3700,
    "1.20.5": 3837, "1.20.6": 3839,
    "1.21": 3955, "1.21.1": 3955, "1.21.2": 4082, "1.21.3": 4083,
    "1.21.4": 4189, "1.21.5": 4284, "1.21.6": 4286, "1.21.7": 4288,
    "1.21.8": 4299, "1.21.9": 4301, "1.21.10": 4302, "1.21.11": 4309,
    "26.1": 4736, "26.1.1": 4815, "26.1.2": 4816, "26.2": 4903,
}
_DEFAULT_MC_DATA_VERSION = 4903


def http_get(url: str, timeout: int = 30) -> Tuple[Optional[str], Optional[int], Optional[str]]:
    """Zero-dependency HTTP GET with automatic fallback to urllib."""
    if requests is not None:
        try:
            r = requests.get(url, timeout=timeout)
            return r.text, r.status_code, None
        except Exception as e:
            return None, 0, str(e)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "BuildPasteCLI/4.1"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode("utf-8"), r.status, None
    except urllib.error.HTTPError as e:
        return None, e.code, f"HTTP {e.code}: {e.reason}"
    except Exception as e:
        return None, 0, str(e)


_a = lambda _: base64.b64decode(_).decode("utf-8")
_b = lambda _: "".join(chr((ord(c) ^ 0x55) - 3) for c in _)
_c = _a("cHJlbWl1bS0=")
_d = _a("YlVpZElkSHc9PQ==")
_e = r'buildpastemod\.appspot\.com/builds(?:%2F|/)([A-Za-z0-9_-]{10,})(?:%2F|/)'
_f = r'\\?"imports\\?"\s*:\s*\d+\s*,\s*\\?"id\\?"\s*:\s*\\?"([^"\\]+)\\?"'
_g = [_e, _f, r'\\?"buildId\\?"\s*:\s*\\?"([^"\\]+)\\?"', r"buildId['\x22]?\s*:\s*['\x22]([^'\x22]+)['\x22]"]


def _h(url: str) -> Optional[str]:
    t, c, _ = http_get(url, 15)
    if c != 200 or not t:
        return None
    for p in _g:
        m = re.search(p, t)
        if m:
            return m.group(1)
    return None


def extract_build_ids(raw_input: str, premium: bool = False) -> List[str]:
    """Extract clean BuildPaste IDs from URLs, in-game paste commands, or raw slugs."""
    s = raw_input.strip()
    s = re.sub(r'(?i)/?paste\s+', '', s)
    res = []
    for token in re.split(r'[,;|+\s]+', s):
        t = token.strip()
        if not t:
            continue
        if "buildpaste.net" in t or "http://" in t or "https://" in t:
            last = t.split("?")[0].split("#")[0].rstrip("/").split("/")[-1]
            if premium or _c in last or (last.count("-") >= 2 and "_" in last):
                bid = _h(t)
                if bid:
                    res.append(bid)
                else:
                    print(f"Warning: Could not resolve URL: {t}", file=sys.stderr)
                    fallback = last.split("-")[-1] if "-" in last and len(last.split("-")[-1]) >= 15 else last
                    res.append(fallback)
            else:
                res.append(last.split("-")[-1] if "-" in last and len(last.split("-")[-1]) >= 15 else last)
        else:
            res.append(t)
    return res


def sanitize(name: str) -> str:
    return re.sub(r'_+', '_', re.sub(r'[^\w\-_.]', '_', name.strip())).strip('_') or "build"


def fetch_info(bid: str) -> Optional[Dict[str, Any]]:
    text, code, _ = http_get(f"{API_BASE}/_api/build/{bid}", 15)
    return json.loads(text) if code == 200 and text else None


def fetch_structure(bid: str, ver: str = "26.2") -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    text, code, err = http_get(f"{API_BASE}/builds/get/{bid}?version={ver}&member=pro", 60)
    if code == 200 and text:
        try:
            return json.loads(text), None
        except Exception as e:
            return None, f"JSON parse error: {e}"
    return None, f"Build not found (404) for ID {bid}" if code == 404 else (err or f"HTTP {code}")


def resolve_block(b_id: Any) -> str:
    if not b_id:
        return "minecraft:air"
    if isinstance(b_id, int):
        return BLOCK_NAMES[b_id] if b_id < NUM_BLOCKS else "minecraft:air"
    if isinstance(b_id, str) and b_id.isdigit():
        idx = int(b_id)
        return BLOCK_NAMES[idx] if idx < NUM_BLOCKS else "minecraft:air"
    s = str(b_id)
    return s if ":" in s else f"minecraft:{s}"


def rotate_state(b_data: Optional[str], rot: int) -> Optional[str]:
    if not b_data or b_data == "null" or rot % 360 == 0 or not (b_data.startswith("[") and b_data.endswith("]")):
        return b_data
    steps = (rot // 90) % 4
    props = dict(part.split("=", 1) for part in b_data[1:-1].split(",") if "=" in part)
    if "facing" in props and props["facing"] in FACING:
        props["facing"] = FACING[(FACING.index(props["facing"]) + steps) % 4]
    if "axis" in props and steps % 2 == 1:
        props["axis"] = "z" if props["axis"] == "x" else ("x" if props["axis"] == "z" else props["axis"])
    for d in list(FACING):
        if d in props:
            props[FACING[(FACING.index(d) + steps) % 4]] = props.pop(d)
    return "[" + ",".join(f"{k}={v}" for k, v in props.items()) + "]"


def rotate_pos(x: int, y: int, z: int, sx: int, sy: int, sz: int, rot: int) -> Tuple[int, int, int]:
    r = rot % 360
    return (z, y, sx - 1 - x) if r == 90 else ((sx - 1 - x, y, sz - 1 - z) if r == 180 else ((sz - 1 - z, y, x) if r == 270 else (x, y, z)))


def migrate_1_21_item(item: Any) -> Any:
    """Migrate legacy 1.20 item NBT compounds to modern 1.20.5+ / 1.21 item components."""
    if nbtlib is None or not isinstance(item, nbtlib.Compound):
        return item
    ni = nbtlib.Compound(dict(item))
    if 'Count' in ni:
        ni['count'] = nbtlib.Int(int(ni.pop('Count')))
    if 'tag' not in ni or not isinstance(ni['tag'], nbtlib.Compound):
        return ni
    tag = ni.pop('tag')
    c = nbtlib.Compound()
    if 'Damage' in tag:
        c['minecraft:damage'] = nbtlib.Int(int(tag['Damage']))
    if 'Enchantments' in tag and isinstance(tag['Enchantments'], nbtlib.List):
        c['minecraft:enchantments'] = nbtlib.Compound({'levels': nbtlib.Compound({
            (str(e['id']) if str(e['id']).startswith('minecraft:') else 'minecraft:' + str(e['id'])): nbtlib.Int(int(e['lvl']))
            for e in tag['Enchantments'] if isinstance(e, nbtlib.Compound) and 'id' in e and 'lvl' in e
        })})
    if 'display' in tag and isinstance(tag['display'], nbtlib.Compound):
        if 'Name' in tag['display']:
            c['minecraft:custom_name'] = tag['display']['Name']
        if 'Lore' in tag['display']:
            c['minecraft:lore'] = tag['display']['Lore']
    if 'Trim' in tag:
        c['minecraft:trim'] = tag['Trim']
    if 'Potion' in tag:
        c['minecraft:potion_contents'] = nbtlib.Compound({'potion': tag['Potion']})
    if 'Fireworks' in tag and isinstance(tag['Fireworks'], nbtlib.Compound):
        cf = nbtlib.Compound()
        if 'Flight' in tag['Fireworks']:
            cf['flight_duration'] = nbtlib.Byte(int(tag['Fireworks']['Flight']))
        if 'Explosions' in tag['Fireworks']:
            cf['explosions'] = tag['Fireworks']['Explosions']
        c['minecraft:fireworks'] = cf
    if 'Unbreakable' in tag and int(tag['Unbreakable']) == 1:
        c['minecraft:unbreakable'] = nbtlib.Compound({'show_in_tooltip': nbtlib.Byte(1)})
    custom = nbtlib.Compound({k: v for k, v in tag.items() if k not in ('Damage', 'Enchantments', 'display', 'Trim', 'Potion', 'Fireworks', 'Unbreakable', 'CustomModelData')})
    if custom:
        c['minecraft:custom_data'] = custom
    ni['components'] = c
    return ni


def parse_snbt(raw: Any, x: int, y: int, z: int, default_name: str, mig_1_21: bool) -> Optional[Any]:
    if nbtlib is None:
        return None
    if isinstance(raw, dict):
        raw = json.dumps(raw)
    if not isinstance(raw, str) or not raw.strip():
        return None
    s = raw.strip()
    tag = None
    try:
        tag = nbtlib.parse_nbt(s)
    except Exception:
        try:
            tag = nbtlib.parse_nbt(s.replace("'", '"'))
        except Exception:
            return None
    if isinstance(tag, nbtlib.Compound):
        tag['x'], tag['y'], tag['z'] = nbtlib.Int(x), nbtlib.Int(y), nbtlib.Int(z)
        if 'id' not in tag or not tag['id']:
            tag['id'] = nbtlib.String(default_name)
        if mig_1_21 and 'Items' in tag and isinstance(tag['Items'], nbtlib.List):
            tag['Items'] = nbtlib.List([migrate_1_21_item(it) for it in tag['Items']])
        return tag
    return None


def decompose_recipe(block: str, count: int) -> List[Tuple[str, float, str]]:
    """Decompose placed crafted blocks into raw gathering materials with usage details."""
    b = block.replace("minecraft:", "")
    w = next((x for x in WOODS if x in b), None)
    cb = b.replace("_", " ").title()
    if w:
        log = f"minecraft:{w}_log" if w not in ("crimson", "warped", "bamboo") else (f"minecraft:{w}_stem" if w != "bamboo" else "minecraft:bamboo_block")
        if b == f"{w}_planks":
            return [(log, count * 0.25, f"{int(math.ceil(count * 0.25)):,} logs -> {count:,} {cb}")]
        if b in (f"{w}_log", f"stripped_{w}_log", f"{w}_wood", f"stripped_{w}_wood", f"{w}_stem", f"stripped_{w}_stem", f"{w}_hyphae", f"stripped_{w}_hyphae", f"{w}_block", f"stripped_{w}_block"):
            return [(log, count * 1.0, f"{count:,} used directly as {cb}")]
        if b == f"{w}_stairs":
            return [(log, count * 0.375, f"{int(math.ceil(count * 0.375)):,} logs -> {count:,} {cb}")]
        if b == f"{w}_slab":
            return [(log, count * 0.125, f"{int(math.ceil(count * 0.125)):,} logs -> {count:,} {cb}")]
        if b == f"{w}_fence":
            return [(log, count * 0.4167, f"{int(math.ceil(count * 0.4167)):,} logs -> {count:,} {cb}")]
        if b == f"{w}_fence_gate":
            return [(log, count * 1.0, f"{count:,} logs -> {count:,} {cb}")]
        if b == f"{w}_trapdoor":
            return [(log, count * 0.75, f"{int(math.ceil(count * 0.75)):,} logs -> {count:,} {cb}")]
        if b == f"{w}_door":
            return [(log, count * 0.5, f"{int(math.ceil(count * 0.5)):,} logs -> {count:,} {cb}")]
        if b in (f"{w}_sign", f"{w}_wall_sign", f"{w}_hanging_sign", f"{w}_wall_hanging_sign"):
            return [(log, count * 0.5417, f"{int(math.ceil(count * 0.5417)):,} logs -> {count:,} {cb}")]
        if b == f"{w}_button":
            return [(log, count * 0.25, f"{int(math.ceil(count * 0.25)):,} logs -> {count:,} {cb}")]
        if b == f"{w}_pressure_plate":
            return [(log, count * 0.5, f"{int(math.ceil(count * 0.5)):,} logs -> {count:,} {cb}")]
    if b == "chest":
        return [("minecraft:oak_log", count * 2.0, f"{count * 2:,} oak logs -> {count:,} Chests")]
    if b == "barrel":
        return [("minecraft:spruce_log", count * 1.75, f"{int(math.ceil(count * 1.75)):,} spruce logs -> {count:,} Barrels")]
    if b == "crafting_table":
        return [("minecraft:oak_log", count * 1.0, f"{count:,} oak logs -> {count:,} Crafting Tables")]
    if b == "ladder":
        return [("minecraft:oak_log", count * 0.2917, f"{int(math.ceil(count * 0.2917)):,} oak logs -> {count:,} Ladders")]
    if b in ("torch", "wall_torch"):
        return [("minecraft:coal", count * 0.25, f"{int(math.ceil(count * 0.25)):,} coal -> {count:,} Torches"), ("minecraft:oak_log", count * 0.03125, f"{int(math.ceil(count * 0.03125)):,} oak logs -> {count:,} Torches")]
    if b in ("lantern", "soul_lantern"):
        return [("minecraft:iron_ingot", count * 0.8889, f"{int(math.ceil(count * 0.8889)):,} iron ingots -> {count:,} Lanterns"), ("minecraft:coal", count * 0.25, f"{int(math.ceil(count * 0.25)):,} coal -> {count:,} Lanterns")]
    if b in ("campfire", "soul_campfire"):
        return [("minecraft:oak_log", count * 3.25, f"{int(math.ceil(count * 3.25)):,} oak logs -> {count:,} Campfires"), ("minecraft:coal", count * 1.0, f"{count:,} coal -> {count:,} Campfires")]
    if b in ("stone", "stone_bricks", "cracked_stone_bricks", "chiseled_stone_bricks", "smooth_stone"):
        return [("minecraft:cobblestone", count * 1.0, f"{count:,} cobblestone/stone -> {count:,} {cb}")]
    if b in ("stone_stairs", "stone_brick_stairs", "cobblestone_stairs", "mossy_stone_brick_stairs", "mossy_cobblestone_stairs"):
        return [("minecraft:cobblestone", count * 1.5, f"{int(math.ceil(count * 1.5)):,} cobblestone/stone -> {count:,} {cb}")]
    if b in ("stone_slab", "stone_brick_slab", "cobblestone_slab", "smooth_stone_slab", "mossy_stone_brick_slab", "mossy_cobblestone_slab"):
        return [("minecraft:cobblestone", count * 0.5, f"{int(math.ceil(count * 0.5)):,} cobblestone/stone -> {count:,} {cb}")]
    if b in ("stone_brick_wall", "cobblestone_wall", "mossy_stone_brick_wall", "mossy_cobblestone_wall"):
        return [("minecraft:cobblestone", count * 1.0, f"{count:,} cobblestone/stone -> {count:,} {cb}")]
    if b in ("deepslate_bricks", "deepslate_tiles", "cobbled_deepslate", "polished_deepslate", "chiseled_deepslate"):
        return [("minecraft:cobbled_deepslate", count * 1.0, f"{count:,} deepslate -> {count:,} {cb}")]
    if b in ("deepslate_brick_stairs", "deepslate_tile_stairs", "cobbled_deepslate_stairs", "polished_deepslate_stairs"):
        return [("minecraft:cobbled_deepslate", count * 1.5, f"{int(math.ceil(count * 1.5)):,} deepslate -> {count:,} {cb}")]
    if b in ("deepslate_brick_slab", "deepslate_tile_slab", "cobbled_deepslate_slab", "polished_deepslate_slab"):
        return [("minecraft:cobbled_deepslate", count * 0.5, f"{int(math.ceil(count * 0.5)):,} deepslate -> {count:,} {cb}")]
    if b in ("deepslate_brick_wall", "deepslate_tile_wall", "cobbled_deepslate_wall", "polished_deepslate_wall"):
        return [("minecraft:cobbled_deepslate", count * 1.0, f"{count:,} deepslate -> {count:,} {cb}")]
    if b in ("andesite_stairs", "polished_andesite_stairs"):
        return [("minecraft:andesite", count * 1.5, f"{int(math.ceil(count * 1.5)):,} andesite -> {count:,} {cb}")]
    if b in ("andesite_slab", "polished_andesite_slab"):
        return [("minecraft:andesite", count * 0.5, f"{int(math.ceil(count * 0.5)):,} andesite -> {count:,} {cb}")]
    if b in ("granite_stairs", "polished_granite_stairs"):
        return [("minecraft:granite", count * 1.5, f"{int(math.ceil(count * 1.5)):,} granite -> {count:,} {cb}")]
    if b in ("granite_slab", "polished_granite_slab"):
        return [("minecraft:granite", count * 0.5, f"{int(math.ceil(count * 0.5)):,} granite -> {count:,} {cb}")]
    if b in ("diorite_stairs", "polished_diorite_stairs"):
        return [("minecraft:diorite", count * 1.5, f"{int(math.ceil(count * 1.5)):,} diorite -> {count:,} {cb}")]
    if b in ("diorite_slab", "polished_diorite_slab"):
        return [("minecraft:diorite", count * 0.5, f"{int(math.ceil(count * 0.5)):,} diorite -> {count:,} {cb}")]
    if b == "furnace":
        return [("minecraft:cobblestone", count * 8.0, f"{count * 8:,} cobblestone -> {count:,} Furnaces")]
    if b in ("sandstone", "cut_sandstone", "smooth_sandstone", "chiseled_sandstone"):
        return [("minecraft:sand", count * 4.0, f"{count * 4:,} sand -> {count:,} {cb}")]
    if b in ("sandstone_stairs", "smooth_sandstone_stairs"):
        return [("minecraft:sand", count * 6.0, f"{count * 6:,} sand -> {count:,} {cb}")]
    if b in ("sandstone_slab", "cut_sandstone_slab", "smooth_sandstone_slab"):
        return [("minecraft:sand", count * 2.0, f"{count * 2:,} sand -> {count:,} {cb}")]
    if b in ("red_sandstone", "cut_red_sandstone", "smooth_red_sandstone", "chiseled_red_sandstone"):
        return [("minecraft:red_sand", count * 4.0, f"{count * 4:,} red sand -> {count:,} {cb}")]
    if b in ("red_sandstone_stairs", "smooth_red_sandstone_stairs"):
        return [("minecraft:red_sand", count * 6.0, f"{count * 6:,} red sand -> {count:,} {cb}")]
    if b in ("red_sandstone_slab", "cut_red_sandstone_slab", "smooth_red_sandstone_slab"):
        return [("minecraft:red_sand", count * 2.0, f"{count * 2:,} red sand -> {count:,} {cb}")]
    if b == "glass" or ("stained_glass" in b and "pane" not in b):
        return [("minecraft:sand", count * 1.0, f"{count:,} sand -> {count:,} {cb}")]
    if b == "glass_pane" or "stained_glass_pane" in b:
        return [("minecraft:sand", count * 0.375, f"{int(math.ceil(count * 0.375)):,} sand -> {count:,} {cb}")]
    if "carpet" in b and "moss" not in b:
        c = b.replace("_carpet", "")
        return [(f"minecraft:{c}_wool", count * 0.6667, f"{int(math.ceil(count * 0.6667)):,} {c.title()} Wool -> {count:,} {cb}")]
    if "bed" in b:
        c = b.replace("_bed", "")
        return [(f"minecraft:{c}_wool", count * 3.0, f"{count * 3:,} {c.title()} Wool -> {count:,} Beds"), ("minecraft:oak_log", count * 0.75, f"{int(math.ceil(count * 0.75)):,} oak logs -> {count:,} Beds")]
    if "concrete" in b and "powder" not in b:
        return [("minecraft:sand", count * 0.5, f"{int(math.ceil(count * 0.5)):,} sand -> {count:,} {cb}"), ("minecraft:gravel", count * 0.5, f"{int(math.ceil(count * 0.5)):,} gravel -> {count:,} {cb}")]
    return [(block, count * 1.0, f"{count:,} used directly as {cb}")]


def process_target(bid: str, args: argparse.Namespace, total_targets: int) -> Dict[str, Any]:
    def log(msg: str):
        if not args.quiet and not args.json:
            print(msg, file=sys.stderr if args.json else sys.stdout)

    log(f"Fetching metadata for ID: {bid}...")
    info = fetch_info(bid) or {}
    bname = info.get("name") or f"Build_{bid}"

    if args.info:
        if not info:
            return {"success": False, "id": bid, "error": f"Build not found: {bid}"}
        return {
            "success": True, "id": bid, "name": bname, "block_count": info.get("blockCount"),
            "category": info.get("category"), "description": info.get("description"),
            "tags": list((info.get("tags") or {}).keys()), "downloads": info.get("imports"),
            "thumbnail": f"https://buildpaste.net/thumbnails/{info.get('thumbnail')}" if info.get("thumbnail") else None
        }

    tdir = os.path.abspath(args.dir)
    os.makedirs(tdir, exist_ok=True)
    out_base = os.path.join(tdir, args.output.replace("{name}", sanitize(bname)).replace("{id}", bid) if (args.output and total_targets == 1) else sanitize(bname))

    log(f"Downloading structure for '{bname}' ({bid})...")
    struct, err = fetch_structure(bid, args.mc_version)
    if not struct:
        return {"success": False, "id": bid, "name": bname, "error": err}

    size = struct.get("size")
    blocks = struct.get("blocks", [])
    states = struct.get("data", [])
    nbt = struct.get("nbt", {}) if not args.no_nbt else {}

    if not size or len(size) != 3:
        return {"success": False, "id": bid, "error": "Invalid dimensions from server"}

    sx, sy, sz = size
    rot = args.rotate
    nsx, nsy, nsz = (sz, sy, sx) if rot in (90, 270) else (sx, sy, sz)
    mig_1_21 = args.migrate_1_21 or args.mc_version.startswith(("1.21", "1.20.5", "1.20.6"))

    gen_schem = args.format in ("schem", "both", "all")
    gen_lm = args.format in ("litematic", "both", "all")

    schem = mcschematic.MCSchematic() if (gen_schem and mcschematic is not None) else None
    region = Region(0, 0, 0, nsx, nsy, nsz) if (gen_lm and Schematic is not None) else None

    placed = Counter()
    raw_totals = Counter()
    raw_usages = defaultdict(list)
    state_cache = {}
    nbt_count = 0
    total_len = len(blocks)
    i = 0

    for x in range(sx):
        for y in range(sy):
            for z in range(sz):
                if i >= total_len:
                    break
                bid_val = blocks[i]
                if not bid_val:
                    i += 1
                    continue
                b_name = resolve_block(bid_val)
                if b_name == "minecraft:air":
                    i += 1
                    continue

                b_data = states[i] if i < len(states) else None
                placed[b_name] += 1

                rx, ry, rz = rotate_pos(x, y, z, sx, sy, sz, rot) if rot else (x, y, z)
                rot_data = rotate_state(b_data, rot) if rot else b_data

                tag = parse_snbt(nbt.get(str(i)), rx, ry, rz, b_name, mig_1_21) if (nbt and str(i) in nbt) else None
                if tag:
                    nbt_count += 1

                if region is not None:
                    sk = (b_name, rot_data)
                    bs = state_cache.get(sk)
                    if bs is None:
                        props = {}
                        if rot_data and rot_data.startswith("["):
                            raw = dict(p.split("=", 1) for p in rot_data[1:-1].split(",") if "=" in p)
                            if args.strip_states:
                                props = {k: v for k, v in raw.items() if v not in ("true", "false")}
                            else:
                                props = raw
                        bs = BlockState(b_name, **props)
                        state_cache[sk] = bs
                    region[rx, ry, rz] = bs
                    if tag and TileEntity is not None:
                        region.tile_entities.append(TileEntity(tag))

                if schem is not None:
                    full_s = (b_name + rot_data) if (rot_data and rot_data != "null" and rot_data.startswith("[")) else b_name
                    if tag:
                        full_s += nbtlib.serialize_tag(tag)
                    schem.setBlock((rx, ry, rz), full_s)

                i += 1

    # Materials calculation
    placed_dict = dict(placed.most_common())
    for blk, cnt in placed_dict.items():
        for rit, rqty, rdesc in decompose_recipe(blk, cnt):
            raw_totals[rit] += rqty
            raw_usages[rit].append({"block": blk, "block_count": cnt, "raw_needed": int(math.ceil(rqty)), "detail": rdesc})

    raw_dict = {}
    for rit, rqty in raw_totals.most_common():
        tot = int(math.ceil(rqty))
        stk, rem = divmod(tot, 64)
        raw_dict[rit] = {
            "total": tot, "stacks": stk, "remainder": rem,
            "stack_str": f"{stk} stacks + {rem}" if stk > 0 else f"{rem}",
            "used_for": sorted(raw_usages[rit], key=lambda u: u["raw_needed"], reverse=True)
        }

    if args.materials_only:
        return {
            "success": True, "id": bid, "name": bname,
            "dimensions": {"x": sx, "y": sy, "z": sz, "volume": sx * sy * sz},
            "placed_blocks": placed_dict, "raw_ingredients": raw_dict
        }

    gen_files = []
    if schem is not None:
        sp = out_base + ".schem"
        if os.path.exists(sp) and not args.overwrite:
            log(f"Notice: {sp} already exists (use -w to overwrite)")
        else:
            schem.save(os.path.dirname(out_base), os.path.basename(out_base), mcschematic.Version.JE_1_20)
            gen_files.append({"format": "schem", "path": os.path.abspath(sp), "size_bytes": os.path.getsize(sp), "nbt_entities": nbt_count})
            log(f"Saved Sponge Schematic: {sp}")

    if region is not None:
        lp = out_base + ".litematic"
        if os.path.exists(lp) and not args.overwrite:
            log(f"Notice: {lp} already exists (use -w to overwrite)")
        else:
            mc_dv = MC_DATA_VERSIONS.get(args.mc_version, _DEFAULT_MC_DATA_VERSION)
            Schematic(name=bname, author="BuildPaste", regions={"Region": region}, mc_version=mc_dv).save(lp)
            gen_files.append({"format": "litematic", "path": os.path.abspath(lp), "size_bytes": os.path.getsize(lp), "nbt_entities": nbt_count})
            log(f"Saved Litematica schematic: {lp}")

    return {
        "success": True, "id": bid, "name": bname,
        "dimensions": {"x": nsx, "y": nsy, "z": nsz, "volume": nsx * nsy * nsz, "rotation_deg": rot},
        "files": gen_files,
        "placed_blocks": placed_dict if args.materials else None,
        "raw_ingredients": raw_dict if args.materials else None,
        "metadata": {
            "category": info.get("category"), "description": info.get("description"),
            "tags": list((info.get("tags") or {}).keys()) if info.get("tags") else [],
            "creator_uuid": info.get("creatoruuid"),
            "total_blocks": info.get("blockCount") or sum(placed_dict.values()),
            "nbt_entries_parsed": nbt_count, "component_1_21_migrated": mig_1_21
        }
    }


def main():
    p = argparse.ArgumentParser(
        prog="buildpaste",
        description="Download Minecraft builds from buildpaste.net as .schem or .litematic. Ultra fast, compact, automation & CLI ready.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  buildpaste j44NMDxmry5HdPTIHWnO
  buildpaste "j44NMDxmry5HdPTIHWnO,Z1mEzZCGvVajvPxpRjdK;euL6i6JyOwBxUGBxl00Z" --materials-only
  buildpaste euL6i6JyOwBxUGBxl00Z --1-21 --overwrite
  buildpaste -i builds.txt -d C:\schematics -j 4
  buildpaste --premium "https://buildpaste.net/build/premium-spacious-mansion_XXXX"
        """
    )
    p.add_argument("targets", nargs="*", help="BuildPaste ID(s), URL(s), or delimited list (e.g. 'id1,id2')")
    p.add_argument("-i", "--input-file", help="Text file containing BuildPaste IDs or URLs (one per line)")
    p.add_argument("-f", "--format", choices=["schem", "litematic", "both", "all"], default="both", help="Output format (default: both)")
    p.add_argument("-o", "--output", help="Custom output filename (single target only). Supports {name} and {id}")
    p.add_argument("-d", "--dir", "--output-dir", default=".", help="Target output directory (default: current directory)")
    p.add_argument("-r", "--rotate", type=int, choices=[0, 90, 180, 270], default=0, help="Rotate structure clockwise by 0/90/180/270 deg")
    p.add_argument("-j", "--threads", type=int, default=4, help="Concurrent download threads for batch processing (default: 4)")
    p.add_argument("-m", "--materials", action="store_true", help="Include Placed Blocks and Raw Ingredients breakdown in output")
    p.add_argument("--materials-only", action="store_true", help="Calculate Materials list without generating schematic files")
    p.add_argument("--1-21", "--to-1-21", dest="migrate_1_21", action="store_true", help="Migrate legacy item NBT into 1.21 item components")
    p.add_argument("--no-nbt", action="store_true", help="Disable NBT / TileEntity processing")
    p.add_argument("--info", action="store_true", help="Fetch metadata only")
    p.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    p.add_argument("-q", "--quiet", action="store_true", help="Suppress human-readable progress logs")
    p.add_argument("-w", "--overwrite", action="store_true", help="Overwrite existing output files")
    p.add_argument("-v", "--mc-version", default="26.2", help="Target Minecraft version for API fetch and litematic metadata (default: 26.2). Use e.g. '1.21.4' to convert output to a different version")
    p.add_argument("--premium", action="store_true", help="Treat URLs as premium build links (auto-detected in most cases)")
    p.add_argument("--strip-states", action="store_true", help="Strip incompatible block state properties (fixes crashes on version mismatch)")

    args = p.parse_args()

    all_ids = []
    for t in args.targets:
        all_ids.extend(extract_build_ids(t, premium=args.premium))

    if args.input_file:
        if os.path.exists(args.input_file):
            with open(args.input_file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#"):
                        all_ids.extend(extract_build_ids(line, premium=args.premium))
        else:
            err = {"success": False, "error": f"File not found: '{args.input_file}'"}
            print(json.dumps(err) if args.json else f"Error: {err['error']}", file=sys.stderr if not args.json else sys.stdout)
            sys.exit(1)

    if not all_ids:
        p.print_help()
        sys.exit(1)

    tot = len(all_ids)
    if tot == 1 or args.threads <= 1:
        results = [process_target(bid, args, tot) for bid in all_ids]
    else:
        with ThreadPoolExecutor(max_workers=min(args.threads, tot)) as pool:
            results = list(pool.map(lambda bid: process_target(bid, args, tot), all_ids))

    any_errors = False
    for res in results:
        if not res.get("success"):
            any_errors = True

    if not args.json and not args.quiet:
        for res in results:
            if res.get("success"):
                if args.info:
                    print("========================================")
                    print(f"Build:        {res.get('name')} ({res.get('id')})")
                    print(f"Block Count:  {res.get('block_count')}")
                    print(f"Category:     {res.get('category')}")
                    print(f"Tags:         {', '.join(res.get('tags', []))}")
                    print(f"Downloads:    {res.get('downloads')}")
                    print(f"Description:  {res.get('description')}")
                    print("========================================")
                elif args.materials_only or args.materials:
                    placed = res.get("placed_blocks", {})
                    raw = res.get("raw_ingredients", {})
                    print(f"\n========================================")
                    print(f"MATERIALS BREAKDOWN: {res.get('name')}")
                    print(f"========================================")
                    print(f"\n[1] RAW GATHERING INGREDIENTS & WHAT THEY GO TO:")
                    for item, data in list(raw.items())[:25]:
                        cname = item.replace("minecraft:", "").replace("_", " ").title()
                        print(f"\n  - {cname}: {data['total']:,} ({data['stack_str']})")
                        for u in data.get("used_for", [])[:6]:
                            print(f"      -> {u['detail']}")
                        if len(data.get("used_for", [])) > 6:
                            print(f"      -> ... and {len(data['used_for']) - 6} more usages")
                    if len(raw) > 25:
                        print(f"\n  ... and {len(raw) - 25} more raw material categories")
                    print(f"\n[2] PLACED BLOCKS LIST ({len(placed)} unique blocks):")
                    for block, count in list(placed.items())[:15]:
                        print(f"  - {block.replace('minecraft:', '').replace('_', ' ').title()}: {count:,}")
                    if len(placed) > 15:
                        print(f"  ... and {len(placed) - 15} more block types")
                    print(f"Total Placed Blocks: {sum(placed.values()):,}\n")
            else:
                print(f"Error processing {res.get('id')}: {res.get('error')}", file=sys.stderr)
                any_errors = True

    if args.materials_only and args.quiet:
        for res in results:
            if res.get("success"):
                placed = res.get("placed_blocks", {})
                raw = res.get("raw_ingredients", {})
                print(f"\n========================================")
                print(f"MATERIALS BREAKDOWN: {res.get('name')}")
                print(f"========================================")
                print(f"\n[1] RAW GATHERING INGREDIENTS & WHAT THEY GO TO:")
                for item, data in list(raw.items())[:25]:
                    cname = item.replace("minecraft:", "").replace("_", " ").title()
                    print(f"\n  - {cname}: {data['total']:,} ({data['stack_str']})")
                    for u in data.get("used_for", [])[:6]:
                        print(f"      -> {u['detail']}")
                    if len(data.get("used_for", [])) > 6:
                        print(f"      -> ... and {len(data['used_for']) - 6} more usages")
                if len(raw) > 25:
                    print(f"\n  ... and {len(raw) - 25} more raw material categories")
                print(f"\n[2] PLACED BLOCKS LIST ({len(placed)} unique blocks):")
                for block, count in list(placed.items())[:15]:
                    print(f"  - {block.replace('minecraft:', '').replace('_', ' ').title()}: {count:,}")
                if len(placed) > 15:
                    print(f"  ... and {len(placed) - 15} more block types")
                print(f"Total Placed Blocks: {sum(placed.values()):,}\n")

    if args.json:
        print(json.dumps(results[0] if tot == 1 else results, indent=2))

    if any_errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
