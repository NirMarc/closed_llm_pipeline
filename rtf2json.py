#!/usr/bin/env python3
# rtf2json.py  -- robust RTF -> JSONL (preserves color runs)

import utils
import re, json, argparse

def parse_rtf_runs_from_bytes(data_bytes):
    s = data_bytes.decode('latin-1')
    # parse color table
    colors = {}
    m = re.search(r'\{\\colortbl([^}]*)\}', s, re.S)
    if m:
        tbl = m.group(1)
        entries = tbl.split(';')
        for idx, entry in enumerate(entries[1:], start=1):
            r = re.search(r'\\red(\d+)', entry)
            g = re.search(r'\\green(\d+)', entry)
            b = re.search(r'\\blue(\d+)', entry)
            if r and g and b:
                colors[idx] = f"rgb({r.group(1)},{g.group(1)},{b.group(1)})"

    runs = []
    curr_color = "default"
    buf = []
    i = 0; L = len(s)
    while i < L:
        ch = s[i]
        if ch == '{':
            i += 1; continue
        if ch == '}':
            i += 1; continue
        if ch == '\\':
            # hex escape
            if i+1 < L and s[i+1] == "'":
                hexstr = s[i+2:i+4]
                try:
                    char = bytes.fromhex(hexstr).decode('cp1252')
                except Exception:
                    char = ''
                buf.append(char); i += 4; continue
            # unicode \uN?
            mu = re.match(r'\\u(-?\d+)\??', s[i:])
            if mu:
                n = int(mu.group(1))
                if n < 0: n += 65536
                try:
                    char = chr(n)
                except:
                    char = ''
                buf.append(char)
                i += mu.end()
                # skip fallback char if present
                if i < L and s[i] not in '\\{}':
                    i += 1
                continue
            # other control words (including \cfN)
            mcw = re.match(r'\\([a-zA-Z]+)(-?\d+)?\s?', s[i:])
            if mcw:
                ctrl = mcw.group(1); num = mcw.group(2)
                if ctrl == 'cf' and num is not None:
                    if buf:
                        runs.append((curr_color, ''.join(buf))); buf = []
                    idx = int(num)
                    curr_color = colors.get(idx, f"cf{idx}")
                elif ctrl in ('par','line'):
                    buf.append('\n')
                elif ctrl == 'tab':
                    buf.append('\t')
                i += mcw.end(); continue
            # escaped brace or backslash
            if i+1 < L and s[i+1] in '{}\\':
                buf.append(s[i+1]); i += 2; continue
            i += 1; continue
        buf.append(ch); i += 1
    if buf:
        runs.append((curr_color, ''.join(buf)))
    runs = [(c, t.replace('\r\n','\n').replace('\r','\n')) for c,t in runs]
    return runs, colors

def build_metadata_and_sample_spans_from_runs(runs):
    plain = ''.join([t for _,t in runs])
    delim = "%%%%"
    first_delim_pos = plain.find(delim)
    if first_delim_pos == -1:
        pre = plain
        metadata_end_pos = 0
    else:
        pre = plain[:first_delim_pos]
        metadata_end_pos = first_delim_pos

    # prefer discovering source via URL line
    murl = re.search(r'https?://\S+', pre)
    title = author = source = ""
    if murl:
        url_line_start = pre.rfind('\n', 0, murl.start()) + 1
        url_line_end = pre.find('\n', murl.end())
        if url_line_end == -1: url_line_end = len(pre)
        source = pre[url_line_start:url_line_end].strip()
        prev_text = pre[:url_line_start]
        prev_lines = [ln for ln in prev_text.splitlines() if ln.strip() and not ln.strip().startswith('Helvetica')]
        if len(prev_lines) >= 2:
            author = prev_lines[-1].strip()
            title = prev_lines[-2].strip()
        elif len(prev_lines) == 1:
            title = prev_lines[-1].strip()
        metadata_end_pos = url_line_end
    else:
        # fallback - first 3 non-empty lines
        lines = pre.splitlines(True)
        count = 0; pos = 0
        for line in lines:
            if line.strip():
                count += 1
                if count == 1: title = line.strip()
                elif count == 2: author = line.strip()
                elif count == 3:
                    source = line.strip()
                    pos += len(line); break
            pos += len(line)
        metadata_end_pos = pos if count >= 3 else 0

    # build sample spans
    spans = []
    start = metadata_end_pos
    L = len(plain)
    
    if first_delim_pos == -1:
        spans.append((start, L))
    else:
        while True:
            next_delim = plain.find(delim, start)
            if next_delim == -1:
                spans.append((start, L)); break
            else:
                spans.append((start, next_delim))
                start = next_delim + len(delim)
                
    return {"title":title,"author":author,"source":source}, spans, plain

