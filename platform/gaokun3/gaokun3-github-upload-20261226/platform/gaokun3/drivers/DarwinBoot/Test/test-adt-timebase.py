#!/usr/bin/env python3
"""Compile and exercise DarwinBoot's running-CPU ADT timebase fixup."""
import ctypes
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

driver = Path(__file__).resolve().parents[1] / 'DarwinBootPkg/Driver'
source = '''
#include <stdint.h>
#include <stddef.h>
#include <string.h>
typedef uint8_t UINT8; typedef uint32_t UINT32; typedef uint64_t UINT64;
typedef size_t UINTN; typedef int BOOLEAN; typedef char CHAR8;
#define STATIC static
#define CONST const
#define VOID void
#define IN
#define OUT
#define TRUE 1
#define FALSE 0
#define MAX_UINTN SIZE_MAX
#define MAX_UINT32 UINT32_MAX
#define ALIGN_VALUE(a, b) (((a) + (b) - 1) & ~((b) - 1))
#define CompareMem memcmp
#define AsciiStrCmp strcmp
static const void *ScanMem8(const void *data, size_t size, int value) {
  return memchr(data, value, size);
}
static UINT32 ReadUnaligned32(const UINT32 *data) {
  UINT32 value;
  memcpy(&value, data, sizeof(value));
  return value;
}
static void WriteUnaligned32(UINT32 *data, UINT32 value) {
  memcpy(data, &value, sizeof(value));
}
static void ZeroMem(void *data, size_t size) {
  memset(data, 0, size);
}
#include "AdtTimebase.h"
int patch_timebase(UINT8 *data, UINTN size, UINT64 frequency) {
  return AdtPatchRunningCpuTimebase(data, size, frequency);
}
'''


def node(name, properties=(), children=()):
    entries = [('name', name.encode() + b'\0'), *properties]
    data = struct.pack('<II', len(entries), len(children))
    for key, value in entries:
        data += struct.pack('<32sI', key.encode(), len(value)) + value
        data += bytes(-len(value) % 4)
    return data + b''.join(children)


def cpu(name, state, timebase=bytes(4)):
    properties = [('state', state)]
    if timebase is not None:
        properties.append(('timebase-frequency', timebase))
    return node(name, properties)


def patch(library, tree, frequency):
    buffer = ctypes.create_string_buffer(tree)
    result = library.patch_timebase(ctypes.cast(buffer, ctypes.POINTER(ctypes.c_uint8)), len(tree), frequency)
    return bool(result), buffer.raw[:len(tree)]


with tempfile.TemporaryDirectory(prefix='darwinboot-timebase-') as temporary:
    work = Path(temporary)
    suffix = '.dylib' if sys.platform == 'darwin' else '.so'
    library_path = work / ('timebase' + suffix)
    (work / 'timebase.c').write_text(source)
    # ctypes loads this library into an uninstrumented Python interpreter.
    subprocess.run([
        'clang', '-Wall', '-Wextra', '-Werror', '-fsanitize=undefined', '-fsanitize-trap=undefined',
        '-shared', '-fPIC', '-I', str(driver), str(work / 'timebase.c'), '-o', str(library_path),
    ], check=True)
    library = ctypes.CDLL(str(library_path))
    library.patch_timebase.argtypes = [ctypes.POINTER(ctypes.c_uint8), ctypes.c_size_t, ctypes.c_uint64]
    library.patch_timebase.restype = ctypes.c_int

    frequency = 19_200_000
    waiting = cpu('cpu1', b'waiting\0', struct.pack('<I', 24_000_000))
    running = cpu('cpu0', b'running\0')
    tree = node('device-tree', children=[node('cpus', children=[running, waiting])])
    patched, result = patch(library, tree, frequency)
    property_start = tree.index(b'timebase-frequency\0')
    value_start = property_start + 36
    assert patched
    assert result[value_start:value_start + 4] == struct.pack('<I', frequency)
    assert result[value_start + 4:] == tree[value_start + 4:], 'the waiting CPU and following properties stay intact'

    # Property ordering does not change which running-CPU field is patched.
    reordered = node('device-tree', children=[node('cpus', children=[
        node('cpu0', [('timebase-frequency', bytes(4)), ('state', b'running\0')]), waiting,
    ])])
    patched, result = patch(library, reordered, frequency)
    property_start = reordered.index(b'timebase-frequency\0')
    assert patched and result[property_start + 36:property_start + 40] == struct.pack('<I', frequency)

    bad_cpus = node('cpus', children=[])
    bad_cases = {
        'missing cpus node': node('device-tree'),
        'missing running CPU': node('device-tree', children=[node('cpus', children=[waiting])]),
        'missing timebase property': node('device-tree', children=[node('cpus', children=[cpu('cpu0', b'running\0', None)])]),
        'wrong timebase length': node('device-tree', children=[node('cpus', children=[cpu('cpu0', b'running\0', bytes(8))])]),
        'duplicate timebase property': node('device-tree', children=[node('cpus', children=[node('cpu0', [
            ('state', b'running\0'), ('timebase-frequency', bytes(4)), ('timebase-frequency', bytes(4)),
        ])])]),
        'multiple running CPUs': node('device-tree', children=[node('cpus', children=[running, cpu('cpu2', b'running\0')])]),
        'duplicate cpus nodes': node('device-tree', children=[bad_cpus, bad_cpus]),
        'state lacks terminator': node('device-tree', children=[node('cpus', children=[cpu('cpu0', b'running')])]),
        'truncated tree': tree[:-1],
    }
    for name, invalid_tree in bad_cases.items():
        accepted, unchanged = patch(library, invalid_tree, frequency)
        assert not accepted and unchanged == invalid_tree, name

    for invalid_frequency in (0, 1 << 32, (1 << 64) - 1):
        accepted, unchanged = patch(library, tree, invalid_frequency)
        assert not accepted and unchanged == tree, f'invalid CNTFRQ_EL0 {invalid_frequency}'

    accepted, result = patch(library, tree, (1 << 32) - 1)
    assert accepted and result[value_start:value_start + 4] == struct.pack('<I', (1 << 32) - 1)

    print(f'PASS: running CPU timebase fixup, {len(bad_cases)} malformed ADT cases, and 4 frequency bounds')
