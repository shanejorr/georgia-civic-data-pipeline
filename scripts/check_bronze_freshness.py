"""Verify a topic's bronze files match its bronze-data-structure.md analysis.

The structure doc is the analysis every downstream step trusts; it embeds a
SHA-256 checksum table generated when the bronze was analyzed. This gate
fails when:

- a checksummed file CHANGED (content differs from what was analyzed),
- a checksummed file is MISSING from the bronze directory,
- a data file is PRESENT in the bronze directory but UNANALYZED (absent from
  the checksum table) — new files must go through /bronze-data-structure
  before any transform ingests them,
- the structure doc has NO checksum table at all.

A topic built from shared bronze has no directory of its own: its
``topic-status.yaml`` entry lists the directories it reads in a ``bronze:``
field (``src/utils/bronze_dirs.py``), and every one of them must pass.

Usage (from the repo root):

    uv run python scripts/check_bronze_freshness.py education gosa act_scores

Exit codes: 0 fresh | 1 stale/unanalyzed | 2 setup error (doc missing, bronze
dir not found, a malformed ``bronze:`` field, or a derived topic whose bronze dir
cannot be resolved).
The /transform-topic and /full-pipeline skills run this as their preflight
gate; ``--allow-stale`` downgrades CHANGED/MISSING to warnings (UNANALYZED
always fails — there is no legitimate reason to transform an unanalyzed file).

Derived topics
--------------

A topic split out of a shared source (``per_pupil_expenditure`` from the
``financial_efficiency_star_rating`` bronze, ``k12_revenues`` /
``k12_expenditures`` from ``revenues_and_expenditures``, the
``pathway_completion_*`` and ``certified_personnel_*`` siblings, ...) has no
bronze dir of its own: its transform reads a shared one. When its entry has no
``bronze:`` field and ``data/bronze/{main}/{sub}/{topic}/`` does not exist, the
gate checks the dir
the topic's ``transform.py`` names as ``BRONZE_DIR`` and prints which one. The
transform is never imported (that would run its module code); its source is
parsed with ``ast`` and ``BRONZE_DIR`` evaluated statically: a module-level
assignment (``Path("...")``, an f-string over module string constants,
``<path> / "..."``), a name imported from another module
(``from ..._shared import BRONZE_DIR``), or an attribute of an imported module
(``shared.BRONZE_DIR``), each followed through those modules' own sources. If
it cannot be evaluated the gate fails (exit 2) naming the transform. A topic
WITH its own bronze dir is checked there, as before.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from src.utils.bronze_dirs import BronzeFieldError, bronze_dirs  # noqa: E402

# Bronze data file extensions (everything else in the dir is documentation).
DATA_EXTENSIONS = {
    ".csv",
    ".xls",
    ".xlsx",
    ".tsv",
    ".txt",
    ".json",
    ".zip",
    ".html",
    ".parquet",
    ".dta",
    ".pdf",
    ".jpg",
    ".jpeg",
    ".png",
    ".tif",
    ".tiff",
    # Geometry and map sources (school attendance zones): vector layers,
    # map images and tiles, and the office documents some districts publish
    # zone maps in.
    ".geojson",
    # A fetched image whose format (PNG or JPEG) the URL does not say: the
    # slide-deck screenshots of an adopted rezoning.
    ".img",
    ".kml",
    ".kmz",
    ".gpkg",
    ".shp",
    ".shx",
    ".dbf",
    ".prj",
    ".gif",
    ".webp",
    ".svg",
    ".xml",
    ".pbf",
    ".pptx",
    ".docx",
    # Gzipped raw API responses (the OASIS Data Table Tool bronze).
    ".gz",
}

# Checksum table rows: | filename.ext | 64-hex-sha256 |
# The filename group must tolerate spaces — georgiainsights bronze files are
# named like "2012 Content Mastery By Subgroups.xls". The v1 inline gate used
# \S+ here, which silently parsed zero rows for those topics and never
# actually protected them.
# The extension length must cover every member of DATA_EXTENSIONS, not just the
# 3- and 4-character ones: `.parquet` is 7, so a {3,4} bound silently matched
# zero rows for any parquet bronze topic and reported every one of its files as
# UNANALYZED, which no structure doc could fix. The 64-hex second group is what
# actually makes this row pattern specific, so widening the extension is safe.
CHECKSUM_ROW_RE = re.compile(r"\|\s*([^|]+?\.\w{2,8})\s*\|\s*([a-f0-9]{64})\s*\|")


# --- Derived topics: the transform's BRONZE_DIR, read from source ----------

# How many names/modules a value may be followed through (re-export chains).
_MAX_RESOLVE_DEPTH = 12

# Callables evaluated as path constructors.
_PATH_CALLS = {"Path", "PurePath", "PurePosixPath"}


class BronzeDirUnresolved(Exception):
    """A transform's BRONZE_DIR cannot be evaluated from its source."""


