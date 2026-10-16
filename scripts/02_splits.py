"""Draw the lexicon split from config/config.yaml, or check config against it.

Before lexicon_dev and lexicon_test exist in config, prints the seeded draw to be
copied into config. Once they exist, redraws from the recorded seed and exits with
status 1 if config differs. The split is fixed after the first draw: never edit it.
"""

import argparse
import sys
from pathlib import Path

from nrbnlp.config import load_config
from nrbnlp.splits import draw_split


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    corpus, splits = config.values["corpus"], config.values["splits"]
    split = draw_split(
        corpus["first_fy"],
        corpus["last_fy"],
        splits["test_from_fy"],
        splits["holdout_draws"],
        splits["holdout_seed"],
    )

    print(f"config {config.digest()}")
    print(f"seed {splits['holdout_seed']}, drawn into lexicon_test: {', '.join(split.drawn)}")
    print(f"lexicon_dev ({len(split.lexicon_dev)}): {', '.join(split.lexicon_dev)}")
    print(f"lexicon_test ({len(split.lexicon_test)}): {', '.join(split.lexicon_test)}")

    if "lexicon_dev" not in splits and "lexicon_test" not in splits:
        print("config has no split yet: copy the lists above into splits in config/config.yaml")
        return 0
    if (
        splits.get("lexicon_dev") == split.lexicon_dev
        and splits.get("lexicon_test") == split.lexicon_test
    ):
        print("config matches the seeded draw")
        return 0
    print("config does NOT match the seeded draw from its own seed", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
