"""Render managed HTTPS preview, enabled only by operator-approved secret config."""
import argparse
import json
import importlib.util
import os
import subprocess
import sqlite3
from pathlib import Path
import sys
import tempfile
from threading import Thread
from wsgiref.simple_server import make_server
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from rcs.demo_api import make_app, make_credentials, QuietHandler
from rcs.demo_persistence import SQLiteDemoWorkflow
from rcs.hosted_assistant import HostedAssistant
from rcs.multimodal_demo import run as build_lake
from rcs.ai4i_snapshot import acquire_ai4i_snapshot
from rcs.render_gateway import make_render_gateway, make_azure_gateway


def repositories(root, state_dir, dsn):
    if not dsn:
        return SQLiteDemoWorkflow(state_dir), None
    # The existing Render build command is compileall only. Install the exact
    # verified Linux wheel into a private temporary directory when necessary.
    # No application secrets are passed to the package installer.
    if importlib.util.find_spec("psycopg2") is None:
        deps = root / "pgdeps"
        subprocess.run(
            [sys.executable, "-m", "pip", "--isolated", "install", "--no-input",
             "--disable-pip-version-check", "--no-deps", "--require-hashes",
             "--index-url", "https://pypi.org/simple", "--target", str(deps),
             "-r", str(ROOT / "requirements-rcs-postgres-linux.txt")],
            env={"PATH": os.environ.get("PATH", ""), "HOME": str(root),
                 "PIP_CONFIG_FILE": os.devnull}, timeout=90, check=True,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        sys.path.insert(0, str(deps))
    from rcs.postgres_demo import PostgresStore, PostgresDemoWorkflow, PostgresInventory
    store = PostgresStore(dsn)
    workflow, inventory = PostgresDemoWorkflow(store), PostgresInventory(store)
    print("RCS PostgreSQL: synthetic workflow and inventory schema checked.", flush=True)
    return workflow, inventory


def azure_platform_env(env):
    """Fill missing Azure DNS metadata from the operator's exact ARM FQDN.

    Never override a platform-provided value. The gateway still validates the
    Azure DNS format, approval flag and exact request host.
    """
    result = dict(env)
    expected = env.get('RCS_AZURE_EXPECTED_HOST')
    if expected:
        name, sep, suffix = expected.partition('.')
        if not sep or not name or not suffix:
            raise ValueError('Expected Azure hostname must be a DNS name')
        for field, value in (
            ('CONTAINER_APP_NAME', name),
            ('CONTAINER_APP_ENV_DNS_SUFFIX', suffix),
        ):
            observed = env.get(field)
            if observed and observed != value:
                raise ValueError('Azure hostname conflicts with platform metadata')
            result[field] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare-only', action='store_true')
    args = parser.parse_args()
    # Only fixed stage labels and exception classes are logged: no secret values.
    stage = 'platform-approval'
    try:
        azure = os.environ.get('RCS_AZURE_APPROVED') == 'yes'
        if azure == (os.environ.get('RCS_RENDER_APPROVED') == 'yes'):
            raise ValueError('Exactly one preview platform must be approved')
        stage = 'platform-dns-metadata'
        if azure:
            azure_env = azure_platform_env(os.environ)
            host = azure_env['CONTAINER_APP_NAME'] + '.' + azure_env['CONTAINER_APP_ENV_DNS_SUFFIX']
        else:
            host = os.environ['RENDER_EXTERNAL_HOSTNAME']
        stage = 'private-access-key'
        key = os.environ['RCS_RENDER_ACCESS_KEY']
        stage = 'private-role-passwords'
        passwords = json.loads(os.environ['RCS_PREVIEW_PASSWORDS_JSON'])
        if not isinstance(passwords, dict) or key in passwords.values():
            raise ValueError()
        stage = 'listener-port'
        port = int(os.environ.get('PORT', '10000'))
        if not 1 <= port <= 65535:
            raise ValueError()
        stage = 'temporary-storage'
        with tempfile.TemporaryDirectory(prefix='rcs-render-') as tmp:
            root = Path(tmp)
            lake = root / 'lake'
            stage = 'synthetic-lake'
            build_lake(lake)
            _, identities = make_credentials()
            stage = 'state-paths'
            state_dir = os.environ.get('RCS_STATE_PATH') or root / 'state'
            receipts = os.environ.get('RCS_PILOT_RECEIPTS_PATH')
            if not Path(state_dir).is_absolute() or (receipts and not Path(receipts).is_absolute()):
                raise ValueError('state and receipt paths must be absolute')
            stage = 'hosted-assistant'
            engine = None if args.prepare_only or os.environ.get('RCS_HOSTED_CHAT') == 'off' else HostedAssistant(root / 'assistant')
            stage = 'workflow-storage'
            workflow, inventory = repositories(root, state_dir, os.environ.get('RCS_POSTGRES_URL'))
            ai4i=root/"ai4i2020.csv"
            # Start from an exact, public approved dataset. A failed retrieval
            # never substitutes synthetic values for the UCI observations.
            if not args.prepare_only:
                try:
                    snapshot=acquire_ai4i_snapshot(ai4i)
                    print(f"RCS AI4I: {snapshot['rows']} pinned observations verified.",flush=True)
                except (OSError,ValueError,TypeError,KeyError):
                    print("RCS AI4I: retrieval unavailable; no unverified data accepted.",flush=True)
            stage = 'application-and-role-credentials'
            app = make_app(identities, workflow, lake_dir=lake, ai4i_csv=ai4i, inventory=inventory,
                           private_preview_passwords=passwords, hosted_assistant=engine, pilot_receipts_path=receipts)
            readiness = engine.readiness if engine else None
            stage = 'https-gateway-validation'
            gateway = (make_azure_gateway(app, azure_env, key, readiness) if azure
                       else make_render_gateway(app, host, key, readiness))
            print('Private synthetic preview configuration checked.', flush=True)
            if args.prepare_only:
                return
            # Warm the bounded synthetic training cache before the first role request.
            # This avoids training inside an authenticated request on the free CPU.
            stage = 'synthetic-training-cache'
            from rcs.multimodal_training_lab import evaluate
            lab=evaluate()
            print(f"RCS multimodal lab: {lab['train_total']} train, {lab['test_total']} test examples.",flush=True)
            stage = 'http-listener'
            with make_server('0.0.0.0', port, gateway, handler_class=QuietHandler) as server:
                if engine:
                    engine.start()
                # Retry only the same pinned public source, and stop after
                # three attempts. No user/clinical data and no indefinite job.
                if not ai4i.exists():
                    def retry_ai4i():
                        from time import sleep
                        for _ in range(3):
                            sleep(20)
                            try:
                                snapshot=acquire_ai4i_snapshot(ai4i)
                                print(f"RCS AI4I: {snapshot['rows']} pinned observations verified on retry.",flush=True)
                                return
                            except (OSError,ValueError,TypeError,KeyError):
                                pass
                        print("RCS AI4I: retries exhausted; source not admitted.",flush=True)
                    Thread(target=retry_ai4i,daemon=True,name="rcs-ai4i-source").start()
                if not azure and os.environ.get('RCS_REMOTE_RECIPE') == os.environ.get('RENDER_GIT_COMMIT') and os.environ.get('RCS_REMOTE_RECIPE'):
                    from rcs.remote_role_recipe import run
                    Thread(target=run,args=(host,passwords,gateway.instance),daemon=True,name='rcs-https-recipe').start()
                try:
                    server.serve_forever()
                finally:
                    if engine:
                        engine.close()
    except (KeyError, ValueError, TypeError, OSError, sqlite3.Error, subprocess.SubprocessError) as exc:
        print(f'RCS startup failure: stage={stage}; category={type(exc).__name__}', file=sys.stderr, flush=True)
        parser.error('Render preview refused: check private preview configuration and persistent storage readiness.')

if __name__ == '__main__':
    main()