class _ParsedModule:
    """One source file's module-level bindings and imports (never executed)."""

    def __init__(self, path: Path, dotted: str) -> None:
        self.path = path
        self.tree = ast.parse(path.read_text(), filename=str(path))
        # name -> value expression; the last module-level binding wins, as at
        # runtime.
        self.assigns: dict[str, ast.expr] = {}
        # local name -> (absolute module, imported name), for `from m import n`.
        self.from_imports: dict[str, tuple[str, str]] = {}
        # local alias -> absolute module, for `import a.b as c`.
        self.module_imports: dict[str, str] = {}
        is_package = path.name == "__init__.py"
        package = dotted if is_package else dotted.rpartition(".")[0]
        for node in self.tree.body:
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        self.assigns[target.id] = node.value
            elif isinstance(node, ast.AnnAssign) and node.value is not None:
                if isinstance(node.target, ast.Name):
                    self.assigns[node.target.id] = node.value
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.asname:
                        self.module_imports[alias.asname] = alias.name
                    else:
                        head = alias.name.split(".")[0]
                        self.module_imports[head] = head
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                if node.level:  # relative import
                    base = package.split(".") if package else []
                    keep = len(base) - (node.level - 1)
                    if keep < 0:
                        continue
                    module = ".".join(base[:keep] + ([module] if module else []))
                for alias in node.names:
                    if alias.name != "*":
                        local = alias.asname or alias.name
                        self.from_imports[local] = (module, alias.name)


