#!/usr/bin/env python3
"""
Extract the compiled BuildConfig constants from an official NuvioTV APK.

Usage:
    python tools/extract-buildconfig.py <path/to/app.apk>

What it does / prints:
    - Iterates every classes*.dex entry inside the APK (via zipfile).
    - Parses the DEX header string/type/field/class-def tables, finds the
      class_def whose type descriptor is Lcom/nuvio/tv/BuildConfig; and
      prints every static field as "TYPE NAME = VALUE" (booleans as
      true/false, strings quoted), pairing the class_data static field
      list with the class_def's static_values_off encoded_array.
    - Fallback (if R8 inlined BuildConfig away): dumps every string from
      every dex string pool and pattern-matches known credential shapes
      (supabase.co URLs, JWTs, api URLs) so the values can still be read
      manually.

The values printed here are PUBLIC: they ship as compiled constants inside
every official APK. This script is the drift fix for re-harvesting them
when upstream rotates credentials.
"""

import re
import struct
import sys
import zipfile

BUILDCONFIG_DESCRIPTOR = "Lcom/nuvio/tv/BuildConfig;"


def uleb128(buf, off):
    """Decode a ULEB128 value -> (value, new_offset)."""
    result = 0
    shift = 0
    while True:
        b = buf[off]
        off += 1
        result |= (b & 0x7F) << shift
        shift += 7
        if not (b & 0x80):
            return result, off


class Dex:
    """Minimal read-only DEX parser: tables + encoded_value decoding."""

    def __init__(self, name, data):
        self.name = name
        self.data = data
        if data[:4] != b"dex\n":
            raise ValueError("%s: not a dex file (magic=%r)" % (name, data[:8]))
        hdr = struct.unpack_from("<32I", data, 0)
        self.string_ids_size, self.string_ids_off = hdr[14], hdr[15]
        self.type_ids_size, self.type_ids_off = hdr[16], hdr[17]
        self.field_ids_size, self.field_ids_off = hdr[20], hdr[21]
        self.class_defs_size, self.class_defs_off = hdr[24], hdr[25]

    # ---------------- header tables ----------------

    def string_at(self, idx):
        """string_data_off -> uleb128(utf16_size) + MUTF-8 bytes + NUL."""
        data_off = struct.unpack_from("<I", self.data, self.string_ids_off + 4 * idx)[0]
        _utf16_len, after = uleb128(self.data, data_off)
        end = after
        while self.data[end] != 0:
            end += 1
        return self.data[after:end].decode("utf-8", errors="replace")

    def type_name(self, idx):
        str_idx = struct.unpack_from("<I", self.data, self.type_ids_off + 4 * idx)[0]
        return self.string_at(str_idx)

    def field(self, idx):
        class_idx, type_idx, name_idx = struct.unpack_from(
            "<HHI", self.data, self.field_ids_off + 8 * idx
        )
        return self.type_name(class_idx), self.type_name(type_idx), self.string_at(name_idx)

    def class_def(self, idx):
        vals = struct.unpack_from("<8I", self.data, self.class_defs_off + 32 * idx)
        return {
            "class": self.type_name(vals[0]),
            "access_flags": vals[1],
            "class_data_off": vals[6],
            "static_values_off": vals[7],
        }

    # ---------------- class_data + encoded values ----------------

    def static_fields(self, cd):
        """class_data_item's static field list -> [(field_id, access_flags)]."""
        off = cd["class_data_off"]
        if off == 0:
            return []
        static_n, off = uleb128(self.data, off)
        instance_n, off = uleb128(self.data, off)
        direct_n, off = uleb128(self.data, off)
        virtual_n, off = uleb128(self.data, off)
        del instance_n, direct_n, virtual_n  # parsed past, not needed
        fields = []
        fid = 0
        for _ in range(static_n):
            diff, off = uleb128(self.data, off)
            access, off = uleb128(self.data, off)
            fid += diff
            fields.append((fid, access))
        return fields

    def static_values(self, cd):
        """static_values_off encoded_array -> list of python values."""
        off = cd["static_values_off"]
        if off == 0:
            return []
        n, off = uleb128(self.data, off)
        values = []
        for _ in range(n):
            v, off = self.encoded_value(off)
            values.append(v)
        return values

    def encoded_value(self, off):
        """Parse one encoded_value -> (python value, new_offset)."""
        b = self.data[off]
        off += 1
        vtype = b & 0x1F
        varg = b >> 5

        def signed(raw):
            v = int.from_bytes(raw, "little")
            bits = len(raw) * 8
            if v >= 1 << (bits - 1):
                v -= 1 << bits
            return v

        if vtype == 0x1E:  # VALUE_NULL
            return None, off
        if vtype == 0x1F:  # VALUE_BOOLEAN (value in varg, no payload)
            return bool(varg), off
        if vtype in (0x00, 0x02, 0x04, 0x06):  # BYTE, SHORT, INT, LONG
            raw = self.data[off:off + varg + 1]
            return signed(raw), off + varg + 1
        if vtype == 0x03:  # CHAR
            raw = self.data[off:off + varg + 1]
            return int.from_bytes(raw, "little"), off + varg + 1
        if vtype in (0x10, 0x11):  # FLOAT, DOUBLE (approximate: raw hex)
            raw = self.data[off:off + varg + 1]
            return raw.hex(), off + varg + 1
        if vtype in (0x17, 0x18):  # VALUE_STRING, VALUE_TYPE (uleb index)
            raw = self.data[off:off + varg + 1]
            idx = int.from_bytes(raw, "little")
            return (self.string_at(idx) if vtype == 0x17 else self.type_name(idx)), off + varg + 1
        if vtype in (0x19, 0x1A, 0x1B):  # FIELD, METHOD, ENUM (uleb index)
            raw = self.data[off:off + varg + 1]
            return "<idx %d>" % int.from_bytes(raw, "little"), off + varg + 1
        if vtype == 0x1C:  # ARRAY
            n, off = uleb128(self.data, off)
            items = []
            for _ in range(n):
                v, off = self.encoded_value(off)
                items.append(v)
            return items, off
        if vtype == 0x1D:  # ANNOTATION (type_idx uleb, size uleb, name/value pairs)
            tidx, off = uleb128(self.data, off)
            n, off = uleb128(self.data, off)
            _pairs = []
            for _ in range(n):
                _nidx, off = uleb128(self.data, off)
                v, off = self.encoded_value(off)
                _pairs.append(v)
            return "<annotation %s>" % self.type_name(tidx), off
        if vtype in (0x15, 0x16):  # METHOD_TYPE, METHOD_HANDLE
            return "<unsupported encoded_value 0x%02x>" % vtype, off
        raise ValueError("unknown encoded_value type 0x%02x" % vtype)


