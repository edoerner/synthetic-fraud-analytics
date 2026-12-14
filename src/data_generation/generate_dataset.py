"""
Versioned wrapper around the SantanderAI ``gen-fraud-graph`` generator.

The defaults reproduce the ``generated_v1`` baseline documented in
``docs/01_data_generation.md``; the canonical ``generated_v3`` dataset
(E5 combo: ``hardness=medium``, ``num_fraud_rings=30``,
``fraud_ring_depth_range=(3, 12)``) is produced by overriding
``--hardness``, ``--fraud-rings``, ``--depth-min`` and ``--depth-max``.
The wrapper delegates to
``gen_fraud_graph.Config`` / ``FraudGraphGenerator`` — the same code path
used by the official ``gen-fraud-graph`` CLI — and adds an output-directory
safety check plus an optional fraud-pattern verification step.

There is no seed parameter in gen-fraud-graph 0.1.0: accounts and normal
transactions are seeded per batch, but fraud rings and ``fake`` embeddings
are not. Fraud-case depths are random, so the fraud transaction count
varies between runs (it always equals ``sum(depth)`` in
``fraud_cases.csv``).

Run from the repository root with the virtual environment activated:

    python src/data_generation/generate_dataset.py --verify
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from gen_fraud_graph import FraudGraphGenerator, __version__
from gen_fraud_graph.config import Config
from gen_fraud_graph.verify import verify_fraud_patterns

# Defaults reproduce the documented generated_v1 baseline.
DEFAULTS = {
    "scale": 0.0001,
    "provider": "fake",
    "output": "data/raw/generated_v1",
    "workers": 1,
    "batches": 1,
    "format": "csv",
    "hardness": "low",
}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="generate_dataset",
        description=(
            "Generate the synthetic fraud dataset with gen-fraud-graph "
            f"{__version__}. Defaults reproduce the generated_v1 baseline."
        ),
    )
    parser.add_argument(
        "--scale",
        type=float,
        default=DEFAULTS["scale"],
        help="Scale factor (1.0 = ~10M accounts / ~90M transactions). "
        f"Default: {DEFAULTS['scale']}",
    )
    parser.add_argument(
        "--provider",
        type=str,
        default=DEFAULTS["provider"],
        choices=["fake", "local", "openai"],
        help="Embedding provider. 'fake' = random vectors (fast, no deps). "
        f"Default: {DEFAULTS['provider']}",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=DEFAULTS["output"],
        help="Output directory. Default: %(default)s",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=DEFAULTS["workers"],
        help="Number of parallel worker processes. Default: %(default)s",
    )
    parser.add_argument(
        "--batches",
        type=int,
        default=DEFAULTS["batches"],
        dest="batches",
        help="Number of file chunks per worker. Default: %(default)s",
    )
    parser.add_argument(
        "--format",
        type=str,
        default=DEFAULTS["format"],
        choices=["csv", "neptune"],
        help="Output format. Default: %(default)s",
    )
    parser.add_argument(
        "--fraud-rings",
        type=int,
        default=None,
        help="Number of fraud rings to inject. Default: auto (based on scale).",
    )
    parser.add_argument(
        "--hardness",
        type=str,
        choices=["low", "medium", "high"],
        default=DEFAULTS["hardness"],
        help="Difficulty preset. Default: %(default)s",
    )
    parser.add_argument(
        "--depth-min",
        type=int,
        default=None,
        help="Minimum fraud/decoy ring depth (fraud_ring_depth_range). "
        "Default: generator preset (4).",
    )
    parser.add_argument(
        "--depth-max",
        type=int,
        default=None,
        help="Maximum fraud/decoy ring depth (fraud_ring_depth_range). "
        "Default: generator preset (7).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite an existing non-empty output directory.",
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Run verify_fraud_patterns on the generated output.",
    )
    return parser.parse_args(argv)


def check_output_dir(output_dir: Path, force: bool) -> None:
    """Refuse to silently overwrite a populated output directory."""
    if output_dir.exists() and any(output_dir.iterdir()) and not force:
        raise SystemExit(
            f"Output directory is not empty: {output_dir}\n"
            "Pass --force to regenerate in place, or choose another "
            "--output directory for a new dataset version."
        )


def build_config(args: argparse.Namespace) -> Config:
    depth_range = None
    if args.depth_min is not None or args.depth_max is not None:
        if args.depth_min is None or args.depth_max is None:
            raise SystemExit("--depth-min and --depth-max must be used together.")
        if not 1 <= args.depth_min <= args.depth_max:
            raise SystemExit("Require 1 <= --depth-min <= --depth-max.")
        depth_range = (args.depth_min, args.depth_max)

    return Config(
        scale_factor=args.scale,
        num_fraud_rings=args.fraud_rings,
        fraud_ring_depth_range=depth_range or (4, 7),
        embedding_provider=args.provider,
        workers=args.workers,
        batches_per_worker=args.batches,
        output_format=args.format,
        output_dir=args.output,
        hardness=args.hardness,
    )


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    output_dir = Path(args.output)
    check_output_dir(output_dir, args.force)

    cfg = build_config(args)

    print(f"gen-fraud-graph {__version__}")
    print(f"  scale_factor      : {cfg.scale_factor}")
    print(f"  num_accounts      : {cfg.num_accounts:,}")
    print(f"  num_transactions  : {cfg.num_transactions:,}")
    print(f"  num_fraud_rings   : {cfg.num_fraud_rings:,}")
    print(f"  embedding_provider: {cfg.embedding_provider}")
    print(f"  embedding_dim     : {cfg.embedding_dim}")
    print(f"  hardness          : {cfg.hardness}")
    print(f"  output_format     : {cfg.output_format}")
    print(f"  workers           : {cfg.workers}")
    print(f"  batches_per_worker: {cfg.batches_per_worker}")
    print(f"  output_dir        : {cfg.output_dir}")

    generator = FraudGraphGenerator(cfg)
    generator.run()

    if args.verify:
        cases_path = output_dir / "fraud" / "fraud_cases.csv"
        ok = verify_fraud_patterns(str(cases_path), str(output_dir))
        if not ok:
            print("Fraud-pattern verification FAILED.", file=sys.stderr)
            return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
