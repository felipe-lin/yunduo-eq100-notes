"""Edit one extracted EQ100 app list offline. Never writes an APK or a vehicle."""
import argparse
import json
import re
from pathlib import Path

SIDES = {"left": "host_screen_apps.json", "right": "guest_screen_apps.json"}
PACKAGE = re.compile(r"[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+")
CLASS = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*(?:\.[A-Za-z_$][A-Za-z0-9_$]*)+")


def unique_fields(pairs):
    row = {}
    for key, value in pairs:
        if key in row:
            raise ValueError("JSON 含重复字段")
        row[key] = value
    return row


def validate(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("需要非空的应用数组")
    seen = set()
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise ValueError(f"第 {i} 项应为对象")
        for name in ("name", "packageName", "launchActivity"):
            if not isinstance(row.get(name), str) or not row[name].strip():
                raise ValueError(f"第 {i} 项缺少有效的 {name}")
        key = row["packageName"]
        if not PACKAGE.fullmatch(key) or not CLASS.fullmatch(row["launchActivity"]):
            raise ValueError(f"第 {i} 项请使用完整包名与完整 Activity 类名")
        if key in seen:
            raise ValueError(f"第 {i} 项与本侧已有包名重复")
        seen.add(key)


def read_list(path):
    rows = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_fields)
    validate(rows)
    return rows


def edit(rows, action, package, label=None, activity=None):
    validate(rows)
    updated = list(rows)
    if action == "add":
        updated.append(dict(name=label, packageName=package, launchActivity=activity))
    elif action == "remove":
        updated = [r for r in rows if r["packageName"] != package]
        if len(updated) == len(rows):
            raise ValueError("没有精确匹配的包名")
    else:
        raise ValueError("操作未知")
    validate(updated)
    return updated


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="含两份原始 JSON 的 assets 目录")
    parser.add_argument("side", choices=SIDES)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check")
    for verb in ("add", "remove"):
        cmd = commands.add_parser(verb)
        cmd.add_argument("package")
        if verb == "add":
            cmd.add_argument("name")
            cmd.add_argument("activity")
        cmd.add_argument("--out", required=True, type=Path, help="全新的输出目录")
    opt = parser.parse_args()
    try:
        filename = SIDES[opt.side]
        rows = read_list(opt.folder / filename)
        if opt.command == "check":
            for idx, row in enumerate(rows, 1):
                print(idx, row["name"], row["packageName"], row["launchActivity"])
            return
        result = edit(rows, opt.command, opt.package,
                      getattr(opt, "name", None), getattr(opt, "activity", None))
        data = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        opt.out.mkdir(exist_ok=False)
        target = opt.out / filename
        with target.open("x", encoding="utf-8", newline="\n") as out:
            out.write(data)
        if read_list(target) != result:
            raise ValueError("写后校验未通过")
        print(f"{filename}    {len(rows)} -> {len(result)}    仅生成新文件，未改源目录")
    except (ValueError, OSError) as err:
        parser.error(str(err))


if __name__ == "__main__":
    main()
