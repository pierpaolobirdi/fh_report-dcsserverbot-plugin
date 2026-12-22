"""Move an Fh_Report installation to the Foothold plugin that ships with DCSServerBot.

Usage: python migrate_to_foothold.py <DCSServerBot folder> [--yes]

Standard library only. It never switches branches, never deletes the old plugin and never
overwrites an existing foothold.yaml or message_ids.json. Every file it changes is copied
to config/backup_foothold_<date> first.
"""
from __future__ import annotations

import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

REMOVED_OPTIONS = ("show_new_release",)     # Foothold rejects these


def convert_config(text: str) -> str:
    """fh_report.yaml -> foothold.yaml: drop removed options, rename the commands."""
    names = "|".join(REMOVED_OPTIONS)
    text = re.sub(rf"(?m)^[ \t]*(?:{names})[ \t]*:.*(?:\r?\n|$)", "", text)
    # their explanation in the header, and the old title of the file
    text = re.sub(rf"(?m)^#   (?:{names}) .*\n(?:#      .*\n)*", "", text)
    text = re.sub(r"\A(\ufeff?)# fh_report\.yaml[^\r\n]*", r"\1# foothold.yaml — Foothold report configuration", text)
    return text.replace("/fh_report", "/foothold")


def unknown_options(config: str, schema: str) -> list[str]:
    """Server options of `config` that the installed Foothold schema does not list."""
    part = schema.split("schema;element_schema:", 1)
    if len(part) != 2:
        return []
    known = set(re.findall(r"(?m)^    (\w+):", part[1].split("\nschema;")[0]))
    found = set()
    block = None                                        # indentation of the options of the current block
    for line in config.splitlines():
        m = re.match(r"^( *)([A-Za-z_][\w.\-]*):(.*)$", line)
        if not m:
            continue
        indent, key, value = len(m[1]), m[2], m[3].split("#")[0].strip()
        if key == "DEFAULT" or key.startswith("DCS.") or (indent == 0 and not value):
            block = None
            continue
        if block is None or indent < block:
            block = indent
        if indent == block and key not in known:
            found.add(key)
    return sorted(found)


def convert_main(text: str) -> tuple[str, bool]:
    """Replace fh_report by foothold under opt_plugins. Returns (text, fh_report was found)."""
    lines = text.splitlines(keepends=True)
    start = next((i for i, l in enumerate(lines) if re.match(r"opt_plugins\s*:", l)), None)
    if start is None:
        return text, False
    inline = re.match(r"(opt_plugins\s*:\s*\[)([^\]]*)(\].*)", lines[start], re.S)
    if inline:
        names = [n.strip() for n in inline[2].split(",") if n.strip()]
        if "fh_report" not in names:
            return text, False
        new = [n for n in names if n != "fh_report"]
        if "foothold" not in new:
            new.insert(names.index("fh_report"), "foothold")
        lines[start] = inline[1] + ", ".join(new) + inline[3]
        return "".join(lines), True
    items: dict[str, int] = {}
    for i in range(start + 1, len(lines)):
        stripped = lines[i].strip()
        if not stripped or stripped.startswith("#"):
            continue
        m = re.match(r"\s*-\s*['\"]?([\w\-]+)", lines[i])
        if not m:
            break
        items[m[1]] = i
    if "fh_report" not in items:
        return text, False
    i = items["fh_report"]
    if "foothold" in items:
        del lines[i]
    else:
        lines[i] = lines[i].replace("fh_report", "foothold", 1)
    return "".join(lines), True


def read(path: Path) -> str:
    return path.read_bytes().decode("utf-8")


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def migrate(bot: Path, ask=input) -> int:
    config = bot / "config"
    main = config / "main.yaml"
    old = config / "plugins" / "fh_report.yaml"
    new = config / "plugins" / "foothold.yaml"
    old_ids = bot / "plugins" / "fh_report" / "message_ids.json"
    new_ids = config / "plugins" / "foothold" / "message_ids.json"

    if not main.is_file():
        print(f"ERROR: {main} not found. Is this the DCSServerBot folder?")
        return 1
    if not (bot / "plugins" / "foothold" / "report.py").is_file():
        print("ERROR: this DCSServerBot does not include the Foothold report yet.\n"
              "It is in the development branch until a release has it. Nothing was changed.")
        return 1

    plan: list[tuple[str, Path, str | None]] = []       # (what, target, new text; None = copy the old ids)
    if not old.is_file():
        print(f"Note: {old.name} not found, there is no configuration to convert here.")
    elif new.exists():
        print(f"Note: {new.name} already exists. It is left as it is.")
    else:
        text = convert_config(read(old))
        plan.append((f"create {new.name} from {old.name}", new, text))
        schema = bot / "plugins" / "foothold" / "schemas" / "foothold_schema.yaml"
        odd = unknown_options(text, read(schema)) if schema.is_file() else []
        if odd:
            print("WARNING: Foothold does not list these options, check them in foothold.yaml: " + ", ".join(odd))
    if old_ids.is_file() and not new_ids.exists():
        plan.append(("copy message_ids.json, so the same Discord message keeps being edited", new_ids, None))
    text, found = convert_main(read(main))
    if found:
        plan.append(("main.yaml: fh_report -> foothold under opt_plugins", main, text))
    else:
        print("Note: fh_report is not under opt_plugins in main.yaml. Check that foothold is listed there.")

    if not plan:
        print("Nothing to do.")
        return 0
    print("\nStop DCSServerBot before going on. This will:")
    for what, _, _ in plan:
        print(f"  - {what}")
    if ask("\nContinue? (Y/N): ").strip().lower() != "y":
        print("Cancelled. Nothing was changed.")
        return 1

    backup = config / f"backup_foothold_{datetime.now():%Y%m%d_%H%M%S}"
    backup.mkdir()
    for source in (main, old, old_ids):
        if source.is_file():
            shutil.copy2(source, backup / source.name)
    for _, target, content in plan:
        if content is None:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(old_ids, target)
        else:
            write(target, content)
    print(f"\nDone. Copies of your files are in {backup}")
    print("Start DCSServerBot. The commands are now /foothold.")
    return 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--yes"]
    if len(args) != 1:
        print(__doc__)
        sys.exit(2)
    sys.exit(migrate(Path(args[0]), (lambda _: "y") if "--yes" in sys.argv else input))
