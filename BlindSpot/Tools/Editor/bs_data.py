"""CSV files of Content/BlindSpot/Data/Tables -> data tables /Game/BlindSpot/Data/DT_*, and the flashlight light profile."""
from bs_common import P_DATA, ROOT, eal, create_asset, file_hash, guard, import_file, load, mark, save, unreal, up_to_date


def ies(rep):
    p, path = ROOT / "Tools/Editor/data/flashlight.ies", f"{P_DATA}/IES_Flashlight"
    h = file_hash(p, "ies1")
    if up_to_date(path, h):
        rep.count("unchanged")
        return
    import_file(p, P_DATA, "IES_Flashlight")
    a = eal().load_asset(path)
    if not isinstance(a, unreal.TextureLightProfile):
        raise RuntimeError(f"imported as {type(a).__name__}")
    mark(a, h)
    save(a)
    rep.count("light profiles")


def run(src, rep):
    with guard(rep, "IES_Flashlight"):
        ies(rep)
    if not src.tables:
        rep.error("no DT_*.csv in Content/BlindSpot/Data/Tables")
    for name, d in src.tables.items():
        with guard(rep, name):
            struct_name = src.row_struct(name)
            row = unreal.load_object(None, f"/Script/BlindSpot.{struct_name}") if struct_name else None
            if row is None:
                rep.error(f"{name}: row struct {struct_name} not found; was the C++ module compiled?")
                continue
            h = file_hash(d["path"], struct_name)
            if up_to_date(f"{P_DATA}/{name}", h):
                rep.count("unchanged")
                continue
            f = unreal.DataTableFactory()
            f.set_editor_property("struct", row)
            t = load(f"{P_DATA}/{name}") or create_asset(name, P_DATA, unreal.DataTable, f)
            lib = unreal.DataTableFunctionLibrary
            if not lib.fill_data_table_from_csv_file(t, str(d["path"])):
                rep.error(f"{name}: the CSV was rejected, see the log for the column")
                continue
            got = {str(n) for n in lib.get_data_table_row_names(t)}
            want = {r[0] for r in d["rows"] if r}
            if got != want:
                rep.error(f"{name}: {len(got)} rows imported, {len(want)} in the CSV; missing {sorted(want - got)[:5]}")
            mark(t, h)
            save(t)
            rep.count("tables")
            rep.count("rows", len(got))
