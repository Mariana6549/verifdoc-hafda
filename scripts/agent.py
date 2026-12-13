"""Lot 5 : agent VérifDoc. qwen3:1.7b écrit une fonction simpy en s'aidant d'outils.

Outils : chercher_doc (RAG dense), verifier_symbole (import + getattr), executer_code (bac à sable),
terminer (rend le code final). Deux configurations, comparées à la ligne de base sans outil
(qwen3-1.7b_q4_t0.3, déjà mesurée par decodage.py) :
  - agent_doc     : chercher_doc + terminer, 3 étapes au plus ;
  - agent_complet : les 4 outils, 6 étapes au plus.
Sorties : resultats/taches.jsonl (une ligne par essai, même format que decodage.py)
          resultats/trajectoires.jsonl (toutes les étapes de chaque essai : pour l'analyse des échecs).
Le script reprend où il s'est arrêté si on le relance.

Usage :
    python scripts/agent.py --test            # 1 tâche, 1 essai, affiche la trajectoire
    python scripts/agent.py --essais 2        # expérience complète
"""
import argparse
import ast
import difflib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import evaluer  # noqa: E402
import rag  # noqa: E402

URL = "http://localhost:11434/api/chat"
MODELE = "qwen3:1.7b"
SORTIE = "resultats/taches.jsonl"
TRAJ = "resultats/trajectoires.jsonl"
# v1 (JSON contraint, consigne sans import) : 76 échecs sur 76 ; v2 (consigne corrigée) : 3 réussites sur 60.
# Cause : le code écrit dans un champ JSON contraint est de mauvaise qualité. v3 : format libre
# « ACTION: outil » + bloc ```python, comme la ligne de base. Les noms _v3 évitent de mélanger les séries.
CONFIGS = {"agent_doc_v3": (["chercher_doc", "terminer"], 3),
           "agent_complet_v3": (["chercher_doc", "verifier_symbole", "executer_code", "terminer"], 5)}
DESCRIPTIONS = {
    "chercher_doc": "entree = une question ou des mots-clés ; renvoie des extraits de la documentation de simpy.",
    "verifier_symbole": "entree = un nom complet, par exemple simpy.Resource.request ; dit s'il existe vraiment.",
    "executer_code": "entree = du code Python complet et autonome (il commence par import simpy) ; l'exécute "
                     "dans un bac à sable et renvoie la sortie ou l'erreur. Utilise print pour tester ta fonction.",
    "terminer": "entree = le code Python FINAL, complet et exécutable seul : il commence par import simpy, puis "
                "définit la fonction demandée avec exactement le nom donné dans la tâche. Appelle terminer "
                "dès que ton code est prêt.",
}


# ------------------------------------------------------------------ bac à sable
IMPORTS_OK = {"simpy", "math", "random", "heapq", "collections", "itertools", "statistics", "functools",
              "typing", "dataclasses"}
NOMS_INTERDITS = {"open", "exec", "eval", "compile", "__import__", "getattr", "setattr", "delattr", "vars",
                  "globals", "locals", "input", "breakpoint", "exit", "quit"}
ATTRS_INTERDITS = {"__class__", "__subclasses__", "__globals__", "__builtins__", "__import__", "__bases__",
                   "__mro__", "__code__", "__dict__", "__getattribute__"}


def controle_statique(code):
    """Refuse le code qui importe un module hors liste blanche ou utilise un nom dangereux."""
    try:
        arbre = ast.parse(code)
    except SyntaxError as e:
        return f"erreur de syntaxe : {e}"
    for n in ast.walk(arbre):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name.split(".")[0] not in IMPORTS_OK:
                    return f"import refusé par le bac à sable : {a.name}"
        elif isinstance(n, ast.ImportFrom):
            if (n.module or "").split(".")[0] not in IMPORTS_OK:
                return f"import refusé par le bac à sable : {n.module}"
        elif isinstance(n, ast.Name) and n.id in NOMS_INTERDITS:
            return f"nom refusé par le bac à sable : {n.id}"
        elif isinstance(n, ast.Attribute) and n.attr in ATTRS_INTERDITS:
            return f"attribut refusé par le bac à sable : {n.attr}"
    return None


