"""Optional macOS Vision reader for printed 1H / 13C NMR lines in worksheets."""
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
from threading import Lock
import unicodedata

_lock = Lock()
_runtime = None
_header = re.compile(r"^[\s'’‘¹]*(?:1\s*3?|[lI])?\s*([HC])\s*-?\s*NMR\s*[:=]?\s*(.+)$", re.I)


def parse_lines(observations):
    # Link neighbouring rows only. Page headings, chemical formulae and axes
    # must not become peak lists or silently enter another question.
    lines = []
    for text, left, y, height in sorted(observations, key=lambda r: (r[2], r[1])):
        text = unicodedata.normalize("NFKC", text).strip().replace("–", "-").replace("−", "-")
        if lines and abs(y-lines[-1][0]) < 0.4 * min(height, lines[-1][1]):
            lines[-1][2].append((left, text))
        else:
            lines.append((y, height, [(left, text)]))
    blocks = []
    last = None
    for y, height, spans in lines:
        raw = " ".join(t for _, t in sorted(spans))
        match = _header.fullmatch(raw)
        if not match or not re.search(r"[0-9]+\.[0-9]", match[2]):
            last = None
            continue
        kind = match[1].upper()
        if last is None or kind in blocks[-1]['inputs'] or y-last[0] > 2.4 * max(height,last[1]):
            blocks.append(dict(inputs={}, original=[], warnings=[], y=y, left=min(x for x, _ in spans)))
        block = blocks[-1]
        block['original'].append(raw)
        body = match[2].strip()
        if kind == 'H':
            # A misread delta can prefix a shift. Propose an edit with both
            # values visible. Never apply OCR suggestions without user review.
            def suggest(m):
                block['warnings'].append(f"氢谱原文识别为 {m[0]}，可能把 δ 读成了 8。暂填 {m[1]} ppm，请对照原图确认。")
                return m[1]
            body = re.sub(r"(?<![\d.])8([0-9]\.[0-9]+)(?=\s*\()", suggest, body)
        block['inputs'][kind] = body
        last = y, height
    return blocks


def recognize(data):
    if data[:8] != b'\x89PNG\r\n\x1a\n' or len(data)<33 or data[12:16]!=b'IHDR':
        raise ValueError("请使用清晰的 PNG 截图。")
    w, h = struct.unpack('>II', data[16:24])
    if not (0 < w <= 3200 and 0 < h <= 3400 and w*h <= 6800000):
        raise ValueError("截图尺寸超出范围。")
    if sys.platform != 'darwin':
        raise ValueError("图片文字识别目前仅支持 macOS。可直接粘贴多谱文本。")
    global _runtime
    if not _lock.acquire(blocking=False):
        raise ValueError("正在识别另一张截图，请稍后再试。")
    try:
        if _runtime is None:
            _runtime = tempfile.TemporaryDirectory(prefix='spectra-reader-')
        exe = Path(_runtime.name) / 'reader'
        if not exe.is_file():
            subprocess.run(['/usr/bin/clang','-fobjc-arc','-framework','Vision','-framework','Foundation',
                            '-framework','CoreGraphics', str(Path(__file__).with_name('vision.m')), '-o', str(exe)],
                           timeout=30, check=True, capture_output=True)
        response = subprocess.run([str(exe)], input=data, capture_output=True, timeout=35, check=True)
        return {'blocks': parse_lines(json.loads(response.stdout))}
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError) as error:
        raise ValueError("本机文字识别不可用。请检查 Mac 命令行开发工具，或直接粘贴峰表。") from error
    finally:
        _lock.release()
