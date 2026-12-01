"""KROK 1: pobiera zbiór UCI HAR do dane/ (ok. 60 MB, raz)."""
import io
import urllib.request
import zipfile

import config as C


def main():
    if (C.UCI_DIR / "train" / "X_train.txt").exists():
        print(f"Dane już są: {C.UCI_DIR}")
        return
    C.DANE.mkdir(exist_ok=True)
    print(f"Pobieram {C.UCI_URL} ...")
    zewn = urllib.request.urlopen(C.UCI_URL).read()
    # Archiwum UCI ma w środku drugie archiwum "UCI HAR Dataset.zip".
    with zipfile.ZipFile(io.BytesIO(zewn)) as z:
        wewn = next(n for n in z.namelist() if n.endswith("UCI HAR Dataset.zip"))
        with zipfile.ZipFile(io.BytesIO(z.read(wewn))) as z2:
            z2.extractall(C.DANE)
    print(f"Gotowe: {C.UCI_DIR}")


if __name__ == "__main__":
    main()
