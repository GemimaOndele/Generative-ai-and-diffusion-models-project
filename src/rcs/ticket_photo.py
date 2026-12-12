"""Normalize small PNG attachments from the demo ticket composer."""
import base64
import struct
import zlib

PHOTO_BODY_LIMIT = 1_000_000
_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _chunk(kind, payload):
    return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", zlib.crc32(kind + payload))


def normalize_ticket_photo(encoded):
    """Keep only validated RGB/RGBA pixels, discarding all optional metadata."""
    if not isinstance(encoded, str):
        raise ValueError("invalid photo")
    data = base64.b64decode(encoded, validate=True)
    if not data.startswith(_SIGNATURE):
        raise ValueError("invalid PNG")
    header = None
    compressed = bytearray()
    position = len(_SIGNATURE)
    ended = False
    while position + 12 <= len(data):
        size, kind = struct.unpack_from(">I4s", data, position)
        end = position + 12 + size
        if end > len(data):
            raise ValueError("truncated PNG")
        payload = data[position + 8:end - 4]
        if zlib.crc32(kind + payload) != struct.unpack_from(">I", data, end - 4)[0]:
            raise ValueError("invalid PNG checksum")
        position = end
        if header is None:
            if kind != b"IHDR" or size != 13:
                raise ValueError("missing PNG header")
            header = payload
        elif kind == b"IDAT":
            compressed.extend(payload)
        elif kind == b"IEND" and size == 0:
            ended = position == len(data)
            break
        elif not kind[:1].islower():
            raise ValueError("unsupported PNG chunk")
    if not ended or not compressed:
        raise ValueError("incomplete PNG")
    width, height, depth, color, compression, filtering, interlace = struct.unpack(">IIBBBBB", header)
    if not (1 <= width <= 480 and 1 <= height <= 480 and depth == 8 and
            color in {2, 6} and (compression, filtering, interlace) == (0, 0, 0)):
        raise ValueError("unsupported PNG format")
    stride = 1 + width * (3 if color == 2 else 4)
    expected = stride * height
    decoder = zlib.decompressobj()
    try:
        pixels = decoder.decompress(compressed, expected + 1)
    except zlib.error as exc:
        raise ValueError("invalid PNG pixels") from exc
    if (len(pixels) != expected or not decoder.eof or decoder.unused_data or
            any(pixels[offset] > 4 for offset in range(0, expected, stride))):
        raise ValueError("invalid PNG pixels")
    return _SIGNATURE + _chunk(b"IHDR", header) + _chunk(b"IDAT", zlib.compress(pixels)) + _chunk(b"IEND", b"")
