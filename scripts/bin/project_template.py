#!/usr/bin/env python3
from os import mkdir, chdir, getcwd, listdir, getenv, environ, makedirs
from sys import argv
from subprocess import run
import argparse
import json
from scripts.python.remove_project import rm_dir
from scripts.python.file_parser import hdlFileParser

def write_yml(name, files, dependencies=None):
    with open(f"{getcwd()}/{name}.yml", 'w') as f:
        f.write("#%SimplAPI=1.0\n\n")
        f.write(f"name: {name}\n")
        if dependencies:
            f.write(f"dependencies:\n")
            for dep in dependencies:
                f.write(f"- {dep}\n")
        f.write("\n")
        f.write("files:\n")
        for file in files:
            f.write(f"- {file}\n")


TT_YAML_VERSION = 6

TT_PINOUT_DIGITAL = """pinout:
  # Inputs
  ui[0]: ""
  ui[1]: ""
  ui[2]: ""
  ui[3]: ""
  ui[4]: ""
  ui[5]: ""
  ui[6]: ""
  ui[7]: ""

  # Outputs
  uo[0]: ""
  uo[1]: ""
  uo[2]: ""
  uo[3]: ""
  uo[4]: ""
  uo[5]: ""
  uo[6]: ""
  uo[7]: ""

  # Bidirectional pins
  uio[0]: ""
  uio[1]: ""
  uio[2]: ""
  uio[3]: ""
  uio[4]: ""
  uio[5]: ""
  uio[6]: ""
  uio[7]: ""
"""

TT_PINOUT_ANALOG = TT_PINOUT_DIGITAL + """
  # Analog pins - make sure to also set "analog_pins" above, else the pins won't be connected
  ua[0]: ""
  ua[1]: ""
  ua[2]: ""
  ua[3]: ""
  ua[4]: ""
  ua[5]: ""
"""


def write_tt_docs(name, kind, analog_pins=0):
    """Datasheet skeleton required by TT's docs action."""
    makedirs("docs", exist_ok=True)
    with open(f"{getcwd()}/docs/info.md", 'w') as f:
        f.write(f"## {name} ({kind} Tiny Tapeout project)\n\n")
        f.write("## How it works\n\nExplain how your project works\n\n")
        f.write("## How to test\n\nExplain how to use your project\n\n")
        f.write("## External hardware\n\nList external hardware used in your project (e.g. PMOD, LED display, etc), if any\n")


def scaffold_tt_digital(name):
    """Tiny Tapeout digital top: tt_um_<name> with the fixed ui/uo/uio interface."""
    makedirs("tt/rtl", exist_ok=True)
    makedirs("tt/docs", exist_ok=True)
    chdir("tt")
    top = f"tt_um_{name}"
    with open(f"rtl/{top}.sv", 'w') as f:
        f.write(f"""/*
 * Tiny Tapeout digital top for '{name}'.
 * Submission: copy tt/ into a Tiny Tapeout HDL template repo (ttihp-* or ttsky130-*),
 * list rtl/{top}.sv in info.yaml's source_files, and map the core's ports below.
 * TT hardens the RTL itself - do not submit your own GDS for digital designs.
 */

`default_nettype none

module {top} (
    input  wire [7:0] ui_in,    // Dedicated inputs
    output wire [7:0] uo_out,   // Dedicated outputs
    input  wire [7:0] uio_in,   // IOs: Input path
    output wire [7:0] uio_out,  // IOs: Output path
    output wire [7:0] uio_oe,   // IOs: Enable path (active high: 0=input, 1=output)
    input  wire       ena,      // always 1 when the design is powered, so you can ignore it
    input  wire       clk,      // clock
    input  wire       rst_n     // reset_n - low to reset
);

    // TODO: instantiate '{name}' and map its ports, e.g.:
    //
    // {name} core (
    //     .clk   (clk),
    //     .rst_n (rst_n),
    //     .enable(ui_in[0]),      // inputs -> ui_in, in declaration order
    //     .out   (uo_out[0])      // outputs -> uo_out; spare pins -> uio
    // );
    //
    // Keep info.yaml's pinout: section in sync with this mapping.

endmodule

`default_nettype wire
""")
    with open("info.yaml", 'w') as f:
        f.write("""# Tiny Tapeout project information
project:
  title:        ""
  author:       ""
  discord:      ""
  description:  ""
""")
        f.write(f'  language:     "Verilog" # the HDL you used\n')
        f.write(f'  clock_hz:     0       # Clock frequency in Hz (or 0 if not applicable)\n\n')
        f.write(f'  # How many tiles your design occupies? A single tile is about 160x100 uM.\n')
        f.write(f'  tiles: "1x1"          # Valid values for digital projects: 1x1, 1x2, 2x2, 2x3, 3x2, 4x2, 6x2\n\n')
        f.write(f'  # Your top module name must start with "tt_um_".\n')
        f.write(f'  top_module:  "{top}"\n\n')
        f.write(f'  # List your project\'s source files here. Source files must be in ./src\n')
        f.write(f'  source_files:\n')
        f.write(f'    - "rtl/{top}.sv"\n')
        f.write(f'    - "rtl/{name}.sv"\n\n')
        f.write("# The pinout of your project. Leave unused pins blank. DO NOT delete or add any pins.\n")
        f.write(TT_PINOUT_DIGITAL)
        f.write(f"\n# Do not change!\nyaml_version: {TT_YAML_VERSION}\n")
    write_tt_docs(name, "digital")
    chdir("..")
    return [f"tt/rtl/{top}.sv"]


