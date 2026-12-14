"""Losslessly compress the two bundled Blender PLYs for the web viewer."""

import gzip
import re
import struct


def pack_go2(path):
    # This layout is specific to the bundled assets. Uploaded GLBs and PLYs
    # keep their original loaders. Keep the source PLY available as a fallback.
    header, body = path.read_bytes().split(b"end_header\n", 1)
    header += b"end_header\n"
    fields = re.findall(rb"^property (.+)$", header, re.MULTILINE)
    if not header.startswith(b"ply\nformat binary_little_endian 1.0\n") or fields[:11] != [
        b"float x",
        b"float y",
        b"float z",
        b"float nx",
        b"float ny",
        b"float nz",
        b"uchar red",
        b"uchar green",
        b"uchar blue",
        b"uchar alpha",
        b"list uchar uint vertex_indices",
    ]:
        raise ValueError(f"Unexpected Go2 vertex layout in {path}")
    vertices = int(re.search(rb"element vertex (\d+)", header)[1])
    faces = int(re.search(rb"element face (\d+)", header)[1])
    vertex_end = vertices * 28
    face_end = vertex_end + faces * 13
    if body[vertex_end:face_end:13] != b"\x03" * faces:
        raise ValueError(f"Expected triangular Go2 mesh in {path}")

    # Group like bytes of successive records, then store unsigned byte
    # differences. Preserve the PLY header and any trailing edges verbatim.
    packed = bytearray(struct.pack("<III", len(header), vertices, faces) + header)
    for rows, stride in ((body[:vertex_end], 28), (body[vertex_end:face_end], 13)):
        for i in range(stride):
            column = rows[i::stride]
            packed.append(column[0])
            packed.extend((b - a) & 255 for a, b in zip(column, column[1:]))
    packed.extend(body[face_end:])
    path.with_suffix(".bin").write_bytes(gzip.compress(packed, compresslevel=9, mtime=0))

    # Preserve the original camera framing without fetching the hidden guard.
    points = struct.iter_unpack("<fff16x", body[:vertex_end])
    return max(point[1] for point in points)
