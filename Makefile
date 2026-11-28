TARGET ?= $(basename $(notdir $(word 1,$(wildcard cores/*/*.yml) $(wildcard cores/*/*.yaml))))
ifeq ($(strip $(TARGET)),)
TARGET := $(PROJECT_NAME)
endif
VENV_NAME?=_env
LIBRELANE?=$(HOME)/work/phd/agentic-shit/librelane/bin/librelane
PDK?=ihp-sg13g2
PDK_ROOT?=$(HOME)/.ciel
SHELL := /bin/bash

setup:
	echo "Setting up environment for project $(basename "$(PWD)")"
	echo "source $(PWD)/$(VENV_NAME)/bin/activate" >> source_simpl
	python3 -m venv $(VENV_NAME)/
	source $(VENV_NAME)/bin/activate && \
	pip install --upgrade pip && \
	pip install cocotb pyuvm pytest

sim:
	echo "Running simulation of $(TARGET)"
	cd cores/$(TARGET)/sim && simpl xsim

project:
	echo "Creating project for $(TARGET)"
	make_project.py $(TARGET)
	cd cores/$(TARGET)/synth/fpga/_project/ && vivado -mode tcl -source project.tcl
	cd cores/$(TARGET)/synth/fpga/_project/ && vivado project.xpr

build:
	source source_simpl
	echo "Building $(TARGET)"
	cd cores/$(TARGET)/synth/fpga/syn && simpl vivado

open:
	cd cores/$(TARGET)/synth/fpga/_project/ && vivado project.xpr

check_syntax:
	source source_simpl && check_syntax.py $(TARGET)

asic-config:
	source source_simpl && PDK=$(PDK) asic_config.py $(TARGET)

synth-asic: asic-config
	cd cores/$(TARGET)/synth/asic && $(LIBRELANE) --pdk-root $(PDK_ROOT) --pdk $(PDK) -T Yosys.JsonHeader -T Yosys.Synthesis config.json

gds: asic-config
	cd cores/$(TARGET)/synth/asic && $(LIBRELANE) --pdk-root $(PDK_ROOT) --pdk $(PDK) config.json

spice:
	echo "Running spice simulation of $(TARGET)"
	cd cores/$(TARGET)/spice && ngspice $(TARGET).spice

vacask:
	echo "Running vacask simulation of $(TARGET)"
	cd cores/$(TARGET)/spice && vacask $(TARGET).spice

schem:
	cd cores/$(TARGET)/schem && xschem $(TARGET).sch

drc:
	echo "Running DRC on $(TARGET)"
	cd cores/$(TARGET)/layout && magic -d XR -noconsole -rcfile $$PDK_ROOT/$$PDK/libs.tech/magic/$(PDK).magicrc <<<'gds $$TARGET.gds; cram verify; quit'

lvs:
	echo "Running LVS on $(TARGET)"
	cd cores/$(TARGET)/layout && netgen -batch lvs "$$TARGET.spice $$TARGET" "$$TARGET.spice $$TARGET" $$PDK_ROOT/$$PDK/libs.tech/netgen/$(PDK).tcl

clean:
	@rm -rf cores/*/_* cores/*/synth/fpga/_* cores/*/synth/asic/runs

verilator:
	@echo "Generating Verilator file list for $(TARGET)"
	python3 scripts/python/create_verilator_filelist.py $(TARGET)
	@echo "Running Verilator for $(TARGET)"
	verilator --binary -j 0 --trace -Wall --top-module $(TARGET)_tb -f cores/$(TARGET)/sim/verilator_files.f
