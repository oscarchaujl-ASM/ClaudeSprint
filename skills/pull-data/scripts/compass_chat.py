#!/usr/bin/env python3
"""
compass_chat.py — Single-turn CompassLLM chat completion
=========================================================
Usage:
    python3 skills/scripts/compass_chat.py \
        --prompt "Summarise this in one sentence: {text}" \
        [--system "You are a concise assistant."] \
        [--model compass-max] \
        [--max-tokens 512] \
        [--temperature 0.4] \
        [--think]             # enable think_mode (compass-max only)
        [--out result.txt]    # write output to file instead of stdout

Exit codes: 0=success, 1=API error, 2=bad args
"""

import argparse, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from dotenv import dotenv_values
from openai import OpenAI

ENV_FILE = os.path.join(os.path.dirname(__file__), '..', '..', '.compass.env')
BASE_URL  = 'https://compass.llm.shopee.io/compass-api/v1'

def main():
    p = argparse.ArgumentParser(description='CompassLLM single-turn chat')
    p.add_argument('--prompt',      required=True,  help='User message')
    p.add_argument('--system',      default='You are a helpful assistant.',
                                    help='System prompt')
    p.add_argument('--model',       default='compass-max')
    p.add_argument('--max-tokens',  type=int, default=1024)
    p.add_argument('--temperature', type=float, default=0.4)
    p.add_argument('--think',       action='store_true', help='Enable think_mode')
    p.add_argument('--out',         default=None, help='Output file path')
    args = p.parse_args()

    creds = dotenv_values(ENV_FILE)
    api_key = creds.get('COMPASS_API_KEY', '')
    if not api_key:
        print('ERROR: COMPASS_API_KEY not found in .compass.env', file=sys.stderr)
        sys.exit(2)

    client = OpenAI(api_key=api_key, base_url=BASE_URL)

    kwargs = dict(
        model=args.model,
        messages=[
            {'role': 'system', 'content': args.system},
            {'role': 'user',   'content': args.prompt},
        ],
        max_tokens=args.max_tokens,
        temperature=args.temperature,
    )
    if args.think:
        kwargs['extra_body'] = {'think_mode': True}

    response = client.chat.completions.create(**kwargs)

    retcode = response.model_extra.get('retcode', 0)
    err_msg = response.model_extra.get('err_message', '')
    if retcode not in (0, 20000):
        print(f'ERROR {retcode}: {err_msg}', file=sys.stderr)
        sys.exit(1)

    content = response.choices[0].message.content
    usage   = response.usage

    if args.out:
        with open(args.out, 'w') as f:
            f.write(content)
        print(f'[compass_chat] written to {args.out} | tokens: {usage.prompt_tokens}in/{usage.completion_tokens}out',
              file=sys.stderr)
    else:
        print(content)
        print(f'[tokens: {usage.prompt_tokens}in/{usage.completion_tokens}out]', file=sys.stderr)

if __name__ == '__main__':
    main()
