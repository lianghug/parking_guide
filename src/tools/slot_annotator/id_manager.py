"""车位编号管理器 — 每个字母前缀独立维护计数器。

供 tools/slot_annotator/annotator.py 和 desktop/widgets/slot_config.py 共用。
"""

from __future__ import annotations

import re


class IdManager:
    def __init__(self, default_prefix: str = "A"):
        self._counters: dict[str, int] = {}
        self._prefix: str = default_prefix.upper()
        self._default_prefix: str = default_prefix.upper()

    # ---- 取号 ----

    def next_id(self) -> str:
        """递增当前前缀计数器并返回编号，如 'A05'。"""
        p = self._prefix
        self._counters.setdefault(p, 0)
        self._counters[p] += 1
        return f"{p}{self._counters[p]:02d}"

    def peek_next(self, prefix: str | None = None) -> str:
        """仅预览下一个编号，不递增计数器。"""
        p = (prefix or self._prefix).upper()
        n = self._counters.get(p, 0) + 1
        return f"{p}{n:02d}"

    # ---- 撤销 ----

    def undo(self, slot_id: str):
        """撤销一个车位，将其前缀的计数器减一（不低于 0）。"""
        m = re.match(r"^([A-Za-z]+)", str(slot_id))
        if m:
            p = m.group(1).upper()
            if self._counters.get(p, 0) > 0:
                self._counters[p] -= 1

    # ---- 前缀切换 ----

    def switch_prefix(self, new_prefix: str) -> str:
        """切换到 new_prefix；返回新前缀的下一编号预览。"""
        self._prefix = new_prefix.upper()
        return self.peek_next()

    def current_prefix(self) -> str:
        """返回当前活跃前缀。"""
        return self._prefix

    def all_prefixes(self) -> list[str]:
        """返回已有前缀列表（大写、去重、排序）。"""
        seen: set[str] = set(self._counters.keys())
        seen.add(self._prefix)
        return sorted(seen)

    # ---- 查询 ----

    def stats(self) -> dict[str, int]:
        """返回各前缀已生成的车位数量。"""
        return dict(self._counters)

    def reset(self):
        """重置所有计数器至初始状态。"""
        self._counters.clear()
        self._prefix = self._default_prefix
