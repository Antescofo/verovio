"""Run with the path to a built Verovio CLI."""

import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET


FIXTURES = Path(__file__).resolve().parent
RESOURCES = FIXTURES.parents[2] / "data"
NS = {"m": "http://www.music-encoding.org/ns/mei"}
TIMEMAP_OPTIONS = '{"includeMeasures":true,"includeRests":true,"useFractions":true}'


def render(cli, filename, output_format):
    command = [str(cli), "-r", str(RESOURCES), "-t", output_format, "-o", "-"]
    if output_format == "timemap":
        command += ["--timemap-options", TIMEMAP_OPTIONS]
    command.append(str(FIXTURES / filename))
    return subprocess.check_output(command, text=True)


def check_nesting(layer, expected_outer_count):
    tuplets = layer.findall(".//m:tuplet", NS)
    assert len(tuplets) == expected_outer_count * 4
    outer = [tuplet for tuplet in tuplets if tuplet.find(".//m:tuplet", NS) is not None]
    assert len(outer) == expected_outer_count
    for group in outer:
        inner = group.findall(".//m:tuplet", NS)
        assert len(inner) == 3
        assert all(len(triplet.findall(".//m:note", NS)) == 3 for triplet in inner)
        assert all((tuplet.get("num"), tuplet.get("numbase")) == ("3", "2") for tuplet in [group, *inner])


def check_two_bars(cli, filename):
    mei = ET.fromstring(render(cli, filename, "mei"))
    check_nesting(mei.find(".//m:measure/m:staff/m:layer", NS), expected_outer_count=1)
    events = json.loads(render(cli, filename, "timemap"))
    assert [Fraction(*event["qfrac"]) for event in events if "measureOn" in event] == [0, 3]
    assert [Fraction(*event["qfrac"]) for event in events if event.get("restsOn")] == [1]
    assert [Fraction(*event["qfrac"]) for event in events if event.get("on")] == [
        *(Fraction(index, 9) for index in range(9)), Fraction(3)
    ]
    print(f"{filename}: nested 3:2 groups, rest at beat 1, measure 2 at beat 3")


def check_ravel(cli):
    filename = "ravel-nested-tuplets.musicxml"
    mei = ET.fromstring(render(cli, filename, "mei"))
    affected = {"77": {"3", "4"}, "78": {"2", "4"}, "79": set()}
    for measure, staves in affected.items():
        bar = mei.find(f".//m:measure[@n='{measure}']", NS)
        assert bar is not None
        for staff in staves:
            check_nesting(bar.find(f"m:staff[@n='{staff}']/m:layer", NS), expected_outer_count=3)

    events = json.loads(render(cli, filename, "timemap"))
    starts = [Fraction(*event["qfrac"]) for event in events if "measureOn" in event]
    # The excerpt contains three measures in 3/4.
    assert starts == [0, 3, 6]
    assert Fraction(*events[-1]["qfrac"]) == 9
    onsets = {note: Fraction(*event["qfrac"]) for event in events for note in event.get("on", [])}
    for measure, staves in affected.items():
        for staff in staves:
            start = starts[int(measure) - 77]
            for note_index in range(27):
                note = f"P{staff}-m{measure}-n{note_index + 1}"
                assert onsets[note] == start + Fraction(note_index, 9), note
    print("Ravel measures 77–79: nested groups and attacks verified, measure starts at beats 0, 3, 6")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("verovio", type=Path)
    cli = parser.parse_args().verovio.resolve()
    check_two_bars(cli, "nested-tuplets.musicxml")
    check_two_bars(cli, "nested-tuplets.mei")
    check_ravel(cli)
