"""Small, editable UTF-8 files. A malformed entry cannot run Python."""
import json
import sys
from pathlib import Path
from aregagochi import config


def source(name):
    if getattr(sys, "frozen", False):
        custom = Path(sys.executable).parent / "data" / name
        if custom.is_file():
            return custom
    return config.DATA_DIR / name


def read(name):
    try:
        return source(name).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError):
        return ""


def parse(text):
    try:
        value = json.loads(text)
        return value if isinstance(value, dict) else {}
    except (ValueError, RecursionError):
        return {}


TEXT = parse(read("dialogues.json"))
PARTS = {"check":1, "game":1, "mob":3, "sax":2, "butter":2, "notice":2}
ACT_NAMES = ("check", "game", "resolve", "editor", "terminal", "browser", "tabs",
             "sax", "helmet", "watch", "mob", "butter", "notice", "tea")


def valid_act(name, variant):
    if name == "watch":
        return variant == []
    if not valid_lines(variant) or len(variant) != PARTS.get(name, len(variant)):
        return False
    silent = {"mob":1, "sax":0}.get(name)
    return silent is None or variant[silent] == ""


def section(key):
    value = TEXT.get(key)
    return value if isinstance(value, dict) else {}


def valid_lines(value):
    return isinstance(value, list) and 0 < len(value) <= 24 and all(
        isinstance(line, str) and len(line) <= 300 and "\0" not in line for line in value)


def lines(key, default, length=None):
    value = TEXT.get(key)
    return tuple(value) if valid_lines(value) and (not length or len(value)==length) else default


def scripts(key, names, variants=False):
    result = {}
    for name in names:
        value = section(key).get(name)
        if variants:
            options = [tuple(v) for v in value if valid_act(name, v)] if isinstance(value, list) else []
            fallback = {"game":"Всё, не буду мешать.", "check":"Эй-эй, ты тут?"}.get(name, "Джан?")
            result[name] = options or [(fallback,) + ("",)*(PARTS.get(name,1)-1)]
        else:
            result[name] = tuple(value) if valid_lines(value) else ("Так…", "Я забыл.")
    if key == "acts":
        result["watch"] = [()]
    return result


def jokes():
    deck = []
    for row in read("jokes.txt").splitlines():
        parts = [v.strip() for v in row.split("|")]
        if 2 <= len(parts) <= 6 and all(parts) and valid_lines(parts) and not row.startswith("#"):
            deck.append(tuple(parts))
    return list(dict.fromkeys(deck)) or [("Выучил анекдот наизусть.", "Теперь пытаюсь вспомнить, чью.")]


def catalogue(errors=None):
    symbols = json.loads((config.ASSETS_DIR / "stage/index.json").read_text(encoding="utf8"))
    rows = read("chaos.txt").splitlines()
    if len(rows) != 200 and errors is not None:
        errors.append(f"chaos.txt — должно быть 200 строк, найдено {len(rows)}")
    for i in range(200):
        row = rows[i] if i < len(rows) else ""
        fields = [part.strip() for part in row.split("|", 3)]
        if len(fields) != 4 or not all(fields) or fields[1] not in symbols:
            if errors is not None:
                errors.append(f"chaos.txt, строка {i+1} — проверьте поля и значок")
            yield "Антракт", symbols[0], "bow", "Я сейчас всё вспомню."
        else:
            yield fields


# Only link scenes with compatible two-line timing. A follow-up never creates a visit.
FOLLOW_UP = {"042":"041", "043":"046", "045":"048", "050":"053"}


def pairs(key):
    """Optional two-beat dialogue. Ignore individual broken alternatives."""
    rows = section("pairs").get(key)
    if not isinstance(rows, list):
        return []
    return [tuple(row) for row in rows if valid_lines(row) and len(row)==(3 if key=="149" else 2)
            and all(line.strip() for line in row)]


def issues():
    from aregagochi.core.reactions import load_profiles
    reaction_errors = []
    load_profiles(read("reactions.json"), reaction_errors)
    yield from reaction_errors
    errors = []
    list(catalogue(errors))
    yield from errors
    for name in ("phrases.json", "dialogues.json"):
        try:
            value = json.loads(read(name))
            if not isinstance(value, dict):
                yield f"{name} — ожидается объект JSON"
        except (ValueError, RecursionError) as err:
            yield f"{name} — {err}"
    cats = parse(read("phrases.json")).get("categories")
    if not isinstance(cats, dict) or not cats:
        yield "phrases.json — нет категорий"
    else:
        for key, seq in cats.items():
            if not isinstance(seq, list) or not seq or any(not isinstance(s,str) or not s.strip() for s in seq):
                yield f"phrases.json — проверьте {key}"
    for name in ACT_NAMES:
        if name not in section("acts"):
            yield f"dialogues.json — отсутствует acts.{name}"
    if not lines("hello", (), length=6):
        yield "dialogues.json — в hello требуется шесть приветствий"
    for key in ("plays", "rare", "dialogues", "opening", "extended", "acts"):
        if not section(key):
            yield f"dialogues.json — нет раздела {key}"
        for role, seq in section(key).items():
            if key == "opening":
                valid = isinstance(seq, str)
            elif key == "acts":
                valid = isinstance(seq,list) and seq and all(valid_act(role,v) for v in seq)
            else:
                valid = valid_lines(seq) and (key != "extended" or role != "191" or len(seq) >= 2)
            if not valid:
                yield f"dialogues.json — проверьте {key}.{role}"
    if not isinstance(TEXT.get("pairs", {}), dict):
        yield "dialogues.json — pairs должен быть объектом"
    for key, rows in section("pairs").items():
        options = pairs(key)
        allowed = {"022", "023", "025", "027", "028", "159", "thanks"}
        allowed.update(str(n) for n in range(121, 180) if n != 148)
        allowed.update(f"180.{i}" for i in range(6))
        allowed.update(f"{a}>{b}" for a,b in FOLLOW_UP.items())
        if (key not in allowed or not options
                or len(set(options)) != len(rows)):
            yield f"dialogues.json — проверьте pairs.{key}"
    seen = set()
    for i, row in enumerate(read("jokes.txt").splitlines(),1):
        if not row.strip() or row.startswith("#"):
            continue
        parts = [v.strip() for v in row.split("|")]
        if not (2 <= len(parts) <= 6 and all(parts) and valid_lines(parts)):
            yield f"jokes.txt, строка {i} — ожидаются 2–6 частей через |"
        if row in seen:
            yield f"jokes.txt, строка {i} — повтор"
        seen.add(row)
    if not seen:
        yield "jokes.txt — нет анекдотов"
