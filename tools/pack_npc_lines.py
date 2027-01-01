"""Turn docs/NPC_LINES.md into src/npc-lines.json. Edit the lines there, then run this."""
import json
import re

from place import ROOT

GROUPS = {"Drone, Golu and Lala during the bag mission": "guards:site", "Bhola, Dilip, Gopal and Jagdish, night guards": "guards:office"}
STAGE = re.compile(r"@(repeat|chat|suspicious|lost|caught|scrap|copier|knock\d(?: (?:night|results))?|2 sat|2 sun|5 night|5 exam|5 results|[1-4])\b")


def main():
    text = (ROOT / "docs" / "NPC_LINES.md").read_text(encoding="utf-8").replace("\r\n", "\n")
    people = {}
    for heading, body in re.findall(r"^#{3,4} ([^\n]+)\n(.*?)(?=^#{2,4} |\Z)", text, re.M | re.S):
        block = re.search(r"```text\n(.*?)```", body, re.S)
        if not block:
            continue
        key = re.match(r"([a-z]+:\d+|(?:north|south|east)-[a-z]+) · ", heading)
        key = key[1] if key else GROUPS.get(heading)
        if not key:
            continue
        stages, stage = {}, None
        for part in block[1].strip().split("\n"):
            if part.startswith("@"):
                stage = STAGE.match(part)[1]
                stages[stage] = [[]]
            elif not part.strip():
                stages[stage].append([])
            else:
                who, words = part.split(": ", 1)
                stages[stage][-1].append([who, words])
        person = {"stages": {name: [talk for talk in talks if talk] for name, talks in stages.items()}}
        if prompt := re.search(r'Prompt: "([^"]+)"', body):
            person["prompt"] = prompt[1]
        people[key] = person
    out = ROOT / "src" / "npc-lines.json"
    out.write_text(json.dumps(people, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(len(people), "people,", sum(len(talks) for p in people.values() for talks in p["stages"].values()), "exchanges")


if __name__ == "__main__":
    main()
