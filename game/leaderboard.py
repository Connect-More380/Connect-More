import os


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = {
    "classic": os.path.join(ROOT, "classic.txt"),
    "powerup": os.path.join(ROOT, "powerup.txt"),
}


def _read_entries(ruleset):
    path = FILES.get(ruleset)
    if path is None:
        return []

    try:
        with open(path, "r", encoding="utf-8") as file:
            content = file.read().replace("\\n", "\n")
    except FileNotFoundError:
        return []
    except (OSError, UnicodeError):
        return None

    totals = {}
    display_names = {}
    for line in content.splitlines():
        parts = line.strip().rsplit(",", 1)
        if len(parts) != 2:
            continue
        name, wins = parts
        try:
            wins = int(wins)
        except ValueError:
            continue
        if name and wins > 0:
            key = name.casefold()
            totals[key] = totals.get(key, 0) + wins
            display_names.setdefault(key, name)

    entries = [(display_names[key], wins) for key, wins in totals.items()]
    entries.sort(key=lambda entry: (-entry[1], entry[0].casefold()))
    return entries


def load_leaderboard(ruleset):
    return (_read_entries(ruleset) or [])[:10]


def record_win(ruleset, name):
    path = FILES.get(ruleset)
    if path is None or not isinstance(name, str):
        return False

    name = name.strip()
    if not name or len(name) > 3 or not name.isascii() or not name.isalnum():
        return False

    entries = _read_entries(ruleset)
    if entries is None:
        return False
    updated = False
    for index, (saved_name, wins) in enumerate(entries):
        if saved_name.casefold() == name.casefold():
            entries[index] = (saved_name, wins + 1)
            updated = True
            break
    if not updated:
        entries.append((name, 1))

    entries.sort(key=lambda entry: (-entry[1], entry[0].casefold()))
    try:
        with open(path, "w", encoding="utf-8", newline="\n") as file:
            for saved_name, wins in entries:
                file.write(f"{saved_name},{wins}\n")
    except OSError:
        return False
    return True
