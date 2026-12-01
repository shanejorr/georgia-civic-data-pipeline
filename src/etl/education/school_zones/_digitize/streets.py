"""Rebuild zones from a district's street listing, on TIGER/Line 2020 streets.

Some districts publish assignments only as a street list: street (with a town,
a house-number range, an odd/even side) -> school per level. Each row is
matched to the sides of TIGER 2020 EDGES street segments by normalized name,
town (the side's 2020 place), overlapping address range and parity; the
segment's length is credited to the school on that side, in the census block
the side faces (TIGER FACES). Every block goes to the school with the most
credited frontage; blocks with none (interior, rural, unaddressed) take the
school of the nearest assigned block. Zones are unions of 2020 blocks, except
that a block whose listed streets go to two or more schools (each with at
least ``split_frontage_m`` of frontage) is divided between them by nearest
credited frontage, so every listed street keeps its own school.

A row may also carry the listing's note on where it applies, read against the
TIGER street network (``Network``): a locator ('Off Dewberry Rd', a town)
picks which of several same-named streets is meant; a segment ('from Hwy 136
to McCarter Rd', 'N of Shattuck Ind Blvd') cuts the street at the named cross
streets, rivers or the county line; a numbered highway's directional ('Hwy
411 N', where the listing also has 'Hwy 411 S') is its half on that side of
where its numbering starts. A row whose note is read beats one without on the
same street. A row that would credit two or more separate same-named streets
credits only those where it agrees with what the rest of the listing gives
the facing blocks (a same-named street in another town is left out), and on
a street the listing splits between schools a row that no house numbers, town
or read note pins to a part of it credits only such agreeing sides.

Statistics returned for review: rows matched to any segment, the street names
that matched none (the most useful check of a reconstruction), and blocks
assigned by frontage versus by proximity (per zone, each block no listed
street credits, which takes the school of the nearest credited block at any
distance, with that distance).
"""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass, field

import numpy as np
import shapely
from scipy.spatial import cKDTree

from src.etl.education.school_zones._digitize.snap import as_coverage
from src.utils.geo.crs import from_equal_area, to_equal_area

# Frontage points are sampled this far apart (metres) to divide a block.
SAMPLE_M = 10.0

SUFFIX = {
    "ROAD": "RD", "STREET": "ST", "DRIVE": "DR", "AVENUE": "AVE", "AV": "AVE",
    "LANE": "LN", "CIRCLE": "CIR", "COURT": "CT", "PARKWAY": "PKWY",
    "HIGHWAY": "HWY", "PLACE": "PL", "TRAIL": "TRL", "BOULEVARD": "BLVD",
    "TERRACE": "TER", "POINT": "PT", "PIKE": "PIKE", "EXTENSION": "EXT",
    "CROSSING": "XING", "COVE": "CV", "RIDGE": "RDG", "SQUARE": "SQ",
    "LOOP": "LOOP", "PATH": "PATH", "RUN": "RUN", "WAY": "WAY", "ALLEY": "ALY",
    "BEND": "BND", "CREEK": "CRK", "HOLLOW": "HOLW", "LANDING": "LNDG",
    "MOUNTAIN": "MTN", "MOUNT": "MT", "SAINT": "ST", "SPRINGS": "SPGS",
    "SPRING": "SPG", "HILL": "HL", "HILLS": "HLS", "VIEW": "VW", "VILLAGE": "VLG",
    "CHURCH": "CH", "CHAPEL": "CHPL", "FORK": "FRK", "GROVE": "GRV", "ESTATES": "ESTS",
    "CRT": "CT", "CRESCENT": "CRES", "SPUR": "SPR", "PKY": "PKWY", "LP": "LOOP",
    "FIRST": "1ST", "SECOND": "2ND", "THIRD": "3RD", "FOURTH": "4TH", "FIFTH": "5TH",
    "SIXTH": "6TH", "SEVENTH": "7TH", "EIGHTH": "8TH", "NINTH": "9TH", "TENTH": "10TH",
    "NORTH": "N", "SOUTH": "S", "EAST": "E", "WEST": "W",
    "NORTHEAST": "NE", "NORTHWEST": "NW", "SOUTHEAST": "SE", "SOUTHWEST": "SW",
}  # fmt: skip
# Abbreviations that are a suffix only at the end: a trailing "CR" is a circle
# (a county road leads), a trailing "TR" a trail.
TRAILING = {"CR": "CIR", "TR": "TRL"}
DIRECTIONS = frozenset({"N", "S", "E", "W", "NE", "NW", "SE", "SW"})
HIGHWAY = re.compile(
    r"^(?:STATE (?:RTE|ROUTE|HWY|HIGHWAY)|US (?:HWY|HIGHWAY|RTE)|GA (?:HWY)?|SR|US|HWY)"
    r"\s*(\d+[A-Z]?)\b"
)


