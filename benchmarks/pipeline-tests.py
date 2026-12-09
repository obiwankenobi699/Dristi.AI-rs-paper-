#!/usr/bin/env python3
"""Execute pinned ingestion/storage/cache contracts in a temporary directory.
No provider requests or production data. The encoder is a deterministic test double.
Usage: python pipeline-tests.py --repo /path/to/Nazar-AI --output results.json
"""
import argparse
import base64
import hashlib
import importlib.metadata
import io
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import types
import uuid

COMMIT = 'c508ad9dc9d49997286293a27ac3cb1b7ea41cb4'
FILES = ['routers/embed.py', 'routers/search.py', 'models/embed.py',
         'models/search.py', 'services/dedup_service.py', 'services/qdrant_service.py']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    output = Path(args.output).resolve()
    repo = Path(args.repo).resolve()
    report = {'commit': COMMIT, 'python': platform.python_version(),
              'boundary': 'Actual pinned routers, SSIM, local Qdrant and cache; deterministic encoder; no HTTP server or remote model',
              'dependencies': {p: importlib.metadata.version(p) for p in
                               ['numpy', 'Pillow', 'scikit-image', 'qdrant-client', 'fastapi', 'pydantic']},
              'source_sha256': {}, 'tests': []}
    original = Path.cwd()
    with tempfile.TemporaryDirectory(prefix='drishti-contracts-') as tmp:
        root = Path(tmp)
        for filename in FILES:
            data = subprocess.check_output(['git', '-C', str(repo), 'show', f'{COMMIT}:scripts/{filename}'])
            target = root / filename
            target.parent.mkdir(exist_ok=True)
            target.write_bytes(data)
            report['source_sha256'][filename] = hashlib.sha256(data).hexdigest()
        os.chdir(root)
        sys.path.insert(0, str(root))
        from PIL import Image
        from skimage.metrics import structural_similarity
        vector = [1.0] + [0.0] * 1023
        calls = {'image': 0, 'text': 0}
        stub = types.ModuleType('services.jinaai_service')
        def embed_and_thumb(value):
            calls['image'] += 1
            raw = base64.b64decode(value)
            return vector, raw, hashlib.sha256(raw).hexdigest()
        def embed_text(value):
            calls['text'] += 1
            return vector
        stub.embed_and_thumb = embed_and_thumb
        stub.embed_text = embed_text
        stub.embed_image = lambda value: vector
        stub.expand_query = lambda value: value
        sys.modules['services.jinaai_service'] = stub
        from routers import embed, search
        from models.embed import EmbedReq
        from models.search import SearchReq
        from services import dedup_service as dedup, qdrant_service as qdrant
        # Explicitly simulate optional review being unavailable, without network.
        search._gpt_rerank = lambda query, candidates: candidates
        buf = io.BytesIO()
        Image.new('RGB', (320, 180), (80, 100, 120)).save(buf, format='JPEG')
        frame = base64.b64encode(buf.getvalue()).decode()
        req = EmbedReq(imageBase64=frame, timestamp='00:00:00', cameraId='fixture')
        first = embed.embed_frame(req)
        assert first['stored'] and qdrant.count() == 1
        pixels = dedup.FrameDedup._b64_to_np(frame)
        similarity = float(structural_similarity(pixels, pixels))
        duplicate = embed.embed_frame(req)
        assert similarity > .95 and not duplicate['stored'] and qdrant.count() == 1
        report['tests'].append({'name': 'duplicate_skipped_ssim_gt_095', 'status': 'PASS', 'ssim': similarity, 'points_after': 1, 'encoder_calls': calls['image']})
        forced = embed.embed_frame(req.model_copy(update={'force': True}))
        assert forced['stored'] and qdrant.count() == 2
        report['tests'].append({'name': 'force_bypasses_ssim', 'status': 'PASS', 'points_after': 2})
        query = SearchReq(query='person walking', topK=5)
        cold = search.search(query)
        oldkey = search._ck(query)
        before = calls['text']
        warm = search.search(query)
        assert cold == warm and calls['text'] == before
        embed.embed_frame(req.model_copy(update={'force': True}))
        newkey = search._ck(query)
        assert oldkey != newkey and search._cache_get(newkey) is None
        refreshed = search.search(query)
        assert calls['text'] == before + 1 and refreshed['total_searched'] == 3
        report['tests'].append({'name': 'ingest_invalidates_cache_key', 'status': 'PASS', 'warm_skips_encoding': True, 'next_query_reencodes': True, 'old_entry_physically_retained': search._cache_get(oldkey) is not None})
        qdrant.reset()
        ids = [str(uuid.UUID(int=i + 1)) for i in range(2001)]
        for i, point_id in enumerate(ids):
            qdrant.upsert(point_id, vector, 'fixture', {'created_at': i, 'thumb': point_id})
        oldest = root / '.thumbnails' / f'{ids[0]}.jpg'
        oldest.write_bytes(buf.getvalue())
        assert qdrant.count() == 2001
        qdrant.prune()
        assert qdrant.count() == 2000 and not oldest.exists()
        assert not qdrant._ensure_client().retrieve(qdrant.COLLECTION_NAME, ids=[ids[0]])
        assert qdrant._ensure_client().retrieve(qdrant.COLLECTION_NAME, ids=[ids[-1]])
        report['tests'].append({'name': 'prune_at_2000', 'status': 'PASS', 'before': 2001, 'after': 2000, 'oldest_point_and_thumbnail_removed': True, 'newest_retained': True})
        qdrant._ensure_client().close()
        os.chdir(original)
    output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'tests': report['tests'], 'output': str(output)}, indent=2))


if __name__ == '__main__':
    main()
