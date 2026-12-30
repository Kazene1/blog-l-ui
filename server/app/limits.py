"""进程内有界计数器。

被拦日志去重、阅读计数去重、IP 画像冷却都只需要「最近一小段时间」的数据。
用普通 dict/list 累加会在被扫描时无界增长，而且过期清理通常要全量遍历。
这里提供一个固定上限、带时间窗口的小结构：

* :class:`ExpiringSet` —— 每个 key 只保留一小段存在时间。

它按「最近最少使用」淘汰 key，并在访问时顺手清理过期 bucket；所有操作
都在同一把锁内完成，ASGI 线程池 / 多线程调用也不会破坏内部状态。时间使用
``time.monotonic()``，系统时钟回拨不会让记录永远不过期。
"""
from __future__ import annotations

import threading
import time
from collections import OrderedDict
from typing import Optional


class ExpiringSet:
    """固定容量的 TTL 集合。

    ``add`` 会刷新已有 key 的过期时间；``seen`` 只读取并顺手删除已经过期的
    key。key 上限同样按最近最少使用淘汰。
    """

    def __init__(self, ttl: float = 5.0, max_keys: int = 8192) -> None:
        self.ttl = max(0.1, float(ttl))
        self.max_keys = max(1, int(max_keys))
        self._items: "OrderedDict[str, float]" = OrderedDict()
        self._lock = threading.Lock()
        self._last_sweep = 0.0

    def _sweep_locked(self, now: float) -> None:
        for key in list(self._items.keys()):
            if self._items.get(key, now + 1.0) <= now:
                self._items.pop(key, None)
        self._last_sweep = now

    def _maybe_sweep_locked(self, now: float) -> None:
        if now - self._last_sweep >= max(30.0, self.ttl):
            self._sweep_locked(now)

    def seen(self, key: str, now: Optional[float] = None) -> bool:
        """key 是否存在且未过期（不改动过期时间）。"""
        current = time.monotonic() if now is None else float(now)
        key = str(key)
        with self._lock:
            expires = self._items.get(key)
            if expires is None:
                return False
            if expires <= current:
                self._items.pop(key, None)
                return False
            self._items.move_to_end(key)
            return True

    def add(self, key: str, ttl: Optional[float] = None,
            now: Optional[float] = None) -> None:
        current = time.monotonic() if now is None else float(now)
        span = self.ttl if ttl is None else max(0.1, float(ttl))
        key = str(key)
        with self._lock:
            self._maybe_sweep_locked(current)
            if key not in self._items:
                while len(self._items) >= self.max_keys:
                    self._items.popitem(last=False)
            self._items[key] = current + span
            self._items.move_to_end(key)

    def discard(self, key: str) -> None:
        with self._lock:
            self._items.pop(str(key), None)