def rtf_to_jsonl(infile, outfile, start_id=1):
    with open(infile, 'rb') as f:
        raw_data = f.read()
    data = process_rtf(raw_data)
    runs, colors = parse_rtf_runs_from_bytes(data)
    metadata, spans, plain = build_metadata_and_sample_spans_from_runs(runs)

    # map runs -> character positions
    run_positions = []
    pos = 0
    for c,t in runs:
        run_positions.append((pos, pos+len(t)))
        pos += len(t)

    with open(outfile, 'w', encoding='utf-8') as out:
        for sid, (s_start, s_end) in enumerate(spans, start=start_id):
            gt = []
            sample_text_parts = []
            for (r_start, r_end), (color, text) in zip(run_positions, runs):
                o_s = max(r_start, s_start); o_e = min(r_end, s_end)
                if o_e > o_s:
                    lo = o_s - r_start; hi = o_e - r_start
                    slice_text = text[lo:hi]
                    sample_text_parts.append(slice_text)
                    gt.append((color, slice_text))
            sample_text = ''.join(sample_text_parts).strip()
            gt_clean = [(utils.LABEL_MAP.get(c, c), t.strip()) for c, t in gt if t.strip()]
            obj = {
                "id": sid,
                "title": metadata["title"],
                "author": metadata["author"],
                "source": metadata["source"],
                "text": sample_text,
                "ground_truth": filter_valid_gt(gt_clean)
            }
            out.write(json.dumps(obj, ensure_ascii=False) + "\n")

def filter_valid_gt(gt):
    # filters gt to only keep verses and incomplete verses with valid text
    valid_labels = {"VERSE", "INCOMPLETE_VERSE"}
    acc = []
    for item in gt:
        if item[0] in valid_labels:
            processed_annotation = validate_text(item[1])
            if processed_annotation is not None:
                acc.append((item[0], processed_annotation))
    return acc

def validate_text(text):
    squeezed = re.sub(r'\n+', '\n', text)
    stripped = squeezed.strip()
    if any(char.isalpha() for char in text):
        return stripped

def process_rtf(rtf_content: str) -> str:
    """
    Process RTF content by removing square bracket contents and squeezing newlines.
    """
    # rtf_no_brackets = process_rtf_remove_square_bracket_contents(rtf_content)
    # rtf_squeezed = process_rtf_squeeze_newlines(rtf_no_brackets)
    rtf_squeezed = rtf_content
    return rtf_squeezed

import re

_RE_HEX = re.compile(r"\\'[0-9A-Fa-f]{2}")
_RE_UNICODE = re.compile(r'\\u-?\d+\??')
_RE_ESCAPED_CHAR = re.compile(r"\\[{}\\]")
_RE_CTRL = re.compile(r'\\[a-zA-Z]+-?\d*\s?')  # catches control words like \cf5, \par, \b0

def process_rtf_remove_square_bracket_contents(rtf: str) -> str:
    """
    Remove visible characters between '[' and ']' in an RTF string,
    preserving RTF control words and braces. Supports nested brackets.

    - Visible tokens removed include: plain text, escaped chars (\\{ \\} \\\\),
      hex escapes (\\'hh), unicode escapes (\\uNNN?).
    - Control words (e.g. \\cf5, \\par, \\b) and braces { } are preserved.
    - Nested brackets are supported.
    """
    rtf = rtf.replace("\r\n", "\n").replace("\r", "\n")
    out = []
    i = 0
    L = len(rtf)
    bracket_depth = 0

    while i < L:
        # handle hex-escaped char: \'hh  (visible)
        m = _RE_HEX.match(rtf, i)
        if m:
            token = m.group(0)
            if bracket_depth == 0:
                out.append(token)
            i += len(token)
            continue

        # unicode escape: \uNNN?
        m = _RE_UNICODE.match(rtf, i)
        if m:
            token = m.group(0)
            if bracket_depth == 0:
                out.append(token)
            i += len(token)
            continue

        # escaped single chars: \{ \} \\
        m = _RE_ESCAPED_CHAR.match(rtf, i)
        if m:
            token = m.group(0)
            if bracket_depth == 0:
                out.append(token)
            i += len(token)
            continue

        # control words (formatting) - preserve regardless of bracket depth
        m = _RE_CTRL.match(rtf, i)
        if m:
            token = m.group(0)
            out.append(token)
            i += len(token)
            continue

        ch = rtf[i]

        # braces are structural; keep them
        if ch == '{' or ch == '}':
            out.append(ch)
            i += 1
            continue

        # bracket markers adjust depth (support nested)
        if ch == '[':
            bracket_depth += 1
            i += 1
            continue
        if ch == ']':
            if bracket_depth > 0:
                bracket_depth -= 1
                i += 1
                continue
            else:
                # stray ']' (no opening) - treat as visible
                out.append(']')
                i += 1
                continue

        # newline visible chars - drop if inside brackets
        if ch == '\n':
            if bracket_depth == 0:
                out.append('\n')
            i += 1
            continue

        # any other visible character
        if bracket_depth == 0:
            out.append(ch)
        # otherwise skip characters inside brackets
        i += 1

    return ''.join(out)

