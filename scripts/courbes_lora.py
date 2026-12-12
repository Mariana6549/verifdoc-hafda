"""Trace les courbes de perte du LoRA : resultats/lora_loss.jsonl -> resultats/figures/lora_loss.png"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

lignes = [json.loads(l) for l in open("resultats/lora_loss.jsonl", encoding="utf-8") if l.strip()]
train = [(r["step"], r["loss"]) for r in lignes if r["type"] == "train"]
test = [(r["step"], r["loss"]) for r in lignes if r["type"] == "test"]

# perte d'entraînement lissée (moyenne glissante sur 5 pas) pour mieux lire la tendance
lisse = []
for i in range(len(train)):
    morceau = [v for _, v in train[max(0, i - 4):i + 1]]
    lisse.append(sum(morceau) / len(morceau))

plt.figure(figsize=(7, 4))
plt.plot([s for s, _ in train], [v for _, v in train], color="lightblue", label="entraînement (par pas)")
plt.plot([s for s, _ in train], lisse, color="tab:blue", label="entraînement (lissé sur 5 pas)")
plt.plot([s for s, _ in test], [v for _, v in test], "o-", color="tab:red", label="test (fin de chaque époque)")
plt.xlabel("pas d'entraînement")
plt.ylabel("perte (entropie croisée)")
plt.title("LoRA sur SmolLM2-360M-Instruct")
plt.grid(alpha=0.3)
plt.legend()
plt.tight_layout()
os.makedirs("resultats/figures", exist_ok=True)
plt.savefig("resultats/figures/lora_loss.png", dpi=150)
print("figure enregistrée : resultats/figures/lora_loss.png")
