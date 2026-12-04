"""针对真实运行中的易语言 exe；不包含参考服务或替代实现。"""

import http.client
import json
import socket
import unittest
import urllib.parse

IO_TIMEOUT_SECONDS = 5


class HttpCases(unittest.TestCase):
    host = "127.0.0.1"
    port = 8000

    def request(self, method, path, *, body=None, headers=None):
        connection = http.client.HTTPConnection(self.host, self.port, timeout=IO_TIMEOUT_SECONDS)
        try:
            connection.request(method, path, body=body, headers=headers or {})
            response = connection.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            connection.close()

    def form_request(self, method, path, fields):
        return self.request(method, path, body=urllib.parse.urlencode(fields).encode(),
                            headers={"Content-Type": "application/x-www-form-urlencoded"})

    def test_home_health_and_version(self):
        for path in ("/", "/up", "/api/version"):
            with self.subTest(path=path):
                status, headers, body = self.request("GET", path)
                self.assertEqual(status, 200)
                self.assertEqual(headers["X-Laravel-Yi"], "0.1.0")
                self.assertIsInstance(json.loads(body), dict)

    def test_head_has_no_body_and_keeps_get_length(self):
        _, get_headers, get_body = self.request("GET", "/api/version")
        status, headers, body = self.request("HEAD", "/api/version")
        self.assertEqual(status, 200)
        self.assertEqual(body, b"")
        self.assertEqual(headers["Content-Length"], str(len(get_body)))
        self.assertEqual(headers["Content-Length"], get_headers["Content-Length"])

    def test_not_found_and_method_not_allowed(self):
        self.assertEqual(self.request("GET", "/missing")[0], 404)
        status, headers, _ = self.request("PUT", "/api/notes")
        self.assertEqual(status, 405)
        self.assertEqual(set(headers["Allow"].split(", ")), {"GET", "HEAD", "POST"})

    def test_unicode_route_and_query(self):
        name = "中文😀"
        path = "/api/greet/" + urllib.parse.quote(name) + "?" + urllib.parse.urlencode({"prefix": "你好"})
        status, _, body = self.request("GET", path)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["message"], "你好, " + name)

    def test_segment_and_integer_constraints(self):
        for path in ("/api/notes/abc", "/api/greet/a/b", "/api/greet/a%2Fb"):
            with self.subTest(path=path):
                self.assertEqual(self.request("GET", path)[0], 404)

    def test_invalid_percent_and_utf8_are_visible(self):
        for query in ("prefix=%GG", "prefix=%", "prefix=%FF", "prefix=%00"):
            with self.subTest(query=query):
                self.assertEqual(self.request("GET", "/api/greet/Tester?" + query)[0], 400)

    def test_route_middleware_header(self):
        status, headers, _ = self.request("GET", "/api/middleware")
        self.assertEqual(status, 200)
        self.assertEqual(headers["X-Route-Middleware"], "example")
        self.assertNotIn("X-Route-Middleware", self.request("GET", "/up")[1])

    def test_required_title_and_media_type(self):
        for title in ("", "   "):
            status, _, body = self.form_request("POST", "/api/notes", {"title": title})
            self.assertEqual(status, 422)
            self.assertIn("title", json.loads(body)["errors"])
        self.assertEqual(self.request("POST", "/api/notes", body=b'{}',
                                     headers={"Content-Type": "application/json"})[0], 415)

    def test_create_list_show_delete_with_bound_sql_and_utf8(self):
        title = '中文😀 "quoted" \\ line\n\t\x01;\'); DROP TABLE notes;--'
        status, headers, body = self.form_request("POST", "/api/notes", {"title": title})
        self.assertEqual(status, 201)
        note = json.loads(body)["data"]
        path = headers["Location"]
        try:
            self.assertEqual(note["title"], title)
            self.assertEqual(json.loads(self.request("GET", path)[2])["data"], note)
            self.assertIn(note, json.loads(self.request("GET", "/api/notes")[2])["data"])
        finally:
            status, headers, body = self.request("DELETE", path)
            self.assertEqual(status, 204)
            self.assertEqual(body, b"")
            self.assertNotIn("Content-Length", headers)
        self.assertEqual(self.request("GET", path)[0], 404)
        self.assertEqual(self.request("DELETE", path)[0], 404)
        self.assertEqual(self.request("GET", "/api/notes")[0], 200)

    def raw_request(self, chunks):
        with socket.create_connection((self.host, self.port), timeout=IO_TIMEOUT_SECONDS) as stream:
            for chunk in chunks:
                stream.sendall(chunk)
            pieces = []
            while True:
                part = stream.recv(8192)
                if not part:
                    return b"".join(pieces)
                pieces.append(part)

    def test_fragmented_request(self):
        response = self.raw_request([b"GET /up HTTP/1.1\r\nHost: local", b"host\r\n", b"\r\n"])
        self.assertTrue(response.startswith(b"HTTP/1.1 200 "), response)

    def test_duplicate_lengths_and_transfer_encoding(self):
        cases = [(b"Content-Length: 0\r\nContent-Length: 0\r\n", 400),
                 (b"Content-Length: -1\r\n", 400),
                 (b"Transfer-Encoding: chunked\r\n", 501),
                 (b"Transfer-Encoding: chunked\r\nContent-Length: 0\r\n", 400)]
        for headers, status in cases:
            with self.subTest(headers=headers):
                response = self.raw_request([b"POST /api/notes HTTP/1.1\r\nHost: localhost\r\n" + headers + b"\r\n"])
                self.assertTrue(response.startswith(f"HTTP/1.1 {status} ".encode()), response)

    def test_missing_host(self):
        response = self.raw_request([b"GET /up HTTP/1.1\r\n\r\n"])
        self.assertTrue(response.startswith(b"HTTP/1.1 400 "), response)

    def test_expect_continue(self):
        body = urllib.parse.urlencode({"title": "Expect continue 中文"}).encode()
        with socket.create_connection((self.host, self.port), timeout=IO_TIMEOUT_SECONDS) as stream:
            stream.sendall(b"POST /api/notes HTTP/1.1\r\nHost: localhost\r\nExpect: 100-continue\r\n"
                           b"Content-Type: application/x-www-form-urlencoded\r\nContent-Length: "
                           + str(len(body)).encode() + b"\r\n\r\n")
            with stream.makefile("rb") as reader:
                self.assertEqual(reader.readline(), b"HTTP/1.1 100 Continue\r\n")
                self.assertEqual(reader.readline(), b"\r\n")
                stream.sendall(body)
                response = reader.read()
        self.assertTrue(response.startswith(b"HTTP/1.1 201 "), response)
        note = json.loads(response.partition(b"\r\n\r\n")[2])["data"]
        self.assertEqual(self.request("DELETE", f"/api/notes/{note['id']}")[0], 204)

