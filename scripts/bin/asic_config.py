#!/usr/bin/env python3
"""
Generate the LibreLane config.json for a core. Macro cores listed under the
`macros:` section of the core's yml are auto-detected (gds, lef, lib views)
and added to the MACROS configuration.
"""

import json
from os import chdir, getcwd, getenv, path
from sys import argv
from scripts.python.file_parser import hdlFileParser, hdlFileType

HDL_TYPES = (hdlFileType.VERILOG, hdlFileType.SYSTEM_VERILOG, hdlFileType.VHDL)

def macro_views():
    """
    Group auto-detected macro views per macro core.
    Returns {core_name: {"gds": [...], "lef": [...], "lib": [...], "spice": [...]}}
    """
    views = {}
    for core_yml in hdlFileParser.macroCores:
        core_name = path.basename(core_yml).rsplit(".", 1)[0]
        core_dir = path.dirname(core_yml)
        core_views = {"gds": [], "lef": [], "lib": [], "spice": []}
        for f in hdlFileParser.macroFiles:
            if core_dir in f.path:
                ext = f.file_type.value
                core_views[ext].append(f.path)
        views[core_name] = core_views
    return views

def main():
    project_name = argv[1].strip('/')
    work_dir = f"{getenv('PROJECT_ROOT')}/cores/{project_name}"
    hdlFileParser.parse_files_from_config(f"{work_dir}/{project_name}.yml")

    sources = [f.path for f in hdlFileParser.hdlFiles if f.file_type in HDL_TYPES]
    sdc = [f.path for f in hdlFileParser.hdlFiles if f.file_type == hdlFileType.SDC]

    config = {}
    config_path = f"{work_dir}/synth/asic/config.json"
    if path.isfile(config_path):
        config = json.load(open(config_path))

    config.update({
        "DESIGN_NAME": project_name,
        "VERILOG_FILES": sources,
    })
    if getenv("PDK_ROOT"):
        config["PDK_ROOT"] = getenv("PDK_ROOT")
    if getenv("PDK"):
        config["PDK"] = getenv("PDK")
    for key in ("PDK_ROOT", "PDK"):
        if not config.get(key):
            config.pop(key, None)
    if sdc:
        config["FALLBACK_SDC"] = sdc[0]
    top_ports = getenv("CLOCK_PORT", "")
    if top_ports:
        config["CLOCK_PORT"] = top_ports

    macros = {}
    for name, core_views in macro_views().items():
        if not any(core_views[ext] for ext in ("gds", "lef", "lib")):
            continue
        macros[name] = {}
        if core_views["gds"]:
            macros[name]["gds"] = core_views["gds"]
        if core_views["lef"]:
            macros[name]["lef"] = core_views["lef"]
        if core_views["lib"]:
            # lib files are keyed by timing corner (wildcard = all corners)
            macros[name]["lib"] = {"*": core_views["lib"]}
        if core_views["spice"]:
            macros[name]["spice"] = core_views["spice"]
    if macros:
        config["MACROS"] = macros

    with open(config_path, 'w') as f:
        json.dump(config, f, indent=2)
    print(f"Generated {config_path}")
    if macros:
        print(f"  macros: {list(macros.keys())}")

if __name__ == "__main__":
    main()
