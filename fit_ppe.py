"""Small CPU transfer learning experiment, isolated from public inference."""

from ultralytics import YOLO
from ultralytics.data.utils import check_det_dataset

if __name__ == "__main__":
    data = check_det_dataset("construction-ppe.yaml")
    print(data["names"])
    model = YOLO("yolov8n.pt")
    model.train(
        data="construction-ppe.yaml",
        epochs=4,
        imgsz=320,
        batch=8,
        device="cpu",
        workers=2,
        freeze=10,
        seed=42,
        plots=False,
        project="runs/ppe",
        name="trial",
        fraction=0.5,
    )
    print(model.trainer.metrics)
    YOLO(model.trainer.best).export(format="onnx", simplify=False, imgsz=320)
