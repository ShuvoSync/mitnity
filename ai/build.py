"""
Writes the short code maps in this folder. Run after changing code:
    python ai/build.py
The maps are made from the code itself, so they cannot describe something that
is not there. Uses only the Python standard library.
"""
import ast
import re
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BACKEND = ROOT / "backend"
SKIP_DIRS = {"migrations", "__pycache__", "media", "staticfiles"}
SKIP_FILES = {"apps.py", "admin.py", "asgi.py", "wsgi.py", "adapters.py", "social_auth.py", "parked_social_login.py"}
SKIP_NAMES = {
    "logger", "app_name", "default_auto_field", "default_detail", "read_only_fields",
    "ordering", "verbose_name", "verbose_name_plural", "error_messages", "style", "LANGUAGE_CODE", "USE_I18N", "USE_TZ", "WSGI_APPLICATION",
    "TEMPLATES", "LOGGING", "DEFAULT_AUTO_FIELD", "DEFAULT_MIDDLEWARE", "__all__",
    "AUTH_PASSWORD_VALIDATORS", "SPECTACULAR_SETTINGS", "ROOT_URLCONF", "APPEND_SLASH",
}
SKIP_ARGUMENTS = {"help_text", "verbose_name", "write_only", "editable", "error_messages"}
SECRET = re.compile(r"SECRET|PASSWORD|TOKEN|CREDENTIAL|PRIVATE", re.I)
PURPOSE = {
    "core": "settings, feature switches, errors, uploads, queue, health",
    "accounts": "users, profiles, passwords, event limits",
    "verification": "codes sent by email and SMS",
    "communication": "sending verification email and SMS",
    "events": "events, search, ticket types, orders, tickets, waiting list, check-in",
    "payments": "paid tickets through Stripe, refunds, sales",
}


def first_line(node):
    doc = ast.get_docstring(node)
    if not doc:
        return ""
    text = " ".join(doc.split("\n\n")[0].split())
    return "  # " + (text if len(text) <= 120 else text[:117] + "...")


def signature(node):
    arguments = re.sub(r"^self(, )?", "", ast.unparse(node.args))
    return f"{node.name}({arguments})"


def notes(node, local_names):
    """Which errors a function raises and which functions of other apps it calls."""
    raised, called = [], []
    for item in ast.walk(node):
        if isinstance(item, ast.Raise) and item.exc:
            target = item.exc.func if isinstance(item.exc, ast.Call) else item.exc
            name = ast.unparse(target).split(".")[-1]
            if name[0].isupper():
                raised.append(name)
        if isinstance(item, ast.Call):
            name = ast.unparse(item.func)
            # Lower case means a function or module; models and classes are noise.
            if name[0].islower() and name.split(".")[0] in local_names:
                called.append(name)
    parts = []
    if raised:
        parts.append("raises " + ", ".join(dict.fromkeys(raised)))
    if called:
        parts.append("calls " + ", ".join(dict.fromkeys(called)))
    return f"  [{'; '.join(parts)}]" if parts else ""


def short(value, limit=110):
    if isinstance(value, ast.Call):
        value.keywords = [k for k in value.keywords if k.arg not in SKIP_ARGUMENTS]
        # Drop labels such as _("email address")
        value.args = [
            a for a in value.args
            if not (isinstance(a, ast.Call) and ast.unparse(a.func) == "_")
        ]
    text = " ".join(ast.unparse(value).split())
    text = re.sub(r"(?<![\w.])(models|serializers|permissions|status)\.(?=[A-Z])", "", text)
    return text if len(text) <= limit else text[: limit - 3] + "..."


def is_plain(node):
    """Fields and settings, but not loggers and other plumbing."""
    return isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value is not None


def shown(node, limit, hide=True):
    """name = value, but the value of anything secret is never written."""
    name = target_name(node)
    if hide and SECRET.search(name) and any(
        isinstance(part, ast.Constant) and isinstance(part.value, str)
        for part in ast.walk(node.value)
    ) and name.isupper():
        return f"{name} = (hidden)"
    return f"{name} = {short(node.value, limit)}"


def target_name(node):
    target = node.targets[0] if isinstance(node, ast.Assign) else node.target
    return ast.unparse(target)


def describe_class(node, local_names, indent=""):
    bases = ", ".join(ast.unparse(base).split(".")[-1] for base in node.bases)
    lines = [f"{indent}class {node.name}({bases}){first_line(node)}"]
    if node.name == "Meta":
        lines = []
    for item in node.body:
        if is_plain(item):
            if target_name(item) not in SKIP_NAMES:
                limit = 400 if target_name(item) == "fields" else 110
                is_choice = any(b.endswith("Choices") for b in bases.split(", "))
                lines.append(f"{indent}  {shown(item, limit, hide=not is_choice)}")
        elif isinstance(item, ast.ClassDef):
            lines += describe_class(
                item, local_names, indent if item.name == "Meta" else indent + "  "
            )
        elif isinstance(item, ast.FunctionDef) and item.name != "__str__":
            lines.append(
                f"{indent}  def {signature(item)}{first_line(item)}{notes(item, local_names)}"
            )
    return lines


