#!/usr/bin/env python3
"""Check the public control schema and decode the documented RPC examples."""
import json
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "prokrust.api.v1alpha1"
SERVICES = {"CatalogService", "TrainingService", "PredictionService", "LicensingService", "ProviderCatalogService"}


def comment(locations, path, name):
    text = locations.get(path, "").strip()
    if not text:
        raise ValueError(f"Missing description for {name}")
    return "\n".join(line.strip() for line in text.splitlines())


def examples(text, method, image):
    blocks = re.findall(r"^\*\*(Request|Response|Unimplemented error)\*\*\n\n```json\n(.*?)\n```$",
                        text, re.MULTILINE | re.DOTALL)
    labels = [label for label, _ in blocks]
    if labels not in (["Request", "Response"], ["Request", "Unimplemented error"]) or text.startswith("**"):
        raise ValueError(f"Expected a purpose, a request and a response or error for {method['name']}")
    for label, raw in blocks:
        doc = json.loads(raw)
        if not isinstance(doc, dict):
            raise ValueError(f"Expected a JSON object for {method['name']}")
        if label == "Unimplemented error":
            if doc.get("code") != "unimplemented" or not doc.get("message"):
                raise ValueError(f"Invalid Connect error for {method['name']}")
            continue
        target = method["inputType" if label == "Request" else "outputType"]
        subprocess.run(["buf", "convert", str(image), "--type", target.lstrip("."),
                        "--from", "-#format=json", "--to", "-#format=binpb"],
                       input=raw.encode(), check=True, stdout=subprocess.DEVNULL)


def check_reference(image):
    services = set()
    methods = 0
    for file in json.loads(image.read_bytes())["file"]:
        if file["package"].startswith("google.protobuf"):
            continue
        if file["package"] != PACKAGE:
            raise ValueError(f"Unexpected package {file['package']}")
        locations = {tuple(item["path"]): item.get("leadingComments", "")
                     for item in file["sourceCodeInfo"]["location"] if "path" in item}
        for key, number, members in (("messageType", 4, "field"), ("enumType", 5, "value"), ("service", 6, "method")):
            for i, declaration in enumerate(file.get(key, [])):
                name = declaration["name"]
                text = comment(locations, (number, i), name)
                if key == "service":
                    if not text.endswith("\n\n**Audience** Installation"):
                        raise ValueError(f"Missing installation audience for {name}")
                    services.add(name)
                for j, member in enumerate(declaration.get(members, [])):
                    text = comment(locations, (number, i, 2, j), name + "." + member["name"])
                    if key == "service":
                        examples(text, member, image)
                        methods += 1
    if services != SERVICES:
        raise ValueError(f"Unexpected service set {services}")
    print(f"Verified {len(services)} control services and {methods} RPC example pairs")


def main():
    commit = (ROOT / "buf.commit").read_text().strip()
    if not re.fullmatch("[0-9a-f]{32}", commit):
        raise ValueError("Expected a full Buf commit ID in buf.commit")
    with tempfile.TemporaryDirectory() as temp:
        local = Path(temp) / "local.json"
        pinned = Path(temp) / "pinned.json"
        for source, output in ((".", local), (f"buf.build/prokrust/control:{commit}", pinned)):
            subprocess.run(["buf", "build", source, "--as-file-descriptor-set", "-o", str(output)],
                           cwd=ROOT, check=True)
        if local.read_bytes() != pinned.read_bytes():
            raise SystemExit("Local schema or comments differ from the pinned Buf commit")
        check_reference(local)


if __name__ == "__main__":
    main()
