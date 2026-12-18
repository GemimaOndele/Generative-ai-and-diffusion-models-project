#!/usr/bin/env python3
"""Validate the structural integrity of the RCS-30 BPMN 2.0 model.

This checks XML/BPMN references and the presence of BPMN-DI layout data.
It does not replace opening the diagram in a BPMN modeler or business review.
"""
from __future__ import annotations

import argparse
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

NS = {
    "bpmn": "http://www.omg.org/spec/BPMN/20100524/MODEL",
    "bpmndi": "http://www.omg.org/spec/BPMN/20100524/DI",
    "di": "http://www.omg.org/spec/DD/20100524/DI",
}
FLOW_NODE_TAGS = {
    "startEvent", "endEvent", "task", "userTask", "serviceTask",
    "manualTask", "scriptTask", "exclusiveGateway", "parallelGateway",
    "inclusiveGateway", "eventBasedGateway", "intermediateCatchEvent",
    "intermediateThrowEvent", "boundaryEvent", "callActivity",
    "subProcess",
}


def validate(path: Path) -> list[str]:
    errors: list[str] = []
    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError) as exc:
        return [f"Cannot parse BPMN XML: {exc}"]

    if root.tag != f"{{{NS['bpmn']}}}definitions":
        errors.append("Root element must be bpmn:definitions.")

    elements = list(root.iter())
    ids = [element.get("id") for element in elements if element.get("id")]
    duplicates = sorted(value for value, count in Counter(ids).items() if count > 1)
    if duplicates:
        errors.append(f"Duplicate XML IDs: {', '.join(duplicates)}")

    processes = root.findall(".//bpmn:process", NS)
    if not processes:
        errors.append("No bpmn:process found.")

    all_nodes: set[str] = set()
    all_flows: set[str] = set()
    for process in processes:
        nodes = {
            element.get("id")
            for element in process.iter()
            if element.tag.rsplit("}", 1)[-1] in FLOW_NODE_TAGS and element.get("id")
        }
        flows = process.findall(".//bpmn:sequenceFlow", NS)
        flow_ids = {flow.get("id") for flow in flows if flow.get("id")}
        all_nodes.update(nodes)
        all_flows.update(flow_ids)

        for flow in flows:
            flow_id = flow.get("id", "<missing id>")
            for attribute in ("sourceRef", "targetRef"):
                reference = flow.get(attribute)
                if not reference or reference not in nodes:
                    errors.append(
                        f"Sequence flow {flow_id} has invalid {attribute}={reference!r}."
                    )

        for lane in process.findall(".//bpmn:lane", NS):
            for reference in lane.findall("bpmn:flowNodeRef", NS):
                if reference.text not in nodes:
                    errors.append(
                        f"Lane {lane.get('id')} references unknown flow node {reference.text!r}."
                    )

    planes = root.findall(".//bpmndi:BPMNPlane", NS)
    if not planes:
        errors.append("No BPMNDiagram/BPMNPlane layout found.")
    process_ids = {process.get("id") for process in processes}
    for plane in planes:
        if plane.get("bpmnElement") not in process_ids:
            errors.append(
                f"BPMNPlane references unknown process {plane.get('bpmnElement')!r}."
            )

    shape_refs: set[str] = set()
    for shape in root.findall(".//bpmndi:BPMNShape", NS):
        reference = shape.get("bpmnElement")
        if reference:
            shape_refs.add(reference)
    missing_shapes = sorted(all_nodes - shape_refs)
    if missing_shapes:
        errors.append(f"Flow nodes without BPMNShape: {', '.join(missing_shapes)}")

    edge_refs: set[str] = set()
    for edge in root.findall(".//bpmndi:BPMNEdge", NS):
        reference = edge.get("bpmnElement")
        if reference:
            edge_refs.add(reference)
        waypoints = edge.findall("di:waypoint", NS)
        if len(waypoints) < 2:
            errors.append(f"BPMNEdge {edge.get('id')} must contain at least two waypoints.")

    missing_edges = sorted(all_flows - edge_refs)
    if missing_edges:
        errors.append(f"Sequence flows without BPMNEdge: {', '.join(missing_edges)}")

    if not all_nodes:
        errors.append("No BPMN flow nodes found.")
    if not all_flows:
        errors.append("No BPMN sequence flows found.")

    if not errors:
        print(
            f"BPMN structure OK: {len(all_nodes)} flow nodes, "
            f"{len(all_flows)} sequence flows, {len(planes)} plane(s), "
            f"{len(shape_refs)} shapes, {len(edge_refs)} edges."
        )
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "bpmn",
        nargs="?",
        type=Path,
        default=Path("docs/rcs30_processus_to_be.bpmn"),
        help="Path to the BPMN 2.0 XML file.",
    )
    args = parser.parse_args()
    errors = validate(args.bpmn)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
