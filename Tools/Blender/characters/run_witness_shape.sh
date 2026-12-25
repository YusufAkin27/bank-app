#!/bin/sh
# full Witness shape chain (about 4 minutes on 2 cores)
cd "$(dirname "$0")" && for s in step01_wit_cage step02_wit_sculpt step03_wit_cloth step04_wit_build; do python3 $s.py || exit 1; done
