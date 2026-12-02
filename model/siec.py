"""MLP K -> 64 -> 6: wersja float i model bitowy int8 (forward_int8 = sprzęt bit w bit)."""
import numpy as np

import config as C


def forward_float(m, X):
    h = np.maximum(0, X @ m["W1"].T + m["b1"])
    return h @ m["W2"].T + m["b2"], h


def trenuj(X, y, seed=C.SEED):
    rng = np.random.default_rng(seed)
    n_in = X.shape[1]
    m = {
        "W1": rng.normal(0, np.sqrt(2 / n_in), (C.N_HID, n_in)).astype(np.float32),
        "b1": np.zeros(C.N_HID, np.float32),
        "W2": rng.normal(0, np.sqrt(2 / C.N_HID), (C.N_OUT, C.N_HID)).astype(np.float32),
        "b2": np.zeros(C.N_OUT, np.float32),
    }
    mom = {k: np.zeros_like(v) for k, v in m.items()}
    var = {k: np.zeros_like(v) for k, v in m.items()}
    t = 0
    for _ in range(C.EPOKI):
        kolejnosc = rng.permutation(len(X))
        for s in range(0, len(X), C.BATCH):
            idx = kolejnosc[s:s + C.BATCH]
            xb, yb = X[idx], y[idx]
            logit, h = forward_float(m, xb)
            # softmax + cross-entropy
            p = np.exp(logit - logit.max(1, keepdims=True))
            p /= p.sum(1, keepdims=True)
            p[np.arange(len(yb)), yb] -= 1
            g = p / len(yb)
            gh = (g @ m["W2"]) * (h > 0)
            grad = {"W2": g.T @ h + C.L2 * m["W2"], "b2": g.sum(0),
                    "W1": gh.T @ xb + C.L2 * m["W1"], "b1": gh.sum(0)}
            # Adam
            t += 1
            for k in m:
                mom[k] = 0.9 * mom[k] + 0.1 * grad[k]
                var[k] = 0.999 * var[k] + 0.001 * grad[k] ** 2
                mh = mom[k] / (1 - 0.9 ** t)
                vh = var[k] / (1 - 0.999 ** t)
                m[k] -= C.LR * mh / (np.sqrt(vh) + 1e-8)
    return m


def kwantyzuj_wejscie(X):
    return np.clip(np.round(X * 127), -127, 127).astype(np.int8)


def kwantyzuj(m, X_kalib):
    s_x = 1 / 127
    s_w1 = np.abs(m["W1"]).max() / 127
    s_w2 = np.abs(m["W2"]).max() / 127
    s_h = np.percentile(forward_float(m, X_kalib)[1], 99.9) / 127
    return {
        "W1": np.round(m["W1"] / s_w1).astype(np.int8),
        "b1": np.round(m["b1"] / (s_x * s_w1)).astype(np.int32),
        "W2": np.round(m["W2"] / s_w2).astype(np.int8),
        "b2": np.round(m["b2"] / (s_h * s_w2)).astype(np.int32),
        "M": np.int64(round(s_x * s_w1 / s_h * 2 ** C.REQ_SHIFT)),
        "SHIFT": np.int64(C.REQ_SHIFT),
    }


def warstwa_ukryta(q, Xq):
    acc = Xq.astype(np.int64) @ q["W1"].astype(np.int64).T + q["b1"]
    acc = np.maximum(acc, 0)
    h = (acc * q["M"] + (1 << (q["SHIFT"] - 1))) >> q["SHIFT"]
    return np.minimum(h, 127)


def forward_int8(q, Xq):
    h = warstwa_ukryta(q, Xq)
    return (h @ q["W2"].astype(np.int64).T + q["b2"]).astype(np.int32)


def anova_f(X, y):
    """Ranking cech: wariancja między klasami / wariancja w klasach."""
    sr = X.mean(0)
    miedzy = sum((y == k).sum() * (X[y == k].mean(0) - sr) ** 2 for k in range(C.N_OUT))
    wewnatrz = sum(((X[y == k] - X[y == k].mean(0)) ** 2).sum(0) for k in range(C.N_OUT))
    return (miedzy / (C.N_OUT - 1)) / (wewnatrz / (len(X) - C.N_OUT) + 1e-12)


def wybrane_cechy(X, y, K):
    if K >= X.shape[1]:
        return np.arange(X.shape[1])
    return np.sort(np.argsort(-anova_f(X, y))[:K])
