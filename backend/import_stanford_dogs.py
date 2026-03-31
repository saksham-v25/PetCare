from scripts.data_import.import_stanford_dogs import parse_args, import_dogs
from pathlib import Path
import asyncio

if __name__ == "__main__":
    args = parse_args()
    asyncio.run(
        import_dogs(
            dataset_root=Path(args.dataset_root),
            limit=args.limit,
            shelter_email=args.shelter_email,
        )
    )
