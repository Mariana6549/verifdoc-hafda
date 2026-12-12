"""Genere les donnees LoRA (format messages) a partir du corpus simpy.
Usage : python scripts/generer_lora.py
Ecrit data/lora/train.jsonl (150 exemples) et data/lora/test.jsonl (30 exemples).
Les symboles de test ne sont jamais utilises a l'entrainement."""
import json, random, re

SYSTEME = 'Réponds uniquement en JSON {"reponse", "symboles", "code"}.'
INVENTES_TRAIN = [
    "simpy.Queue", "simpy.Resource.wait_all", "simpy.Environment.pause", "simpy.Container.reset",
    "simpy.Store.clear", "simpy.Environment.stop", "simpy.Process.pause", "simpy.Resource.reserve",
    "simpy.Timeout.cancel_all", "simpy.Event.reset", "simpy.Store.size", "simpy.Container.empty",
    "simpy.Environment.speed_up", "simpy.PriorityResource.sort", "simpy.Resource.priority_boost",
    "simpy.Process.restart", "simpy.Environment.clock", "simpy.Store.peek_all",
]
INVENTES_TEST = [
    "simpy.Pipe", "simpy.Environment.rewind", "simpy.Container.drain",
    "simpy.Resource.resize", "simpy.Event.retry", "simpy.Store.sort",
]

def charger():
    return [json.loads(l) for l in open("data/corpus/simpy.jsonl", encoding="utf-8")]

def premiere_phrase(doc):
    doc = " ".join(doc.split())
    m = re.match(r"(.+?[.!?])(\s|$)", doc)
    return (m.group(1) if m else doc)[:220]

def extrait(doc):
    return " ".join(doc.split())[:300]

def msg(question, sources, sortie):
    return {"messages": [
        {"role": "system", "content": SYSTEME},
        {"role": "user", "content": f"Question : {question}\nSources : {sources}"},
        {"role": "assistant", "content": json.dumps(sortie, ensure_ascii=False)},
    ]}

QUESTIONS = ["Que fait {} dans SimPy ?", "À quoi sert {} ?"]

def ex_fonction(s, variante=0):
    sid = s["id"]
    src = f"[{sid}#0] {extrait(s['doc'])}"
    q = QUESTIONS[variante].format(sid)
    r = f"D'après la documentation, {sid} : {premiere_phrase(s['doc'])} [{sid}#0]"
    return msg(q, src, {"reponse": r, "symboles": [sid], "code": ""})

def ex_signature(s):
    sid = s["id"]
    src = f"[{sid}#0] {sid}{s['signature']} {extrait(s['doc'])}"
    q = f"Quelle est la signature de {sid} ?"
    r = f"La signature de {sid} est {sid}{s['signature']} [{sid}#0]"
    return msg(q, src, {"reponse": r, "symboles": [sid], "code": ""})

def ex_inexistant(nom, source):
    sid = source["id"]
    src = f"[{sid}#0] {extrait(source['doc'])}"
    q = f"Comment utiliser {nom} ?"
    r = f"{nom} n'existe pas dans la documentation fournie."
    return msg(q, src, {"reponse": r, "symboles": [], "code": ""})

def main():
    rnd = random.Random(42)
    # on ecarte les symboles dont la doc est un texte generique sans information
    corpus = [s for s in charger() if s["doc"].strip()
              and not s["doc"].startswith("Allows classes to behave like methods")]
    rnd.shuffle(corpus)
    test_s, train_s = corpus[:12], corpus[12:]
    test = [ex_fonction(s) for s in test_s] + [ex_signature(s) for s in test_s]
    test += [ex_inexistant(n, rnd.choice(test_s)) for n in INVENTES_TEST]
    train = [ex_fonction(s, 0) for s in train_s] + [ex_fonction(s, 1) for s in train_s]
    train += [ex_signature(s) for s in train_s if s["signature"].strip()]
    train += [ex_inexistant(n, rnd.choice(train_s)) for n in INVENTES_TRAIN]
    rnd.shuffle(train)
    train = train[:150]
    assert len(train) == 150 and len(test) == 30, (len(train), len(test))
    for nom, lignes in (("train", train), ("test", test)):
        with open(f"data/lora/{nom}.jsonl", "w", encoding="utf-8") as f:
            for e in lignes:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
    print("train :", len(train), "| test :", len(test))

if __name__ == "__main__":
    main()