def normalize(name: str | None, *, drop_directionals: bool = False) -> str:
    """A street name reduced to a comparable key.

    A trailing directional leads, as TIGER writes most ('3rd Ave N' is 'N 3rd
    Ave'), and a run of single-letter initials closes up ('C W Smith Rd' is
    'CW Smith Rd'). ``drop_directionals`` removes every directional, for a
    listing that leaves out the quadrant TIGER appends ('Abbott Rd' for
    'Abbott Rd SW' in Rockdale and Gordon)."""
    if not name:
        return ""
    s = name.upper().replace(".", " ").replace("'", "")
    s = re.sub(r"[^A-Z0-9 ]+", " ", s)
    s = re.sub(r"^(\d+) (ST|ND|RD|TH)\b", r"\1\2", s)  # "1 ST AVE" -> "1ST AVE"
    tokens = [SUFFIX.get(t, t) for t in s.split()]
    if len(tokens) > 1 and tokens[-1] in TRAILING:
        tokens[-1] = TRAILING[tokens[-1]]
    m = HIGHWAY.match(" ".join(tokens))
    if m:
        return f"HWY {m.group(1)}"
    if len(tokens) > 2 and tokens[-1] in DIRECTIONS and tokens[0] not in DIRECTIONS:
        tokens = [tokens[-1], *tokens[:-1]]
    lead = [tokens[0]] if len(tokens) > 1 and tokens[0] in DIRECTIONS else []
    body = tokens[len(lead) :]
    if drop_directionals and len(body) > 1:
        lead = []
        body = [t for t in body if t not in DIRECTIONS] or body
    return " ".join(lead + _close_initials(body))


def _close_initials(tokens: list[str]) -> list[str]:
    """Consecutive single-letter tokens joined ('C W' -> 'CW'), the street's
    type (the last token) never joined."""
    out: list[str] = []
    run: list[str] = []
    for i, t in enumerate(tokens):
        if len(t) == 1 and t.isalpha() and i < len(tokens) - 1:
            run.append(t)
            continue
        if run:
            out.append("".join(run) if len(run) > 1 else run[0])
            run = []
        out.append(t)
    if run:
        out.append("".join(run) if len(run) > 1 else run[0])
    return out


def highway_heading(name: str | None) -> str | None:
    """The directional of a numbered highway's name ('Hwy 411 N', 'E Hwy
    136'): the half of the highway on that side of where its numbering starts.
    None for any other name, and for a quadrant ('Hwy 138 NE')."""
    if not name:
        return None
    s = re.sub(r"[^A-Z0-9 ]+", " ", name.upper().replace(".", " "))
    tokens = [SUFFIX.get(t, t) for t in s.split()]
    if len(tokens) > 2 and tokens[0] in "NSEW" and len(tokens[0]) == 1:
        if HIGHWAY.match(" ".join(tokens[1:])):
            return tokens[0]
        return None
    m = HIGHWAY.match(" ".join(tokens))
    if m:
        rest = " ".join(tokens)[m.end() :].split()
        if rest and rest[0] in ("N", "S", "E", "W"):
            return rest[0]
    return None


# A row's note may name, instead of one feature, the county (or state) line,
# a bridge (where the street crosses water) or a railroad.
LINE = "<county line>"
BRIDGE = "<bridge>"
RAIL = "<railroad>"
COMPASS = {"N": (0.0, 1.0), "S": (0.0, -1.0), "E": (1.0, 0.0), "W": (-1.0, 0.0)}
OPPOSITE = {"N": "S", "S": "N", "E": "W", "W": "E"}
# TIGER's house-number fields and the edge end (from 0, to 1) each belongs to.
_ADDRESS_ENDS = (("LFROMADD", 0), ("LTOADD", 1), ("RFROMADD", 0), ("RTOADD", 1))
# Parts of one street name nearer than this are one street; farther apart they
# are same-named streets the listing may not mean alike.
CLUSTER_GAP_M = 1000.0
# Of a row's same-named streets, one is taken to be meant when at least this
# share of the frontage the row would credit on it faces blocks the rest of the
# listing already gives the row's school, and another is then dropped when
# under ``FOREIGN_SHARE`` of its frontage does (a same-named street in another
# school's area). On a street the listing splits between schools, a row that
# no house numbers, town or read note pins to a part of it credits only sides
# facing blocks the rest of the listing gives its school.
CONSISTENT_SHARE = 0.4
FOREIGN_SHARE = 0.2
# A row with a house-number range already says where it applies: it leaves out
# a same-named street only where next to none of its frontage agrees and
# another school's row fits there instead.
FOREIGN_SHARE_RANGED = 0.05
# Ranged rows of two schools fitting one side: the school whose rows cover at
# least this many times the share of the side's house numbers the others' do
# takes it (otherwise neither does).
DOMINANT = 2.0


@dataclass
class Row:
    """One street-list row.

    ``near``, ``between`` and ``beyond`` come from the listing's note on where
    the row applies (``street_formats.qualifier``): a locator (a cross street,
    a landmark or a town the street meets), a segment between two features
    (``LINE``: the county line; ``None`` as the second: onward from the first,
    away from the street's other segments) and the part of the street on one
    compass side of where it meets a feature. ``note`` keeps note text that
    could not be read: on a street the listing splits between schools such a
    row credits only where the rest of the listing agrees with it.
    """

    street: str
    schools: dict[str, str]  # level -> the list's school code
    city: str | None = None
    low: int | None = None
    high: int | None = None
    parity: str | None = None  # "even" | "odd"
    zip: str | None = None  # a 5-digit ZIP, when the list qualifies the name by one
    near: tuple[str, ...] = ()
    between: tuple[str, str | None] | None = None
    beyond: tuple[str, str] | None = None  # (compass N/S/E/W, feature)
    heading: str | None = None  # a numbered highway's half (see highway_heading)
    note: str | None = None
    key: str = field(init=False)

    def __post_init__(self) -> None:
        self.key = normalize(self.street)
        if self.heading is None:
            self.heading = highway_heading(self.street)


