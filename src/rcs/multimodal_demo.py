"""Local synthetic-only Bronze/Silver/Gold demonstration. No external input or network."""
import argparse
import csv
import hashlib
import io
import json
import math
import os
import sqlite3
import struct
import tempfile
import time
import wave
import zlib
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def fixtures():
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data) & 0xffffffff)
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 2, 2, 8, 0, 0, 0, 0))
    png += chunk(b'IDAT', zlib.compress(b'\x00\x00\xff\x00\xff\x00')) + chunk(b'IEND', b'')
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as audio:
        audio.setparams((1, 2, 8000, 0, 'NONE', 'not compressed'))
        audio.writeframes(b''.join(struct.pack('<h', int(1000 * math.sin(2 * math.pi * 440 * i / 8000))) for i in range(800)))
    return {'series': b'tick,value\n0,10\n1,12\n2,11\n', 'audio': buf.getvalue(), 'image': png, 'text': b'SYNTHETIC: inspection example; no patient data.\n'}


def features(kind, data):
    if kind == 'series':
        rows = list(csv.DictReader(io.StringIO(data.decode('ascii'))))
        ticks = [int(r['tick']) for r in rows]
        values = [float(r['value']) for r in rows]
        if not values or ticks != sorted(set(ticks)) or not all(math.isfinite(v) for v in values):
            raise ValueError('invalid series')
        return {'samples': len(values), 'mean': sum(values) / len(values), 'min': min(values), 'max': max(values)}
    if kind == 'audio':
        with wave.open(io.BytesIO(data), 'rb') as audio:
            rate, n = audio.getframerate(), audio.getnframes()
            samples = struct.unpack('<' + 'h' * n, audio.readframes(n))
        return {'sample_rate_hz': rate, 'duration_s': n / rate, 'rms': math.sqrt(sum(x*x for x in samples)/n)}
    if kind == 'image':
        w, h = struct.unpack('>II', data[16:24])
        return {'width_px': w, 'height_px': h}
    if kind == 'text':
        return {'characters': len(data.decode('utf-8')), 'lines': len(data.splitlines())}
    raise ValueError('unsupported modality')


def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(data)
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def json_write(path, data):
    atomic_write(path, (json.dumps(data, sort_keys=True, indent=2) + '\n').encode())


def ingest(root, kind, payload):
    """Only exact original fixtures: refusal before writing any raw bytes."""
    root = Path(root)
    allowed = fixtures()
    if kind not in allowed or payload != allowed[kind]:
        raise ValueError('outside approved synthetic fixture set')
    sha = digest(payload)
    bronze = root / 'bronze' / sha
    silver = root / 'silver' / (sha + '.json')
    record = {'schema_version': 1, 'source': 'rcs-original-synthetic-v1', 'scope': 'academic-only', 'equipment': 'SIM-001', 'modality': kind, 'sha256': sha, 'bytes': len(payload), 'features': features(kind, payload)}
    if bronze.exists() and digest(bronze.read_bytes()) != sha:
        raise ValueError('bronze integrity failure')
    if silver.exists() and json.loads(silver.read_text()) != record:
        raise ValueError('silver integrity failure')
    if not bronze.exists():
        atomic_write(bronze, payload)
    if not silver.exists():
        json_write(silver, record)
    return record


def run(root):
    root = Path(root)
    records = [ingest(root, k, v) for k, v in fixtures().items()]
    result = {'schema_version': 1, 'scope': 'synthetic-only', 'equipment': 'SIM-001', 'modalities': {r['modality']: r['features'] for r in records}, 'objects': len(records), 'total_bytes': sum(r['bytes'] for r in records), 'source_sha256': sorted(r['sha256'] for r in records), 'clinical_status': 'ND', 'model_inference': False}
    json_write(root / 'gold' / 'summary.json', result)
    return result


def benchmark(root, repetitions=30):
    """Small local comparison, no cloud or production claims."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    batch = [p for p in fixtures().values() for _ in range(repetitions)]
    report = {'scope': 'synthetic local file vs SQLite BLOB; no PostgreSQL/cloud', 'objects_per_trial': len(batch), 'payload_bytes': sum(map(len, batch)), 'trials': [], 'limits': 'SQLite one transaction; files buffered writes, no fsync; no concurrency, indexes, backups or durability equivalence; not a production benchmark'}
    for _ in range(3):
        with tempfile.TemporaryDirectory(dir=root) as td:
            path = Path(td)
            start = time.perf_counter()
            for i, payload in enumerate(batch):
                (path / str(i)).write_bytes(payload)
            file_write = time.perf_counter() - start
            start = time.perf_counter()
            assert [digest((path / str(i)).read_bytes()) for i in range(len(batch))] == [digest(p) for p in batch]
            file_read = time.perf_counter() - start
            db = sqlite3.connect(path / 'objects.db')
            try:
                db.execute('CREATE TABLE objects(id INTEGER PRIMARY KEY, payload BLOB)')
                start = time.perf_counter()
                with db:
                    db.executemany('INSERT INTO objects VALUES (?,?)', enumerate(batch))
                sql_write = time.perf_counter() - start
                start = time.perf_counter()
                assert [digest(row[0]) for row in db.execute('SELECT payload FROM objects ORDER BY id')] == [digest(p) for p in batch]
                sql_read = time.perf_counter() - start
            finally:
                db.close()
            report['trials'].append({'file_write_ms': file_write*1000, 'file_read_verify_ms': file_read*1000, 'sqlite_write_ms': sql_write*1000, 'sqlite_read_verify_ms': sql_read*1000, 'sqlite_db_bytes': (path/'objects.db').stat().st_size})
    json_write(root / 'storage_benchmark.json', report)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.out), indent=2))
    print(json.dumps(benchmark(args.out), indent=2))
