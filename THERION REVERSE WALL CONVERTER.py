from pathlib import Path
import re
import sys


def reverse_wall(block: str) -> str:
    rows = []

    for line in block.splitlines():
        s = line.strip()

        if not s:
            continue

        # zatím ignorujeme smooth off
        # algoritmus byl odladěn na datech,
        # kde geometrie odpovídala po převodu
        if s == "smooth off":
            continue

        rows.append(s.split())

    if not rows:
        return "line wall\nendline"

    start_point = rows[0]

    segments = []
    previous_point = start_point

    for row in rows[1:]:
        if len(row) == 6:
            segments.append((previous_point, row))
            previous_point = [row[4], row[5]]
        else:
            previous_point = row

    current_point = previous_point

    output = [
        "line wall",
        "  " + " ".join(current_point)
    ]

    for previous_point, row in reversed(segments):

        output.append(
            "  " + " ".join([
                row[2], row[3],
                row[0], row[1],
                previous_point[0], previous_point[1]
            ])
        )

    output.append("endline")

    return "\n".join(output)


def process_file(filename: str):
    text = Path(filename).read_text(encoding="utf-8")

    pattern = re.compile(
        r"line wall -reverse on\n(.*?)\nendline",
        re.S
    )

    converted = 0

    def replacer(match):
        nonlocal converted
        converted += 1
        return reverse_wall(match.group(1))

    result = pattern.sub(replacer, text)

    output_file = (
        Path(filename).stem +
        "_reversed.txt"
    )

    Path(output_file).write_text(
        result,
        encoding="utf-8"
    )

    print(f"Převedeno wall: {converted}")
    print(f"Výstup: {output_file}")


if __name__ == "__main__":

    if len(sys.argv) != 2:
        print("Použití:")
        print("python therion_reverse_walls.py vstup.txt")
        sys.exit(1)

    process_file(sys.argv[1])