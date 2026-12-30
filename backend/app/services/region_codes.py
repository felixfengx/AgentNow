"""把用户提到的省市区名称映射成运单接口需要的 6 位行政区划代码。"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent / "data" / "pca_code.json"
CODE_PATTERN = re.compile(r"^\d{2,6}$")
SKIP_NAMES = {
    "市辖区",
    "县",
    "省直辖县级行政区划",
    "自治区直辖县级行政区划",
}
SHORT_SUFFIXES = (
    "特别行政区",
    "维吾尔自治区",
    "壮族自治区",
    "回族自治区",
    "自治区",
    "自治州",
    "地区",
    "盟",
    "省",
    "市",
    "区",
    "县",
)


@dataclass(frozen=True)
class RegionEntry:
    code: str
    name: str
    aliases: tuple[str, ...]
    level: int


def pad_region_code(code: str) -> str:
    digits = code.strip()
    if len(digits) == 2:
        return f"{digits}0000"
    if len(digits) == 4:
        return f"{digits}00"
    return digits


def _short_name(name: str) -> str:
    value = name.strip()
    for suffix in SHORT_SUFFIXES:
        if value.endswith(suffix) and len(value) > len(suffix):
            return value[: -len(suffix)]
    return value


def _aliases(name: str) -> tuple[str, ...]:
    names = [name]
    short = _short_name(name)
    if short and short != name:
        names.append(short)
    return tuple(dict.fromkeys(item for item in names if item and item not in SKIP_NAMES))


def _walk(nodes: list[dict[str, object]], level: int, out: list[RegionEntry]) -> None:
    for node in nodes:
        name = str(node.get("name") or "").strip()
        code = pad_region_code(str(node.get("code") or ""))
        if name and code and name not in SKIP_NAMES:
            out.append(RegionEntry(code=code, name=name, aliases=_aliases(name), level=level))
        children = node.get("children")
        if isinstance(children, list):
            _walk(children, level + 1, out)


@lru_cache
def _entries() -> tuple[RegionEntry, ...]:
    payload = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    if not isinstance(payload, list):
        return ()
    entries: list[RegionEntry] = []
    _walk(payload, 1, entries)
    return tuple(entries)


@lru_cache
def _alias_index() -> tuple[tuple[str, RegionEntry], ...]:
    pairs: list[tuple[str, RegionEntry]] = []
    for entry in _entries():
        for alias in entry.aliases:
            pairs.append((alias, entry))
    pairs.sort(key=lambda item: (-len(item[0]), item[1].level, item[1].code))
    return tuple(pairs)


def looks_like_region_code(value: str) -> bool:
    return bool(CODE_PATTERN.fullmatch(value.strip()))


def resolve_region_code(text: str) -> str | None:
    """从地名或区划代码中解析 6 位行政区划代码；无法唯一确定时返回 None。"""
    raw = (text or "").strip()
    if not raw:
        return None
    if looks_like_region_code(raw):
        padded = pad_region_code(raw)
        return padded if len(padded) == 6 else None

    longest = 0
    best: list[RegionEntry] = []
    for alias, entry in _alias_index():
        if alias not in raw:
            continue
        if len(alias) > longest:
            longest = len(alias)
            best = [entry]
        elif len(alias) == longest and entry.code not in {item.code for item in best}:
            best.append(entry)
    if not best:
        return None
    if len(best) == 1:
        return best[0].code
    cities = [item for item in best if item.level == 2]
    if len(cities) == 1:
        return cities[0].code
    return None
