import simpy

# Essai 1 : run(until=10) exclut l'instant 10
env = simpy.Environment()
journal = []
def processus(env):
    yield env.timeout(10)
    journal.append(env.now)
env.process(processus(env))
env.run(until=10)
print("Essai 1 - message écrit à t=10 ?", journal, "| temps final :", env.now)

# Essai 2 : Resource.request(), trois clients et un guichet de capacité 1
env = simpy.Environment()
guichet = simpy.Resource(env, capacity=1)
def client(env, nom):
    with guichet.request() as demande:
        yield demande
        print(f"Essai 2 - {nom} obtient le guichet à t={env.now}")
        yield env.timeout(3)
for i in range(3):
    env.process(client(env, f"client {i}"))
env.run()

# Essai 3 : Container.get(8) sur un stock de 5
env = simpy.Environment()
stock = simpy.Container(env, capacity=10, init=5)
def retrait(env):
    yield stock.get(8)
    print(f"Essai 3 - 8 unités retirées à t={env.now}")
def ajout(env):
    yield env.timeout(4)
    yield stock.put(4)
    print(f"Essai 3 - 4 unités ajoutées à t={env.now}")
env.process(retrait(env))
env.process(ajout(env))
env.run()
try:
    simpy.Container(env, capacity=10, init=20)
except ValueError as e:
    print("Essai 3 - init > capacity :", e)

# Questions « inexistant »
print("simpy.Queue existe ?", hasattr(simpy, "Queue"))
try:
    simpy.Resource(env).request(timeout=5)
except TypeError as e:
    print("request(timeout=5) :", e)