def scaffold_tt_analog(name):
    """Tiny Tapeout analog/mixed top: analog interface, digital part as a verilog stub."""
    makedirs("tt/rtl", exist_ok=True)
    makedirs("tt/docs", exist_ok=True)
    chdir("tt")
    top = f"tt_um_{name}"
    with open(f"rtl/{top}.v", 'w') as f:
        f.write(f"""/*
 * Tiny Tapeout analog/mixed-signal top for '{name}'.
 * Submission: copy tt/ into an analog template repo (ttihp-analog-template or
 * ttsky-analog-template) and follow that template's custom-GDS instructions.
 * The digital part is instantiated from rtl/{name}_stub.v.
 */

`default_nettype none

module {top} (
    input  wire       VGND,
    input  wire       VDPWR,    // 1.8v power supply
//    input  wire       VAPWR,    // 3.3v power supply; set uses_vapwr: true in info.yaml
    input  wire [7:0] ui_in,    // Dedicated inputs
    output wire [7:0] uo_out,   // Dedicated outputs
    input  wire [7:0] uio_in,   // IOs: Input path
    output wire [7:0] uio_out,  // IOs: Output path
    output wire [7:0] uio_oe,   // IOs: Enable path (active high: 0=input, 1=output)
    inout  wire [7:0] ua,       // Analog pins, only ua[5:0] can be used
    input  wire       ena,      // always 1 when the design is powered, so you can ignore it
    input  wire       clk,      // clock
    input  wire       rst_n     // reset_n - low to reset
);

    // Digital part (stub in rtl/{name}_stub.v). Map the stub's ports here, e.g.:
    //
    // {name}_stub digital_part (
    //     .clk   (clk),
    //     .rst_n (rst_n),
    //     .enable(ui_in[0]),
    //     .out   (uo_out[0])
    // );

    // Analog part: connect ua[5:0] to your analog blocks here (custom GDS path).

endmodule

`default_nettype wire
""")
    with open(f"rtl/{name}_stub.v", 'w') as f:
        f.write(f"""/*
 * Stub of the digital portion of '{name}', instantiated by the Tiny Tapeout
 * analog top ({top}). Fill in the ports of your digital logic and its
 * implementation (or replace this file with an instantiation of the real core).
 */

`default_nettype none

module {name}_stub (
    input  wire clk,
    input  wire rst_n
    // TODO: digital ports
);

    // TODO: digital logic

endmodule

`default_nettype wire
""")
    with open("info.yaml", 'w') as f:
        f.write("""# Tiny Tapeout project information
project:
  title:        ""
  author:       ""
  discord:      ""
  description:  ""
""")
        f.write(f'  language:     "Analog" # other examples include Verilog, Amaranth, VHDL, etc\n')
        f.write(f'  clock_hz:     0       # Clock frequency in Hz (or 0 if not applicable)\n\n')
        f.write(f'  # How many tiles your design occupies? A single tile is about 167x108 uM.\n')
        f.write(f'  tiles: "1x2"          # Valid values for analog projects: 1x2, 2x2\n\n')
        f.write(f'  # How many analog pins does your project use?\n')
        f.write(f'  analog_pins: 2        # Valid values: 0 to 6\n')
        f.write(f'  uses_vapwr: false       # Set to true if your project uses second analog power supply (VAPWR) in addition to 1.8V (VDPWR)\n\n')
        f.write(f'  # Your top module name must start with "tt_um_". Make it unique by including your github username:\n')
        f.write(f'  top_module:  "{top}"\n\n')
        f.write(f'  # List your project\'s source files here. Source files must be in ./src and you must list each source file separately, one per line:\n')
        f.write(f'  source_files:\n')
        f.write(f'    - "rtl/{top}.v"\n')
        f.write(f'    - "rtl/{name}_stub.v"\n\n')
        f.write("# The pinout of your project. Leave unused pins blank. DO NOT delete or add any pins.\n")
        f.write("# This section is for the datasheet/website. Use descriptive names (e.g., RX, TX, MOSI, SCL, SEG_A, etc.).\n")
        f.write(TT_PINOUT_ANALOG)
        f.write(f"\n# Do not change!\nyaml_version: {TT_YAML_VERSION}\n")
    write_tt_docs(name, "analog/mixed-signal")
    chdir("..")
    return [f"tt/rtl/{top}.v", f"tt/rtl/{name}_stub.v"]

