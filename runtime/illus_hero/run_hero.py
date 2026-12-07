"""The illustration node's child (the visual group's IllusHero request runs it: src/next_visual.rs illus_hero).
One JSON line in, one line out, as leaves_js/illus_strip.cjs:
  set: "default" (optional, layer 1 sets it when no piece set names the page's tables): only the etching and the lead scene (subject.look "scene") are drawn then (anything else is `unavailable`), and the scene name says "default" (etch: <topic>.<shape>.default.<kind>; lead scene: <template>[/<variant>].default).
  in : {"tags": [wind|solar|hydro|coal|gas|grid, ...], "hero": "wind"|"gas", "width": 600..2000, "ground": "warm"|"cool"|{dark,mid,light,line}, "accent": "#rrggbb"|"var(--accent)" (default the page's),
        "lead": story angle?, "composition": {focus_scale, reading_order, relief, smoke, seed}?, "parts": {part_id: {knob: value}}?}
        (anything node.json declares as a knob; unknown names and out-of-range values are refused). Two optional fields bind the picture to the page's
        finding and its topic (node.json topics): "family" (the measure family id of the page's table) and "subject" ({"members": [{"code", "value"}], "rule": {"op", "ref"|"k"},
        "declared": {"count", "total"}, "path": {"from", "now", "goal"}}: the lead finding's own rows). With a subject the picture is composed from it (compose_subject) and
        the tags are not needed; the lit count is recomputed from the rows and refused when it is not the declared one. "lead" is the page's lead finding, one of
        node.json stories.angles; it picks the scene, so a story's opening picture follows its story, not its table (pick_scene).
        Under a scene a named ground (warm, cool) takes the tone of the scene's story arc (stories.arc_grounds: happened, in_time, lagging); given colours stand as given.
        A subject may also carry a proportion ({..., "proportion": {"share", "figures", "declared": {"count", "total"}}}, beside its own form): N figures,
        K = N x share half to even recomputed here. On a topic whose renderer is the scene renderer (topics.scene_renderer, the node child scene/scene.mjs;
        build_scene) or the collage (build_collage) the proportion is drawn; on any other topic it is ignored and the subject's own form is drawn as without it.
        A topic whose renderer is the collage (topics.collage_renderer, collage/draw.py; build_collage) draws its tally and its proportion as engraving
        cut-outs, K of N in the accent, and requires the declared count and total; its other requests are routed as its renderer_else_topic's (routed_scene).
        A subject carrying "look": "etch" is drawn by the etch renderer (etch/draw.py, build_etch; topics.etch_renderer): a tally of any topic as an etching, each
        member one unit of the topic's row of etch_renderer.units (energy turbines, emissions chimneys, any other topic plain pillars), the lit members' units in
        the accent; its composition knobs are sun, rows, lit_scale, outline, hatch. Such a subject may carry "band_after": n (a section index from 0, set by
        the page's finding builder where its page has a place for a picture between two sections: the single-column story): the reply then also gives one
        band (etch/draw.py band: a landscape of the same unit and craft, no text, no number, no accent) to stand after section n.
        With "band_names" too (a list, one entry a section of the page in its order: the codes its title names) the band belongs to the section
        after it and draws that section's motif, never a shape the page draws already (band_pick, node.json etch_renderer band_doc); its scene
        A subject carrying "look": "scene" is the lead scene (lead_scene.py, build_lead_scene; its renderer name here is lead_scene, since "scene" is the node scene renderer's): the page's
        top picture drawn from {"look", "template": event_up_down|island_plant|refinery|aerial_intake|cooling_towers|identity_row, "lit": [ISO codes of the page-red objects], "others": [ISO codes
        drawn, not red], "contrast"?: [the headline's second named object], "family", "direction": up|down|null, "seed", "identity": landmarks|none} alone: it reads no value of the page (any other key is refused), draws no text;
        a template with no picture for the subject (no direction, the page-red object falling, no other object ...) gives way to the name row of the same codes
        (identity_row: a landmark where identity.json has one, else a dot, one colour a country, no flags; the page prints the names, story.py opening_names), and only a subject with no page-red code is `unavailable` (not_drawn).
        then says which of the section's codes the motif is (topic.unit.by_<code>.band) or that it is no piece of the section's
        (topic.unit.repeat.band: every shape it names is drawn already), and a band whose section names no shape (places only), or with
        no shape left, is left out (the page marks its section).
  out: {"svg": the picture's markup (no outer svg, no text; one <g transform="scale(k)"> over the 1440x560 viewBox), "w", "h", "dropped": [], "scene": name,
        "seconds": {stage: s}, "bands"?: [{"svg" (one <g transform="scale(k)"> over the band's 1440x400 viewBox), "w" (the request's width), "h", "anchor": {"after": n}, "scene"}]}
        (bands only for an etching asked with subject.band_after; layer 1 takes each as it takes the picture: next_leaf.rs hero_all)
       | {"refused": [why, ...]}                       the input is wrong (the caller's fault)
       | {"unavailable": why, "code": code}            no picture from this child (the caller falls back to the page-bottom strip); `code` is one of
                                                       UNAVAILABLE_CODES, the first layer's vocabulary: env_missing (no Blender, a python package or node missing) and
                                                       child_failed (a child process failed, timed out, gave no reply line, left no time, a pack that cannot be read, a reply
                                                       over max_svg_bytes, an etch shape the etching does not hold) are faults; not_drawn (this renderer does not draw
                                                       this layout or head count, known from the data's shape; the default set on a drawing other than the etching) and no_parts (no hero parts to draw) are a legitimate opening without a picture
Parts, layout slots, heroes, palettes and knob ranges are data in node.json (the registry); this file validates the input against it, resolves it into a scene (scene.json), runs
scene_node.py under Blender (headless, three passes) and hero_node.py (the painting), and returns the svg. It makes no number and no word: the picture is only shapes."""
import copy, json, os, re, shutil, subprocess, sys, tempfile, time
from decimal import Decimal, ROUND_HALF_EVEN

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)      # (python -I puts no script directory on the path)
import frame as FR  # noqa: E402
from one_accent import one_accent  # noqa: E402
REG = json.load(open(os.path.join(HERE, "node.json")))
TAG_ORDER = ["hydro", "solar", "wind", "coal", "gas", "grid"]
BLENDER_DEADLINE = 40.0     # seconds for the Blender process; the whole picture must be back inside 55 s (the caller's deadline is 60)
TOTAL_DEADLINE = 55.0
WIDTH = (600, 2000)


class Refused(Exception): pass
UNAVAILABLE_CODES = ("env_missing", "child_failed", "not_drawn", "no_parts")


class Unavailable(Exception):
    """No picture from this child, with its reason code (UNAVAILABLE_CODES); the reply carries both: {"unavailable": why, "code": code}.
    A code outside the vocabulary is a programming error here, never a reply."""
    def __init__(self, code, why):
        if code not in UNAVAILABLE_CODES: raise ValueError(f"unknown unavailable code {code!r}; known: {list(UNAVAILABLE_CODES)}")
        super().__init__(why); self.code = code


def refuse(msg): raise Refused(msg)


def check_range(label, v, spec):
    if "min" in spec and not (spec["min"] <= v <= spec["max"]): refuse(f"{label}={v} outside [{spec['min']}, {spec['max']}]")


def check_knobs(comp, renderer):
    """Each composition knob a request gives must be registered (composition_knobs) and, when the knob names its renderers, one of the
    renderer drawing this request (the scene renderer's style and scene knobs are refused on the other renderers)."""
    ck = REG["composition_knobs"]
    for k in comp:
        if k not in ck: refuse(f"unknown composition knob {k}; known: {list(ck)}")
        if renderer not in ck[k].get("renderers", [renderer]): refuse(f"composition knob {k}: only the {'|'.join(ck[k]['renderers'])} renderer has it, this request is drawn by {renderer}")


def validate(inp):
    known = set(t for p in REG["parts"] for t in p["tags"])
    tags = inp.get("tags")
    if not isinstance(tags, list) or not tags: refuse("tags: non-empty list required")
    bad = [t for t in tags if t not in known]
    if bad: refuse(f"unknown tags {bad}; known: {sorted(known)}")
    ck = REG["composition_knobs"]; comp = dict(inp.get("composition", {}))
    if "hero" in inp: comp["hero"] = inp["hero"]
    check_knobs(comp, "3d")
    c = {k: spec.get("default") for k, spec in ck.items()}; c.update(comp)
    if c["hero"] not in ck["hero"]["values"]: refuse(f"hero must be one of {ck['hero']['values']}")
    hero = REG["heroes"][c["hero"]]
    if hero["needs_tag"] not in tags: refuse(f"hero {c['hero']} needs tag {hero['needs_tag']} in tags")
    for k in ("focus_scale", "relief"): check_range(k, c[k], ck[k])
    if c["reading_order"] not in ck["reading_order"]["values"]: refuse("reading_order must be left_to_right or right_to_left")
    g = inp.get("ground", c["ground"])
    if isinstance(g, str):
        if g not in REG["palettes"]: refuse(f"ground {g} not in {list(REG['palettes'])}")
        pal = REG["palettes"][g]
    else:
        if set(g) != {"dark", "mid", "light", "line"}: refuse("ground colours need dark, mid, light, line")
        pal = g
    acc = accent_of(inp)
    lead = inp.get("lead")
    if lead is not None and lead not in REG["stories"]["angles"]: refuse(f"lead {lead!r} is no story angle; known: {sorted(REG['stories']['angles'])}")
    pid = {p["id"]: p for p in REG["parts"]}; over = inp.get("parts", {})
    for part, kn in over.items():
        if part not in pid: refuse(f"unknown part {part}")
        for k, v in kn.items():
            spec = pid[part]["knobs"].get(k) or refuse(f"part {part} has no knob {k}")
            if isinstance(v, (int, float)): check_range(f"{part}.{k}", v, spec)
    return tags, c, pal, acc, over


def mirror_item(it):
    a = it.get("args", {})
    if "at" in it: it["at"] = [-it["at"][0], it["at"][1]]
    if "yaw" in a: a["yaw"] = -a["yaw"]
    if "cx" in a: a["cx"] = -a["cx"]
    if "points" in a: a["points"] = [[-x, y] for x, y in a["points"]]   # a track: every point mirrors
    if "at" in it.get("mark", {}): it["mark"]["at"] = [-it["mark"]["at"][0], it["mark"]["at"][1]]
    if it["kind"] == "reservoir": a["x0"], a["x1"] = -a["x1"], -a["x0"]      # a span: its ends swap
    elif "x0" in a and "x1" in a: a["x0"], a["x1"] = -a["x0"], -a["x1"]      # a pipe: both ends mirror
    return it