def local_imports(tree, apps):
    names = set()
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and node.module:
            if node.module.split(".")[0] in apps:
                names |= {alias.asname or alias.name for alias in node.names}
    return names


def describe_file(path, apps):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    local_names = local_imports(tree, apps)
    body = []
    if path.name == "tests.py":
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                body.append(node.name[5:].replace("_", " "))
        return ["; ".join(body)] if body else []
    # Router and settings files are mostly data, so show their values in full.
    is_data = path.name == "urls.py" or path.parent.name == "settings"
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            body += describe_class(node, local_names)
        elif isinstance(node, ast.FunctionDef):
            body.append(f"def {signature(node)}{first_line(node)}{notes(node, local_names)}")
        elif is_plain(node) and target_name(node) not in SKIP_NAMES:
            if path.name == "urls.py" and isinstance(node.value, ast.List):
                body += [f"  {short(item, 200)}" for item in node.value.elts]
            else:
                body.append(shown(node, 90 if is_data else 110))
        elif isinstance(node, ast.If) and is_data:
            body.append(f"if {short(node.test)}: ...")
    if not body:
        return []
    module_doc = first_line(tree)
    return ([module_doc.strip()] if module_doc else []) + body


def describe_website():
    """Every file of the frontend: its address, first comment, and what it exports."""
    source = ROOT / "frontend" / "src"
    parts = []
    size = 0
    for path in sorted(source.rglob("*.ts*")):
        if path.name.endswith(".test.ts") or path.name == "empty.ts":
            continue
        text = path.read_text(encoding="utf-8")
        size += len(text.encode())
        lines = []
        if path.name in ("page.tsx", "route.ts"):
            lines.append("address: /" + "/".join(path.relative_to(source / "app").parts[:-1]))
        comment = re.match(r'(?:"use client";\n|import "server-only";\n)*((?://.*\n)+)', text)
        if comment:
            lines.append(" ".join(line.strip("/ ") for line in comment[1].splitlines()))
        for found in re.finditer(
            r"(?:/\*\*(?P<doc>[^\n]*?)\*/\n)?^export (?:default )?(?:async )?"
            r"(?P<what>(?:function|const|class|type) [^\n]+)", text, re.M
        ):
            what = re.sub(r"\s*(=>)?\s*[{(\[]?$", "", found["what"])
            what = what if len(what) <= 150 else what[:147] + "..."
            lines.append(what + (f"  // {found['doc'].strip()}" if found["doc"] else ""))
        calls = sorted(set(re.findall(r"(?:api|useApi)(?:<[^(]*>)?\(\s*[`\"]([^`\"]+)", text)))
        if calls:
            lines.append("  calls: " + ", ".join(calls))
        parts.append(f"## {path.relative_to(ROOT).as_posix()}\n" + "\n".join(lines))
    return "\n\n".join(parts), size


def build():
    apps = sorted(p.name for p in BACKEND.iterdir() if (p / "__init__.py").exists())
    source_size = map_size = 0
    index = []
    for app in apps:
        parts = []
        for path in sorted((BACKEND / app).rglob("*.py")):
            if SKIP_DIRS & set(path.relative_to(BACKEND).parts):
                continue
            source_size += path.stat().st_size
            if path.name in SKIP_FILES:
                continue
            lines = describe_file(path, apps)
            if lines:
                parts.append(f"## {path.relative_to(ROOT).as_posix()}\n" + "\n".join(lines))
        if not parts:
            continue
        purpose = PURPOSE.get(app, "add a purpose for this app in ai/build.py")
        text = f"# {app}: {purpose}\n\n" + "\n\n".join(parts) + "\n"
        (HERE / f"{app}.md").write_text(text, encoding="utf-8")
        map_size += len(text.encode())
        index.append(f"- `ai/{app}.md`: {purpose}")
    if (ROOT / "frontend" / "src").is_dir():
        purpose = "the website: pages, parts, login cookies, calls to the API"
        body, size = describe_website()
        text = f"# frontend: {purpose}\n\n{body}\n"
        (HERE / "frontend.md").write_text(text, encoding="utf-8")
        source_size += size
        map_size += len(text.encode())
        index.append(f"- `ai/frontend.md`: {purpose}")
    readme = HERE / "README.md"
    text = readme.read_text(encoding="utf-8")
    start, end = "<!-- maps -->", "<!-- /maps -->"
    head, rest = text.split(start)
    tail = rest.split(end)[1]
    readme.write_text(f"{head}{start}\n" + "\n".join(index) + f"\n{end}{tail}", encoding="utf-8")
    print(f"Maps are {map_size / source_size:.0%} of the size of the code ({map_size:,} of {source_size:,} bytes).")


if __name__ == "__main__":
    build()
