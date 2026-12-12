"""Solutions de reference des taches (jamais montrees au modele). Lancer : python solutions_reference.py"""
import simpy

SOLUTIONS = {}

SOLUTIONS['T01'] = '''
import simpy
def temps_service(n_clients, duree):
    env = simpy.Environment()
    guichet = simpy.Resource(env, capacity=1)
    debuts = []
    def client(env):
        with guichet.request() as req:
            yield req
            debuts.append(env.now)
            yield env.timeout(duree)
    for _ in range(n_clients):
        env.process(client(env))
    env.run()
    return debuts
'''

SOLUTIONS['T02'] = '''
import simpy
def temps_final(delais):
    env = simpy.Environment()
    def p(env):
        for d in delais:
            yield env.timeout(d)
    env.process(p(env))
    env.run()
    return env.now
'''

SOLUTIONS['T03'] = '''
import simpy
def niveau_final(capacite, init, ajouts):
    env = simpy.Environment()
    c = simpy.Container(env, capacity=capacite, init=init)
    def p(env):
        for a in ajouts:
            yield c.put(a)
    env.process(p(env))
    env.run()
    return c.level
'''

SOLUTIONS['T04'] = '''
import simpy
def ordre_sortie(items):
    env = simpy.Environment()
    s = simpy.Store(env)
    sortie = []
    def p(env):
        for x in items:
            yield s.put(x)
        for _ in items:
            x = yield s.get()
            sortie.append(x)
    env.process(p(env))
    env.run()
    return sortie
'''

SOLUTIONS['T05'] = '''
import simpy
def prochain_instant(delai):
    env = simpy.Environment()
    if delai is not None:
        env.timeout(delai)
    return env.peek()
'''

SOLUTIONS['T06'] = '''
import simpy
def valeur_timeout(delai, valeur):
    env = simpy.Environment()
    res = []
    def p(env):
        v = yield env.timeout(delai, value=valeur)
        res.append(v)
    env.process(p(env))
    env.run()
    return res[0]
'''

SOLUTIONS['T07'] = '''
import simpy
def fin_simulation(arrivees, service, capacite):
    env = simpy.Environment()
    r = simpy.Resource(env, capacity=capacite)
    fins = []
    def client(env, t):
        yield env.timeout(t)
        with r.request() as req:
            yield req
            yield env.timeout(service)
        fins.append(env.now)
    for t in arrivees:
        env.process(client(env, t))
    env.run()
    return max(fins)
'''

SOLUTIONS['T08'] = '''
import simpy
def attente_moyenne(arrivees, service, capacite):
    env = simpy.Environment()
    r = simpy.Resource(env, capacity=capacite)
    attentes = []
    def client(env, t):
        yield env.timeout(t)
        arrive = env.now
        with r.request() as req:
            yield req
            attentes.append(env.now - arrive)
            yield env.timeout(service)
    for t in arrivees:
        env.process(client(env, t))
    env.run()
    return sum(attentes) / len(attentes)
'''

SOLUTIONS['T09'] = '''
import simpy
def ordre_priorite(demandes):
    env = simpy.Environment()
    r = simpy.PriorityResource(env, capacity=1)
    ordre = []
    def bloqueur(env):
        with r.request(priority=-1) as req:
            yield req
            yield env.timeout(1)
    def client(env, prio, nom):
        with r.request(priority=prio) as req:
            yield req
            ordre.append(nom)
            yield env.timeout(1)
    env.process(bloqueur(env))
    for prio, nom in demandes:
        env.process(client(env, prio, nom))
    env.run()
    return ordre
'''

SOLUTIONS['T10'] = '''
import simpy
def premier_selon(items, predicat):
    env = simpy.Environment()
    s = simpy.FilterStore(env)
    res = []
    def p(env):
        for x in items:
            yield s.put(x)
        x = yield s.get(predicat)
        res.append(x)
    env.process(p(env))
    env.run()
    return res[0]
'''

SOLUTIONS['T11'] = '''
import simpy
def interrompre(delai_interruption, duree_travail):
    env = simpy.Environment()
    res = []
    def ouvrier(env):
        try:
            yield env.timeout(duree_travail)
            res.append(('termine', env.now))
        except simpy.Interrupt:
            res.append(('interrompu', env.now))
    w = env.process(ouvrier(env))
    def perturbateur(env):
        yield env.timeout(delai_interruption)
        if w.is_alive:
            w.interrupt()
    env.process(perturbateur(env))
    env.run()
    return res[0]
'''

SOLUTIONS['T12'] = '''
import simpy
def debut_et_fin(delais):
    env = simpy.Environment()
    res = []
    def p(env):
        evs = [env.timeout(d) for d in delais]
        yield env.any_of(evs)
        a = env.now
        yield env.all_of(evs)
        res.append((a, env.now))
    env.process(p(env))
    env.run()
    return res[0]
'''

SOLUTIONS['T13'] = '''
import simpy
def prod_cons(n_objets, delai):
    env = simpy.Environment()
    s = simpy.Store(env)
    recus = []
    def prod(env):
        for i in range(n_objets):
            yield env.timeout(delai)
            yield s.put(i)
    def cons(env):
        for _ in range(n_objets):
            x = yield s.get()
            recus.append((env.now, x))
    env.process(prod(env))
    env.process(cons(env))
    env.run()
    return recus
'''

SOLUTIONS['T14'] = '''
import simpy
def temps_retrait(init, retrait, ajout, delai_ajout):
    env = simpy.Environment()
    c = simpy.Container(env, capacity=100, init=init)
    res = []
    def retire(env):
        yield c.get(retrait)
        res.append(env.now)
    def ajoute(env):
        yield env.timeout(delai_ajout)
        yield c.put(ajout)
    env.process(retire(env))
    env.process(ajoute(env))
    env.run()
    return res[0]
'''

SOLUTIONS['T15'] = '''
import simpy
def abandon_ou_service(attente_max, duree_occupation):
    env = simpy.Environment()
    r = simpy.Resource(env, capacity=1)
    res = []
    def occupant(env):
        with r.request() as req:
            yield req
            yield env.timeout(duree_occupation)
    def client(env):
        req = r.request()
        resultat = yield req | env.timeout(attente_max)
        if req in resultat:
            res.append('servi')
            r.release(req)
        else:
            req.cancel()
            res.append('abandon')
    env.process(occupant(env))
    env.process(client(env))
    env.run()
    return res[0]
'''

if __name__ == "__main__":
    import json
    ok = 0
    taches = [json.loads(l) for l in open("data/taches.jsonl", encoding="utf-8")]
    for t in taches:
        g = {}
        try:
            exec(SOLUTIONS[t["id"]] + "\n" + t["tests"], g)
            print(t["id"], "OK")
            ok += 1
        except Exception as e:
            print(t["id"], "ECHEC", repr(e))
    print(ok, "/", len(taches))
