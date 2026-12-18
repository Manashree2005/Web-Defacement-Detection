
import argparse

from evaluation.evaluate_urlbert import (
    evaluate as evaluate_urlbert
)

from evaluation.evaluate_content import (
    evaluate as evaluate_content
)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--samples",
        type=int,
        default=100
    )

    args = parser.parse_args()

    if args.samples < 1:

        parser.error(
            "--samples must be positive."
        )

    print("=" * 60)
    print("WEB GUARD AI - COMPLETE EVALUATION")
    print("=" * 60)

    print("\nPHASE 1: URLBERT EVALUATION")

    evaluate_urlbert(args.samples)

    print("\nPHASE 2: CONTENT EVALUATION")

    evaluate_content()

    print("\nCOMPLETE SYSTEM EVALUATION FINISHED")


if __name__ == "__main__":

    main()
