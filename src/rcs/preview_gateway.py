"""Private academic preproduction boundary. Not an internet-facing server.

An approved TLS reverse proxy on the same host injects a private edge token.
No inference, patient information, or technical bootstrap credentials.
"""
import hmac
import ipaddress
import re

def make_preview_gateway(app, host, edge_token):
    if not isinstance(host,str) or not re.fullmatch(r"[a-z0-9](?:[a-z0-9.-]{1,251}[a-z0-9])?",host) or "." not in host or ".." in host:
        raise ValueError("An exact preview DNS hostname is required")
    if not isinstance(edge_token,str) or not re.fullmatch(r"[A-Za-z0-9_-]{43,100}",edge_token):
        raise ValueError("A generated private edge token is required")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise ValueError("A DNS hostname, not an IP, is required")
    origin="https://"+host
    def forbidden(start_response):
        payload=b'{"error":"preview_boundary_denied"}'
        start_response("403 Forbidden",[("Content-Type","application/json"),("Content-Length",str(len(payload))),("Cache-Control","no-store"),("X-Content-Type-Options","nosniff")])
        return [payload]
    def gateway(environ,start_response):
        supplied=environ.get("HTTP_X_RCS_EDGE_TOKEN","")
        if (environ.get("REMOTE_ADDR") not in {"127.0.0.1","::1"} or
            environ.get("HTTP_HOST")!=host or
            environ.get("HTTP_X_FORWARDED_PROTO")!="https" or
            environ.get("HTTP_ORIGIN") not in (None,origin) or
            len(supplied)>128 or not hmac.compare_digest(supplied.encode("utf-8"),edge_token.encode("ascii"))):
            return forbidden(start_response)
        env=dict(environ)
        env["HTTP_HOST"]="127.0.0.1:8765"
        if env.get("HTTP_ORIGIN") is not None:
            env["HTTP_ORIGIN"]="http://127.0.0.1:8765"
        env.pop("HTTP_X_RCS_EDGE_TOKEN",None)
        def headers(status,items,exc_info=None):
            # External response only: HTTPS edge, no caching of session material.
            return start_response(status,items+[("Strict-Transport-Security","max-age=31536000")],exc_info)
        return app(env,headers)
    return gateway
