import struct
import sys
from pathlib import Path


def read_node(blob, offset, path):
    if offset + 8 > len(blob):
        raise ValueError("truncated node header")
    property_count, child_count = struct.unpack_from("<II", blob, offset)
    offset += 8
    properties = {}
    for _ in range(property_count):
        if offset + 36 > len(blob):
            raise ValueError("truncated property header")
        raw_name, length = struct.unpack_from("<32sI", blob, offset)
        offset += 36
        end = offset + length
        if end > len(blob):
            raise ValueError("truncated property value")
        name = raw_name.split(b"\0", 1)[0].decode("ascii")
        properties[name] = blob[offset:end]
        offset = (end + 3) & ~3
    children = {}
    for _ in range(child_count):
        child, offset = read_node(blob, offset, path)
        name = child["properties"].get("name", b"").rstrip(b"\0").decode("ascii")
        if not name:
            raise ValueError("child has no name property")
        children[name] = child
    return {"path": path, "properties": properties, "children": children}, offset


def get_node(root, path):
    current = root
    for name in path.strip("/").split("/"):
        if name:
            current = current["children"][name]
    return current


def u64(node, name):
    value = node["properties"].get(name)
    if value is None or len(value) != 8:
        raise ValueError(f"{node['path']}: {name} is not a u64")
    return struct.unpack("<Q", value)[0]


def main():
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        r"E:\ipados\out\gaokun3\device-tree\gaokun3.adt"
    )
    blob = source.read_bytes()
    root, end = read_node(blob, 0, "/device-tree")
    if end != len(blob):
        raise ValueError(f"trailing bytes after ADT: {len(blob) - end}")
    if root["properties"].get("name") != b"device-tree\0":
        raise ValueError("root name is not device-tree")
    chosen = get_node(root, "chosen")
    dram_base = u64(chosen, "dram-base")
    dram_size = u64(chosen, "dram-size")
    cpus = get_node(root, "cpus")
    cpu_nodes = [node for name, node in cpus["children"].items() if name.startswith("cpu")]
    if len(cpu_nodes) != 8:
        raise ValueError(f"expected 8 CPU nodes, found {len(cpu_nodes)}")
    psci = get_node(root, "psci")
    if psci["properties"].get("method") != b"smc\0":
        raise ValueError("PSCI method is not smc")
    intc = get_node(root, "arm-io/intc")
    if b"arm,gic-v3\0" not in intc["properties"].get("compatible", b""):
        raise ValueError("GICv3 compatible string is missing")
    framebuffer = get_node(root, "arm-io")["children"].get("framebuffer")
    print(f"ADT_VALID {source} {len(blob)} bytes")
    print(f"CPU_COUNT {len(cpu_nodes)}")
    print(f"DRAM_BASE 0x{dram_base:x}")
    print(f"DRAM_SIZE 0x{dram_size:x}")
    print("PSCI smc")
    print("GIC arm,gic-v3")
    print("FRAMEBUFFER present" if framebuffer is not None else "FRAMEBUFFER absent")


if __name__ == "__main__":
    main()