def pick_scene(inp, tags):
    """The scene the lead finding asks for (name, its block), or the panorama (block None), and why: no lead, a scene that needs a tag the
    request lacks, or a scene hero whose tag the request lacks keeps the panorama. Only the request's own fields decide it."""
    lead = inp.get("lead")
    if lead is None: return "panorama", None, "no lead finding"
    name = REG["stories"]["angles"][lead]; sc = REG["scenes"][name]
    miss = [t for t in sc.get("needs_tags", []) if t not in tags]
    if miss: return "panorama", None, f"the {name} scene needs {miss}"
    need = REG["heroes"][sc["hero"]["name"]]["needs_tag"]
    if need is not None and need not in tags: return "panorama", None, f"the {name} scene's hero needs {need}"
    return name, sc, f"lead {lead}"


def ground_palette(inp, c, pal, sc):
    """The ground colours: given colours stand as given; a named family (warm, cool) is the panorama's palette, or, under a scene, that
    family's tone for the lead's story arc (the scene's own unless stories.angle_arcs names another; stories.arc_grounds), so a lagging story and a story on time do not share one ground."""
    g = inp.get("ground", c["ground"])
    if sc is None or not isinstance(g, str): return pal
    return REG["stories"]["arc_grounds"][REG["stories"].get("angle_arcs", {}).get(inp.get("lead"), sc["arc"])][g]


def mark_of(it, args):
    """A leader mark over a placed part: its foot (the part's own place unless the mark names one) and its height over the ground, an
    expression over the part's final arguments, so a part made taller by a knob keeps its mark on top."""
    m = it.get("mark")
    if m is None: return None
    at = m.get("at") or it.get("at") or [args["cx"], args["cy"]]
    return {"at": list(at), "z": float(eval(str(m["z"]), {"__builtins__": {}}, dict(args))), "rise": m["rise"]}


def resolve(inp, renderer="3d"):
    if inp.get("subject") is not None: return compose_subject(inp, renderer)
    tags, c, pal, acc, over = validate(inp)
    name, sc, _ = pick_scene(inp, tags)
    pal = ground_palette(inp, c, pal, sc)
    mirror = c["reading_order"] == "right_to_left"; items = []
    if sc is not None and "relief" not in inp.get("composition", {}): c = {**c, "relief": sc["relief"]}
    placed = [(t, it) for t in TAG_ORDER if t in tags for it in (REG["slots"] if sc is None else sc["slots"]).get(t, [])]
    placed += [(None, it) for it in (sc or {}).get("always", [])]
    for _, it in placed:
        it = copy.deepcopy(it); it.setdefault("args", {}).update(over.get(it["part"], {}))
        items.append(it)
    h = REG["heroes"][c["hero"] if sc is None else sc["hero"]["name"]]
    if sc is not None:   # the scene places, sizes and frames its hero
        h = {**h, **{k: v for k, v in sc["hero"].items() if k in ("at", "dz", "camera", "mark")}, "args": {**h.get("args", {}), **sc["hero"].get("args", {})}}
    hp = next(p for p in REG["parts"] if p["id"] == h["part"])
    args = {k: s["default"] for k, s in hp["knobs"].items()}; args.update(h.get("args", {})); args.update(over.get(h["part"], {}))
    for k in h["scale_args"]: args[k] = args[k] * c["focus_scale"]
    focus = [eval(e, {"__builtins__": {}}, dict(args)) for e in h["focus_local"]]
    items.append({"part": h["part"], "kind": "at_ground", "fn": h["part"], "at": list(h["at"]), "dz": h["dz"], "args": args, "hero": True, **({"mark": dict(h["mark"])} if "mark" in h else {})})
    for it in items:
        if "mark" in it: it["mark"] = mark_of(it, it["args"])
    cam = copy.deepcopy(h["camera"]); yaw = args.get(h["yaw_arg"], 0.0); at = list(h["at"])
    if mirror:
        items = [mirror_item(i) for i in items]; at[0] = -at[0]; yaw = -yaw
        cam["loc"][0] = -cam["loc"][0]; cam["target"][0] = -cam["target"][0]
    r = REG["input"]["render"]
    return dict(w=r["w"], h=r["h"], mirror=mirror, relief=c["relief"], items=items, shadow=REG["contact_shadow"], camera=cam, hero=dict(at=at, yaw=yaw, focus_local=focus), scene=name), pal, acc, c




# ---------------------------------------------------------------- the picture that shows the finding's value (topics, node.json)
OPS = {"ge": lambda v, t: v >= t, "gt": lambda v, t: v > t, "le": lambda v, t: v <= t, "lt": lambda v, t: v < t}
RANKED = ("bottom", "top")
TOPICS = REG["topics"]


def topic_of(family):
    """The topic of a measure family id: its entry of topics.families, the neutral topic for a family not listed (or none)."""
    return TOPICS["families"].get(family, TOPICS["neutral"]) if isinstance(family, str) else TOPICS["neutral"]


def number(v, what):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or abs(v) == float("inf"): refuse(f"{what}: {v!r} is no number")
    return float(v)


def members_of(subject, lo=3, hi=60):
    ms = subject.get("members")
    if not isinstance(ms, list) or not lo <= len(ms) <= hi: refuse(f"subject.members: {lo} to {hi} members required")
    seen = set()
    for m in ms:
        if not isinstance(m, dict) or not isinstance(m.get("code"), str) or not m["code"]: refuse("subject.members: each member needs a code")
        if m["code"] in seen: refuse(f"subject.members: {m['code']} twice")
        seen.add(m["code"]); number(m.get("value"), f"member {m['code']} value")
    return ms


def lit_codes(subject):
    """The codes the subject's rule holds for, recomputed from the members' values: a threshold (ge, gt, le, lt) or the k highest
    / lowest (a cut inside a tie refuses). A member's own flag, when given, must be the rule's, and the declared count and total
    (the numbers the page prints, ledger entries) must be the ones the rows give: a picture whose lit units are not the printed
    count is not drawn."""
    ms = members_of(subject); rule = subject.get("rule")
    if not isinstance(rule, dict) or rule.get("op") not in (*OPS, *RANKED): refuse(f"subject.rule: op is none of {'|'.join((*OPS, *RANKED))}")
    val = {m["code"]: float(m["value"]) for m in ms}
    if rule["op"] in OPS:
        t = number(rule.get("ref"), "subject.rule.ref"); lit = {c for c, v in val.items() if OPS[rule["op"]](v, t)}
    else:
        k = rule.get("k")
        if isinstance(k, bool) or not isinstance(k, int) or not 1 <= k <= len(ms) - 1: refuse(f"subject.rule.k: {k!r} is not a whole number on 1..{len(ms) - 1}")
        order = sorted(val, key=lambda c: (val[c], c), reverse=rule["op"] == "top")
        if val[order[k - 1]] == val[order[k]]: refuse("subject.rule: the cut falls inside a tie")
        lit = set(order[:k])
    for m in ms:
        if "flag" in m and bool(m["flag"]) != (m["code"] in lit): refuse(f"subject.members: the flag of {m['code']} is not the one the rule gives")
    dec = subject.get("declared") or {}
    if "count" in dec and dec["count"] != len(lit): refuse(f"subject.declared.count {dec['count']!r} is not the {len(lit)} members the rule holds for")
    if "total" in dec and dec["total"] != len(ms): refuse(f"subject.declared.total {dec['total']!r} is not the {len(ms)} members given")
    return lit


def unit_item(fn, x, y, size, lit, mark=None, dz=-0.3, kk="row_k", depth=None):
    """One unit on the ground: its part, place and size (the unit's own footprint factor k applied), lit or not; the mark is the leader
    line over the boundary unit, as high as that unit is tall."""
    u = TOPICS["units"][fn]; size = size * u["k"] * u[kk]
    it = {"part": fn, "kind": "at_ground", "fn": fn, "at": [round(x, 2), round(y, 2)], "dz": dz, "args": {"size": round(size, 3), "lit": bool(lit)}}
    if depth is not None and u.get("depth_groups"): it["args"]["depth"] = min(int(depth), 2)      # the row a crowd figure stands in (its paint group)
    if mark: it["mark"] = {"z": f"{u['mark_z'] * size:.1f}", "rise": TOPICS["layout"]["mark_rise"]}; it["hero"] = True
    return it


def row_ys(U, y0, rows, camera):
    """The ground depth of each row. A unit with persp_rows widens the spacing of the rows that stand further from the camera by the inverse
    of their perspective scale (the depth of the row before over the depth of the first row, the camera's own numbers), so the back rows,
    drawn smaller, do not close up on each other and on the front row; other units keep an even spacing."""
    L = TOPICS["layout"]; dy = L["row_dy"] * U.get("row_dy_k", 1.0); ys = [y0]
    for r in range(1, rows):
        k = FR.depth_of(camera, 0.0, ys[-1]) / FR.depth_of(camera, 0.0, y0) if U.get("persp_rows") and camera else 1.0
        ys.append(ys[-1] + dy * k)
    return ys