def executer_sandbox(code, delai=10):
    """Exécute le code dans un sous-processus isolé : mode -I, dossier temporaire vide, environnement
    minimal, délai maximal, sortie tronquée. Pas de limite mémoire (non disponible sous Windows)."""
    refus = controle_statique(code)
    if refus:
        return "REFUSÉ : " + refus
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "essai.py")
        with open(f, "w", encoding="utf-8") as h:
            h.write(code + "\n")
        env = {"PATH": os.environ.get("PATH", ""), "PYTHONIOENCODING": "utf-8",
               "SYSTEMROOT": os.environ.get("SYSTEMROOT", "")}
        try:
            p = subprocess.run([sys.executable, "-I", f], cwd=d, capture_output=True, timeout=delai,
                               env=env, text=True, encoding="utf-8", errors="replace")
        except subprocess.TimeoutExpired:
            return f"ERREUR : délai de {delai} s dépassé"
    sortie = (p.stdout + p.stderr).strip()
    return (sortie[-1200:] if sortie else "(aucune sortie)") + ("" if p.returncode == 0 else f"\n[code retour {p.returncode}]")


# ------------------------------------------------------------------------ outils
class Recherche:
    def __init__(self, mode):
        self.mode = mode
        self.passages = rag.decouper_symbole(rag.lire(rag.CORPUS))
        textes = [p["texte"] for p in self.passages]
        if mode == "dense":
            self.emb = rag.encoder(textes, "passage: ")
        else:
            self.bm25 = rag.BM25Okapi([rag.mots(t) for t in textes])

    def __call__(self, requete, k=3):
        if self.mode == "dense":
            s = (rag.encoder([requete], "query: ") @ self.emb.T)[0]
            idx = s.argsort(descending=True)[:k].tolist()
        else:
            s = self.bm25.get_scores(rag.mots(requete))
            idx = sorted(range(len(s)), key=lambda i: -s[i])[:k]
        return "\n\n".join(f"[{self.passages[i]['id']}] {self.passages[i]['texte'][:600]}" for i in idx)


def verifier_symbole(nom, ids):
    nom = nom.strip()
    if evaluer.symbole_existe(nom):
        return f"OK : {nom} existe."
    proches = difflib.get_close_matches(nom, ids, n=3, cutoff=0.5)
    return f"ERREUR : {nom} n'existe pas dans simpy." + (f" Noms proches : {', '.join(proches)}." if proches else "")


# ------------------------------------------------------------------------- agent
def demander(messages, temperature, graine):
    corps = {"model": MODELE, "stream": False, "think": False, "messages": messages,
             "options": {"temperature": temperature, "seed": graine, "num_predict": 900, "num_ctx": 6144}}
    req = urllib.request.Request(URL, data=json.dumps(corps).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read().decode("utf-8"))["message"]["content"]


def extraire_bloc(texte):
    """Plus long bloc ```python ... ``` du texte (ou bloc non refermé) ; chaîne vide s'il n'y en a pas."""
    blocs = re.findall(r"```(?:python|py)?[ \t]*\n(.*?)```", texte, re.S)
    if blocs:
        return max(blocs, key=len).strip()
    m = re.search(r"```(?:python|py)?[ \t]*\n(.*)", texte, re.S)
    return m.group(1).strip() if m else ""


def lire_action(brut, outils):
    """Renvoie (outil, entree). Sans « ACTION: outil » reconnu, la réponse entière est la réponse finale."""
    m = re.search(r"ACTION\s*:\s*`?(\w+)", brut)
    if m and m.group(1) in outils:
        outil, reste = m.group(1), brut[m.end():]
        if outil in ("executer_code", "terminer"):
            return outil, extraire_bloc(reste) or reste.strip().strip("`").strip()
        lignes = [l.strip(" `") for l in reste.splitlines() if l.strip(" `")]
        return outil, (lignes[0] if lignes else "")[:300]
    return "terminer", extraire_bloc(brut) or brut.strip()


def systeme(outils, max_pas):
    lignes = {"chercher_doc": "chercher_doc : sur la ligne suivante, écris tes propres mots-clés de recherche (la classe "
                              "ou la méthode simpy dont tu as besoin) ; tu reçois des extraits de la documentation.",
              "verifier_symbole": "verifier_symbole : écris ensuite un nom complet, par exemple simpy.Resource.request ; "
                                  "on te dit s'il existe vraiment.",
              "executer_code": "executer_code : écris ensuite du code complet dans un bloc ```python ; il est exécuté dans "
                               "un bac à sable et tu reçois la sortie ou l'erreur. Utilise print pour tester ta fonction.",
              "terminer": "terminer : écris ensuite le code FINAL dans un bloc ```python ; il doit être complet et "
                          "exécutable seul, commencer par import simpy et définir la fonction demandée avec exactement "
                          "le nom donné dans la tâche."}
    procedure = ("Procédure conseillée : chercher la documentation, écrire le code, le tester avec executer_code, "
                 "le corriger si besoin, puis terminer." if "executer_code" in outils
                 else "Procédure conseillée : chercher la documentation, puis terminer.")
    return ("Tu écris des fonctions Python avec la bibliothèque simpy, par étapes. À chaque étape tu écris une ligne "
            "`ACTION: <outil>` puis l'entrée de l'outil.\nOutils :\n" + "\n".join("- " + lignes[o] for o in outils) +
            f"\nTu as au plus {max_pas} étapes. {procedure} N'invente aucun nom de classe, de méthode ou d'argument de simpy.")


