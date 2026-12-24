"""Repack the pinned conda-forge shared libraries without installing Conda."""

import argparse
import gzip
import hashlib
import io
from pathlib import Path
import subprocess
import tarfile
import tempfile
from urllib.request import urlopen
import zipfile

VERSION = "2026.5"
PLATFORMS = {
    "linux": ("linux-aarch64", "linux-64"),
    "macosx": ("osx-arm64", "osx-64"),
    "windows": ("win-arm64", "win-64"),
}
# Materialize the real file under its runtime name. Only the linker's
# unversioned shaderc name needs a symlink.
LIBRARIES = {
    "linux": {
        "lib/libshaderc.so.1": "lib/libshaderc.so.1",
        "lib/libglslang.so.16.6.0": "lib/libglslang.so.16",
        "lib/libSPIRV-Tools-opt.so": "lib/libSPIRV-Tools-opt.so",
        "lib/libSPIRV-Tools.so": "lib/libSPIRV-Tools.so",
    },
    "macosx": {
        "lib/libshaderc.1.dylib": "lib/libshaderc.1.dylib",
        "lib/libglslang.16.6.0.dylib": "lib/libglslang.16.dylib",
        "lib/libSPIRV-Tools-opt.dylib": "lib/libSPIRV-Tools-opt.dylib",
        "lib/libSPIRV-Tools.dylib": "lib/libSPIRV-Tools.dylib",
        "lib/libc++.1.0.dylib": "lib/libc++.1.dylib",
    },
    "windows": {
        "Library/lib/shaderc.lib": "lib/shaderc.lib",
        "Library/bin/shaderc.dll": "bin/shaderc.dll",
        "Library/bin/SPIRV-Tools.dll": "bin/SPIRV-Tools.dll",
        "Library/bin/SPIRV-Tools-opt.dll": "bin/SPIRV-Tools-opt.dll",
    },
}


def members(package, section):
    with zipfile.ZipFile(package) as archive:
        name, = [n for n in archive.namelist() if n.startswith(section + "-")]
        data = subprocess.check_output(["zstd", "-dc"], input=archive.read(name))
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        for item in tar:
            if item.isfile():
                yield item.name, tar.extractfile(item).read()


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_bytes() != data:
        raise ValueError(f"conflicting SDK inputs for {path}")
    path.write_bytes(data)


def assemble(root, platform, cache):
    sources = Path(__file__).with_name("sources.txt").read_text().splitlines()
    used = []
    for arch, subdir in zip(("aarch64", "x86_64"), PLATFORMS[platform]):
        required = LIBRARIES[platform].copy()
        for line in sources:
            digest, url = line.split()
            if url.split("/")[-2] != subdir:
                continue
            package = cache / url.split("/")[-1]
            if not package.exists():
                with urlopen(url, timeout=120) as response:
                    package.write_bytes(response.read())
            if hashlib.sha256(package.read_bytes()).hexdigest() != digest:
                raise ValueError(f"checksum mismatch for {package}")
            used.append(line)
            component = package.name.rsplit("-", 2)[0]
            # Windows links glslang into shaderc.dll. Retain its notice too.
            notice, = [data for name, data in members(package, "info")
                       if name.startswith("info/licenses/")]
            write(root / "licenses" / (component + ".txt"), notice)
            for name, data in members(package, "pkg"):
                header = name.removeprefix("Library/")
                if header.startswith("include/shaderc/"):
                    write(root / header, data)
                elif name in required:
                    write(root / arch / required.pop(name), data)
        if required:
            raise ValueError(f"{subdir}: missing {list(required)}")
        lib = root / arch / "lib"
        if platform == "linux":
            (lib / "libshaderc.so").symlink_to("libshaderc.so.1")
        if platform == "macosx":
            (lib / "libshaderc.dylib").symlink_to("libshaderc.1.dylib")
    write(root / "licenses/SOURCES.txt", ("\n".join(used) + "\n").encode())


def normalize(item):
    item.uid = item.gid = item.mtime = 0
    item.uname = item.gname = ""
    if item.issym():
        item.mode = 0o755
    elif item.isdir() or ("/lib/" in item.name and not item.name.endswith(".lib")):
        item.mode = 0o755
    else:
        item.mode = 0o644
    return item


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path("cache"))
    parser.add_argument("--out", type=Path, default=Path("dist"))
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    args.out.mkdir(parents=True, exist_ok=True)
    for platform in PLATFORMS:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / f"shaderc-{VERSION}"
            assemble(root, platform, args.cache)
            output = args.out / f"{root.name}-{platform}.tar.gz"
            with gzip.GzipFile(str(output), "wb", mtime=0) as stream:
                with tarfile.open(fileobj=stream, mode="w") as tar:
                    tar.add(root, arcname=root.name, filter=normalize)
            digest = hashlib.sha256(output.read_bytes()).hexdigest()
            line = f"{digest}  {output.name}"
            output.with_suffix(".gz.sha256").write_text(line + "\n")
            print(line)


if __name__ == "__main__":
    main()