def clone_external(external, project_root):
    repos = []
    chdir(getenv("PROJECT_ROOT"))
    makedirs("external", exist_ok=True)
    chdir("external")
    for repo in external.split(","):
        if repo in listdir(getcwd()):
            continue
        run(f"git clone https://github.com/Niels5931/{repo}.git", shell=True)
    chdir(getenv("PROJECT_ROOT"))
    for repo in external.split(","):
        repos.append(f"../../external/{repo}/cores/{repo}/{repo}.yml")
    chdir(f"{project_root}/cores")
    return repos

def scaffold_digital(name, ext):
    mkdir('rtl')
    mkdir('sim')
    makedirs('synth/asic')
    makedirs('synth/fpga/syn')
    open(f"{getcwd()}/rtl/{name}{ext}", 'w')
    open(f"{getcwd()}/sim/{name}_tb{ext}", 'w')
    # starter asic constraints
    with open(f"{getcwd()}/synth/asic/{name}.sdc", 'w') as f:
        f.write(f"# Timing constraints for {name}\n")
        f.write(f"create_clock -name clk -period 10.0 [get_ports {{clk_*}}]\n")
    # starter librelane config
    config = {
        "DESIGN_NAME": name,
        "CLOCK_PORT": "clk",
        "PDK_ROOT": getenv("PDK_ROOT", ""),
        "PDK": getenv("PDK", ""),
    }
    with open(f"{getcwd()}/synth/asic/config.json", 'w') as f:
        json.dump(config, f, indent=2)
    return [f"rtl/{name}{ext}", f"synth/asic/{name}.sdc"]

def spice_includes(deps):
    """Return .include lines for spice subckts of dependency cores."""
    from os.path import isfile
    includes = []
    for dep_yml in deps:
        dep_name = dep_yml.split("/")[-1].rsplit(".", 1)[0]
        # testbench lives in <core>/spice/, deps live in ../<dep>/spice/
        inc = f"../../{dep_name}/spice/{dep_name}.spice"
        if isfile(f"../{dep_name}/spice/{dep_name}.spice"):
            includes.append(inc)
        else:
            print(f"note: no spice view for dependency '{dep_name}' yet, add an .include once it exists")
    return includes

