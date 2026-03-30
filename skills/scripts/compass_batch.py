#!/usr/bin/env python3
"""
compass_batch.py — Bulk LLM inference over a CSV column
=========================================================
Reads a CSV, applies a prompt template to each row, calls CompassLLM
synchronously (thread-pooled), writes results back as a new CSV column.

Use this for: classification, translation, extraction, summarisation at scale.
For > 10K rows, prefer the async Batch API (compassllm-batch.md).

Usage:
    python3 skills/scripts/compass_batch.py \
        --input  data/parcels.csv \
        --col    driver_comment \
        --prompt "Classify sentiment (positive/negative/neutral):\n{value}" \
        --out-col sentiment \
        --out    data/parcels_scored.csv \
        [--system "Output only one word: positive, negative, or neutral."] \
        [--model  compass-max] \
        [--max-tokens 8] \
        [--workers 8] \
        [--limit 100]   # process only first N rows (for sampling)

Template variables in --prompt:
    {value}        → the cell value from --col
    {col}          → the column name
    {row_N}        → any other column in the row (e.g. {row_country})
"""

import argparse, os, sys, csv
from concurrent.futures import ThreadPoolExecutor, as_completed
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from dotenv import dotenv_values
from openai import OpenAI

ENV_FILE = os.path.join(os.path.dirname(__file__), '..', '..', '.compass.env')
BASE_URL  = 'https://compass.llm.shopee.io/compass-api/v1'

def call_compass(client, model, system, prompt_tpl, max_tokens, temperature, row, col):
    value = row.get(col, '')
    prompt = prompt_tpl.replace('{value}', value).replace('{col}', col)
    for k, v in row.items():
        prompt = prompt.replace(f'{{row_{k}}}', str(v))

    response = client.chat.completions.create(
        model=model,
        messages=[
            {'role': 'system', 'content': system},
            {'role': 'user',   'content': prompt},
        ],
        max_tokens=max_tokens,
        temperature=temperature,
    )
    retcode = response.model_extra.get('retcode', 0)
    if retcode not in (0, 20000):
        return f'[ERROR {retcode}]'
    return response.choices[0].message.content.strip()

def main():
    p = argparse.ArgumentParser(description='CompassLLM bulk CSV inference')
    p.add_argument('--input',      required=True)
    p.add_argument('--col',        required=True,  help='Column to process')
    p.add_argument('--prompt',     required=True,  help='Prompt template (use {value})')
    p.add_argument('--out-col',    default='llm_output', help='Output column name')
    p.add_argument('--out',        required=True,  help='Output CSV path')
    p.add_argument('--system',     default='You are a helpful assistant.')
    p.add_argument('--model',      default='compass-max')
    p.add_argument('--max-tokens', type=int, default=64)
    p.add_argument('--temperature',type=float, default=0.1)
    p.add_argument('--workers',    type=int, default=8)
    p.add_argument('--limit',      type=int, default=None)
    args = p.parse_args()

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

    results = [None] * len(rows)
    print(f'[compass_batch] Processing {len(rows)} rows with {args.workers} workers...', file=sys.stderr)

    with ThreadPoolExecutor(max_workers=args.workers) as exe:
        futures = {
            exe.submit(call_compass, client, args.model, args.system,
                       args.prompt, args.max_tokens, args.temperature, row, args.col): i
            for i, row in enumerate(rows)
        }
        done = 0
        for fut in as_completed(futures):
            idx = futures[fut]
            try:
                results[idx] = fut.result()
            except Exception as e:
                results[idx] = f'[EXCEPTION: {e}]'
            done += 1
            if done % 50 == 0 or done == len(rows):
                print(f'  {done}/{len(rows)} done', file=sys.stderr)

    out_fieldnames = list(fieldnames) + [args.out_col]
    with open(args.out, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=out_fieldnames)
        writer.writeheader()
        for row, result in zip(rows, results):
            row[args.out_col] = result
            writer.writerow(row)

    print(f'[compass_batch] Done. Output: {args.out}', file=sys.stderr)

if __name__ == '__main__':
    main()
