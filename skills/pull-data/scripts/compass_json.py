#!/usr/bin/env python3
"""
compass_json.py — Structured JSON output from CompassLLM
=========================================================
Calls compass-max with JSON mode or a JSON Schema and returns
a validated JSON object. Useful for extraction, structured
classification, and multi-field annotation.

Usage — JSON mode (valid JSON, no schema enforcement):
    python3 skills/scripts/compass_json.py \
        --prompt "Extract: name, country, status from: 'SPX ID hub received parcel #12345'" \
        [--system "Extract the fields into JSON."] \
        [--out result.json]

Usage — JSON Schema enforcement:
    python3 skills/scripts/compass_json.py \
        --prompt "Classify this driver comment: 'Customer not home'" \
        --schema '{"type":"object","properties":{"category":{"type":"string"},"confidence":{"type":"number"}},"required":["category","confidence"]}' \
        [--out result.json]

Usage — Batch over CSV (one JSON object per row):
    python3 skills/scripts/compass_json.py \
        --input  data/comments.csv \
        --col    comment \
        --prompt "Extract fault_party and reason from: {value}" \
        --schema '{"type":"object","properties":{"fault_party":{"type":"string"},"reason":{"type":"string"}},"required":["fault_party","reason"]}' \
        --out    data/comments_extracted.csv \
        [--workers 6]
"""

import argparse, os, sys, csv, json
from concurrent.futures import ThreadPoolExecutor, as_completed
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from dotenv import dotenv_values
from openai import OpenAI

ENV_FILE = os.path.join(os.path.dirname(__file__), '..', '..', '.compass.env')
BASE_URL  = 'https://compass.llm.shopee.io/compass-api/v1'

def call_json(client, model, system, prompt, max_tokens, temperature, schema=None):
    if schema:
        resp_format = {
            'type': 'json_schema',
            'json_schema': {'name': 'output', 'schema': schema, 'strict': True}
        }
    else:
        resp_format = {'type': 'json_object'}

    response = client.chat.completions.create(
        model=model,
        messages=[
            {'role': 'system', 'content': system},
            {'role': 'user',   'content': prompt},
        ],
        max_tokens=max_tokens,
        temperature=temperature,
        response_format=resp_format,
    )
    retcode = response.model_extra.get('retcode', 0)
    if retcode not in (0, 20000):
        return None, f'ERROR {retcode}: {response.model_extra.get("err_message","")}'
    return response.choices[0].message.content, None

def main():
    p = argparse.ArgumentParser(description='CompassLLM structured JSON output')
    p.add_argument('--prompt',      default=None,  help='User prompt (single mode or template with {value})')
    p.add_argument('--system',      default='Output valid JSON only. No explanation.')
    p.add_argument('--schema',      default=None,  help='JSON Schema string for output enforcement')
    p.add_argument('--model',       default='compass-max')
    p.add_argument('--max-tokens',  type=int, default=512)
    p.add_argument('--temperature', type=float, default=0.1)
    p.add_argument('--out',         default=None,  help='Output file (.json or .csv)')
    # Batch mode
    p.add_argument('--input',       default=None,  help='Input CSV (batch mode)')
    p.add_argument('--col',         default=None,  help='Column to process (batch mode)')
    p.add_argument('--workers',     type=int, default=6)
    p.add_argument('--limit',       type=int, default=None)
    args = p.parse_args()

    if not args.prompt:
        print('ERROR: --prompt required', file=sys.stderr)
        sys.exit(2)

    creds = dotenv_values(ENV_FILE)
    api_key = creds.get('COMPASS_API_KEY', '')
    if not api_key:
        print('ERROR: COMPASS_API_KEY not found in .compass.env', file=sys.stderr)
        sys.exit(2)

    client  = OpenAI(api_key=api_key, base_url=BASE_URL)
    schema  = json.loads(args.schema) if args.schema else None

    # ── Single mode ────────────────────────────────────────────────────────────
    if not args.input:
        content, err = call_json(client, args.model, args.system, args.prompt,
                                 args.max_tokens, args.temperature, schema)
        if err:
            print(err, file=sys.stderr); sys.exit(1)
        parsed = json.loads(content)
        formatted = json.dumps(parsed, indent=2, ensure_ascii=False)
        if args.out:
            with open(args.out, 'w') as f: f.write(formatted)
            print(f'[compass_json] Written to {args.out}', file=sys.stderr)
        else:
            print(formatted)
        return

    # ── Batch mode ─────────────────────────────────────────────────────────────
    if not args.col:
        print('ERROR: --col required in batch mode', file=sys.stderr); sys.exit(2)

    with open(args.input, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        fieldnames = list(reader.fieldnames or [])

    if args.limit:
        rows = rows[:args.limit]

    print(f'[compass_json] Batch: {len(rows)} rows, {args.workers} workers', file=sys.stderr)

    results = [None] * len(rows)
    errors  = [None] * len(rows)

    def process(i, row):
        value  = row.get(args.col, '')
        prompt = args.prompt.replace('{value}', value)
        for k, v in row.items():
            prompt = prompt.replace(f'{{row_{k}}}', str(v))
        content, err = call_json(client, args.model, args.system, prompt,
                                 args.max_tokens, args.temperature, schema)
        return i, content, err

    with ThreadPoolExecutor(max_workers=args.workers) as exe:
        futures = {exe.submit(process, i, row): i for i, row in enumerate(rows)}
        done = 0
        for fut in as_completed(futures):
            i, content, err = fut.result()
            if err:
                errors[i] = err
                results[i] = {}
            else:
                try:
                    results[i] = json.loads(content)
                except Exception:
                    errors[i] = f'JSON parse error: {content}'
                    results[i] = {}
            done += 1
            if done % 50 == 0 or done == len(rows):
                print(f'  {done}/{len(rows)} done', file=sys.stderr)

    # Flatten JSON keys into columns
    all_keys = []
    for r in results:
        for k in (r or {}).keys():
            if k not in all_keys:
                all_keys.append(k)

    out_file = args.out or args.input.replace('.csv', '_json_out.csv')
    out_fields = fieldnames + all_keys + ['llm_error']
    with open(out_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=out_fields, extrasaction='ignore')
        writer.writeheader()
        for row, result, err in zip(rows, results, errors):
            row.update(result or {})
            row['llm_error'] = err or ''
            writer.writerow(row)

    err_count = sum(1 for e in errors if e)
    print(f'[compass_json] Done. Output: {out_file} | errors: {err_count}/{len(rows)}', file=sys.stderr)

if __name__ == '__main__':
    main()
