"""Pinned, public aggregate only. No account or authentication."""

import argparse
import hashlib
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

URL = "https://huggingface.co/datasets/DigitalDarts/ecommerce-google-ads-benchmarks/resolve/bf6addde0b32980a85cd93a08068f87fd5c464ff/benchmarks.csv"
SHA = "30615d8000a1ec1686fa720cc7f82c5c692c12216ff050f71eee35d5a0b9a893"


UCI_URL = "https://archive.ics.uci.edu/static/public/368/facebook+metrics.zip"
UCI_SHA = "48e4739b4acbbcca8f03cbcfe145d82c2e665cdd5bb9e20618690d454ce93fd3"


class SameOrigin(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if (
            urlparse(newurl).scheme != "https"
            or urlparse(newurl).netloc != urlparse(req.full_url).netloc
        ):
            raise ValueError("Redirect blocked")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def check(buf, expected=SHA):
    if hashlib.sha256(buf).hexdigest() != expected:
        raise ValueError("Unexpected content. Review licence and revision.")
    return buf


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("destination", type=Path)
    p.add_argument("--from-file", type=Path)
    p.add_argument("--uci", action="store_true")
    args = p.parse_args()
    expected = UCI_SHA if args.uci else SHA
    if args.from_file:
        buf = args.from_file.read_bytes()
    else:
        with build_opener(ProxyHandler({}), SameOrigin()).open(
            Request(UCI_URL if args.uci else URL), timeout=15
        ) as result:
            buf = result.read(100000)
    check(buf, expected)
    with args.destination.open("xb") as f:
        f.write(buf)
    print(expected)
