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
    duplicate_count = 0
    close_lines = 0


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

    start = rows[0]

    segments = []
    previous = start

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
                row[2], row[3],
                row[0], row[1],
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

    return REVERSE_RE.sub(
        repl,
        text
    )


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

                "start":
                    m.start(),

                "end":
                    m.end(),

                "opts":
                    m.group(1),

                "body":
                    m.group(2),

                "removed":
                    False
            })

        changed = True

        while changed:

            changed = False

            for i, a in enumerate(walls):

                if a["removed"]:
                    continue

                v1 = wall_vertices(
                    a["body"]
                )

                if not v1:
                    continue

                for j, b in enumerate(walls):

                    if i == j:
                        continue

                    if b["removed"]:
                        continue

                    if (
                        wall_key(
                            a["opts"]
                        )
                        !=
                        wall_key(
                            b["opts"]
                        )
                    ):
                        continue

                    v2 = wall_vertices(
                        b["body"]
                    )

                    if not v2:
                        continue

                    if v1[-1] == v2lines = (
                            b["body"]
                            .splitlines()
                        )

                        a["body"] = (
                            a["body"]
                            + "\n"
                            + "\n".join(
                                lines[1:]
                            )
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
                body[
                    cursor:
                    wall["start"]
                ]
            )

