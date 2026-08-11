# GeoMeet: An Algorithm-Driven Optimal Meeting Point Finder for Groups

GeoMeet là một hệ thống hỗ trợ tìm kiếm điểm hẹn tối ưu cho nhóm nhiều người dựa trên vị trí địa lý, khoảng cách di chuyển, thời gian đi bộ thực tế và thuật toán học máy (Multi-Layer Perceptron Neural Network). Dự án được phát triển theo kiến trúc đa tầng (Layered Architecture) kết hợp REST API tiêu chuẩn.

---

## 📌 Quá Trình Phát Triển & Trạng Thái Dự Án (Tasks 001–013)

| Task | Tên Hạng Mục | Trạng Thái | Mô Tả Tóm Tắt |
| :--- | :--- | :---: | :--- |
| **TASK 001** | Architecture & Project Structure Audit | ✅ Completed | Chuẩn hóa cấu trúc dự án đa tầng, schemas, models & API routers. |
| **TASK 002** | Core Database & Models Setup | ✅ Completed | Xây dựng SQLAlchemy ORM models (`Session`, `Participant`, `MeetingResult`). |
| **TASK 003** | Session Management REST API | ✅ Completed | Xây dựng REST API tạo và quản lý phiên họp (`GM-XXXXXX`). |
| **TASK 004** | Live GPS Participant Location Tracking | ✅ Completed | Tích hợp WebSocket / Polling định vị vị trí GPS thời gian thực. |
| **TASK 005** | Project Audit & MVP Verification | ✅ Completed | Kiểm thử và xác nhận tính ổn định của MVP cơ bản. |
| **TASK 006** | Core Algorithm Engine | ✅ Completed | Thiết kế Strategy Pattern (`MIN_SUM`, `MIN_MAX`, `WEIGHTED`) & Haversine. |
| **TASK 007** | Adaptive Radius Cafe Discovery | ✅ Completed | Tích hợp tìm kiếm quán cafe tự điều chỉnh bán kính (`500m` $\rightarrow$ `5000m`). |
| **TASK 008** | Travel Time Analysis | ✅ Completed | Phân tích thời gian đi bộ thực tế cho Top 10 ứng viên gần nhất. |
| **TASK 009** | Scikit-learn MLP Cafe Match Scoring | ✅ Completed | Xây dựng mô hình MLP Neural Network chấm Match Score ($0\sim100$). |
| **TASK 010** | Top 10 Recommendation & Optimization | ✅ Completed | Tối ưu hóa thứ hạng recommendations & gán `recommendation_rank` (#1..#10). |
| **TASK 011** | Frontend Recommendation UI | ✅ Completed | Phát triển giao diện hiển thị Top 10 cafe recommendations & Google Maps. |
| **TASK 012** | Full System Integration Audit | ✅ Completed | Kiểm thử tích hợp toàn hệ thống, graceful degradation & 5-minute caching. |
| **TASK 013** | Final Project Readiness & Demo Audit | ✅ Completed | Hoàn thiện cấu trúc demo, phân tách môi trường Mock/Real & test suite. |

---

## ⚙️ Cấu Hình Môi Trường: Demo Mode vs Real Mode

GeoMeet hỗ trợ 2 chế độ vận hành thông qua cấu hình `GOOGLE_MAPS_MODE` trong file `.env`:

### 1. Demo / Development Mode (`GOOGLE_MAPS_MODE=mock`) - **Mặc định**
```env
GOOGLE_MAPS_MODE=mock
```
- Sử dụng deterministic Mock Providers cho Google Places và Google Distance Matrix.
- **Không yêu cầu API Key hay tài khoản thanh toán Google Maps Platform.**
- Không tạo ra bất kỳ request HTTP bên ngoài nào đến Google Servers.
- *Lưu ý:* Dữ liệu Mock được dùng cho mục đích phát triển, kiểm thử tự động và bảo vệ đồ án/demo, mô phỏng hoàn toàn chuẩn hợp đồng dữ liệu API của Google.

### 2. Live Production Mode (`GOOGLE_MAPS_MODE=real`)
```env
GOOGLE_MAPS_MODE=real
GOOGLE_MAPS_API_KEY=AIzaSy...
```
- Yêu cầu cấu hình `GOOGLE_MAPS_API_KEY` hợp lệ. Nếu thiếu API Key, hệ thống sẽ báo lỗi cấu hình rõ ràng (`ValueError`).

---

## 🛠️ Tech Stack

### Frontend
- **HTML5 & CSS3** (Vanilla CSS Design System)
- **Bootstrap 5** (CDN)
- **Vanilla JavaScript** (ES6 Async/Await & Leaflet OpenStreetMap Fallback)

### Backend
- **Python 3.12+**
- **FastAPI** (REST API)
- **SQLAlchemy** (ORM)
- **SQLite** (Database)
- **Pydantic** (Validation & Schemas)

### Machine Learning
- **Scikit-learn** (`MLPRegressor` & `StandardScaler`)
- **NumPy** & **Pandas**
- **Joblib** (Nén & nạp trọng số mô hình `backend/models/cafe_mlp.joblib`)

---

## 🚀 Hướng Dẫn Cài Đặt & Khởi Chạy

### 1. Kích Hoạt Môi Trường Ảo & Cài Đặt Dependencies

```bash
# Tạo Virtual Environment
python -m venv venv

# Kích hoạt Virtual Environment (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# Cài đặt Packages
pip install -r requirements.txt
```

### 2. Cấu Hình File `.env`

Tạo file `.env` từ file mẫu `.env.example`:

```bash
cp .env.example .env
```

Nội dung `.env` mặc định để chạy Demo:
```env
GOOGLE_MAPS_MODE=mock
SECRET_KEY=geomeet_secret_key_2026
DATABASE_URL=sqlite:///./geomeet.db
```

### 3. Chạy Server FastAPI

```bash
python -m uvicorn backend.main:app --reload --port 8000
```

Truy cập ứng dụng:
- **Giao Diện Frontend Web:** `http://127.0.0.1:8000/` hoặc `http://127.0.0.1:8000/session/GM-XXXXXX`
- **Swagger API Docs:** `http://127.0.0.1:8000/docs`

---

## 🧪 Kiểm Thử Tự Động (Automated Test Suite)

GeoMeet bao gồm bộ kiểm thử tự động với **77 test cases** bao phủ toàn bộ luồng xử lý:

```bash
python -m pytest tests/ -v
```

**Kết quả kiểm thử:** `77 passed, 0 failures, 0 errors (100% PASS)`