class _StaticResolver:
    """Evaluate path constants across modules from their source alone."""

    def __init__(self, repo: Path) -> None:
        self.repo = repo
        self._cache: dict[str, _ParsedModule] = {}

    def module_file(self, dotted: str) -> Path | None:
        if not dotted:
            return None
        base = self.repo.joinpath(*dotted.split("."))
        for candidate in (base.with_suffix(".py"), base / "__init__.py"):
            if candidate.is_file():
                return candidate
        return None

    def load(self, dotted: str) -> _ParsedModule:
        if dotted not in self._cache:
            path = self.module_file(dotted)
            if path is None:
                raise BronzeDirUnresolved(f"module {dotted} not found in the repo")
            self._cache[dotted] = _ParsedModule(path, dotted)
        return self._cache[dotted]

    def load_path(self, path: Path) -> _ParsedModule:
        parts = list(
            path.resolve().relative_to(self.repo.resolve()).with_suffix("").parts
        )
        if parts and parts[-1] == "__init__":
            parts = parts[:-1]
        dotted = ".".join(parts)
        if dotted not in self._cache:
            self._cache[dotted] = _ParsedModule(path, dotted)
        return self._cache[dotted]

    def module_alias(self, mod: _ParsedModule, name: str) -> str | None:
        """The absolute module a local name denotes, or None for a value."""
        if name in mod.module_imports:
            return mod.module_imports[name]
        if name in mod.from_imports:
            src_module, src_name = mod.from_imports[name]
            sub = f"{src_module}.{src_name}" if src_module else src_name
            if self.module_file(sub) is not None:
                return sub
        return None

    def name(self, mod: _ParsedModule, name: str, depth: int = 0) -> object:
        if depth > _MAX_RESOLVE_DEPTH:
            raise BronzeDirUnresolved(f"{name}: import chain too deep")
        if name in mod.assigns:
            return self.expr(mod, mod.assigns[name], depth + 1)
        if name in mod.from_imports:
            if self.module_alias(mod, name) is not None:
                raise BronzeDirUnresolved(f"{name} is a module, not a path")
            src_module, src_name = mod.from_imports[name]
            return self.name(self.load(src_module), src_name, depth + 1)
        rel = mod.path.relative_to(self.repo)
        raise BronzeDirUnresolved(f"{name} is not a module-level constant of {rel}")

    def expr(self, mod: _ParsedModule, node: ast.expr, depth: int) -> object:
        if depth > _MAX_RESOLVE_DEPTH:
            raise BronzeDirUnresolved("expression nested too deep")
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        if isinstance(node, ast.JoinedStr):  # f"data/bronze/{TOPIC}"
            parts: list[str] = []
            for value in node.values:
                if isinstance(value, ast.Constant) and isinstance(value.value, str):
                    parts.append(value.value)
                elif (
                    isinstance(value, ast.FormattedValue)
                    and value.format_spec is None
                    and value.conversion in (-1, ord("s"))
                ):
                    parts.append(str(self.expr(mod, value.value, depth + 1)))
                else:
                    raise BronzeDirUnresolved(
                        f"unsupported f-string part in {ast.unparse(node)}"
                    )
            return "".join(parts)
        if isinstance(node, ast.Name):
            return self.name(mod, node.id, depth + 1)
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            target = self.module_alias(mod, node.value.id)
            if target is None:
                raise BronzeDirUnresolved(
                    f"{ast.unparse(node)}: {node.value.id} is not an imported module"
                )
            return self.name(self.load(target), node.attr, depth + 1)
        if isinstance(node, ast.Call):
            func = node.func
            func_name = (
                func.id
                if isinstance(func, ast.Name)
                else func.attr
                if isinstance(func, ast.Attribute)
                else None
            )
            if func_name in _PATH_CALLS and node.args and not node.keywords:
                args = [self.expr(mod, arg, depth + 1) for arg in node.args]
                if all(isinstance(arg, (str, Path)) for arg in args):
                    return Path(*args)
            raise BronzeDirUnresolved(f"unsupported call {ast.unparse(node)}")
        if isinstance(node, ast.BinOp):
            left = self.expr(mod, node.left, depth + 1)
            right = self.expr(mod, node.right, depth + 1)
            if (
                isinstance(node.op, ast.Div)
                and isinstance(left, Path)
                and isinstance(right, (str, Path))
            ):
                return left / right
            if (
                isinstance(node.op, ast.Add)
                and isinstance(left, str)
                and isinstance(right, str)
            ):
                return left + right
            raise BronzeDirUnresolved(f"unsupported operation {ast.unparse(node)}")
        raise BronzeDirUnresolved(f"unsupported expression {ast.unparse(node)}")


def resolve_transform_bronze_dir(transform: Path, repo: Path = REPO) -> Path:
    """Return the bronze dir a transform reads, from its source alone.

    Looks for a module-level ``BRONZE_DIR`` (assigned or imported) and, failing
    that, ``<imported module>.BRONZE_DIR``. A relative result is taken from
    ``repo``, and it must lie under ``repo/data/bronze``. Raises
    ``BronzeDirUnresolved`` otherwise. The transform is never imported.
    """
    resolver = _StaticResolver(repo)
    try:
        mod = resolver.load_path(transform)
    except SyntaxError as exc:
        raise BronzeDirUnresolved(f"cannot parse it: {exc}") from exc

    if "BRONZE_DIR" in mod.assigns or "BRONZE_DIR" in mod.from_imports:
        value = resolver.name(mod, "BRONZE_DIR")
    else:
        # `from pkg import _shared as shared` ... `shared.BRONZE_DIR`
        modules = sorted(
            {
                resolver.module_alias(mod, node.value.id)
                for node in ast.walk(mod.tree)
                if isinstance(node, ast.Attribute)
                and node.attr == "BRONZE_DIR"
                and isinstance(node.value, ast.Name)
                and resolver.module_alias(mod, node.value.id) is not None
            }
        )
        if not modules:
            raise BronzeDirUnresolved(
                "it has no module-level or imported BRONZE_DIR and references "
                "no <imported module>.BRONZE_DIR"
            )
        values = {
            str(resolver.name(resolver.load(module), "BRONZE_DIR"))
            for module in modules
        }
        if len(values) != 1:
            raise BronzeDirUnresolved(
                f"it references BRONZE_DIR of several modules ({', '.join(modules)}) "
                f"with different values: {sorted(values)}"
            )
        value = values.pop()

    if not isinstance(value, (str, Path)):
        raise BronzeDirUnresolved(f"BRONZE_DIR is not a path: {value!r}")
    path = Path(value)
    if not path.is_absolute():
        path = repo / path
    try:
        path.resolve().relative_to((repo / "data" / "bronze").resolve())
    except ValueError as exc:
        raise BronzeDirUnresolved(
            f"BRONZE_DIR is {value}, which is outside data/bronze/"
        ) from exc
    return path


