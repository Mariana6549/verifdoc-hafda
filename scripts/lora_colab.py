"""Lot 3 : fine-tuning LoRA de SmolLM2-360M-Instruct, à lancer sur Google Colab (GPU T4).

Fichiers à avoir à côté du script : train.jsonl et test.jsonl (data/lora/ du dépôt).
Le script :
  1. mesure le modèle de base sur les 30 exemples de test (sortie brute -> format.jsonl),
  2. entraîne l'adaptateur LoRA sur les 150 exemples (perte notée à chaque pas),
  3. mesure le modèle adapté sur les mêmes 30 exemples,
  4. écrit format.jsonl, lora_loss.jsonl et lora_resume.json (à rapatrier dans resultats/).
"""
import json
import time

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

MODELE = "HuggingFaceTB/SmolLM2-360M-Instruct"
R, ALPHA, DROPOUT = 8, 16, 0.05
LR, EPOCHS, BATCH, MAXLEN = 2e-4, 3, 4, 768
CIBLES = ["q_proj", "k_proj", "v_proj", "o_proj"]
GRAINE = 42

torch.manual_seed(GRAINE)
dev = "cuda" if torch.cuda.is_available() else "cpu"
print("appareil :", dev)


def lire(chemin):
    return [json.loads(l) for l in open(chemin, encoding="utf-8") if l.strip()]


tok = AutoTokenizer.from_pretrained(MODELE)
if tok.pad_token is None:
    tok.pad_token = tok.eos_token
modele = AutoModelForCausalLM.from_pretrained(MODELE, torch_dtype=torch.float32).to(dev)
cfg = modele.config

train, test = lire("train.jsonl"), lire("test.jsonl")
print(f"train : {len(train)} | test : {len(test)}")


def texte_prompt(msgs):
    """Texte du prompt (tout sauf la réponse de l'assistant) avec le gabarit du modèle."""
    return tok.apply_chat_template(msgs[:-1], tokenize=False, add_generation_prompt=True)


def encoder(ex):
    msgs = ex["messages"]
    p = tok(texte_prompt(msgs), add_special_tokens=False)["input_ids"]
    r = tok(msgs[-1]["content"] + tok.eos_token, add_special_tokens=False)["input_ids"]
    ids = (p + r)[:MAXLEN]
    labels = ([-100] * len(p) + r)[:MAXLEN]   # la perte ne porte que sur la réponse
    return ids, labels


def lot(exemples):
    enc = [encoder(e) for e in exemples]
    n = max(len(i) for i, _ in enc)
    ids = torch.full((len(enc), n), tok.pad_token_id)
    lab = torch.full((len(enc), n), -100)
    att = torch.zeros((len(enc), n), dtype=torch.long)
    for k, (i, l) in enumerate(enc):
        ids[k, :len(i)] = torch.tensor(i)
        lab[k, :len(l)] = torch.tensor(l)
        att[k, :len(i)] = 1
    return ids.to(dev), lab.to(dev), att.to(dev)


@torch.no_grad()
def perte_test(m):
    m.eval()
    tot, n = 0.0, 0
    for i in range(0, len(test), BATCH):
        ids, lab, att = lot(test[i:i + BATCH])
        out = m(input_ids=ids, attention_mask=att, labels=lab)
        tot += out.loss.item() * len(test[i:i + BATCH])
        n += len(test[i:i + BATCH])
    return tot / n


@torch.no_grad()
def generer(m, config, sortie):
    m.eval()
    for k, ex in enumerate(test):
        ids = tok(texte_prompt(ex["messages"]), add_special_tokens=False, return_tensors="pt").input_ids.to(dev)
        out = m.generate(ids, max_new_tokens=300, do_sample=False, pad_token_id=tok.pad_token_id)
        texte = tok.decode(out[0, ids.shape[1]:], skip_special_tokens=True).strip()
        sortie.write(json.dumps({"id": f"L{k + 1:02d}", "config": config, "sortie": texte},
                                ensure_ascii=False) + "\n")
    sortie.flush()


f_format = open("format.jsonl", "w", encoding="utf-8")
f_loss = open("lora_loss.jsonl", "w", encoding="utf-8")

# ---- 1. modèle de base
print("mesure du modèle de base...")
generer(modele, "smollm2-360m_base", f_format)
perte_base = perte_test(modele)
print("perte de test avant entraînement :", round(perte_base, 4))
f_loss.write(json.dumps({"type": "test", "step": 0, "epoch": 0, "loss": perte_base}) + "\n")

# ---- 2. LoRA
peft_cfg = LoraConfig(r=R, lora_alpha=ALPHA, lora_dropout=DROPOUT, target_modules=CIBLES,
                      task_type="CAUSAL_LM")
modele = get_peft_model(modele, peft_cfg)
modele.print_trainable_parameters()
entraines = sum(p.numel() for p in modele.parameters() if p.requires_grad)
total = sum(p.numel() for p in modele.parameters())

# comptage à la main : r * (d_entree + d_sortie) pour chaque matrice adaptée
d = cfg.hidden_size
dkv = cfg.num_key_value_heads * (d // cfg.num_attention_heads)
par_couche = R * ((d + d) + (d + dkv) + (d + dkv) + (d + d))   # q, k, v, o
formule = par_couche * cfg.num_hidden_layers
print(f"formule r(d_in+d_out) : {R} x [(q) {d + d} + (k) {d + dkv} + (v) {d + dkv} + (o) {d + d}]"
      f" x {cfg.num_hidden_layers} couches = {formule}")
print(f"paramètres entraînés mesurés : {entraines} | total : {total} | part : {entraines / total:.3%}")

opt = torch.optim.AdamW([p for p in modele.parameters() if p.requires_grad], lr=LR)
nb_pas = EPOCHS * ((len(train) + BATCH - 1) // BATCH)
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: max(0.0, 1 - s / nb_pas))
pas, debut = 0, time.time()
for epoch in range(1, EPOCHS + 1):
    ordre = torch.randperm(len(train)).tolist()
    modele.train()
    for i in range(0, len(ordre), BATCH):
        ids, lab, att = lot([train[j] for j in ordre[i:i + BATCH]])
        perte = modele(input_ids=ids, attention_mask=att, labels=lab).loss
        perte.backward()
        torch.nn.utils.clip_grad_norm_(modele.parameters(), 1.0)
        opt.step()
        sched.step()
        opt.zero_grad()
        pas += 1
        f_loss.write(json.dumps({"type": "train", "step": pas, "epoch": epoch,
                                 "loss": perte.item()}) + "\n")
        if pas % 10 == 0:
            print(f"pas {pas}/{nb_pas} | perte {perte.item():.4f}")
    pt = perte_test(modele)
    f_loss.write(json.dumps({"type": "test", "step": pas, "epoch": epoch, "loss": pt}) + "\n")
    print(f"fin époque {epoch} : perte de test {pt:.4f}")
    modele.train()
duree = round(time.time() - debut)

# ---- 3. modèle adapté
print("mesure du modèle adapté...")
generer(modele, "smollm2-360m_lora", f_format)
f_format.close()
f_loss.close()

json.dump({"modele": MODELE, "r": R, "alpha": ALPHA, "lr": LR, "epoques": EPOCHS, "batch": BATCH,
           "modules": CIBLES, "formule_params": formule, "params_entraines": entraines,
           "params_total": total, "perte_test_avant": perte_base, "perte_test_apres": pt,
           "duree_s": duree, "graine": GRAINE},
          open("lora_resume.json", "w", encoding="utf-8"), indent=1)
print("terminé : format.jsonl, lora_loss.jsonl, lora_resume.json")
