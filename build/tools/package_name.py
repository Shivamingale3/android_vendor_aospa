#!/usr/bin/env python3
#
# SPDX-FileCopyrightText: The PenguinOS Project
# SPDX-License-Identifier: Apache-2.0
#
"""Prints the file name for a package made from a target-files zip.

Every device's packages are named the same way, from the build itself:

    PenguinOS-<release>-<YYYYMMDD-HHMM>[-gms]-<device>.zip              full OTA
    PenguinOS-<release>-<YYYYMMDD-HHMM>[-gms]-<device>-image.zip        fastboot images
    PenguinOS-<release>-<YYYYMMDD-HHMM>[-gms]-<device>-incremental-from-<YYYYMMDD-HHMM>.zip
    PenguinOS-<release>-<YYYYMMDD-HHMM>[-gms]-<device>-signed-target_files.zip

The release is ro.aospa.version.minor (such as 17.1) and the time is the build's
ro.build.date.utc in UTC, so the name stays the same however late the package is made.
"""

import argparse
import datetime
import os
import sys
import zipfile

BUILD_PROPS = ("SYSTEM/build.prop", "SYSTEM/system/build.prop")
GMS_MARKERS = ("/priv-app/Phonesky/", "/priv-app/PrebuiltGmsCore")


class TargetFilesDir:
    """The unpacked target-files folder, all that a plain (unsigned) OTA build leaves."""

    def __init__(self, path):
        self.path = path

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def namelist(self):
        return [os.path.relpath(os.path.join(root, f), self.path)
                for root, _, files in os.walk(self.path) for f in files]

    def read(self, name):
        with open(os.path.join(self.path, name), "rb") as f:
            return f.read()


def open_target_files(path):
    folder = path.removesuffix(".zip")
    if not os.path.exists(path) and os.path.isdir(folder):
        return TargetFilesDir(folder)
    return zipfile.ZipFile(path)


def read_props(target_files):
    with open_target_files(target_files) as zf:
        names = zf.namelist()
        for name in BUILD_PROPS:
            if name in names:
                body = zf.read(name).decode(errors="replace")
                break
        else:
            raise SystemExit(f"{target_files}: no system build.prop; is this a target-files zip?")
        gms = any(marker in name for name in names for marker in GMS_MARKERS)
    props = {}
    for line in body.splitlines():
        if "=" in line and not line.startswith("#"):
            key, value = line.split("=", 1)
            props[key.strip()] = value.strip()
    return props, gms


def build_time(props, target_files):
    try:
        utc = int(props["ro.build.date.utc"])
    except (KeyError, ValueError):
        raise SystemExit(f"{target_files}: no ro.build.date.utc")
    return datetime.datetime.fromtimestamp(utc, datetime.timezone.utc).strftime("%Y%m%d-%H%M")


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target_files", help="The (signed or unsigned) target-files zip")
    parser.add_argument("--kind", choices=("ota", "image", "signed-target_files"), default="ota")
    parser.add_argument("--incremental-from", metavar="SOURCE_TARGET_FILES",
                        help="Name an incremental package from this build's target-files")
    parser.add_argument("--flavor", choices=("gms", "vanilla"),
                        help="Defaults to gms when the build has Play services")
    args = parser.parse_args()

    props, has_gms = read_props(args.target_files)
    release = props.get("ro.aospa.version.minor", "")
    device = props.get("ro.aospa.device", "")
    if not release or not device:
        raise SystemExit(f"{args.target_files}: ro.aospa.version.minor or ro.aospa.device is empty")
    flavor = args.flavor or ("gms" if has_gms else "vanilla")

    name = f"PenguinOS-{release}-{build_time(props, args.target_files)}"
    if flavor == "gms":
        name += "-gms"
    name += f"-{device}"

    if args.incremental_from:
        source_props, _ = read_props(args.incremental_from)
        name += f"-incremental-from-{build_time(source_props, args.incremental_from)}"
    elif args.kind != "ota":
        name += f"-{args.kind}"
    print(f"{name}.zip")


if __name__ == "__main__":
    sys.exit(main())
