"""Create and independently replay installer patches, preserving published bytes."""
from hashlib import sha256
from pathlib import Path
from struct import Struct, unpack_from

FOOTER = Struct("<QIQ8s")
HEADER = Struct("<8sQI")
LITERAL = Struct("<BQ")
COPY = Struct("<BQQ")
LIMIT = 512 * 1024 * 1024


def payload_end(data):
    end = len(data)
    pe, = unpack_from("<I", data, 60)
    offset, size = unpack_from("<II", data, pe + 24 + 112 + 4 * 8)
    signed = size >= 8 and offset % 8 == 0 and offset + size == end
    for padding in range(8 if signed else 1):
        stop = (offset if signed else end) - padding
        if data[stop - 8:stop] == b"LSPKG001":
            return stop
    raise ValueError("Missing installer footer")


def records(data):
    end = payload_end(data)
    cursor, count, _, magic = FOOTER.unpack_from(data, end - FOOTER.size)
    if magic != b"LSPKG001" or not 0 < cursor < end - FOOTER.size or not 0 < count < 8190:
        raise ValueError("Invalid installer footer")
    ranges = [(0, cursor)]
    for _ in range(count):
        start = cursor
        name_bytes, = unpack_from("<I", data, cursor)
        if not 0 < name_bytes <= 65536 or name_bytes % 2:
            raise ValueError("Invalid installer entry name")
        cursor += 4 + name_bytes
        _, packed = unpack_from("<QQ", data, cursor)
        cursor += 16 + packed
        if cursor > end - FOOTER.size:
            raise ValueError("Invalid installer entry size")
        ranges.append((start, cursor))
    if cursor != end - FOOTER.size:
        raise ValueError("Incomplete installer payload")
    return [*ranges, (cursor, len(data))]


def replay_digest(base, patch):
    magic, expected, count = HEADER.unpack_from(patch)
    if magic != b"LSPATCH1" or not 0 < expected <= LIMIT or not 0 < count <= 8192:
        raise ValueError("Invalid patch header")
    digest = sha256()
    cursor = HEADER.size
    for _ in range(count):
        kind, length = LITERAL.unpack_from(patch, cursor)
        if not 0 < length <= expected:
            raise ValueError("Invalid patch operation length")
        if kind == 0:
            _, _, offset = COPY.unpack_from(patch, cursor)
            cursor += COPY.size
            piece = base[offset:offset + length]
        elif kind == 1:
            cursor += LITERAL.size
            piece = patch[cursor:cursor + length]
            cursor += length
        else:
            raise ValueError("Unknown patch operation")
        if len(piece) != length:
            raise ValueError("Truncated patch operation")
        digest.update(piece)
        expected -= length
    if expected or cursor != len(patch):
        raise ValueError("Incomplete patch")
    return digest.hexdigest()


def make_patch(base_path: Path, target_path: Path, artifact: Path):
    if any(not 1 <= path.stat().st_size <= LIMIT for path in (base_path, target_path)):
        raise ValueError("Installer outside supported size range")
    base = memoryview(base_path.read_bytes())
    target = memoryview(target_path.read_bytes())
    reusable = {sha256(base[start:end]).digest(): start for start, end in records(base)}
    entries = records(target)
    with artifact.open("wb") as output:
        output.write(HEADER.pack(b"LSPATCH1", len(target), len(entries)))
        for start, end in entries:
            block = target[start:end]
            length = end - start
            offset = reusable.get(sha256(block).digest())
            if offset is None:
                output.write(LITERAL.pack(1, length))
                output.write(block)
            else:
                output.write(COPY.pack(0, length, offset))
    if artifact.stat().st_size >= target_path.stat().st_size:
        artifact.unlink()
        return None
    patch = memoryview(artifact.read_bytes())
    if replay_digest(base, patch) != sha256(target).hexdigest():
        raise ValueError("Patch did not reconstruct the target installer")
    return {"sha256": sha256(patch).hexdigest(), "size": len(patch),
            "base_sha256": sha256(base).hexdigest(), "base_size": len(base)}
