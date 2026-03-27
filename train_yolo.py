import argparse
import os
from ultralytics import YOLO


def create_data_yaml(dataset_dir):
    """Creates a YOLOv8 data yaml file for training."""
    data_yaml = os.path.join(dataset_dir, 'helmet.yaml')
    with open(data_yaml, 'w') as f:
        f.write('path: {}\n'.format(dataset_dir))
        f.write('train: images/train\n')
        f.write('val: images/val\n')
        f.write('nc: 2\n')
        f.write('names: [\"helmet\", \"no_helmet\"]\n')
    return data_yaml


def main():
    parser = argparse.ArgumentParser(description='Train helmet detection YOLO model')
    parser.add_argument('--data', type=str, default='data/helmet', help='Dataset folder contaning images/labels subfolders')
    parser.add_argument('--model', type=str, default='yolov8n.pt', help='Pretrained model to start from')
    parser.add_argument('--epochs', type=int, default=40, help='Number of epochs')
    parser.add_argument('--batch', type=int, default=16, help='Batch size')
    parser.add_argument('--imgsz', type=int, default=640, help='Training image size')
    parser.add_argument('--device', type=str, default='0', help='Compute device (0 or cpu)')
    parser.add_argument('--project', type=str, default='runs/train', help='Experiment save directory')
    parser.add_argument('--name', type=str, default='helmet', help='Experiment name')
    parser.add_argument('--save', type=str, default='best.pt', help='Final model output file')
    args = parser.parse_args()

    dataset_dir = args.data
    if not os.path.isdir(dataset_dir):
        raise FileNotFoundError(f"Dataset directory not found: {dataset_dir}")

    data_yaml = os.path.join(dataset_dir, 'helmet.yaml')
    if not os.path.isfile(data_yaml):
        data_yaml = create_data_yaml(dataset_dir)
        print(f"Created data yaml config at: {data_yaml}")

    print('Starting YOLO training')
    model = YOLO(args.model)
    results = model.train(
        data=data_yaml,
        epochs=args.epochs,
        batch=args.batch,
        imgsz=args.imgsz,
        device=args.device,
        project=args.project,
        name=args.name,
        exist_ok=True,
    )

    best_model = os.path.join(args.project, args.name, 'weights', 'best.pt')
    if os.path.exists(best_model):
        os.replace(best_model, args.save)
        print(f"Saved best model to: {args.save}")
    else:
        print('Warning: best model not found at expected path', best_model)

    print('Training completed.')


if __name__ == '__main__':
    main()
