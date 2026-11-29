"""Generate synthetic but realistic telecom antenna sites for Cameroon.

Usage: python3 -I generate.py <regions.geo.json> <out data.json>

Sites are scattered around real cities (density ~ population), along the main
roads, and sparsely in rural areas. Everything is clipped to the country outline.
"""
import json
import math
import random
import sys

random.seed(237)  # Cameroon dialing code, for reproducibility

# name, code, lat, lon, population (thousands)
CITIES = [
    ("Douala", "DLA", 4.051, 9.768, 3700),
    ("Yaoundé", "YAO", 3.867, 11.517, 4100),
    ("Garoua", "GAR", 9.301, 13.397, 600),
    ("Bamenda", "BDA", 5.959, 10.146, 500),
    ("Maroua", "MAR", 10.591, 14.316, 460),
    ("Bafoussam", "BFM", 5.478, 10.418, 410),
    ("Ngaoundéré", "NGE", 7.322, 13.584, 330),
    ("Bertoua", "BTA", 4.577, 13.684, 220),
    ("Ebolowa", "EBO", 2.916, 11.150, 120),
    ("Kumba", "KUM", 4.636, 9.446, 200),
    ("Limbé", "LIM", 4.024, 9.205, 130),
    ("Buea", "BUE", 4.153, 9.243, 130),
    ("Nkongsamba", "NKS", 4.954, 9.940, 120),
    ("Edéa", "EDE", 3.800, 10.134, 120),
    ("Kribi", "KRI", 2.940, 9.910, 80),
    ("Dschang", "DSC", 5.445, 10.053, 100),
    ("Foumban", "FOU", 5.727, 10.900, 120),
    ("Bafia", "BAF", 4.750, 11.230, 80),
    ("Mbalmayo", "MBA", 3.516, 11.500, 80),
    ("Sangmélima", "SAN", 2.933, 11.983, 70),
    ("Batouri", "BAT", 4.433, 14.367, 50),
    ("Yokadouma", "YOK", 3.517, 15.050, 40),
    ("Kousséri", "KOU", 12.077, 15.031, 140),
    ("Guider", "GUI", 9.934, 13.946, 80),
    ("Mokolo", "MOK", 10.742, 13.803, 60),
    ("Tibati", "TIB", 6.466, 12.628, 50),
    ("Meiganga", "MEI", 6.517, 14.300, 60),
    ("Mamfé", "MAM", 5.767, 9.283, 50),
    ("Wum", "WUM", 6.383, 10.067, 60),
    ("Bangangté", "BGT", 5.150, 10.517, 70),
    ("Mbouda", "MBD", 5.633, 10.250, 90),
    ("Loum", "LOU", 4.717, 9.733, 80),
    ("Tiko", "TIK", 4.075, 9.360, 60),
    ("Ambam", "AMB", 2.388, 11.283, 30),
    ("Abong-Mbang", "ABM", 3.983, 13.183, 30),
    ("Yagoua", "YAG", 10.342, 15.236, 70),
]
CITY_BY_NAME = {c[0]: c for c in CITIES}

# Main roads / corridors (city names in order)
ROADS = [
    ["Douala", "Edéa", "Yaoundé"],
    ["Yaoundé", "Mbalmayo", "Sangmélima"],
    ["Yaoundé", "Ebolowa", "Ambam"],
    ["Yaoundé", "Bafia", "Bafoussam"],
    ["Douala", "Loum", "Nkongsamba", "Bafoussam"],
    ["Bafoussam", "Bamenda"],
    ["Bafoussam", "Foumban"],
    ["Bafoussam", "Dschang"],
    ["Bafoussam", "Mbouda", "Bamenda"],
    ["Bafoussam", "Bangangté", "Douala"],
    ["Bamenda", "Wum"],
    ["Douala", "Tiko", "Buea", "Limbé"],
    ["Douala", "Kumba", "Mamfé"],
    ["Edéa", "Kribi"],
    ["Yaoundé", "Abong-Mbang", "Bertoua"],
    ["Bertoua", "Batouri"],
    ["Bertoua", "Yokadouma"],
    ["Yaoundé", "Tibati", "Ngaoundéré"],
    ["Ngaoundéré", "Meiganga"],
    ["Ngaoundéré", "Garoua"],
    ["Garoua", "Guider"],
    ["Garoua", "Maroua"],
    ["Maroua", "Mokolo"],
    ["Maroua", "Yagoua"],
    ["Maroua", "Kousséri"],
]

# Network shares of sites (rough market structure)
OPERATORS = [("Orange", 0.43), ("MTN", 0.40), ("Nexttel", 0.13), ("Camtel", 0.04)]
OP_CODE = {"Orange": "ORA", "MTN": "MTN", "Nexttel": "NXT", "Camtel": "CAM"}


def load_polygon(path):
    """Outer rings of every region polygon in the GeoJSON."""
    rings = []
    for f in json.load(open(path))["features"]:
        geom = f["geometry"]
        polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
        rings.extend(p[0] for p in polys)
    return rings


def inside(lon, lat, ring):
    c = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / (yj - yi) + xi:
            c = not c
        j = i
    return c


