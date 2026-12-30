#!/usr/bin/env python3
# tools/ci/host.py
# Prints the target of this machine, as the tool
# names it, with musl on Linux. SNDL_HOST names it
# where Python runs under emulation and cannot say.
import os
import platform
import sys

arch = platform.machine().lower()
arch = {"x86_64": "x64", "amd64": "x64", "aarch64": "arm64",
        "arm64": "arm64"}.get(arch, arch)
system = {"linux": "linux", "darwin": "macos",
          "win32": "windows"}.get(sys.platform, sys.platform)
print(os.environ.get("SNDL_HOST") or "%s-%s%s" % (system, arch, "-musl" if system == "linux" else ""))
