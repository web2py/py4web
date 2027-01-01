import os
import unittest
from unittest import mock

from py4web import URL, request


class TestURL(unittest.TestCase):
    def test_url(self):
        request.app_name = "_default"
        self.assertEqual(URL("index"), "/index")
        request.app_name = "app"
        self.assertEqual(URL("index"), "/app/index")
        self.assertEqual(URL("a", "b", vars=dict(x=1), hash="y"), "/app/a/b?x=1#y")

    def test_url_prefix(self):
        with mock.patch.dict(os.environ, {"PY4WEB_URL_PREFIX": "/p"}):
            # app names starting with (or equal to) the prefix still get it
            for name in ("app", "pse", "p"):
                request.app_name = name
                self.assertEqual(URL("index"), f"/p/{name}/index")
            # a path or mount point that already has the prefix is not doubled
            request.app_name = "app"
            for path in ("/p", "/p/app/index"):
                with mock.patch.dict(request.environ, {"PATH_INFO": path}):
                    self.assertEqual(URL(), path)
            with mock.patch.dict(request.environ, {"SCRIPT_NAME": "/p"}):
                self.assertEqual(URL("index"), "/p/app/index")

    def test_scheme_and_origin(self):
        request.app_name = "app"
        # as behind a proxy that terminates TLS
        env = {
            "HTTP_HOST": "127.0.0.1:8000",
            "HTTP_X_FORWARDED_HOST": "example.com",
            "HTTP_X_FORWARDED_PROTO": "https",
        }

        def url(origin, scheme=True):
            with mock.patch.dict(request.environ, env):
                # drop the cached url, and what other tests may leave behind
                for key in ("url", "urlparts"):
                    request.environ.pop(f"ombott.request.{key}", None)
                request.environ.pop("HTTP_ORIGIN", None)
                if origin is not None:
                    request.environ["HTTP_ORIGIN"] = origin
                return URL("index", scheme=scheme)

        self.assertEqual(url(None), "https://example.com/app/index")
        for origin in ("http://other.com", "http://other.com:8000", "http://[::1]:80"):
            self.assertEqual(url(origin), origin + "/app/index")
        # an origin that is not a web address is ignored
        for origin in (
            "null",
            "",
            "other.com",
            "https://",
            "https:///x",
            "https://a@other.com",
            "chrome-extension://abcdef",
        ):
            self.assertEqual(url(origin), "https://example.com/app/index", origin)
            self.assertEqual(url(origin, None), "//example.com/app/index")
            self.assertEqual(url(origin, "http"), "http://example.com/app/index")
        with mock.patch.dict(os.environ, {"PY4WEB_DOMAINS": "good.com"}):
            self.assertEqual(url("null"), "https://good.com/app/index")

    def test_x_script_name(self):
        request.app_name = "app"
        env = request.environ
        old = {k: env.get(k) for k in ("SCRIPT_NAME", "HTTP_X_SCRIPT_NAME")}
        try:
            env["SCRIPT_NAME"] = ""
            env["HTTP_X_SCRIPT_NAME"] = "/prefix"
            self.assertEqual(URL("index"), "/prefix/app/index")
            # a header that would change the host of absolute urls is ignored
            env["HTTP_X_SCRIPT_NAME"] = "@evil.com"
            self.assertEqual(URL("index"), "/app/index")
            env["HTTP_X_SCRIPT_NAME"] = "//evil.com"
            self.assertEqual(URL("index"), "/app/index")
        finally:
            for k, v in old.items():
                if v is None:
                    env.pop(k, None)
                else:
                    env[k] = v


if __name__ == "__main__":
    unittest.main()
