#!/usr/bin/env bash
# Starts the copy of the game in LIGHTLAB_KSP with the live launcher's own settings, its own Proton prefix (ksp-prefix-rt) and LIGHTLAB_API (d3d11, d3d12). Never updates it.
set -euo pipefail
: "${LIGHTLAB_KSP:?the copy}"; [ "$(realpath "$LIGHTLAB_KSP")" != "$(realpath ~/KSP-Retooled)" ] || { echo "that is the live game"; exit 1; }
export KSP_NO_UPDATE=1
# DirectX 12: without this the driver faults at the main menu in most starts (VK_EXT_descriptor_buffer, driver 620.85; 2026-12-29)
export VKD3D_DISABLE_EXTENSIONS=${VKD3D_DISABLE_EXTENSIONS:-VK_EXT_descriptor_buffer}
exec bash <(sed -e "s#/home/holden/KSP-Retooled#$LIGHTLAB_KSP#g" -e "s#/ksp-prefix\"#/ksp-prefix-rt\"#" -e "s#-force-d3d11#-force-${LIGHTLAB_API:-d3d11}#" ~/.local/bin/ksp)
