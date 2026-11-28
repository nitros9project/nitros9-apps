#!/usr/bin/env python3
import importlib.util
from pathlib import Path
repo=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('vbcc',repo/'build-support/vbcc.py');vbcc=importlib.util.module_from_spec(spec);spec.loader.exec_module(vbcc)
tc=vbcc.Toolchain(repo/'build-support/vbcc/out');out=tc.out/'sortexec';out.mkdir(exist_ok=True)
runtime=tc.build_runtime();obj=tc.compile(Path(__file__).with_name('launch.c'),out/'launch.o');tc.link([obj,tc.archive(runtime,'apps')],'sortexec',out)

out=tc.out/"sortwatch";out.mkdir(exist_ok=True)
obj=tc.compile(Path(__file__).with_name("interactive.c"),out/"interactive.o");tc.link([obj,tc.archive(runtime,"apps")],"sortwatch",out)