def boucle(tache, config, essai, recherche, ids, temperature):
    outils, max_pas = CONFIGS[config]
    messages = [{"role": "system", "content": systeme(outils, max_pas)},
                {"role": "user", "content": "Tâche : " + tache["enonce"]}]
    trace, dernier_code, code_final, force, deja = [], "", None, False, set()
    for pas in range(1, max_pas + 1):
        if pas == max_pas and pas > 1:
            messages.append({"role": "user", "content": "Dernière étape : réponds maintenant avec ACTION: terminer "
                                                        "et le code final dans un bloc ```python."})
        try:
            brut = demander(messages, temperature, essai)
        except (TimeoutError, OSError) as e:      # délai dépassé : l'essai est noté échec, le script continue
            trace.append({"pas": pas, "resultat": f"délai dépassé ou erreur réseau : {e}"})
            break
        outil, entree = lire_action(brut, outils)
        if pas == max_pas:
            outil = "terminer"
            entree = extraire_bloc(brut) or entree
        if outil == "terminer":
            code_final, force = entree, pas == max_pas and pas > 1   # force : étapes épuisées
            trace.append({"pas": pas, "outil": outil, "entree": entree[:600]})
            break
        if outil == "chercher_doc":
            if entree.lower() in deja:
                res = ("Recherche déjà faite avec ces mots-clés. Utilise les extraits reçus pour écrire le code, "
                       "puis ACTION: terminer.")
            else:
                res = recherche(f"{entree} {tache['enonce']}")   # requête de l'agent + énoncé de la tâche
            deja.add(entree.lower())
        elif outil == "verifier_symbole":
            res = verifier_symbole(entree, ids)
        else:
            dernier_code = entree
            res = executer_sandbox(entree)
        trace.append({"pas": pas, "outil": outil, "entree": entree[:600], "resultat": res[:600]})
        messages += [{"role": "assistant", "content": brut},
                     {"role": "user", "content": f"Résultat de {outil} :\n{res}"}]
    if code_final is None:
        code_final = dernier_code
    return code_final, len(trace), trace, force or not code_final.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--essais", type=int, default=2)
    ap.add_argument("--temperature", type=float, default=0.3)
    ap.add_argument("--recherche", choices=["dense", "bm25"], default="dense")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()

    taches = [json.loads(l) for l in open("data/taches.jsonl", encoding="utf-8") if l.strip()]
    configs = list(CONFIGS)
    if a.test:
        taches, a.essais, configs = taches[:1], 1, ["agent_complet_v3"]
    faits = set()
    if not a.test and os.path.exists(SORTIE):
        faits = {(r["tid"], r["config"], r["essai"]) for r in evaluer.lire_jsonl(SORTIE)}
    travail = [(t, c, e) for e in range(1, a.essais + 1) for c in configs for t in taches
               if (t["id"], c, e) not in faits]
    print(f"{len(travail)} essais à faire.")
    if not travail:
        return
    recherche = Recherche(a.recherche)
    ids = [p["symbole"] for p in recherche.passages]
    for i, (t, c, e) in enumerate(travail, 1):
        debut = time.time()
        code, etapes, trace, bloque = boucle(t, c, e, recherche, ids, a.temperature)
        latence = round(time.time() - debut, 1)
        reussi = evaluer.executer_test(code, t["tests"], 20)
        print(f"[{i}/{len(travail)}] {c} {t['id']} essai {e} : {'OK' if reussi else 'raté'} "
              f"({etapes} étapes, {latence} s){' bloqué' if bloque else ''}", flush=True)
        if a.test:
            print(json.dumps(trace, ensure_ascii=False, indent=1))
            return
        ligne = {"tid": t["id"], "config": c, "essai": e, "code": code, "reussi": reussi,
                 "etapes": etapes, "latence_s": latence, "bloque": bloque}
        os.makedirs("resultats", exist_ok=True)
        with open(SORTIE, "a", encoding="utf-8") as f:
            f.write(json.dumps(ligne, ensure_ascii=False) + "\n")
        with open(TRAJ, "a", encoding="utf-8") as f:
            f.write(json.dumps({"tid": t["id"], "config": c, "essai": e, "reussi": reussi, "trace": trace},
                               ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
