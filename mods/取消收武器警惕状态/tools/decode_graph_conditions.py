"""Decode verified PAAC condition expressions; offline only, no patching.

Layout traced through 2267EF0/2372B40. Native results: 0 passes, 1 fails,
2 is unavailable. Operators are named by their behavior on 0/1 only.
Leaf names and resource transition direction are not inferred from names.
"""
import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OPS = {0x273: ('AND', 2), 0x274: ('OR', 2), 0x275: ('NOT', 1)}


def uint(data, offset, fmt='<I'):
    if offset < 0 or offset + struct.calcsize(fmt) > len(data):
        raise ValueError('Outside source')
    return struct.unpack_from(fmt, data, offset)[0]


def expression(tokens):
    def take(pos, depth=0):
        if pos >= len(tokens) or depth > 64:
            raise ValueError('Truncated/deep expression')
        token = tokens[pos]; code = token['opcode']; pos += 1
        if code in OPS:
            name, count = OPS[code]; children = []
            for _ in range(count):
                child, pos = take(pos, depth + 1); children.append(child)
            return {'operator': name, 'children': children}, pos
        if code >= 0x272:
            raise ValueError('Unknown operator')
        return {'leaf': hex(code), 'payload_hex': token['payload_hex']}, pos
    if not tokens:
        return None
    tree, end = take(0)
    if end != len(tokens):
        raise ValueError('Trailing tokens')
    return tree


def decode_chart(chart, mapped):
    source = next((ROOT/'research/extracted').rglob(chart['chart'].split('/')[-1]+'.paac'))
    data = source.read_bytes()
    raw = bytes.fromhex(chart['rows'][0]['raw'])
    offsets = [i for i in range(len(data)) if data.startswith(raw, i)]
    if len(offsets) != 1:
        raise ValueError('Ambiguous graph anchor')
    base = int(chart['rows'][0]['graph'], 16) - offsets[0]
    header = bytes.fromhex(chart['rows'][0]['package_header_100'])
    ptr = lambda offset: uint(header, offset-0x100, '<Q') - base
    words, indices, directs, inputs = map(ptr, [0x110, 0x128, 0x138, 0x158])
    word_bytes = uint(header, 0x18)
    index_count = uint(header, 0x20)  # package+120; +130 is direct record count.
    all_offsets = [uint(data, indices+i*2, '<H')*4 for i in range(index_count)]
    unique_offsets = sorted(set(all_offsets))
    boundaries = dict(zip(unique_offsets, unique_offsets[1:]+[word_bytes]))
    if any(i >= word_bytes for i in unique_offsets):
        raise ValueError('Condition index exceeds word data')
    def decode_link(raw):
        start = uint(raw, 0x24, '<H'); count = raw[0x2a]
        if start + count > index_count:
            raise ValueError('Condition span exceeds index table')
        tokens = []
        for index in range(start, start+count):
            off = all_offsets[index]; end = boundaries[off]
            opcode = uint(data, words+off)
            if end-off > 256 or end-off < 4:
                raise ValueError('Unexpected token size')
            tokens.append({'index': index, 'file_offset': words+off,
                           'opcode': opcode, 'payload_hex': data[words+off+4:words+end].hex()})
        return {'start': start, 'count': count, 'tokens': tokens, 'expression': expression(tokens)}
    graphs = []
    for off in sorted({x['graph_offset'] for x in mapped['entries']}):
        graph = data[off:off+0x118]
        first, count = uint(graph, 0xe0, '<H'), uint(graph, 0xe4, '<H')
        records = []
        for index in range(first, first+count):
            rec = data[inputs+index*0x1c:inputs+(index+1)*0x1c]
            if len(rec) != 0x1c:
                raise ValueError('Truncated input')
            flags = rec[0x19]; ref = uint(rec, 0xc, '<H')
            row = {'input_index': index, 'flags': flags, 'reference': ref}
            if flags & 0x31 and not flags & 2:
                link = data[directs+ref*0x34:directs+(ref+1)*0x34]
                row.update({'direct_offset': directs+ref*0x34,
                            'target_hash_candidate': hex(uint(link, 0x14)),
                            'conditions': decode_link(link)})
            records.append(row)
        graphs.append({'offset': off, 'hash': hex(uint(graph, 0x18)),
                       'states': [x['index'] for x in mapped['entries'] if x['graph_offset']==off],
                       'records': records})
    return {'chart': chart['chart'], 'source': str(source.relative_to(ROOT)),
            'sha256': hashlib.sha256(data).hexdigest(), 'graphs': graphs,
            'layout': {'words': words, 'word_bytes': word_bytes, 'indices': indices,
                       'index_count': index_count, 'directs': directs, 'inputs': inputs}}


def main():
    folder = ROOT/'research/runtime_observations'
    inputs = json.loads((folder/'graph_inputs_20260908T145119580803Z.json').read_text())
    mapped = json.loads((folder/'chart_map_20260908T143139860903Z.verified.json').read_text())
    charts = [decode_chart(c, next(m for m in mapped['charts'] if m['chart']==c['chart'])) for c in inputs['charts']]
    output = ROOT/'research/decoded_graph_conditions.json'
    output.write_text(json.dumps({'scope': __doc__, 'charts': charts}, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(output), 'charts': [
        {'chart': c['chart'], 'graphs':len(c['graphs']), 'direct_links':sum('conditions' in r for g in c['graphs'] for r in g['records'])} for c in charts]}))


if __name__ == '__main__':
    main()
