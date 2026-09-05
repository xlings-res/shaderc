# shaderc

shaderc 2026.3 repacked from conda-forge as a relocatable payload.

Programs: `glslc`, `spirv-as`, `spirv-dis`, `spirv-link`, `spirv-opt`, `spirv-val`.
Libraries: shaderc, glslang 16.5.0 and SPIRV-Tools 2026.3, private to the payload.

Every object carries `DT_RPATH` (not `DT_RUNPATH`): a non-empty `RUNPATH` on a
dlopen'd object switches off the caller's inherited `RPATH` for that object's own
dependencies. Sources and licence texts are recorded in `PROVENANCE.md` and
`licenses/` inside the archive.
