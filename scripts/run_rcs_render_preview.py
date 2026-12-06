"""Render managed HTTPS preview, enabled only by operator-approved secret config."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
from wsgiref.simple_server import make_server
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from rcs.demo_api import make_app, make_credentials, QuietHandler
from rcs.demo_persistence import SQLiteDemoWorkflow
from rcs.multimodal_demo import run as build_lake
from rcs.render_gateway import make_render_gateway


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare-only', action='store_true')
    args = parser.parse_args()
    try:
        if os.environ.get('RCS_RENDER_APPROVED') != 'yes':
            raise ValueError()
        host = os.environ['RENDER_EXTERNAL_HOSTNAME']
        key = os.environ['RCS_RENDER_ACCESS_KEY']
        passwords = json.loads(os.environ['RCS_PREVIEW_PASSWORDS_JSON'])
        if not isinstance(passwords, dict) or key in passwords.values():
            raise ValueError()
        port = int(os.environ.get('PORT', '10000'))
        if not 1 <= port <= 65535:
            raise ValueError()
        with tempfile.TemporaryDirectory(prefix='rcs-render-') as tmp:
            root = Path(tmp)
            lake = root / 'lake'
            build_lake(lake)
            _, identities = make_credentials()
            app = make_app(identities, SQLiteDemoWorkflow(root / 'state'), lake_dir=lake, private_preview_passwords=passwords)
            gateway = make_render_gateway(app, host, key)
            print('Private synthetic preview configuration checked.', flush=True)
            if args.prepare_only:
                return
            with make_server('0.0.0.0', port, gateway, handler_class=QuietHandler) as server:
                server.serve_forever()
    except (KeyError, ValueError, TypeError):
        parser.error('Render preview refused: approval, hostname, access key and nine unique private credentials required.')

if __name__ == '__main__':
    main()
