"""Wspólny kod: wczytanie danych, sieć float (trening) i model wzorcowy int8.

Model wzorcowy int8 (`forward_int8`) liczy DOKŁADNIE to samo, co akcelerator
w hls/mlp_hw.cpp – bit w bit. Testbench HLS porównuje się właśnie z nim.
"""
import numpy as np

import config as C


# ============================================================================
# Dane
# ============================================================================
def wczytaj(czesc):
    """czesc = "train" albo "test". Zwraca X (N, 561) w [-1, 1] i y (N,) 0..5."""
    d = C.UCI_DIR / czesc
    X = np.loadtxt(d / f"X_{czesc}.txt", dtype=np.float32)
    y = np.loadtxt(d / f"y_{czesc}.txt", dtype=np.int64) - 1   # 1..6 -> 0..5
    return X, y


# ============================================================================
# Sieć float: y = W2 · relu(W1 · x + b1) + b2
# ============================================================================
def inicjuj(n_in, n_hid, n_out, rng):
    return {
        "W1": rng.normal(0, np.sqrt(2 / n_in), (n_hid, n_in)).astype(np.float32),
        "b1": np.zeros(n_hid, np.float32),
        "W2": rng.normal(0, np.sqrt(2 / n_hid), (n_out, n_hid)).astype(np.float32),
        "b2": np.zeros(n_out, np.float32),
    }


def forward_float(m, X):
    """Zwraca (logity, aktywacje warstwy ukrytej)."""
    h = np.maximum(0, X @ m["W1"].T + m["b1"])
    return h @ m["W2"].T + m["b2"], h


def trenuj(X, y, n_hid=C.N_HID, epoki=C.EPOKI, seed=C.SEED, log=True):
    """Zwykły SGD z Adamem i entropią krzyżową – bez bibliotek ML."""
    rng = np.random.default_rng(seed)
    m = inicjuj(X.shape[1], n_hid, C.N_OUT, rng)
    adam = {k: (np.zeros_like(v), np.zeros_like(v)) for k, v in m.items()}
    t = 0
    for ep in range(epoki):
        kolejnosc = rng.permutation(len(X))
        for s in range(0, len(X), C.BATCH):
            idx = kolejnosc[s:s + C.BATCH]
            xb, yb = X[idx], y[idx]
            logit, h = forward_float(m, xb)
            # softmax + entropia krzyżowa -> gradient po logitach
            p = np.exp(logit - logit.max(1, keepdims=True))
            p /= p.sum(1, keepdims=True)
            p[np.arange(len(yb)), yb] -= 1
            g_logit = p / len(yb)
            g_h = (g_logit @ m["W2"]) * (h > 0)
            grad = {
                "W2": g_logit.T @ h + C.L2 * m["W2"], "b2": g_logit.sum(0),
                "W1": g_h.T @ xb + C.L2 * m["W1"],    "b1": g_h.sum(0),
            }
            t += 1
            for k in m:                                   # krok Adama
                mo, v = adam[k]
                mo[:] = 0.9 * mo + 0.1 * grad[k]
                v[:] = 0.999 * v + 0.001 * grad[k] ** 2
                mh, vh = mo / (1 - 0.9 ** t), v / (1 - 0.999 ** t)
                m[k] -= C.LR * mh / (np.sqrt(vh) + 1e-8)
        if log and (ep + 1) % 5 == 0:
            acc = (forward_float(m, X)[0].argmax(1) == y).mean()
            print(f"  epoka {ep + 1:3d}: dokładność (train) = {acc:.4f}")
    return m


# ============================================================================
# Kwantyzacja int8 (symetryczna, jedna skala na tensor)
# ============================================================================
def kwantyzuj_wejscie(X):
    """Cechy UCI są już w [-1, 1] -> skala 1/127."""
    return np.clip(np.round(X * 127), -127, 127).astype(np.int8)


def kwantyzuj(m, X_kalibracja):
    """Zamienia model float na int8. X_kalibracja = dane do ustalenia skali
    warstwy ukrytej (bierzemy zbiór treningowy)."""
    s_x = 1 / 127
    s_w1 = np.abs(m["W1"]).max() / 127
    s_w2 = np.abs(m["W2"]).max() / 127
    _, h = forward_float(m, X_kalibracja)
    s_h = np.percentile(h, 99.9) / 127      # obcinamy rzadkie skrajne wartości

    q = {
        "W1": np.round(m["W1"] / s_w1).astype(np.int8),
        "b1": np.round(m["b1"] / (s_x * s_w1)).astype(np.int32),
        "W2": np.round(m["W2"] / s_w2).astype(np.int8),
        "b2": np.round(m["b2"] / (s_h * s_w2)).astype(np.int32),
        # przeskalowanie acc1 -> int8 jako mnożenie całkowite i przesunięcie:
        # h_q = (acc1 * M) >> SHIFT   ≈   acc1 * (s_x * s_w1 / s_h)
        "M": np.int64(round(s_x * s_w1 / s_h * 2 ** C.REQ_SHIFT)),
        "SHIFT": np.int64(C.REQ_SHIFT),
    }
    return q


def forward_int8(q, Xq):
    """Model wzorcowy sprzętu. Xq: (N, n_in) int8. Zwraca logity int32 (N, 6).
    Każda linijka ma odpowiednik w hls/mlp_hw.cpp."""
    x = Xq.astype(np.int64)
    acc1 = x @ q["W1"].astype(np.int64).T + q["b1"]                # warstwa 1: MAC
    acc1 = np.maximum(acc1, 0)                                     # ReLU
    h = (acc1 * q["M"] + (1 << (q["SHIFT"] - 1))) >> q["SHIFT"]    # przeskalowanie
    h = np.minimum(h, 127)                                         # nasycenie int8
    acc2 = h @ q["W2"].astype(np.int64).T + q["b2"]                # warstwa 2: MAC
    return acc2.astype(np.int32)


def dokladnosc(logity, y):
    return float((logity.argmax(1) == y).mean())


def macierz_pomylek(pred, y):
    M = np.zeros((C.N_OUT, C.N_OUT), int)
    np.add.at(M, (y, pred), 1)
    return M