def scaffold_analog(name, deps=None):
    mkdir('spice')
    mkdir('schem')
    mkdir('layout')
    # starter spice testbench
    with open(f"{getcwd()}/spice/{name}.spice", 'w') as f:
        f.write(f"* {name} testbench\n")
        for inc in spice_includes(deps or []):
            f.write(f".include '{inc}'\n")
        f.write(f"\n.control\ntran 1n 100n\nplot v(out)\n.endc\n")
        f.write(f".end\n")
    # starter schematic
    open(f"{getcwd()}/schem/{name}.sch", 'w')
    return [f"spice/{name}.spice"]

def scaffold_mixed(name, ext, deps=None):
    mkdir('rtl')
    mkdir('sim')
    mkdir('spice')
    mkdir('schem')
    makedirs('synth/asic')
    open(f"{getcwd()}/rtl/{name}{ext}", 'w')
    open(f"{getcwd()}/sim/{name}_tb{ext}", 'w')
    with open(f"{getcwd()}/spice/{name}.spice", 'w') as f:
        f.write(f"* {name} analog subcircuits\n")
        for inc in spice_includes(deps or []):
            f.write(f".include '{inc}'\n")
        f.write(f".end\n")
    open(f"{getcwd()}/schem/{name}.sch", 'w')
    with open(f"{getcwd()}/synth/asic/{name}.sdc", 'w') as f:
        f.write(f"# Timing constraints for {name}\n")
        f.write(f"create_clock -name clk -period 10.0 [get_ports {{clk_*}}]\n")
    config = {
        "DESIGN_NAME": name,
        "CLOCK_PORT": "clk",
        "PDK_ROOT": getenv("PDK_ROOT", ""),
        "PDK": getenv("PDK", ""),
    }
    with open(f"{getcwd()}/synth/asic/config.json", 'w') as f:
        json.dump(config, f, indent=2)
    return [f"rtl/{name}{ext}", f"spice/{name}.spice", f"synth/asic/{name}.sdc"]

def main():

    argparser = argparse.ArgumentParser(description="Create a new project template")
    argparser.add_argument("project_name", help="Name of the project")
    kind = argparser.add_mutually_exclusive_group(required=True)
    kind.add_argument("--digital", action="store_true", help="Digital core: RTL, simulation and synthesis (asic + fpga)")
    kind.add_argument("--analog", action="store_true", help="Analog core: spice, schematics and layout")
    kind.add_argument("--mixed", action="store_true", help="Mixed-signal core: RTL, simulation, spice and asic synthesis")
    argparser.add_argument("--tt", action="store_true", help="Also generate a Tiny Tapeout top (tt/): digital interface for --digital, analog interface with a verilog stub for --analog/--mixed")
    argparser.add_argument("-d", "--dependencies", nargs='+', help="List of dependencies")
    argparser.add_argument("-t", help="File extension for the top-level file", default=".sv")
    argparser.add_argument("-x","--external", dest="external", type=str, help="Git repo names. Will clone submodules from github.com/Niels5931/<git_repo>")
    args = argparser.parse_args()

    if "cores" not in listdir(getcwd()):
        mkdir("cores")

    project_root = getenv("PROJECT_ROOT")
    # Get the name of the project from the command line
    project_name = args.project_name
    # check if the project directory exists
    if project_name in listdir(getcwd()+"/cores"):
        rm_dir(f"{getcwd()}/cores/{project_name}")
    # Create the project directory
    chdir(f"{project_root}/cores")
    mkdir(project_name)
    chdir(project_name)

    dependencies = []
    if args.dependencies:
        dependencies = [f"../{dep}/{dep}.yml" for dep in args.dependencies]
    if args.external:
        dependencies += clone_external(args.external, project_root)

    tt_files = []
    if args.digital:
        files = scaffold_digital(project_name, args.t)
    elif args.analog:
        files = scaffold_analog(project_name, dependencies)
    else:
        files = scaffold_mixed(project_name, args.t, dependencies)

    if args.tt:
        tt_files = scaffold_tt_digital(project_name) if args.digital else scaffold_tt_analog(project_name)

    write_yml(project_name, files + tt_files, dependencies or None)

    if args.dependencies:
        environ["PROJECT_NAME"] = project_name
        hdlFileParser.parse_deps_from_config(f"{getcwd()}/")

    print(hdlFileParser.topHdlFiles)

if __name__ == '__main__':
    main()
