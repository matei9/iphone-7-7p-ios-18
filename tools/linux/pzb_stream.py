#!/usr/bin/env python3
"""Streaming HTTP-range ZIP member extractor (low-RAM replacement for pzb/libfragmentzip).

Usage:
  pzb_stream.py <url> <member_path> <out_file>
"""
import os
import struct
import sys
import urllib.request
import zlib


def http_range(url, start, end):
    req = urllib.request.Request(url, headers={
        'User-Agent': 'curl/8.0',
        'Range': f'bytes={start}-{end}',
    })
    with urllib.request.urlopen(req) as r:
        return r.read()


def http_head_size(url):
    req = urllib.request.Request(url, method='HEAD', headers={'User-Agent': 'curl/8.0'})
    with urllib.request.urlopen(req) as r:
        cl = r.headers.get('Content-Length')
        if not cl:
            raise RuntimeError('Server did not return Content-Length')
        return int(cl)


def find_central_dir(url, total_size):
    tail_len = min(total_size, 65536 + 128)
    tail_start = total_size - tail_len
    tail = http_range(url, tail_start, total_size - 1)

    eocd_off = tail.rfind(b'PK\x05\x06')
    if eocd_off < 0:
        raise RuntimeError('ZIP End of Central Directory not found')

    _, _, _, _, cd_size, cd_offset, _ = struct.unpack_from('<HHHHIIH', tail, eocd_off + 4)

    # Handle ZIP64 if needed
    if cd_size == 0xFFFFFFFF or cd_offset == 0xFFFFFFFF:
        loc_off = tail.rfind(b'PK\x06\x07', 0, eocd_off)
        if loc_off < 0:
            raise RuntimeError('ZIP64 EOCD locator not found')
        _, z64_eocd_offset, _ = struct.unpack_from('<IQI', tail, loc_off + 4)
        z64 = http_range(url, z64_eocd_offset, z64_eocd_offset + 55)
        if not z64.startswith(b'PK\x06\x06'):
            raise RuntimeError('Invalid ZIP64 EOCD')
        cd_size, cd_offset = struct.unpack_from('<QQ', z64, 40)

    return cd_offset, cd_size


def find_member(cd_data, target):
    pos = 0
    n = len(cd_data)
    while pos + 46 <= n:
        if cd_data[pos:pos + 4] != b'PK\x01\x02':
            break
        vals = struct.unpack_from('<4sHHHHHHIIIHHHHHII', cd_data, pos)
        method = vals[4]
        comp_size = vals[8]
        uncomp_size = vals[9]
        name_len = vals[10]
        extra_len = vals[11]
        comment_len = vals[12]
        lfh_off = vals[16]

        name_start = pos + 46
        name = cd_data[name_start:name_start + name_len].decode('utf-8', errors='replace')
        extra_start = name_start + name_len
        extra = cd_data[extra_start:extra_start + extra_len]

        if name == target:
            if comp_size == 0xFFFFFFFF or uncomp_size == 0xFFFFFFFF or lfh_off == 0xFFFFFFFF:
                ep = 0
                while ep + 4 <= len(extra):
                    hdr_id, hdr_sz = struct.unpack_from('<HH', extra, ep)
                    ep += 4
                    if hdr_id == 0x0001:
                        off = ep
                        if uncomp_size == 0xFFFFFFFF:
                            uncomp_size, = struct.unpack_from('<Q', extra, off)
                            off += 8
                        if comp_size == 0xFFFFFFFF:
                            comp_size, = struct.unpack_from('<Q', extra, off)
                            off += 8
                        if lfh_off == 0xFFFFFFFF:
                            lfh_off, = struct.unpack_from('<Q', extra, off)
                            off += 8
                        break
                    ep += hdr_sz
            return method, comp_size, uncomp_size, lfh_off

        pos = extra_start + extra_len + comment_len
    return None


def stream_extract(url, member, out_path):
    total_size = http_head_size(url)
    cd_offset, cd_size = find_central_dir(url, total_size)
    cd_data = http_range(url, cd_offset, cd_offset + cd_size - 1)
    info = find_member(cd_data, member)
    if info is None:
        raise RuntimeError(f'Member not found in remote zip: {member}')

    method, comp_size, uncomp_size, lfh_off = info
    if method not in (0, 8):
        raise RuntimeError(f'Unsupported ZIP compression method: {method}')

    lfh = http_range(url, lfh_off, lfh_off + 29)
    if not lfh.startswith(b'PK\x03\x04'):
        raise RuntimeError('Invalid local file header')
    lfh_name_len, lfh_extra_len = struct.unpack_from('<HH', lfh, 26)
    data_start = lfh_off + 30 + lfh_name_len + lfh_extra_len
    data_end = data_start + comp_size - 1

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    tmp_path = out_path + '.part'

    req = urllib.request.Request(url, headers={
        'User-Agent': 'curl/8.0',
        'Range': f'bytes={data_start}-{data_end}',
    })
    decomp = zlib.decompressobj(-15) if method == 8 else None
    done = 0
    last_pct = -1
    chunk_size = 1024 * 1024  # 1 MiB

    with urllib.request.urlopen(req) as resp, open(tmp_path, 'wb') as out:
        while True:
            chunk = resp.read(chunk_size)
            if not chunk:
                break
            done += len(chunk)
            if decomp is not None:
                out.write(decomp.decompress(chunk))
            else:
                out.write(chunk)
            if comp_size > 0:
                pct = int(done * 100 / comp_size)
                if pct != last_pct and (pct % 5 == 0 or pct == 100):
                    mb = done / (1024 * 1024)
                    tot_mb = comp_size / (1024 * 1024)
                    sys.stderr.write(f'\r  {member}: {pct:3d}% ({mb:.1f} / {tot_mb:.1f} MiB)')
                    sys.stderr.flush()
                    last_pct = pct
        if decomp is not None:
            out.write(decomp.flush())
    sys.stderr.write('\n')
    sys.stderr.flush()

    if done != comp_size:
        os.remove(tmp_path)
        raise RuntimeError(f'Short read: got {done}, expected {comp_size}')
    os.replace(tmp_path, out_path)


if __name__ == '__main__':
    if len(sys.argv) != 4:
        sys.stderr.write('usage: pzb_stream.py <url> <member> <out_file>\n')
        sys.exit(2)
    try:
        stream_extract(sys.argv[1], sys.argv[2], sys.argv[3])
    except Exception as exc:
        sys.stderr.write(f'pzb_stream: {exc}\n')
        sys.exit(1)
