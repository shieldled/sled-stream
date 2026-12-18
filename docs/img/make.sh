#!/bin/sh
# Regenerate the mapping diagrams in this folder: sh docs/img/make.sh
set -e
cd "$(dirname "$0")/../.."
p() { sled-stream preview "$@" > /dev/null; }
p examples/strip.toml -o docs/img/strip.svg --leds 60
p examples/panel16.toml -o docs/img/panel16.svg --leds 256
p examples/chain.toml -o docs/img/chain.svg --leds 512
p examples/wall.toml -o docs/img/wall.svg --leds 512
p examples/ring.toml -o docs/img/ring.svg --leds 60
p docs/img/wiring.toml -o docs/img/wiring.svg --leds 16
