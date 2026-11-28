#!/usr/bin/env python3
"""Build the VBCC native test launcher using the shared application runtime."""
import importlib.util
from pathlib import Path
repo=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('apps_vbcc',repo/'build-support/vbcc.py')
vbcc=importlib.util.module_from_spec(spec);spec.loader.exec_module(vbcc)
tc=vbcc.Toolchain(repo/'build-support/vbcc/out')
out=tc.out/'uuexec';out.mkdir(exist_ok=True)
runtime=tc.build_runtime()
obj=tc.compile(Path(__file__).with_name('launch.c'),out/'launch.o')
tc.link([obj,tc.archive(runtime,'apps')],'uuexec',out)
