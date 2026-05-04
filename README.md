# People In/Out Counter — Jetson Nano

Hệ thống đếm số người vào/ra sử dụng AI (YOLOv5) chạy trên phần cứng NVIDIA Jetson Nano. 
Hệ thống sử dụng camera để phát hiện người, tracking theo thời gian thực (Centroid Tracker), và đếm số lượng người khi đi qua một vạch ảo (Virtual Line). Ngoài ra, hệ thống còn cung cấp một Dashboard Web bằng Flask để theo dõi trực tiếp camera và thống kê số liệu.

## Các tính năng chính

- **Phát hiện người (Person Detection):** Tối ưu hóa YOLOv5 (yolov5n.pt) để chạy mượt trên Jetson Nano.
- **Theo dõi đối tượng (Object Tracking):** Sử dụng thuật toán Centroid Tracker để theo dõi di chuyển của từng người trong khung hình.
- **Đếm lượt Vào/Ra:** Thiết lập vạch ranh giới (có thể chọn chiều dọc hoặc ngang) để đếm chính xác lượt người đi qua.
- **Web Dashboard:** Giám sát camera trực tiếp qua MJPEG stream và xem thống kê thời gian thực (sử dụng Flask).
- **Lưu trữ dữ liệu:** Lưu lại số liệu thống kê vào SQLite Database, bao gồm cả hình ảnh lúc xảy ra sự kiện đi qua vạch.
- **Cảnh báo Telegram (Tuỳ chọn):** Gửi thông báo đến Telegram khi có lượt vào/ra mới.

## Cấu trúc thư mục

- `main.py`: Chạy luồng chính của chương trình (xử lý camera, AI inference, đếm người).
- `config.py`: File cấu hình các tham số quan trọng (Camera, Model, Line Position, Dashboard, v.v).
- `detector.py`: Class xử lý model YOLOv5 để detect object.
- `tracker.py`: Class xử lý Centroid Tracker gán ID cho người được detect.
- `counter.py`: Logic xử lý cắt ngang vạch để đếm lượt Vào/Ra.
- `database.py`: Xử lý lưu trữ SQLite (thống kê và log event).
- `dashboard/`: Chứa mã nguồn cho Web Dashboard (Flask, HTML, CSS, lưu trữ hình ảnh).
  - `static/images/events/`: Thư mục lưu các ảnh chụp khi có sự kiện (đã được giữ lại trên Git).

## Hướng dẫn cài đặt

### Yêu cầu phần cứng
- NVIDIA Jetson Nano (2GB/4GB)
- USB Camera hoặc Video file có sẵn.

### Cài đặt môi trường
Đảm bảo bạn đã cài đặt các thư viện yêu cầu:

```bash
pip install -r requirements.txt
```

*(Lưu ý: Bạn cũng cần tải model `yolov5n.pt` và cấu hình thư mục YOLOv5 theo file `config.py`)*

## Hướng dẫn sử dụng

Khởi chạy hệ thống và bật Dashboard:

```bash
python3 main.py --dashboard
```

Sau khi chạy thành công, bạn có thể truy cập vào Web Dashboard ở địa chỉ: `http://<IP_CUA_MAY>:5000` (hoặc `http://localhost:5000`).

Các tham số có thể tuỳ chỉnh khác trong `config.py` bao gồm:
- Vị trí camera, độ phân giải
- Hướng vạch kẻ `LINE_AXIS` (dọc `x` hoặc ngang `y`), vị trí `LINE_POSITION`
- Thông số AI (`CONFIDENCE_THRESHOLD`, `DEVICE`)
- Ngưỡng Tracking (`MAX_DISAPPEARED`, `MAX_MATCH_DISTANCE`)

## Cấu hình Git

Dự án đã có sẵn file `.gitignore` để loại bỏ các file tạm, database và ảnh sinh ra trong quá trình hệ thống hoạt động (`dashboard/static/images/events/*.jpg`), nhưng vẫn giữ nguyên vẹn cấu trúc thư mục.