@dataclass
class Network:
    """The TIGER EDGES topology a row's note is read against: the named
    features meeting at each node (TNID), as ``(FULLNAME, kind)`` with kind
    ``road``, ``water`` or ``rail``, and the nodes on the county line (the
    end of an edge with a face outside the counties read)."""

    node_features: dict[int, set[tuple[str, str]]]
    line_nodes: frozenset[int] = frozenset()


def _tokens(text: str) -> list[str]:
    s = re.sub(r"[^A-Z0-9 ]+", " ", text.upper().replace(".", " ").replace("'", ""))
    return s.split()


def _hwy(text: str) -> str | None:
    """'HWY <n>' for a numbered highway or a bare route number ('193')."""
    toks = [
        t
        for t in _tokens(text)
        if t not in ("BUS", "BUSINESS", "ALT", "ALTERNATE", "BYP", "BYPASS")
    ]
    if len(toks) > 2 and toks[0] in ("N", "S", "E", "W"):
        toks = toks[1:]  # 'W Hwy 136'
    if len(toks) == 1 and re.fullmatch(r"\d+[A-Z]?", toks[0]):
        return f"HWY {toks[0]}"
    m = HIGHWAY.match(" ".join(SUFFIX.get(t, t) for t in toks))
    return f"HWY {m.group(1)}" if m else None


def _prefix_match(p: list[str], c: list[str]) -> bool:
    """Every token of ``p`` begins the token of ``c`` at the same place ('CHICK
    AVE' in 'CHICKAMAUGA AVE'), ``c`` may lead with a directional and run on
    past ``p``; one token of ``p`` is at least three letters."""
    if not p or not any(len(t) >= 3 for t in p):
        return False
    for off in (0, 1):
        if off and (not c or c[0] not in DIRECTIONS):
            continue
        q = c[off:]
        # A single letter abbreviates only the last word ('Jones L').
        if len(q) >= len(p) and all(
            q[i].startswith(t) and (len(t) > 1 or q[i] == t or i == len(p) - 1)
            for i, t in enumerate(p)
        ):
            return True
    # Words run together ('North Marbletop' for 'N Marble Top Rd').
    a, b = "".join(p), "".join(c)
    return len(a) >= 6 and b.startswith(a)


def feature_match(phrase: str, name: str) -> int:
    """How well a note's feature phrase names ``name``: 3 the same normalized
    name or highway number, 2 an abbreviation of it, 1 a near spelling, 0 no
    match."""
    if not phrase or not name:
        return 0
    if normalize(phrase) == normalize(name):
        return 3
    hp = _hwy(phrase)
    if hp is not None:
        return 3 if hp == _hwy(name) else 0
    pr, cr = _tokens(phrase), _tokens(name)
    pn, cn = [SUFFIX.get(t, t) for t in pr], [SUFFIX.get(t, t) for t in cr]
    if _prefix_match(pr, cr) or _prefix_match(pn, cn):
        return 2
    from difflib import SequenceMatcher

    a, b = " ".join(pn), " ".join(cn)
    if len(a) >= 6 and SequenceMatcher(None, a, b).ratio() >= 0.85:
        return 1
    return 0


def _special(phrase: str) -> str | None:
    t = " ".join(_tokens(phrase))
    if "CITY" not in t and re.search(
        r"\b(?:CO|COUNTY|CNTY|STATE|ALA|AL)\s*LINE\b|\bSTATELINE\b|\bCO LINE\b", t
    ):
        return LINE
    if re.fullmatch(r"(?:THE )?(?:CREEK |CRK |RIVER |RIV )?BRIDGE(?: [A-Z]\d+)?", t):
        return BRIDGE
    if re.search(r"\b(?:RR|RAILROAD|RAILWAY|RAIL ROAD)\b", t):
        return RAIL
    return None


@dataclass
class _Street:
    """The TIGER edges of one listed street name, as a graph."""

    edges: list[int]
    cluster: dict[int, int]  # edge -> cluster id
    adj: dict[object, list[tuple[int, object]]]  # node -> [(edge, other node)]
    ends: dict[int, tuple[object, object]]  # edge -> (from node, to node)


def _num(v) -> int | None:
    m = re.match(r"\s*(\d+)", str(v or ""))
    return int(m.group(1)) if m else None


def _row_fits(
    row: Row, place: str | None, lo: int | None, hi: int | None, zip_: str | None
) -> bool:
    if row.city and (place or "").upper() != row.city.upper():
        return False
    if row.zip and zip_ and row.zip != zip_:
        return False
    if (
        row.low is not None
        and row.high is not None
        and lo is not None
        and hi is not None
    ):
        a, b = sorted((lo, hi))
        if b < row.low or a > row.high:
            return False
    if row.parity and lo is not None:
        if (lo % 2 == 0) != (row.parity == "even"):
            return False
    return True


def _overlap(row: Row, lo: int | None, hi: int | None) -> float:
    """The share of a side's house-number range that a ranged row covers (0
    for a row or a side without a range)."""
    if row.low is None or row.high is None or lo is None or hi is None:
        return 0.0
    a, b = sorted((lo, hi))
    covered = min(b, row.high) - max(a, row.low)
    return max(covered, 0) / max(b - a, 1) if b > a else float(row.low <= a <= row.high)


