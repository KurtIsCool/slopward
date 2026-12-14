#!/usr/bin/env python3
"""One entrypoint for discovery, local search, inspection and artifact review."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'scripts'))

def main():
    if len(sys.argv)<2 or sys.argv[1] in ('-h','--help'):
        print('Usage: python slopward.py prompt|bench|knowledge|serve|mcp|discover|find|inspect|quality|shortlist|evaluate|plan|run|compile|lab|compare|qualify|expand|release|repair|repair-check|sandbox|route|history|dashboard [options]\nRun a command with --help for details.');return 0
    cmd=sys.argv[1];args=sys.argv[2:]
    if cmd=='bench':
        from slopbench import main as bench_main;return bench_main(args)
    if cmd=='knowledge':
        from knowledge import main as knowledge_main;return knowledge_main(args)
    if cmd=='serve':
        from local_server import main as serve_main;return serve_main(args)
    if cmd=='mcp':
        from mcp_server import main as mcp_main;return mcp_main(args)
    if cmd in ('plan','run','compile','lab','compare','qualify','expand','release','repair','repair-check','sandbox','route','history','dashboard'):
        from platform_cli import main as platform_main;return platform_main([cmd]+args)
    if cmd=='prompt':
        from context import main as prompt_main;return prompt_main(args)
    if cmd=='discover':
        from registry import main;return main(args)
    if cmd in ('find','inspect'):
        from triage import main;return main([cmd]+args)
    if cmd=='quality':
        from quality import main;return main(args)
    if cmd=='evaluate':
        from evaluate import main;return main(args)
    if cmd=='shortlist':
        from shortlist import main;return main(args)
    print(f'Unknown command: {cmd}',file=sys.stderr);return 2

if __name__=='__main__':sys.exit(main())
