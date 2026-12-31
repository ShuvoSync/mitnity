"""
Installs a Mitnity update. It comes inside every update zip:

    python mitnity_update/apply_update.py --check    only show what would happen
    python mitnity_update/apply_update.py            install

What is in the folder:

    mitnity_update/
        apply_update.py    this script (the master copy is ai/apply_update.py)
        README.md          instructions for a person
        update.json        {"needs": [paths that must exist], "delete": [old files]}
        files/             new and changed files, in the same layout as the project

What it does, in this order:

    1. Finds the project: the nearest folder above that contains backend/manage.py.
    2. Checks everything. If something is wrong it stops and changes nothing.
    3. Deletes the old files and copies the new ones.
    4. Compares every copied file with the original. If anything fails, it puts
       all old files back.
    5. Removes the mitnity_update folder and shows the next steps.

It never touches .env, the database or Docker. It needs Git, because Git is what
lets you undo the update later. It uses only the Python standard library.
"""

import filecmp
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FOLDER = "mitnity_update"


def stop(message):
    sys.exit(f"\nSTOPPED. Nothing was changed.\n\n{message}")


def find_project():
    for folder in HERE.parents:
        if (folder / "backend" / "manage.py").is_file():
            return folder
    stop(
        f"I cannot find your project. Put the {FOLDER} folder in the main project\n"
        "folder, next to backend/, and run this again."
    )


ROOT = find_project()
# Next to this script, or in the project when ai/apply_update.py is started.
UPDATE = HERE if (HERE / "update.json").is_file() else ROOT / FOLDER
FILES = UPDATE / "files"


def git(*args):
    try:
        result = subprocess.run(
            ["git", "-c", "core.quotepath=off", *args],
            cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
        )
    except FileNotFoundError:
        stop("Git was not found. Install it from https://git-scm.com and try again.")
    if result.returncode:
        stop(
            "Git gave an error, so the update could not be undone later:\n"
            f"  {result.stderr.strip()}"
        )
    return result.stdout.splitlines()


def inside_project(name):
    """The full path, but only if it is a safe place to write."""
    path = (ROOT / name).resolve()
    if ROOT not in path.parents or ".git" in path.relative_to(ROOT).parts:
        stop(f"The update names a file outside the project: {name}")
    if path.name == ".env":
        stop("The update contains a .env file. Your secrets must not be replaced.")
    return path


def read_update():
    if not (UPDATE / "update.json").is_file() or not FILES.is_dir():
        stop(f"{UPDATE} is not complete. Extract the zip again.")
    update = json.loads((UPDATE / "update.json").read_text(encoding="utf-8"))
    missing = [name for name in update["needs"] if not inside_project(name).exists()]
    if missing:
        stop(
            "Your project does not have these files, so an earlier update is missing:\n  "
            + "\n  ".join(missing)
        )
    new_files = {
        path.relative_to(FILES).as_posix(): path
        for path in sorted(FILES.rglob("*"))
        if path.is_file() and "__pycache__" not in path.parts
    }
    if not new_files:
        stop("The files/ folder is empty. Extract the zip again.")
    for name, path in new_files.items():
        inside_project(name)
        if path.suffix == ".py":
            try:
                compile(path.read_bytes(), name, "exec")
            except (SyntaxError, ValueError):
                stop(f"This file is damaged: {name}\nExtract the zip again.")
    old_files = [name for name in update["delete"] if inside_project(name).is_file()]
    return new_files, old_files


def check_git(new_files, old_files):
    """Git must hold a saved copy of everything that is replaced or deleted."""
    if Path(git("rev-parse", "--show-toplevel")[0]).resolve() != ROOT:
        stop(f"Git does not start in your project folder, {ROOT}.")
    if git("status", "--porcelain", "--untracked-files=no"):
        stop(
            "You have changes that are not saved in Git. Save them first:\n"
            "  git add -A\n"
            '  git commit -m "Save my work"\n'
            "Then run this again."
        )
    saved = set(git("ls-files"))
    unsaved = [name for name in old_files if name not in saved]
    unsaved += [
        name for name, source in new_files.items()
        if (ROOT / name).exists() and name not in saved
        and not filecmp.cmp(ROOT / name, source, shallow=False)
    ]
    if unsaved:
        stop(
            "The update would change these files, but Git has no copy of them.\n"
            "Commit them, or move them somewhere else:\n  " + "\n  ".join(unsaved)
        )


def show_plan(new_files, old_files):
    print(f"Project: {ROOT}\n")
    for name in old_files:
        print("  delete   ", name)
    same = 0
    for name, source in new_files.items():
        target = ROOT / name
        if not target.exists():
            print("  add      ", name)
        elif filecmp.cmp(target, source, shallow=False):
            same += 1
        else:
            print("  replace  ", name)
    if same:
        print(f"  ({same} files are already up to date)")


def remove_empty_folders(path):
    for folder in path.parents:
        if folder == ROOT or not folder.is_dir() or any(folder.iterdir()):
            return
        folder.rmdir()


def install(new_files, old_files):
    # What every file was before. None means that it did not exist.
    before = {
        ROOT / name: (ROOT / name).read_bytes() if (ROOT / name).is_file() else None
        for name in [*old_files, *new_files]
    }
    try:
        for name in old_files:
            (ROOT / name).unlink()
        for name, source in new_files.items():
            target = ROOT / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            if not filecmp.cmp(source, target, shallow=False):
                raise OSError(f"{name} was not copied correctly")
    except (OSError, KeyboardInterrupt) as error:
        failed = []
        for path, content in before.items():
            try:
                if content is None:
                    path.unlink(missing_ok=True)
                    remove_empty_folders(path)
                else:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    if not path.is_file() or path.read_bytes() != content:
                        path.write_bytes(content)
            except OSError:
                failed.append(str(path))
        if failed:
            sys.exit(
                f"\nFAILED: {error!r}\nThese files could not be put back:\n  "
                + "\n  ".join(failed)
                + "\nClose programs that use them, then run: git reset --hard"
            )
        stop(f"The update failed and your old files were put back.\n  {error!r}")
    for name in old_files:
        remove_empty_folders(ROOT / name)


def clean_up():
    """Remove the update folder, and the extra one some zip programs add."""
    try:
        shutil.rmtree(UPDATE)
        remove_empty_folders(UPDATE)
    except OSError:
        print(f"\nPlease delete this folder yourself: {UPDATE}")


def main():
    unknown = [word for word in sys.argv[1:] if word != "--check"]
    if unknown:
        stop(f"I do not know {unknown[0]}. Use --check, or nothing.")
    new_files, old_files = read_update()
    check_git(new_files, old_files)
    show_plan(new_files, old_files)
    if "--check" in sys.argv:
        print("\nCheck passed. Nothing was changed. Run it again without --check to install.")
        return
    readme = (UPDATE / "README.md")
    next_steps = ""
    if readme.is_file():
        text = readme.read_text(encoding="utf-8")
        if "<!-- next -->" in text:
            next_steps = text.split("<!-- next -->")[1].split("<!-- /next -->")[0]
    install(new_files, old_files)
    print(f"\nDONE. {len(new_files)} files installed and checked, {len(old_files)} deleted.")
    if next_steps:
        print("\nNEXT STEPS")
        print("\n".join(
            line for line in next_steps.strip().splitlines() if "```" not in line
        ))
    print(
        "\nTO UNDO, before you commit:\n"
        "  git reset --hard\n"
        "  git clean -nd      shows the new files; then git clean -fd removes them"
    )
    clean_up()


if __name__ == "__main__":
    main()
