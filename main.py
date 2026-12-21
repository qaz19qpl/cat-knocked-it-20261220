import os

LINE = (
    "Your plant was hogging my 3 p.m. sunbeam, so I relocated it to the "
    "floor; management has reviewed your complaint and shredded it."
)


def main():
    os.makedirs("/output", exist_ok=True)
    path = "/output/entry.txt"
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(LINE + "\n")
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
