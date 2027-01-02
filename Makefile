CXX ?= g++
CXXFLAGS ?= -O2 -Wall -Wextra -std=c++17 -pthread
ifeq ($(RETROLINUX_LTO),1)
CXXFLAGS += -flto
endif
SDL_FLAGS := $(shell pkg-config --cflags --libs sdl2 SDL2_ttf SDL2_image 2>/dev/null)
all: retrolinux-menu retrolinux-libretro-meter.so
retrolinux-menu: src/main.cpp src/marquee.hpp src/dashboard.hpp src/telemetry.hpp src/visuals.hpp src/sounds.hpp src/avatars.hpp src/avatar16.hpp src/avatar16_schema.hpp src/emblems.hpp src/profile_stats.hpp src/r113.hpp
	$(CXX) $(CXXFLAGS) $< -o $@ $(SDL_FLAGS)
retrolinux-libretro-meter.so: src/libretro_meter.c
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -fPIC -shared $< -ldl -o $@
test: retrolinux-menu retrolinux-libretro-meter.so
	bash tests/test.sh ./retrolinux-menu
	bash tests/test-boot-handoff.sh ./retrolinux-menu
	bash tests/test-live-login.sh
	python3 -B tests/test-app-wrapper.py
	python3 -B tests/test-emulators.py
	python3 -B tests/test-achievements.py
	python3 -B tests/test-resume.py
	bash tests/test-session-start.sh
	bash tests/test-theme.sh
	bash tests/test-live-image.sh
	python3 -B tests/test-offline-installer.py
	bash tests/test-squashfs.sh
	python3 -B tests/test-r07.py
	python3 -B tests/test-hardware.py
	python3 -B tests/test-profiles.py
	python3 -B tests/test-first-run.py
	python3 -B tests/test-profile-stats.py
	python3 -B tests/test-avatars.py
	python3 -B tests/test-r10_1.py
	python3 -B tests/test-r10_3.py
	python3 -B tests/test-r11.py
	bash tests/test-r11_1.sh
	python3 -B tests/test-r11_2.py
	python3 -B tests/test-r11_3.py
	python3 -B tests/test-r11_3_surfaces.py
	python3 -B tests/test-r11_4.py
	python3 -B tests/test-r11_5.py
	python3 -B tests/test-webapps.py
	python3 -B tests/test-avatar16.py
	python3 -B tests/test-emblems.py
	python3 -B tests/test-r12.py
	python3 -B tests/test-r12_2.py
	python3 -B tests/test-r12_4.py
	python3 -B tests/test-r12_5.py
	python3 -B tests/test-r12_6.py
	python3 -B tests/test-r12_7.py
	python3 -B tests/test-clock.py
	python3 -B tests/test-input-hotfix.py
	python3 -B tests/test-media-keys.py
	python3 -B tests/test-native-integration.py
	python3 -B tests/test-import.py
	python3 -B tests/test-remote.py
	python3 -B tests/test-network-signal.py
	bash tests/test-watchdog.sh
	python3 -B tests/test-r13.py
	python3 -B tests/test-r135.py
	python3 -B tests/test-r136.py
preview: retrolinux-menu
	bash tests/preview.sh ./retrolinux-menu dist/preview
clean:
	rm -f retrolinux-menu retrolinux-libretro-meter.so
.PHONY: all test preview clean

# Same baseline ISA; PGO profiles the real launcher, not the build host CPU.
pgo:
	@set -eu; d=$$(mktemp -d); trap 'rm -rf "$$d"' EXIT; \
	$(CXX) $(CXXFLAGS) -fprofile-generate="$$d" src/main.cpp -o retrolinux-menu $(SDL_FLAGS); \
	mkdir -p "$$d/home"; HOME="$$d/home" SDL_VIDEODRIVER=dummy ./retrolinux-menu --smoke-test; \
	HOME="$$d/home" SDL_VIDEODRIVER=dummy ./retrolinux-menu --benchmark > "$$d/training.json"; \
	$(CXX) $(CXXFLAGS) -fprofile-use="$$d" -fprofile-correction src/main.cpp -o retrolinux-menu $(SDL_FLAGS)
.PHONY: pgo

# Optional developer/CI-only checks. Do not lengthen each ISO build.
stress: retrolinux-menu
	python3 scripts/stress-menu.py ./retrolinux-menu --output dist/stress-report.json
sanitizers:
	bash scripts/test-meter-sanitized.sh
	mkdir -p dist
	$(CXX) -O1 -g -std=c++17 -pthread -fno-omit-frame-pointer -fsanitize=address,undefined src/main.cpp -o dist/retrolinux-menu-sanitized $(SDL_FLAGS)
	ASAN_OPTIONS=detect_leaks=1:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 python3 scripts/stress-menu.py dist/retrolinux-menu-sanitized --iterations 5 --output dist/sanitizer-report.json
.PHONY: stress sanitizers