def process_rtf_squeeze_newlines(rtf: str) -> str:
    """
    Collapse multiple consecutive newlines (\n, \\par, \\line) into one.
    Formatting tokens (e.g. \\cf5) are preserved but do not prevent collapse.
    """
    rtf = rtf.replace("\r\n", "\n").replace("\r", "\n")

    out = []
    i = 0
    L = len(rtf)
    last_emitted_newline = False
    visible_since_newline = False

    while i < L:
        ch = rtf[i]

        # hex escape \'hh
        m = _RE_HEX.match(rtf, i)
        if m:
            token = m.group(0)
            out.append(token)
            i += len(token)
            last_emitted_newline = False
            visible_since_newline = True
            continue

        # unicode \uN?
        m = _RE_UNICODE.match(rtf, i)
        if m:
            token = m.group(0)
            out.append(token)
            i += len(token)
            last_emitted_newline = False
            visible_since_newline = True
            continue

        # escaped single chars
        m = _RE_ESCAPED_CHAR.match(rtf, i)
        if m:
            token = m.group(0)
            out.append(token)
            i += len(token)
            last_emitted_newline = False
            visible_since_newline = True
            continue

        # control word
        m = _RE_CTRL.match(rtf, i)
        if m:
            token = m.group(0)
            ctrl = m.group(1)
            if ctrl in ("par", "line"):  # newline-like
                if not last_emitted_newline:
                    out.append(token)
                    last_emitted_newline = True
                    visible_since_newline = False
                else:
                    if visible_since_newline:
                        out.append(token)
                        last_emitted_newline = True
                        visible_since_newline = False
                    # else collapse (skip)
            else:
                out.append(token)
            i += len(token)
            continue

        # braces { }
        if ch in "{}":
            out.append(ch)
            i += 1
            continue

        # raw newline
        if ch == "\n":
            if last_emitted_newline and not visible_since_newline:
                i += 1
                continue
            out.append("\n")
            last_emitted_newline = True
            visible_since_newline = False
            i += 1
            continue

        # visible char
        out.append(ch)
        last_emitted_newline = False
        visible_since_newline = True
        i += 1

    return "".join(out)


import os
import glob

def rtf_dir_to_jsonl_dir(input_dir, output_dir):
    """
    Process all RTF files in input_dir and convert them to JSONL files in output_dir.
    Maintains a running sample ID across all files.
    
    Args:
        input_dir (str): Directory containing RTF files
        output_dir (str): Directory where JSONL files will be saved
    """
    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)
    
    # Get all RTF files in input directory
    rtf_files = glob.glob(os.path.join(input_dir, "*.rtf"))
    
    if not rtf_files:
        print(f"No RTF files found in {input_dir}")
        return
    
    # Sort files for consistent ordering
    rtf_files.sort()
    
    current_id = 1
    
    for rtf_file in rtf_files:
        # Generate output filename
        base_name = os.path.splitext(os.path.basename(rtf_file))[0]
        output_file = os.path.join(output_dir, f"{base_name}.jsonl")
        
        print(f"Processing {rtf_file} -> {output_file} (starting at ID {current_id})")
        
        try:
            # Process the RTF file
            rtf_to_jsonl(rtf_file, output_file, current_id)
            
            # Count how many samples were created to update the ID counter
            with open(output_file, 'r', encoding='utf-8') as f:
                sample_count = sum(1 for _ in f)
            
            current_id += sample_count
            print(f"  Created {sample_count} samples, next ID: {current_id}")
            
        except Exception as e:
            print(f"Error processing {rtf_file}: {e}")
            continue

# Example usage:
rtf_dir_to_jsonl_dir(r"0_raw_data", r"1_jsonlified_raw_data")