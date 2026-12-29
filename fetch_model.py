import hashlib, urllib.request, pathlib

url = "https://huggingface.co/Hexmon/vyra-yolo-ppe-detection/resolve/08895b33d95d2587423ebe4f7c1b9c41beebd642/best.onnx"
out = pathlib.Path("helmet.onnx")
urllib.request.urlretrieve(url, out)
with out.open("rb") as f:
    if (
        hashlib.file_digest(f, "sha256").hexdigest()
        != "b99fed37bae1d111ddb622a0ef9077d42918a4daebd4a0bffbd8faaba273f246"
    ):
        out.unlink()
        raise RuntimeError("Unexpected model file")