def _divide_block(block, segs: dict[str, list]) -> dict[str, object]:
    """``block`` (lon/lat) divided by nearest credited frontage: ``segs`` maps
    each school code to the street segments (lon/lat) credited to it."""
    pts, labels = [], []
    codes = sorted(segs)
    for i, code in enumerate(codes):
        lines = to_equal_area(np.array(segs[code], dtype=object))
        xy = shapely.get_coordinates(shapely.segmentize(lines, SAMPLE_M))
        pts.append(xy)
        labels.append(np.full(len(xy), i))
    xy = np.vstack(pts)
    lab = np.concatenate(labels)
    xy, keep = np.unique(np.round(xy, 3), axis=0, return_index=True)
    lab = lab[keep]
    block_ea = to_equal_area(block)
    cells = shapely.get_parts(
        shapely.voronoi_polygons(
            shapely.multipoints(xy), extend_to=block_ea.buffer(100), ordered=True
        )
    )
    out = {}
    for i, code in enumerate(codes):
        region = shapely.union_all(cells[lab == i])
        piece = shapely.intersection(block, from_equal_area(region))
        parts = [
            g
            for g in shapely.get_parts(piece)
            if isinstance(g, shapely.Polygon) and not g.is_empty
        ]
        if parts:
            out[code] = shapely.MultiPolygon(parts)
    return out


def _node_pair(e: dict, line) -> tuple[object, object]:
    """An edge's (from, to) node ids: its TIGER TNIDs, else its end points."""
    if e.get("TNIDF") is not None and e.get("TNIDT") is not None:
        return int(e["TNIDF"]), int(e["TNIDT"])
    c = shapely.get_coordinates(line)
    return tuple(np.round(c[0], 7)), tuple(np.round(c[-1], 7))


def _street_graphs(
    keys_of_edge: list[set[str]], ends: list[tuple], geoms_ea: np.ndarray
) -> dict[str, _Street]:
    """Each listed name's TIGER edges as a graph, its connected parts merged
    into one cluster when nearer than ``CLUSTER_GAP_M``."""
    by: dict[str, list[int]] = defaultdict(list)
    for i, ks in enumerate(keys_of_edge):
        for k in ks:
            by[k].append(i)
    out: dict[str, _Street] = {}
    for k, idx in by.items():
        adj: dict[object, list[tuple[int, object]]] = defaultdict(list)
        for i in idx:
            a, b = ends[i]
            adj[a].append((i, b))
            adj[b].append((i, a))
        comp: dict[int, int] = {}
        n = 0
        for i in idx:
            if i in comp:
                continue
            comp[i] = n
            stack = [i]
            while stack:
                j = stack.pop()
                for node in ends[j]:
                    for e2, _ in adj[node]:
                        if e2 not in comp:
                            comp[e2] = n
                            stack.append(e2)
            n += 1
        if n > 1:
            members: dict[int, list[int]] = defaultdict(list)
            for i in idx:
                members[comp[i]].append(i)
            parts = np.array(
                [shapely.union_all(geoms_ea[members[c]]) for c in range(n)],
                dtype=object,
            )
            parent = list(range(n))

            def find(x: int) -> int:
                while parent[x] != x:
                    parent[x] = parent[parent[x]]
                    x = parent[x]
                return x

            a_idx, b_idx = shapely.STRtree(parts).query(
                parts, predicate="dwithin", distance=CLUSTER_GAP_M
            )
            for a, b in zip(a_idx, b_idx, strict=True):
                parent[find(int(a))] = find(int(b))
            comp = {i: find(comp[i]) for i in idx}
        out[k] = _Street(idx, comp, adj, {i: ends[i] for i in idx})
    return out


