#!/usr/bin/env python3
"""
Excalidraw Icon Extractor — 从 .excalidrawlib 提取图标元素

用法:
  # 列出某个库的所有图标
  python3 excalidraw-icon-extract.py --list stick-figures

  # 列出所有库
  python3 excalidraw-icon-extract.py --list-all

  # 提取图标到 JSON（可直接嵌入 .excalidraw 的 elements 数组）
  python3 excalidraw-icon-extract.py stick-figures 0 --x 500 --y 300

  # 提取并缩放
  python3 excalidraw-icon-extract.py stick-figures 0 --x 500 --y 300 --scale 0.5

  # 提取多个图标
  python3 excalidraw-icon-extract.py stick-figures 0,1,2 --x 100,400,700 --y 300,300,300
"""

import json
import sys
import os
import argparse
import uuid
import copy

ICONS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")


def load_library(lib_name: str) -> list[list[dict]]:
    """Load a library and return normalized list of element groups."""
    filepath = os.path.join(ICONS_DIR, f"{lib_name}.excalidrawlib")
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Library not found: {filepath}")

    with open(filepath) as f:
        data = json.load(f)

    version = data.get("version", 1)
    if version == 2:
        return [item.get("elements", []) for item in data.get("libraryItems", [])]
    else:
        return data.get("library", [])


def extract_icon(lib_name: str, icon_index: int, target_x: float = 0, target_y: float = 0, scale: float = 1.0, group_id: str = None) -> list[dict]:
    """Extract an icon's elements, repositioned to target coordinates."""
    items = load_library(lib_name)
    if icon_index >= len(items):
        raise IndexError(f"Icon index {icon_index} out of range (library has {len(items)} icons)")

    elements = copy.deepcopy(items[icon_index])
    if not elements:
        return []

    # Calculate current bounding box
    min_x = min(e["x"] for e in elements)
    min_y = min(e["y"] for e in elements)

    # Generate new group ID for all elements
    if group_id is None:
        group_id = str(uuid.uuid4())[:20]

    for e in elements:
        # Reposition: normalize to origin then move to target
        e["x"] = (e["x"] - min_x) * scale + target_x
        e["y"] = (e["y"] - min_y) * scale + target_y

        # Scale dimensions
        if scale != 1.0:
            if "width" in e:
                e["width"] *= scale
            if "height" in e:
                e["height"] *= scale
            if "fontSize" in e:
                e["fontSize"] *= scale
            if "points" in e:
                e["points"] = [[p[0] * scale, p[1] * scale] for p in e["points"]]

        # Generate new unique ID to avoid conflicts
        e["id"] = str(uuid.uuid4())[:20]

        # Add to a shared group
        if "groupIds" not in e:
            e["groupIds"] = []
        e["groupIds"].append(group_id)

        # Clean up fields for compatibility
        e["boundElements"] = None
        e["updated"] = 1
        if "frameId" in e:
            del e["frameId"]
        if "index" in e:
            del e["index"]

    return elements


def list_library(lib_name: str):
    """Print all icons in a library."""
    items = load_library(lib_name)
    print(f"\n{lib_name} ({len(items)} icons):")
    for i, elements in enumerate(items):
        types = list(set(e["type"] for e in elements))
        texts = [e.get("text", "").strip() for e in elements if e.get("type") == "text" and e.get("text", "").strip()]

        xs = [e["x"] for e in elements]
        ys = [e["y"] for e in elements]
        ws = [e.get("width", 0) for e in elements]
        hs = [e.get("height", 0) for e in elements]
        bbox_w = max(x + w for x, w in zip(xs, ws)) - min(xs) if xs else 0
        bbox_h = max(y + h for y, h in zip(ys, hs)) - min(ys) if ys else 0

        label = ", ".join(texts[:3]) if texts else f"({', '.join(types[:3])})"
        print(f"  [{i}] {len(elements)}el | ~{int(bbox_w)}x{int(bbox_h)}px | {label}")


def list_all():
    """List all available libraries."""
    print("\nAvailable icon libraries:")
    for filename in sorted(os.listdir(ICONS_DIR)):
        if filename.endswith(".excalidrawlib"):
            name = filename.replace(".excalidrawlib", "")
            items = load_library(name)
            print(f"  {name}: {len(items)} icons")


def main():
    parser = argparse.ArgumentParser(description="Extract icons from Excalidraw libraries")
    parser.add_argument("library", nargs="?", help="Library name")
    parser.add_argument("icons", nargs="?", help="Icon index or comma-separated indices")
    parser.add_argument("--list", action="store_true", help="List icons in library")
    parser.add_argument("--list-all", action="store_true", help="List all libraries")
    parser.add_argument("--x", default="0", help="Target X (comma-separated for multiple)")
    parser.add_argument("--y", default="0", help="Target Y (comma-separated for multiple)")
    parser.add_argument("--scale", type=float, default=1.0, help="Scale factor")
    parser.add_argument("--output", "-o", help="Output JSON file (default: stdout)")

    args = parser.parse_args()

    if args.list_all:
        list_all()
        return

    if not args.library:
        parser.print_help()
        return

    if args.list:
        list_library(args.library)
        return

    if not args.icons:
        list_library(args.library)
        return

    # Extract icons
    indices = [int(i) for i in args.icons.split(",")]
    xs = [float(x) for x in args.x.split(",")]
    ys = [float(y) for y in args.y.split(",")]

    # Pad coordinates if fewer than indices
    while len(xs) < len(indices):
        xs.append(xs[-1] + 200)
    while len(ys) < len(indices):
        ys.append(ys[-1])

    all_elements = []
    for idx, x, y in zip(indices, xs, ys):
        elements = extract_icon(args.library, idx, x, y, args.scale)
        all_elements.extend(elements)

    output = json.dumps(all_elements, indent=2, ensure_ascii=False)

    if args.output:
        with open(args.output, "w") as f:
            f.write(output)
        print(f"✓ Extracted {len(all_elements)} elements to {args.output}", file=sys.stderr)
    else:
        print(output)


if __name__ == "__main__":
    main()
