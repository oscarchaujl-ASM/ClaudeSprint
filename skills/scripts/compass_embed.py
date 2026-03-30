#!/usr/bin/env python3
"""
compass_embed.py — Generate embeddings from a CSV text column
=============================================================
Reads a CSV, embeds a text column via compass-embedding-v4,
writes output as: (a) NPY array + ID list CSV, or (b) enriched CSV with vector column.

Usage:
    python3 skills/scripts/compass_embed.py \
        --input  data/stations.csv \
        --col    station_name \
        [--id-col  station_id]         # column to use as row identifier
        [--model   compass-embedding-v4]
        [--dims    512]                # recommended: 512
        [--type    document]           # 'query' or 'document'
        [--instruction "Retrieve relevant passages for the given query"]
        [--out-npy  data/embeddings.npy]    # numpy array (N x dims)
        [--out-ids  data/embed_ids.csv]     # matching ID list
        [--out-csv  data/enriched.csv]      # OR: full CSV with vector column (small datasets only)
        [--batch-size 64]
        [--limit 1000]
"""

import argparse, os, sys, csv, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from dotenv import dotenv_values
from openai import OpenAI

ENV_FILE = os.path.join(os.path.dirname(__file__), '..', '..', '.compass.env')
BASE_URL  = 'https://compass.llm.shopee.io/compass-api/v1'

def main():
    p = argparse.ArgumentParser(description='CompassLLM text embeddings')
    p.add_argument('--input',       required=True)
    p.add_argument('--col',         required=True, help='Text column to embed')
    p.add_argument('--id-col',      default=None,  help='ID column for output mapping')
    p.add_argument('--model',       default='compass-embedding-v4')
    p.add_argument('--dims',        type=int, default=512)
    p.add_argument('--type',        default='document', choices=['query', 'document'])
    p.add_argument('--instruction', default=None)
    p.add_argument('--out-npy',     default=None, help='Output .npy file for vectors')
    p.add_argument('--out-ids',     default=None, help='Output CSV for ID mapping')
    p.add_argument('--out-csv',     default=None, help='Output enriched CSV with vector col')
    p.add_argument('--batch-size',  type=int, default=64)
    p.add_argument('--limit',       type=int, default=None)
    args = p.parse_args()

    if not args.out_npy and not args.out_csv:
        print('ERROR: specify --out-npy or --out-csv', file=sys.stderr)
        sys.exit(2)

    creds = dotenv_values(ENV_FILE)
    api_key = creds.get('COMPASS_API_KEY', '')
    if not api_key:
        print('ERROR: COMPASS_API_KEY not found in .compass.env', file=sys.stderr)
        sys.exit(2)

    client = OpenAI(api_key=api_key, base_url=BASE_URL)

    with open(args.input, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        fieldnames = reader.fieldnames or []

    if args.limit:
        rows = rows[:args.limit]

    texts = [row.get(args.col, '') for row in rows]
    ids   = [row.get(args.id_col, str(i)) for i, row in enumerate(rows)] if args.id_col else list(range(len(rows)))

    extra = {'text_type': args.type}
    if args.instruction:
        extra['instruction'] = args.instruction

    all_vectors = []
    bs = args.batch_size
    total_batches = (len(texts) + bs - 1) // bs
    print(f'[compass_embed] {len(texts)} texts → {total_batches} batches (dim={args.dims})', file=sys.stderr)

    for i in range(0, len(texts), bs):
        batch = texts[i:i+bs]
        resp = client.embeddings.create(
            model=args.model,
            input=batch,
            dimensions=args.dims,
            extra_body=extra,
        )
        all_vectors.extend([d.embedding for d in resp.data])
        print(f'  batch {i//bs + 1}/{total_batches} done', file=sys.stderr)

    if args.out_npy:
        import numpy as np
        arr = np.array(all_vectors, dtype='float32')
        np.save(args.out_npy, arr)
        print(f'[compass_embed] Vectors saved: {args.out_npy} shape={arr.shape}', file=sys.stderr)
        if args.out_ids:
            with open(args.out_ids, 'w', newline='') as f:
                w = csv.writer(f)
                w.writerow(['idx', args.id_col or 'row_idx'])
                for i, id_ in enumerate(ids):
                    w.writerow([i, id_])
            print(f'[compass_embed] ID map saved: {args.out_ids}', file=sys.stderr)

    if args.out_csv:
        out_fields = list(fieldnames) + ['embedding']
        with open(args.out_csv, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=out_fields)
            writer.writeheader()
            for row, vec in zip(rows, all_vectors):
                row['embedding'] = json.dumps(vec)
                writer.writerow(row)
        print(f'[compass_embed] Enriched CSV saved: {args.out_csv}', file=sys.stderr)

if __name__ == '__main__':
    main()
