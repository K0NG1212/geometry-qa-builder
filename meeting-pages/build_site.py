"""Wrap the artifact page fragment into a standalone HTML file for local preview or static hosting."""
import pathlib
here = pathlib.Path(__file__).parent
src = (here / "geobench-iteration-1201.html").read_text(encoding="utf-8")
head = ('<!doctype html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
        '<style>body{margin:0;font-size:14px}img{max-width:100%}[hidden]{display:none!important}</style>\n')
# keep <title>, meta, links and <style> in head; the rest goes into body
cut = src.index("</style>") + len("</style>")
out = head + src[:cut] + "\n</head>\n<body>\n" + src[cut:] + "\n</body>\n</html>\n"
(here / "site" / "index.html").write_text(out, encoding="utf-8")
print("wrote", here / "site" / "index.html")
