"""Guards against calling the i18n helper t() where a local `t` (usually `const t = e.target`)
shadows it. That throws "t is not a function" and the button silently does nothing."""
import re
import unittest
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / "ui" / "web"
LOCAL_T = re.compile(r"\b(const|let|var)\s+t\s*=")
CALL_T = re.compile(r'(?<![\w.$])t\(["`\']')


def find_shadowed_calls(source: str):
    lines = source.split("\n")
    hits = []
    for i, line in enumerate(lines):
        if not LOCAL_T.search(line):
            continue
        depth = 0
        for j in range(i, len(lines)):
            depth += lines[j].count("{") - lines[j].count("}")
            if j > i and depth < 0:
                break  # left the block that declared `t`
            if j > i and CALL_T.search(lines[j]):
                hits.append((j + 1, lines[j].strip()[:100]))
    return hits


class TestI18nShadowing(unittest.TestCase):
    def test_detector_catches_the_bug(self):
        src = 'function x(e) {\n  const t = e.target;\n  alert(t("k", "v"));\n}\nfoo(t("ok", "fine"));\n'
        self.assertEqual([h[0] for h in find_shadowed_calls(src)], [3])

    def test_no_shadowed_t_calls_in_frontend(self):
        problems = []
        for f in sorted(WEB.glob("*.js")):
            for line_no, text in find_shadowed_calls(f.read_text(encoding="utf-8")):
                problems.append(f"{f.name}:{line_no}: {text}")
        self.assertEqual(problems, [], "use window.t(...) where `t` is a local variable:\n" + "\n".join(problems))


if __name__ == "__main__":
    unittest.main()
