"""Generates a larger dataset for the test knowledge bases.

Usage: python3 generate_large.py [events] [persons] [countries]

Writes large/*.json (the original rows of docker-compose.yml plus generated rows)
and docker-compose.large.yml, an override that makes the answering KBs read these files.
Start with: docker compose -f docker-compose.yml -f docker-compose.large.yml up -d --build
"""
import json
import random
import sys

import yaml

n_events = int(sys.argv[1]) if len(sys.argv) > 1 else 300
n_persons = int(sys.argv[2]) if len(sys.argv) > 2 else 400
n_countries = int(sys.argv[3]) if len(sys.argv) > 3 else 40

random.seed(42)
base = yaml.safe_load(open("docker-compose.yml"))["services"]
data = {
    name: json.loads(base[name]["environment"]["KB_DATA"])
    for name in ["historic-events-kb", "persons-involved-kb", "countries-kb", "person-details-kb"]
}

XSD = "http://www.w3.org/2001/XMLSchema#"
events = [f"<https://tno.nl/Event_{i}>" for i in range(n_events)]
persons = [f"<https://tno.nl/Person_{i}>" for i in range(n_persons)]
countries = [f"<https://tno.nl/Country_{i}>" for i in range(n_countries)]

for i, e in enumerate(events):
    data["historic-events-kb"].append({
        "event": e,
        "datetime": f"\"{1800 + i % 220}-0{1 + i % 9}-1{i % 9}T10:00:00+00:00\"^^<{XSD}dateTime>",
        "people": f"\"{random.randint(1, 1000000)}\"^^<{XSD}integer>",
        "latitude": f"\"{random.uniform(-80, 80):.4f}\"^^<{XSD}float>",
        "longitude": f"\"{random.uniform(-180, 180):.4f}\"^^<{XSD}float>",
    })
    data["countries-kb"].append({
        "event": e,
        "country": random.choice(countries),
        "countryName": "\"Country\"",
    })
    for p in random.sample(persons, 2):
        n = int(p.split("_")[1][:-1])
        data["persons-involved-kb"].append({
            "event": e,
            "person": p,
            "firstname": f"\"First{n}\"",
            "lastname": f"\"Last{n}\"",
            "image": f"<https://example.org/img/{n}.jpg>",
        })

for p in persons:
    data["person-details-kb"].append({
        "person": p,
        "birthYear": f"\"{random.randint(1800, 2000)}\"^^<{XSD}integer>",
        "profession": "\"worker\"",
        "nationality": random.choice(countries),
    })

override = {"services": {}}
for name, rows in data.items():
    fname = name.replace("-kb", "") + ".json"
    json.dump(rows, open(f"large/{fname}", "w"))
    override["services"][name] = {
        "environment": {"KB_DATA_FILE": f"/data/{fname}"},
        "volumes": [f"./large/{fname}:/data/{fname}:ro"],
    }
yaml.safe_dump(override, open("docker-compose.large.yml", "w"), sort_keys=False)
print({k: len(v) for k, v in data.items()})