def grid(units, ordered, lit, x0, x1, y0, size_of, dz=-0.3, mark_last=True, rows=None, kk="tally_k", camera=None):
    """The members in rows over x0..x1 (the lit first), a unit each: the unit of position i is units[i % len(units)]; (items, rows, cols)."""
    L = TOPICS["layout"]; n = len(ordered)
    rows = rows or (1 if n <= L["rows_at"][0] else 2 if n <= L["rows_at"][1] else 3); cols = -(-n // rows)
    U = TOPICS["units"][units[0]]      # a unit may set its own row spacing and stagger (people: rows far enough apart, each row half a step off the one before)
    step = min(36.0, (x1 - x0) / (cols + 0.5)); size = size_of(step); left = (x0 + x1) / 2 - step * cols / 2; items = []; ys = row_ys(U, y0, rows, camera)
    nl = sum(1 for m in ordered if m["code"] in lit)
    for i, m in enumerate(ordered):
        r, c = divmod(i, cols); on = m["code"] in lit; fn = units[i % len(units)]
        u = TOPICS["units"][fn]; sz = size * (1.0 if on else U.get("unlit_k", L["unlit_k"]))
        if "body_w" in u: sz = min(sz, step / ((1 + u.get("gap", 0.1)) * u["body_w"] * u["k"] * u[kk]))      # a unit with a registered width stands clear of its neighbour
        items.append(unit_item(fn, left + step * (c + 0.5) + step * U.get("stagger", 0.34) * (r % U.get("stagger_rows", 3)), ys[r], sz, on, mark=mark_last and on and i == nl - 1, dz=dz, kk=kk, depth=r))
    return items, rows, cols


def order_members(ms, lit): return sorted(ms, key=lambda m: (m["code"] not in lit, -m["value"], m["code"]))   # the lit ones first, so the count reads as a run


def layout_tally(units, subject, topic, renderer="3d"):
    L = TOPICS["layout"]; ms = members_of(subject); lit = lit_codes(subject)
    items, rows, cols = grid(units, order_members(ms, lit), lit, *L["x"], L["y0"], lambda step: min(max(step / 22.0, L["min_size"]), L["max_size"]), camera=TOPICS["cameras"]["tally"])
    return items, dict(layout=f"tally-{rows}x{cols}", objects=len(ms), lit=len(lit), omitted=0)


def layout_groups(units, subject, topic, renderer="3d"):
    """Two groups side by side, each on its own slab, each its own members and its own lit count (the same rule over each group's rows,
    each declared count recomputed and refused like the single tally's); the groups' names are the caller's data, echoed back."""
    L = TOPICS["layout"]; G = L["groups"]; gs = subject.get("groups")
    if not isinstance(gs, list) or len(gs) != 2: refuse("subject.groups: two groups required")
    keys = [g.get("key") for g in gs]
    if not all(isinstance(k, str) and k for k in keys) or keys[0] == keys[1]: refuse("subject.groups: each group needs its own key")
    seen = set(); items = []; out = []
    dec = (subject.get("declared") or {}).get("groups") or {}
    for g, (x0, x1) in zip(gs, G["x"]):
        sub = {"members": g.get("members"), "rule": subject.get("rule"), "declared": dec.get(g["key"])}
        ms = members_of(sub, lo=2, hi=30); lit = lit_codes(sub)
        for m in ms:
            if m["code"] in seen: refuse(f"subject.groups: {m['code']} is in two groups")
            seen.add(m["code"])
        its, rows, cols = grid(units, order_members(ms, lit), lit, x0, x1, L["y0"], lambda step: min(max(step / 22.0, L["min_size"]), L["max_size"]), dz=G["slab"]["h"] - 0.3, mark_last=False, rows=TOPICS["units"][units[0]].get("groups_rows", G["rows"]), kk="groups_k", camera=TOPICS["cameras"]["groups"])
        items += its
        w = x1 - x0 + G["slab"]["pad"] * 0.8; depth = L["row_dy"] * (rows - 1) + 22 + G["slab"]["pad"]
        items.append({"part": "plinth", "kind": "at_ground", "fn": "plinth", "at": [round((x0 + x1) / 2 + L["row_dy"] * 0.17 * (rows - 1), 2), round(L["y0"] + L["row_dy"] * (rows - 1) / 2, 2)], "dz": -0.3,
                      "args": {"height": G["slab"]["h"], "width": round(w, 1), "depth": round(depth, 1)}})
        out.append(dict(key=g["key"], name=g.get("name"), lit=len(lit), total=len(ms)))
    return items, dict(layout="groups-" + "+".join(f"{o['lit']}of{o['total']}" for o in out), objects=sum(o["total"] for o in out), lit=sum(o["lit"] for o in out), groups=out, omitted=0)


def layout_pair(units, subject, topic=None, renderer="3d"):
    unit = units[0]
    L = TOPICS["layout"]["pair"]; ms = members_of(subject); val = {m["code"]: m["value"] for m in ms}
    order = sorted(val, key=lambda c: (-val[c], c)); hi, lo = order[0], order[-1]
    if val[hi] <= 0 or val[lo] < 0 or val[hi] == val[lo]: refuse("subject: a pair needs a highest above the lowest, both positive")
    big = L["hi_size"]; small = max(big * val[lo] / val[hi], L["floor"] * big)
    items = [unit_item(unit, L["hi_x"], L["y"], big, True, mark=True), unit_item(unit, L["lo_x"], L["y"], small, False)]
    rest = order[1:-1][:L["back_max"]]; x0, x1 = TOPICS["layout"]["x"]
    for i, c in enumerate(rest): items.append(unit_item(unit, x0 + (x1 - x0) * (i + 0.5) / len(rest), L["back_y"], max(L["back_size"] * val[c] / val[hi], L["back_floor"]), False))
    return items, dict(layout=f"pair-{len(rest)}", objects=len(items), lit=1, omitted=0)


def row_slots(U, ratios, x0, x1, cap, floor, gap_after=None, gap_w=0.0):
    """One row of units, each as large as its ratio (value over the highest) times `big`, side by side over x0..x1; (sizes, centres).
    A unit of a registered body width (body_w, scene units at size 1; gap: clear space as a share of it) gets a slot as wide as itself and
    `big` is the largest that fits the row (the small ones close up, the big ones are as big as the row allows, never over cap); a unit
    without a width gets an even slot at the cap. `gap_after`: the index after which a slot of gap_w scene units is left (the omission mark);
    (sizes, centres, the centre of that slot or None)."""
    n = len(ratios); room = (x1 - x0) - (gap_w if gap_after is not None else 0.0)
    if "body_w" not in U:
        step = room / n; sizes = [max(cap * r, floor) for r in ratios]; w = [step] * n
    else:
        big = cap; bw = U["body_w"] * (1 + U.get("gap", 0.1))
        for _ in range(8):
            sizes = [max(big * r, floor) for r in ratios]; need = sum(s * bw for s in sizes)
            if need <= room + 1e-6: break
            big *= room / need
        w = [s * bw for s in sizes]; x0 += (room - sum(w)) / 2        # a row that is not full is centred
    xs = []; cur = x0; gc = None
    for i in range(n):
        xs.append(cur + w[i] / 2); cur += w[i]
        if gap_after is not None and i == gap_after - 1: gc = cur + gap_w / 2; cur += gap_w
    return sizes, xs, gc


def layout_rank(units, subject, topic=None, renderer="3d"):
    """The members by value, each unit as large as its value (against the highest); a unit that is wide shows only the ends of the ranking
    (rank_ends of them for the renderer: the head and the tail), and the place where the middle is left out holds the omission mark; `omitted` is the
    number of members the request had and the picture does not draw (the page prints its own caption from it)."""
    unit = units[0]
    L = TOPICS["layout"]["rank"]; ms = members_of(subject); val = {m["code"]: m["value"] for m in ms}
    order = sorted(val, key=lambda c: (-val[c], c))
    U = TOPICS["units"][unit]; head, tail = U.get("rank_ends", L["ends"])[renderer]; cut = None
    if len(order) > head + tail: cut = head; order = order[:head] + order[-tail:]
    omitted = len(ms) - len(order); top = val[order[0]]
    if top <= 0: refuse("subject: a ranking needs a highest above 0")
    x0, x1 = L.get("x", TOPICS["layout"]["x"]); O = TOPICS["omitted"]
    sizes, xs, gc = row_slots(U, [max(val[c], 0) / top for c in order], x0, x1, L["size"], L["floor"], cut if omitted else None, O["slot"])
    items = [unit_item(unit, xs[i], L["y"], sizes[i], i == 0, mark=i == 0) for i in range(len(order))]
    if omitted:
        near = (sizes[cut - 1] + sizes[cut]) / 2 * U["mark_z"]
        items.append({"part": "ellipsis_mark", "kind": "at_ground", "fn": "ellipsis_mark", "at": [round(gc, 2), L["y"]], "dz": -0.3,
                      "args": {"r": round(min(O["r_frac"] * near, 0.45 * O["slot"] / (1 + O["gap"])), 2), "gap": O["gap"], "z": round(O["z_frac"] * near, 2)}})      # the three dots (6r + 2r wide) stay inside the slot
    return items, dict(layout=f"rank-{len(order)}", objects=len(order), lit=1, omitted=omitted)


def layout_path(units, subject, topic=None, renderer="3d"):
    unit = units[0]
    L = TOPICS["layout"]["path"]; p = subject.get("path") or {}
    a, b, c = (number(p.get(k), f"subject.path.{k}") for k in ("from", "now", "goal"))
    if c == a: refuse("subject.path: the goal is the start")
    frac = min(max((b - a) / (c - a), 0.0), 1.0); k = L["milestones"]; passed = int(frac * k + 1e-9)
    x0, x1 = L["x"]; s0, s1 = L["size"]; items = []
    for i in range(k):
        items.append(unit_item(unit, x0 + (x1 - x0) * i / (k - 1), L["y"], s0 + (s1 - s0) * i / (k - 1), i < passed, mark=passed > 0 and i == passed - 1))
    items.append({"part": "target_flag", "kind": "at_ground", "fn": "target_flag", "at": list(L["flag_at"]), "dz": -0.3, "args": {"height": 34, "cloth": 14, "wave": 0.18, "yaw": 0}})
    items.append({"part": "track", "kind": "track", "args": {"points": [[x0 - 40, L["track_y"]], [-60, L["track_y"] - 2], [60, L["track_y"] - 2], [x1 + 40, L["track_y"]]], "width": 7}})
    return items, dict(layout=f"path-{passed}of{k}", objects=k, lit=passed, omitted=0)


def layout_series(units, subject, topic=None, renderer="3d"):
    unit = units[0]
    """The years in order, each unit as tall as its year's value; the years from the split year on are lit (the declared count is refused
    when it is not the number of those years)."""
    L = TOPICS["layout"]["series"]; ys = subject.get("series")
    if not isinstance(ys, list) or not L["min"] <= len(ys) <= L["max"]: refuse(f"subject.series: {L['min']} to {L['max']} years required")
    for y in ys:
        if not isinstance(y, dict) or isinstance(y.get("t"), bool) or not isinstance(y.get("t"), int): refuse("subject.series: each year needs a whole-number t")
        number(y.get("value"), f"year {y.get('t')} value")
    if len({y["t"] for y in ys}) != len(ys): refuse("subject.series: a year twice")
    split = subject.get("split")
    if isinstance(split, bool) or not isinstance(split, int): refuse("subject.split: a whole-number year required")
    ys = sorted(ys, key=lambda y: y["t"]); lit = [y["t"] for y in ys if y["t"] >= split]
    dec = subject.get("declared") or {}
    if "count" in dec and dec["count"] != len(lit): refuse(f"subject.declared.count {dec['count']!r} is not the {len(lit)} years from {split} on")
    if "total" in dec and dec["total"] != len(ys): refuse(f"subject.declared.total {dec['total']!r} is not the {len(ys)} years given")
    if not lit or len(lit) == len(ys): refuse("subject.split: it must leave years before it and from it on")
    top = max(y["value"] for y in ys)
    if top <= 0: refuse("subject.series: the highest value must be above 0")
    x0, x1 = L.get("x", TOPICS["layout"]["x"]); sizes, xs, _ = row_slots(TOPICS["units"][unit], [max(y["value"], 0) / top for y in ys], x0, x1, L["size"], L["floor"]); items = []
    for i, y in enumerate(ys):
        on = y["t"] >= split; items.append(unit_item(unit, xs[i], L["y"], sizes[i], on, mark=y["t"] == split))
    return items, dict(layout=f"series-{len(ys)}-{len(lit)}", objects=len(ys), lit=len(lit), omitted=0)


LAYOUTS = {"tally": layout_tally, "groups": layout_groups, "series": layout_series, "pair": layout_pair, "rank": layout_rank, "path": layout_path}


def pick_units(topic, family, sub, kind):
    """The units the finding draws: the topic's one unit, or, where the scene has objects (energy), the one the finding's measure key (subject.measure)
    or else the family's entry names; a mix is the layout's list. A measure key the scene does not list is refused."""
    sc = TOPICS["scenes"][topic]; ob = sc.get("objects")
    if ob is None: return [sc["unit"]]
    m = sub.get("measure"); key = m if m is not None else ob["family"].get(family, ob["default"])
    if key == "mix": return list(ob["mix"][kind])
    if key not in ob["measure"]: refuse(f"subject.measure {key!r} is none of {'|'.join(ob['measure'])}|mix")
    return [ob["measure"][key]]


def kind_of(inp):
    """The layout a subject asks for: its own kind, else the lead angle's (topics.angle_kinds); a finding about groups draws the groups.
    None for a subject that is no object (compose_subject refuses it)."""
    sub = inp.get("subject")
    if not isinstance(sub, dict): return None
    kind = sub.get("kind") or TOPICS["angle_kinds"].get(inp.get("lead"))
    return "groups" if "groups" in sub and kind in ("tally", "pair") else kind


def compose_subject(inp, renderer="3d"):
    """(scene, ground, accent, composition knobs) of a request with a subject: the topic (family), the layout (the lead angle's kind),
    the units placed from the finding's rows. Same signature of a composition (scene id, objects, lit, layout) for the same input."""
    sub = inp["subject"]
    if not isinstance(sub, dict): refuse("subject: an object required")
    topic = topic_of(inp.get("family")); sc = TOPICS["scenes"][topic]
    lead = inp.get("lead"); kind = kind_of(inp)
    if kind not in LAYOUTS: refuse(f"subject: the layout {kind!r} (lead {lead!r}) is none of {'|'.join(LAYOUTS)}")
    units = pick_units(topic, inp.get("family"), sub, kind)
    items, comp = LAYOUTS[kind](units, sub, topic, renderer); comp["units"] = sorted({i["fn"] for i in items if i.get("fn", "") in units})
    items += [{"part": f["fn"], "kind": "at_ground", "fn": f["fn"], "at": list(f["at"]), "dz": -0.3, "args": dict(f.get("args", {}))} for f in sc["filler"]]
    ck = REG["composition_knobs"]; comp_in = dict(inp.get("composition", {}))
    check_knobs(comp_in, renderer)
    c = {k: s.get("default") for k, s in ck.items()}; c.update(comp_in); c["relief"] = comp_in.get("relief", sc["relief"]); check_range("relief", c["relief"], ck["relief"])
    if c["reading_order"] not in ck["reading_order"]["values"]: refuse("reading_order must be left_to_right or right_to_left")
    g = inp.get("ground", c["ground"])
    if isinstance(g, str):
        if g not in REG["palettes"]: refuse(f"ground {g} not in {list(REG['palettes'])}")
        pal = REG["stories"]["arc_grounds"][TOPICS["kind_arcs"][kind]][g]
    else:
        if set(g) != {"dark", "mid", "light", "line"}: refuse("ground colours need dark, mid, light, line")
        pal = g
    acc = accent_of(inp)
    fs = None
    if "figure_style" in sc:
        fs = inp.get("people_style", sc["figure_style"]["default"])
        if fs not in sc["figure_style"]["values"]: refuse(f"people_style {fs!r} is none of {'|'.join(sc['figure_style']['values'])}")
    elif "people_style" in inp: refuse(f"people_style: the {topic} topic draws no people")
    cam = copy.deepcopy(TOPICS["cameras"][TOPICS["units"][units[0]]["camera"]] if kind not in ("tally", "groups") and "camera" in TOPICS["units"][units[0]] else TOPICS["cameras"].get(kind, TOPICS["cameras"]["default"])); mirror = c["reading_order"] == "right_to_left"
    for it in items:
        if "mark" in it: it["mark"] = {"at": list(it["at"]), "z": float(it["mark"]["z"]), "rise": it["mark"]["rise"]}
    if mirror:
        items = [mirror_item(i) for i in items]; cam["loc"][0] = -cam["loc"][0]; cam["target"][0] = -cam["target"][0]
    r = REG["input"]["render"]
    scene = dict(w=r["w"], h=r["h"], mirror=mirror, relief=c["relief"], items=items, shadow=None if fs else REG["contact_shadow"], camera=cam, hero=dict(at=[0, 0], yaw=0.0, focus_local=[0, 0, 0]),
                 scene=f"{topic}.{kind}", composition=dict(scene=f"{topic}.{kind}", **({"figure_style": fs} if fs else {}), **comp), figure_style=fs)
    return scene, pal, acc, c


def blender_path():
    for p in (os.environ.get("BLENDER"), "/Applications/Blender.app/Contents/MacOS/Blender", shutil.which("blender")):
        if p and os.path.isfile(p) and os.access(p, os.X_OK): return p
    raise Unavailable("env_missing", "Blender is not installed (looked at /Applications/Blender.app and PATH)")


def check_packages():
    try:
        import numpy, scipy, shapely, PIL, contourpy  # noqa: F401
    except ImportError as e:
        raise Unavailable("env_missing", f"python package missing for the painting: {e.name}")


def run(cmd, deadline):
    t = time.time()
    try: p = subprocess.run(cmd, capture_output=True, text=True, timeout=deadline)
    except subprocess.TimeoutExpired: raise Unavailable("child_failed", f"{os.path.basename(cmd[0])} took longer than {deadline:.0f} s")
    if p.returncode: raise Unavailable("child_failed", f"{os.path.basename(cmd[0])} failed: {(p.stdout + p.stderr)[-300:]}")
    return round(time.time() - t, 1)


def build(inp, work):
    """The picture for one input, its files under `work`; (svg markup, w, h, seconds)."""
    t0 = time.time(); width = inp.get("width")
    if isinstance(width, float) and width.is_integer(): width = int(width)      # the caller sends a JSON number: 1140.0
    if isinstance(width, bool) or not isinstance(width, int) or not WIDTH[0] <= width <= WIDTH[1]: refuse(f"width: {width!r} is not a whole number on {WIDTH[0]}..{WIDTH[1]}")
    scene, pal, acc, c = resolve(inp)
    blender = blender_path(); check_packages()
    scene["out"] = work; scene_path = os.path.join(work, "scene.json"); json.dump(scene, open(scene_path, "w"))
    post_path = os.path.join(work, "post.json"); json.dump(dict(out=work, palette=pal, accent=acc, smoke=c["smoke"], seed=c["seed"], raster_scale=1, figure_style=scene.get("figure_style")), open(post_path, "w"))
    secs = {}
    secs["blender"] = run([blender, "-b", "-P", os.path.join(HERE, "scene_node.py"), "--", scene_path], BLENDER_DEADLINE)
    left = TOTAL_DEADLINE - (time.time() - t0)
    if left < 8: raise Unavailable("child_failed", "Blender left no time for the painting")
    secs["paint"] = run([sys.executable, "-I", "-B", os.path.join(HERE, "hero_node.py"), post_path], left)
    svg = open(os.path.join(work, "hero.svg")).read()
    a, b = svg.index(">") + 1, svg.rindex("</svg>")
    k = width / 1440.0; h = round(560 * k, 2)
    out = f'<g transform="scale({k:.5f})">{svg[a:b]}</g>'
    secs["total"] = round(time.time() - t0, 1)
    return out, float(width), h, secs, scene["scene"], scene.get("composition")


def routed_scene(topic):
    """The scene block whose renderer a request of this topic is routed by when the collage does not draw it: the topic's own, or for a topic
    whose renderer is the collage (labour) its renderer_else_topic's (people), so its rank and pair go to the scene renderer and its path, series
    and groups to the people drawing, as that topic's do (its tally and its proportion are the collage's: renderer_of). The drawing itself still takes the request's own topic (unit, style, accent)."""
    sc = TOPICS["scenes"][topic]
    return TOPICS["scenes"][sc["renderer_else_topic"]] if sc["renderer"] == "collage" else sc


def takes_proportion(inp):
    """Whether the request draws its subject's proportion: the subject carries one and the topic's renderer is the scene renderer (people, trade, tech)
    or the collage (labour, which draws it itself: build_collage); on a topic of another renderer the key is ignored and the subject's own form is
    drawn as without it."""
    sub = inp.get("subject"); topic = topic_of(inp.get("family"))
    return isinstance(sub, dict) and "proportion" in sub and (TOPICS["scenes"][topic]["renderer"] == "collage" or routed_scene(topic)["renderer"] == "scene")


def without_ignored_proportion(inp):
    """The request as this child draws it: on a topic whose renderer is not the scene renderer a subject's proportion is dropped, and a subject that
    held only the proportion is no subject (nor its family, which the caller sends only with a subject): the request is the tags-and-hero one it was
    before the proportion was added. With no hero parts (tags) either there is nothing to draw: `unavailable`, the page's strip stands in, as the caller
    does itself for a page with neither."""
    sub = inp.get("subject")
    if not isinstance(sub, dict) or "proportion" not in sub or takes_proportion(inp): return inp
    sub = {k: v for k, v in sub.items() if k != "proportion"}
    if sub: return {**inp, "subject": sub}
    out = {k: v for k, v in inp.items() if k not in ("subject", "family")}
    if not out.get("tags"): raise Unavailable("no_parts", "the subject holds only a proportion, which this topic does not draw, and the request names no hero parts")
    return out


def etchable(inp):
    """A subject carrying look = etch is a tally, or has no layout of its own and a lead angle whose layout is the rank's: the rank finding's
    opening picture counts the members of its top class, a tally by its rows, though its lead angle's own layout is the rank's. A rank subject that
    also carries a proportion (K of N, recounted by the scene or collage renderer) keeps that picture: the etching would drop the recount."""
    sub = inp.get("subject")
    if not isinstance(sub, dict): return False
    return kind_of(inp) == "tally" or (sub.get("kind") is None and kind_of(inp) == "rank" and "proportion" not in sub)


def renderer_of(inp):
    """The drawing a request gets by default: the registry's scenes.<topic>.renderer of the request's topic (line, 3d, people, scene or collage; a collage
    topic's tally and proportion are the collage's, its other requests routed as its renderer_else_topic's: routed_scene); a request without a subject
    (the tags-and-hero scene) is the 3D path's own. A topic whose renderer is scene draws the layouts topics.scene_renderer.kinds lists with it and
    the others with its renderer_else; on such a topic a subject carrying a proportion is drawn by the scene renderer as that proportion, on a collage
    topic by the collage (takes_proportion), on any other topic the proportion is ignored. A subject that carries look = etch is drawn by the etch
    renderer whatever its topic's default is, when it is a tally (etchable; build_etch)."""
    sub = inp.get("subject")
    if sub is None: return "3d"
    if isinstance(sub, dict) and sub.get("look") == "scene": return "lead_scene"      # the lead scene (lead_scene.py), a look of its own: no topic, no family
    if isinstance(sub, dict) and "look" in sub:
        if sub["look"] != TOPICS["etch_renderer"]["look"]: refuse(f"subject.look {sub['look']!r} is none of {TOPICS['etch_renderer']['look']}")
        # the page asks for the etching (the subject is what its finding builder sends); a tally of any topic is an etching (its unit is the
        # topic's row of etch_renderer.units, else the default row), any other layout carrying the look is drawn as it would be without it
        # (the look is a wish, not a demand)
        if etchable(inp): return "etch"
    topic = topic_of(inp.get("family"))
    if takes_proportion(inp): return "collage" if TOPICS["scenes"][topic]["renderer"] == "collage" else "scene"
    if TOPICS["scenes"][topic]["renderer"] == "collage" and kind_of(inp) in CR["kinds"]: return "collage"
    sc = routed_scene(topic)
    if sc["renderer"] == "scene" and kind_of(inp) not in TOPICS["scene_renderer"]["kinds"]: return sc["renderer_else"]
    return sc["renderer"]


def page_colours(names):
    """{variable: hex} of the page palette's own tokens (runtime/leaves_py/tokens.css, next to this folder in the run's runtime): a
    hero may paint in hex only (the page's own check), so the line drawing's colour variables are resolved here, once, from the
    palette the page itself uses. A name the palette lacks, or holds in no hex, is refused: no colour of the child's own."""
    css = open(os.path.join(HERE, "..", "leaves_py", "tokens.css"), encoding="utf-8").read(); got = {}
    for n in names:
        m = re.search(re.escape(n) + r":\s*#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?![0-9a-fA-F])", css)
        if not m: refuse(f"the page palette has no hex colour for {n}")
        h = m.group(1).lower(); got[n] = "#" + (h if len(h) == 6 else "".join(c * 2 for c in h))
    return got


def page_accent():
    """The page's accent (tokens.css --accent): the one red of the page, its picture's too."""
    return page_colours(["--accent"])["--accent"]


def accent_of(inp):
    """The picture's accent: the request's "accent" as the page colour name var(--accent) (what the piece sets send) or as a #rrggbb,
    and the page's own accent when the request gives none; no topic keeps a colour of its own (one accent per page)."""
    sub = inp.get("subject")
    acc = sub["accent"] if isinstance(sub, dict) and "accent" in sub else inp.get("accent", "var(--accent)")   # a finding's picture is drawn in the accent its page's colour set gives
    if acc == "var(--accent)": return page_accent()
    if not (isinstance(acc, str) and len(acc) == 7 and acc[0] == "#" and all(ch in "0123456789abcdefABCDEF" for ch in acc[1:])): refuse("accent must be #rrggbb or var(--accent)")
    return acc.lower()


def build_line(inp):
    """The same reply the 3D path gives, drawn by runtime/illus_hero/line (pure SVG in the page's colour variables, no Blender). The composition is
    resolve's own (renderer 'line': the ranking's head and tail of the registry); a layout or a unit the line drawing does not draw is `unavailable` (the page's strip stands in), a wrong request is refused, nothing is sent to 3D."""
    t0 = time.time(); width = inp.get("width")
    if isinstance(width, float) and width.is_integer(): width = int(width)
    if isinstance(width, bool) or not isinstance(width, int) or not WIDTH[0] <= width <= WIDTH[1]: refuse(f"width: {width!r} is not a whole number on {WIDTH[0]}..{WIDTH[1]}")
    resolved = resolve(inp, renderer="line")
    sys.path.insert(0, os.path.join(HERE, "line"))
    import draw as LD
    kind = resolved[0]["scene"].split(".")[1]
    if kind not in LD.REG["kinds"]: raise Unavailable("not_drawn", f"line: the {kind!r} layout is not drawn by the line renderer")     # the page's strip stands in
    miss = sorted({i["fn"] for i in resolved[0]["items"] if "lit" in i.get("args", {}) and i["fn"] not in LD.UN.DRAW})
    if miss: raise Unavailable("not_drawn", f"line: no line drawing for {', '.join(miss)}")
    d = LD.draw(resolved)
    inner = d["inner"]; cols = page_colours(sorted(set(re.findall(r"var\((--[a-z0-9-]+)\)", inner))))
    inner = re.sub(r"var\((--[a-z0-9-]+)\)", lambda m: cols[m.group(1)], inner)
    k = width / float(LD.CW); h = round(LD.CH * k, 2)
    return f'<g transform="scale({k:.5f})">{one_accent(inner, cols.get("--accent") or page_accent())}</g>', float(width), h, {"line": d["seconds"], "total": round(time.time() - t0, 2)}, d["scene"], d["composition"]


def build_people(inp):
    """The same reply the line path gives, drawn by runtime/illus_hero/people: the composition is resolve's own (renderer 'people'); a layout the
    people drawing does not place is `unavailable` (the page's strip stands in), a wrong request is refused. Colours: the page's own tokens
    (bar, title ink) resolved to hex here, the accent the picture's (accent_of: the page's). The people drawing paints the accent on the lit figures' outer
    garments only and greys, one skin tone and ink elsewhere (people.json paint), so its reply is one accent as drawn and no one_accent pass is run on it."""
    t0 = time.time(); width = inp.get("width")
    if isinstance(width, float) and width.is_integer(): width = int(width)
    if isinstance(width, bool) or not isinstance(width, int) or not WIDTH[0] <= width <= WIDTH[1]: refuse(f"width: {width!r} is not a whole number on {WIDTH[0]}..{WIDTH[1]}")
    resolved = resolve(inp, renderer="people")
    sys.path.insert(0, os.path.join(HERE, "people"))
    import draw as PD
    kind = resolved[0]["scene"].split(".")[1]
    if kind not in PD.KINDS: raise Unavailable("not_drawn", f"people: the {kind!r} layout is not drawn by the people renderer")      # the page's strip stands in
    acc = accent_of(inp)
    d = PD.draw(resolved, {**page_colours(["--accent", "--bar", "--t-title"]), "--accent": acc})
    k = width / float(PD.CW); h = round(d["h"] * k, 2)
    return f'<g transform="scale({k:.5f})">{d["inner"]}</g>', float(width), h, {"people": d["seconds"], "total": round(time.time() - t0, 2)}, d["scene"], d["composition"]


# ---------------------------------------------------------------- the etching (topics.etch_renderer: runtime/illus_hero/etch/draw.py)
ER = TOPICS["etch_renderer"]


def etch_knobs(inp):
    """{knob: value} of the etch renderer's own composition knobs (composition_knobs whose renderers are [etch]): each the request's value, else its
    default; a value off its list or range is refused. Unknown names, and the other renderers' knobs, are refused by check_knobs."""
    ck = REG["composition_knobs"]; comp = inp.get("composition") or {}; kn = {}
    for name, spec in ck.items():
        if spec.get("renderers") != ["etch"]: continue
        v = comp.get(name, spec["default"])
        if "values" in spec:
            if v not in spec["values"]: refuse(f"composition knob {name}: {v!r} is none of {'|'.join(spec['values'])}")
        else:
            if isinstance(v, bool) or not isinstance(v, (int, float)): refuse(f"composition knob {name}: {v!r} is no number")
            check_range(name, v, spec)
            if name == "rows" and v != int(v): refuse("composition knob rows: a whole number")
        kn[name] = v
    return kn


def etch_unit(topic):
    """The etch unit shape a topic is drawn with: its row of topics.etch_renderer.units, else the default row (every topic is drawn)."""
    return ER["units"].get(topic, ER["units"]["default"])


def build_etch(inp):
    """The same reply the other paths give, drawn by runtime/illus_hero/etch (an etching in SVG paths, no Blender): a tally of members (3 to 60, the
    declared count and total required, since the picture is read by counting its accent units, and the lit ones recounted from the rows as for every
    renderer: compose_subject) of any topic, every member one unit of the shape etch_unit names (the topic's row of etch_renderer.units, else its default
    row). A shape that needs a unit (etch_renderer.needs: the turbine needs the energy topic's wind unit or its mix) the finding's units lack gives way to
    the shape etch_renderer.by_unit gives the finding's first unit it lists (the grid: a lattice tower), else to the default row; any other
    layout, more lit units than the nearest ridge holds (etch_renderer.max_lit), members that would overlap, and a reply over max_svg_bytes are
    `unavailable` (the page's strip stands in). Colours: the page's own (--bg ground, --t-title ink) and the request's accent (accent_of); the picture holds no text.
    A subject with band_after (a whole number from 0: the section the page puts a band after) also gets the band (draw.py band) of the same unit, seed
    and hatch, as wide as the picture, in the ground and ink only, under composition.bands (serve hands it on as the reply's bands); any other value is refused.
    A subject with lit_tone "tint" has its lit units in the accent's light tint, with "ink" no unit lit (lit_tone)."""
    t0 = time.time(); width = inp.get("width")
    if isinstance(width, float) and width.is_integer(): width = int(width)
    if isinstance(width, bool) or not isinstance(width, int) or not WIDTH[0] <= width <= WIDTH[1]: refuse(f"width: {width!r} is not a whole number on {WIDTH[0]}..{WIDTH[1]}")
    sub = inp.get("subject"); topic = topic_of(inp.get("family")); kind = kind_of(inp)
    if not etchable(inp): raise Unavailable("not_drawn", f"etch: the {kind!r} layout is not drawn by the etch renderer")      # the page's strip stands in
    after = band_after(sub)
    inp = {**inp, "subject": {**sub, "kind": "tally"}}      # what is drawn is the tally of the subject's members, whichever angle leads
    sub = inp["subject"]; kind = "tally"
    shape = etch_unit(topic); nd = ER["needs"].get(shape); need = nd["unit"] if nd else None; picked = pick_units(topic, inp.get("family"), sub, kind)
    if need and need not in picked:      # a shape that needs a unit the finding lacks (a turbine for the grid): the shape of the finding's first unit that by_unit lists, else the default, so the opening is drawn
        shape = next((ER["by_unit"][u] for u in picked if u in ER["by_unit"]), ER["units"]["default"])
        if shape in ER["needs"]: need = ER["needs"][shape]["unit"]
    dec = sub.get("declared")
    if not isinstance(dec, dict) or "count" not in dec or "total" not in dec: refuse("subject.declared: the etch picture needs the declared count and total (its accent units are counted)")
    _, _, acc, _ = compose_subject(inp, renderer="etch")      # the request's own check: knobs, ground, accent, and the recount (lit_codes) against declared
    acc = lit_tone(sub, acc)
    kn = etch_knobs(inp); ms = members_of(sub); n, k = len(ms), len(lit_codes(sub))
    if sub.get("lit_tone") == "ink": k = 0      # the lit members are no subject of the page: every unit in the ink (the recount above still holds)
    import importlib.util
    spec = importlib.util.spec_from_file_location("etch_draw", os.path.join(HERE, "etch", "draw.py"))
    ED = importlib.util.module_from_spec(spec); spec.loader.exec_module(ED)
    cols = page_colours(["--bg", "--t-title"]); seed = int((inp.get("composition") or {}).get("seed", REG["composition_knobs"]["seed"]["default"]))
    d = ED.draw(n, k, acc.lower(), cols["--bg"], cols["--t-title"], kn, seed=seed, max_lit=ER["max_lit"], unit=shape)
    # the etching says unavailable for a shape it does not hold (the registry and the drawing out of step: a fault) or for a data shape it does
    # not draw (more lit units than the nearest ridge holds, members that would overlap: known from the rows)
    if "unavailable" in d: raise Unavailable("not_drawn" if shape in ED.UNITS else "child_failed", d["unavailable"])
    sk = width / float(ED.CW); h = round(ED.CH * sk, 2)
    svg = f'<g transform="scale({sk:.5f})">{d["inner"]}</g>'
    if len(svg) > ER["max_svg_bytes"]: raise Unavailable("child_failed", f"etch: {len(svg)} bytes, over the {ER['max_svg_bytes']} the etch renderer may reply")
    # the scene name carries the unit drawn (energy.turbine.tally, emissions.stack.tally, trade.post.tally) and, when no piece set named the page's
    # tables (the request's set is "default"), says so (emissions.stack.default.tally): the page names it
    scene = f"{topic}.{shape}.{'default.' if inp.get('set') == 'default' else ''}{kind}"
    comp = dict(scene=scene, renderer="etch", units=[need] if need else picked[:1], omitted=0, **d["composition"])
    secs = {"etch": d["seconds"]}
    picked_band = band_pick(sub, after, shape, topic, ED.UNITS) if after is not None else None
    if picked_band:      # the band: no accent passed, so none can be drawn; its units are scenery (a fixed number, one path per tone)
        at, bunit, mark = picked_band
        b = ED.band(cols["--bg"], cols["--t-title"], seed=seed, unit=bunit, hatch=kn["hatch"])
        if "unavailable" in b: raise Unavailable("not_drawn" if bunit in ED.UNITS else "child_failed", b["unavailable"])
        bsk = width / float(ED.BW); bsvg = f'<g transform="scale({bsk:.5f})">{b["inner"]}</g>'
        if len(bsvg) > ER["max_svg_bytes"]: raise Unavailable("child_failed", f"etch band: {len(bsvg)} bytes, over the {ER['max_svg_bytes']} the etch renderer may reply")
        comp["bands"] = [{"svg": bsvg, "w": float(width), "h": round(ED.BH * bsk, 2), "anchor": {"after": at}, "scene": f"{topic}.{bunit}.{mark + '.' if mark else ''}band"}]
        secs["band"] = b["seconds"]
    return svg, float(width), h, {**secs, "total": round(time.time() - t0, 2)}, scene, comp


# A subject may ask its lit units in the accent's light tint (lit_tone "tint"): the page keeps its one strong accent for its headline's number,
# and the lit unit is the headline's subject (the accent at TINT_SHARE over white); or no unit lit at all (lit_tone "ink": the rule's members
# are a group, no subject of the page, so the whole tally is drawn in the ink; the rule and the declared count are still checked). Without the
# field the units are in the accent itself, as before (every other caller's picture is unchanged byte for byte).
TINT_SHARE = 0.32


def lit_tone(sub, acc):
    """The colour the etching's lit units take: `acc` (#rrggbb), or its light tint when the subject asks lit_tone "tint"; "ink" draws no unit lit
    (build_etch), the accent unused; any other value is refused."""
    tone = sub.get("lit_tone") if isinstance(sub, dict) else None
    if tone is None or tone == "ink": return acc
    if tone != "tint": refuse(f"subject.lit_tone: {tone!r} is not tint or ink")
    return "#" + "".join(f"{round(int(acc[i:i + 2], 16) * TINT_SHARE + 255 * (1 - TINT_SHARE)):02x}" for i in (1, 3, 5))


def band_names(sub, after):
    """Each section's codes, in page order, None when the subject gives no band_names: the names its title prints (band_names), then the
    categories its chart draws, the chart's order (band_data, optional, one list a section as well), each once. Anything else, a band_data
    of another length, or a list that holds no section after `after`'s place, is refused."""
    v = sub.get("band_names") if isinstance(sub, dict) else None
    if v is None: return None
    codes = lambda x: isinstance(x, list) and all(isinstance(x_, list) and all(isinstance(c, str) and c for c in x_) for x_ in x)
    if not codes(v): refuse(f"subject.band_names: {v!r} is not a list of each section's name codes")
    if after is not None and after >= len(v): refuse(f"subject.band_names: {len(v)} sections, none at the band's place {after}")
    d = sub.get("band_data")
    if d is None: return v
    if not codes(d) or len(d) != len(v): refuse(f"subject.band_data: {d!r} is not a list of each section's category codes, one a section of band_names'")
    return [list(dict.fromkeys(a + b)) for a, b in zip(v, d)]


def band_motifs(names):
    """The shapes etch_renderer.band_motifs gives a section's names, in their order, each once."""
    return list(dict.fromkeys(u for c in names for u in ER["band_motifs"].get(c, [])))


def band_pick(sub, after, shape, topic, drawn_units):
    """(anchor, unit, mark) of the band a subject asks after section `after`, or None when it is left out. Without band_names the band is the
    opening's own unit after `after`, as before (mark ""). With them (node.json etch_renderer band_doc) the band belongs to the section after
    its anchor: the default's, else the first later section whose names give a shape (band_motifs); it draws the first of that section's
    shapes the page does not draw yet (the opening draws `shape`), mark "by_<code>" (the section's name that gave it); where every shape
    they give is drawn already, the opening's unit (the landscape the page drew before) or the next of band_next (the topic's row, then the
    default row) not drawn yet, mark "repeat"; None when the section's names give no shape (a place has none: until 12-01 the topic's next
    shape was drawn, marked "no_piece", a picture of nothing the section names; rules-1130 r24) or no shape is left (one motif, once a page)."""
    names = band_names(sub, after)
    if names is None: return after, shape, ""
    for u in [u for x in names for u in band_motifs(x)] + list(ER["band_next"].get(topic, [])) + list(ER["band_next"]["default"]):
        if u not in drawn_units: refuse(f"etch band: no {u!r} unit (the etching draws {', '.join(drawn_units)})")
    at = next((j - 1 for j in range(after + 1, len(names)) if band_motifs(names[j])), after)
    own = band_motifs(names[at + 1]) if at + 1 < len(names) else []
    used = {shape}
    fit = next(((u, c) for c in (names[at + 1] if at + 1 < len(names) else []) for u in ER["band_motifs"].get(c, []) if u not in used), None)
    if fit: return at, fit[0], "by_" + fit[1]
    if not own: return None   # no_piece: the section's names give no shape (places only): no band, not a filler of the topic's (12-01, rules-1130 r24)
    rest = next((u for u in [shape, *ER["band_next"].get(topic, []), *ER["band_next"]["default"]] if u not in used), None)
    return (at, rest, "repeat") if rest else None


def band_after(sub):
    """The section index a subject asks the band after (its band_after: a whole number from 0), None when it asks for none; any other value is refused."""
    v = sub.get("band_after") if isinstance(sub, dict) else None
    if v is None: return None
    if isinstance(v, float) and v.is_integer(): v = int(v)
    if isinstance(v, bool) or not isinstance(v, int) or v < 0: refuse(f"subject.band_after: {v!r} is not a section index (a whole number from 0)")
    return v


# ---------------------------------------------------------------- the collage (topics.collage_renderer: runtime/illus_hero/collage/draw.py)
CR = TOPICS["collage_renderer"]


def collage_knobs(inp):
    """{knob: value} of the collage's own composition knobs (composition_knobs whose renderers are [collage]): each the request's
    composition value, else its default; a value off its min..max (or not a number) is refused. Unknown knob names, and the other renderers'
    knobs, are refused by check_knobs."""
    ck = REG["composition_knobs"]; comp = inp.get("composition") or {}; kn = {}
    for name, spec in ck.items():
        if spec.get("renderers") != ["collage"]: continue
        v = comp.get(name, spec["default"])
        if isinstance(v, bool) or not isinstance(v, (int, float)): refuse(f"composition knob {name}: {v!r} is no number")
        check_range(name, v, spec); kn[name] = float(v)
    if kn["queue_far_h"] >= kn["hero_h"] or kn["queue_far_foot"] >= kn["hero_foot"] or kn["queue_far_x"] <= kn["hero_x"]:
        refuse("composition knobs: the queue's far end must be smaller, higher and right of the hero")      # (their ranges keep it so; a guard)
    return kn


def collage_accent(inp, topic):
    """The accent of a collage proportion request (compose_subject checks a tally's): accent_of (the page's accent unless the request names a hex)."""
    acc = accent_of(inp)
    return acc


def build_collage(inp):
    """The same reply the other paths give, drawn by runtime/illus_hero/collage (engraving cut-outs in a perspective queue, K of N in the accent).
    Two subjects: a proportion (takes_proportion: N = proportion.figures, K the lit of proportion_flags, its declared count and total required and
    checked there exactly as for the scene renderer; scene <topic>.proportion), or a tally of N members (its declared count and total required here,
    since the picture is read by counting its accent figures, and, as for every renderer, the members the rule holds for and the members given:
    lit_codes, by compose_subject's check of the request). N off collage_renderer.figures, or any other layout, is `unavailable` (the page's strip
    stands in). Its layout knobs are collage_knobs (defaults and ranges in composition_knobs; off range refused; the other renderers' knobs refused).
    The pack missing or damaged is `unavailable`; a reply over max_svg_bytes is `unavailable`. Colours: hex only (the page's check): the request's
    accent, else the page's (accent_of)."""
    t0 = time.time(); width = inp.get("width")
    if isinstance(width, float) and width.is_integer(): width = int(width)
    if isinstance(width, bool) or not isinstance(width, int) or not WIDTH[0] <= width <= WIDTH[1]: refuse(f"width: {width!r} is not a whole number on {WIDTH[0]}..{WIDTH[1]}")
    sub = inp.get("subject"); topic = topic_of(inp.get("family"))
    if not isinstance(sub, dict): refuse("subject: an object required")
    lo, hi = CR["figures"]
    if takes_proportion(inp):
        kind = "proportion"; p = sub.get("proportion"); n = p.get("figures") if isinstance(p, dict) else None
        if isinstance(n, int) and not isinstance(n, bool) and SR["figures"][0] <= n <= SR["figures"][1] and not lo <= n <= hi:
            raise Unavailable("not_drawn", f"collage: a proportion of {n} figures, the collage draws {lo} to {hi}")      # the page's strip stands in
        flags = proportion_flags(sub)      # the share, N and the declared count and total, refused exactly as for the scene renderer
        check_knobs(dict(inp.get("composition") or {}), "collage"); acc = collage_accent(inp, topic)
        n, k = len(flags), sum(flags); seed_codes = [f"share={Decimal(repr(float(p['share'])))}"]
    else:
        kind = kind_of(inp)
        if kind not in CR["kinds"]: raise Unavailable("not_drawn", f"collage: the {kind!r} layout is not drawn by the collage")      # the page's strip stands in
        ms = sub.get("members")
        if isinstance(ms, list) and not lo <= len(ms) <= hi: raise Unavailable("not_drawn", f"collage: {len(ms)} members, the collage draws {lo} to {hi} figures")
        dec = sub.get("declared")
        if not isinstance(dec, dict) or "count" not in dec or "total" not in dec: refuse("subject.declared: the collage needs the declared count and total (its accent figures are counted)")
        _, _, acc, _ = compose_subject(inp, renderer="collage")      # the request's own check: knobs, ground, accent, and the recount (lit_codes) against declared
        ms = members_of(sub); n, k = len(ms), len(lit_codes(sub)); seed_codes = [m["code"] for m in ms]
    kn = collage_knobs(inp)
    import importlib.util
    spec = importlib.util.spec_from_file_location("collage_draw", os.path.join(HERE, "collage", "draw.py"))
    CD = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(CD)
        d = CD.draw(seed_codes, k, n, width, acc.lower(), CR, kn)
    except getattr(CD, "PackError", ()) as e: raise Unavailable("child_failed", str(e))
    sk = width / float(CD.CW); h = round(CD.CH * sk, 2)
    svg = f'<g transform="scale({sk:.5f})">{d["inner"]}</g>'
    if len(svg) > CR["max_svg_bytes"]: raise Unavailable("child_failed", f"collage: {len(svg)} bytes, over the {CR['max_svg_bytes']} the collage may reply")
    comp = dict(scene=f"{topic}.{kind}", renderer="collage", **d["composition"])
    return svg, float(width), h, {"collage": round(time.time() - t0, 2), "total": round(time.time() - t0, 2)}, f"{topic}.{kind}", comp


# ---------------------------------------------------------------- the scene renderer (topics.scene_renderer: runtime/illus_hero/scene/scene.mjs)
SR = TOPICS["scene_renderer"]


def proportion_flags(sub):
    """The lit flags of a subject's proportion ({"proportion": {"share", "figures", "declared": {"count", "total"}}}; the subject's own top-level
    declared belongs to its own form and is not read here): N figures, the first K lit,
    K = N x share rounded half to even (GB/T 8170, as layer 1's fixed_exact) on the share's decimal value as written (Decimal(repr(share)); Python's
    round() is half-even too, but on the binary product, where 0.1-style drift can move a tie). Refused when K is not declared.count or N not declared.total:
    the page prints the share, the picture shows K of N, and the two must agree. A share outside 0..1 or N outside topics.scene_renderer.figures is refused."""
    p = sub.get("proportion")
    if not isinstance(p, dict): refuse("subject.proportion: an object {share, figures} required")
    share = number(p.get("share"), "subject.proportion.share")
    if not 0.0 <= share <= 1.0: refuse(f"subject.proportion.share: {share!r} is not on 0..1")
    n = p.get("figures"); lo, hi = SR["figures"]
    if isinstance(n, bool) or not isinstance(n, int) or not lo <= n <= hi: refuse(f"subject.proportion.figures: {n!r} is not a whole number on {lo}..{hi}")
    k = int((Decimal(repr(share)) * n).to_integral_value(rounding=ROUND_HALF_EVEN))
    dec = p.get("declared")
    if not isinstance(dec, dict) or "count" not in dec or "total" not in dec: refuse("subject.proportion.declared: a proportion needs its declared count and total")
    if dec["count"] != k: refuse(f"subject.proportion.declared.count {dec['count']!r} is not the {k} of {n} figures the share {share!r} gives (half to even)")
    if dec["total"] != n: refuse(f"subject.proportion.declared.total {dec['total']!r} is not the {n} figures asked")
    return [i < k for i in range(n)]


def ranked_items(sub, kind):
    """(figures, omitted) of a rank or pair subject (the rank lead's and the ends/spread lead's members, findings.py illus_pair): the members
    highest first (ties by code, as layout_rank and layout_pair order them), rank lighting the highest and pair the highest and the lowest, recomputed
    from the values; a member's own flag, when given, must be the rule's, and a declared count or total must be the lit and the members. More members
    than topics.scene_renderer.fold's head + tail keep the head and the tail, the middle one gap marker {"gap": true}; `omitted` is the members folded
    (the page prints its own caption from it, as for layout_rank). A pair whose highest is its lowest has no ends and is refused."""
    ms = members_of(sub); val = {m["code"]: float(m["value"]) for m in ms}
    order = sorted(val, key=lambda c: (-val[c], c))
    if kind == "pair":
        if val[order[0]] == val[order[-1]]: refuse("subject: a pair needs a highest above the lowest")
        lit = {order[0], order[-1]}
    else:
        lit = {order[0]}
    for m in ms:
        if "flag" in m and bool(m["flag"]) != (m["code"] in lit): refuse(f"subject.members: the flag of {m['code']} is not the one the {kind} gives")
    dec = sub.get("declared") or {}
    if "count" in dec and dec["count"] != len(lit): refuse(f"subject.declared.count {dec['count']!r} is not the {len(lit)} members the {kind} lights")
    if "total" in dec and dec["total"] != len(ms): refuse(f"subject.declared.total {dec['total']!r} is not the {len(ms)} members given")
    items = [{"lit": c in lit} for c in order]; head, tail = SR["fold"]
    if len(items) <= head + tail: return items, 0
    return items[:head] + [{"gap": True}] + items[-tail:], len(items) - head - tail


def scene_knobs(inp, topic):
    """(accent, composition knobs) of a scene request that compose_subject does not check (a proportion, a rank, a pair): the knobs registered
    and the scene renderer's, the reading order one of its values, the accent hex (accent_of: the page's when none is given)."""
    ck = REG["composition_knobs"]; comp_in = dict(inp.get("composition", {})); check_knobs(comp_in, "scene")
    c = {k: s.get("default") for k, s in ck.items()}; c.update(comp_in)
    if c["reading_order"] not in ck["reading_order"]["values"]: refuse("reading_order must be left_to_right or right_to_left")
    acc = accent_of(inp)
    return acc, c


def shape_fits(cond, form, style, n):
    """Whether a request of this form, resolved style and figure count meets one condition of the registry (a scene_choice rule's `when`, a
    scene's `draws`): form / forms, style / styles, n_max; a key the condition does not name holds."""
    one = lambda k, v: (k not in cond or cond[k] == v) and (k + "s" not in cond or v in cond[k + "s"])
    return one("form", form) and one("style", style) and ("n_max" not in cond or n <= cond["n_max"])


def pick_scene_of(given, form, style, n):
    """The scene a scene request draws (topics.scene_renderer): the scene knob when given (refused when its `draws` cannot hold the data), else the
    first scene_choice rule the data's shape fits, else scene_default."""
    if given is not None:
        if not shape_fits(SR["draws"][given], form, style, n): refuse(f"scene {given!r} cannot draw a {form} of {n} figures in the {style} style ({json.dumps(SR['draws'][given])})")
        return given
    return next((r["scene"] for r in SR["scene_choice"] if shape_fits(r["when"], form, style, n)), SR["scene_default"])


def node_path():
    """The node program the scene child runs: `node` on PATH, as next_leaf Runner::node starts its children (the caller passes PATH through)."""
    p = shutil.which("node")
    if not p: raise Unavailable("env_missing", "node is not installed (looked on PATH)")
    return p


def ask_child(cmd, request, deadline):
    """One JSON line to a child and its one reply line back within `deadline` (the environment PATH, HOME and LANG only, as the caller's own
    children get); (reply, seconds). A child that does not start, fails, is too slow or gives no JSON object is `unavailable`."""
    t = time.time(); name = os.path.basename(cmd[-1])
    env = {k: os.environ[k] for k in ("PATH", "HOME", "LANG") if k in os.environ}
    try: p = subprocess.run(cmd, input=json.dumps(request) + "\n", capture_output=True, text=True, timeout=deadline, env=env)
    except subprocess.TimeoutExpired: raise Unavailable("child_failed", f"{name} took longer than {deadline:.0f} s")
    except OSError as e: raise Unavailable("child_failed", f"{name} did not start: {e}")
    if p.returncode: raise Unavailable("child_failed", f"{name} failed: {(p.stdout + p.stderr)[-300:]}")
    line = next((l for l in p.stdout.splitlines() if l.strip()), None)
    try: reply = json.loads(line) if line is not None else None
    except json.JSONDecodeError: reply = None
    if not isinstance(reply, dict): raise Unavailable("child_failed", f"{name} gave no reply line")
    return reply, round(time.time() - t, 2)


def build_scene(inp):
    """The same reply the other paths give, drawn by the scene node (topics.scene_renderer). The lit flags are this child's: a rule subject's
    members in order_members order (the lit first), lit by lit_codes (the tally's own recount; compose_subject checks the request as for any
    renderer), a proportion subject's first K of N (proportion_flags), or a rank or pair subject's members highest first, each lit where it
    stands, the middle folded into one gap marker (ranked_items; request order: given, the reply's gaps the markers sent). The node draws the flags it is given; its reply's lit and total must
    be the recomputed ones, or the request is refused. Colours: hex only (the page's check): the page's ink and paper tokens, the request's accent (accent_of); one_accent leaves it the reply's only strong colour."""
    t0 = time.time(); width = inp.get("width")
    if isinstance(width, float) and width.is_integer(): width = int(width)
    if isinstance(width, bool) or not isinstance(width, int) or not WIDTH[0] <= width <= WIDTH[1]: refuse(f"width: {width!r} is not a whole number on {WIDTH[0]}..{WIDTH[1]}")
    sub = inp.get("subject"); topic = topic_of(inp.get("family")); ck = REG["composition_knobs"]
    if not isinstance(sub, dict): refuse("subject: an object required")
    given, omitted = False, 0      # given: the figures stand in the order sent (rank, pair), each lit where it stands, the middle a gap marker
    if takes_proportion(inp):
        flags = proportion_flags(sub); kind = "proportion"; acc, c = scene_knobs(inp, topic)
    else:
        kind = kind_of(inp)
        if kind not in SR["kinds"]: raise Unavailable("not_drawn", f"scene: the {kind!r} layout is not drawn by the scene renderer")      # the page's strip stands in
        if kind == "tally":
            _, _, acc, c = compose_subject(inp, renderer="scene")
            ms = members_of(sub); lit = lit_codes(sub)
            flags = [m["code"] in lit for m in order_members(ms, lit)]
        else:
            items, omitted = ranked_items(sub, kind); acc, c = scene_knobs(inp, topic); given = True
    style = c["style"] if c["style"] is not None else TOPICS["scenes"][topic]["style"]
    if style not in ck["style"]["values"]: refuse(f"style {style!r} is none of {'|'.join(ck['style']['values'])}")
    if c["scene"] is not None and c["scene"] not in ck["scene"]["values"]: refuse(f"scene {c['scene']!r} is none of {'|'.join(ck['scene']['values'])}")
    if isinstance(c["seed"], bool) or not isinstance(c["seed"], int): refuse(f"seed: {c['seed']!r} is not a whole number")
    if not given: items = [{"lit": f} for f in flags]
    scene = pick_scene_of(c["scene"], kind, style, sum(1 for f in items if "gap" not in f))
    if c["reading_order"] == "right_to_left": items = items[::-1]
    cols = page_colours(["--t-title", "--bg"])
    request = {"scene": scene, "style": style, "seed": c["seed"], "figures": items, "box": dict(SR["box"]),
               "palette": {"ink": cols["--t-title"], "paper": cols["--bg"], "accent": acc.lower()}, **({"order": "given"} if given else {})}
    reply, secs = ask_child([node_path(), os.path.join(HERE, SR["script"])], request, SR["deadline"])
    if "refused" in reply: refuse(f"scene: {reply['refused']}")
    k = sum(1 for f in items if f.get("lit")); n = sum(1 for f in items if "gap" not in f); gaps = len(items) - n
    if reply.get("lit") != k or isinstance(reply.get("lit"), bool) or reply.get("total") != n or isinstance(reply.get("total"), bool):
        refuse(f"scene: the node drew {reply.get('lit')!r} lit of {reply.get('total')!r}, asked {k} of {n}")
    if given and (reply.get("gaps") != gaps or isinstance(reply.get("gaps"), bool)): refuse(f"scene: the node drew {reply.get('gaps')!r} gaps, asked {gaps}")
    svg, rw, rh, dropped = reply.get("svg"), reply.get("w"), reply.get("h"), reply.get("dropped", [])
    if not isinstance(svg, str) or not isinstance(dropped, list): refuse("scene: the reply has no svg or no dropped list")
    rw, rh = number(rw, "scene reply w"), number(rh, "scene reply h")
    if rw <= 0 or rh <= 0: refuse(f"scene: drawn {rw}x{rh}")
    body = svg.strip()
    if body.startswith("<svg"): body = body[body.index(">") + 1:body.rindex("</svg>")]      # the hero is the inside of the page's own svg
    sk = width / rw; h = round(rh * sk, 2)
    name = f"{topic}.{kind}"
    comp = dict(scene=name, renderer="scene", style=style, scene_layout=scene, layout=f"{scene}-{k}of{n}" + (f"-{omitted}folded" if omitted else ""), objects=n, lit=k, omitted=omitted,
                dropped=[str(d) for d in dropped])
    return f'<g transform="scale({sk:.5f})">{one_accent(body, acc.lower())}</g>', float(width), h, {"scene": secs, "total": round(time.time() - t0, 2)}, name, comp


# ---------------------------------------------------------------- the lead scene (runtime/illus_hero/lead_scene.py): the page's top picture, drawn from the subject alone
def build_lead_scene(inp):
    """The same reply the other paths give, drawn by lead_scene.draw: the subject is the contract (look scene, template, lit, others, family, direction, seed, identity), the accent the
    page's (accent_of), the ground the request's when it is a #rrggbb (else the colour set's paper). A malformed subject is refused. The opening's fallback chain (12-03, no page
    without an opening): a template with no picture for the subject (a scene that needs a direction, a falling page-red object, no other object ...) gives way to the name row
    of the places its headline names (at most two, 12-04) (identity_row: a landmark where identity.json has one, else a dot, one colour a country; the page prints the names), its scene name identity_row and its composition
    saying which template fell and why (fell_from, fell_why); only a subject the name row cannot draw either (no page-red code) is `unavailable` (not_drawn: the page's strip
    stands in). It reads no value, makes no number and no word."""
    t0 = time.time(); width = inp.get("width")
    if isinstance(width, float) and width.is_integer(): width = int(width)
    if isinstance(width, bool) or not isinstance(width, int) or not WIDTH[0] <= width <= WIDTH[1]: refuse(f"width: {width!r} is not a whole number on {WIDTH[0]}..{WIDTH[1]}")
    sub = inp.get("subject")
    if not isinstance(sub, dict): refuse("subject: an object required")
    import lead_scene as LS
    g = inp.get("ground"); g = g if isinstance(g, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", g) else None
    d = LS.draw(sub, width, accent_of(inp), g); fell = {}
    if "refused" in d: refuse("; ".join(d["refused"]))
    if "none" in d and sub["template"] not in ("identity_row", "lead_chart"):      # lead_chart: the page's lead chart opens it, no picture and no name row (12-04)
        row = LS.fell_back(sub)
        d2 = LS.draw(row, width, accent_of(inp), g)
        if "svg" in d2: fell, d, sub = {"fell_from": sub["template"], "fell_why": d["none"]}, d2, row
        else: d = {"none": f"{d['none']}; the name row: {d2.get('none') or '; '.join(d2.get('refused') or [])}"}
    if "none" in d: raise Unavailable("not_drawn", f"lead scene: {d['none']}")
    name = d["scene"] + (".default" if inp.get("set") == "default" else "")
    comp = dict(scene=name, renderer="lead_scene", template=sub["template"], lit=list(sub["lit"]), others=list(sub["others"]), **fell)
    return d["svg"], d["w"], d["h"], {"lead_scene": round(time.time() - t0, 2), "total": round(time.time() - t0, 2)}, name, comp


def counted_of(inp, drawer, comp):
    """What a drawn picture counts, in the subject's own form, for layer 1 to count again (12-04: next_facts scene_recheck reads it from the
    page's knobs.drawn.illus_hero.counted, which Rust keeps from this reply): the up-and-down scene drawn with its columns (lead_scene, the
    template event_up_down, no fall back) its columns as drawn with the red and the other code they stand for; a picture lit under a rule
    (a tally, two groups) or from a split year (a series) its members or years, its rule or split, and the declared count and total of the
    units this child lit (lit_codes, the split; groups by key); a proportion drawn (takes_proportion) its share, figures and the K of N
    proportion_flags lit. Any other drawn picture counts nothing: {}. Never None for a drawn reply (layer 1 refuses a drawn picture that
    says nothing of what it counts). It reads no value the subject does not carry."""
    sub = inp.get("subject")
    if not isinstance(sub, dict): return {}
    if drawer == "lead_scene":
        c = comp or {}
        if sub.get("columns") and c.get("template") == "event_up_down" and not c.get("fell_from"):
            return {"columns": sub["columns"], "lit": list(sub["lit"][:1]), "others": list(sub["others"][:1])}
        return {}
    out = {}
    if takes_proportion(inp):
        p = sub["proportion"]
        out["proportion"] = {"share": p["share"], "figures": p["figures"], "declared": {"count": sum(proportion_flags(sub)), "total": p["figures"]}}
    if "declared" not in sub: return out
    if isinstance(sub.get("groups"), list) and sub.get("rule") is not None:
        dec = {g["key"]: {"count": len(lit_codes({"members": g.get("members"), "rule": sub["rule"]})), "total": len(g.get("members") or [])} for g in sub["groups"]}
        out.update(groups=sub["groups"], rule=sub["rule"], declared={"groups": dec})
    elif isinstance(sub.get("series"), list) and sub.get("split") is not None:
        ys = sub["series"]
        out.update(series=ys, split=sub["split"], declared={"count": sum(1 for y in ys if y["t"] >= sub["split"]), "total": len(ys)})
    elif isinstance(sub.get("members"), list) and sub.get("rule") is not None:
        out.update(members=sub["members"], rule=sub["rule"], declared={"count": len(lit_codes({"members": sub["members"], "rule": sub["rule"]})), "total": len(sub["members"])})
    return out


def serve():
    line = sys.stdin.readline()
    try:
        inp = json.loads(line)
        if not isinstance(inp, dict): raise Refused("the request is not an object")
        inp = without_ignored_proportion(inp)
        drawer = renderer_of(inp)
        if inp.get("set") == "default" and drawer not in ("etch", "lead_scene"): raise Unavailable("not_drawn", "the default set (no piece set names the page's tables) draws the etching and the lead scene only")
        if drawer == "line": svg, w, h, secs, name, comp = build_line(inp)
        elif drawer == "people": svg, w, h, secs, name, comp = build_people(inp)
        elif drawer == "scene": svg, w, h, secs, name, comp = build_scene(inp)
        elif drawer == "collage": svg, w, h, secs, name, comp = build_collage(inp)
        elif drawer == "etch": svg, w, h, secs, name, comp = build_etch(inp)
        elif drawer == "lead_scene": svg, w, h, secs, name, comp = build_lead_scene(inp)
        else:
            with tempfile.TemporaryDirectory(prefix="illus-hero-") as work:
                svg, w, h, secs, name, comp = build(inp, work)
        dropped = comp.pop("dropped", []) if comp else []
        bands = comp.pop("bands", None) if comp else None      # further pictures of the same reply (the etching's band), each with its anchor
        reply = {"svg": svg, "w": w, "h": h, "dropped": dropped, "scene": name, "seconds": secs, **({"composition": comp, "omitted": comp.get("omitted", 0), "omitted_label_key": TOPICS["omitted"]["label_key"]} if comp else {}),
                 **({"bands": bands} if bands else {}), "counted": counted_of(inp, drawer, comp)}
    except Refused as e: reply = {"refused": [str(e)]}
    except Unavailable as e: reply = {"unavailable": str(e), "code": e.code}
    except json.JSONDecodeError as e: reply = {"refused": [f"the request is not JSON: {e}"]}
    sys.stdout.write(json.dumps(reply) + "\n"); sys.stdout.flush()


if __name__ == "__main__":
    serve()
