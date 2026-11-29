#
# SPDX-FileCopyrightText: Paranoid Android
# SPDX-License-Identifier: Apache-2.0
#

SYSTEM_EXT_PRIVATE_SEPOLICY_DIRS += \
    vendor/aospa/sepolicy/private

SYSTEM_EXT_PUBLIC_SEPOLICY_DIRS += \
    vendor/aospa/sepolicy/public

# Vendor policy targets Qualcomm vendors (vendor_sysfs_* types from the QCOM vendor policy).
# The Cuttlefish framework test (vsoc_x86_64) has Google's vendor and runs none of these HALs.
ifneq ($(TARGET_BOARD_PLATFORM),vsoc_x86_64)
BOARD_VENDOR_SEPOLICY_DIRS += \
    vendor/aospa/sepolicy/vendor
endif
