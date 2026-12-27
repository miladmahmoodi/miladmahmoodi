"""Tiny SVG helpers."""
from html import escape


def el(tag, body=None, **a):
    attrs = "".join(f' {k.rstrip("_").replace("_", "-")}="{v}"' for k, v in a.items() if v is not None)
    return f"<{tag}{attrs}/>" if body is None else f"<{tag}{attrs}>{body}</{tag}>"


def rect(x, y, w, h, fill, r=0, **a):
    return el("rect", x=x, y=y, width=w, height=h, fill=fill, rx=r or None, **a)


def path(d, fill="none", **a):
    return el("path", d=d, fill=fill, **a)


def text(x, y, s, size=15, fill="#dbe4fb", **a):
    return el("text", escape(str(s)), x=x, y=y, font_size=size, fill=fill, **a)
