"""Ask the local Qwen model (Ollama in Docker, offline). Drafting only: the game never calls it.

    python tools/qwen.py "Write 8 lines ..."
"""
import re
import subprocess
import sys
import time

CONTAINER, MODEL = 'drishti-ollama-1', 'qwen3.5:4b'


def docker(*args, check=True):
    return subprocess.run(['docker', *args], check=check, capture_output=True, encoding='utf-8')


def ask(prompt):
    docker('start', CONTAINER)
    for _ in range(30):
        if docker('exec', CONTAINER, 'ollama', 'list', check=False).returncode == 0:
            break
        time.sleep(1)
    # keepalive 0 frees the 6 GB card straight away, so the game and bakes can use it.
    out = docker('exec', CONTAINER, 'ollama', 'run', MODEL, '--think=false',
                 '--keepalive', '0', '--nowordwrap', prompt).stdout
    return re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]', '', out).strip()


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    print(ask(sys.argv[1]))
