"""'Change' rules for lead_scene (stdlib). Each produced hero carries a signature; a batch (same domain, same run) must not repeat
(template, main-parts) and must rotate palette and viewpoint.  plan_batch() assigns palette+viewpoint greedily; violations() audits a finished batch.
Viewpoints (registry): iso_overview | close_up | section_aerial. Only iso_overview has a template today; close_up/section_aerial are declared so the
rule can fail loudly ('no template for needed viewpoint') instead of silently repeating."""
VIEWPOINTS = ["iso_overview", "close_up", "section_aerial"]
PALETTES = ["porcelain", "palm", "wire"]          # 'grey' (baseline) is allowed once per batch
IMPLEMENTED_VIEWPOINTS = {"iso_overview"}
def sig(entry): return (entry["template"], frozenset(entry["main_parts"]))
def violations(batch):
    """batch: list of dict(page, domain, template, main_parts, palette, viewpoint). Returns list of strings (empty = ok)."""
    v = []
    for i, a in enumerate(batch):
        for b in batch[i + 1:]:
            if a["domain"] == b["domain"] and sig(a) == sig(b): v.append(f"repeat template+main parts in domain {a['domain']}: {a['page']} / {b['page']}")
    for a, b in zip(batch, batch[1:]):
        if a["palette"] == b["palette"] and a["palette"] != "grey": v.append(f"same palette twice in a row: {a['page']} / {b['page']}")
        if a["viewpoint"] == b["viewpoint"]: v.append(f"same viewpoint twice in a row: {a['page']} / {b['page']}")
    if len(batch) >= 3 and len({e["viewpoint"] for e in batch}) < 3: v.append("batch of >=3 pages uses fewer than 3 viewpoints")
    return v
def plan_batch(pages):
    """pages: list of dict(page, domain, template, main_parts). Assign rotating palette + viewpoint; fails if a needed viewpoint has no template."""
    out = []
    for i, p in enumerate(pages):
        vp = VIEWPOINTS[i % 3]; q = dict(p, palette=PALETTES[i % 3], viewpoint=vp)
        if vp not in IMPLEMENTED_VIEWPOINTS: q["blocked"] = f"no template for viewpoint {vp}"
        out.append(q)
    return out