def resolve_bronze_dir(
    main_topic: str, sub_topic: str, topic: str, repo: Path = REPO
) -> tuple[Path, Path | None]:
    """Return ``(bronze_dir, transform)`` for a topic.

    ``transform`` is None when the topic has its own bronze dir (checked there,
    as before); otherwise it is the transform whose ``BRONZE_DIR`` was used.
    Raises ``FileNotFoundError`` when there is neither an own bronze dir nor a
    transform, and ``BronzeDirUnresolved`` when the transform's ``BRONZE_DIR``
    cannot be evaluated statically.
    """
    own = repo / "data" / "bronze" / main_topic / sub_topic / topic
    if own.exists():
        return own, None
    transform = repo / "src" / "etl" / main_topic / sub_topic / topic / "transform.py"
    if not transform.is_file():
        raise FileNotFoundError(
            f"bronze directory not found: {own.relative_to(repo)}, and there is no "
            f"{transform.relative_to(repo)} to map a shared bronze dir from (a "
            "derived topic whose transform is not written yet: run this gate on "
            "the shared bronze dir's topic id)"
        )
    return resolve_transform_bronze_dir(transform, repo), transform


def _structure_doc_args(bronze_dir: Path, repo: Path) -> str:
    """``main sub topic`` of a bronze dir, for the /bronze-data-structure hint."""
    bronze_root = (repo / "data" / "bronze").resolve()
    try:
        parts = bronze_dir.resolve().relative_to(bronze_root).parts
    except ValueError:
        return str(bronze_dir)
    return " ".join(parts) if len(parts) == 3 else str(bronze_dir)


