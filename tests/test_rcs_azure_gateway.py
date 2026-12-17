import secrets
import unittest
from wsgiref.util import setup_testing_defaults
from rcs.render_gateway import make_azure_gateway, make_render_gateway


class AzureGatewayTests(unittest.TestCase):
    def setUp(self):
        self.config = dict(RCS_AZURE_APPROVED='yes', CONTAINER_APP_NAME='rcs',
                           CONTAINER_APP_ENV_DNS_SUFFIX='example-123.francecentral.azurecontainerapps.io')
        self.host = 'rcs.' + self.config['CONTAINER_APP_ENV_DNS_SUFFIX']
        self.key = secrets.token_urlsafe(32)

    def test_exact_origin(self):
        def public_home(env, start):
            self.assertEqual(env['PATH_INFO'], '/')
            self.assertTrue(env.get('rcs.direct_login'))
            payload = b'<main>RoboCare Sentinel public home</main>'
            start('200 OK', [('Content-Type', 'text/html'), ('Content-Length', str(len(payload)))])
            return [payload]
        gateway = make_azure_gateway(public_home, self.config, self.key)
        for host, scheme, origin, allowed in [
            (self.host, 'https', 'https://' + self.host, True),
            ('other.' + self.host, 'https', 'https://' + self.host, False),
            (self.host, 'http', 'https://' + self.host, False),
            (self.host, 'https', 'https://other.invalid', False),
        ]:
            env = {}
            setup_testing_defaults(env)
            env.update(HTTP_HOST=host, HTTP_X_FORWARDED_PROTO=scheme, HTTP_ORIGIN=origin, PATH_INFO='/')
            statuses = []
            body = b''.join(gateway(env, lambda status, headers, exc_info=None: statuses.append(int(status[:3]))))
            self.assertEqual(len(statuses), 1)
            if allowed:
                self.assertEqual(statuses[0], 200)
                self.assertIn(b'RoboCare', body)
            else:
                self.assertTrue(400 <= statuses[0] < 500)

    def test_no_implicit_trust(self):
        for change in [dict(RCS_AZURE_APPROVED='no'), dict(CONTAINER_APP_NAME='a.b'),
                       dict(CONTAINER_APP_ENV_DNS_SUFFIX='x.y.azurecontainerapps.io.evil'),
                       dict(CONTAINER_APP_ENV_DNS_SUFFIX='')]:
            with self.assertRaises(ValueError):
                make_azure_gateway(None, dict(self.config, **change), self.key)
        with self.assertRaises(ValueError):
            make_render_gateway(None, self.host, self.key)
        make_render_gateway(None, 'rcs.onrender.com', self.key)
