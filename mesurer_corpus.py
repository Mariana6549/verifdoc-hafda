import json

symboles = mots = caracteres = 0
for ligne in open("data/corpus/simpy.jsonl", encoding="utf-8"):
    doc = json.loads(ligne)["doc"]
    symboles += 1
    mots += len(doc.split())
    caracteres += len(doc)

print("symboles :", symboles)
print("mots :", mots)
print("caractères :", caracteres)
