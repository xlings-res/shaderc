# shaderc

shaderc 2026.3 repacked from conda-forge as a relocatable payload.

Programs: `glslc`, `spirv-as`, `spirv-dis`, `spirv-link`, `spirv-opt`, `spirv-val`.
Libraries: shaderc, glslang 16.5.0 and SPIRV-Tools 2026.3, private to the payload.

Every object carries `DT_RPATH` (not `DT_RUNPATH`): a non-empty `RUNPATH` on a
dlopen'd object switches off the caller's inherited `RPATH` for that object's own
dependencies. Sources and licence texts are recorded in `PROVENANCE.md` and
`licenses/` inside the archive.

## Shaderc 2026.5 shared SDK

Build the three SDK archives on a Unix host with Python 3.10+ and the
`zstd` command. The script downloads the pinned conda-forge inputs into
`cache/` and verifies each digest before unpacking. It needs no Conda
installation or target compiler.

```sh
python3 sdk/repack.py
(cd dist && sha256sum -c *.sha256)
```

Use `--cache DIR` for an existing set of downloaded packages and `--out DIR`
to change the output directory. The script normalizes timestamps, ownership
and permissions. Use the same Python and zlib builds to compare compressed
bytes across hosts.

Each `shaderc-2026.5-<platform>.tar.gz` contains a `shaderc-2026.5/` directory
with shared `include/shaderc/` headers and `licenses/` notices. The latter
includes the input URLs and checksums in `SOURCES.txt`. Select the target's
`x86_64/` or `aarch64/` directory within that root.

| Platform | Link from | Deploy together |
| --- | --- | --- |
| linux | `lib/libshaderc.so` | The versioned shaderc and glslang libraries and both SPIRV-Tools libraries in `lib/`. Requires glibc and the GCC C++ runtime. |
| macosx | `lib/libshaderc.dylib` | The dylibs in `lib/`, including libc++. Add the deployed directory to the executable's rpath. |
| windows | `lib/shaderc.lib` | Place the three DLLs from `bin/` beside the executable. Use the Microsoft Visual C++ v14 runtime (14.44.35211 or newer) for the target and define `SHADERC_SHAREDLIB` when compiling. |

The SDK packages Shaderc and SPIRV-Tools 2026.5, glslang 16.6.0 and, on
macOS, libc++ 23.1.7. The SDK archive names are separate from the
architecture-specific command-line tool archives.
