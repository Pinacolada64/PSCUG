# Build the Nestar PET ROM from its commented disassembly.
# Needs 64tass (on Debian or Ubuntu: sudo apt install 64tass).
#
#   make        build nestar-pet-rom.rom and compare it with the original
#   make clean  delete the built file

ASM = 64tass
ORIGINAL = pet 9000-9fff.rom

check: nestar-pet-rom.rom
	cmp nestar-pet-rom.rom "$(ORIGINAL)"
	@echo "OK: identical to the original ROM"

nestar-pet-rom.rom: nestar-pet-rom.asm
	$(ASM) --quiet nestar-pet-rom.asm -o nestar-pet-rom.rom

clean:
	rm -f nestar-pet-rom.rom

.PHONY: check clean