def fmt_value(decl_type, value):
    """Render a decoded value in Java source style."""
    if value is None:
        return "null"
    if decl_type == "Z":
        return "true" if value else "false"
    if decl_type in ("Ljava/lang/String;",):
        return '"%s"' % value
    if decl_type in ("C",):
        return "'%s'" % chr(value)
    return str(value)


def iter_dexes(apk_path):
    with zipfile.ZipFile(apk_path) as zf:
        names = [n for n in zf.namelist() if re.match(r"^classes\d*\.dex$", n)]
        names.sort(key=lambda n: (len(n), n))
        for name in names:
            yield Dex(name, zf.read(name))


def find_buildconfig(apk_path):
    for dex in iter_dexes(apk_path):
        for i in range(dex.class_defs_size):
            cd = dex.class_def(i)
            if cd["class"] == BUILDCONFIG_DESCRIPTOR:
                return dex, cd
            if cd["static_values_off"] or cd["class_data_off"]:
                pass  # scanning all class defs
    return None, None


def dump_buildconfig(dex, cd):
    fields = dex.static_fields(cd)
    values = dex.static_values(cd)
    print("BuildConfig class_def found in %s" % dex.name)
    print(
        "static fields declared: %d, static_values array elements: %d"
        % (len(fields), len(values))
    )
    print()
    for i, (fid, access) in enumerate(fields):
        _cls, decl_type, name = dex.field(fid)
        raw = values[i] if i < len(values) else None
        mods = []
        if access & 0x0008:
            mods.append("static")
        if access & 0x0010:
            mods.append("final")
        print("%-6s %-22s %-8s = %s" % (
            " ".join(mods) or "(field)", name, decl_type, fmt_value(decl_type, raw)
        ))
    if len(values) > len(fields):
        print("WARNING: more array values than fields (%d > %d)" % (len(values), len(fields)))


def fallback_dump_strings(apk_path):
    """R8 inlined BuildConfig away: dump candidate strings from every dex pool."""
    print("FALLBACK: BuildConfig class not found; dumping candidate strings.")
    patterns = [
        re.compile(r"^https://[A-Za-z0-9.-]+\.supabase\.co"),
        re.compile(r"^eyJ"),  # JWT prefix (anon key)
        re.compile(r"^https://api\.trakt\.tv/?$"),
        re.compile(r"^https://api\.themoviedb\.org"),
        re.compile(r"^https?://[A-Za-z0-9.-]*simkl"),
        re.compile(r"^https?://[A-Za-z0-9.-]*mdblist"),
        re.compile(r"^https://nuvio\.tv"),
        re.compile(r"^urn:ietf:wg:oauth"),
    ]
    seen = set()
    for dex in iter_dexes(apk_path):
        for idx in range(dex.string_ids_size):
            try:
                s = dex.string_at(idx)
            except Exception:
                continue
            if any(p.search(s) for p in patterns) and s not in seen:
                seen.add(s)
                print("  %-14s %r" % (dex.name, s))
    if not any("1.2.0-beta" in s for s in seen):
        print("WARNING: versionName string not among matches either.")


def main():
    if len(sys.argv) != 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    apk = sys.argv[1]
    dex, cd = find_buildconfig(apk)
    if cd is None:
        fallback_dump_strings(apk)
        return 1
    dump_buildconfig(dex, cd)
    return 0


if __name__ == "__main__":
    sys.exit(main())
