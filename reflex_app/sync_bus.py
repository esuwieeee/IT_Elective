"""Process-wide change tokens for live Admin / User sync.

Checkout, inventory CRUD, and order writes bump these counters so every
browser session can detect updates without relying only on file mtime or
in-memory caches. Works for all clients sharing this app process; file /
Supabase remain the source of truth across restarts.
"""

from __future__ import annotations

import itertools
import threading

_lock = threading.Lock()
_inventory_rev = itertools.count(1)
_orders_rev = itertools.count(1)
_carts_rev = itertools.count(1)

_inventory_current = 0
_orders_current = 0
_carts_current = 0


def bump_inventory() -> int:
    global _inventory_current
    with _lock:
        _inventory_current = next(_inventory_rev)
        return _inventory_current


def bump_orders() -> int:
    global _orders_current
    with _lock:
        _orders_current = next(_orders_rev)
        return _orders_current


def bump_carts() -> int:
    global _carts_current
    with _lock:
        _carts_current = next(_carts_rev)
        return _carts_current


def inventory_revision() -> int:
    with _lock:
        return _inventory_current


def orders_revision() -> int:
    with _lock:
        return _orders_current


def carts_revision() -> int:
    with _lock:
        return _carts_current


def snapshot() -> tuple[int, int, int]:
    with _lock:
        return _inventory_current, _orders_current, _carts_current
