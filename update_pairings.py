import json
import sqlite3
from collections import defaultdict
from pathlib import Path

WORKDIR = Path(__file__).parent
DB_PATH = WORKDIR / "northwind.db"
PAIRINGS_PATH = WORKDIR / "product_pairings.json"
DESCRIPTIONS_PATH = WORKDIR / "product_description.json"


def read_json_array(path: Path):
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8", errors="ignore")
    if not text:
        return []
    # Strip BOM and surrounding whitespace
    text = text.lstrip("\ufeff").strip()
    # Fast path
    try:
        return json.loads(text)
    except Exception:
        # Try to locate the outer array if file has leading/trailing noise
        start = text.find("[")
        end = text.rfind("]")
        if start != -1 and end != -1 and end > start:
            candidate = text[start:end + 1]
            try:
                return json.loads(candidate)
            except Exception:
                pass
        # Fallback: empty if still unparsable
        return []


def load_products(conn):
    rows = conn.execute("SELECT ProductID, ProductName FROM Products").fetchall()
    id_to_name = {row[0]: row[1] for row in rows}
    return id_to_name


def compute_top_copurchases(conn, top_n=3):
    # Build symmetric co-purchase counts and pick top N per product
    sql = (
        "WITH raw_pairs AS (\n"
        "  SELECT a.ProductID AS p1, b.ProductID AS p2\n"
        "  FROM [Order Details] a\n"
        "  JOIN [Order Details] b\n"
        "    ON a.OrderID = b.OrderID\n"
        "   AND a.ProductID < b.ProductID\n"
        "), counts AS (\n"
        "  SELECT p1 AS pid, p2 AS other_pid, COUNT(*) AS together_count FROM raw_pairs GROUP BY p1,p2\n"
        "  UNION ALL\n"
        "  SELECT p2 AS pid, p1 AS other_pid, COUNT(*) AS together_count FROM raw_pairs GROUP BY p1,p2\n"
        ")\n"
        "SELECT pid, other_pid, together_count\n"
        "FROM counts\n"
    )
    rows = conn.execute(sql).fetchall()
    counts = defaultdict(list)
    for pid, other_pid, cnt in rows:
        counts[pid].append((other_pid, cnt))
    top = {}
    for pid, lst in counts.items():
        lst.sort(key=lambda x: (-x[1], x[0]))
        top[pid] = [other for other, _ in lst[:top_n]]
    return top


def build_semantic_candidates(id_to_desc):
    # Simple heuristics to propose semantic pairs
    # Map keyword -> candidate product IDs to suggest if present
    # These are conservative and limited
    KEYWORD_TO_PIDS = {
        "tea": [19, 21, 20],  # biscuits, scones, marmalade
        "chai": [19, 21, 20],
        "coffee": [68, 27, 48],  # longbreads, swiss chocolate, chocolate bars
        "chocolate": [43, 68],  # coffee, longbreads
        "cheese": [22, 23],  # crispbread, tunnbröd
        "spread": [21, 23],  # scones, bread
        "marmalade": [21, 23],
        "scone": [20, 23],  # marmalade, bread
        "seafood": [23, 22],  # bread, crispbread
        "herring": [23, 22],
        "prawn": [23, 22],
        "noodles": [70, 66],  # lager, okra (spicy)
        "lager": [68, 47],  # cookies, biscuits
        "stout": [47, 19],
        "ale": [47, 68],
        "dessert": [43, 1],  # coffee, chai
        "sweet": [43, 1],
        "bread": [20],
        "sauce": [23],
    }

    semantic_by_pid = defaultdict(list)
    for pid, desc in id_to_desc.items():
        if not desc:
            continue
        lower = desc.lower()
        suggestions = []
        for kw, pids in KEYWORD_TO_PIDS.items():
            if kw in lower:
                suggestions.extend(pids)
        # De-duplicate while preserving order
        seen = set()
        unique = []
        for s in suggestions:
            if s == pid:
                continue
            if s not in seen:
                seen.add(s)
                unique.append(s)
        if unique:
            semantic_by_pid[pid] = unique
    return semantic_by_pid


def load_existing_semantics():
    existing = read_json_array(PAIRINGS_PATH)
    sem = defaultdict(set)
    for obj in existing:
        pid = obj.get("product_id")
        for p in obj.get("pairs_with", []):
            if p.get("relationship") == "semantic only":
                sem[pid].add(p.get("product_id"))
    return sem


def main():
    conn = sqlite3.connect(DB_PATH)
    id_to_name = load_products(conn)

    # Load descriptions
    desc_items = read_json_array(DESCRIPTIONS_PATH)
    id_to_desc = {item.get("product_id"): item.get("description", "") for item in desc_items}

    # Data-driven top 3
    top_data = compute_top_copurchases(conn, top_n=3)

    # Semantic suggestions by heuristics + keep existing semantic pairs
    heuristic_sem = build_semantic_candidates(id_to_desc)
    existing_sem = load_existing_semantics()

    # Build combined mapping
    by_pid = {}
    for pid, name in id_to_name.items():
        data_ids = top_data.get(pid, [])
        # Limit to at most 3
        data_ids = data_ids[:3]

        # Start semantic list with existing ones to avoid losing them
        semantic_ids = list(existing_sem.get(pid, []))
        # Add heuristic suggestions not already present
        for sid in heuristic_sem.get(pid, []):
            if sid not in semantic_ids:
                semantic_ids.append(sid)
        # Limit semantics to at most 3
        semantic_ids = semantic_ids[:3]

        pairs = []
        for oid in data_ids:
            if oid == pid:
                continue
            pairs.append({
                "product_name": id_to_name.get(oid, str(oid)),
                "product_id": oid,
                "relationship": "data-driven",
            })
        for oid in semantic_ids:
            if oid == pid:
                continue
            pairs.append({
                "product_name": id_to_name.get(oid, str(oid)),
                "product_id": oid,
                "relationship": "semantic only",
            })

        by_pid[pid] = {
            "product_name": name,
            "product_id": pid,
            "pairs_with": pairs,
        }

    # Enforce bidirectionality and de-duplicate
    for pid, obj in list(by_pid.items()):
        for p in list(obj["pairs_with"]):
            other = p["product_id"]
            rel = p["relationship"]
            other_obj = by_pid.get(other)
            if not other_obj:
                continue
            # Check if reverse exists with same relationship
            if not any((q.get("product_id") == pid and q.get("relationship") == rel) for q in other_obj["pairs_with"]):
                other_obj["pairs_with"].append({
                    "product_name": obj["product_name"],
                    "product_id": pid,
                    "relationship": rel,
                })

    # Final de-dup per product by (product_id, relationship)
    for pid, obj in by_pid.items():
        seen = set()
        dedup = []
        for p in obj["pairs_with"]:
            key = (p["product_id"], p["relationship"])
            if key in seen:
                continue
            seen.add(key)
            dedup.append(p)
        obj["pairs_with"] = dedup

    # Write out sorted by product_id
    out = [by_pid[pid] for pid in sorted(by_pid.keys())]
    PAIRINGS_PATH.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()