class _Reader:
    """Reads rows' notes against one listed street's TIGER graph."""

    def __init__(self, st, network, node_xy, mid_xy, lengths, edges, edge_places):
        self.st = st
        self.network = network
        self.node_xy = node_xy
        self.mid_xy = mid_xy
        self.lengths = lengths
        self.edges = edges
        self.edge_places = edge_places

    def anchors(self, phrase: str, own: set[str], allowed: set[int]) -> set:
        """Nodes of the street (on ``allowed`` edges) where a feature the
        phrase names meets it; the best-matching name wins."""
        if self.network is None or not phrase:
            return set()
        nodes = {n for e in allowed for n in self.st.ends[e]}
        feats = self.network.node_features
        special = _special(phrase)
        if special == LINE:
            return nodes & self.network.line_nodes
        if special in (BRIDGE, RAIL):
            kind = "water" if special == BRIDGE else "rail"
            hits = {n for n in nodes if any(k == kind for _, k in feats.get(n, ()))}
            if special == BRIDGE:
                want = "CRK" if re.search(r"\bCR(?:EE)?K\b", phrase.upper()) else "RIV"
                named = {
                    n
                    for n in hits
                    if any(
                        k == "water" and want in normalize(nm).split()
                        for nm, k in feats.get(n, ())
                    )
                }
                hits = named or hits
            return hits
        best, hits = 0, set()
        for n in nodes:
            for name, _ in feats.get(n, ()):
                if normalize(name) in own:
                    continue
                s = feature_match(phrase, name)
                if s > best:
                    best, hits = s, {n}
                elif s and s == best:
                    hits.add(n)
        return hits

    def near(self, phrases, own, allowed) -> set[int] | None:
        """The edges of the clusters a locator names (a feature they meet, or
        a 2020 place along them)."""
        clusters: set[int] = set()
        by_cluster: dict[int, set[int]] = defaultdict(set)
        for e in allowed:
            by_cluster[self.st.cluster[e]].add(e)
        for phrase in phrases:
            for n in self.anchors(phrase, own, allowed):
                clusters |= {self.st.cluster[e] for e, _ in self.st.adj[n]}
            for c, es in by_cluster.items():
                places = set().union(*(self.edge_places[e] for e in es))
                if any(feature_match(phrase, p) for p in places):
                    clusters.add(c)
        if not clusters:
            return None
        return {e for e in allowed if self.st.cluster[e] in clusters}

    def path(self, src: set, dst: set, allowed: set[int]) -> set[int] | None:
        """The edges of the shortest path along the street from ``src`` to
        ``dst`` nodes."""
        import heapq

        if src & dst and len(src) > 1 and len(dst) > 1:
            return None  # the two features meet the street at the same places
        src, dst = (src - dst or src), (dst - src or dst)
        if not src or not dst or src & dst:
            return None
        dist = dict.fromkeys(src, 0.0)
        prev: dict[object, tuple[object, int]] = {}
        heap = [(0.0, k, n) for k, n in enumerate(src)]
        heapq.heapify(heap)
        tick = len(heap)
        done = set()
        while heap:
            d, _, n = heapq.heappop(heap)
            if n in done:
                continue
            done.add(n)
            if n in dst:
                out = set()
                while n in prev:
                    n, e = prev[n]
                    out.add(e)
                return out
            for e, m in self.st.adj[n]:
                if e not in allowed:
                    continue
                nd = d + float(self.lengths[e])
                if nd < dist.get(m, float("inf")):
                    dist[m] = nd
                    prev[m] = (n, e)
                    tick += 1
                    heapq.heappush(heap, (nd, tick, m))
        return None

    def onward(self, src: set, allowed: set[int], claimed: set[int]) -> set[int] | None:
        """The street beyond ``src`` away from ``claimed`` (the street's other
        read segments), which must touch ``src`` to give the direction."""
        if not src or not any(e in claimed for n in src for e, _ in self.st.adj[n]):
            return None
        out: set[int] = set()
        stack = list(src)
        while stack:
            n = stack.pop()
            for e, m in self.st.adj[n]:
                if e in allowed and e not in claimed and e not in out:
                    out.add(e)
                    stack.append(m)
        return out or None

    def side_of(self, point, compass: str, edges: set[int]) -> set[int]:
        dx, dy = COMPASS[compass]
        return {
            e
            for e in edges
            if (self.mid_xy[e][0] - point[0]) * dx + (self.mid_xy[e][1] - point[1]) * dy
            > 0
        }

    def beyond(self, compass: str, phrase: str, own, allowed) -> set[int] | None:
        anchors = self.anchors(phrase, own, allowed)
        if not anchors:
            return None
        out: set[int] = set()
        for c in {self.st.cluster[e] for n in anchors for e, _ in self.st.adj[n]}:
            pts = [
                self.node_xy[n]
                for n in anchors
                if any(self.st.cluster[e] == c for e, _ in self.st.adj[n])
            ]
            point = np.mean(np.array(pts), axis=0)
            out |= self.side_of(
                point, compass, {e for e in allowed if self.st.cluster[e] == c}
            )
        return out or None

    def heading(self, compass: str, allowed: set[int]) -> set[int] | None:
        """A numbered highway's half beyond where its numbering starts (the
        end of the edge that carries its lowest house number)."""
        low = None
        for e in sorted(allowed):
            for f, end in _ADDRESS_ENDS:
                v = _num(self.edges[e].get(f))
                if v is not None and (low is None or v < low[0]):
                    low = (v, self.st.ends[e][end])
        if low is None:
            return None
        return self.side_of(self.node_xy[low[1]], compass, allowed) or None


def _read_notes(rows: list[Row], reader: _Reader, own: set[str]) -> dict[int, tuple]:
    """``{id(row): (edges or None, strength, unread)}`` for the rows of one
    street: the edges the row applies to (None: all), how specific its read
    note is (2 a segment or a highway half, 1 a locator, 0 none) and whether
    some of its note could not be read."""
    out: dict[int, tuple] = {}
    everything = set(reader.st.edges)
    pending = []
    # A highway's directional is read only where the listing names both
    # halves ('Hwy 411 N' and 'Hwy 411 S'); alone it may be a town's street
    # name ('N Highway 29' in Hogansville).
    headings = {r.heading for r in rows if r.heading}
    halves = {h for h in headings if OPPOSITE[h] in headings}
    for r in rows:
        edges, strength, unread = everything, 0, r.note is not None
        if r.heading in halves:
            half = reader.heading(r.heading, edges)
            if half is not None:
                edges, strength = half, 2
        if r.near:
            got = reader.near(r.near, own, edges)
            if got is None:
                unread = True
            elif got != edges:  # a locator met by all of the street says nothing
                edges, strength = got, max(strength, 1)
        if r.beyond:
            got = reader.beyond(r.beyond[0], r.beyond[1], own, edges)
            if got is None:
                unread = True
            else:
                edges, strength = got, 2
        if r.between and r.between[1] is not None:
            got = reader.path(
                reader.anchors(r.between[0], own, edges),
                reader.anchors(r.between[1], own, edges),
                edges,
            )
            if got is None:
                unread = True
            else:
                edges, strength = got, 2
        elif r.between:
            pending.append((r, edges, strength, unread))
            continue
        out[id(r)] = (None if edges is everything else edges, strength, unread)
    claimed = {
        e
        for r in rows
        if (r.between or r.beyond) and out.get(id(r), (None, 0))[1] == 2
        for e in out[id(r)][0] or ()
    }
    for r, edges, strength, unread in pending:
        got = reader.onward(reader.anchors(r.between[0], own, edges), edges, claimed)
        if got is None:
            out[id(r)] = (None if edges is everything else edges, strength, True)
        else:
            out[id(r)] = (got, 2, unread)
    return out


