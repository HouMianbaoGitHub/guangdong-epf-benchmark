"""Download GD-Spot v1.1 from Zenodo, check its MD5 and unpack it to data/raw/gdspot_v1.1/.

Dataset: Liu, H. et al. (2026). A multi-source benchmark dataset for day-ahead
electricity-price forecasting in the Guangdong spot market, version 1.1.
Zenodo. https://doi.org/10.5281/zenodo.23856339 (CC BY 4.0).
"""
import hashlib, pathlib, urllib.request, zipfile

URL = "https://zenodo.org/records/23856339/files/gd_spot_dataset_v1.1_20261101.zip?download=1"
MD5 = "19de70ea537d6cc454a59da31a3e5eb5"
ROOT = pathlib.Path(__file__).resolve().parents[1] / "data" / "raw" / "gdspot_v1.1"


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    z = ROOT / "gd_spot_dataset_v1.1_20261101.zip"
    if not z.exists():
        print("downloading", URL)
        urllib.request.urlretrieve(URL, z)
    h = hashlib.md5(z.read_bytes()).hexdigest()
    if h != MD5:
        raise SystemExit(f"MD5 mismatch: {h} != {MD5}")
    with zipfile.ZipFile(z) as f:
        f.extractall(ROOT / "unz")
    print("ok:", ROOT / "unz" / "gd_spot_dataset")


if __name__ == "__main__":
    main()