def in_country(lon, lat, rings):
    return any(inside(lon, lat, r) for r in rings)


def km_to_deg(km_east, km_north, lat):
    return km_east / (111.32 * math.cos(math.radians(lat))), km_north / 110.57


def haversine(lat1, lon1, lat2, lon2):
    p = math.pi / 180
    a = (
        math.sin((lat2 - lat1) * p / 2) ** 2
        + math.cos(lat1 * p) * math.cos(lat2 * p) * math.sin((lon2 - lon1) * p / 2) ** 2
    )
    return 12742 * math.asin(math.sqrt(a))


def pick(weighted):
    r = random.random()
    acc = 0
    for item, w in weighted:
        acc += w
        if r <= acc:
            return item
    return weighted[-1][0]


def build_trees(sites, hubs):
    """Backhaul topology: per (hub, operator), several feeders grow as trees.

    Feeder roots are spread with farthest-first sampling and linked to the hub;
    every other site then attaches to its nearest already-connected site (Prim).
    Output order guarantees a parent always comes before its children.
    Adds 'pi' (parent index, -1 = linked straight to the hub) and 'br' (feeder id).
    """
    hub_by = {h["name"]: h for h in hubs}

    def km(a, b):
        dx = (a["lon"] - b["lon"]) * 111.32 * math.cos(math.radians((a["lat"] + b["lat"]) / 2))
        dy = (a["lat"] - b["lat"]) * 110.57
        return math.hypot(dx, dy)

    groups = {}
    for i, s in enumerate(sites):
        groups.setdefault((s["hub"], s["op"]), []).append(i)

    order, parent, branch = [], {}, {}
    next_branch = 0
    for key in sorted(groups):
        idxs = groups[key]
        hub = {"lat": hub_by[key[0]]["lat"], "lon": hub_by[key[0]]["lon"]}
        n = len(idxs)
        k = max(1, round(n / 14))
        first = min(idxs, key=lambda i: km(sites[i], hub))
        roots = [first]
        mind = {j: km(sites[first], sites[j]) for j in idxs}
        while len(roots) < k:
            nxt = max((j for j in idxs if j not in roots), key=lambda j: mind[j])
            roots.append(nxt)
            for j in idxs:
                mind[j] = min(mind[j], km(sites[nxt], sites[j]))
        in_tree = set(roots)
        dist, par = {}, {}
        for j in idxs:
            if j in in_tree:
                continue
            r = min(roots, key=lambda r: km(sites[r], sites[j]))
            dist[j], par[j] = km(sites[r], sites[j]), r
        for r in roots:
            order.append(r)
            parent[r] = -1
            branch[r] = next_branch
            next_branch += 1
        while len(in_tree) < n:
            j = min(dist, key=dist.get)
            del dist[j]
            in_tree.add(j)
            order.append(j)
            parent[j] = par[j]
            branch[j] = branch[par[j]]
            for m in dist:
                dd = km(sites[j], sites[m])
                if dd < dist[m]:
                    dist[m], par[m] = dd, j

    new_index = {old: pos for pos, old in enumerate(order)}
    out = []
    for old in order:
        s = dict(sites[old])
        s["pi"] = new_index[parent[old]] if parent[old] != -1 else -1
        s["br"] = branch[old]
        out.append(s)
    return out