def check_dir(bronze_dir: Path, *, allow_stale: bool, where: str = "") -> int:
    """Check one bronze directory against its structure doc; print findings.

    ``where`` follows "match" in the PASS line (a derived topic names the shared
    dir it checked). Returns 0 fresh, 1 stale or unanalyzed, 2 setup error.
    """
    structure_doc = bronze_dir / "bronze-data-structure.md"

    if not bronze_dir.exists():
        print(f"ERROR: bronze directory not found: {bronze_dir}", file=sys.stderr)
        return 2
    if not structure_doc.exists():
        print(
            f"ERROR: {structure_doc} not found — run /bronze-data-structure "
            f"{_structure_doc_args(bronze_dir, REPO)} first",
            file=sys.stderr,
        )
        return 2

    checksums = dict(CHECKSUM_ROW_RE.findall(structure_doc.read_text()))
    if not checksums:
        print(
            "FAIL: bronze-data-structure.md has no checksum table — regenerate "
            "it with /bronze-data-structure (checksums are required)",
            file=sys.stderr,
        )
        return 1

    changed: list[str] = []
    missing: list[str] = []
    for filename, expected in sorted(checksums.items()):
        filepath = bronze_dir / filename
        if not filepath.exists():
            missing.append(filename)
            continue
        actual = hashlib.sha256(filepath.read_bytes()).hexdigest()
        if actual != expected:
            changed.append(filename)

    # Files on disk that the structure doc never analyzed. list_bronze_files()
    # globs the directory, so a transform WOULD ingest these — block that.
    # Subfolders count too (school-zone bronze keeps one folder per district),
    # keyed by their POSIX path relative to the bronze dir — the same form a
    # checksum row uses for a nested file.
    on_disk = {
        p.relative_to(bronze_dir).as_posix()
        for p in bronze_dir.rglob("*")
        if p.is_file() and p.suffix.lower() in DATA_EXTENSIONS
    }
    unanalyzed = sorted(on_disk - set(checksums))

    problems = False
    if changed or missing:
        level = "WARN" if allow_stale else "FAIL"
        print(f"{level}: bronze files differ from bronze-data-structure.md:")
        for f in changed:
            print(f"  CHANGED: {f}")
        for f in missing:
            print(f"  MISSING: {f}")
        if not allow_stale:
            problems = True
        else:
            print("WARNING: proceeding despite stale bronze per --allow-stale")
    if unanalyzed:
        print("FAIL: bronze files present but absent from the checksum table:")
        for f in unanalyzed:
            print(f"  UNANALYZED: {f}")
        print(
            "Re-run /bronze-data-structure so every file is analyzed before "
            "transforming."
        )
        problems = True

    if problems:
        return 1
    print(
        f"PASS: all {len(checksums)} bronze file checksums match{where}; "
        "no unanalyzed files"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("main_topic")
    ap.add_argument("sub_topic")
    ap.add_argument("topic")
    ap.add_argument(
        "--allow-stale",
        action="store_true",
        help="downgrade CHANGED/MISSING to warnings (UNANALYZED still fails)",
    )
    args = ap.parse_args(argv)
    topic_id = f"{args.main_topic}/{args.sub_topic}/{args.topic}"

    try:
        dirs = bronze_dirs(args.main_topic, args.sub_topic, args.topic)
    except BronzeFieldError as exc:
        print(f"ERROR: topic-status.yaml {exc}", file=sys.stderr)
        return 2

    # No `bronze:` field: the topic's own dir, or, for a derived topic, the
    # shared dir its transform names as BRONZE_DIR.
    own_parts = (args.main_topic, args.sub_topic, args.topic)
    where = ""
    if len(dirs) == 1 and dirs[0].parts[-3:] == own_parts:
        try:
            bronze_dir, transform = resolve_bronze_dir(*own_parts, repo=REPO)
        except FileNotFoundError as exc:
            print(
                f"ERROR: {exc}\n"
                "If this topic reads shared bronze, list the directories it reads "
                "in a `bronze:` field on its topic-status.yaml entry.",
                file=sys.stderr,
            )
            return 2
        except BronzeDirUnresolved as exc:
            transform_rel = Path("src", "etl", *own_parts, "transform.py")
            print(
                f"ERROR: {topic_id} has no bronze dir of its own, and the shared "
                "bronze dir its transform reads cannot be resolved from "
                f"{transform_rel}: {exc}. Give that transform a module-level "
                'BRONZE_DIR = Path("data/bronze/...") or import BRONZE_DIR from '
                "the shared module that defines it, or list the directories it "
                "reads in a `bronze:` field on its topic-status.yaml entry.",
                file=sys.stderr,
            )
            return 2
        if transform is not None:
            print(
                f"DERIVED TOPIC: {topic_id} has no bronze dir of its own; checking "
                f"{bronze_dir.relative_to(REPO)}/ (the BRONZE_DIR of "
                f"{transform.relative_to(REPO)})"
            )
            where = f" in {bronze_dir.relative_to(REPO)}/"
        dirs = [bronze_dir]

    worst = 0
    for bronze_dir in dirs:
        if len(dirs) > 1:
            print(f"== {bronze_dir.relative_to(REPO).as_posix()}")
        worst = max(
            worst, check_dir(bronze_dir, allow_stale=args.allow_stale, where=where)
        )
    if len(dirs) > 1:
        verdict = {0: "PASS", 1: "FAIL", 2: "ERROR"}[worst]
        print(f"{verdict}: {len(dirs)} bronze directories checked")
    return worst


if __name__ == "__main__":
    sys.exit(main())
