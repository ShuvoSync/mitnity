"""
Installs an update from new_extracted_folder/. Run from the main project folder:

    python ai/apply_update.py            install, then remove the folder
    python ai/apply_update.py --check    only show what would happen

new_extracted_folder/
    README.md      instructions for a person
    update.json    {"needs": [paths that must exist], "delete": [old files]}
    files/         new and changed files, in the same layout as the project

It stops before changing anything if Git could not undo the update.
"""
import filecmp
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path.cwd().resolve()
UPDATE = ROOT / "new_extracted_folder"
FILES = UPDATE / "files"


def stop(message):
    sys.exit(f"STOPPED, nothing was changed.\n{message}")


def git(*args):
    try:
        result = subprocess.run(
            ["git", "-c", "core.quotepath=off", *args],
            cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
        )
    except FileNotFoundError:
        stop("Git was not found on this computer.")
    if result.returncode:
        stop("This folder is not a Git project, so the update could not be undone.")
    return result.stdout.splitlines()


def inside_project(name):
    path = (ROOT / name).resolve()
    if ROOT not in path.parents or ".git" in path.relative_to(ROOT).parts:
        stop(f"The update names a file outside the project: {name}")
    return path


def main():
    if not (ROOT / "backend" / "manage.py").is_file():
        stop("Run this from the main folder, the one that contains backend/.")
    if not (UPDATE / "update.json").is_file() or not FILES.is_dir():
        stop("new_extracted_folder/ must be next to backend/, with update.json directly inside it.")

    update = json.loads((UPDATE / "update.json").read_text(encoding="utf-8"))
    missing = [name for name in update["needs"] if not inside_project(name).exists()]
    if missing:
        stop("An earlier update is missing. Not found:\n  " + "\n  ".join(missing))

    new_files = {
        path.relative_to(FILES).as_posix(): path
        for path in sorted(FILES.rglob("*"))
        if path.is_file() and "__pycache__" not in path.parts
    }
    targets = {name: inside_project(name) for name in new_files}
    old_files = [name for name in update["delete"] if inside_project(name).is_file()]

    # Git must hold a saved copy of everything that is replaced or deleted.
    if git("status", "--porcelain", "--untracked-files=no"):
        stop('You have unsaved changes. Save them first:\n  git add -A\n  git commit -m "Save my work"')
    saved = set(git("ls-files"))
    unsaved = [name for name in old_files if name not in saved]
    unsaved += [
        name for name, target in targets.items()
        if target.exists() and name not in saved
        and not filecmp.cmp(target, new_files[name], shallow=False)
    ]
    if unsaved:
        stop("Git has no copy of these files. Commit or move them first:\n  " + "\n  ".join(unsaved))

    for name in old_files:
        print("delete ", name)
    for name, target in targets.items():
        print("replace" if target.exists() else "add    ", name)
    if "--check" in sys.argv:
        print("\nCheck only, nothing was changed.")
        return

    for name in old_files:
        path = ROOT / name
        path.unlink()
        # Remove folders that are now empty.
        for folder in path.parents:
            if folder == ROOT or any(folder.iterdir()):
                break
            folder.rmdir()
    for name, target in targets.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(new_files[name], target)
    shutil.rmtree(UPDATE)
    print(f"\nDone: {len(targets)} files installed, {len(old_files)} deleted, new_extracted_folder removed.")
    print("To undo before you commit: git reset --hard && git clean -nd  (then -fd to remove what it lists)")


if __name__ == "__main__":
    main()
