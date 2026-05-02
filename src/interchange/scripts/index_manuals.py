"""Index PDF manuals into Chroma."""

from __future__ import annotations

from interchange.manuals.chunk_embed import index_manuals_cli


def main() -> None:
    index_manuals_cli()


if __name__ == "__main__":
    main()