def main(geo_path, out_path):
    rings = load_polygon(geo_path)
    raw = []  # (lat, lon, area_hint, nearest_city)

    # 1) Around cities: Gaussian scatter, density ~ population
    for _name, _code, lat, lon, pop in CITIES:
        n = max(6, round(pop / 5.5))
        sigma = 1.8 + 3.6 * math.sqrt(pop / 1000)  # km
        placed = 0
        while placed < n:
            de, dn = random.gauss(0, sigma), random.gauss(0, sigma)
            dlon, dlat = km_to_deg(de, dn, lat)
            la, lo = lat + dlat, lon + dlon
            if not in_country(lo, la, rings):
                continue
            d = math.hypot(de, dn)
            hint = "urbain" if d < sigma * 0.9 else "périurbain"
            raw.append((la, lo, hint))
            placed += 1

    # 2) Along main roads: a site every ~9-16 km, jittered
    for road in ROADS:
        pts = [CITY_BY_NAME[c] for c in road]
        for a, b in zip(pts, pts[1:]):
            dist = haversine(a[2], a[3], b[2], b[3])
            steps = max(1, int(dist / random.uniform(9, 16)))
            for s in range(1, steps):
                t = s / steps
                la = a[2] + (b[2] - a[2]) * t
                lo = a[3] + (b[3] - a[3]) * t
                dlon, dlat = km_to_deg(random.gauss(0, 1.8), random.gauss(0, 1.8), la)
                la, lo = la + dlat, lo + dlon
                if in_country(lo, la, rings):
                    raw.append((la, lo, "rural"))

    # 3) Sparse rural fill (denser in the populated west/north, thin in the east forest)
    tries = 0
    target = 650
    got = 0
    while got < target and tries < 100000:
        tries += 1
        lo = random.uniform(8.4, 16.2)
        la = random.uniform(1.6, 13.1)
        if not in_country(lo, la, rings):
            continue
        keep = 0.9 if lo < 12.5 else 0.35  # east: Congo-basin forest, sparse
        if random.random() > keep:
            continue
        raw.append((la, lo, "rural"))
        got += 1

    # City hubs (aggregation points) and backbone
    hubs = [
        {"name": n, "code": c, "lat": la, "lon": lo, "pop": p}
        for n, c, la, lo, p in CITIES
    ]
    backbone = []
    for road in ROADS:
        for a, b in zip(road, road[1:]):
            ca, cb = CITY_BY_NAME[a], CITY_BY_NAME[b]
            backbone.append(
                {"from": a, "to": b, "a": [ca[3], ca[2]], "b": [cb[3], cb[2]], "km": round(haversine(ca[2], ca[3], cb[2], cb[3]))}
            )

    sites = []
    counters = {}
    for la, lo, hint in raw:
        # nearest hub
        best = min(hubs, key=lambda h: haversine(la, lo, h["lat"], h["lon"]))
        dist_hub = haversine(la, lo, best["lat"], best["lon"])
        area = hint
        if hint != "rural" and best["pop"] < 100 and dist_hub > 8:
            area = "rural"

        op = pick(OPERATORS)
        # technology mix by area
        if area == "urbain":
            tech = pick([("4G", 0.68), ("3G", 0.24), ("2G", 0.05), ("5G", 0.03 if best["pop"] > 3000 else 0.0), ("4G", 1)])
        elif area == "périurbain":
            tech = pick([("4G", 0.50), ("3G", 0.30), ("2G", 0.20)])
        else:
            tech = pick([("2G", 0.52), ("3G", 0.26), ("4G", 0.22)])
        if op == "Camtel" and tech == "5G":
            tech = "4G"
        bands = {
            "2G": "GSM 900",
            "3G": "UMTS 2100",
            "4G": pick([("LTE 800", 0.3), ("LTE 1800", 0.5), ("LTE 2600", 0.2)]),
            "5G": "NR 3500",
        }[tech]

        # power source & backhaul
        if area == "urbain":
            power = pick([("réseau", 0.91), ("groupe électrogène", 0.07), ("solaire", 0.02)])
            backhaul = pick([("fibre", 0.60), ("faisceau hertzien", 0.40)])
            height = random.choice([25, 30, 35, 40, 45])
            load = random.randint(45, 96)
            radius = round(random.uniform(0.8, 2.4), 1)
        elif area == "périurbain":
            power = pick([("réseau", 0.75), ("groupe électrogène", 0.17), ("solaire", 0.08)])
            backhaul = pick([("fibre", 0.25), ("faisceau hertzien", 0.75)])
            height = random.choice([35, 40, 45, 50])
            load = random.randint(30, 85)
            radius = round(random.uniform(2.0, 5.0), 1)
        else:
            power = pick([("réseau", 0.42), ("solaire", 0.30), ("groupe électrogène", 0.28)])
            backhaul = pick([("faisceau hertzien", 0.62), ("VSAT", 0.26), ("fibre", 0.12)])
            height = random.choice([40, 45, 50, 60])
            load = random.randint(8, 58)
            radius = round(random.uniform(5.0, 14.0), 1)
        if tech == "2G":
            radius = round(radius * 1.3, 1)
        if tech in ("4G", "5G"):
            radius = round(radius * 0.8, 1)

        # status: off-grid power is the main cause of outages
        p_down = {"réseau": 0.012, "solaire": 0.035, "groupe électrogène": 0.06}[power]
        if backhaul == "VSAT":
            p_down += 0.015
        r = random.random()
        if r < p_down:
            status = "hors service"
            load = 0
        elif r < p_down + 0.045:
            status = "dégradé"
        else:
            status = "actif"

        counters[(OP_CODE[op], best["code"])] = counters.get((OP_CODE[op], best["code"]), 0) + 1
        sid = f"{OP_CODE[op]}-{best['code']}-{counters[(OP_CODE[op], best['code'])]:04d}"
        sites.append(
            {
                "id": sid,
                "op": op,
                "lat": round(la, 5),
                "lon": round(lo, 5),
                "tech": tech,
                "bands": bands,
                "area": area,
                "height": height,
                "power": power,
                "backhaul": backhaul,
                "load": load,
                "radius": radius,
                "status": status,
                "hub": best["name"],
                "hubKm": round(dist_hub, 1),
                "sectors": 3 if area != "rural" else random.choice([1, 2, 3]),
            }
        )

    sites = build_trees(sites, hubs)
    out = {"sites": sites, "hubs": hubs, "backbone": backbone}
    json.dump(out, open(out_path, "w"), ensure_ascii=False, separators=(",", ":"))

    # summary
    from collections import Counter

    print("sites:", len(sites))
    print("opérateurs:", dict(Counter(s["op"] for s in sites)))
    print("zones:", dict(Counter(s["area"] for s in sites)))
    print("statuts:", dict(Counter(s["status"] for s in sites)))
    print("techno:", dict(Counter(s["tech"] for s in sites)))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
