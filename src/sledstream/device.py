# Copyright (c) 2025-2026 BlackShield LDA
# SPDX-License-Identifier: Apache-2.0
"""Finding the device, loading its key and connecting."""
from __future__ import annotations

import os
import stat
import sys

from pyshieldnet.client import device_id_from_instance
from pyshieldnet.errors import SncError

from .config import DeviceRef

PSK_ENV = "SHIELDNET_PSK_FILE"


class DeviceError(RuntimeError):
    pass


def wipe(buf):
    if buf is not None:
        buf[:] = bytes(len(buf))


def load_psk(path=None) -> bytearray:
    """The 32-byte PSK from `path` (or $SHIELDNET_PSK_FILE): 64 hex digits, whitespace
    allowed, or exactly 32 raw bytes. Returned as a bytearray for the caller to wipe; the
    key is never printed."""
    path = path or os.environ.get(PSK_ENV)
    if not path:
        raise DeviceError(f"no PSK: set psk_file in [device] or {PSK_ENV}")
    try:
        fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC)
    except OSError as e:
        raise DeviceError(f"{path}: {e.strerror}") from None
    raw = bytearray(200)
    psk = bytearray(32)
    try:
        if stat.S_IMODE(os.fstat(fd).st_mode) & 0o077:
            print(f"warning: {path} is readable by group or others", file=sys.stderr)
        n = 0
        with memoryview(raw) as view:
            while n < len(raw):
                k = os.readv(fd, [view[n:]])
                if k == 0:
                    break
                n += k
        if n == 32 and not all(c in b"0123456789abcdefABCDEF \t\r\n" for c in raw[:32]):
            psk[:] = raw[:32]
            return psk
        digits = bytearray(c for c in raw[:n] if c not in b" \t\r\n")
        try:
            if len(digits) != 64:
                raise ValueError
            for i in range(32):
                psk[i] = int(digits[2 * i:2 * i + 2], 16)
        except ValueError:
            wipe(psk)
            raise DeviceError(f"{path}: want 64 hex digits or 32 raw bytes") from None
        finally:
            wipe(digits)
        return psk
    finally:
        wipe(raw)
        os.close(fd)


def discover(ctx, services, timeout_ms=3000):
    seen, out = set(), []
    for f in ctx.discover_services(list(services), timeout_ms):
        key = (f.instance, f.addr, f.port)
        if key not in seen:
            seen.add(key)
            out.append(f)
    return out


def resolve(ctx, ref: DeviceRef, timeout_ms=3000):
    """(address, port, device_id, label) of the configured device, browsing mDNS when the
    address or the device_id is not given."""
    did = ref.device_id
    if did is None and ref.instance:
        try:
            did = device_id_from_instance(ref.instance)
        except SncError:
            raise DeviceError(f"instance {ref.instance!r} is not a UUID; give device_id") from None
    if ref.address and did:
        return ref.address, ref.port, did, ref.label or ""
    found = discover(ctx, ref.services, timeout_ms)
    match = [f for f in found
             if (not ref.instance or f.instance.lower() == ref.instance.lower())
             and (not ref.label or f.label == ref.label)
             and (not ref.address or f.addr == ref.address)]
    if not match:
        what = ref.instance or ref.label or ref.address or "any device"
        raise DeviceError(f"{what} not found on the network ({len(found)} device(s) seen; "
                          "try 'sled-stream discover')")
    if len(match) > 1 and len({f.instance for f in match}) > 1:
        names = ", ".join(f"{f.label or '?'} ({f.instance})" for f in match)
        raise DeviceError(f"several devices match: {names}; set instance or label in [device]")
    f = match[0]
    if did is None:
        try:
            did = device_id_from_instance(f.instance)
        except SncError:
            raise DeviceError(f"{f.instance!r} is not a UUID instance; give device_id") from None
    return f.addr, f.port, did, f.label
