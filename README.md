# Agent Demo — Nhà Trọ

Agent thực sự: tự lên kế hoạch, gọi nhiều tools, tổng hợp kết quả, chủ động báo cáo.

## Cài đặt

```bash
pip install -r requirements.txt
cp .env.example .env
# Mở .env điền 3 key bên dưới
python agent.py
```

## Lấy 3 key cần thiết

| Key | Lấy ở đâu |
|-----|-----------|
| `GROQ_API_KEY` | https://console.groq.com → free |
| `TELEGRAM_BOT_TOKEN` | Nhắn @BotFather → /newbot |
| `ADMIN_CHAT_IDS` | Nhắn @userinfobot → copy ID |

## Test với vai chủ nhà (ADMIN)

Chat ID của bạn phải có trong `ADMIN_CHAT_IDS`. Nhắn:

```
tháng này thế nào?
```
→ Agent tự gọi 5 tools, tổng hợp báo cáo đầy đủ, highlight rủi ro

```
phòng nào đang nợ tiền?
hợp đồng nào sắp hết hạn?
có bao nhiêu phòng trống?
bảo trì còn tồn đọng không?
```

## Test với vai khách thuê (TENANT)

Đổi `telegram_chat_id` trong `mock_data.py` thành chat ID thật của bạn:

```python
TENANTS = {
    "t1": {
        ...
        "telegram_chat_id": "ID_THẬT_CỦA_BẠN",  # ← đổi cái này
    },
```

Rồi nhắn:

```
tôi nợ bao nhiêu?
hóa đơn tháng 6 gồm những gì?
hợp đồng còn mấy ngày?
máy lạnh phòng tôi bị hỏng
yêu cầu sửa của tôi đến đâu rồi?
tình hình của tôi thế nào?   ← agent tự gọi 3 tools cùng lúc
```

## Lệnh bot

| Lệnh | Chức năng |
|------|-----------|
| `/start` | Xem menu hỗ trợ |
| `/clear` | Xóa lịch sử, test lại từ đầu |

## Data ảo có sẵn

| | Chi tiết |
|--|---------|
| Phòng | 101, 102 (có người) — 103 (trống) — 201 (có người) — 202 (bảo trì) |
| Tenant | An (101, nợ 1 tháng) — Bình (102, đã đóng) — Cường (201, nợ 2 tháng + hợp đồng còn 10 ngày) |
| Bảo trì | Máy lạnh 101 (high) — Vòi nước 201 (medium) |

Chỉnh số liệu trong `mock_data.py` để test tình huống khác.

## Agent hoạt động thế nào

```
Bạn hỏi: "tháng này thế nào?"

Agent:
  1. Gọi get_revenue_summary    → doanh thu 6/2026
  2. Gọi get_debt_list          → thấy 2 tenant nợ
  3. Gọi get_occupancy          → 3/5 phòng có người
  4. Gọi get_expiring_contracts → phòng 201 còn 10 ngày!
  5. Gọi get_pending_maintenance→ 2 ticket chưa xử lý
  6. Tổng hợp → báo cáo đầy đủ + cảnh báo + đề xuất hành động
```
pip install matplotlib pillow
# lệnh chạy 
python agent.py