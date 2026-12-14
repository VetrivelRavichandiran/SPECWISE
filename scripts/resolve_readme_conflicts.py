"""Resolve the leftover merge-conflict markers in README.md.

Rules: conflict 1 keeps 'theirs' (badge header), conflict 2 keeps 'ours'
(detailed project tree), conflict 3 keeps both sides.
"""
from pathlib import Path

path = Path("README.md")
lines = path.read_text(encoding="utf-8").splitlines(keepends=True)

choices = ["theirs", "ours", "both"]
out = []
state = "normal"  # normal | ours | theirs
index = -1
for line in lines:
    stripped = line.rstrip("\r\n")
    if stripped.startswith("<<<<<<<"):
        if state != "normal":
            raise SystemExit("nested conflict marker")
        index += 1
        state = "ours"
        choice = choices[index] if index < len(choices) else "ours"
        if choice == "ours":
            state = "keep-ours"
        elif choice == "theirs":
            state = "skip-ours"
        else:
            state = "keep-ours"
        continue
    if stripped.startswith("=======") and state in ("keep-ours", "skip-ours"):
        if state == "keep-ours" and choices[index] == "both":
            state = "their-part"
        elif state == "keep-ours":
            state = "skip-theirs"
        else:
            state = "normal"
        continue
    if stripped.startswith(">>>>>>>"):
        state = "normal"
        continue

    if state == "normal":
        out.append(line)
    elif state == "keep-ours":
        out.append(line)
    elif state == "their-part":
        out.append(line)
    # skip-ours / skip-theirs: drop the line

text = "".join(out)
expected = ["theirs", "ours", "both"]
assert index + 1 == len(choices), f"found {index + 1} conflicts, expected {len(choices)}"
assert not any(m in text for m in ("<<<<<<<", ">>>>>>>")), "markers left"
assert "=======" not in text, "separator left"
assert text.count("```") % 2 == 0, "unbalanced code fences"
path.write_text(text, encoding="utf-8")
print("resolved", index + 1, "conflicts;", len(text.splitlines()), "lines left")
