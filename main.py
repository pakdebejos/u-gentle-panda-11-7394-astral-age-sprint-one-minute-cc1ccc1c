# Astral Age Sprint: hand the keyframe sheet to the judging gate.
import os
import shutil

# The sheet this program hands in, sitting beside it in the repo root.
SHEET_NAME = "keyframes.jpg"
# The gate expects the image in the output directory with this name.
OUTPUT_NAME = "entry.png"


def main():
    # Resolve the folder this file lives in, wherever the repo is mounted.
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, SHEET_NAME)
    # The sandbox sets MAKEFUN_OUTPUT_DIR; /output is the documented fallback.
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    target = os.path.join(out_dir, OUTPUT_NAME)
    # Copy the sheet byte for byte: the judge sees exactly our eight stills.
    shutil.copyfile(source, target)
    # The harness reads the printed path as the entry artifact location.
    print(target)


if __name__ == "__main__":
    main()
