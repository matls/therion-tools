from pathlib import Path
import re
import sys


SCRAP_RE = re.compile(
    r"(scrap[^\n]*\n)(.*?)(\nendscrap)",
    re.S
)

WALL_RE = re.compile(
    r"line wall([^\n]*)\n(.*?)\nendline",
    re.S
)

REVERSE_RE = re.compile(
    r"line wall -reverse on\n(.*?)\nendline",
    re.S
)


class Stats:
    reverse_count = 0
    merge_count = 0

    empty_lines = 0
    single_vertex_lines = 0
    duplicate_vertices = 0

    closed_without_flag = 0
    close_flag_not_closed = 0

    very_short_lines = 0
    close_lines = 0


def wall_vertices(body):

    vertices = []

    for line in body.splitlines():

        items = line.strip().split()

        if len(items) == 2:
            vertices.append(
                (items[0], items[1])
            )

        elif len(items) == 6:
            vertices.append(
                (items[4], items[5])
            )

    return vertices


def reverse_wall(block):

    rows = []

    for line in block.splitlines():

        s = line.strip()

        if not s:
            continue

        if s == "smooth off":
            continue

        rows.append(s.split())

    if not rows:
        return "line wall\nendline"

    segments = []

    previous = rows[0]

    for row in rows[1:]:

        if len(row) == 6:

            segments.append(
                (previous, row)
            )

            previous = [
                row[4],
                row[5]
            ]

        else:
            previous = row

    current = previous

    output = [
        "line wall",
        "  " + " ".join(current)
    ]

    for previous, row in reversed(segments):

        output.append(
            "  " + " ".join([
                row[2],
                row[3],
                row[0],
                row[1],
                previous[0],
                previous[1]
            ])
        )

    output.append("endline")

    return "\n".join(output)


def convert_reverse(text):

    def repl(match):

        Stats.reverse_count += 1

        return reverse_wall(
            match.group(1)
        )

    return REVERSE_RE.sub(repl, text)


def wall_key(options):

    subtype = ""
    visibility = ""

    m = re.search(
        r"-subtype\s+(\S+)",
        options
    )

    if m:
        subtype = m.group(1)

    m = re.search(
        r"-visibility\s+(\S+)",
        options
    )

    if m:
        visibility = m.group(1)

    return (
        subtype,
        visibility
    )


def merge_walls(text):

    result = []
    position = 0

    for scrap in SCRAP_RE.finditer(text):

        result.append(
            text[position:scrap.start()]
        )

        head = scrap.group(1)
        body = scrap.group(2)
        tail = scrap.group(3)

        walls = []

        for m in WALL_RE.finditer(body):

            walls.append({
                "start": m.start(),
                "end": m.end(),
                "opts": m.group(1),
                "body": m.group(2),
                "removed": False
            })

        changed = True

        while changed:

            changed = False

            for i, a in enumerate(walls):

                if a["removed"]:
                    continue

                va = wall_vertices(
                    a["body"]
                )

                if not va:
                    continue

                for j, b in enumerate(walls):

                    if i == j:
                        continue

                    if b["removed"]:
                        continue

                    if wall_key(a["opts"]) != wall_key(b["opts"]):
                        continue

                    vb = wall_vertices(
                        b["body"]
                    )

                    if not vb:
                        continue

                    if va[-1] == vblines = b["body"].splitlines()

                        a["body"] = (
                            a["body"]
                            + "\n"
                            + "\n".join(lines[1:])
                        )

                        b["removed"] = True

                        Stats.merge_count += 1

                        changed = True
                        break

                if changed:
                    break

        rebuilt = []
        cursor = 0

        for wall in walls:

            rebuilt.append(
                body[cursor:wall["start"]]
            )

            if not wall["removed"]:

                rebuilt.append(
                    f"line wall{wall['opts']}\n"
                    f"{wall['body']}\n"
                    "endline"
                )

            cursor = wall["end"]

        rebuilt.append(
            body[cursor:]
        )

        result.append(
            head
            + "".join(rebuilt)
            + tail
        )

        position = scrap.end()

    result.append(
        text[position:]
    )

    return "".join(result)


def validate(text):

    report = []

    for scrap in SCRAP_RE.finditer(text):

        scrap_name = (
            scrap.group(1)
            .split()[1]
        )

        body = scrap.group(2)

        for idx, line in enumerate(
            WALL_RE.finditer(body),
            start=1
        ):

            opts = line.group(1)

            vertices = wall_vertices(
                line.group(2)
            )

            close = "-close on" in opts

            if close:
                Stats.close_lines += 1

            count = len(vertices)

            if count == 0:
                Stats.empty_lines += 1

            if count == 1:
                Stats.single_vertex_lines += 1

            if count <= 3:
                Stats.very_short_lines += 1

            for i in range(count - 1):

                if vertices[i] == vertices[i + 1]:

                    Stats.duplicate_vertices += 1

                    report.append(
                        f"{scrap_name} | "
                        f"line={idx} | "
                        f"duplicate_vertex "
                        f"{vertices[i]}"
                    )

            if count > 1:

                first = vertices[0]
                last = vertices[-1]

                if first == last and not close:

                    Stats.closed_without_flag += 1

                if close and first != last:

                    Stats.close_flag_not_closed += 1

    return report


def main():

    if len(sys.argv) != 2:

        print(
            "Usage:"
        )

        print(
            "python therion_wall_tools.py file.th2"
        )

        return

    source = Path(sys.argv[1])

    text = source.read_text(
        encoding="utf-8"
    )

    text = convert_reverse(text)

    text = merge_walls(text)

    report = validate(text)

    stem = source.stem

    Path(
        stem + "_processed.txt"
    ).write_text(
        text,
        encoding="utf-8"
    )

    Path(
        stem + "_validation_report.txt"
    ).write_text(
        "\n".join(report),
        encoding="utf-8"
    )

    Path(
        stem + "_stats.txt"
    ).write_text(
        "\n".join([
            f"reverse_on_converted={Stats.reverse_count}",
            f"wall_merged={Stats.merge_count}",
            f"empty_lines={Stats.empty_lines}",
            f"single_vertex_lines={Stats.single_vertex_lines}",
            f"duplicate_vertices={Stats.duplicate_vertices}",
            f"closed_without_flag={Stats.closed_without_flag}",
            f"close_flag_not_closed={Stats.close_flag_not_closed}",
            f"very_short_lines={Stats.very_short_lines}",
            f"close_lines={Stats.close_lines}",
        ]),
        encoding="utf-8"
    )

    print("Done")


if __name__ == "__main__":
    main()