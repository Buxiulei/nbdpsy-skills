"""按实际技能目录核对插件、安装器和入口指向的本地文档。"""
import json
import re
import shlex
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
ENTRIES = sorted(ROOT.glob("nbdpsy-*/SKILL.md"))


@pytest.mark.parametrize("manifest", [".claude-plugin/plugin.json", "install.sh", "install.ps1"])
def test_skill_registration(manifest):
    text = (ROOT / manifest).read_text(encoding="utf-8-sig")
    expected = [entry.parent.name for entry in ENTRIES]
    if manifest.endswith(".json"):
        registered = json.loads(text)["skills"]
        expected = [f"./{name}" for name in expected]
    else:
        # 只看安装数组，注释和旧版清理名单不算注册。
        array = re.search(r"(?m)^\s*(?:SKILLS\s*=\s*|\$Skills\s*=\s*@)\(([^)]*)\)", text)
        assert array, f"{manifest} 缺少技能数组"
        registered = shlex.split(array[1].replace(",", " "), comments=True)
    assert Counter(registered) == Counter(expected)


def _markdown_links(body):
    fence = None
    for line in body.splitlines():
        if fence:
            if re.fullmatch(fence + fence[0] + "*", line.strip()):
                fence = None
            continue
        if line.startswith(("    ", "\t")):
            continue
        if opening := re.match(r"^ *(`{3,}|~{3,})", line):
            fence = opening[1]
            continue
        line = re.sub(r"(`+).*?\1", "", line)
        for href in re.findall(r"\[[^\]]*\]\((<[^>]+>|[^)\s]+)(?:\s+[^)]*)?\)", line):
            url = urlsplit(href.strip("<>"))
            path = unquote(url.path)
            if url.scheme or url.netloc or path.startswith(("/", "~")):
                continue
            if path.endswith(".md") and not re.search(r"[{}<>$*]", path):
                yield path


@pytest.mark.parametrize("entry", ENTRIES, ids=[entry.parent.name for entry in ENTRIES])
def test_skill_entries(entry):
    text = entry.read_text(encoding="utf-8-sig")
    assert text.startswith("---\n")
    header, separator, body = text[4:].partition("\n---\n")
    assert separator, "缺少 frontmatter 结束标记"
    metadata = yaml.safe_load(header)
    assert metadata["name"] == entry.parent.name
    description = metadata.get("description")
    assert isinstance(description, str) and description.strip(), "description 须为非空字符串"
    missing = {path for path in _markdown_links(body) if not (entry.parent / path).is_file()}
    assert not missing, f"{entry.parent.name} 的入口链接失效 {sorted(missing)}"
