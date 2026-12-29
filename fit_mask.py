"""Train a small dilated CNN from the Ultralytics crack-seg polygon archive."""

import base64, hashlib, json, sys, zipfile
from pathlib import Path
import torch
from torch import nn
import cv2 as cv
import numpy as np

archive = Path(sys.argv[1])
assert (
    hashlib.sha256(archive.read_bytes()).hexdigest()
    == "814b566d61e890024d15f22a3e6b14e252f781ab83f60a8d59e6684817efecdc"
)
z = zipfile.ZipFile(archive)
torch.manual_seed(42)
torch.set_num_threads(4)
rng = np.random.default_rng(42)
size = 128


def load(split, n):
    files = sorted(
        p
        for p in z.namelist()
        if p.startswith("images/" + split + "/") and p.endswith(".jpg")
    )
    rows = []
    for p in rng.permutation(files)[:n]:
        x = cv.resize(
            cv.imdecode(np.frombuffer(z.read(p), np.uint8), 0),
            (size, size),
            interpolation=cv.INTER_AREA,
        )
        y = np.zeros_like(x)
        for line in z.read(p.replace("images/", "labels/")[:-4] + ".txt").splitlines():
            points = np.array(line.split()[1:], float).reshape(-1, 2)
            if len(points) >= 3:
                cv.fillPoly(y, [(points * size).astype(np.int32)], 1)
        rows.append([x, y])
    a = torch.tensor(np.array(rows), dtype=torch.float32)
    print(split, a.shape, a[:, 1].mean())
    return a[:, :1] / 255, a[:, 1:]


layers = []
for i, d in enumerate([1, 1, 2, 4, 8, 1]):
    layers.extend(
        [
            nn.Conv2d(8 if i else 1, 8, 3, padding=d, dilation=d),
            nn.BatchNorm2d(8),
            nn.ReLU(),
        ]
    )
net = nn.Sequential(*layers, nn.Conv2d(8, 1, 1))
x, y = load("train", 960)
v, w = load("val", 200)
opt = torch.optim.Adam(net.parameters(), lr=0.004)
loss = nn.BCEWithLogitsLoss(pos_weight=torch.tensor(5.0))


@torch.no_grad()
def score(a, b, t):
    pred = torch.cat([net(batch).sigmoid() for batch in a.split(16)])
    return max(
        (float(2 * ((pred > q) * b).sum() / ((pred > q).sum() + b.sum())), q) for q in t
    )


best = 0
for epoch in range(9):
    net.train()
    for ix in torch.randperm(len(x)).split(12):
        opt.zero_grad()
        l = loss(net(x[ix]), y[ix])
        l.backward()
        opt.step()
    net.eval()
    dice, cut = score(v, w, [0.35, 0.45, 0.55, 0.65, 0.75, 0.85])
    print(epoch, dice, cut)
    if dice > best:
        best = dice
        threshold = cut
        torch.save(net.state_dict(), "/tmp/mask.pt")
net.load_state_dict(torch.load("/tmp/mask.pt", weights_only=True))
test = score(*load("test", 112), [threshold])[0]
print("test", test)
torch.onnx.export(net, x[:1], "/tmp/mask.onnx", dynamo=False, opset_version=17)
Path("mask.json").write_text(
    json.dumps(
        dict(
            threshold=threshold,
            dice=test,
            model=base64.b64encode(Path("/tmp/mask.onnx").read_bytes()).decode(),
        )
    )
)
