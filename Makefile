CXX ?= g++
CXXFLAGS ?= -O2 -Wall -Wextra -std=c++17 -pthread
ifeq ($(RETROLINUX_LTO),1)
CXXFLAGS += -flto
endif
SDL_FLAGS := $(shell pkg-config --cflags --libs sdl2 SDL2_ttf SDL2_image 2>/dev/null)
all: retrolinux-menu
retrolinux-menu: src/main.cpp src/dashboard.hpp src/telemetry.hpp src/visuals.hpp src/sounds.hpp src/avatars.hpp src/r113.hpp
	$(CXX) $(CXXFLAGS) $< -o $@ $(SDL_FLAGS)
test: retrolinux-menu
	bash tests/test.sh ./retrolinux-menu
	bash tests/test-live-login.sh
	python3 -B tests/test-app-wrapper.py
	python3 -B tests/test-emulators.py
	python3 -B tests/test-achievements.py
	python3 -B tests/test-resume.py
	bash tests/test-session-start.sh
	bash tests/test-theme.sh
	bash tests/test-live-image.sh
	bash tests/test-squashfs.sh
	python3 -B tests/test-r07.py
	python3 -B tests/test-hardware.py
	python3 -B tests/test-profiles.py
	python3 -B tests/test-avatars.py
	python3 -B tests/test-r10_1.py
	python3 -B tests/test-r10_3.py
	python3 -B tests/test-r11.py
	bash tests/test-r11_1.sh
	python3 -B tests/test-r11_2.py
	python3 -B tests/test-r11_3.py
	python3 -B tests/test-r11_3_surfaces.py
	bash tests/test-watchdog.sh
preview: retrolinux-menu
	SDL_VIDEODRIVER=dummy ./retrolinux-menu --preview dist/preview
clean:
	rm -f retrolinux-menu
.PHONY: all test preview clean
