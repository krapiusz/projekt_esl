import io
import urllib.request
import zipfile

import numpy as np

import config as C



def pobierz():
    if (C.UCI / "train" / "X_train.txt").exists():
        return
    print("pobieram UCI HAR (~60 MB)...")
    C.DANE.mkdir(exist_ok=True)
    zip1 = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(C.URL).read()))
    # w środku jest drugi zip
    nazwa = next(n for n in zip1.namelist() if n.endswith("UCI HAR Dataset.zip"))
    zipfile.ZipFile(io.BytesIO(zip1.read(nazwa))).extractall(C.DANE)


def wczytaj(czesc):
    """czesc: "train" albo "test". Cechy są już w [-1, 1], klasy 0..5."""
    d = C.UCI / czesc
    X = np.loadtxt(d / f"X_{czesc}.txt", dtype=np.float32)
    y = np.loadtxt(d / f"y_{czesc}.txt", dtype=np.int64) - 1
    return X, y