def _owners(
    frontage: dict[tuple[str, str], float], geoids: list[str], cxy: np.ndarray
) -> tuple[list[str | None], np.ndarray, dict[str, dict[str, float]], np.ndarray]:
    """Each block's school (most credited frontage, else the nearest block's),
    which blocks were credited, the frontage per block and school, and how far
    (metres, between interior points) an uncredited block's school was taken
    from (0 for a credited block)."""
    best: dict[str, tuple[float, str]] = {}
    credited: dict[str, dict[str, float]] = defaultdict(dict)
    for (block, code), m in frontage.items():
        credited[block][code] = m
        if m > best.get(block, (0.0, ""))[0]:
            best[block] = (m, code)
    assigned = np.array([g in best for g in geoids])
    owner = [best[g][1] if g in best else None for g in geoids]
    dist = np.zeros(len(geoids))
    if assigned.any() and not assigned.all():
        tree = cKDTree(cxy[assigned])
        src = [owner[i] for i in np.flatnonzero(assigned)]
        far, near = tree.query(cxy[~assigned])
        dist[~assigned] = far
        for i, j in zip(np.flatnonzero(~assigned), near, strict=True):
            owner[i] = src[j]
    return owner, assigned, credited, dist


def assign_blocks(
    rows: list[Row],
    edges: list[dict],
    edge_geoms: np.ndarray,
    face_block: dict[str, str],
    face_place: dict[str, str | None],
    district_blocks: dict[str, object],
    levels: list[str],
    *,
    split_frontage_m: float | None = 100.0,
    drop_directionals: bool = False,
    street_aliases: dict[str, str] | None = None,
    network: Network | None = None,
) -> tuple[dict[str, dict[str, list[str]]], dict[str, dict[str, object]], dict]:
    """``{level: {list code: [whole block geoid]}}``, ``{level: {list code:
    geometry}}`` of the zones as built (whole blocks plus divided ones, as one
    coverage), and statistics.

    ``edges`` carry TIGER EDGES attributes (FULLNAME, TFIDL, TFIDR, LFROMADD,
    LTOADD, RFROMADD, RTOADD, TNIDF/TNIDT for reading notes, and ZIPL/ZIPR
    when rows carry a ZIP; ALTNAMES, the alternate names a row may match too);
    ``district_blocks`` maps block GEOID to its geometry for the blocks of the
    district (the zones' universe). A block whose listed streets go to two or
    more schools, each with at least ``split_frontage_m`` of frontage, is
    divided by nearest credited frontage (None: whole blocks only).

    Of the rows that fit a side, a row with a fitting house-number range beats
    one with none, then a row matching the segment's primary name beats one
    matching an alternate name (Murray's N 3rd Ave is also US 411, whose rows
    name another school; its State Rte 2 is also GA 52, whose ranged rows beat
    the listing's unranged Hwy 2 rows), then a row whose note was read (a
    segment, then a locator) beats one without; ranged rows of two schools
    on one side give it to the school whose rows cover ``DOMINANT`` times as
    much of its house numbers, and otherwise to neither.
    ``street_aliases`` maps a listed street name to TIGER's spelling of it
    (reviewed per district: 'Casaloma Dr' is 'Casa Loma Dr');
    ``drop_directionals`` matches names without their quadrant (see
    ``normalize``); ``network`` is the topology rows' notes are read against
    (without it a note is never read).
    """

    def key(name: str | None) -> str:
        return normalize(name, drop_directionals=drop_directionals)

    aliases = {key(k): key(v) for k, v in (street_aliases or {}).items()}
    by_key: dict[str, list[Row]] = defaultdict(list)
    row_key: dict[int, str] = {}
    for r in rows:
        k = key(r.street)
        k = aliases.get(k, k)
        by_key[k].append(r)
        row_key[id(r)] = k
    geoms_ea = to_equal_area(edge_geoms)
    lengths = shapely.length(geoms_ea)
    prim = [key(e.get("FULLNAME")) for e in edges]
    alts = [[key(n) for n in e.get("ALTNAMES") or []] for e in edges]
    keys_of_edge = [({p, *a}) & by_key.keys() for p, a in zip(prim, alts, strict=True)]
    ends = [_node_pair(e, g) for e, g in zip(edges, edge_geoms, strict=True)]
    graphs = _street_graphs(keys_of_edge, ends, geoms_ea)

    # Read the rows' notes, street by street.
    restriction: dict[int, tuple] = {}
    noted = [
        k for k, rws in by_key.items() if k in graphs and any(_noted(r) for r in rws)
    ]
    if noted:
        used = sorted({e for k in noted for e in graphs[k].edges})
        mids = shapely.get_coordinates(
            shapely.line_interpolate_point(geoms_ea[used], 0.5, normalized=True)
        )
        mid_xy = dict(zip(used, map(tuple, mids), strict=True))
        node_xy = {}
        for e in used:
            c = shapely.get_coordinates(geoms_ea[e])
            node_xy[ends[e][0]], node_xy[ends[e][1]] = tuple(c[0]), tuple(c[-1])
        edge_places = {
            e: {face_place.get(str(edges[e].get(f"TFID{s}") or "")) for s in ("L", "R")}
            - {None}
            for e in used
        }
        for k in noted:
            reader = _Reader(
                graphs[k], network, node_xy, mid_xy, lengths, edges, edge_places
            )
            own = {k} | {key(r.street) for r in by_key[k]}
            restriction.update(_read_notes(by_key[k], reader, own))

    # Per side of each street segment: the top tier of rows that fit it.
    fits: list[tuple[int, str, float, object, list[list[Row]]]] = []
    matched_rows: set[int] = set()
    for i, (e, length, geom) in enumerate(zip(edges, lengths, edge_geoms)):
        # The primary name's rows, then any alternate (TIGER FEATNAMES) name's.
        primary = list(by_key.get(prim[i], []))
        alternate = []
        for k in alts[i]:
            for r in by_key.get(k, []):
                if r not in primary and r not in alternate:
                    alternate.append(r)
        if not primary and not alternate:
            continue
        for side in ("L", "R"):
            tfid = str(e.get(f"TFID{side}") or "")
            block = face_block.get(tfid)
            if block is None or block not in district_blocks:
                continue
            lo, hi = _num(e.get(f"{side}FROMADD")), _num(e.get(f"{side}TOADD"))
            zip_ = e.get(f"ZIP{side}") or None
            place = face_place.get(tfid)
            tiered = []
            for is_primary, group in ((True, primary), (False, alternate)):
                for r in group:
                    if not _row_fits(r, place, lo, hi, zip_):
                        continue
                    only, strength, _ = restriction.get(id(r), (None, 0, False))
                    if only is not None and i not in only:
                        continue
                    tiered.append(
                        (
                            (r.low is not None, is_primary, strength),
                            _overlap(r, lo, hi),
                            r,
                        )
                    )
            if not tiered:
                continue
            # Tiers of rows, best first, each row with the share of the
            # side's house numbers it covers; a tier's rows all left out (a
            # same-named street elsewhere) give way to the next.
            tiers = [
                [(r, o) for t, o, r in tiered if t == top]
                for top in sorted({t for t, _, _ in tiered}, reverse=True)
            ]
            fits.append((i, block, float(length) / 2, geom, tiers))
            matched_rows.update(id(r) for r, _ in tiers[0])

    # Rows that may mean another street than the one a side lies on: a row
    # credited on two or more separate same-named streets, and a row whose
    # note could not be read on a street the listing splits between schools.
    street_of = {id(r): r.street for r in rows}
    clusters_of: dict[int, set[int]] = defaultdict(set)
    for i, _, _, _, tiers in fits:
        for r in (r for tier in tiers for r, _ in tier):
            clusters_of[id(r)].add(graphs[row_key[id(r)]].cluster[i])
    split_keys = {
        lv: {
            k
            for k, rws in by_key.items()
            if len({r.schools.get(lv) for r in rws if r.schools.get(lv)}) > 1
        }
        for lv in levels
    }

    geoids = sorted(district_blocks)
    centroids = to_equal_area(
        shapely.point_on_surface(
            np.array([district_blocks[g] for g in geoids], dtype=object)
        )
    )
    cxy = shapely.get_coordinates(centroids)
    out: dict[str, dict[str, list[str]]] = {}
    stats: dict = {
        "rows": len(rows),
        "rows_matched": len({id(r) for r in rows} & matched_rows),
        # A street is unmatched when none of its rows met a TIGER segment.
        "unmatched_streets": sorted(
            {r.street for r in rows} - {r.street for r in rows if id(r) in matched_rows}
        ),
        "blocks": len(geoids),
        "rows_with_note": sum(1 for r in rows if _noted(r)),
        "rows_note_read": sum(
            1 for r in rows if _noted(r) and not restriction.get(id(r), (0, 0, 1))[2]
        ),
    }
    geoms: dict[str, dict[str, object]] = {}
    for lv in levels:

        def tally(accept) -> tuple[dict, dict]:
            frontage: dict[tuple[str, str], float] = defaultdict(float)
            segments: dict[tuple[str, str], list] = defaultdict(list)
            for i, block, half, geom, tiers in fits:
                codes: set[str] = set()
                for tier in tiers:
                    said = [(r, o) for r, o in tier if r.schools.get(lv)]
                    cover: dict[str, float] = defaultdict(float)
                    for r, o in said:
                        if accept(r, i, block):
                            cover[r.schools[lv]] += o
                    codes = set(cover)
                    if len(codes) > 1:
                        # Ranged rows of two schools on one side: the school
                        # covering far more of its numbers ('1-1056' over
                        # '1066-1736' on a side numbered 300-1098).
                        best, second = sorted(cover.values(), reverse=True)[:2]
                        if best >= DOMINANT * second and best > 0:
                            codes = {max(cover, key=cover.get)}
                    if codes or not said:
                        break
                if len(codes) == 1:
                    code = codes.pop()
                    frontage[(block, code)] += half
                    segments[(block, code)].append(geom)
            return frontage, segments

        # On a street the listing splits between schools, a row pinned by no
        # house numbers, town or read note may mean any part of it.
        strict = {
            id(r)
            for r in rows
            if row_key[id(r)] in split_keys[lv]
            and r.low is None
            and r.city is None
            and (
                restriction.get(id(r), (0, 0, False))[2]
                or not restriction.get(id(r), (0, 0, False))[1]
            )
        }
        weak = {rid for rid, cs in clusters_of.items() if len(cs) > 1} | (
            strict & clusters_of.keys()
        )
        dropped = 0
        not_credited: set[str] = set()
        if weak:
            # What the rest of the listing gives each block decides which of
            # its same-named streets a row means, and where a row whose note
            # was not read applies.
            owner1, _, _, _ = _owners(
                tally(lambda r, i, b: id(r) not in weak)[0], geoids, cxy
            )
            owner_of = dict(zip(geoids, owner1, strict=True))
            agree: dict[tuple[int, int], float] = defaultdict(float)
            total: dict[tuple[int, int], float] = defaultdict(float)
            # Where a weak row's side has another school's row to fall back on.
            other: set[tuple[int, int]] = set()
            for i, block, half, _, tiers in fits:
                for k, r in ((k, r) for k, tier in enumerate(tiers) for r, _ in tier):
                    if id(r) in weak and r.schools.get(lv):
                        if any(
                            q.schools.get(lv) not in (None, r.schools[lv])
                            for tier in tiers[k + 1 :]
                            for q, _ in tier
                        ):
                            other.add((id(r), graphs[row_key[id(r)]].cluster[i]))
                        same = owner_of.get(block) == r.schools[lv]
                        if id(r) in strict:
                            if not same:
                                dropped += 1
                                not_credited.add(street_of[id(r)])
                            continue
                        c = (id(r), graphs[row_key[id(r)]].cluster[i])
                        total[c] += half
                        if same:
                            agree[c] += half
            shares: dict[int, dict[int, float]] = defaultdict(dict)
            for (rid, c), t in total.items():
                shares[rid][c] = agree[(rid, c)] / t
            accepted: set[tuple[int, int]] = set()
            ranged = {id(r) for r in rows if r.low is not None}
            for rid, share in shares.items():
                if not any(s >= CONSISTENT_SHARE for s in share.values()):
                    ok = set(share)
                elif rid in ranged:
                    # A ranged row's numbers say where it applies: it leaves a
                    # street only where next to nothing agrees and another
                    # school's row covers it there.
                    ok = {
                        c
                        for c, s in share.items()
                        if s >= FOREIGN_SHARE_RANGED or (rid, c) not in other
                    }
                else:
                    ok = {c for c, s in share.items() if s >= FOREIGN_SHARE}
                accepted |= {(rid, c) for c in ok}
                dropped += len(share) - len(ok)
                if len(share) > len(ok):
                    not_credited.add(street_of[rid])

            def accept(r: Row, i: int, block: str) -> bool:
                rid = id(r)
                if rid not in weak:
                    return True
                if rid in strict:
                    return owner_of.get(block) == r.schools.get(lv)
                return (rid, graphs[row_key[rid]].cluster[i]) in accepted

            frontage, segments = tally(accept)
        else:
            frontage, segments = tally(lambda r, i, b: True)
        owner, assigned, credited, donor_m = _owners(frontage, geoids, cxy)
        # Blocks whose listed streets go to more than one school.
        divided: dict[str, dict[str, object]] = {}
        if split_frontage_m:
            for block, by_code in credited.items():
                codes = [c for c, m in by_code.items() if m >= split_frontage_m]
                if len(codes) >= 2:
                    pieces = _divide_block(
                        district_blocks[block],
                        {c: segments[(block, c)] for c in codes},
                    )
                    if len(pieces) >= 2:
                        divided[block] = pieces
        zones: dict[str, list[str]] = defaultdict(list)
        for g, code in zip(geoids, owner, strict=True):
            if code and g not in divided:
                zones[code].append(g)
        out[lv] = dict(zones)
        built: dict[str, object] = {}
        for code, blocks in zones.items():
            built[code] = shapely.coverage_union_all(
                np.array([district_blocks[g] for g in blocks], dtype=object)
            )
        for pieces in divided.values():
            for code, piece in pieces.items():
                built[code] = (
                    shapely.union(built[code], piece) if code in built else piece
                )
        geoms[lv] = as_coverage(built) if divided else built
        stats[f"blocks_by_frontage_{lv}"] = int(assigned.sum())
        stats[f"blocks_divided_{lv}"] = len(divided)
        stats[f"street_parts_not_credited_{lv}"] = dropped
        stats[f"streets_partly_not_credited_{lv}"] = sorted(not_credited)
        # Blocks no listed street credits, given the school of the nearest
        # credited block (no distance cap): {code: [(geoid, metres)]}.
        by_proximity: dict[str, list[tuple[str, float]]] = defaultdict(list)
        for g, code, ok, m in zip(geoids, owner, assigned, donor_m, strict=True):
            if code and not ok:
                by_proximity[code].append((g, round(float(m), 1)))
        stats[f"by_proximity_{lv}"] = dict(by_proximity)
    return out, geoms, stats


def _noted(r: Row) -> bool:
    return bool(r.near or r.between or r.beyond or r.heading or r.note)
